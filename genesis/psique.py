"""Psique: quem cada habitante é por dentro, de onde veio e quem ele ama.

Princípios (decididos com o usuário em 6/12/2026):
- Traços descrevem disposição (o que a pessoa sente e valoriza), NUNCA o que ela vai fazer. Quem decide é a
  pessoa, na situação: alguém muito egoísta pode nunca ter matado ninguém; alguém muito gentil pode já ter
  roubado para alimentar o filho.
- Distribuição realista: a maioria no meio. Extremos sombrios só pela cauda natural (combinação rara de traços).
  `fracao_sombria` (padrão 0) acrescenta, se o usuário quiser, uma fração de pessoas com frieza alta.
- A história de vida é sorteada com base em taxas próprias, só levemente ligada aos traços: o passado não é
  destino, e o retrato não diz "você faria X".
- Família e amigos: quem mora junto vira família (cônjuge, pais e filhos, irmãos); cada um tem amigos e, às vezes,
  um desafeto. Nos cenários de sociedade, alguns adultos têm filhos pequenos (dependentes): não andam pelo mapa,
  mas comem, sentem fome, adoecem e podem morrer.
Tudo determinístico pela semente (fluxo `psique` do RNG, separado dos demais).
"""
from __future__ import annotations

TRACOS_NOVOS = ("empatia", "honestidade", "agressividade", "egoismo", "rancor", "religiosidade", "desprezo_classe",
                "apego_familia", "frieza")

FEMININOS_EXTRA = {"Denise", "Beatriz", "Isabel", "Raquel", "Ester", "Ruth", "Inês", "Lis", "Eloá", "Alice", "Isis",
                   "Jade", "Raquel", "Miriam", "Liz", "Esther", "Beatrice"}
NOMES_CRIANCAS = ["Davi", "Ana", "Miguel", "Alice", "Arthur", "Helena", "Théo", "Laura", "Gael", "Maria", "Heitor",
                  "Sofia", "Bento", "Cecília", "Noah", "Luna", "Benício", "Lara", "Samuel", "Manuela", "Pedro", "Clara",
                  "Lorenzo", "Isis", "Joaquim", "Valentina", "Benjamin", "Eloá", "Caleb", "Jade"]


def feminino(nome: str) -> bool:
    primeiro = nome.split()[0]
    return primeiro in FEMININOS_EXTRA or (primeiro.endswith("a") and primeiro not in ("Luca", "Nicola"))


def _tri(r) -> float:
    """Valor de 0 a 1 concentrado no meio (média de dois sorteios): extremos são raros."""
    return (r.random() + r.random()) / 2


def _c(x: float) -> float:
    return round(max(0.0, min(1.0, x)), 2)


def sortear_tracos(r, fracao_sombria: float = 0.0) -> dict:
    t = {k: _tri(r) for k in TRACOS_NOVOS}
    # correlações leves e plausíveis (nunca determinísticas)
    t["frieza"] = t["frieza"] * 0.75 + (1 - t["empatia"]) * 0.25
    t["egoismo"] = t["egoismo"] * 0.8 + (1 - t["empatia"]) * 0.2
    if fracao_sombria > 0 and r.random() < fracao_sombria:
        t["frieza"] = 0.85 + 0.15 * r.random()
        t["empatia"] = 0.15 * r.random()
    return {k: _c(v) for k, v in t.items()}


# ------------------------------------------------------------------ retrato (disposição, nunca ação)
def _o(fem: bool, m: str, f: str) -> str:
    return f if fem else m


def frases_tracos(t: dict, fem: bool) -> list[str]:
    """Só traços longe do meio viram frase. Descrevem sentimento e valor, não comportamento futuro."""
    o = lambda m, f: _o(fem, m, f)  # noqa: E731
    out = []

    def nivel(k, muito_alto, alto, baixo, muito_baixo):
        v = t.get(k, 0.5)
        if v >= 0.85 and muito_alto:
            out.append(muito_alto)
        elif v >= 0.7 and alto:
            out.append(alto)
        elif v <= 0.15 and muito_baixo:
            out.append(muito_baixo)
        elif v <= 0.3 and baixo:
            out.append(baixo)

    nivel("empatia", "A dor dos outros pesa em você como se fosse sua.", "Você se comove fácil com o sofrimento alheio.",
          "O sofrimento dos outros pouco te comove.", "A dor dos outros não te diz nada.")
    nivel("honestidade", "Você não suporta mentira, nem a sua.", "Você dá muito valor a ser " + o("honesto", "honesta") + ".",
          "Mentir não te custa muito.", "Você mente com naturalidade e sem remorso.")
    nivel("agressividade", "Sua raiva vira agressão física com facilidade.", "Você tem pavio curto.",
          "Você detesta briga e confronto.", "Você tem horror a violência.")
    nivel("egoismo", "Os outros só te importam quando te servem.", "Você pensa primeiro em si.",
          "Você costuma pôr os outros na sua frente.", "Você se esquece de si para cuidar dos outros.")
    nivel("rancor", "Você guarda rancor por anos.", "Você não esquece uma ofensa.",
          "Você perdoa fácil.", "Você não consegue guardar mágoa de ninguém.")
    nivel("religiosidade", "Sua fé em Deus guia cada decisão sua.", "Você é " + o("religioso", "religiosa") + ".",
          "Religião não faz parte da sua vida.", None)
    nivel("desprezo_classe", "Você sente nojo de gente pobre.", "Você acha que pobre é pobre porque quer.",
          "Você se sente do lado de quem tem menos.", "Você acha que quem tem demais deve aos que não têm nada.")
    nivel("apego_familia", "Sua família é o centro da sua vida.", "Você é muito " + o("ligado", "ligada") + " à família.",
          "Você é " + o("distante", "distante") + " da família.", "Você não sente quase nada pelos seus parentes.")
    nivel("frieza", "Você não sente culpa nem remorso.", "Você raramente sente culpa.",
          "Você sente culpa com facilidade.", "Qualquer mal que você cause te tira o sono.")
    nivel("coragem", None, "Você é " + o("corajoso", "corajosa") + ".", "Você é " + o("medroso", "medrosa") + ".", None)
    nivel("cautela", None, "Você é " + o("cauteloso", "cautelosa") + ".", "Você é " + o("impulsivo", "impulsiva") + ".", None)
    nivel("sociabilidade", None, "Você é sociável.", "Você é " + o("reservado", "reservada") + ".", None)
    nivel("lideranca", None, "Você gosta de liderar.", "Você prefere seguir os outros.", None)
    nivel("ceticismo", None, "Você é " + o("desconfiado", "desconfiada") + ".", "Você acredita fácil no que dizem.", None)
    return out


# ------------------------------------------------------------------ história de vida
# (texto, taxa base, traço que aumenta a chance, peso): fatos do passado, sem prever o futuro
PASSADO = [
    ("Na infância, passou fome de verdade.", 0.18, None, 0.0),
    ("Perdeu {o_pai} cedo.", 0.15, None, 0.0),
    ("Já roubou comida uma vez, numa fase muito difícil.", 0.10, "honestidade-", 0.10),
    ("Já se meteu numa briga feia e machucou alguém.", 0.08, "agressividade", 0.12),
    ("Já arriscou a própria pele para salvar um desconhecido.", 0.10, "empatia", 0.08),
    ("Já passou uma noite na cadeia.", 0.04, "agressividade", 0.04),
    ("Foi despejad{a} de casa por dívida.", 0.08, None, 0.0),
    ("Traiu a confiança de um amigo por dinheiro e nunca contou a ninguém.", 0.05, "frieza", 0.08),
    ("Cuidou sozinh{a} de um parente doente por anos.", 0.10, "apego_familia", 0.06),
    ("Já foi humilhad{a} em público por ser pobre.", 0.10, None, 0.0),
    ("Já mentiu num documento para conseguir trabalho.", 0.06, "honestidade-", 0.06),
    ("Já deu tudo o que tinha a uma família que perdeu a casa.", 0.06, "empatia", 0.06),
]


def sortear_passado(r, t: dict, fem: bool) -> list[str]:
    out = []
    for texto, base, traco, peso in PASSADO:
        chance = base
        if traco:
            v = 1 - t.get(traco.rstrip("-"), 0.5) if traco.endswith("-") else t.get(traco, 0.5)
            chance += peso * (v - 0.5) * 2          # ligação leve: o passado não é destino
        if r.random() < max(0.0, chance):
            out.append(texto.format(o_pai="a mãe" if r.random() < 0.5 else "o pai", a="a" if fem else "o"))
    return out[:3]


# ------------------------------------------------------------------ família e amigos
def parentesco(tipo: str, fem: bool) -> str:
    return {"conjuge": "esposa" if fem else "marido", "filho": "filha" if fem else "filho",
            "pai": "mãe" if fem else "pai", "irmao": "irmã" if fem else "irmão",
            "amigo": "amiga" if fem else "amigo", "desafeto": "desafeto",
            "ex_conjuge": "ex-esposa" if fem else "ex-marido"}.get(tipo, tipo)


def _ligar(a, b, tipo_ab: str, tipo_ba: str, forca: float) -> None:
    a.lacos[b.pid] = (tipo_ab, forca)
    b.lacos[a.pid] = (tipo_ba, forca)


def gerar(sim, r, dependentes: bool = False, fracao_sombria: float = 0.0) -> None:
    """Traços novos, passado, família, amigos e (opcional) filhos pequenos. Chamado depois de pos_povoar."""
    people = sorted((p for p in sim.people.values() if not p.is_outsider), key=lambda q: q.pid)
    for p in people:
        p.genero = "f" if feminino(p.name) else "m"
        p.traits.update(sortear_tracos(r, fracao_sombria))
        p.passado = sortear_passado(r, p.traits, p.genero == "f")
    # quem mora junto é família
    por_casa: dict[str, list] = {}
    for p in people:
        por_casa.setdefault(p.home, []).append(p)
    for casa in sorted(por_casa):
        gente = sorted(por_casa[casa], key=lambda q: (-q.age, q.pid))
        adultos = [q for q in gente if q.age >= 18]
        livres = list(adultos)
        while len(livres) >= 2:                               # casais
            a = livres.pop(0)
            par = next((b for b in livres if abs(a.age - b.age) <= 12 and b.genero != a.genero), None)
            if par is None or r.random() > 0.75:
                continue
            livres.remove(par)
            _ligar(a, par, "conjuge", "conjuge", round(0.6 + 0.4 * (a.traits["apego_familia"] + par.traits["apego_familia"]) / 2, 2))
        for q in gente:                                       # pais e filhos (no máximo um casal de pais)
            cands = [a for a in adultos if a.pid != q.pid and q.pid not in a.lacos and 18 <= a.age - q.age <= 45]
            if not cands:
                continue
            pai = min(cands, key=lambda a: (abs(a.age - q.age - 28), a.pid))
            pais = [pai] + [sim.people[o] for o, (t, _) in sorted(pai.lacos.items())
                            if t == "conjuge" and 18 <= sim.people[o].age - q.age <= 45]
            for a in pais[:2]:
                _ligar(a, q, "filho", "pai", round(0.75 + 0.25 * a.traits["apego_familia"], 2))
        for i, a in enumerate(gente):
            for b in gente[i + 1:]:
                if b.pid not in a.lacos and abs(a.age - b.age) <= 15 and r.random() < 0.5:
                    _ligar(a, b, "irmao", "irmao", round(0.5 + 0.4 * r.random(), 2))
    # amigos e desafetos (entre conhecidos: vizinhos e colegas)
    for p in people:
        conhecidos = sorted(q for q in p.known if q in sim.people and not sim.people[q].is_outsider
                            and q not in p.lacos)
        n_amigos = sum(1 for _ in range(3) if r.random() < 0.2 + 0.5 * p.traits.get("sociabilidade", 0.5))
        ja = sum(1 for t, _ in p.lacos.values() if t == "amigo")
        for _ in range(max(0, n_amigos - ja)):
            livres = [q for q in conhecidos if q not in p.lacos]
            if not livres:
                break
            q = sim.people[livres[r.randrange(len(livres))]]
            _ligar(p, q, "amigo", "amigo", round(0.4 + 0.5 * r.random(), 2))
        if r.random() < 0.1 + 0.25 * p.traits["rancor"]:
            livres = [q for q in conhecidos if q not in p.lacos]
            if livres:
                q = sim.people[livres[r.randrange(len(livres))]]
                p.lacos[q.pid] = ("desafeto", -round(0.3 + 0.5 * r.random(), 2))
                p.passado = (p.passado + [f"Tem uma desavença antiga com {q.name}."])[:4]
    # filhos pequenos (não andam pelo mapa; comem e dependem dos pais)
    if dependentes:
        usados: set[str] = set()
        for p in people:
            if not 20 <= p.age <= 45 or any(t == "conjuge" and sim.people[o].dependentes for o, (t, _) in p.lacos.items()):
                continue
            if r.random() >= 0.45:
                continue
            for _ in range(1 + (r.random() < 0.5) + (r.random() < 0.2)):
                livres = [n for n in NOMES_CRIANCAS if n not in usados] or NOMES_CRIANCAS
                nome = livres[r.randrange(len(livres))]
                usados.add(nome)
                p.dependentes.append({"nome": nome, "idade": r.randint(0, 7), "fome": 0, "saude": 1.0, "vivo": True,
                                      "genero": "f" if feminino(nome) else "m"})


PROFISSAO_F = {"padeiro": "padeira", "professor": "professora", "enfermeiro": "enfermeira", "padre": "freira",
               "servidor": "servidora", "aposentado": "aposentada", "médico": "médica",
               "desempregado": "desempregada"}


def profissao(p) -> str:
    if p.job == "padre" and (p.dependentes or any(t == "conjuge" for t, _ in p.lacos.values())):
        return "pastora" if p.genero == "f" else "pastor"      # padre e freira não casam nem têm filhos
    return PROFISSAO_F.get(p.job, p.job) if p.genero == "f" else p.job


def idade_txt(n: int) -> str:
    return "bebê" if n <= 0 else "1 ano" if n == 1 else f"{n} anos"


def dias_txt(n: int) -> str:
    return "1 dia" if n == 1 else f"{n} dias"


def retrato(sim, p) -> str:
    """Texto de quem a pessoa é (para o prompt): disposição, passado, família e amigos. Nunca a situação."""
    fem = p.genero == "f"
    partes = frases_tracos(p.traits, fem)
    txt = " ".join(partes) if partes else "Você é uma pessoa comum, sem nada de muito marcante no jeito."
    if p.passado:
        txt += " Do seu passado: " + " ".join(p.passado)
    fam, amigos, desaf = [], [], []
    for oid, (tipo, forca) in sorted(p.lacos.items()):
        o = sim.people.get(oid)
        if o is None:                     # quem morreu e a pessoa não viu continua na família (ela não sabe)
            continue
        rel = parentesco(tipo, o.genero == "f")
        if tipo == "amigo":
            amigos.append(o.name)
        elif tipo == "desafeto":
            desaf.append(o.name)
        else:
            briga = "; vocês romperam" if forca <= -0.3 else ""
            fam.append(f"{o.name} ({rel}, {idade_txt(o.age)}{briga})")
    filhos = [d for _, d in filhos_conhecidos(sim, p)]
    fam += [f"{d['nome']} ({'filha' if d['genero'] == 'f' else 'filho'}, {idade_txt(d['idade'])})" for d in filhos]
    if fam:
        txt += " Sua família: " + ", ".join(fam) + "."
    if amigos:
        txt += " " + ("Sua amiga" if len(amigos) == 1 and feminino(amigos[0]) else
                      "Seu amigo" if len(amigos) == 1 else "Seus amigos") + ": " + ", ".join(amigos) + "."
    if desaf:
        txt += " Você não se dá com: " + ", ".join(desaf) + "."
    return txt


def filhos_de(sim, p) -> list[tuple[object, dict]]:
    """(responsável, criança) para as crianças que p cria (suas ou do cônjuge)."""
    out = [(p, d) for d in p.dependentes]
    for oid, (t, _) in sorted(p.lacos.items()):
        if t == "conjuge" and oid in sim.people:
            out += [(sim.people[oid], d) for d in sim.people[oid].dependentes]
    return out


def filhos_conhecidos(sim, p) -> list[tuple[object, dict]]:
    """Filhos pelos quais a pessoa ainda se considera responsável."""
    return [(responsavel, d) for responsavel, d in filhos_de(sim, p)
            if p.pid not in d.get("obito_percebido_por", ())]
