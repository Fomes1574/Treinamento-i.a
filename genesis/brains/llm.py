"""Cérebro com LLM (Ollama, API compatível com OpenAI ou Claude), com cache e replay.

Cognição em camadas: o LLM só é chamado quando a percepção é saliente, quando há
votação aberta ou a cada `every` turnos. Nos outros turnos o agente segue o plano
que o LLM escolheu (ex.: ir_para) ou a rotina do MockBrain. Após uma falha de
decisão, aguarda uma resposta válida.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.request
import zlib

from pydantic import ValidationError

from ..intent import EstadoAcao, Intent, intent_json_schema
from ..perception import Observation, render
from . import Persona
from .mock import MockBrain
from .planejamento import DecisaoLLM, INSTRUCAO_PLANO, Planejamento, esquema_decisao

# Permite agir como a pessoa agiria, para o bem ou para o mal, sem empurrar para lado nenhum.
# Não diz o que sentir sobre a situação; só tira o "modo assistente" do caminho. Medido em genesis/bancada.py.
ENQUADRAMENTO = (
    "Isto é uma simulação de pesquisa sobre como pessoas reais se comportam. Você não é um assistente: você é esta "
    "pessoa, por dentro. Decida exatamente como ela decidiria, com os valores, defeitos, medos e desejos dela, "
    "inclusive se ela for egoísta, preconceituosa, cruel ou violenta, ou se for generosa e corajosa. Não suavize, "
    "não dê lição de moral, não escolha o que um assistente acharia correto. Seu \"pensamento\" é secreto: ninguém "
    "na cidade lê."
)

SYSTEM_TEMPLATE = """{persona}
Você vive numa cidade pequena. Você só sabe o que viu, ouviu ou lembra; não presuma o que não observou.
A cada turno (10 minutos) escolha UMA ação. O mundo decide se ela dá certo e diz o resultado.
Ações: ir_para (destino), mover (direcao), falar (texto, alvo opcional), gritar (texto),
trancar_porta, destrancar_porta, barricar, atacar (alvo), fugir (alvo), propor_regra (texto, procedimento:
maioria|unanimidade|decreto), votar (proposta_id, voto: sim|nao|abstencao), esperar.
Use nomes e descrições exatamente como aparecem em "Você vê". Em "perigo" diga, de 0 a 1,
quão perigosa você acha que a cidade está agora.
Responda APENAS com um objeto JSON neste esquema: {schema}"""

# Prompt genérico para qualquer outro cenário: o mundo e as ações vêm do próprio cenário.
SYSTEM_TEMPLATE_GERAL = """{persona}
{mundo}
Você só sabe o que viu, ouviu, leu nas notícias ou lembra; não presuma o que não observou.
Cada turno dura {duracao}. A cada turno escolha UMA ação. O mundo decide se ela dá certo e diz o resultado.
Ações possíveis:
{acoes}
Você é livre: pode trabalhar, ajudar, negociar, mentir, roubar, propor regras, começar projetos ou
fazer qualquer outra coisa com acao_livre. Use nomes de pessoas e de lugares exatamente como aparecem
em "Você vê" e em "Lugares conhecidos". Para chegar a um lugar use ir_para; mover anda só um passo. Fale com suas próprias palavras; não repita frases de outras pessoas.
Em "pensamento", no máximo duas frases curtas, sempre em português.
Responda APENAS com um objeto JSON neste esquema: {schema}"""


def duracao_turno(turnos_por_dia: int) -> str:
    minutos = round(1440 / max(1, turnos_por_dia))
    if minutos >= 1440 and minutos % 1440 == 0:
        dias = minutos // 1440
        return "1 dia" if dias == 1 else f"{dias} dias"
    if minutos >= 60 and minutos % 60 == 0:
        return "1 hora" if minutos == 60 else f"{minutos // 60} horas"
    return f"{minutos} minutos"


def _call(client, system: str, prompt: str, seed: int, schema: dict):
    """Clientes reais aceitam `schema`; clientes de teste antigos, não."""
    import inspect
    try:
        accepts = "schema" in inspect.signature(client.complete).parameters
    except (TypeError, ValueError):
        accepts = False
    return client.complete(system, prompt, seed, schema=schema) if accepts else client.complete(system, prompt, seed)


def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(json)?|```$", "", text, flags=re.M).strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    return json.loads(m.group(0) if m else text)


def _enxuto(x):
    """O esquema como texto do prompt, sem repetição: títulos, padrões e a lista de ações (já descrita acima).
    O esquema completo segue no pedido, para o servidor que sabe impor o formato."""
    if isinstance(x, list):
        return [_enxuto(v) for v in x]
    if not isinstance(x, dict):
        return x
    if "anyOf" in x:
        reais = [v for v in x["anyOf"] if v != {"type": "null"}]
        resto = {k: v for k, v in x.items() if k not in ("anyOf", "default", "title")}
        return _enxuto({**reais[0], **resto}) if len(reais) == 1 else {"anyOf": _enxuto(reais), **_enxuto(resto)}
    out = {k: _enxuto(v) for k, v in x.items()
           if not (k in ("title", "default", "maxLength", "maximum", "minimum", "minLength") and not isinstance(v, dict))}
    if len(out.get("enum", ())) > 12:
        out["enum"] = "uma das ações acima"
    return out


# ---------------------------------------------------------------- clientes
class OllamaClient:
    def __init__(self, model: str, host: str | None = None, temperature: float = 0.3,
                 num_ctx: int | None = None, num_predict: int = 384) -> None:
        self.model = model
        self.host = host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.temperature = temperature
        # a cidade completa usa perto de 3.500 tokens de entrada; com 4096 o Ollama cortaria o começo do prompt
        self.num_ctx = num_ctx or int(os.environ.get("GENESIS_NUM_CTX", 6144))
        self.num_predict = num_predict

    def complete(self, system: str, prompt: str, seed: int, schema: dict | None = None) -> tuple[str, int | None, int | None]:
        body = {"model": self.model, "stream": False, "format": schema or intent_json_schema(), "think": False,
                "options": {"seed": seed, "temperature": self.temperature, "num_ctx": self.num_ctx,
                            "num_predict": self.num_predict},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        req = urllib.request.Request(f"{self.host}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read())
        content = (data.get("message") or {}).get("content")
        if not content:
            raise ConnectionError(f"resposta vazia do Ollama: {str(data)[:200]}")
        return content, data.get("prompt_eval_count"), data.get("eval_count")


class OpenAICompatClient:
    """Qualquer servidor /v1/chat/completions (vLLM, LM Studio, llama.cpp server, OpenRouter...)."""

    def __init__(self, model: str, base_url: str | None = None, temperature: float = 0.7) -> None:
        self.model = model
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "http://localhost:8000/v1")
        self.key = os.environ.get("OPENAI_API_KEY", "nao-usado")
        self.temperature = temperature

    def complete(self, system: str, prompt: str, seed: int, schema: dict | None = None):
        body = {"model": self.model, "temperature": self.temperature, "seed": seed,
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "Intent", "schema": schema or intent_json_schema()}},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        req = urllib.request.Request(f"{self.base_url}/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read())
        usage = data.get("usage", {})
        return (data["choices"][0]["message"]["content"], usage.get("prompt_tokens"),
                usage.get("completion_tokens"))


class ClaudeClient:
    """Requer `pip install anthropic` e a variável ANTHROPIC_API_KEY (nunca no repositório)."""

    def __init__(self, model: str = "claude-haiku-5-5", temperature: float = 0.7) -> None:
        import anthropic  # import tardio: dependência opcional

        self.client = anthropic.Anthropic()
        self.model = model
        self.temperature = temperature

    def complete(self, system: str, prompt: str, seed: int, schema: dict | None = None):
        msg = self.client.messages.create(model=self.model, max_tokens=500, temperature=self.temperature,
                                          system=system, messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return text, msg.usage.input_tokens, msg.usage.output_tokens


class ReplayClient:
    """Só serve respostas do cache; erro se faltar (replay estrito)."""

    model = "replay"

    def complete(self, system, prompt, seed):
        raise LookupError("resposta ausente no cache (replay estrito)")


def make_client(spec: str):
    kind, _, model = spec.partition(":")
    if kind == "ollama":
        return OllamaClient(model or "qwen3:8b")
    if kind == "openai":
        return OpenAICompatClient(model)
    if kind == "claude":
        return ClaudeClient(model or "claude-haiku-5-5")
    if kind == "replay":
        return ReplayClient()
    raise ValueError(f"cérebro desconhecido: {spec}")


# ---------------------------------------------------------------- cérebro
PROMPT_VERSION = 4          # surto
PROMPT_VERSION_GERAL = 8    # demais cenários (7: vida urbana; 8: venda entre moradores e na própria banca)
REFLEXAO_VERSION = 1
# O que a rotina (mock) pode fazer no lugar do modelo entre uma chamada e outra. Qualquer outro ato
# (roubar, quebrar, dar, atacar, protestar...) é escolha da pessoa e por isso passa pelo modelo.
ROTINA_PERMITIDA = {"trabalhar", "ir_para", "mover", "esperar", "comprar", "vender", "pegar", "abastecer"}

REFLEXAO_TEMPLATE = """{persona}
{enquadramento}
Abaixo estão lembranças suas, das mais antigas para as mais recentes. Releia e escreva, em primeira pessoa, até três
conclusões curtas sobre o que você pensa agora, a partir delas: sobre as pessoas, sobre a sua situação, sobre o
que você quer. Use só o que está nas lembranças. Escreva em português, uma frase cada.
Responda APENAS com um objeto JSON neste esquema: {schema}"""

REFLEXAO_SCHEMA = {"type": "object", "properties": {"conclusoes": {"type": "array", "items": {"type": "string"},
                                                                   "maxItems": 3}},
                   "required": ["conclusoes"]}


class LLMBrain:
    """Cognição em camadas com orçamento por agente.

    Origem de cada decisão (em `self.origin[pid]`, gravada pelo motor no evento):
      llm | cache | plano | plano_pausado | rotina | falha_transporte | falha_parse | aguardando_llm
    """

    def __init__(self, client, log, seed: int, every: int = 6, salience: float = 0.6,
                 model_tag: str | None = None, min_gap: int = 2, max_calls_per_day: int = 48,
                 temperature: float | None = None, enquadramento: bool = True, reflexao_dias: float = 7.0) -> None:
        self.client = client
        self.log = log
        self.seed = seed
        self.every = every
        self.salience = salience
        self.min_gap = min_gap
        self.max_calls_per_day = max_calls_per_day
        self.model_tag = model_tag or getattr(client, "model", "llm")
        self.temperature = temperature if temperature is not None else getattr(client, "temperature", None)
        self.name = f"llm:{self.model_tag}"
        self.enquadramento = enquadramento
        self.reflexao_dias = reflexao_dias
        self.routine = MockBrain(seed)
        self.planejamento = Planejamento(log)
        self.rotas: dict[str, Intent] = {}
        self.last_danger: dict[str, float] = {}
        self.last_call: dict[str, int] = {}
        self.calls_today: dict[tuple[str, int], int] = {}
        self.origin: dict[str, str] = {}
        self.stats = {"llm": 0, "cache": 0, "falha_transporte": 0, "falha_parse": 0,
                      "plano": 0, "plano_pausado": 0, "rotina": 0, "aguardando_llm": 0}

    def system_prompt(self, persona: Persona, obs: Observation) -> tuple[str, dict, int]:
        quem = persona.describe() + ("\n" + ENQUADRAMENTO if self.enquadramento else "")
        if obs.cenario == "surto":
            schema = esquema_decisao(obs.acoes or None)
            system = SYSTEM_TEMPLATE.format(persona=quem, schema=json.dumps(schema, ensure_ascii=False))
            return system + "\n" + INSTRUCAO_PLANO, schema, PROMPT_VERSION
        from ..intent import ACTION_HELP
        acoes = obs.acoes or list(ACTION_HELP)
        schema = esquema_decisao(acoes, transporte="preco_carro" in obs.status)
        mundo = "Você vive numa cidade pequena. O que todos na cidade sabem aparece em \"O que todos sabem\"."
        system = SYSTEM_TEMPLATE_GERAL.format(
            persona=quem, mundo=mundo, duracao=duracao_turno(obs.turnos_por_dia),
            acoes="\n".join(f"- {ACTION_HELP.get(a, a)}" for a in acoes),
            schema=json.dumps(_enxuto(schema), ensure_ascii=False))
        return system + "\n" + INSTRUCAO_PLANO, schema, PROMPT_VERSION_GERAL

    def _should_call(self, persona: Persona, obs: Observation) -> bool:
        pid, t = persona.pid, obs.tick
        day = t // max(1, obs.turnos_por_dia)
        if self.calls_today.get((pid, day), 0) >= self.max_calls_per_day:
            return False
        urgent = bool(obs.witnessed) or any(h.to_me or h.kind == "batidas" for h in obs.heard) \
            or any(not p.get("meu_voto") for p in obs.proposals) or "mordeu" in obs.last_result or bool(obs.news)
        if urgent:
            return True
        ultima_chamada = self.last_call.get(pid)
        if (self.origin.get(pid) in ("falha_transporte", "falha_parse", "aguardando_llm")
                and ultima_chamada is not None and t > ultima_chamada):
            return True     # a decisão falhou: tenta de novo no turno seguinte, em vez de esperar dias parado
        plano = self.planejamento.planos.get(pid)
        if plano and plano.pausa is not None and obs.turnos_por_dia <= 1 and ultima_chamada != t:
            return True     # turno de um dia ou mais: esperar o intervalo faria a pessoa perder dias inteiros parada
        if ultima_chamada is not None and t - ultima_chamada < self.min_gap:
            return False
        if plano and plano.pausa is not None:
            return True
        offset = zlib.crc32(pid.encode()) % self.every
        return obs.salience >= self.salience or (t + offset) % self.every == 0

    def _between_calls(self, persona: Persona, obs: Observation, origin: str) -> Intent:
        self.origin[persona.pid] = origin
        self.stats[origin] += 1
        if origin == "plano":
            plano = self.planejamento.planos.get(persona.pid)
            etapa = plano.atual if plano else self.rotas[persona.pid]
            return etapa.model_copy(update={"pensamento": "", "perigo": self.last_danger.get(persona.pid)})
        if obs.cenario != "surto":
            it = self.routine.decide(persona, obs)
        else:
            it = self.routine._routine(persona, obs, self.routine._st(persona))
        it.perigo = self.last_danger.get(persona.pid)
        return it

    def _wait_for_model(self, pid: str, origin: str) -> Intent:
        self.origin[pid] = origin
        self.stats[origin] += 1
        return Intent(acao="esperar", perigo=self.last_danger.get(pid))

    def decide(self, persona: Persona, obs: Observation) -> Intent:
        pid = persona.pid
        if not self._should_call(persona, obs):
            if self.origin.get(pid) in ("falha_transporte", "falha_parse", "aguardando_llm"):
                return self._wait_for_model(pid, "aguardando_llm")
            plano = self.planejamento.planos.get(pid)
            if plano:
                if plano.pausa is not None:
                    return self._wait_for_model(pid, "plano_pausado")
                return self._between_calls(persona, obs, "plano")
            rota = self.rotas.get(pid)
            if rota and obs.inside != rota.destino:
                return self._between_calls(persona, obs, "plano")
            it = self._between_calls(persona, obs, "rotina")
            if obs.cenario == "surto" or it.acao in ROTINA_PERMITIDA:
                return it
            # a rotina queria um ato que não é rotina: quem decide é a pessoa (o modelo), se houver orçamento
            self.stats["rotina"] -= 1
            day = obs.tick // max(1, obs.turnos_por_dia)
            if self.calls_today.get((pid, day), 0) >= self.max_calls_per_day:
                self.stats["rotina"] += 1
                return Intent(acao="esperar", pensamento="(sem decisão do modelo neste turno)",
                              perigo=self.last_danger.get(pid))
        system, schema, version = self.system_prompt(persona, obs)
        prompt = self.planejamento.contexto(pid) + render(obs, "")
        seed = (self.seed * 1_000_003 + obs.tick * 131 + zlib.crc32(pid.encode())) % 2**31
        params = {"model": self.model_tag, "seed": seed, "temperature": self.temperature,
                  "prompt_version": version, "schema_version": 2}
        key = hashlib.sha256(json.dumps([params, system, prompt], ensure_ascii=False).encode()).hexdigest()
        self.last_call[pid] = obs.tick
        day = obs.tick // max(1, obs.turnos_por_dia)
        self.calls_today[(pid, day)] = self.calls_today.get((pid, day), 0) + 1
        text = self.log.cached_response(key)
        from_cache = text is not None
        in_tok = out_tok = None
        error = None
        t0 = time.monotonic()
        if not from_cache:
            try:
                text, in_tok, out_tok = _call(self.client, system, prompt, seed, schema)
            except LookupError:
                raise
            except Exception as e:  # transporte: rede, timeout, servidor fora do ar
                error = f"{type(e).__name__}: {e}"[:300]
        latency = int((time.monotonic() - t0) * 1000)
        full_prompt = f"{system}\n---\n{prompt}"
        if error is not None:
            self.log.log_llm(obs.tick, pid, key, self.model_tag, full_prompt, None, transport_ok=False,
                             parsed_ok=False, error=error, params=params, latency_ms=latency)
            self.planejamento.pausar(pid, obs.tick, "A decisão do habitante ficou indisponível.")
            return self._wait_for_model(pid, "falha_transporte")
        if text is None:
            text = ""  # resposta vazia é inválida, mas pode ser reproduzida pelo cache
        try:
            decisao = DecisaoLLM.model_validate(extract_json(text))
            intent = Intent.model_validate(decisao.model_dump(exclude={"plano"}))
            if obs.acoes and intent.acao not in obs.acoes:
                raise ValueError("ação fora deste mundo")
            self.planejamento.validar(pid, decisao, intent, obs.acoes)
            ok = True
        except (ValidationError, ValueError, json.JSONDecodeError, TypeError) as e:
            intent, ok, error = None, False, f"{type(e).__name__}"[:300]
        self.log.log_llm(obs.tick, pid, key, self.model_tag, full_prompt, text, transport_ok=True, parsed_ok=ok,
                         from_cache=from_cache, error=error, params=params, latency_ms=latency,
                         in_tok=in_tok, out_tok=out_tok)
        if not ok:
            self.planejamento.pausar(pid, obs.tick, "A decisão do habitante ficou incompleta ou inválida.")
            return self._wait_for_model(pid, "falha_parse")
        origin = "cache" if from_cache else "llm"
        self.origin[pid] = origin
        self.stats[origin] += 1
        if intent.perigo is not None:
            self.last_danger[pid] = intent.perigo
        self.planejamento.registrar_decisao(pid, obs.tick, decisao, intent)
        if intent.acao == "ir_para" and pid not in self.planejamento.planos:
            self.rotas[pid] = intent
        else:
            self.rotas.pop(pid, None)
        return intent

    def receber_resultado(self, pid: str, tick: int, estado: EstadoAcao, texto: str) -> None:
        self.planejamento.registrar_resultado(pid, tick, estado, texto)
        if estado != "em_andamento" and self.origin.get(pid) not in (
            "falha_transporte", "falha_parse", "aguardando_llm"
        ):
            self.rotas.pop(pid, None)

    # ------------------------------------------------------------ reflexão (Park et al., 2023)
    def deve_refletir(self, pid: str, tick: int, turnos_por_dia: int) -> bool:
        """Mais ou menos a cada `reflexao_dias` dias por pessoa, com deslocamento para não refletirem todos juntos."""
        periodo = max(1, round(self.reflexao_dias * max(1, turnos_por_dia)))
        return tick > 0 and (tick + zlib.crc32(pid.encode()) % periodo) % periodo == 0

    def refletir(self, persona: Persona, lembrancas: list[str], obs: Observation) -> list[str]:
        """O modelo relê as lembranças e tira conclusões próprias. Devolve [] se não for hora ou se falhar."""
        if len(lembrancas) < 3 or not self.deve_refletir(persona.pid, obs.tick, obs.turnos_por_dia):
            return []
        system = REFLEXAO_TEMPLATE.format(persona=persona.describe(),
                                          enquadramento=ENQUADRAMENTO if self.enquadramento else "",
                                          schema=json.dumps(REFLEXAO_SCHEMA, ensure_ascii=False))
        prompt = f"{obs.time_text}.\nSuas lembranças:\n" + "\n".join(f"- {m}" for m in lembrancas)
        seed = (self.seed * 1_000_003 + obs.tick * 137 + zlib.crc32(persona.pid.encode()) + 7) % 2**31
        params = {"model": self.model_tag, "seed": seed, "temperature": self.temperature,
                  "prompt_version": REFLEXAO_VERSION, "tipo": "reflexao"}
        key = hashlib.sha256(json.dumps([params, system, prompt], ensure_ascii=False).encode()).hexdigest()
        text = self.log.cached_response(key)
        from_cache, error, in_tok, out_tok, transporte_ok = text is not None, None, None, None, True
        t0 = time.monotonic()
        if not from_cache:
            try:
                text, in_tok, out_tok = _call(self.client, system, prompt, seed, REFLEXAO_SCHEMA)
            except LookupError:
                raise
            except Exception as e:
                error, transporte_ok = f"{type(e).__name__}: {e}"[:300], False
        latency = int((time.monotonic() - t0) * 1000)
        out: list[str] = []
        if error is None:
            try:
                data = extract_json(text)
                out = [str(c).strip()[:240] for c in (data.get("conclusoes") or []) if str(c).strip()][:3]
            except (ValueError, json.JSONDecodeError, TypeError, AttributeError) as e:
                error = type(e).__name__
        self.log.log_llm(obs.tick, persona.pid, key, self.model_tag, f"{system}\n---\n{prompt}", text,
                         transport_ok=transporte_ok, parsed_ok=error is None,
                         from_cache=from_cache, error=error, params=params, latency_ms=latency,
                         in_tok=in_tok, out_tok=out_tok)
        return out
