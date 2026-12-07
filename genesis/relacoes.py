"""Relações que mudam e notícias que correm.

AFETO
Cada pessoa tem, por outra, um afeto de -1 a 1 (unilateral: posso gostar de quem me odeia). Fica no laço
(p.lacos[pid] = (tipo, afeto)) ou, sem laço, num mapa à parte. O que acontece muda o afeto: ser roubado, receber
comida, ser atacado, ver alguém atacar quem você ama, ser preso por alguém, conversar. Para quem não é da família,
o afeto muda o tipo do laço, com histerese: amigo a partir de 0,35, desafeto a partir de -0,3; volta a neutro
perto de zero. Família continua família, mas pode romper (afeto negativo) e fazer as pazes.
Casar e separar NÃO são automáticos: são ações (casar, separar) que o cérebro escolhe.

NOTÍCIAS
O que alguém vê (roubo, ataque, morte, prisão...) vira um fato que a pessoa sabe. Quando ela fala ou grita e cita
na fala alguém envolvido (pelo nome ou pelo jeito como ela o chama), quem ouve passa a saber o fato, com a fonte.
Um relato não é fato confirmado: quem ouve guarda o que ouviu (e de quem) e muda o que sente pelo autor, mas só
quem vê o corpo confirma a morte. Calar, contar ou reagir é escolha de quem viu.
"""
from __future__ import annotations

FAMILIA = ("conjuge", "pai", "filho", "irmao")
AMIGO_DE, AMIGO_ATE = 0.35, 0.1
DESAFETO_DE, DESAFETO_ATE = -0.3, -0.05


def afeto(cen, a, b) -> float:
    if b.pid in a.lacos:
        return a.lacos[b.pid][1]
    return cen.afeto.get((a.pid, b.pid), 0.0)


def mudar(cen, a, b, delta: float, motivo: str | None = None) -> None:
    """Muda o afeto de a por b e reclassifica o laço (fora da família)."""
    if a is None or b is None or a.pid == b.pid or a.is_outsider or b.is_outsider or not a.alive_human:
        return
    sim = cen.sim
    antes = afeto(cen, a, b)
    x = round(max(-1.0, min(1.0, antes + delta)), 3)
    tipo = a.lacos.get(b.pid, (None, 0.0))[0]
    novo = tipo
    if tipo in FAMILIA:
        a.lacos[b.pid] = (tipo, x)
        if antes > DESAFETO_DE >= x:
            _lembrar(cen, a, b, "rompi com", motivo)
        elif antes < 0 <= x:
            _lembrar(cen, a, b, "fiz as pazes com", motivo)
        return
    if tipo == "ex_conjuge":
        a.lacos[b.pid] = (tipo, x)
        return
    if x >= AMIGO_DE or (tipo == "amigo" and x > AMIGO_ATE):
        novo = "amigo"
    elif x <= DESAFETO_DE or (tipo == "desafeto" and x < DESAFETO_ATE):
        novo = "desafeto"
    else:
        novo = None
    if novo is None:
        a.lacos.pop(b.pid, None)
        cen.afeto[(a.pid, b.pid)] = x
    else:
        a.lacos[b.pid] = (novo, x)
        cen.afeto.pop((a.pid, b.pid), None)
    if novo != tipo:
        a.known.add(b.pid)
        txt = {"amigo": "fiquei amigo(a) de", "desafeto": "passei a não suportar"}.get(novo)
        if txt is None:
            txt = "não tenho mais amizade com" if tipo == "amigo" else "deixei de lado a desavença com"
        _lembrar(cen, a, b, txt, motivo)
        sim.log.emit(sim.tick, a.pid, "relacao", {"com": b.pid, "de": tipo, "para": novo, "afeto": x},
                     status="engine", visible_to=[a.pid])


def _lembrar(cen, a, b, verbo: str, motivo: str | None) -> None:
    txt = f"{verbo} {b.name}" + (f" ({motivo})" if motivo else "")
    cen.sim.remember(a.pid, "senti", txt, None, 6)


def proximos_de(cen, alvo) -> list:
    """Quem ama o alvo: família e amigos (vivos)."""
    sim = cen.sim
    return [o for o in sim.people.values() if o.alive_human and o.pid != alvo.pid
            and alvo.pid in o.lacos and o.lacos[alvo.pid][0] in FAMILIA + ("amigo",) and o.lacos[alvo.pid][1] > 0]


# ------------------------------------------------------------------ notícias
def registrar(cen, tipo: str, autor, vitima, sabem, texto: str) -> int:
    """Um fato visto. `texto` usa nomes ("Fulano roubou Ciclano"); `sabem`: pids que viram ou sofreram."""
    fid = len(cen.fatos)
    cen.fatos.append({"id": fid, "tipo": tipo, "autor": autor.pid if autor else None,
                      "vitima": vitima.pid if vitima else None, "tick": cen.sim.tick, "texto": texto})
    for pid in sabem:
        cen.sabe.setdefault(pid, {})[fid] = None
    return fid


def _citados(cen, falante, texto: str, fato: dict) -> bool:
    sim, low = cen.sim, texto.lower()
    for pid in (fato["autor"], fato["vitima"]):
        if not pid or pid not in sim.people:
            continue
        q = sim.people[pid]
        nomes = {q.name.lower(), q.name.split()[0].lower()}
        rotulo = sim.label(falante, q).lower()
        if any(n and n in low for n in nomes) or (len(rotulo) > 6 and rotulo in low):
            return True
    return False


def espalhar(cen, falante, texto: str, ouvintes: list[str]) -> None:
    """Quem ouve a fala passa a saber os fatos citados nela (com a fonte)."""
    sim = cen.sim
    sabidos = cen.sabe.get(falante.pid, {})
    if not sabidos or not ouvintes:
        return
    for fid in sorted(sabidos):
        fato = cen.fatos[fid]
        if not _citados(cen, falante, texto, fato):
            continue
        for pid in ouvintes:
            ouvinte = sim.people[pid]
            if fid in cen.sabe.get(pid, {}) or not ouvinte.alive_human:
                continue
            cen.sabe.setdefault(pid, {})[fid] = falante.pid
            fonte = sim.label(ouvinte, falante)
            sim.remember(pid, "ouvi", f"{fonte} contou: {fato['texto']}", fonte, 6)
            sim.log.emit(sim.tick, pid, "noticia_ouvida", {"fato": fid, "de": falante.pid}, status="engine",
                         visible_to=[pid])
            reagir_ao_fato(cen, ouvinte, fato, visto=False)


PESO_FATO = {"roubo": 0.15, "ataque": 0.35, "assassinato": 0.6, "punicao": 0.15, "prisao": 0.05,
             "confisco": 0.05, "expulsao": 0.05}


def reagir_ao_fato(cen, o, fato: dict, visto: bool) -> None:
    """O que o fato faz com o afeto de quem sabe dele (viu ou ouviu falar). Sentimento, não ação."""
    sim = cen.sim
    autor = sim.people.get(fato["autor"]) if fato["autor"] else None
    vitima = sim.people.get(fato["vitima"]) if fato["vitima"] else None
    if autor is None or autor.pid == o.pid:
        return
    peso = PESO_FATO.get(fato["tipo"], 0.1) * (1.0 if visto else 0.6)
    if vitima is not None and vitima.pid == o.pid:
        return                                          # a vítima já sentiu na pele (tratado na ação)
    if vitima is not None and vitima.pid in o.lacos and o.lacos[vitima.pid][1] > 0:
        perto = o.lacos[vitima.pid][0]
        fator = 2.5 if perto in FAMILIA else 1.6
        mudar(cen, o, autor, -peso * fator, f"pelo que fez a {vitima.name}")
    elif vitima is not None and afeto(cen, o, vitima) < -0.3:
        mudar(cen, o, autor, 0.05)                      # quem odeia a vítima não chora por ela
    else:
        mudar(cen, o, autor, -peso * (0.4 + o.traits.get("empatia", 0.5)))
