"""Cérebros: recebem (persona, observação) e devolvem uma Intent.

Nenhum cérebro tem acesso ao estado do mundo; só à Observation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..intent import Intent
from ..perception import Observation


@dataclass(frozen=True)
class Persona:
    pid: str
    name: str
    age: int
    job: str
    home: str            # nome da casa
    workplace: str | None
    traits: dict
    retrato: str = ""     # psique completa (disposição, passado, família); vazio = descrição antiga
    profissao: str = ""   # profissão no gênero da pessoa (job continua a chave interna)

    def describe(self) -> str:
        if self.retrato:
            work = f"trabalha em {self.workplace}" if self.workplace else "não trabalha fora"
            return (f"Você é {self.name}, {self.age} anos, {self.profissao or self.job}, mora em {self.home} e {work}. "
                    f"{self.retrato}")
        t = self.traits

        def lvl(v: float, lo: str, hi: str) -> str | None:
            return hi if v >= 0.7 else (lo if v <= 0.3 else None)

        words = [w for w in (
            lvl(t["coragem"], "medroso(a)", "corajoso(a)"),
            lvl(t["cautela"], "impulsivo(a)", "cauteloso(a)"),
            lvl(t["sociabilidade"], "reservado(a)", "sociável"),
            lvl(t["lideranca"], "prefere seguir os outros", "gosta de liderar"),
            lvl(t["ceticismo"], "crédulo(a)", "cético(a)"),
        ) if w]
        work = f"trabalha em {self.workplace}" if self.workplace else "não trabalha fora"
        return (f"Você é {self.name}, {self.age} anos, {self.job}, mora em {self.home} e {work}. "
                f"Jeito: {', '.join(words) or 'equilibrado(a)'}.")


class Brain(Protocol):
    name: str

    def decide(self, persona: Persona, obs: Observation) -> Intent: ...
