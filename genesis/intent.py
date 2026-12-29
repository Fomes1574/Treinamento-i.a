"""Intenção tipada que qualquer cérebro (regras ou LLM) devolve. O motor valida."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EstadoAcao = Literal["concluida", "em_andamento", "bloqueada"]

Action = Literal[
    "ir_para", "mover", "falar", "gritar", "trancar_porta", "destrancar_porta", "barricar",
    "atacar", "fugir", "propor_regra", "votar", "esperar",
    # sociedade
    "trabalhar", "comprar", "vender", "dar", "roubar", "forcar_porta", "projeto", "acao_livre",
    # peças físicas genéricas (muros, chão, esconderijos, vigia)
    "danificar", "reforcar", "consertar", "arremessar", "pegar", "esconder", "vigiar",
    # convívio e justiça feita por pessoas
    "casar", "separar", "planejar_filhos", "prender", "soltar", "punir", "expulsar", "confiscar",
    # vida urbana (cada grupo só aparece se o sistema estiver ligado no cenário)
    "procurar_emprego", "pedir_demissao", "aposentar", "abrir_comercio", "abastecer", "definir_preco", "usar_agua",
    "mensagem", "publicar", "candidatar", "votar_em", "decretar", "desviar", "renunciar", "tomar_poder",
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
    "propor_regra": "propor_regra (texto, procedimento: maioria|unanimidade|decreto; só DENTRO de um prédio com outras pessoas, que votam; na rua, fale ou grite a ideia e chame todos para um lugar)",
    "votar": "votar (proposta_id, voto: sim|nao|abstencao)",
    "esperar": "esperar",
    "trabalhar": "trabalhar (no seu local de trabalho; recebe salário; item comida e quantidade: comprar na volta)",
    "comprar": "comprar (item, quantidade; destino opcional: o mercado ou a feira aonde ir; ou alvo: a pessoa perto de você que está oferecendo)",
    "vender": "vender (item, quantidade; no mercado ele compra; em outro lugar você oferece a quem está perto, que aceita ou não; na sua banca, atende os fregueses)",
    "dar": "dar (alvo, item, quantidade)",
    "roubar": "roubar (alvo, item; sem alvo, rouba do mercado onde está)",
    "forcar_porta": "forcar_porta (forçar uma porta ou portão fechado ao alcance)",
    "projeto": "projeto (texto para começar um projeto aqui, ou proposta_id de um projeto para ajudar)",
    "acao_livre": "acao_livre (texto: qualquer outra coisa que você queira fazer; um árbitro vê se aquilo muda algo físico, "
                  "o mundo decide se dá certo, e quem estiver perto vê)",
    "danificar": "danificar (quebrar ou cavar o muro ao seu lado, forçar portão ou porta ao alcance; barulhento; precisa estar junto ao muro: use ir_para com destino \"muro\")",
    "reforcar": "reforcar (reforçar ou aumentar o muro ao seu lado, ou o portão; custa material; precisa estar junto ao muro: use ir_para com destino \"muro\")",
    "consertar": "consertar (tapar um buraco no muro ao seu lado ou consertar um portão quebrado; custa material; precisa estar junto ao muro: use ir_para com destino \"muro\")",
    "arremessar": "arremessar (item: comida|dinheiro|pedra, quantidade, alvo opcional; por cima do muro ou em alguém perto)",
    "pegar": "pegar (o que está no chão perto de você, ou o que você escondeu aqui)",
    "esconder": "esconder (item, quantidade; guarda escondido no prédio onde você está; só dentro de um prédio)",
    "vigiar": "vigiar (ficar de guarda: você vê e pode impedir quem tenta quebrar, forçar ou roubar perto)",
    "casar": "casar (alvo: pedir alguém em casamento, ou aceitar o pedido que essa pessoa fez a você; só casa se os dois quiserem)",
    "separar": "separar (terminar o seu casamento; quem sai de casa é você)",
    "planejar_filhos": "planejar_filhos (quantidade: quantos filhos, no total, você quer ter; o casal só tem filhos se os dois quiserem)",
    "prender": "prender (alvo, quantidade opcional de dias: deter à força alguém perto; dá certo ou não conforme quem está em volta)",
    "soltar": "soltar (alvo: libertar alguém preso perto de você)",
    "punir": "punir (alvo, texto opcional dizendo como: castigar alguém perto)",
    "expulsar": "expulsar (alvo: pôr para fora do prédio onde vocês estão; perde a chave e não entra mais)",
    "confiscar": "confiscar (alvo, item, quantidade: tomar abertamente o que alguém carrega)",
    "procurar_emprego": "procurar_emprego (destino: o lugar onde quer trabalhar)",
    "pedir_demissao": "pedir_demissao (deixar o seu emprego)",
    "aposentar": "aposentar (parar de trabalhar e viver da aposentadoria, a partir da idade permitida)",
    "abrir_comercio": "abrir_comercio (montar uma banca de comida no prédio onde você está, com o seu dinheiro)",
    "abastecer": "abastecer (quantidade: comprar mercadoria dos produtores para a sua banca)",
    "definir_preco": "definir_preco (quantidade: preço em R$ da ração na sua banca)",
    "usar_agua": "usar_agua (quantidade: quantos litros por dia você pretende usar)",
    "mensagem": "mensagem (alvo: nome de alguém que você conhece, texto; chega pelo celular, a qualquer distância)",
    "publicar": "publicar (texto: publicar na internet)",
    "candidatar": "candidatar (texto opcional com a sua proposta; concorrer a governar a cidade)",
    "votar_em": "votar_em (alvo: nome do candidato, quando a votação estiver aberta)",
    "decretar": "decretar (só quem governa; medida e quantidade: imposto, auxilio, jornada, dias_de_trabalho, "
                "racionamento_agua, tarifa_agua, preco_maximo, internet (0 ou 1); ou medida lei com texto)",
    "desviar": "desviar (só quem governa; quantidade: pegar dinheiro do cofre público para si)",
    "renunciar": "renunciar (deixar o governo)",
    "tomar_poder": "tomar_poder (tentar governar à força; depende de quem está em volta)",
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
    item: Literal["comida", "dinheiro", "pedra", "carro"] | None = None
    quantidade: float | None = Field(None, ge=0.0, le=100000.0)
    voto: Literal["sim", "nao", "abstencao"] | None = None
    meio: Literal["a_pe", "carro", "onibus"] | None = Field(None, description="Como ir, em ir_para e trabalhar.")
    medida: Literal["imposto", "auxilio", "jornada", "dias_de_trabalho", "racionamento_agua", "tarifa_agua",
                    "preco_maximo", "internet", "lei"] | None = Field(None, description="Para decretar.")
    perigo: float | None = Field(None, ge=0.0, le=1.0,
                                 description="Quão perigosa você acha que a cidade está agora (0 a 1).")


def intent_json_schema(acoes: list[str] | tuple[str, ...] | None = None, transporte: bool = False) -> dict:
    """Esquema JSON da intenção; com `acoes`, o campo acao só aceita as ações deste universo."""
    schema = Intent.model_json_schema()
    if acoes:
        schema["properties"]["acao"]["enum"] = list(acoes)
    if not acoes or not {"comprar", "vender", "dar", "roubar", "arremessar", "esconder", "pegar", "confiscar", "planejar_filhos", "prender"} & set(acoes):
        for k in ("item", "quantidade"):
            schema["properties"].pop(k, None)
    if not transporte:
        schema["properties"].pop("meio", None)
    if acoes and "votar" not in acoes:
        schema["properties"].pop("voto", None)
        schema["properties"]["proposta_id"]["description"] = "Id de um projeto que já existe."
    if not acoes or "decretar" not in acoes:
        schema["properties"].pop("medida", None)
    return schema
