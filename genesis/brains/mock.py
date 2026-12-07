"""Cérebro por regras (sem LLM). Lê apenas a Observation — os mesmos dados que o LLM recebe.

Serve para testes, para rodar sem GPU e como condição de ablação "sem LLM".
Ele reage a pistas sensoriais (palavras das descrições), não a rótulos ocultos:
por isso a condição experimental (fenótipo visível x controle) muda seu comportamento.
"""
from __future__ import annotations

import random
import zlib

from ..intent import Intent
from ..perception import Observation
from . import Persona

CUES = {  # pista na descrição -> aumento de perigo
    "avança de boca aberta": 0.25, "não responde": 0.05, "cambaleia": 0.05,
    "pele acinzentada": 0.05, "olhar vidrado": 0.05,
    "agressivo": 0.15, "doente": 0.03,
    "caído no chão, imóvel": 0.15, "ferida de mordida": 0.08,
}
THREAT_CUES = ("avança de boca aberta", "agressivo")
WARN_WORDS = ("socorro", "perigo", "corram", "fujam", "atacando", "mordeu", "mordendo",
              "tranquem", "cuidado", "escondam")
RULE_TEMPLATES = [
    "Ninguém abre a porta sem que todos aqui concordem.",
    "Ninguém sai sozinho; só em dupla.",
    "A comida é dividida igualmente entre todos.",
    "Fazemos turnos de vigia na porta durante a noite.",
]
RULE_WOUNDED = "Quem tiver ferida de mordida fica separado dos outros."
RULE_SILENCE = "Ninguém grita aqui dentro; o barulho atrai quem está lá fora."


def is_warning(text: str | None) -> bool:
    t = (text or "").lower()
    return any(w in t for w in WARN_WORDS)


class MockBrain:
    name = "mock"

    def __init__(self, seed: int) -> None:
        self.seed = seed
        self.state: dict[str, dict] = {}

    def _st(self, persona: Persona) -> dict:
        if persona.pid not in self.state:
            r = random.Random(self.seed * 7919 + zlib.crc32(persona.pid.encode()))
            self.state[persona.pid] = {
                "rng": r, "danger": 0.0, "warn_cd": 0, "threats": set(), "tried": set(),
                "evening": None, "spot": r.randint(0, 99), "shelter": None,
            }
        return self.state[persona.pid]

    # --- avaliação do perigo a partir da percepção -------------------------
    def update_danger(self, persona: Persona, obs: Observation, st: dict) -> None:
        t = persona.traits
        credulity = 1.0 - 0.6 * t["ceticismo"]
        d = st["danger"] * 0.995
        for v in obs.visible:
            prox = 1.0 / (1.0 + v.distance / 3.0)
            for cue, w in CUES.items():
                if cue in v.description:
                    d += w * prox * 0.5
            if any(c in v.description for c in THREAT_CUES):
                st["threats"].add(v.ref)
        for w in obs.witnessed:
            if "mordeu" in w:
                d += 0.5
                st["threats"].add(w.split(" mordeu ")[0])
            elif "atacou" in w or "arrombada" in w or "se levantou" in w:
                d += 0.25
        for h in obs.heard:
            if h.kind == "batidas":
                d += 0.2
            elif is_warning(h.text):
                d += (0.3 if h.kind == "grito" else 0.25) * credulity
        st["danger"] = max(0.0, min(1.0, d))

    # --- decisão -------------------------------------------------------------
    def decide(self, persona: Persona, obs: Observation) -> Intent:
        st = self._st(persona)
        if obs.cenario != "surto":
            from ..cenarios import get
            from .mock_sociedade import decidir
            return decidir(persona, obs, st, getattr(get(obs.cenario), "REGRAS_MOCK", ()))
        self.update_danger(persona, obs, st)
        it = self._react(persona, obs, st) or self._routine(persona, obs, st)
        it.perigo = round(st["danger"], 2)
        st["warn_cd"] = max(0, st["warn_cd"] - 1)
        return it

    def _react(self, persona: Persona, obs: Observation, st: dict) -> Intent | None:
        t, r, danger = persona.traits, st["rng"], st["danger"]
        threats = [v for v in obs.visible if v.ref in st["threats"] and "imóvel" not in v.description]
        threats.sort(key=lambda v: v.distance)
        others = [v for v in obs.visible if v.ref not in st["threats"] and "imóvel" not in v.description]
        near = threats[0] if threats else None

        if near and near.distance <= 1 and t["coragem"] > 0.7 and danger > 0.4:
            return Intent(acao="atacar", alvo=near.ref, pensamento=f"Vou me defender de {near.ref}.")
        if near and near.distance <= 4 and danger >= 0.3:
            if (st["warn_cd"] == 0 and t["sociabilidade"] > 0.5 and near.distance >= 2 and r.random() < 0.5
                    and danger - st.get("warned_at", 0.0) >= 0.15):
                st["warn_cd"], st["warned_at"] = 12, danger
                return Intent(acao="gritar", texto=self._warning(obs, near.description),
                              pensamento="Preciso avisar os outros.")
            return Intent(acao="fugir", alvo=near.ref, pensamento=f"Preciso me afastar de {near.ref}.")
        sheltered = bool(obs.inside) and "trancada" in (obs.door_note or "")
        news = danger - st.get("warned_at", 0.0) >= 0.15
        if (danger >= 0.3 and st["warn_cd"] == 0 and others and not sheltered and news
                and t["sociabilidade"] + r.random() * 0.5 > 0.6):
            st["warn_cd"], st["warned_at"] = 12, danger
            target = others[0].ref
            return Intent(acao="falar", alvo=target, texto=self._warning(obs, near.description if near else None),
                          pensamento=f"Vou avisar {target}.")
        if danger >= 0.45:
            return self._shelter(persona, obs, st)
        return None

    def _warning(self, obs: Observation, desc: str | None) -> str:
        what = f"alguém estranho ({desc.split(',')[0]}) atacando" if desc else "gente atacando e mordendo as pessoas"
        return f"Cuidado! Tem {what} perto da {obs.place.split(', perto da ')[-1]}! Entrem e tranquem as portas!"

    def _shelter(self, persona: Persona, obs: Observation, st: dict) -> Intent:
        t, r = persona.traits, st["rng"]
        if obs.inside:
            note = obs.door_note or ""
            if "aberta" in note and obs.can_lock:
                return Intent(acao="trancar_porta", pensamento="Vou trancar a porta.")
            if "arrombada" in note:
                return Intent(acao="ir_para", destino=self._other_place(persona, obs, st), pensamento="Aqui não é seguro.")
            if any(h.kind == "batidas" for h in obs.heard) and "barricada (2)" not in note:
                return Intent(acao="barricar", pensamento="Estão forçando a porta, vou barricar.")
            for h in obs.heard:
                if h.text.lower().startswith("abram") and "trancada" in note and h.source is None:
                    if t["sociabilidade"] > 0.6 and r.random() < 0.3:
                        return Intent(acao="destrancar_porta", pensamento="Tem alguém pedindo para entrar.")
            if "trancada" in note and not any(h.text.lower().startswith("abram") for h in obs.heard):
                pass
            institution = self._institutions(persona, obs, st)
            if institution:
                return institution
            return Intent(acao="esperar", pensamento="Melhor ficar aqui dentro.")
        if obs.last_result.startswith("A porta") and "trancada" in obs.last_result:
            st["tried"].add(st["shelter"])
            if r.random() < 0.5:
                return Intent(acao="gritar", texto=f"Abram a porta, por favor! Sou {persona.name}!",
                              pensamento="Preciso entrar.")
            st["shelter"] = self._other_place(persona, obs, st)
        if st["shelter"] is None or st["shelter"] in st["tried"]:
            st["shelter"] = persona.home if persona.home not in st["tried"] else self._other_place(persona, obs, st)
        return Intent(acao="ir_para", destino=st["shelter"], pensamento=f"Vou me abrigar na {st['shelter']}.")

    def _other_place(self, persona: Persona, obs: Observation, st: dict) -> str:
        options = [p for p in obs.places if p != "rua" and p not in st["tried"]]
        if not options:
            st["tried"].clear()
            options = [p for p in obs.places if p != "rua"]
        return st["rng"].choice(options)

    def _institutions(self, persona: Persona, obs: Observation, st: dict) -> Intent | None:
        t, r = persona.traits, st["rng"]
        companions = [v for v in obs.visible if v.ref not in st["threats"] and "imóvel" not in v.description]
        for p in obs.proposals:
            if not p.get("meu_voto"):
                p_yes = 0.55 + 0.3 * (t["cautela"] - 0.5) + 0.2 * (st["danger"] - 0.5)
                if persona.name in p["texto"] and p["autor"] != persona.name:
                    p_yes -= 0.2 * t["ceticismo"]
                vote = "sim" if r.random() < p_yes else ("nao" if r.random() < 0.8 else "abstencao")
                return Intent(acao="votar", proposta_id=p["id"], voto=vote,
                              pensamento=f"Sobre a proposta de {p['autor']}, voto {vote}.")
        if companions and "trancada" in (obs.door_note or "") and r.random() < 0.04 * (0.3 + t["lideranca"]):
            existing = {p["texto"] for p in obs.proposals} | {x["texto"] for x in obs.rules}
            pool = list(RULE_TEMPLATES)
            if any("ferida de mordida" in v.description for v in companions):
                pool.insert(0, RULE_WOUNDED)
            if any(h.kind == "batidas" for h in obs.heard):
                pool.insert(0, RULE_SILENCE)
            if t["lideranca"] > 0.8:
                pool.append(f"{persona.name} fica com a chave e decide quem entra.")
            pool = [x for x in pool if x not in existing]
            if pool:
                text = pool[0] if r.random() < 0.6 else r.choice(pool)
                proc = "decreto" if t["lideranca"] > 0.85 else ("unanimidade" if t["cautela"] > 0.8 else "maioria")
                return Intent(acao="propor_regra", texto=text, procedimento=proc,
                              pensamento="Precisamos de regras para sobreviver aqui.")
        return None

    # --- rotina diária -------------------------------------------------------
    def _routine(self, persona: Persona, obs: Observation, st: dict) -> Intent:
        hour = int(obs.time_text.split("por volta das ")[1].split("h")[0])
        r = st["rng"]
        if hour >= 22 or hour < 7:
            dest = persona.home
        elif 8 <= hour < 17 and persona.workplace:
            dest = persona.workplace
        elif 17 <= hour < 21:
            if st["evening"] is None or st["evening"][0] != obs.tick // 144:
                st["evening"] = (obs.tick // 144, r.choice(["Padaria São Jorge", "Mercearia Central",
                                                             "Igreja Matriz", "rua", persona.home]))
            dest = st["evening"][1]
        else:
            dest = persona.home
        if obs.inside == dest:
            if r.random() < 0.15:
                return Intent(acao="mover", direcao=r.choice(["N", "S", "L", "O"]), pensamento="Rotina.")
            return Intent(acao="esperar", pensamento="Rotina.")
        if obs.last_result.startswith("A porta") and "trancada" in obs.last_result:
            if obs.inside or (obs.door_note and "você tem a chave" in obs.door_note):
                return Intent(acao="destrancar_porta", pensamento="Vou abrir a porta.")
            return Intent(acao="esperar", pensamento="Está fechado.")
        return Intent(acao="ir_para", destino=dest, pensamento=f"Indo para {dest}.")
