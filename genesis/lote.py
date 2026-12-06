"""Execuções em lote: cenários x variantes x sementes (x varreduras de parâmetros), em paralelo.

  python -m genesis.lote --cenarios escassez,meteoro --sementes 10
  python -m genesis.lote --cenarios inflacao --variantes inflacao_20,controle_3 --sementes 20 --processos 4
  python -m genesis.lote --cenarios muro --varrer fracao_rica=0.1,0.3,0.5 --sementes 5 --ticks 730
  python -m genesis.lote --cenarios seca --sementes 3 --dbdir resultados/lote_seca   # guarda cada SQLite

Saídas (em --saida, padrão resultados/lote_<data>):
  execucoes.csv   uma linha por execução (indicadores finais + resumo)
  resumo.md       mediana, mínimo e máximo por cenário/variante/varredura
  resumo.json     o mesmo, para outros programas
Execuções com a mesma semente em variantes diferentes são pareadas: a cidade inicial é a mesma.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .run import make_arbitro, make_brain, parse_params


def plano(cenarios: list[str], variantes: list[str] | None, sementes: list[int], varrer: dict[str, list[str]],
          params: dict) -> list[dict]:
    from .cenarios import get
    jobs = []
    sweep_keys = sorted(varrer)
    combos = list(itertools.product(*(varrer[k] for k in sweep_keys))) or [()]
    for cid in cenarios:
        cls = get(cid)
        vs = [v for v in (variantes or list(cls.VARIANTES)) if v in cls.VARIANTES]
        if not vs:
            raise ValueError(f"nenhuma das variantes pedidas existe em '{cid}' (opções: {', '.join(cls.VARIANTES)})")
        for v, combo, s in itertools.product(vs, combos, sementes):
            p = dict(params)
            p.update(dict(zip(sweep_keys, combo)))
            jobs.append({"cenario": cid, "variante": v, "seed": s, "params": p,
                         "varredura": ",".join(f"{k}={x}" for k, x in zip(sweep_keys, combo))})
    return jobs


def rodar(job: dict) -> dict:
    from .config import Scenario
    from .engine import Simulation
    from .eventlog import EventLog
    from .metrics import institutions, summarize
    t0 = time.time()
    sc = Scenario(seed=job["seed"], cenario=job["cenario"], condition=job["variante"], n_humans=job["humans"],
                  ticks=job.get("ticks"), params=job["params"])
    sc.validate()
    log = EventLog(job.get("db") or ":memory:")
    brain = make_brain(job["brain"], log, job["seed"], sc)
    sim = Simulation(sc, brain, log, arbitro=make_arbitro(job.get("arbitro", "auto"), brain, log))
    sim.run()
    s = summarize(log)
    inst = institutions(log)
    row = {"cenario": job["cenario"], "variante": job["variante"], "varredura": job["varredura"],
           "seed": job["seed"], "run_id": log.run_id, "turnos": sim.tick, "segundos": round(time.time() - t0, 2),
           "leis_propostas": len(inst), "leis_adotadas": sum(p["resultado"] == "adotada" for p in inst)}
    censo = s.get("censo_final") or {}
    row["vivos"] = censo.get("human")
    row["mortos"] = censo.get("dead")
    for k, v in (s.get("indicadores_finais") or {}).items():
        row[f"ind.{k}"] = v
    for k, v in s.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            row[k] = v
        elif isinstance(v, dict) and k in ("mortes_por_causa",):
            for kk, vv in v.items():
                row[f"{k}.{kk}"] = vv
        elif isinstance(v, dict) and "mediana" in v:      # marcos do surto
            row[f"{k}.mediana"] = v["mediana"]
            row[f"{k}.n"] = v["n"]
    log.close() if hasattr(log, "close") else None
    return row


def agregar(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r["cenario"], r["variante"], r["varredura"]), []).append(r)
    out = []
    for (c, v, w), rs in groups.items():
        keys = sorted({k for r in rs for k, x in r.items()
                       if isinstance(x, (int, float)) and not isinstance(x, bool) and k not in ("seed",)})
        stats = {}
        for k in keys:
            vals = [r[k] for r in rs if isinstance(r.get(k), (int, float))]
            if vals:
                stats[k] = {"mediana": statistics.median(vals), "min": min(vals), "max": max(vals), "n": len(vals)}
        out.append({"cenario": c, "variante": v, "varredura": w, "execucoes": len(rs), "stats": stats})
    return out


def markdown(agg: list[dict], args) -> str:
    from .cenarios import get
    lines = [f"# Lote — cérebro `{args.brain}`, {args.humans} habitantes, sementes {args.primeira_semente}"
             f"…{args.primeira_semente + args.sementes - 1}", ""]
    by_c: dict[str, list[dict]] = {}
    for a in agg:
        by_c.setdefault(a["cenario"], []).append(a)
    for c, items in by_c.items():
        cls = get(c)
        lines += [f"## {cls.NOME} (`{c}`)", "", cls.DESCRICAO, ""]
        destaque = [f"ind.{k}" for k in cls.INDICADORES_DESTAQUE]
        keys = destaque + [k for k in ("vivos", "mortos", "leis_propostas", "leis_adotadas", "roubos", "doacoes",
                                       "acoes_livres", "projetos_concluidos", "t_notice.mediana", "t_warn.mediana",
                                       "mordidas") if any(k in a["stats"] for a in items)]
        keys = [k for k in dict.fromkeys(keys) if any(k in a["stats"] for a in items)]
        lines.append("| variante | varredura | n | " + " | ".join(k.replace("ind.", "") for k in keys) + " |")
        lines.append("|---|---|---|" + "---|" * len(keys))
        for a in items:
            cells = []
            for k in keys:
                st = a["stats"].get(k)
                cells.append("—" if st is None else f"{_fmt(st['mediana'])} ({_fmt(st['min'])}–{_fmt(st['max'])})")
            lines.append(f"| {a['variante']} | {a['varredura'] or '—'} | {a['execucoes']} | " + " | ".join(cells) + " |")
        lines.append("")
    lines.append("Valores: mediana entre sementes (mínimo–máximo).")
    return "\n".join(lines)


def _fmt(x) -> str:
    if isinstance(x, float):
        return f"{x:.2f}".rstrip("0").rstrip(".") if abs(x) < 1e6 else f"{x:.3g}"
    return str(x)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Genesis: execuções em lote")
    ap.add_argument("--cenarios", default="surto", help="lista separada por vírgulas, ou 'todos'")
    ap.add_argument("--variantes", default=None, help="lista separada por vírgulas (padrão: todas)")
    ap.add_argument("--sementes", type=int, default=5)
    ap.add_argument("--primeira-semente", type=int, default=1000)
    ap.add_argument("--param", action="append", metavar="NOME=VALOR", help="parâmetro fixo para todas as execuções")
    ap.add_argument("--varrer", action="append", metavar="NOME=V1,V2", help="varre os valores de um parâmetro")
    ap.add_argument("--brain", default="mock")
    ap.add_argument("--arbitro", default="auto", choices=["auto", "regras", "llm"])
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=None, help="turnos (padrão: duração de cada cenário)")
    ap.add_argument("--processos", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--dbdir", default=None, help="pasta para guardar um SQLite por execução")
    ap.add_argument("--saida", default=None)
    args = ap.parse_args(argv)

    from .cenarios import catalogo_ids
    cenarios = catalogo_ids() if args.cenarios == "todos" else [c.strip() for c in args.cenarios.split(",") if c.strip()]
    variantes = [v.strip() for v in args.variantes.split(",")] if args.variantes else None
    varrer = {}
    for k, v in parse_params(args.varrer).items():
        varrer[k] = [x.strip() for x in v.split(",") if x.strip()]
    sementes = list(range(args.primeira_semente, args.primeira_semente + args.sementes))
    try:
        jobs = plano(cenarios, variantes, sementes, varrer, parse_params(args.param))
    except ValueError as e:
        raise SystemExit(str(e))
    saida = Path(args.saida or f"resultados/lote_{time.strftime('%Y%m%d_%H%M%S')}")
    saida.mkdir(parents=True, exist_ok=True)
    if args.dbdir:
        Path(args.dbdir).mkdir(parents=True, exist_ok=True)
    for j in jobs:
        j.update(brain=args.brain, humans=args.humans, ticks=args.ticks, arbitro=args.arbitro)
        if args.dbdir:
            tag = f"{j['cenario']}_{j['variante']}_{j['varredura'].replace('=', '-').replace(',', '_')}_s{j['seed']}"
            j["db"] = str(Path(args.dbdir) / f"{tag.replace('__', '_')}.sqlite")
    print(f"{len(jobs)} execuções em {args.processos} processo(s)…", flush=True)
    t0 = time.time()
    rows = []
    if args.processos <= 1 or args.brain != "mock":     # LLM: sequencial (a GPU é o gargalo)
        for i, j in enumerate(jobs, 1):
            rows.append(rodar(j))
            print(f"  [{i}/{len(jobs)}] {j['cenario']}/{j['variante']} {j['varredura']} s{j['seed']}", flush=True)
    else:
        with ProcessPoolExecutor(max_workers=args.processos) as ex:
            for i, r in enumerate(ex.map(rodar, jobs), 1):
                rows.append(r)
                print(f"  [{i}/{len(jobs)}] {r['cenario']}/{r['variante']} {r['varredura']} s{r['seed']}", flush=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(saida / "execucoes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    agg = agregar(rows)
    (saida / "resumo.json").write_text(json.dumps(agg, ensure_ascii=False, indent=2), encoding="utf-8")
    md = markdown(agg, args)
    (saida / "resumo.md").write_text(md + "\n", encoding="utf-8")
    print(md)
    print(f"\n{len(rows)} execuções em {time.time() - t0:.0f}s → {saida}/")


if __name__ == "__main__":
    main()
