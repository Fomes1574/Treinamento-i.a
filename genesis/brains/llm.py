"""Cérebro com LLM (Ollama, API compatível com OpenAI ou Claude), com cache e replay.

Cognição em camadas: o LLM só é chamado quando a percepção é saliente, quando há
votação aberta ou a cada `every` turnos. Nos outros turnos o agente segue o plano
que o LLM escolheu (ex.: ir_para) ou a rotina do MockBrain.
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

from ..intent import Intent, intent_json_schema
from ..perception import Observation, render
from . import Persona
from .mock import MockBrain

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
em "Você vê" e em "Lugares conhecidos". Fale com suas próprias palavras; não repita frases de outras pessoas.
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


# ---------------------------------------------------------------- clientes
class OllamaClient:
    def __init__(self, model: str, host: str | None = None, temperature: float = 0.3,
                 num_ctx: int = 4096, num_predict: int = 384) -> None:
        self.model = model
        self.host = host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.temperature = temperature
        self.num_ctx = num_ctx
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
PROMPT_VERSION = 2          # surto (mantido para o cache antigo continuar válido)
PROMPT_VERSION_GERAL = 2    # demais cenários


class LLMBrain:
    """Cognição em camadas com orçamento por agente.

    Origem de cada decisão (em `self.origin[pid]`, gravada pelo motor no evento):
      llm | cache | plano | rotina | falha_transporte | falha_parse
    """

    def __init__(self, client, log, seed: int, every: int = 6, salience: float = 0.6,
                 model_tag: str | None = None, min_gap: int = 2, max_calls_per_day: int = 48,
                 temperature: float | None = None) -> None:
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
        self.routine = MockBrain(seed)
        self.plans: dict[str, Intent] = {}
        self.last_danger: dict[str, float] = {}
        self.last_call: dict[str, int] = {}
        self.calls_today: dict[tuple[str, int], int] = {}
        self.origin: dict[str, str] = {}
        self.stats = {"llm": 0, "cache": 0, "falha_transporte": 0, "falha_parse": 0, "plano": 0, "rotina": 0}

    def system_prompt(self, persona: Persona, obs: Observation) -> tuple[str, dict, int]:
        if obs.cenario == "surto":
            schema = intent_json_schema(obs.acoes or None)
            return (SYSTEM_TEMPLATE.format(persona=persona.describe(), schema=json.dumps(schema, ensure_ascii=False)),
                    schema, PROMPT_VERSION)
        from ..intent import ACTION_HELP
        acoes = obs.acoes or list(ACTION_HELP)
        schema = intent_json_schema(acoes)
        mundo = "Você vive numa cidade pequena. O que todos na cidade sabem aparece em \"O que todos sabem\"."
        system = SYSTEM_TEMPLATE_GERAL.format(
            persona=persona.describe(), mundo=mundo, duracao=duracao_turno(obs.turnos_por_dia),
            acoes="\n".join(f"- {ACTION_HELP.get(a, a)}" for a in acoes),
            schema=json.dumps(schema, ensure_ascii=False))
        return system, schema, PROMPT_VERSION_GERAL

    def _should_call(self, persona: Persona, obs: Observation) -> bool:
        pid, t = persona.pid, obs.tick
        day = t // max(1, obs.turnos_por_dia)
        if self.calls_today.get((pid, day), 0) >= self.max_calls_per_day:
            return False
        urgent = bool(obs.witnessed) or any(h.to_me or h.kind == "batidas" for h in obs.heard) \
            or any(not p.get("meu_voto") for p in obs.proposals) or "mordeu" in obs.last_result or bool(obs.news)
        if urgent:
            return True
        if t - self.last_call.get(pid, -99) < self.min_gap:
            return False
        offset = zlib.crc32(pid.encode()) % self.every
        return obs.salience >= self.salience or (t + offset) % self.every == 0

    def _fallback(self, persona: Persona, obs: Observation, origin: str) -> Intent:
        self.origin[persona.pid] = origin
        self.stats[origin] += 1
        plan = self.plans.get(persona.pid)
        if origin == "plano":
            return plan.model_copy(update={"pensamento": "(seguindo o plano)",
                                           "perigo": self.last_danger.get(persona.pid)})
        if obs.cenario != "surto":
            it = self.routine.decide(persona, obs)
        else:
            it = self.routine._routine(persona, obs, self.routine._st(persona))
        it.perigo = self.last_danger.get(persona.pid)
        return it

    def decide(self, persona: Persona, obs: Observation) -> Intent:
        pid = persona.pid
        if not self._should_call(persona, obs):
            plan = self.plans.get(pid)
            recusado = any(k in obs.last_result for k in ("trancada", "não conhece", "Não há caminho", "não é possível"))
            if plan and plan.acao == "ir_para" and obs.inside != plan.destino and not recusado:
                return self._fallback(persona, obs, "plano")
            return self._fallback(persona, obs, "rotina")
        system, schema, version = self.system_prompt(persona, obs)
        prompt = render(obs, "")
        seed = (self.seed * 1_000_003 + obs.tick * 131 + zlib.crc32(pid.encode())) % 2**31
        params = {"model": self.model_tag, "seed": seed, "temperature": self.temperature,
                  "prompt_version": version, "schema_version": 1}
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
            return self._fallback(persona, obs, "falha_transporte")
        try:
            intent = Intent.model_validate(extract_json(text))
            ok = True
            if obs.acoes and intent.acao not in obs.acoes:
                raise ValueError("ação fora deste mundo")
        except (ValidationError, ValueError, json.JSONDecodeError, TypeError) as e:
            intent, ok, error = None, False, f"{type(e).__name__}"[:300]
        self.log.log_llm(obs.tick, pid, key, self.model_tag, full_prompt, text, transport_ok=True, parsed_ok=ok,
                         from_cache=from_cache, error=error, params=params, latency_ms=latency,
                         in_tok=in_tok, out_tok=out_tok)
        if not ok:
            return self._fallback(persona, obs, "falha_parse")
        origin = "cache" if from_cache else "llm"
        self.origin[pid] = origin
        self.stats[origin] += 1
        if intent.perigo is not None:
            self.last_danger[pid] = intent.perigo
        self.plans[pid] = intent
        return intent
