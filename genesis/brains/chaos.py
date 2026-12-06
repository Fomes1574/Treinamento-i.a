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
        actions = obs.acoes or ACTIONS
        extra = {}
        if {"comprar", "vender", "dar", "roubar"} & set(actions):
            extra = {"item": r.choice(["comida", "dinheiro"]), "quantidade": r.choice([0, 1, 3, 50, 99999]),
                     "proposta_id": r.choice([p["id"] for p in obs.projects + obs.proposals] + ["j999", "p999"])}
        fields = dict(
            acao=r.choice(actions),
            destino=r.choice(obs.places + ["Lua", "rua"]),
            direcao=r.choice(["N", "S", "L", "O", "NE", "NO", "SE", "SO"]),
            alvo=r.choice(refs),
            texto=r.choice(["oi", "Cuidado! Socorro!", "Regra: todos dormem cedo.", ""]),
            procedimento=r.choice(["maioria", "unanimidade", "decreto"]),
            proposta_id=r.choice([p["id"] for p in obs.proposals] + ["p999"]),
            voto=r.choice(["sim", "nao", "abstencao"]),
            perigo=round(r.random(), 2),
        )
        fields.update(extra)
        return Intent(**fields)
