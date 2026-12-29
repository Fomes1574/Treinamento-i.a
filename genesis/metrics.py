"""Métricas calculadas só a partir do registro de eventos (nunca do estado interno)."""
from __future__ import annotations

import json
import statistics
from collections import Counter

from .eventlog import EventLog
from .perception import LABEL_TERMS

PRECAUTIONS = {"trancar_porta", "barricar", "fugir"}


def milestones(log: EventLog) -> dict[str, dict[str, int | None]]:
    """t_contact, t_notice, t_belief, t_warn, t_precaution, t_first_label por habitante."""
    people = [r[0] for r in log.db.execute("SELECT pid FROM people WHERE run_id=? AND pid LIKE 'h%'",
                                           (log.run_id,))]
    m = {pid: dict(t_contact=None, t_notice=None, t_belief=None, t_warn=None, t_precaution=None,
                   t_first_label=None) for pid in people}

    def first(pid: str, key: str, tick: int) -> None:
        if pid in m and m[pid][key] is None:
            m[pid][key] = tick

    attackers_of_zombies = set()
    for e in log.events():
        t, a, typ, pay = e["tick"], e["actor"], e["type"], e["payload"]
        if typ == "avistamento":
            first(pay["observador"], "t_contact", t)
            first(pay["observador"], "t_notice", t)
        elif typ == "mordida":
            first(pay["vitima"], "t_contact", t)
            first(pay["vitima"], "t_notice", t)
            for w in e["visible_to"]:
                first(w, "t_notice", t)
        elif typ in ("batidas", "transformacao", "porta_arrombada"):
            for w in e["visible_to"]:
                first(w, "t_notice", t)
        elif typ in ("falar", "gritar") and e["status"] == "accepted":
            if pay.get("aviso"):
                first(a, "t_warn", t)
                for w in e["visible_to"]:
                    first(w, "t_notice", t)
            text = (pay.get("texto") or "").lower()
            if any(term in text for term in LABEL_TERMS):
                first(a, "t_first_label", t)
        elif typ == "crenca" and pay["perigo"] >= 0.6:
            first(a, "t_belief", t)
        if e["status"] == "accepted" and typ in PRECAUTIONS:
            first(a, "t_precaution", t)
        if typ == "atacar" and e["status"] == "accepted" and str(pay.get("alvo", "")).startswith("z"):
            attackers_of_zombies.add(a)
            first(a, "t_precaution", t)
        if typ in ("falar", "gritar", "esperar") or e["status"] in ("accepted", "rejected"):
            thought = ((pay.get("intencao") or {}).get("pensamento") or "").lower()
            if thought and any(term in thought for term in LABEL_TERMS):
                first(a, "t_first_label", t)
    return m


def run_info(log: EventLog) -> dict:
    row = log.db.execute("SELECT seed, condition, brain, scenario_json FROM runs WHERE run_id=?",
                         (log.run_id,)).fetchone()
    cfg = json.loads(row[3]) if row and row[3] else {}
    return {"seed": row[0] if row else None, "variante": row[1] if row else None, "cerebro": row[2] if row else None,
            "cenario": cfg.get("cenario", "surto"), "config": cfg}


def summarize(log: EventLog) -> dict:
    info = run_info(log)
    if info["cenario"] != "surto":
        from .cenarios import get
        end = log.events("fim")
        fim = dict(end[-1]["payload"]) if end else {}
        out = {"cenario": info["cenario"], "variante": info["variante"],
               "indicadores_finais": fim.pop("indicadores", {}), "censo_final": fim}
        out.update(get(info["cenario"]).resumo_extra(log))
        out["propostas"] = len([e for e in log.events("propor_regra") if e["status"] == "accepted"])
        rejected = Counter(e["type"] for e in log.events() if e["status"] == "rejected")
        out["rejeitadas"] = dict(rejected)
        out["origem_decisoes"] = dict(Counter(e["payload"].get("origem", "?") for e in log.events()
                                              if e["status"] in ("accepted", "rejected")))
        out["llm"] = log.llm_stats()
        return out
    ms = milestones(log)
    out = {}
    for key in ("t_contact", "t_notice", "t_belief", "t_warn", "t_precaution", "t_first_label"):
        vals = [v[key] for v in ms.values() if v[key] is not None]
        out[key] = {"n": len(vals), "mediana": statistics.median(vals) if vals else None,
                    "primeiro": min(vals) if vals else None}
    end = log.events("fim")
    out["censo_final"] = end[-1]["payload"] if end else None
    out["mordidas"] = len(log.events("mordida"))
    out["propostas"] = len(log.events("propor_regra"))
    rejected = Counter(e["type"] for e in log.events() if e["status"] == "rejected")
    out["rejeitadas"] = dict(rejected)
    out["origem_decisoes"] = dict(Counter(e["payload"].get("origem", "?") for e in log.events()
                                          if e["status"] in ("accepted", "rejected")))
    out["llm"] = log.llm_stats()
    return out


def institutions(log: EventLog) -> list[dict]:
    """Quem propôs qual regra, onde, com que procedimento, quem votou o quê e o resultado."""
    names = dict(log.db.execute("SELECT pid, name FROM people WHERE run_id=?", (log.run_id,)).fetchall())
    bnames = {}
    from .world import BUILDING_SPECS
    for i, (n, _) in enumerate(BUILDING_SPECS):
        bnames[f"b{i:02d}"] = n
    props = {}
    for e in log.events("propor_regra"):
        if e["status"] != "accepted":
            continue
        p = e["payload"]
        props[p["proposta"]] = {"id": p["proposta"], "tick": e["tick"], "autor": names[e["actor"]],
                                "predio": bnames.get(p["predio"], p["predio"]), "texto": p["texto"],
                                "procedimento": p["procedimento"], "votos": {names[e["actor"]]: "sim (autor)"},
                                "resultado": "adotada" if p["procedimento"] == "decreto" else "aberta"}
    for e in log.events("votar"):
        if e["status"] == "accepted":
            if e["payload"]["proposta"] in props:
                props[e["payload"]["proposta"]]["votos"][names[e["actor"]]] = e["payload"]["voto"]
    for e in log.events("votacao_encerrada"):
        if e["payload"]["proposta"] not in props:
            continue
        props[e["payload"]["proposta"]]["resultado"] = e["payload"]["resultado"]
        props[e["payload"]["proposta"]]["elegiveis"] = len(e["payload"].get("elegiveis", []))
    return list(props.values())


def warning_network(log: EventLog) -> list[tuple[str, str, int]]:
    """Arestas (quem avisou, quem ouviu, tick) — a difusão do alerta."""
    names = dict(log.db.execute("SELECT pid, name FROM people WHERE run_id=?", (log.run_id,)).fetchall())
    edges = []
    for e in log.events():
        if e["type"] in ("falar", "gritar") and e["status"] == "accepted" and e["payload"].get("aviso"):
            for w in e["visible_to"]:
                edges.append((names.get(e["actor"], e["actor"]), names.get(w, w), e["tick"]))
    return edges


def tick_to_clock(tick: int | None, start_hour: int = 8, minutes: int = 10) -> str:
    if tick is None:
        return "—"
    total = start_hour * 60 + tick * minutes
    return f"dia {total // 1440 + 1}, {(total % 1440) // 60:02d}h{total % 60:02d}"


def report_sociedade(log: EventLog, s: dict) -> str:
    info = run_info(log)
    lines = [f"# Execução {log.run_id}", "",
             f"- Cenário: `{s['cenario']}` · Variante: `{s['variante']}` · Semente: {info['seed']} · Cérebro: `{info['cerebro']}`",
             f"- Censo final: {s['censo_final']}", "", "## Indicadores finais", "", "| Indicador | Valor |", "|---|---|"]
    for k, v in s["indicadores_finais"].items():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Resumo", ""]
    skip = {"cenario", "variante", "indicadores_finais", "censo_final", "llm", "rejeitadas", "origem_decisoes"}
    for k, v in s.items():
        if k not in skip:
            lines.append(f"- {k}: {v}")
    lines += ["", "## Leis criadas pelos habitantes", ""]
    inst = institutions(log)
    if not inst:
        lines.append("Nenhuma regra foi proposta.")
    for p in inst[:40]:
        lines.append(f"- **{p['id']}** (turno {p['tick']}, {p['predio']}) — \"{p['texto']}\" — proposta por "
                     f"**{p['autor']}**, {p['procedimento']} → **{p['resultado']}** ({len(p['votos'])} votos)")
    if len(inst) > 40:
        lines.append(f"- … mais {len(inst) - 40}")
    lines += ["", f"Ações rejeitadas pelo motor: {s['rejeitadas']}", f"Origem das decisões: {s['origem_decisoes']}"]
    if s["llm"]["chamadas"]:
        lines.append(f"Chamadas ao LLM: {s['llm']}")
    lines += linha_do_tempo(log) + por_pessoa(log)
    lines += amostra_llm(log) + respostas_com_defeito(log)
    return "\n".join(lines)


def amostra_llm(log: EventLog, k: int = 40) -> list[str]:
    """Decisões que vieram do LLM (com o que ele quis fazer e o que o motor respondeu) e todas as rejeitadas."""
    names = dict(log.db.execute("SELECT pid, name FROM people WHERE run_id=?", (log.run_id,)).fetchall())
    evs = [e for e in log.events() if isinstance(e["payload"], dict) and "intencao" in e["payload"]]
    llm = [e for e in evs if e["payload"].get("origem") == "llm"]
    rej = [e for e in evs if e["status"] == "rejected"]
    if not llm and not rej:
        return []

    def linha(e):
        it = e["payload"]["intencao"]
        extra = ", ".join(f"{c}={it[c]!r}" for c in ("destino", "alvo", "item", "quantidade", "texto", "procedimento",
                                                     "voto", "proposta_id", "direcao") if it.get(c) not in (None, ""))
        res = "ok" if e["status"] == "accepted" else f"REJEITADA: {e.get('reason') or ''}"
        pens = f' — pensou: "{it["pensamento"]}"' if it.get("pensamento") else ""
        return (f"- t{e['tick']} {names.get(e['actor'], e['actor'])} [{e['payload'].get('origem')}]: "
                f"{it.get('acao')}({extra}) → {res}{pens}")
    # espalhada do começo ao fim: as primeiras decisões sozinhas não mostram a crise
    amostra = llm if len(llm) <= k else [llm[i * (len(llm) - 1) // (k - 1)] for i in range(k)]
    out = ["", f"## Decisões do LLM (amostra de {len(amostra)} de {len(llm)}, do começo ao fim)", ""]
    out += [linha(e) for e in amostra] or ["- nenhuma"]
    grupos: dict[tuple, list] = {}
    for e in rej:
        grupos.setdefault((e["actor"], e["payload"].get("origem"), e["type"], e.get("reason")), []).append(e)
    out += ["", f"## Ações rejeitadas pelo motor ({len(rej)}, agrupadas)", ""]
    for g in sorted(grupos.values(), key=lambda g: (-len(g), g[0]["seq"]))[:k]:
        turnos = f" ({len(g)} vezes, até t{g[-1]['tick']})" if len(g) > 1 else ""
        out.append(linha(g[0]) + turnos)
    return out if rej else out + ["- nenhuma"]


def respostas_com_defeito(log: EventLog, k: int = 12) -> list[str]:
    """Respostas do modelo que não puderam ser usadas (a pessoa perdeu a vez) ou que vieram com um plano inválido."""
    rows = log.db.execute("SELECT tick, agent, parsed_ok, error, response, output_tokens FROM llm_calls WHERE run_id=? AND "
                          "transport_ok=1 AND (parsed_ok=0 OR error IS NOT NULL) ORDER BY id", (log.run_id,)).fetchall()
    if not rows:
        return []
    out = ["", f"## Respostas do modelo com defeito ({len(rows)}, das quais {sum(not r[2] for r in rows)} perderam a vez)", ""]
    out += [f"- {n} vezes: {motivo}" for motivo, n in Counter(r[3] for r in rows).most_common()] + [""]
    for t, pid, _, erro, texto, tokens in rows[:k]:
        texto = " ".join((texto or "").split())
        texto = texto if len(texto) <= 420 else f"{texto[:200]} [...] {texto[-200:]}"
        out.append(f"- t{t} {pid} ({erro}; {tokens} tokens): `{texto.replace('`', chr(39))}`")
    return out


MARCANTES = ("dar", "roubar", "atacar", "propor_regra", "danificar", "forcar_porta", "acao_livre", "projeto", "casar", "separar",
             "prender", "soltar", "punir", "expulsar", "confiscar", "arremessar", "trancar_porta", "abrir_comercio",
             "procurar_emprego", "pedir_demissao", "tomar_poder", "decretar", "esconder")


def linha_do_tempo(log: EventLog, k: int = 80) -> list[str]:
    """Mortes e atos marcantes, em ordem. Só o que está no registro."""
    names = dict(log.db.execute("SELECT pid, name FROM people WHERE run_id=?", (log.run_id,)).fetchall())
    nome = lambda pid: names.get(pid, pid)  # noqa: E731
    mortes, atos = [], []
    for e in log.events():
        pay = e["payload"]
        if e["type"] == "morte":
            mortes.append((e["seq"], f"- t{e['tick']} **{nome(pay.get('vitima'))} morreu** ({pay.get('causa')})"))
        elif e["type"] == "morte_crianca":
            mortes.append((e["seq"], f"- t{e['tick']} **{pay.get('nome')} morreu** (criança, com {nome(e['actor'])})"))
        elif e["status"] == "accepted" and isinstance(pay.get("intencao"), dict) \
                and (e["type"] in MARCANTES or (e["type"] == "comprar" and pay["intencao"].get("alvo") and pay.get("de"))):
            it = pay["intencao"]
            extra = ", ".join(str(it[c]) for c in ("alvo", "destino", "item", "quantidade", "texto") if it.get(c) not in (None, ""))
            fim = " → não conseguiu" if pay.get("sucesso") is False else ""
            atos.append((e["seq"], f"- t{e['tick']} {nome(e['actor'])}: {e['type']}({extra}){fim}"))
    corte = atos if len(atos) <= k else [atos[i * (len(atos) - 1) // (k - 1)] for i in range(k)]
    titulo = f"## Linha do tempo (mortes e atos marcantes{'' if corte is atos else f'; {k} de {len(atos)} atos'})"
    return ["", titulo, ""] + ([t for _, t in sorted(mortes + corte)] or ["- nada marcante"])


def por_pessoa(log: EventLog, k: int = 40) -> list[str]:
    """O que cada um fez, contando só ações aceitas."""
    pessoas = log.db.execute("SELECT pid, name, age, job FROM people WHERE run_id=? ORDER BY pid", (log.run_id,)).fetchall()
    feitos: dict[str, Counter] = {}
    morreu = {}
    for e in log.events():
        if e["type"] == "morte":
            morreu[e["payload"].get("vitima")] = f"morreu em t{e['tick']} ({e['payload'].get('causa')})"
        elif e["status"] == "accepted" and "intencao" in e["payload"]:
            feitos.setdefault(e["actor"], Counter())[e["type"]] += 1
    out = ["", "## Cada pessoa", ""]
    for pid, nome, idade, job in pessoas[:k]:
        acoes = ", ".join(f"{a} {n}" for a, n in feitos.get(pid, Counter()).most_common())
        out.append(f"- **{nome}** ({idade} anos, {job}), {morreu.get(pid, 'terminou vivo(a)')}: {acoes or 'nenhuma ação'}")
    return out


def report_markdown(log: EventLog) -> str:
    s = summarize(log)
    if s.get("cenario", "surto") != "surto":
        return report_sociedade(log, s)
    run = log.db.execute("SELECT seed, condition, brain FROM runs WHERE run_id=?", (log.run_id,)).fetchone()
    lines = [f"# Execução {log.run_id}", "",
             f"- Semente: {run[0]} · Condição: `{run[1]}` · Cérebro: `{run[2]}`",
             f"- Censo final: {s['censo_final']}", f"- Mordidas: {s['mordidas']}", "",
             "## Marcos (tempo simulado)", "", "| Marco | Habitantes que chegaram | Primeiro | Mediana |",
             "|---|---|---|---|"]
    label = {"t_contact": "Viu o atacante", "t_notice": "Percebeu algo errado", "t_belief": "Acreditou no perigo (≥0,6)",
             "t_warn": "Avisou alguém", "t_precaution": "Tomou precaução", "t_first_label": "Usou a palavra 'zumbi'"}
    for k, name in label.items():
        v = s[k]
        med = None if v["mediana"] is None else int(v["mediana"])
        lines.append(f"| {name} | {v['n']} | {tick_to_clock(v['primeiro'])} | {tick_to_clock(med)} |")
    lines += ["", "## Leis criadas pelos habitantes", ""]
    inst = institutions(log)
    if not inst:
        lines.append("Nenhuma regra foi proposta.")
    for p in inst:
        votes = ", ".join(f"{k}: {v}" for k, v in p["votos"].items()) or "sem votos"
        lines.append(f"- **{p['id']}** ({tick_to_clock(p['tick'])}, {p['predio']}) — \"{p['texto']}\" "
                     f"— proposta por **{p['autor']}**, {p['procedimento']} → **{p['resultado']}** ({votes})")
    edges = warning_network(log)
    lines += ["", f"## Difusão de avisos: {len(edges)} vezes alguém ouviu um alerta", ""]
    for a, b, t in edges[:15]:
        lines.append(f"- {tick_to_clock(t)}: {a} → {b}")
    if len(edges) > 15:
        lines.append(f"- … mais {len(edges) - 15}")
    lines += ["", f"Ações rejeitadas pelo motor: {s['rejeitadas']}",
              f"Origem das decisões: {s['origem_decisoes']}"]
    if s["llm"]["chamadas"]:
        lines.append(f"Chamadas ao LLM: {s['llm']}")
    return "\n".join(lines)
