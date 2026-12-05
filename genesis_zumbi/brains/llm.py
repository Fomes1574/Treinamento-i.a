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


def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(json)?|```$", "", text, flags=re.M).strip()
    m = re.search(r"\{.*\}", text, flags=re.S)
    return json.loads(m.group(0) if m else text)


# ---------------------------------------------------------------- clientes
class OllamaClient:
    def __init__(self, model: str, host: str | None = None, temperature: float = 0.7) -> None:
        self.model = model
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        self.temperature = temperature

    def complete(self, system: str, prompt: str, seed: int) -> tuple[str, int | None, int | None]:
        body = {"model": self.model, "stream": False, "format": intent_json_schema(),
                "options": {"seed": seed, "temperature": self.temperature},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        req = urllib.request.Request(f"{self.host}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read())
        return data["message"]["content"], data.get("prompt_eval_count"), data.get("eval_count")


class OpenAICompatClient:
    """Qualquer servidor /v1/chat/completions (vLLM, LM Studio, llama.cpp server, OpenRouter...)."""

    def __init__(self, model: str, base_url: str | None = None, temperature: float = 0.7) -> None:
        self.model = model
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "http://localhost:8000/v1")
        self.key = os.environ.get("OPENAI_API_KEY", "nao-usado")
        self.temperature = temperature

    def complete(self, system: str, prompt: str, seed: int):
        body = {"model": self.model, "temperature": self.temperature, "seed": seed,
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "Intent", "schema": intent_json_schema()}},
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

    def complete(self, system: str, prompt: str, seed: int):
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
class LLMBrain:
    def __init__(self, client, log, seed: int, every: int = 6, salience: float = 0.6,
                 model_tag: str | None = None) -> None:
        self.client = client
        self.log = log
        self.seed = seed
        self.every = every
        self.salience = salience
        self.model_tag = model_tag or getattr(client, "model", "llm")
        self.name = f"llm:{self.model_tag}"
        self.routine = MockBrain(seed)
        self.plans: dict[str, Intent] = {}
        self.last_danger: dict[str, float] = {}
        self.calls = 0
        self.failures = 0

    def _should_call(self, persona: Persona, obs: Observation) -> bool:
        offset = zlib.crc32(persona.pid.encode()) % self.every
        return (obs.salience >= self.salience or any(not p.get("meu_voto") for p in obs.proposals)
                or (obs.tick + offset) % self.every == 0)

    def decide(self, persona: Persona, obs: Observation) -> Intent:
        if not self._should_call(persona, obs):
            plan = self.plans.get(persona.pid)
            if plan and plan.acao == "ir_para" and obs.inside != plan.destino and "trancada" not in obs.last_result:
                return plan.model_copy(update={"pensamento": "(seguindo o plano)",
                                               "perigo": self.last_danger.get(persona.pid)})
            it = self.routine._routine(persona, obs, self.routine._st(persona))
            it.perigo = self.last_danger.get(persona.pid)
            return it
        system = SYSTEM_TEMPLATE.format(persona=persona.describe(),
                                        schema=json.dumps(intent_json_schema(), ensure_ascii=False))
        prompt = render(obs, "")
        seed = (self.seed * 1_000_003 + obs.tick * 131 + zlib.crc32(persona.pid.encode())) % 2**31
        key = hashlib.sha256(f"{self.model_tag}|{seed}|{system}|{prompt}".encode()).hexdigest()
        text = self.log.cached_response(key)
        t0 = time.monotonic()
        in_tok = out_tok = None
        from_cache = text is not None
        if not from_cache:
            try:
                text, in_tok, out_tok = self.client.complete(system, prompt, seed)
            except LookupError:
                raise
            except Exception as e:  # rede, timeout: o agente hesita neste turno
                text = json.dumps({"acao": "esperar", "pensamento": f"(falha do LLM: {type(e).__name__})"})
        self.calls += 1
        try:
            intent = Intent.model_validate(extract_json(text))
            ok = True
        except (ValidationError, ValueError, json.JSONDecodeError):
            intent, ok = Intent(acao="esperar", pensamento="(resposta inválida do LLM)"), False
            self.failures += 1
        if not from_cache:
            self.log.log_llm(obs.tick, persona.pid, key, self.model_tag, f"{system}\n---\n{prompt}", text, ok,
                             int((time.monotonic() - t0) * 1000), in_tok, out_tok)
        if intent.perigo is not None:
            self.last_danger[persona.pid] = intent.perigo
        self.plans[persona.pid] = intent
        return intent
