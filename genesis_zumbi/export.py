"""Contrato motor -> interface ("genesis-replay", versão 1).

A interface é só consumidora: tudo o que ela mostra vem daqui, que vem do motor e do registro.
O modo observador tem visão global; nada disto é enviado aos prompts dos habitantes.

Uso:
  python -m genesis_zumbi.export --seed 1002 --condition zombie_visible --out studio/data/demo_zumbi.js
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .brains.mock import MockBrain
from .config import CONDITIONS, Scenario
from .engine import Simulation
from .entities import DEAD, DESTROYED, HUMAN, INCUBATING, ZOMBIE
from .eventlog import EventLog
from .metrics import institutions, milestones, summarize
from .world import BUILDING_H, BUILDING_W, HEIGHT, WIDTH

CONTRACT = "genesis-replay"
CONTRACT_VERSION = 1
STATUS_CODE = {HUMAN: 0, INCUBATING: 1, ZOMBIE: 2, DEAD: 3, DESTROYED: 4}
SKIP_EVENTS = {"esperar", "mover", "ir_para", "mover_atacante", "surgimento", "crenca"}


def header(sim: Simulation) -> dict:
    w, c = sim.world, sim.cfg
    bnames = {b.bid: b.name for b in w.buildings.values()}
    return {
        "contrato": CONTRACT, "versao": CONTRACT_VERSION,
        "meta": {"run_id": sim.run_id, "semente": c.seed, "condicao": c.condition, "cerebro": sim.brain.name,
                 "hora_inicial": c.start_hour, "minutos_por_turno": c.minutes_per_tick, "turnos": c.ticks,
                 "cenario": c.to_dict()},
        "mapa": {"largura": WIDTH, "altura": HEIGHT,
                 "predios": [{"id": b.bid, "nome": b.name, "tipo": b.kind, "x0": b.x0, "y0": b.y0,
                              "w": BUILDING_W, "h": BUILDING_H, "porta": list(b.door)} for b in w.buildings.values()]},
        "pessoas": [{"id": p.pid, "nome": p.name, "idade": p.age, "profissao": p.job,
                     "casa": bnames.get(p.home), "trabalho": bnames.get(p.workplace) if p.workplace else None,
                     "tracos": p.traits, "aparencia": p.appearance, "forasteiro": p.is_outsider}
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
    return {"t": sim.tick, "relogio": sim.time_text(sim.tick)[0],
            "p": rows,
            "portas": [[int(b.locked), b.barricades, int(b.broken)] for b in sim.world.buildings.values()],
            "censo": sim.census()}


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
    return None


def events_for_ui(sim: Simulation, since_seq: int = 0) -> list[dict]:
    names = {p.pid: p.name if not p.is_outsider else f"forasteiro ({p.appearance})" for p in sim.people.values()}
    bnames = {b.bid: b.name for b in sim.world.buildings.values()}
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


def record(sim: Simulation, ticks: int | None = None) -> dict:
    data = header(sim)
    frames = [frame(sim)]
    for _ in range(ticks if ticks is not None else sim.cfg.ticks):
        sim.step()
        frames.append(frame(sim))
        if not sim.acting_humans():
            break
    sim.log.emit(sim.tick, None, "fim", sim.census(), status="engine")
    sim.log.commit()
    data["frames"] = frames
    data["eventos"] = events_for_ui(sim)
    data["leis"] = institutions(sim.log)
    data["marcos"] = milestones(sim.log)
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
    ap.add_argument("--condition", choices=CONDITIONS, default="zombie_visible")
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=432)
    ap.add_argument("--out", required=True, help=".js (para abrir sem servidor) ou .json")
    ap.add_argument("--key", default=None)
    args = ap.parse_args(argv)
    sim = Simulation(Scenario(seed=args.seed, condition=args.condition, n_humans=args.humans, ticks=args.ticks),
                     MockBrain(args.seed), EventLog())
    data = record(sim)
    if args.out.endswith(".json"):
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    else:
        write_js(data, args.out, args.key or f"{args.condition}-{args.seed}")
    print(f"{args.out}: {len(data['frames'])} quadros, {len(data['eventos'])} eventos, {len(data['leis'])} leis")


if __name__ == "__main__":
    main()
