"""Linha de comando: uma execução de qualquer cenário.

Exemplos:
  python -m genesis.run --listar
  python -m genesis.run --cenario surto --variante zombie_visible --seed 1000
  python -m genesis.run --cenario meteoro --variante sem_aviso --param impacto_em_anos=5
  python -m genesis.run --cenario inflacao --brain ollama:qwen3:8b --humans 20 --ticks 365 --db saida/run.sqlite
  python -m genesis.run --cenario seca          # cenário JSON da pasta cenarios/

Para várias execuções (sementes x variantes x cenários) use `python -m genesis.lote`.
"""
from __future__ import annotations

import argparse
import json
from contextlib import closing
from pathlib import Path

from . import checkpoint
from .brains.llm import LLMBrain, make_client
from .brains.mock import MockBrain
from .config import Scenario
from .engine import Simulation
from .eventlog import EventLog
from .metrics import report_markdown


def parse_params(items: list[str] | None) -> dict:
    """['a=1', 'b=sim'] -> {'a': '1', 'b': 'sim'} (o tipo é convertido pelo cenário)."""
    out = {}
    for item in items or []:
        k, sep, v = item.partition("=")
        if not sep or not k.strip():
            raise SystemExit(f"--param espera NOME=VALOR, recebeu '{item}'")
        out[k.strip()] = v.strip()
    return out


def make_brain(spec: str, log: EventLog, seed: int, sc: Scenario, enquadramento: bool = True,
               reflexao_dias: float = 7.0):
    if spec == "mock":
        return MockBrain(seed)
    return LLMBrain(make_client(spec), log, seed, every=sc.llm_every, salience=sc.llm_salience, model_tag=spec,
                    enquadramento=enquadramento, reflexao_dias=reflexao_dias)


def make_arbitro(spec: str, brain, log: EventLog):
    """regras (padrão com mock) | llm (usa o mesmo cliente do cérebro) | auto (llm se o cérebro for LLM)."""
    from .arbitro import ArbitroLLM, ArbitroRegras
    client = getattr(brain, "client", None)
    if spec == "regras" or client is None:
        if spec == "llm" and client is None:
            raise ValueError("--arbitro llm precisa de um cérebro LLM (ex.: --brain ollama:MODELO)")
        return ArbitroRegras()
    return ArbitroLLM(client, log, getattr(brain, "model_tag", None))


def build(args) -> Simulation:
    sc = Scenario(seed=args.seed, cenario=args.cenario, condition=args.variante or args.condition,
                  n_humans=args.humans, ticks=args.ticks, params=parse_params(args.param))
    sc.validate()
    if args.db:
        Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    log = EventLog(args.db or ":memory:")
    brain = make_brain(args.brain, log, args.seed, sc, enquadramento=not args.sem_enquadramento,
                       reflexao_dias=args.reflexao_dias)
    return Simulation(sc, brain, log, arbitro=make_arbitro(args.arbitro, brain, log))


def listar() -> str:
    from .cenarios import catalogo
    lines = []
    for c in catalogo():
        lines.append(f"{c['id']}  —  {c['nome']}  [{c.get('categoria', '')}]")
        lines.append(f"    {c['descricao']}")
        for v in c["variantes"]:
            ajuda = c["variantes_ajuda"].get(v, "")
            pad = " (padrão)" if v == c["variante_padrao"] else ""
            lines.append(f"    variante {v}{pad}: {ajuda}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Genesis: universos sociais simulados")
    ap.add_argument("--listar", action="store_true", help="lista cenários, variantes e parâmetros")
    ap.add_argument("--cenario", default="surto")
    ap.add_argument("--variante", default=None, help="variante do cenário (padrão: a do cenário)")
    ap.add_argument("--condition", default=None, help=argparse.SUPPRESS)   # nome antigo de --variante
    ap.add_argument("--param", action="append", metavar="NOME=VALOR", help="troca um parâmetro (repetível)")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--brain", default="mock", help="mock | ollama:MODELO | openai:MODELO | claude:MODELO")
    ap.add_argument("--arbitro", default="auto", choices=["auto", "regras", "llm"],
                    help="quem traduz ação livre em peça física (auto: LLM se o cérebro for LLM)")
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=None, help="turnos (padrão: duração do cenário)")
    ap.add_argument("--db", default=None, help="arquivo SQLite do registro (padrão: memória)")
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--pausar-no-turno", type=int, metavar="N", help="pausar após N turnos completos")
    modo.add_argument("--retomar", metavar="CHECKPOINT", help="continuar o Surto com mock a partir de um checkpoint")
    ap.add_argument("--checkpoint", metavar="ARQUIVO", help="novo SQLite para guardar a execução pausada")
    ap.add_argument("--report", default=None, help="salvar o relatório em Markdown")
    ap.add_argument("--quieto", action="store_true", help="não mostrar progresso")
    ap.add_argument("--sem-enquadramento", action="store_true",
                    help="LLM: não dizer ao modelo que ele é a pessoa (para comparar com o padrão)")
    ap.add_argument("--reflexao-dias", type=float, default=7.0,
                    help="LLM: a cada quantos dias cada habitante relê as lembranças e tira conclusões")
    ap.add_argument("--json", action="store_true", help="imprimir o resumo em JSON em vez do relatório")
    args = ap.parse_args(argv)
    if args.listar:
        print(listar())
        return
    if (args.pausar_no_turno is None) != (args.checkpoint is None):
        ap.error("--pausar-no-turno e --checkpoint devem ser usados juntos")
    if args.retomar:
        opts = ("cenario", "variante", "condition", "param", "seed", "humans", "ticks", "brain", "arbitro",
                "sem_enquadramento", "reflexao_dias")
        if any(getattr(args, opt) != ap.get_default(opt) for opt in opts):
            ap.error("--retomar usa as configurações salvas no checkpoint")
        if args.report and Path(args.report).resolve() == Path(args.retomar).resolve():
            ap.error("--report deve apontar para outro arquivo")
    if args.checkpoint:
        if args.cenario != "surto" or args.brain != "mock" or args.arbitro == "llm":
            ap.error("Checkpoints disponíveis para o cenário surto com cérebro mock e árbitro de regras")
        if Path(args.checkpoint).exists() or (args.db and Path(args.checkpoint).resolve() == Path(args.db).resolve()):
            ap.error("--checkpoint precisa apontar para um arquivo novo, separado de --db")
    try:
        sim = checkpoint.abrir(args.retomar, args.db) if args.retomar else build(args)
        with closing(sim.log.db):
            executar(args, sim)
    except (ValueError, OSError) as e:
        raise SystemExit(str(e)) from e


def executar(args, sim: Simulation) -> None:
    if args.pausar_no_turno is not None:
        turnos = args.pausar_no_turno
        if not 0 <= turnos < sim.cfg.ticks:
            raise ValueError("O turno da pausa deve ser menor que a duração da execução e maior ou igual a zero.")
        if not sim.advance(turnos):
            checkpoint.salvar(sim, args.checkpoint)
            if args.json:
                print(json.dumps({"checkpoint": args.checkpoint, "turnos_completos": sim.tick}, ensure_ascii=False))
            else:
                print(f"Execução pausada após {sim.tick} turnos. Checkpoint salvo em {args.checkpoint}.")
            return
        sim.run(ticks=0)
    elif args.brain == "mock" or args.quieto:
        sim.run(ticks=sim.cfg.ticks - sim.tick)
    else:                                   # LLM: mostra progresso (cada turno pode levar segundos)
        import sys
        import time
        t0, total = time.time(), sim.cfg.ticks

        def progresso(s):
            st = getattr(s.brain, "stats", {})
            el = time.time() - t0
            eta = el / max(1, s.tick) * (total - s.tick)
            print(f"\rturno {s.tick}/{total} · respostas do modelo {st.get('llm', '?')} · falhas "
                  f"{st.get('falha_transporte', 0) + st.get('falha_parse', 0)} · {el / 60:.1f} min · "
                  f"faltam ~{eta / 60:.0f} min   ", end="", file=sys.stderr, flush=True)
        sim.run(ao_turno=progresso)
        print(file=sys.stderr)
    if args.json:
        from .metrics import summarize
        print(json.dumps(summarize(sim.log), ensure_ascii=False, indent=2, default=str))
        return
    md = report_markdown(sim.log)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(md + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
