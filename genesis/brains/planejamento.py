"""Objetivos e etapas escolhidos pelo habitante durante uma execução."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

from ..intent import EstadoAcao, Intent, intent_json_schema

AcaoPlanejada = Literal["ir_para", "mover", "esperar", "trabalhar", "comprar", "vender", "pegar"]
ACOES_PLANEJADAS = frozenset(get_args(AcaoPlanejada))


class EtapaPlano(BaseModel):
    model_config = ConfigDict(extra="forbid")

    acao: AcaoPlanejada
    destino: str | None = None
    direcao: Literal["N", "S", "L", "O", "NE", "NO", "SE", "SO"] | None = None
    item: Literal["comida", "dinheiro", "pedra"] | None = None
    quantidade: float | None = Field(None, ge=0.0, le=100000.0)


class PropostaPlano(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    objetivo: str = Field(min_length=1, max_length=160)
    etapas: list[EtapaPlano] = Field(max_length=3)


class DecisaoLLM(Intent):
    plano: PropostaPlano | Literal["retomar", "abandonar"] | None = None


def esquema_decisao(acoes: list[str] | None, transporte: bool = False) -> dict:
    schema = intent_json_schema(acoes, transporte)
    planejamento = DecisaoLLM.model_json_schema()
    schema["properties"]["plano"] = planejamento["properties"]["plano"]
    schema["$defs"] = planejamento["$defs"]
    if acoes:
        schema["$defs"]["EtapaPlano"]["properties"]["acao"]["enum"] = sorted(ACOES_PLANEJADAS.intersection(acoes))
    return schema


INSTRUCAO_PLANO = (
    'Se quiser assumir um plano, inclua "plano": {"objetivo": "...", "etapas": [...]}. '
    'A ação deste turno vem no campo "acao" e é a primeira do plano. Em "etapas", escolha até três ações futuras '
    "do catálogo de etapas, com seus parâmetros. Cada ação será validada pelo mundo no turno de execução. "
    'Ao revisar, você pode substituir o plano, usar "plano": "abandonar" ou usar "plano": "retomar" '
    "repetindo a ação da etapa atual. Você também pode escolher só a ação do turno."
)


@dataclass
class PlanoAtivo:
    objetivo: str
    inicio: int
    etapas: tuple[Intent, ...]
    indice: int = 0
    pausa: str | None = None
    ignorado: bool = False

    @property
    def atual(self) -> Intent:
        return self.etapas[self.indice]


def motivo_curto(e: Exception) -> str:
    erros = e.errors() if hasattr(e, "errors") else []
    if erros:
        return f"{'.'.join(str(x) for x in erros[0]['loc'])} ({erros[0]['type']})"[:200]
    return (type(e).__name__ if isinstance(e, json.JSONDecodeError) else str(e) or type(e).__name__)[:200]


def _campos_acao(intent: Intent) -> dict:
    return intent.model_dump(exclude={"pensamento", "perigo"}, exclude_none=True)


class Planejamento:
    def __init__(self, log) -> None:
        self.log = log
        self.planos: dict[str, PlanoAtivo] = {}

    def contexto(self, pid: str) -> str:
        plano = self.planos.get(pid)
        if plano is None:
            return ""
        contexto = {
            "objetivo": plano.objetivo,
            "etapa_atual": plano.indice + 1,
            "etapas_restantes": [_campos_acao(i) for i in plano.etapas[plano.indice:]],
            "motivo_da_pausa": plano.pausa,
        }
        return "Seu plano atual: " + json.dumps(contexto, ensure_ascii=False) + "\n"

    def validar(self, pid: str, decisao: DecisaoLLM, intent: Intent, acoes: list[str]) -> None:
        proposta = decisao.plano
        if proposta is not None and "acao" not in decisao.model_fields_set:
            raise ValueError("decisão sobre o plano sem ação imediata")
        if isinstance(proposta, PropostaPlano):
            for etapa in (intent, *proposta.etapas):
                if etapa.acao not in ACOES_PLANEJADAS or (acoes and etapa.acao not in acoes):
                    raise ValueError("etapa fora do catálogo deste cenário")
                if etapa.acao == "ir_para" and not (etapa.destino or "").strip():
                    raise ValueError("etapa de deslocamento sem destino")
                if etapa.acao == "mover" and etapa.direcao is None:
                    raise ValueError("etapa de movimento sem direção")
        if proposta == "retomar":
            plano = self.planos.get(pid)
            if plano is None or _campos_acao(plano.atual) != _campos_acao(intent):
                raise ValueError("retomada sem a ação da etapa atual")

    def interpretar(self, pid: str, dados: dict, acoes: list[str]) -> tuple[DecisaoLLM, Intent, str | None]:
        """A ação escolhida vale por si. Um plano opcional malfeito é descartado, sem anular a decisão da pessoa."""
        if not isinstance(dados, dict):
            raise ValueError("a resposta não é um objeto")
        if isinstance(dados.get("pensamento"), str):
            dados = {**dados, "pensamento": dados["pensamento"][:400]}
        sem_plano = {k: v for k, v in dados.items() if k != "plano"}
        intent = Intent.model_validate(sem_plano)
        if acoes and intent.acao not in acoes:
            raise ValueError("ação fora deste mundo")
        if dados.get("plano") is not None and "acao" not in dados:
            raise ValueError("decisão sobre o plano sem ação imediata")
        try:
            decisao = DecisaoLLM.model_validate(dados)
            self.validar(pid, decisao, intent, acoes)
            return decisao, intent, None
        except ValueError as e:                         # inclui ValidationError
            return DecisaoLLM.model_validate(sem_plano), intent, f"plano descartado: {motivo_curto(e)}"

    def registrar_decisao(self, pid: str, tick: int, decisao: DecisaoLLM, intent: Intent) -> None:
        proposta = decisao.plano
        anterior = self.planos.get(pid)
        if isinstance(proposta, PropostaPlano):
            if anterior:
                self._evento(pid, tick, anterior, "substituido")
            etapas = (intent, *(Intent.model_validate(e.model_dump()) for e in proposta.etapas))
            plano = PlanoAtivo(proposta.objetivo, tick, etapas)
            self.planos[pid] = plano
            self._evento(pid, tick, plano, "iniciado", etapas=[_campos_acao(e) for e in etapas])
        elif anterior and proposta == "abandonar":
            self._evento(pid, tick, anterior, "abandonado")
            del self.planos[pid]
        elif anterior and proposta == "retomar" and anterior.pausa:
            anterior.pausa = None
            self._evento(pid, tick, anterior, "retomado")
        elif anterior and anterior.pausa and anterior.ignorado:
            self._evento(pid, tick, anterior, "abandonado", motivo="A pessoa seguiu fazendo outras coisas.")
            del self.planos[pid]
        elif anterior and _campos_acao(anterior.atual) != _campos_acao(intent):
            anterior.ignorado = anterior.pausa is not None     # segunda escolha diferente com o plano parado: larga o plano
            self.pausar(pid, tick, "Você escolheu outra ação neste turno.")

    def pausar(self, pid: str, tick: int, motivo: str) -> None:
        plano = self.planos.get(pid)
        if plano and plano.pausa is None:
            plano.pausa = motivo
            self._evento(pid, tick, plano, "pausado", motivo=motivo)

    def registrar_resultado(self, pid: str, tick: int, estado: EstadoAcao, texto: str) -> None:
        plano = self.planos.get(pid)
        if plano is None or plano.pausa is not None:
            return
        if estado == "bloqueada":
            self.pausar(pid, tick, texto)
        elif estado == "concluida":
            plano.indice += 1
            if plano.indice == len(plano.etapas):
                self._evento(pid, tick, plano, "concluido")
                del self.planos[pid]
            else:
                self._evento(pid, tick, plano, "avancou")

    def _evento(self, pid: str, tick: int, plano: PlanoAtivo, estado: str, **detalhes) -> None:
        if self.log.run_id is not None:
            self.log.emit(tick, pid, "plano", {
                "estado": estado, "objetivo": plano.objetivo, "inicio": plano.inicio,
                "etapas_concluidas": plano.indice, "total_etapas": len(plano.etapas), **detalhes,
            }, status="engine", visible_to=[pid])
