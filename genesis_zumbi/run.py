"""Linha de comando.

Exemplos:
  python -m genesis_zumbi.run --seed 1000 --condition zombie_visible
  python -m genesis_zumbi.run --brain ollama:qwen3:8b --humans 20 --ticks 144 --db saida/run.sqlite
  python -m genesis_zumbi.run --brain claude:claude-haiku-5-5 --humans 10 --ticks 72
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .brains.llm import LLMBrain, make_client
from .brains.mock import MockBrain
from .config import CONDITIONS, Scenario
from .engine import Simulation
from .eventlog import EventLog
from .metrics import report_markdown


def build(args) -> Simulation:
    sc = Scenario(seed=args.seed, condition=args.condition, n_humans=args.humans, ticks=args.ticks)
    if args.db:
        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    log = EventLog(args.db or ":memory:")
    if args.brain == "mock":
        brain = MockBrain(args.seed)
    else:
        brain = LLMBrain(make_client(args.brain), log, args.seed, every=sc.llm_every, salience=sc.llm_salience,
                         model_tag=args.brain)
    return Simulation(sc, brain, log)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Genesis: surto zumbi numa cidade pequena")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--condition", choices=CONDITIONS, default="zombie_visible")
    ap.add_argument("--brain", default="mock", help="mock | ollama:MODELO | openai:MODELO | claude:MODELO")
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=432)
    ap.add_argument("--db", default=None, help="arquivo SQLite do registro (padrão: memória)")
    ap.add_argument("--report", default=None, help="salvar o relatório em Markdown")
    args = ap.parse_args(argv)
    sim = build(args)
    sim.run()
    md = report_markdown(sim.log)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(md + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
