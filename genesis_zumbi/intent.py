"""Intenção tipada que qualquer cérebro (regras ou LLM) devolve. O motor valida."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Action = Literal[
    "ir_para", "mover", "falar", "gritar", "trancar_porta", "destrancar_porta", "barricar",
    "atacar", "fugir", "propor_regra", "votar", "esperar",
]


class Intent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    pensamento: str = Field("", max_length=400, description="Privado; vai só para o registro.")
    acao: Action = "esperar"
    destino: str | None = Field(None, description="Nome de um lugar, para ir_para.")
    direcao: Literal["N", "S", "L", "O", "NE", "NO", "SE", "SO"] | None = None
    alvo: str | None = Field(None, description="Nome ou descrição visível de alguém.")
    texto: str | None = Field(None, max_length=400, description="Fala, grito ou texto da regra.")
    procedimento: Literal["maioria", "unanimidade", "decreto"] | None = None
    proposta_id: str | None = None
    voto: Literal["sim", "nao", "abstencao"] | None = None
    perigo: float | None = Field(None, ge=0.0, le=1.0,
                                 description="Quão perigosa você acha que a cidade está agora (0 a 1).")


def intent_json_schema() -> dict:
    return Intent.model_json_schema()
