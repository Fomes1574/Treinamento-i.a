"""Catálogo de cenários.

Cenários embutidos são classes Python. Cenários do usuário são arquivos JSON na pasta `cenarios/`
na raiz do repositório (ou em GENESIS_CENARIOS). Um JSON herda de um cenário existente e troca
parâmetros, variantes, o texto do mundo, anúncios e eventos programados, sem escrever código:

    {"id": "seca", "nome": "Seca prolongada", "base": "escassez",
     "descricao": "A chuva parou.", "params": {"reserva_anos": 4},
     "variantes": {"com_racionamento": {"consumo_dia": 0.8}},
     "mundo": "Não chove há dois anos.",
     "anuncios": [{"turno": 365, "texto": "A Prefeitura pede economia de comida."}],
     "eventos": [{"turno": 730, "param": "inflacao_anual", "valor": 0.5}],
     "eventos_variante": {"com_racionamento": [{"turno": 365, "param": "consumo_dia", "valor": 0.7}]}}

    python -m genesis.cenarios          # lista o catálogo
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .base import Cenario

_REGISTRY: dict[str, type[Cenario]] = {}
_LOADED_JSON = False
ROOT = Path(__file__).resolve().parent.parent.parent
JSON_DIRS = [ROOT / "cenarios"]


def registrar(cls: type[Cenario]) -> type[Cenario]:
    _REGISTRY[cls.ID] = cls
    return cls


def _builtin() -> None:
    if _REGISTRY:
        return
    from .surto import Surto
    from .sociedade import Cidade, Escassez, Inflacao, Meteoro, Muro, Sociedade
    for cls in (Surto, Sociedade, Escassez, Meteoro, Inflacao, Muro, Cidade):
        registrar(cls)


def from_json(data: dict, origem: str = "") -> type[Cenario]:
    """Cria uma subclasse a partir de um dicionário (formato descrito acima)."""
    _builtin()
    for k in ("id", "base"):
        if not isinstance(data.get(k), str) or not data[k]:
            raise ValueError(f"cenário JSON {origem}: falta '{k}'")
    base = _REGISTRY.get(data["base"])
    if base is None:
        raise ValueError(f"cenário JSON {origem}: base desconhecida '{data['base']}'")
    params = dict(base.PARAMS)
    unknown = [k for k in data.get("params", {}) if k not in params and not k.startswith("x_")]
    if unknown:
        raise ValueError(f"cenário JSON {origem}: parâmetros desconhecidos para '{base.ID}': {', '.join(unknown)}")
    params.update(data.get("params", {}))
    variantes = {k: dict(v) for k, v in (data.get("variantes") or {"padrao": {}}).items()}
    for nome, v in variantes.items():
        bad = [k for k in v if k not in params]
        if bad:
            raise ValueError(f"cenário JSON {origem}: variante '{nome}' com parâmetros desconhecidos: {', '.join(bad)}")
    attrs = {
        "ID": data["id"], "NOME": data.get("nome", data["id"]), "DESCRICAO": data.get("descricao", ""),
        "CATEGORIA": data.get("categoria", base.CATEGORIA), "PARAMS": params,
        "VARIANTES": variantes, "VARIANTES_AJUDA": data.get("variantes_ajuda", {}),
        "VARIANTE_PADRAO": data.get("variante_padrao", next(iter(variantes))),
        "ORIGEM": origem or "json",
    }
    for key, attr in (("turnos", "TURNOS"), ("minutos_por_turno", "MINUTOS_POR_TURNO"),
                      ("duracao_proposta", "DURACAO_PROPOSTA"), ("llm_a_cada", "LLM_A_CADA")):
        if key in data:
            attrs[attr] = int(data[key])
    if "mundo" in data:
        attrs["MUNDO_EXTRA"] = str(data["mundo"])
    if "anuncios" in data:
        attrs["ANUNCIOS"] = tuple((int(a["turno"]), str(a["texto"])) for a in data["anuncios"])
    if "eventos" in data:
        attrs["EVENTOS"] = tuple((int(e["turno"]), str(e["param"]), e["valor"]) for e in data["eventos"])
        for _, k, _ in attrs["EVENTOS"]:
            if k not in params:
                raise ValueError(f"cenário JSON {origem}: evento muda parâmetro desconhecido '{k}'")
    if "eventos_variante" in data:
        ev = {}
        for nome, lst in data["eventos_variante"].items():
            if nome not in variantes:
                raise ValueError(f"cenário JSON {origem}: eventos_variante para variante inexistente '{nome}'")
            ev[nome] = tuple((int(e["turno"]), str(e["param"]), e["valor"]) for e in lst)
            for _, k, _ in ev[nome]:
                if k not in params:
                    raise ValueError(f"cenário JSON {origem}: evento muda parâmetro desconhecido '{k}'")
        attrs["EVENTOS_VARIANTE"] = ev
    if "regras_mock" in data:
        attrs["REGRAS_MOCK"] = tuple(data["regras_mock"])
    return type(f"CenarioJSON_{data['id']}", (base,), attrs)


def _load_json() -> None:
    global _LOADED_JSON
    if _LOADED_JSON:
        return
    _LOADED_JSON = True
    dirs = list(JSON_DIRS)
    if os.environ.get("GENESIS_CENARIOS"):
        dirs += [Path(d) for d in os.environ["GENESIS_CENARIOS"].split(os.pathsep)]
    for d in dirs:
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            cls = from_json(json.loads(f.read_text(encoding="utf-8")), str(f.name))
            registrar(cls)


def get(cid: str) -> type[Cenario]:
    _builtin()
    if cid not in _REGISTRY:
        _load_json()
    if cid not in _REGISTRY:
        raise ValueError(f"Cenário inválido: '{cid}' não existe (opções: {', '.join(catalogo_ids())})")
    return _REGISTRY[cid]


def catalogo_ids() -> list[str]:
    _builtin()
    _load_json()
    return list(_REGISTRY)


def catalogo() -> list[dict]:
    return [get(c).info() for c in catalogo_ids()]
