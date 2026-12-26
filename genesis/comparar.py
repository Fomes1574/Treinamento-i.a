"""Cidades gêmeas: a mesma cidade (mesma semente, mesmas pessoas) com uma regra trocada.

  python -m genesis.comparar --cenario agua                       # cada variante contra o controle, 10 cidades
  python -m genesis.comparar --cenario muro --controle fechados_sem_feira --variantes fechados
  python -m genesis.comparar --cenario cidade --mudar agua_tarifa_m3=20 --mudar "jornada_horas=12"

Cada cidade é comparada só com a sua gêmea. O resultado diz em quantas cidades a diferença foi para o mesmo lado e a
chance de isso acontecer por acaso (teste do sinal). Uma rodada só não prova nada: a sorte também muda as cidades.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
from concurrent.futures import ProcessPoolExecutor
from math import comb
from pathlib import Path

from .lote import rodar
from .run import parse_params

BASICOS = ("bem_estar_medio", "populacao_viva", "mortes_criancas", "mortes_fome", "mortes_doenca", "nascimentos",
           "dinheiro_mediano", "gini_riqueza", "horas_semana", "endividados", "roubos", "mortes_violentas", "doacoes",
           "amizades", "desafetos", "agua_litros_pessoa", "sem_agua", "gasto_agua_pct", "gasto_comida_pct",
           "gasto_transporte_pct", "horas_transito_semana", "servicos_pct", "imposto_pct", "medidas", "golpes",
           "fatos_conhecidos", "bancas", "buracos_no_muro")


def teste_do_sinal(mais: int, menos: int) -> float:
    """Chance de um desequilíbrio igual ou maior se a mudança não fizesse diferença (bicaudal; empates ficam fora)."""
    n = mais + menos
    if n == 0:
        return 1.0
    k = max(mais, menos)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n)


def comparar(controle: list[dict], tratado: list[dict]) -> list[dict]:
    a, b = {r["seed"]: r for r in controle}, {r["seed"]: r for r in tratado}
    sementes = sorted(set(a) & set(b))
    chaves = [k for k in a[sementes[0]] if k.startswith("ind.")] if sementes else []
    out = []
    for k in chaves:
        pares = [(a[s].get(k), b[s].get(k)) for s in sementes]
        pares = [(x, y) for x, y in pares if all(isinstance(v, (int, float)) for v in (x, y))]
        if not pares:
            continue
        dif = [y - x for x, y in pares]
        mais, menos = sum(d > 0 for d in dif), sum(d < 0 for d in dif)
        out.append({"indicador": k[4:], "controle": statistics.median(x for x, _ in pares),
                    "mudanca": statistics.median(y for _, y in pares), "diferenca": statistics.median(dif),
                    "mais": mais, "menos": menos, "n": len(pares), "p": teste_do_sinal(mais, menos)})
    return out


def leitura(d: dict, n_testes: int) -> str:
    if d["mais"] == d["menos"] == 0:
        return "igual em todas"
    lado, k = ("maior", d["mais"]) if d["mais"] >= d["menos"] else ("menor", d["menos"])
    if d["p"] * n_testes < 0.05:
        forca = "efeito claro"
    elif d["p"] < 0.05:
        forca = "provável"
    else:
        forca = "pode ser acaso"
    return f"{lado} em {k} de {d['n']} ({forca})"


def markdown(titulo: str, blocos: dict[str, list[dict]], args) -> str:
    lin = [f"# {titulo}", "", f"{args.sementes} cidades gêmeas, {args.humans} habitantes, {args.ticks or 'padrão de'} turnos, "
           f"cérebro `{args.brain}`. Controle: `{args.controle}`.", ""]
    for nome, linhas in blocos.items():
        vistos = [d for d in linhas if args.tudo or d["indicador"] in BASICOS]
        vistos.sort(key=lambda d: (BASICOS.index(d["indicador"]) if d["indicador"] in BASICOS else 99, d["indicador"]))
        lin += [f"## {nome}", "", "| indicador | controle | com a mudança | diferença mediana | leitura |", "|---|---|---|---|---|"]
        testes = sum(d["mais"] + d["menos"] > 0 for d in vistos)      # indicador que não mudou em nenhuma cidade não conta
        for d in vistos:
            lin.append(f"| {d['indicador']} | {d['controle']:g} | {d['mudanca']:g} | {round(d['diferenca'], 3):+g} | {leitura(d, testes)} |")
        lin.append("")
    lin += ["\"Efeito claro\" já desconta que olhamos vários indicadores de uma vez; \"provável\" não desconta.",
            "`bem_estar_medio` é um índice para comparar cidades simuladas, com pesos em parte hipotéticos (genesis/referencias.py).",
            "Os resultados valem para este modelo e este cérebro; não são previsão sobre o mundo real."]
    return "\n".join(lin) + "\n"


def main(argv=None) -> dict:
    from .cenarios import get
    ap = argparse.ArgumentParser(description="Compara cidades gêmeas com uma regra trocada")
    ap.add_argument("--cenario", required=True)
    ap.add_argument("--controle", default=None, help="variante de controle (padrão: a do cenário)")
    ap.add_argument("--variantes", default=None, help="separadas por vírgula (padrão: todas as outras)")
    ap.add_argument("--mudar", action="append", metavar="NOME=VALOR", help="em vez de variantes: troca estes parâmetros")
    ap.add_argument("--param", action="append", metavar="NOME=VALOR", help="parâmetro igual nas duas cidades")
    ap.add_argument("--sementes", type=int, default=10)
    ap.add_argument("--primeira-semente", type=int, default=1)
    ap.add_argument("--humans", type=int, default=30)
    ap.add_argument("--ticks", type=int, default=None)
    ap.add_argument("--brain", default="mock")
    ap.add_argument("--processos", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--tudo", action="store_true", help="mostra todos os indicadores")
    ap.add_argument("--saida", default=None, help="arquivo .md (grava também um .json ao lado)")
    args = ap.parse_args(argv)
    try:
        cls = get(args.cenario)
        args.controle = args.controle or getattr(cls, "VARIANTE_PADRAO", None) or next(iter(cls.VARIANTES))
        base, mudar = parse_params(args.param), parse_params(args.mudar)
        if mudar:
            testes = {", ".join(args.mudar): (args.controle, {**base, **mudar})}
        else:
            nomes = args.variantes.split(",") if args.variantes else [v for v in cls.VARIANTES if v != args.controle]
            testes = {v: (v, base) for v in nomes}
        if args.sementes < 1 or not testes:
            raise ValueError("Informe ao menos uma cidade e uma mudança para comparar.")
        for v in (args.controle, *(v for v, _ in testes.values())):
            if v not in cls.VARIANTES:
                raise ValueError(f"variante '{v}' não existe em '{args.cenario}' (opções: {', '.join(cls.VARIANTES)})")
        grupos = {"": (args.controle, base), **testes}
        jobs = [(g, {"cenario": args.cenario, "variante": v, "seed": s, "params": p, "varredura": "",
                     "humans": args.humans, "ticks": args.ticks, "brain": args.brain})
                for g, (v, p) in grupos.items()
                for s in range(args.primeira_semente, args.primeira_semente + args.sementes)]
        proc = args.processos if args.brain == "mock" else 1
        if proc > 1:
            with ProcessPoolExecutor(proc) as ex:
                linhas = list(ex.map(rodar, [j for _, j in jobs]))
        else:
            linhas = [rodar(j) for _, j in jobs]
    except ValueError as e:
        raise SystemExit(str(e)) from e
    por: dict[str, list[dict]] = {}
    for (g, _), r in zip(jobs, linhas):
        por.setdefault(g, []).append(r)
    blocos = {g: comparar(por[""], por[g]) for g in testes}
    texto = markdown(cls.NOME, blocos, args)
    if args.saida:
        saida = Path(args.saida)
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(texto, encoding="utf-8")
        saida.with_suffix(".json").write_text(json.dumps(blocos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(texto)
    return blocos


if __name__ == "__main__":
    main()
