"""Fotografia completa e segura do estado de uma simulação, em JSON (sem pickle: abrir um arquivo não executa nada).

Guarda o grafo inteiro de objetos, inclusive quando dois lugares apontam para a mesma coisa (um filho é o mesmo
registro para os dois pais). Só aceita as classes da lista: qualquer outra coisa é erro, e não perda silenciosa.
Assim, um sistema novo entra no checkpoint sozinho, sem código a mais.
"""
from __future__ import annotations

import random

from .arbitro import ArbitroRegras
from .brains.mock import MockBrain
from .engine import Proposal, Simulation
from .entities import Person
from .intent import Intent
from .perception import Heard, Memory
from .vida import CicloVida
from .world import Building, World

CLASSES = {c.__name__: c for c in (ArbitroRegras, MockBrain, Proposal, Person, Heard, Memory, CicloVida, Building, World)}
FORA = {"log", "cfg", "cenario_cls"}          # o registro é copiado à parte; a configuração vem do próprio registro


def _classes() -> dict:
    from . import world
    extra = {n: c for n, c in vars(world).items() if isinstance(c, type) and c.__module__ == world.__name__}
    return {**extra, **CLASSES}


def exportar(sim: Simulation) -> list:
    """Lista de nós; o nó 0 é a simulação. Contêineres e objetos viram referências {"r": número}."""
    nos: list = []
    vistos: dict[int, int] = {}
    vivos: list = []                          # segura os objetos: um id não pode ser reaproveitado no meio
    nomes = {c: n for n, c in _classes().items()}

    def ref(x):
        if x is None or isinstance(x, (bool, int, float, str)):
            return x
        if x is sim.cfg:
            return {"r": "cfg"}
        if id(x) in vistos:
            return {"r": vistos[id(x)]}
        i = vistos[id(x)] = len(nos)
        vivos.append(x)
        nos.append(None)
        nos[i] = no(x)
        return {"r": i}

    def pares(d):
        return [[ref(k), ref(v)] for k, v in d.items()]

    def no(x):
        if x is sim:
            return ["sim", pares({k: v for k, v in vars(x).items() if k not in FORA})]
        if x is sim.cenario:
            return ["cenario", pares(vars(x))]
        if type(x) is dict:
            return ["dict", pares(x)]
        if type(x) is list:
            return ["list", [ref(v) for v in x]]
        if type(x) is tuple:
            return ["tuple", [ref(v) for v in x]]
        if type(x) in (set, frozenset):
            return [type(x).__name__, [ref(v) for v in sorted(x, key=repr)]]
        if type(x) is bytes:
            return ["bytes", x.hex()]
        if type(x) is random.Random:
            v, valores, g = x.getstate()
            return ["rng", [v, list(valores), g]]
        if isinstance(x, Intent):
            return ["intent", x.model_dump(exclude_none=True)]
        if type(x) in nomes:
            return ["obj", nomes[type(x)], pares(vars(x))]
        raise ValueError(f"o checkpoint não sabe guardar {type(x).__name__}")

    ref(sim)
    return nos


def importar(sim: Simulation, nos: list) -> None:
    """Preenche uma simulação recém-montada (mesma configuração) com o estado guardado."""
    classes = _classes()
    feitos: dict[int, object] = {}

    def val(x):
        if not isinstance(x, dict):
            return x
        return sim.cfg if x["r"] == "cfg" else obj(x["r"])

    def obj(i):
        if i in feitos:
            return feitos[i]
        no = nos[i]
        tipo = no[0]
        if tipo in ("tuple", "frozenset"):    # imutáveis: precisam do conteúdo antes de existir
            x = feitos[i] = (tuple if tipo == "tuple" else frozenset)(val(v) for v in no[1])
            return x
        if tipo == "bytes":
            x = bytes.fromhex(no[1])
        elif tipo == "rng":
            x = random.Random()
            x.setstate((no[1][0], tuple(no[1][1]), no[1][2]))
        elif tipo == "intent":
            x = Intent(**no[1])
        elif tipo == "dict":
            x = {}
        elif tipo == "list":
            x = []
        elif tipo == "set":
            x = set()
        elif tipo == "sim":
            x = sim
        elif tipo == "cenario":
            x = object.__new__(sim.cenario_cls)
        elif tipo == "obj" and no[1] in classes:
            x = object.__new__(classes[no[1]])
        else:
            raise ValueError("Estado com um tipo desconhecido.")
        feitos[i] = x
        if tipo == "dict":
            x.update((val(k), val(v)) for k, v in no[1])
        elif tipo == "list":
            x.extend(val(v) for v in no[1])
        elif tipo == "set":
            x.update(val(v) for v in no[1])
        elif tipo in ("sim", "cenario", "obj"):
            for k, v in no[-1]:
                x.__dict__[k] = val(v)
        return x

    obj(0)
