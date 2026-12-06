"""Livre-arbítrio do cérebro sem LLM: personalidade + situação presente + emoções + memória.

Cada turno o habitante:
  1. atualiza emoções com o que acabou de ver, ouvir e sofrer (raiva, medo, compaixão, medo de roubo, confiança),
     com contágio: ver alguém quebrando o muro inflama quem se sente excluído e assusta quem está protegido;
  2. lista o que PODERIA fazer agora (só o que a observação permite: muro ao lado, coisas no chão, gente perto...);
  3. dá a cada opção uma utilidade que depende dos traços (coragem, cautela, sociabilidade, liderança, ceticismo,
     empatia, honestidade, agressividade, egoísmo, rancor, desprezo de classe, apego à família), das necessidades
     (fome sua e dos filhos, dinheiro), das perdas e das emoções; seguir a rotina também é uma opção.
     Traços pesam na probabilidade, nunca decidem sozinhos: gente boa sob pressão pode roubar, gente fria pode
     passar a vida sem fazer nada de grave;
  4. sorteia com softmax (semente própria do habitante): o mais útil é o mais provável, não o certo.

Planos dão persistência: quem começa a quebrar o muro tende a voltar nos dias seguintes (mais tempo quanto mais
coragem). Nada aqui lê estado oculto: só a Observation, as mesmas informações que o LLM receberia.
Não é um modelo validado de comportamento humano; é uma linha de base com variedade e causas legíveis.
"""
from __future__ import annotations

import math

from ..intent import Intent
from ..perception import Observation

TEMPERATURA = 0.2
ROTINA = 0.75

PROTESTOS = ("organizo um protesto contra o muro com os vizinhos",
             "pinto na parede: ESTE MURO NOS MATA DE FOME",
             "faço um discurso sobre a injustiça de quem vive do lado de cá")
PROTESTOS_GERAIS = ("organizo uma assembleia para discutir a situação da cidade",
                    "escrevo uma carta à Prefeitura cobrando providências")
CAMPANHAS = ("organizo os vizinhos para cobrar quem deixou isso acontecer",
             "faço uma vigília em memória de quem morreu e chamo todo mundo",
             "pinto na parede os nomes de quem morreu")
GRITOS_MURO = ("Derrubem esse muro!", "Deixem a gente passar! Tem gente passando fome aqui!",
               "Vocês aí do outro lado, abram os portões!")


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def tr(t: dict, k: str) -> float:
    """Traço com 0.5 (meio) quando a pessoa não tem esse traço (forasteiros, cenários antigos)."""
    return t.get(k, 0.5)


def atualizar_emocoes(persona, obs: Observation, st: dict) -> dict:
    """Emoções decaem com o tempo e sobem com o que acontece. Devolve o dicionário de emoções."""
    e = st.setdefault("emo", {"raiva": 0.0, "medo": 0.0, "compaixao": 0.0, "medo_roubo": 0.0, "confianca": 0.3})
    e.setdefault("tristeza", 0.0)
    if st.get("emo_tick") == obs.tick:
        return e
    st["emo_tick"] = obs.tick
    t, s = persona.traits, obs.status
    lado = s.get("distrito")
    excluido = lado == "periferia" and not s.get("autorizado", True)
    e["raiva"] *= 0.93 + 0.05 * tr(t, "rancor")          # quem guarda rancor esfria devagar
    e["medo"] *= 0.95
    e["compaixao"] *= 0.9
    e["tristeza"] *= 0.95
    e["medo_roubo"] *= 0.93
    e["confianca"] = 0.3 + (e["confianca"] - 0.3) * 0.97
    fome = s.get("fome", 0)
    e["raiva"] += 0.03 * fome * (0.5 + t["coragem"])
    apego = tr(t, "apego_familia")
    r = st["rng"]
    if s.get("filhos_com_fome"):                          # ver o filho chorar de fome
        e["raiva"] += 0.04 * s["filhos_com_fome"] * (0.4 + apego) * r.random() * 2
        e["medo"] += 0.03 * s["filhos_com_fome"] * (0.4 + apego)
        e["tristeza"] += 0.006 * s["filhos_com_fome"] * (0.4 + apego) * r.random() * 2
    perdas = s.get("perdas_recentes", 0)
    if perdas > st.get("perdas_vistas", 0):
        # cada perda nova mexe com a pessoa de um jeito sorteado: há quem se revolte, quem se afunde na tristeza,
        # quem sinta as duas coisas, quem siga em frente. Os traços só inclinam o sorteio.
        for _ in range(perdas - st.get("perdas_vistas", 0)):
            choque = 0.1 + 0.5 * apego * r.random()
            lado = _clamp(r.random() + 0.3 * (tr(t, "rancor") - 0.5) + 0.3 * (tr(t, "agressividade") - 0.5))
            e["raiva"] += choque * lado
            e["tristeza"] += choque * (1 - lado)
    st["perdas_vistas"] = perdas
    last = (obs.last_result or "").lower()
    if "portão" in last and "fechado" in last:
        e["raiva"] += 0.08 * (0.5 + t["coragem"])
    if "impediu" in last:
        e["raiva"] += 0.1
    for w in obs.witnessed:
        lw = w.lower()
        if "quebrando o muro" in lw or "muro cedeu" in lw:
            if excluido:
                e["raiva"] += 0.06 * (0.4 + t["sociabilidade"]) * (1.2 - t["cautela"])     # contágio
            elif lado == "centro":
                e["medo"] += 0.15 * (0.5 + t["cautela"])
        if "de você" in lw and "roub" in lw or "acertou" in lw and "você" in lw:
            e["raiva"] += 0.2
            e["medo"] += 0.15
            e["medo_roubo"] += 0.3
        elif "roubou" in lw or "sem pagar" in lw or "saquead" in lw:
            e["medo_roubo"] += 0.25 * (0.5 + t["cautela"])
        if "caiu comida" in lw:
            e["confianca"] += 0.15
            e["raiva"] -= 0.1
        if "pedra" in lw:
            e["medo"] += 0.1
            e["raiva"] += 0.05
        if "reforçando o muro" in lw or "está vigiando" in lw:
            if excluido:
                e["raiva"] += 0.04
            else:
                e["medo"] += 0.02 * t["cautela"]           # medo também é contagioso
    for h in obs.heard:
        lt = h.text.lower()
        if h.kind == "batidas" and ("muro" in lt or "pedra" in lt):
            if lado == "centro":
                e["medo"] += 0.08 * (0.5 + t["cautela"])
        elif any(k in lt for k in ("fome", "comida", "abram", "passar")):
            if lado == "centro" or not excluido:
                e["compaixao"] += 0.15 * (0.3 + t["sociabilidade"]) * (0.4 + tr(t, "empatia")) \
                    * (1.3 - 0.6 * tr(t, "desprezo_classe"))
                e["medo"] += 0.02 * t["cautela"]
            else:
                e["raiva"] += 0.03                          # ouvir o vizinho reclamar também inflama
    for n in obs.news:
        ln = n.lower()
        if any(k in ln for k in ("acabar", "reserva", "meteoro", "impacto", "mais cara")):
            e["medo"] += 0.05 * (0.5 + t["cautela"])
    if any("fome" in v.description for v in obs.visible):
        e["compaixao"] += 0.05 * (0.3 + t["sociabilidade"]) * (0.4 + tr(t, "empatia"))
    if lado == "centro" and any("buraco" in x for x in obs.surroundings):
        e["medo"] += 0.12
    for k in e:
        e[k] = round(_clamp(e[k]), 4)
    return e


def _plano(st: dict, tick: int) -> str | None:
    p = st.get("plano")
    return p[0] if p and p[1] >= tick else None


def opcoes(persona, obs: Observation, st: dict) -> list[tuple[float, Intent, str]]:
    """Opções que a situação permite, com utilidade. A rotina entra como opção com utilidade fixa."""
    t, s, r = persona.traits, obs.status, st["rng"]
    e = atualizar_emocoes(persona, obs, st)
    acoes = set(obs.acoes or ())
    comida, dinheiro = s.get("comida", 0.0), s.get("dinheiro", 0.0)
    dias = comida / (s.get("consumo_dia", 1.0) or 1.0)
    fome = s.get("fome", 0)
    lado = s.get("distrito")
    excluido = lado == "periferia" and not s.get("autorizado", True)
    protegido = lado == "centro"
    muro, buraco = s.get("muro_ao_lado"), s.get("buraco_ao_lado")
    agress = 0.6 + 0.8 * tr(t, "agressividade")
    bondade = (tr(t, "empatia") - 0.5) - 0.6 * (tr(t, "desprezo_classe") - 0.5) - 0.5 * (tr(t, "egoismo") - 0.5)
    plano = _plano(st, obs.tick)
    others = [v for v in obs.visible if "imóvel" not in v.description]
    out: list[tuple[float, Intent, str]] = []

    def add(score, it, motivo):
        if it.acao in acoes or not acoes:
            if plano and (it.acao == plano or (plano in ("danificar", "reforcar", "vigiar") and it.acao == "ir_para"
                                                and (it.destino or "") == "muro")):
                score += 0.35
            out.append((score, it, motivo))

    # coisas no chão: quase sempre vale a pena pegar
    if s.get("chao_perto", 0) > 0:
        add(0.8 + (0.5 if dias < 10 else 0.0) - 0.2 * t["ceticismo"], Intent(acao="pegar"), "tem coisa no chão")

    if "muro_ao_lado" in s:
        if excluido:
            raiva = e["raiva"] + 0.15 * (fome > 0)
            if muro:
                add(0.25 + 1.3 * raiva * t["coragem"] * (1.15 - t["cautela"]) * agress, Intent(acao="danificar"),
                    "raiva do muro")
                if raiva > 0.3:
                    add(0.3 + raiva * t["sociabilidade"] * 0.6,
                        Intent(acao="gritar", texto=GRITOS_MURO[r.randrange(len(GRITOS_MURO))]), "indignação")
                    add(0.15 + raiva * (1 - t["sociabilidade"]) * t["coragem"] * 0.9 * agress,
                        Intent(acao="arremessar", item="pedra"), "raiva")
            elif raiva > 0.4 and t["coragem"] > 0.45:
                add(0.1 + raiva * t["coragem"], Intent(acao="ir_para", destino="muro"), "quero enfrentar o muro")
        if protegido:
            if buraco:
                add(0.55 + e["medo"] * (0.5 + t["cautela"]), Intent(acao="consertar"), "medo do buraco")
            if muro:
                if dinheiro > 200:
                    add(0.2 + 1.4 * e["medo"] * t["cautela"], Intent(acao="reforcar"), "medo de invasão")
                if e["medo"] > 0.25:
                    add(0.2 + e["medo"] * t["coragem"] * 1.1, Intent(acao="vigiar"), "proteger o lado de cá")
                if e["compaixao"] > 0.25 and dias > 15:
                    q = round(min(5.0, comida * 0.15), 1)
                    add(0.2 + e["compaixao"] * t["sociabilidade"] * (1.1 - 0.5 * t["cautela"]) + 0.3 * bondade,
                        Intent(acao="arremessar", item="comida", quantidade=q), "compaixão de quem passa fome")
                if e["raiva"] > 0.45:
                    add(0.1 + e["raiva"] * (1 - t["sociabilidade"]) * t["coragem"] * 0.8 * agress,
                        Intent(acao="arremessar", item="pedra"), "revide")
            else:
                if e["medo"] > 0.35 and t["cautela"] > 0.4:
                    add(0.1 + e["medo"] * t["cautela"], Intent(acao="ir_para", destino="muro"), "ver o muro")
                if e["compaixao"] > 0.45 and t["sociabilidade"] > 0.55 and dias > 15:
                    add(0.05 + e["compaixao"] * t["sociabilidade"] * 0.8, Intent(acao="ir_para", destino="muro"),
                        "levar comida a quem tem fome")

    # generosidade: ver alguém com fome perto
    famintos = [v for v in others if "fome" in v.description and (v.distance <= 1 or obs.inside)]
    if famintos and dias > 15:
        add(0.45 + 0.6 * t["sociabilidade"] + 0.5 * e["compaixao"] - 0.3 * e["medo_roubo"] + 0.6 * bondade,
            Intent(acao="dar", alvo=famintos[0].ref, item="comida", quantidade=3.0), f"{famintos[0].ref} está com fome")

    # medo de roubo: esconder parte do que tem em casa
    if obs.inside and obs.inside == persona.home and e["medo_roubo"] > 0.25 and comida > 8:
        add(0.2 + e["medo_roubo"] * (0.4 + t["cautela"]),
            Intent(acao="esconder", item="comida", quantidade=round(comida * 0.4, 1)), "medo de ser roubado")

    # protesto, assembleia: ação livre (o árbitro decide se tem efeito físico)
    if others and e["raiva"] > 0.35 and t["lideranca"] > 0.4:
        pool = PROTESTOS if "muro_ao_lado" in s and excluido else PROTESTOS_GERAIS
        add(0.1 + e["raiva"] * t["lideranca"] * 0.8,
            Intent(acao="acao_livre", texto=pool[r.randrange(len(pool))]), "liderar os outros")

    # tristeza: recolher-se, não ir trabalhar, não fazer nada
    if e["tristeza"] > 0.3:
        add(0.1 + 0.9 * e["tristeza"], Intent(acao="esperar"), "sem forças para nada")
    # luto que vira causa coletiva
    if s.get("perdas_recentes") and others and e["raiva"] > 0.3 and t["sociabilidade"] > 0.4:
        add(0.05 + e["raiva"] * t["sociabilidade"] * 0.7,
            Intent(acao="acao_livre", texto=CAMPANHAS[r.randrange(len(CAMPANHAS))]), "ninguém mais pode morrer assim")

    out.append((ROTINA + 0.1 * t["cautela"], Intent(acao="esperar"), "rotina"))
    return out


def escolher(persona, obs: Observation, st: dict) -> Intent | None:
    """Sorteio por softmax entre as opções. None = seguir a rotina."""
    ops = opcoes(persona, obs, st)
    if len(ops) == 1:
        return None
    r = st["rng"]
    m = max(sc for sc, _, _ in ops)
    pesos = [math.exp((sc - m) / TEMPERATURA) for sc, _, _ in ops]
    x = r.random() * sum(pesos)
    for (sc, it, motivo), w in zip(ops, pesos):
        x -= w
        if x <= 0:
            break
    if motivo == "rotina":
        return None
    if it.acao in ("danificar", "reforcar", "vigiar"):
        st["plano"] = (it.acao, obs.tick + int(2 + 8 * persona.traits["coragem"]))
    e = st["emo"]
    it.pensamento = (f"{motivo[0].upper()}{motivo[1:]} (raiva {e['raiva']:.1f}, medo {e['medo']:.1f}, "
                     f"tristeza {e['tristeza']:.1f}, compaixão {e['compaixao']:.1f}).")
    return it
