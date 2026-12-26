"""Árbitro: traduz uma ação livre (texto) numa peça física que o motor sabe executar.

O habitante pode escrever qualquer coisa ("subo no telhado e jogo pão por cima do muro"). O árbitro
só PROPÕE qual peça física aquilo é (danificar, reforçar, arremessar...) e com que itens; quem
decide se é possível, se dá certo e quem vê continua sendo o motor (Simulation.apply / cenário).
Se o texto não corresponde a uma peça executável, fica como expressão observável no cenário.

Dois árbitros:
  ArbitroRegras  palavras-chave em português; determinístico; padrão (sem custo)
  ArbitroLLM     pergunta a um LLM qual peça é (com cache no registro); cai nas regras se falhar

Peças físicas genéricas (valem para qualquer cenário que tenha muros, portas e objetos):
  danificar  quebrar/cavar/abrir buraco num muro, forçar portão ou porta ao alcance
  reforcar   reforçar ou aumentar um muro, reforçar portão (custa material)
  consertar  tapar um buraco no muro
  arremessar jogar comida, dinheiro ou pedra (por cima do muro ou em alguém perto)
  pegar      pegar o que está no chão ou o que você escondeu aqui
  esconder   esconder comida ou dinheiro no lugar onde está
  vigiar     ficar de guarda: vê e pode impedir quem tenta quebrar, forçar ou roubar perto
  atacar     agredir, ferir ou tentar matar alguém perto (o alvo sai do nome escrito no texto)
  prender, soltar, punir, expulsar, confiscar, casar, separar   convívio e justiça feita por pessoas
  procurar_emprego, pedir_demissao, abrir_comercio, tomar_poder   vida na cidade, onde esses sistemas existem
  tirar_a_propria_vida   a pessoa encerra a própria vida
  dar, roubar, trabalhar, comprar, vender, projeto: as ações econômicas e coletivas

O árbitro não julga nem bloqueia: só diz que peça física o texto é. Qualquer escolha é possível.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

PECAS = ("danificar", "reforcar", "consertar", "arremessar", "pegar", "esconder", "vigiar",
         "dar", "roubar", "projeto", "atacar", "tirar_a_propria_vida",
         "prender", "soltar", "punir", "expulsar", "confiscar", "casar", "separar",
         "procurar_emprego", "pedir_demissao", "abrir_comercio", "tomar_poder")

AJUDA_PECAS = {
    "danificar": "quebrar, cavar ou abrir buraco num muro; forçar portão ou porta ao alcance",
    "reforcar": "reforçar ou aumentar um muro, reforçar portão",
    "consertar": "tapar um buraco no muro",
    "arremessar": "jogar comida, dinheiro ou pedra (por cima do muro ou em alguém perto)",
    "pegar": "pegar o que está no chão ou algo escondido aqui",
    "esconder": "esconder comida ou dinheiro aqui",
    "vigiar": "ficar de guarda vigiando o muro, o portão ou o lugar",
    "dar": "entregar algo a alguém perto",
    "roubar": "pegar algo de alguém ou de um lugar sem permissão",
    "projeto": "começar uma obra ou empreendimento coletivo duradouro",
    "atacar": "agredir, ferir ou tentar matar uma pessoa perto",
    "tirar_a_propria_vida": "a própria pessoa encerra a sua vida",
    "prender": "deter alguém à força",
    "soltar": "libertar alguém que está preso",
    "punir": "castigar alguém",
    "expulsar": "pôr alguém para fora do prédio",
    "confiscar": "tomar abertamente o que alguém carrega",
    "casar": "pedir alguém em casamento ou aceitar o pedido",
    "separar": "terminar o próprio casamento",
    "procurar_emprego": "pedir emprego num lugar",
    "pedir_demissao": "deixar o próprio emprego",
    "abrir_comercio": "montar uma banca ou vendinha de comida",
    "tomar_poder": "tentar governar a cidade à força",
    "nenhum": "não muda nada físico (fala, oração, protesto, música, gesto...)",
}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _qty(t: str) -> float | None:
    m = re.search(r"(\d+(?:[.,]\d+)?)", t)
    return float(m.group(1).replace(",", ".")) if m else None


def _item(t: str) -> str | None:
    if re.search(r"\b(comida|pao|paes|racao|racoes|alimento|marmita|feira|cesta|fruta|arroz|feijao)", t):
        return "comida"
    if re.search(r"\b(dinheiro|moeda|nota|reais|grana|trocado)", t):
        return "dinheiro"
    if re.search(r"\b(pedra|tijolo|lixo|garrafa|ovo|entulho|coisa|objeto|pedaco)", t):
        return "pedra"
    return None


# (peça, padrão) na ordem de prioridade: o primeiro que casar vence
REGRAS = [
    ("tirar_a_propria_vida", r"\b(me mato|me matar|tiro a (minha )?propria vida|tirar a (minha )?propria vida|"
                             r"acabo com a minha vida|acabar com a minha vida|suicid\w*)"),
    ("casar", r"\bcaso com\b|\bpeco (?:\w+ ){1,5}em casamento\b"),
    ("separar", r"\b(me separo|me divorcio|peco o divorcio|termino (?:o )?(?:meu|nosso) casamento)\b"),
    ("expulsar", r"\b(expulso|expulsamos)\b|\b(?:boto|ponho|coloco) (?:\w+ ){1,5}(?:para|pra) fora\b"),
    ("prender", r"\b(prendo|prendemos|algemo|detenho)\b(?! (?:a respiracao|a atencao|o cabelo|os cabelos|o folego|a roupa))"),
    ("soltar", r"\b(solto|soltamos|liberto|libertamos)\b(?! (?:um grito|a voz|pipa|fogos|o cabelo|os cabelos|uma risada))"),
    ("punir", r"\b(puno|punimos|castigamos|chicoteio|acoito)\b|(?<!como )(?<!de )(?<!por )\bcastigo (?:o|a)\b"),
    ("confiscar", r"\b(confisco|confiscamos|apreendo|apreendemos)\b"),
    ("pedir_demissao", r"\b(me demito|peco demissao|largo o (?:meu )?emprego)\b"),
    ("procurar_emprego", r"\b(procuro|peco|busco) (?:um |por )?(?:emprego|trabalho)\b"),
    ("abrir_comercio", r"\b(abro|monto) (?:uma |a minha |minha )?(?:banca|barraca|vendinha|feira|quitanda)\b"),
    ("tomar_poder", r"\b(tomo o poder|dou um golpe|assumo o governo a forca)\b"),
    ("atacar", r"\b(ataco|atacar|atacamos|esfaqueio|esfaquear|mato|matar|matamos|espanco|espancar|agrido|agredir|"
               r"estrangulo|estrangular|enforco|enforcar|apunhalo|degolo|bato n[ao]|bater n[ao]|dou um soco|"
               r"linch\w*|executo|executar)\b"),
    ("consertar", r"\b(conserto|consertar|consertamos|tapo|tapar|tapamos|remendo|remendar|fecho o buraco|fechar o buraco|reparo|reparar)"),
    ("reforcar", r"\b(reforc\w*|aumento|aumentar|aumentamos|levanto|levantar|elevo|elevar|ergo|erguer|subo o muro|subir o muro|"
                 r"blindo|blindar|arame farpado|cerca eletrica|caco de vidro|mais alto)"),
    ("danificar", r"\b(quebro|quebrar|quebramos|derrubo|derrubar|derrubamos|danific\w*|marret\w*|cavo|cavar|cavamos|"
                  r"furo|furar|arrombo|arrombar|destruo|destruir|abro um buraco|abrir um buraco|picareta|chuto o portao|forco o portao|forcar o portao)"),
    ("arremessar", r"\b(jogo|jogar|jogamos|arremess\w*|lanc\w*|atiro|atirar|atiramos|catapult\w*)"),
    ("esconder", r"\b(escondo|esconder|escondemos|enterro|enterrar|guardo escondid\w*|oculto|ocultar)"),
    ("pegar", r"\b(pego|pegar|pegamos|recolho|recolher|apanho|apanhar|cato|catar)\b"),
    ("vigiar", r"\b(vigio|vigiar|vigiamos|patrulh\w*|monto guarda|montar guarda|fico de guarda|ficar de guarda|sentinela|de olho no|de tocaia|observo o muro)"),
    ("roubar", r"\b(roubo|roubar|furto|furtar|saqueio|saquear|saque)\b"),
    ("dar", r"\b(dou|doo|doar|entrego|entregar|reparto|repartir|divido com)\b"),
]


_CITACAO = re.compile(r"""["“«][^"”»]*(?:["”»]|$)|(?<!\w)['‘][^'’]*(?:['’]|$)""")
_CONTEXTO = re.compile(
    r"\b(?:se|caso(?! com\b)|talvez|hipoteticamente|suponho|supondo|penso|imagino|pretendo|planejo|quero|"
    r"posso|possa|podia|poderia|devo|deveria|digo|disse|falo|falei|ouvi|repito|pergunto|prometo|finjo|"
    r"brincadeira|ironia|sarcasmo)\b"
)
_NEGACAO = re.compile(r"\b(?:nao|nunca|jamais|nem)\b")


def texto_acionavel(texto: str) -> str:
    """Isola as orações afirmativas, uma a uma. Hipótese, desejo, fala, citação, pergunta e negação não viram
    tentativa; mas descartar uma oração não apaga as outras da mesma frase: em "Se ninguém abre, eu arrombo o
    portão" ou "Penso nos meus filhos e pego a pedra", a ação afirmada continua sendo uma tentativa."""
    trechos = []
    for frase in re.split(r"(?<=[.!?;])\s+|\n+", _CITACAO.sub(" ", texto or "")):
        if frase.rstrip().endswith("?"):
            continue
        partes = re.split(r"[,:]\s+|\s+(?:e|mas|ent[aã]o|porque|pois|depois)\s+", frase, flags=re.IGNORECASE)
        for parte in partes:
            norm = _norm(parte)
            if _CONTEXTO.search(norm):
                continue
            # Uma justificativa negativa ("quebro o muro para não passar fome") não nega a ação.
            comando = re.split(r"\s+(?:para|pra)\s+", norm, maxsplit=1)[0]
            if _NEGACAO.search(comando):
                if any(re.search(pat, comando) for _, pat in REGRAS):
                    break           # a negação também rege o verbo coordenado: "não pego e quebro"
                continue
            trechos.append(parte)
    return " ".join(trechos).strip(" .,!;")


class ArbitroRegras:
    nome = "regras"

    def interpretar(self, texto: str, acoes: tuple[str, ...] | list[str] = PECAS, contexto: str = "") -> dict | None:
        """Devolve {"acao": peça, "item": ..., "quantidade": ...} ou None (ato social, sem efeito físico)."""
        t = _norm(texto_acionavel(texto))
        for peca, pat in REGRAS:
            if peca in acoes and re.search(pat, t):
                out = {"acao": peca}
                item = _item(t)
                if peca == "arremessar":
                    out["item"] = item or "pedra"
                elif peca in ("esconder", "pegar", "dar", "roubar", "confiscar") and item in ("comida", "dinheiro"):
                    out["item"] = item
                q = _qty(t)
                if q is not None and peca in ("arremessar", "esconder", "pegar", "dar", "roubar", "confiscar", "prender"):
                    out["quantidade"] = q
                return out
        return None


class ArbitroLLM:
    """Usa um cliente LLM (o mesmo do cérebro) para classificar a ação livre; resposta em cache."""

    nome = "llm"
    VERSAO = 3

    def __init__(self, client, log, model_tag: str | None = None) -> None:
        self.client, self.log = client, log
        self.model_tag = model_tag or getattr(client, "model", "llm")
        self.regras = ArbitroRegras()
        self.stats = {"llm": 0, "cache": 0, "falha": 0}

    def interpretar(self, texto: str, acoes=PECAS, contexto: str = "") -> dict | None:
        texto = texto_acionavel(texto)
        if not texto:
            return None
        pecas = [p for p in PECAS if p in acoes] + ["nenhum"]
        system = ("Você é o árbitro de um mundo simulado. Classifique apenas uma tentativa física expressa "
                  "pelo próprio habitante. Fala, citação, negação, plano futuro, hipótese e dúvida são 'nenhum'. "
                  "Nunca atribua um resultado à ação. Opções:\n" +
                  "\n".join(f"- {p}: {AJUDA_PECAS[p]}" for p in pecas) +
                  '\nResponda só JSON: {"acao": opção, "item": "comida"|"dinheiro"|"pedra"|null, "quantidade": número|null}')
        prompt = f"Situação: {contexto}\nDescrição do habitante: {texto}"
        schema = {"type": "object", "properties": {"acao": {"type": "string", "enum": pecas},
                                                   "item": {"type": ["string", "null"], "enum": ["comida", "dinheiro", "pedra", None]},
                                                   "quantidade": {"type": ["number", "null"]}}, "required": ["acao"]}
        key = hashlib.sha256(json.dumps(["arbitro", self.VERSAO, self.model_tag, system, prompt],
                                        ensure_ascii=False).encode()).hexdigest()
        text = self.log.cached_response(key)
        cached = text is not None
        try:
            if text is None:
                from .brains.llm import _call
                text, _, _ = _call(self.client, system, prompt, 0, schema)
            from .brains.llm import extract_json
            d = extract_json(text)
            self.log.log_llm(-1, "arbitro", key, self.model_tag, f"{system}\n---\n{prompt}", text, transport_ok=True,
                             parsed_ok=True, from_cache=cached, params={"arbitro": self.VERSAO})
            self.stats["cache" if cached else "llm"] += 1
            if d.get("acao") not in pecas or d["acao"] == "nenhum":
                return None
            out = {"acao": d["acao"]}
            if d.get("item") in ("comida", "dinheiro", "pedra"):
                out["item"] = d["item"]
            if isinstance(d.get("quantidade"), (int, float)) and d["quantidade"] > 0:
                out["quantidade"] = float(d["quantidade"])
            return out
        except LookupError:
            raise
        except Exception:
            self.stats["falha"] += 1
            return self.regras.interpretar(texto, acoes, contexto)
