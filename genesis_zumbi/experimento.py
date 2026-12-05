"""Protocolo: várias sementes pareadas x condições, com tabela comparativa.

  python -m genesis_zumbi.experimento --seeds 10 --out resultados/experimento_mock.md
"""
from __future__ import annotations

import argparse
import statistics
from pathlib import Path

from .brains.llm import LLMBrain, make_client
from .brains.mock import MockBrain
from .config import CONDITIONS, Scenario
from .engine import Simulation
from .eventlog import EventLog
from .metrics import institutions, summarize, tick_to_clock

KEYS = ["t_notice", "t_belief", "t_warn", "t_precaution"]


def run_one(seed: int, condition: str, brain_spec: str, humans: int, ticks: int, db: str | None) -> dict:
    sc = Scenario(seed=seed, condition=condition, n_humans=humans, ticks=ticks)
    log = EventLog(db or ":memory:")
    brain = MockBrain(seed) if brain_spec == "mock" else LLMBrain(make_client(brain_spec), log, seed,
                                                                 model_tag=brain_spec)
    sim = Simulation(sc, brain, log)
    sim.run()
    s = summarize(log)
    s["leis"] = len(institutions(log))
    s["leis_adotadas"] = sum(p["resultado"] == "adotada" for p in institutions(log))
    return s


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--first-seed", type=int, default=1000)
    ap.add_argument("--brain", default="mock")
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=432)
    ap.add_argument("--dbdir", default=None, help="pasta para guardar um SQLite por execução")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    rows = {c: [] for c in CONDITIONS}
    for seed in range(args.first_seed, args.first_seed + args.seeds):
        for c in CONDITIONS:
            db = None
            if args.dbdir:
                Path(args.dbdir).mkdir(parents=True, exist_ok=True)
                db = str(Path(args.dbdir) / f"s{seed}_{c}.sqlite")
            rows[c].append(run_one(seed, c, args.brain, args.humans, args.ticks, db))

    def med(vals):
        vals = [v for v in vals if v is not None]
        return statistics.median(vals) if vals else None

    lines = [f"# Experimento do zumbi — {args.seeds} sementes pareadas, cérebro `{args.brain}`, "
             f"{args.humans} habitantes, {args.ticks} turnos de 10 min", "",
             "Mediana entre sementes da *mediana por cidade* de cada marco (tempo simulado desde o início, 08h do dia 1).",
             "", "| Indicador | " + " | ".join(CONDITIONS) + " |", "|---|" + "---|" * len(CONDITIONS)]
    for k in KEYS:
        cells = []
        for c in CONDITIONS:
            m = med([r[k]["mediana"] for r in rows[c]])
            n = med([r[k]["n"] for r in rows[c]])
            cells.append(f"{tick_to_clock(None if m is None else int(m))} (n≈{n})")
        lines.append(f"| {k} | " + " | ".join(cells) + " |")
    for label, fn in [
        ("mordidas", lambda r: r["mordidas"]),
        ("vivos no fim (inclui mordidos)", lambda r: r["censo_final"]["human"] + r["censo_final"]["incubating"]),
        ("viraram atacantes", lambda r: r["censo_final"]["zombie"]),
        ("abrigados no fim", lambda r: r["censo_final"]["abrigados"]),
        ("leis propostas", lambda r: r["leis"]),
        ("leis adotadas", lambda r: r["leis_adotadas"]),
    ]:
        lines.append(f"| {label} | " + " | ".join(f"{med([fn(r) for r in rows[c]])}" for c in CONDITIONS) + " |")
    lines += ["", "Valores por semente (mordidas / vivos no fim):", ""]
    for i in range(args.seeds):
        lines.append(f"- semente {args.first_seed + i}: " + " · ".join(
            f"{c}: {rows[c][i]['mordidas']} / {rows[c][i]['censo_final']['human'] + rows[c][i]['censo_final']['incubating']}"
            for c in CONDITIONS))
    md = "\n".join(lines)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(md + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
