"""Contrato motor -> interface ("genesis-replay", versão 2).

Versão 2 (aditiva sobre a 1): bloco `universo` (cenário, variante, ações, indicadores), `mapa.muros`
e `mapa.portoes`; por quadro, `ind` (indicadores globais), `x` (valores extras por pessoa, na ordem de
`universo.campos_pessoa`) e `portoes`. Quadros podem ser amostrados (`meta.passo`).

A interface é só consumidora: tudo o que ela mostra vem daqui, que vem do motor e do registro.
O modo observador tem visão global; nada disto é enviado aos prompts dos habitantes.

Uso:
  python -m genesis.export --seed 1002 --condition zombie_visible --out studio/data/demo_zumbi.js
  python -m genesis.export --cenario meteoro --variante aviso_curto --out studio/data/demo_meteoro.js
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .brains.mock import MockBrain
from .config import Scenario
from .engine import Simulation
from .entities import DEAD, DESTROYED, HUMAN, INCUBATING, ZOMBIE
from .eventlog import EventLog
from .metrics import institutions, milestones, summarize
from .world import BUILDING_H, BUILDING_W, HEIGHT, WIDTH

CONTRACT = "genesis-replay"
CONTRACT_VERSION = 2
STATUS_CODE = {HUMAN: 0, INCUBATING: 1, ZOMBIE: 2, DEAD: 3, DESTROYED: 4}
SKIP_EVENTS = {"esperar", "mover", "ir_para", "mover_atacante", "surgimento", "crenca",
               "trabalhar", "comprar", "vender", "travessia"}


def universo(sim: Simulation) -> dict:
    cls, c = sim.cenario_cls, sim.cfg
    info = cls.info()
    return {"id": info["id"], "nome": info["nome"], "descricao": info["descricao"], "categoria": info["categoria"],
            "variante": c.condition, "variante_ajuda": info["variantes_ajuda"].get(c.condition, ""),
            "mundo": sim.cenario.fatos_publicos() if hasattr(sim.cenario, "fatos_publicos") else [],
            "acoes": list(cls.ACOES), "indicadores_destaque": list(cls.INDICADORES_DESTAQUE),
            "campos_pessoa": list(cls.CAMPOS_PESSOA), "params": c.params}


def header(sim: Simulation, passo: int = 1) -> dict:
    w, c = sim.world, sim.cfg
    bnames = {b.bid: b.name for b in w.buildings.values()}
    return {
        "contrato": CONTRACT, "versao": CONTRACT_VERSION,
        "meta": {"run_id": sim.run_id, "semente": c.seed, "condicao": c.condition, "cerebro": sim.brain.name,
                 "hora_inicial": c.start_hour, "minutos_por_turno": c.minutes_per_tick, "turnos": c.ticks,
                 "cenario": c.to_dict(), "passo": passo},
        "universo": universo(sim),
        "mapa": {"largura": WIDTH, "altura": HEIGHT,
                 "predios": [{"id": b.bid, "nome": b.name, "tipo": b.kind, "x0": b.x0, "y0": b.y0,
                              "w": BUILDING_W, "h": BUILDING_H, "porta": list(b.door),
                              "distrito": w.districts.get(b.bid)} for b in w.buildings.values()],
                 "muros": sorted([list(cell) for cell in w.extra_walls]),
                 "portoes": [{"id": g.gid, "nome": g.name, "pos": list(g.pos)} for g in w.gates.values()]},
        "pessoas": [{"id": p.pid, "nome": p.name, "idade": p.age, "profissao": p.job,
                     "casa": bnames.get(p.home), "trabalho": bnames.get(p.workplace) if p.workplace else None,
                     "tracos": p.traits, "aparencia": p.appearance, "forasteiro": p.is_outsider,
                     "distrito": getattr(p, "distrito", None)}
                    for p in sorted(sim.people.values(), key=lambda q: q.pid)],
    }


def frame(sim: Simulation) -> dict:
    """Estado observável no início do turno `sim.tick` (depois de aplicar o turno anterior)."""
    people = sorted(sim.people.values(), key=lambda q: q.pid)
    rows = []
    for p in people:
        acao, pens, ok, res = sim.last_intent.get(p.pid, ("", "", True, ""))
        rows.append([p.pos[0], p.pos[1], STATUS_CODE[p.status], int(p.wounded),
                     round(p.danger, 2), acao, pens[:120], int(ok), res[:120]])
    out = {"t": sim.tick, "relogio": sim.time_text(sim.tick)[0],
           "p": rows,
           "portas": [[int(b.locked), b.barricades, int(b.broken)] for b in sim.world.buildings.values()],
           "censo": sim.census()}
    ind = sim.cenario.indicadores()
    if ind:
        out["ind"] = ind
    if sim.cenario_cls.CAMPOS_PESSOA:
        out["x"] = [sim.cenario.campos_pessoa(p) for p in people]
    if sim.world.gates:
        out["portoes"] = [[int(g.locked), int(g.broken), g.door_hp] for g in sim.world.gates.values()]
    w = sim.world
    if w.extra_walls:     # alinhado a mapa.muros (ordenado): [resistência %, altura, buraco]
        out["muro"] = [[int(round(100 * w.wall_hp.get(c, 0) / max(1e-9, w.wall_max.get(c, 1)))),
                        w.wall_height.get(c, 1), int(c in w.holes)] for c in sorted(w.extra_walls)]
    chao = [[c[0], c[1], round(v.get("comida", 0.0), 1), round(v.get("dinheiro", 0.0), 1)]
            for c, v in sorted(w.ground.items()) if any(x > 0 for x in v.values())]
    if chao:
        out["chao"] = chao
    vig = getattr(sim.cenario, "vigias", None)
    if vig:
        out["vigias"] = sorted(pid for pid, (_, t) in vig.items() if sim.tick - t <= 1)
    return out


def describe(e: dict, names: dict, bnames: dict) -> str | None:
    """Frase curta e factual para a linha do tempo (só do que está no registro)."""
    n = lambda pid: names.get(pid, pid or "?")  # noqa: E731
    a, pay, typ = e["actor"], e["payload"], e["type"]
    if typ == "mordida":
        return f"{n(a)} mordeu {n(pay['vitima'])}" + (" (morreu)" if pay.get("matou") else "")
    if typ == "morte":
        return f"{n(pay['vitima'])} morreu ({pay['causa']})"
    if typ == "transformacao":
        return f"{n(a)} se transformou" + (" depois de morto" if pay.get("reanimado") else "")
    if typ == "avistamento":
        return f"{n(pay['observador'])} viu o atacante {n(pay['alvo'])} pela primeira vez"
    if typ in ("falar", "gritar") and e["status"] == "accepted":
        verb = "gritou" if typ == "gritar" else "disse"
        return f"{n(a)} {verb}: \"{pay.get('texto', '')}\""
    if typ in ("trancar_porta", "destrancar_porta", "barricar") and e["status"] == "accepted":
        verb = {"trancar_porta": "trancou", "destrancar_porta": "destrancou", "barricar": "barricou"}[typ]
        return f"{n(a)} {verb} a porta da {bnames.get(pay.get('predio'), '?')}"
    if typ == "fugir" and e["status"] == "accepted":
        return f"{n(a)} fugiu de {n(pay.get('de'))}"
    if typ == "atacar" and e["status"] == "accepted":
        return f"{n(a)} atacou {n(pay.get('alvo'))} e {pay.get('resultado')}"
    if typ == "propor_regra" and e["status"] == "accepted":
        return f"{n(a)} propôs ({pay['procedimento']}) na {bnames.get(pay['predio'])}: \"{pay['texto']}\""
    if typ == "votar" and e["status"] == "accepted":
        return f"{n(a)} votou {pay['voto']} na {pay['proposta']}"
    if typ == "votacao_encerrada":
        return f"Votação {pay['proposta']} encerrada: {pay['resultado']} ({pay['sim']} sim, {pay['nao']} não)"
    if typ == "batidas":
        return f"Batidas na porta da {bnames.get(pay['predio'])} (resistência {pay['porta_hp']})"
    if typ == "porta_arrombada":
        return f"A porta da {bnames.get(pay['predio'])} foi arrombada"
    # ---- cenários de sociedade
    if typ in ("anuncio", "relatorio"):
        return f"📢 {pay.get('texto', '')}"
    if typ == "mudanca_mundo":
        return f"O mundo mudou: {pay.get('param')} = {pay.get('valor')}"
    if typ == "impacto":
        return f"☄ O meteoro atingiu a cidade ({len(pay.get('protegidos', []))} pessoas protegidas em abrigos)"
    if typ == "dar" and e["status"] == "accepted":
        return f"{n(a)} deu {pay.get('quantidade', '')} {pay.get('item', '')} para {n(pay.get('alvo'))}"
    if typ == "roubar" and e["status"] == "accepted":
        alvo = n(pay["alvo"]) if pay.get("alvo") else bnames.get(pay.get("de"), "o mercado")
        return f"{n(a)} tentou roubar {alvo}" + (" e conseguiu" if pay.get("sucesso") else " e foi pego(a)")
    if typ == "projeto" and e["status"] == "accepted" and "nome" in pay:
        return f"{n(a)} começou o projeto \"{pay['nome']}\" na {bnames.get(pay.get('predio'), '?')}"
    if typ == "projeto_concluido":
        return f"Projeto \"{pay.get('nome')}\" concluído na {bnames.get(pay.get('predio'), '?')}"
    if typ == "acao_livre" and e["status"] == "accepted":
        return f"{n(a)}: {pay.get('texto', '')}"
    if typ == "forcar_porta" and e["status"] == "accepted":
        return f"{n(a)} forçou {'o portão' if pay.get('portao') else 'uma porta'}"
    if typ == "muro_aberto":
        return f"🧱 {n(a)} abriu um buraco no muro"
    if typ == "muro_fechado":
        return f"🧱 {n(a)} tapou um buraco no muro"
    if typ == "muro_elevado":
        return f"🧱 {n(a)} deixou um trecho do muro mais alto (nível {pay.get('altura', '?')})"
    if typ == "arremessar" and e["status"] == "accepted":
        if pay.get("item") == "pedra":
            return f"{n(a)} arremessou uma pedra" + (" por cima do muro" if pay.get("por_cima") else "") + \
                (f" e acertou {n(pay['acertou'])}" if pay.get("acertou") else "")
        return f"{n(a)} jogou {pay.get('quantidade', '')} de {pay.get('item')}" + \
            (" por cima do muro" if pay.get("por_cima") else "") + ("" if pay.get("passou", True) else " (não passou)")
    if typ == "portao_arrombado":
        return f"O {bnames.get(pay.get('portao'), 'portão')} foi arrombado"
    return None


def events_for_ui(sim: Simulation, since_seq: int = 0) -> list[dict]:
    names = {p.pid: p.name if not p.is_outsider else f"forasteiro ({p.appearance})" for p in sim.people.values()}
    bnames = {b.bid: b.name for b in sim.world.buildings.values()}
    bnames.update({g.gid: g.name for g in sim.world.gates.values()})
    out = []
    for e in sim.log.events():
        if e["seq"] <= since_seq or e["type"] in SKIP_EVENTS or e["status"] == "rejected":
            continue
        text = describe(e, names, bnames)
        if text:
            out.append({"seq": e["seq"], "t": e["tick"], "tipo": e["type"], "ator": e["actor"], "texto": text,
                        "testemunhas": e["visible_to"]})
    return out


def memories_for_ui(sim: Simulation, k: int = 40) -> dict:
    return {pid: [{"t": m.tick, "tipo": m.kind, "texto": m.text, "fonte": m.source} for m in mems[-k:]]
            for pid, mems in sim.memories.items()}


def passo_auto(sim: Simulation, ticks: int | None = None, max_quadros: int = 600) -> int:
    n = ticks if ticks is not None else sim.cfg.ticks
    return max(1, -(-n // max_quadros))


def record(sim: Simulation, ticks: int | None = None, passo: int | None = None) -> dict:
    passo = passo or passo_auto(sim, ticks)
    data = header(sim, passo)
    frames = [frame(sim)]
    for _ in range(ticks if ticks is not None else sim.cfg.ticks):
        sim.step()
        fim = not sim.acting_humans() or sim.cenario.deve_parar()
        if sim.tick % passo == 0 or fim:
            frames.append(frame(sim))
        if fim:
            break
    if frames[-1]["t"] != sim.tick:
        frames.append(frame(sim))
    final = sim.census()
    ind = sim.cenario.indicadores()
    if ind:
        final["indicadores"] = ind
    sim.log.emit(sim.tick, None, "fim", final, status="engine")
    sim.log.commit()
    data["frames"] = frames
    data["eventos"] = events_for_ui(sim)
    data["leis"] = institutions(sim.log)
    data["marcos"] = milestones(sim.log) if sim.cfg.cenario == "surto" else {}
    data["resumo"] = summarize(sim.log)
    data["lembrancas"] = memories_for_ui(sim)
    return data


def write_js(data: dict, path: str | Path, key: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_text(f"window.GENESIS_RUNS=window.GENESIS_RUNS||{{}};window.GENESIS_RUNS[{json.dumps(key)}]={body};\n",
                    encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1002)
    ap.add_argument("--cenario", default="surto")
    ap.add_argument("--variante", "--condition", dest="variante", default=None)
    ap.add_argument("--param", action="append", metavar="NOME=VALOR")
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=None)
    ap.add_argument("--passo", type=int, default=None, help="guardar 1 quadro a cada N turnos (padrão: automático)")
    ap.add_argument("--out", required=True, help=".js (para abrir sem servidor) ou .json")
    ap.add_argument("--key", default=None)
    args = ap.parse_args(argv)
    from .run import parse_params
    sc = Scenario(seed=args.seed, cenario=args.cenario, condition=args.variante, n_humans=args.humans,
                  ticks=args.ticks if args.ticks is not None else (432 if args.cenario == "surto" else None),
                  params=parse_params(args.param))
    sc.validate()
    sim = Simulation(sc, MockBrain(args.seed), EventLog())
    data = record(sim, passo=args.passo)
    if args.out.endswith(".json"):
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    else:
        write_js(data, args.out, args.key or (f"{sc.condition}-{args.seed}" if args.cenario == "surto"
                                               else f"{args.cenario}-{sc.condition}-{args.seed}"))
    print(f"{args.out}: {len(data['frames'])} quadros, {len(data['eventos'])} eventos, {len(data['leis'])} leis")


if __name__ == "__main__":
    main()
