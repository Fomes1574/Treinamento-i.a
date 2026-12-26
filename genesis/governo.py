"""Experimento opcional de prefeituras. Execute python -m genesis.governo --help."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import random
from statistics import median

from pydantic import BaseModel, ConfigDict, Field

from .brains.llm import OllamaClient
from .brains.mock import MockBrain
from .cenarios.sociedade import Sociedade
from .config import Scenario
from .engine import Simulation

MODOS = ("algoritmo", "eleito", "llm", "humano")
METAS = {"trabalho": "dias_pagos", "igualdade": "gini_riqueza",
         "alimentacao": "famintos", "poder_de_compra": "racoes_mediana"}
TAXAS = (0, 5, 10, 15, 20, 25, 30)


class Proposta(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    taxa: int = Field(ge=0, le=30, multiple_of=5)


class Cidade(Sociedade):
    """Só nesta variante, a folha paga financia um dividendo diário."""
    def __init__(self, sim):
        super().__init__(sim)
        self.taxa = self.caixa = self.arrecadado = self.dias_pagos = 0

    def _a_trabalhar(self, p, it):
        ok, texto, dados, vistos = super()._a_trabalhar(p, it)
        if ok and "salario" in dados:
            self.dias_pagos += 1
            imposto = round(dados["salario"] * self.taxa)  # centavos
            self.credit(p, "dinheiro", -imposto / 100)
            self.caixa += imposto
            self.arrecadado += imposto
            dados["imposto_centavos"] = imposto
            texto += f" Retenção de R$ {imposto / 100:.2f}."
        return ok, texto, dados, vistos

    def fatos_publicos(self):
        out = super().fatos_publicos()
        if self.taxa:          # quem paga sabe que paga, e quem recebe sabe de onde vem
            out.append(f"A prefeitura retém {self.taxa}% de cada salário e reparte o total igualmente entre os moradores.")
        return out

    def completar_obs(self, p, obs):
        super().completar_obs(p, obs)
        obs.status["retencao"] = self.taxa / 100

    def depois_das_acoes(self):
        super().depois_das_acoes()
        moradores = self.vivos()
        if not moradores or self.caixa < len(moradores):
            return
        valor, self.caixa = divmod(self.caixa, len(moradores))
        for p in moradores:
            self.credit(p, "dinheiro", valor / 100)
        self.sim.log.emit(self.sim.tick, None, "dividendo",
                          dict(centavos_por_pessoa=valor, pessoas=len(moradores)), status="engine")

    def boletim(self):
        ind = self.indicadores()
        preco = self.preco()
        saldos = [p.recursos["dinheiro"] / preco for p in self.vivos()]
        return {k: ind[k] for k in ("populacao_viva", "gini_riqueza", "famintos",
                                    "mortes_fome", "preco_comida", "roubos")} | {
            "taxa": self.taxa, "dias_pagos": self.dias_pagos,
            "arrecadacao_centavos": self.arrecadado, "caixa_centavos": self.caixa,
            "racoes_mediana": round(median(saldos), 3) if saldos else None}


class ConfigCidade(Scenario):
    def cenario_cls(self):
        return Cidade


def criar(seed, pessoas, dias):
    cfg = ConfigCidade(seed=seed, cenario="sociedade", n_humans=pessoas, ticks=dias)
    return Simulation(cfg, MockBrain(seed))


def preferencia(p):
    # Regra do cérebro algorítmico neste experimento, sem consultar terceiros.
    return 15 * (1 + p.traits["empatia"] - p.traits["egoismo"])


class Prefeitura:
    def __init__(self, sim, modo, meta="trabalho", cliente=None, ler=input):
        if modo not in MODOS or meta not in METAS:
            raise ValueError("Governo ou meta desconhecido")
        self.sim, self.modo, self.meta = sim, modo, meta
        if modo == "llm" and cliente is None:
            raise ValueError("Informe o cliente da LLM")
        self.cliente, self.ler = cliente, ler
        self.rng = random.Random(f"{sim.cfg.seed}-prefeitura")
        self.titular = None
        self.proxima_eleicao = 0
        self.saldos = {}
        self.referencia = None
        self.rodada = 0

    def _eleito(self, cidade):
        # Ser expulso de um prédio (cidade.banidos: prédio -> pessoas) não tira direitos políticos. Estar preso, sim.
        adultos = {p.pid: p for p in cidade.vivos() if p.age >= 18 and p.pid not in cidade.presos}
        if self.titular not in adultos or self.rodada >= self.proxima_eleicao:
            candidatos = self.rng.sample(list(adultos), min(3, len(adultos)))
            if self.titular in adultos and self.titular not in candidatos:
                candidatos[0] = self.titular
            votos = Counter()
            preco = cidade.preco()
            plataformas = {cid: min(TAXAS, key=lambda t: abs(t - preferencia(adultos[cid])))
                           for cid in candidatos}
            for pid, p in adultos.items():
                saldo = p.recursos["dinheiro"] / preco
                variacao = saldo - self.saldos.get(pid, saldo)
                self.saldos[pid] = saldo

                def apoio(cid):
                    balanco = max(-8, min(8, variacao)) if cid == self.titular else 0
                    return balanco - abs(preferencia(p) - plataformas[cid]) + self.rng.uniform(-3, 3)

                votos[max(candidatos, key=apoio)] += 1
            self.titular = votos.most_common(1)[0][0] if votos else None
            self.proxima_eleicao = self.rodada + 8
            self.sim.log.emit(self.sim.tick, self.titular, "eleicao",
                              dict(votos=dict(votos), plataformas=plataformas), status="engine")
        if self.titular is None:
            return None
        p = adultos[self.titular]
        alvo = preferencia(p) + (5 if p.fome else 0) + self.rng.uniform(-4, 4)
        return min(TAXAS, key=lambda t: abs(t - alvo))

    def _algoritmo(self, boletim):
        if not self.rodada:
            return boletim["taxa"]  # primeira janela mede a referência
        valor = boletim[METAS[self.meta]]
        nota = -valor if self.meta in ("igualdade", "alimentacao") else valor
        if self.referencia is None or nota > self.referencia[0]:
            self.referencia = nota, boletim["taxa"]
        else:
            # Voltar à política anterior não desfaz consequências já vividas.
            anterior = self.referencia[1]
            self.referencia = None
            return anterior
        return self.rng.choice([t for t in TAXAS if t != boletim["taxa"]])

    def decidir(self):
        cidade = self.sim.cenario
        boletim = cidade.boletim()
        if not boletim["populacao_viva"]:
            return None
        erro = None
        if self.modo == "algoritmo":
            taxa = self._algoritmo(boletim)
        elif self.modo == "eleito":
            taxa = self._eleito(cidade)
            if taxa is None:
                erro = "cargo vago"
        else:
            contexto = json.dumps(boletim, ensure_ascii=False)
            regra = ("Escolha a porcentagem retida de cada salário e repartida igualmente "
                     "entre moradores ao fim do dia. Opções: 0, 5, 10, 15, 20, 25, 30.")
            if self.modo == "humano":
                while True:
                    entrada = self.ler(f"{contexto}\n{regra} Taxa (%): ").strip()
                    if entrada in map(str, TAXAS):
                        taxa = int(entrada)
                        break
            else:
                try:
                    direcao = "minimize" if self.meta in ("igualdade", "alimentacao") else "maximize"
                    bruto, _, _ = self.cliente.complete(
                        f"Você governa a cidade. {direcao} {METAS[self.meta]}. {regra} Responda em JSON.",
                        contexto, self.sim.cfg.seed + self.rodada, schema=Proposta.model_json_schema())
                    taxa = Proposta.model_validate_json(bruto).taxa
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                    erro, taxa = type(exc).__name__, None

        if taxa is not None:
            cidade.taxa = Proposta(taxa=taxa).taxa
        registro = dict(dia=self.sim.tick, modo=self.modo, titular=self.titular,
                        antes=boletim, proposta=taxa, vigente=cidade.taxa, erro=erro)
        self.sim.log.emit(self.sim.tick, self.titular, "politica_fiscal", registro,
                          status="rejected" if erro else "accepted", reason=erro)
        self.rodada += 1
        cidade.arrecadado = cidade.dias_pagos = 0
        return registro


def positivo(texto):
    n = int(texto)
    if n < 1:
        raise argparse.ArgumentTypeError("use um inteiro positivo")
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modos", nargs="+", choices=MODOS, default=["algoritmo", "eleito"])
    ap.add_argument("--meta", choices=METAS, default="trabalho", help="para algoritmo e LLM")
    ap.add_argument("--modelo", default="qwen3.5:4b")
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--pessoas", type=positivo, default=12)
    ap.add_argument("--periodos", type=positivo, default=3)
    ap.add_argument("--dias", type=positivo, default=30, help="dias por período")
    ap.add_argument("--saida", type=Path, help="novo arquivo JSON, sem sobrescrever")
    args = ap.parse_args()
    if args.saida and args.saida.exists():
        ap.error("a saída já existe")
    resultados = []
    falhas = 0
    for modo in args.modos:
        sim = criar(args.seed, args.pessoas, args.dias * args.periodos)
        with closing(sim.log.db):
            prefeitura = Prefeitura(sim, modo, args.meta, OllamaClient(args.modelo) if modo == "llm" else None)
            historico = []
            for _ in range(args.periodos):
                registro = prefeitura.decidir()
                if registro is None:
                    break
                if modo == "llm" and registro["erro"]:
                    falhas += 1
                fim = sim.advance(args.dias)
                registro["depois"] = sim.cenario.boletim()
                historico.append(registro)
                print(modo, sim.tick, registro["erro"] or "ok", registro["depois"], flush=True)
                if fim:
                    break
            resultados.append(dict(modo=modo, periodos=historico, eleicoes=sim.log.events("eleicao")))
    if args.saida:
        args.saida.parent.mkdir(exist_ok=True, parents=True)
        with args.saida.open("x", encoding="utf-8") as f:
            json.dump(dict(config=vars(args) | {"saida": str(args.saida)}, cidades=resultados),
                      f, ensure_ascii=False, indent=2)
    if falhas:
        raise SystemExit(f"{falhas} decisão(ões) da LLM falharam. A taxa vigente foi preservada.")


if __name__ == "__main__":
    main()
