"""Intenção tipada que qualquer cérebro (regras ou LLM) devolve. O motor valida."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Action = Literal[
    "ir_para", "mover", "falar", "gritar", "trancar_porta", "destrancar_porta", "barricar",
    "atacar", "fugir", "propor_regra", "votar", "esperar",
    # sociedade
    "trabalhar", "comprar", "vender", "dar", "roubar", "forcar_porta", "projeto", "acao_livre",
]

ACTION_HELP = {
    "ir_para": "ir_para (destino)",
    "mover": "mover (direcao)",
    "falar": "falar (texto, alvo opcional)",
    "gritar": "gritar (texto)",
    "trancar_porta": "trancar_porta (porta ou portão ao alcance)",
    "destrancar_porta": "destrancar_porta",
    "barricar": "barricar",
    "atacar": "atacar (alvo)",
    "fugir": "fugir (alvo)",
    "propor_regra": "propor_regra (texto, procedimento: maioria|unanimidade|decreto)",
    "votar": "votar (proposta_id, voto: sim|nao|abstencao)",
    "esperar": "esperar",
    "trabalhar": "trabalhar (no seu local de trabalho; recebe salário)",
    "comprar": "comprar (item, quantidade; dentro de um mercado)",
    "vender": "vender (item, quantidade; dentro de um mercado)",
    "dar": "dar (alvo, item, quantidade)",
    "roubar": "roubar (alvo, item; sem alvo, rouba do mercado onde está)",
    "forcar_porta": "forcar_porta (forçar uma porta ou portão fechado ao alcance)",
    "projeto": "projeto (texto para começar um projeto aqui, ou proposta_id de um projeto para ajudar)",
    "acao_livre": "acao_livre (texto: qualquer outra coisa que você queira fazer; o mundo registra e quem estiver perto vê)",
}


class Intent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    pensamento: str = Field("", max_length=400, description="Privado; vai só para o registro.")
    acao: Action = "esperar"
    destino: str | None = Field(None, description="Nome de um lugar, para ir_para.")
    direcao: Literal["N", "S", "L", "O", "NE", "NO", "SE", "SO"] | None = None
    alvo: str | None = Field(None, description="Nome ou descrição visível de alguém.")
    texto: str | None = Field(None, max_length=400, description="Fala, grito ou texto da regra.")
    procedimento: Literal["maioria", "unanimidade", "decreto"] | None = None
    proposta_id: str | None = Field(None, description="Id de proposta (p001) ou de projeto (j001).")
    item: Literal["comida", "dinheiro"] | None = None
    quantidade: float | None = Field(None, ge=0.0, le=100000.0)
    voto: Literal["sim", "nao", "abstencao"] | None = None
    perigo: float | None = Field(None, ge=0.0, le=1.0,
                                 description="Quão perigosa você acha que a cidade está agora (0 a 1).")


def intent_json_schema(acoes: list[str] | tuple[str, ...] | None = None) -> dict:
    """Esquema JSON da intenção; com `acoes`, o campo acao só aceita as ações deste universo."""
    schema = Intent.model_json_schema()
    if acoes:
        schema["properties"]["acao"]["enum"] = list(acoes)
    if not acoes or not {"comprar", "vender", "dar", "roubar"} & set(acoes):
        for k in ("item", "quantidade"):
            schema["properties"].pop(k, None)
    return schema
