import json
import sys

import pytest

from genesis.governo import Prefeitura, criar, main
from genesis.intent import Intent


@pytest.fixture
def sim():
    s = criar(2, 12, 90)
    yield s
    s.log.db.close()


def test_salario_real_financia_dividendo_sem_criar_dinheiro(sim):
    c = sim.cenario
    c.taxa = 25
    p = next(q for q in c.vivos() if q.workplace and q.job != "estudante")
    p.pos = sim.world.buildings[p.workplace].interior()[0]
    antes = p.recursos["dinheiro"]
    ok, _, dados, _ = c._a_trabalhar(p, Intent(acao="trabalhar"))
    assert ok and c.caixa == dados["imposto_centavos"] > 0
    assert p.recursos["dinheiro"] == pytest.approx(antes + dados["salario"] - c.caixa / 100)
    total = c.caixa
    c.depois_das_acoes()
    d = sim.log.events("dividendo")[0]["payload"]
    assert d["centavos_por_pessoa"] * d["pessoas"] + c.caixa == total
    assert 0 <= c.caixa < len(c.vivos())


def test_sem_emprego_nao_arrecada(sim):
    p = sim.cenario.vivos()[0]
    p.workplace = None
    sim.cenario.taxa = 30
    assert not sim.cenario._a_trabalhar(p, Intent(acao="trabalhar"))[0]
    assert sim.cenario.arrecadado == sim.cenario.dias_pagos == 0


def test_algoritmo_reverte_e_volta_a_experimentar(sim):
    g = Prefeitura(sim, "algoritmo")
    assert g.decidir()["vigente"] == 0
    sim.cenario.dias_pagos = 10
    assert g.decidir()["vigente"] > 0
    sim.cenario.dias_pagos = 9
    assert g.decidir()["vigente"] == 0
    assert g.decidir()["vigente"] > 0


def test_eleicao_e_vacancia(sim):
    g = Prefeitura(sim, "eleito")
    anterior = g.decidir()["titular"]
    assert sim.people[anterior].age >= 18
    assert sum(sim.log.events("eleicao")[0]["payload"]["votos"].values()) == sum(
        p.age >= 18 for p in sim.cenario.vivos())
    sim.people[anterior].status = "dead"
    assert g.decidir()["titular"] not in (None, anterior)
    for p in sim.cenario.vivos():
        p.age = 15
    assert g.decidir()["erro"] == "cargo vago"


def test_mandato_e_determinismo(sim):
    g = Prefeitura(sim, "eleito")
    for i in range(9):
        g.decidir()
        assert len(sim.log.events("eleicao")) == 1 + i // 8
        sim.advance(1)
    outro = criar(2, 12, 90)
    try:
        h = Prefeitura(outro, "eleito")
        for _ in range(9):
            h.decidir()
            outro.advance(1)
        assert sim.log.digest() == outro.log.digest()
    finally:
        outro.log.db.close()


@pytest.mark.parametrize("resposta", [None, '{}', '{"taxa":true}', '{"taxa":55}', '{"taxa":7}',
                                       '{"taxa":0,"caixa":999}', '{"taxa":20}'])
def test_modelo_limitado_ao_boletim_e_taxa(sim, resposta):
    class Cliente:
        def complete(self, sistema, contexto, seed, schema):
            assert json.loads(contexto) == sim.cenario.boletim()
            assert "pessoas" not in contexto and "traits" not in contexto
            if resposta is None:
                raise ConnectionError()
            return resposta, None, None

    sim.cenario.taxa = 10
    r = Prefeitura(sim, "llm", cliente=Cliente()).decidir()
    valido = resposta == '{"taxa":20}'
    assert r["vigente"] == (20 if valido else 10)
    assert (r["erro"] is None) == valido
    assert sim.cenario.caixa == 0


def test_humano_troca_de_controlador_sem_reiniciar(sim):
    Prefeitura(sim, "eleito").decidir()
    sim.advance(3)
    entradas = iter(["45", "1", "25"])
    g = Prefeitura(sim, "humano", ler=lambda _: next(entradas))
    assert g.decidir()["vigente"] == 25
    assert sim.tick == 3


def test_comparacao_pareada_e_arquivo_exclusivo(tmp_path, monkeypatch):
    destino = tmp_path / "comparacao.json"
    monkeypatch.setattr(sys, "argv", ["governo", "--dias", "2", "--saida", str(destino)])
    main()
    a, b = json.loads(destino.read_text(encoding="utf-8"))["cidades"]
    assert a["periodos"][0]["antes"] == b["periodos"][0]["antes"]
    with pytest.raises(SystemExit):
        main()


def test_expulso_de_um_predio_vota_e_governa_mas_preso_nao(sim):
    c = sim.cenario
    adultos = [p.pid for p in c.vivos() if p.age >= 18]
    c.banidos = {next(iter(sim.world.buildings)): set(adultos)}
    g = Prefeitura(sim, "eleito")
    g.decidir()
    votos = sim.log.events("eleicao")[0]["payload"]["votos"]
    assert g.titular in adultos and sum(votos.values()) == len(adultos)
    c.presos[g.titular] = {"predio": "b00", "ate": 10**6, "por": adultos[0]}
    preso = g.titular
    assert g.decidir()["titular"] != preso


def test_quem_paga_a_retencao_sabe_dela(sim):
    sim.cenario.taxa = 20
    p = sim.cenario.vivos()[0]
    from genesis.perception import render
    assert "20% de cada salário" in render(sim.perceive(p), "")
