"""Cérebro caótico para testes: intenções aleatórias, muitas inválidas."""
from __future__ import annotations

import random
import typing

from ..intent import Action, Intent
from ..perception import Observation
from . import Persona

ACTIONS = list(typing.get_args(Action))


class ChaosBrain:
    name = "chaos"

    def __init__(self, seed: int) -> None:
        self.r = random.Random(seed)

    def decide(self, persona: Persona, obs: Observation) -> Intent:
        r = self.r
        refs = [v.ref for v in obs.visible] + ["Ninguém", "Fantasma"]
        return Intent(
            acao=r.choice(ACTIONS),
            destino=r.choice(obs.places + ["Lua", "rua"]),
            direcao=r.choice(["N", "S", "L", "O", "NE", "NO", "SE", "SO"]),
            alvo=r.choice(refs),
            texto=r.choice(["oi", "Cuidado! Socorro!", "Regra: todos dormem cedo.", ""]),
            procedimento=r.choice(["maioria", "unanimidade", "decreto"]),
            proposta_id=r.choice([p["id"] for p in obs.proposals] + ["p999"]),
            voto=r.choice(["sim", "nao", "abstencao"]),
            perigo=round(r.random(), 2),
        )
