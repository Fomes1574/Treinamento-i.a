"""Física genérica (muro, chão, esconderijos, vigias) e árbitro da ação livre."""
from __future__ import annotations

import pytest

from genesis.arbitro import ArbitroLLM, ArbitroRegras
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.intent import Intent

MX = 22


def make(params=None, humans=20, condition=None, seed=3):
    sc = Scenario(seed=seed, cenario="muro", condition=condition, n_humans=humans, ticks=10, params=params)
    return Simulation(sc, MockBrain(seed), EventLog())


def junto_ao_muro(sim, p, y=4, lado=-1):
    p.pos = (MX + lado, y)
    assert sim.world.wall_cells_near(p.pos, 1)


def pobre(sim):
    return next(q for q in sorted(sim.people.values(), key=lambda q: q.pid) if q.distrito == "periferia")


def rico(sim):
    return next(q for q in sorted(sim.people.values(), key=lambda q: q.pid) if q.distrito == "centro")


def test_arbitro_regras_mapeia_texto_livre():
    a = ArbitroRegras()
    assert a.interpretar("pego uma marreta e quebro o muro")["acao"] == "danificar"
    assert a.interpretar("Vamos aumentar o muro com arame farpado")["acao"] == "reforcar"
    j = a.interpretar("subo no telhado e jogo 5 pães por cima do muro")
    assert j == {"acao": "arremessar", "item": "comida", "quantidade": 5.0}
    assert a.interpretar("atiro pedras nos guardas")["item"] == "pedra"
    assert a.interpretar("escondo meu dinheiro debaixo do colchão")["item"] == "dinheiro"
    assert a.interpretar("tapamos o buraco do muro")["acao"] == "consertar"
    assert a.interpretar("fico de guarda no portão")["acao"] == "vigiar"
    assert a.interpretar("rezo pela cidade em silêncio") is None
    assert a.interpretar("quebro o muro", acoes=("vigiar",)) is None      # só peças que existem no mundo


def test_arbitro_llm_usa_cache_e_cai_nas_regras():
    class Fake:
        model = "fake"
        calls = 0

        def complete(self, system, prompt, seed, schema=None):
            Fake.calls += 1
            return '{"acao": "danificar", "item": null, "quantidade": null}', 1, 1

    log = EventLog()
    arb = ArbitroLLM(Fake(), log)
    assert arb.interpretar("faço um rombo na parede de concreto")["acao"] == "danificar"
    assert arb.interpretar("faço um rombo na parede de concreto")["acao"] == "danificar"
    assert Fake.calls == 1 and arb.stats["cache"] == 1

    class Quebrado:
        model = "q"

        def complete(self, *a, **k):
            raise RuntimeError("fora do ar")

    arb2 = ArbitroLLM(Quebrado(), EventLog())
    assert arb2.interpretar("quebro o muro")["acao"] == "danificar" and arb2.stats["falha"] == 1


def test_marretadas_abrem_buraco_e_quem_ve_fica_sabendo():
    sim = make({"muro_resistencia": 3.0})
    p = pobre(sim)
    junto_ao_muro(sim, p)
    c = sim.world.wall_cells_near(p.pos, 1)[0]
    for _ in range(10):
        ok, res, pay, _ = sim.apply(p, Intent(acao="danificar"))
        assert ok
        if pay.get("buraco"):
            break
    assert c in sim.world.holes and c not in sim.world.walls
    assert sim.log.events("muro_aberto")
    assert c in sim.cenario.conhece_buraco[p.pid]
    # agora dá para atravessar pelo buraco
    ok, res, pay, _ = sim.apply(p, Intent(acao="ir_para", destino="buraco no muro"))
    assert ok
    assert sim.world.passable(c)


def test_buraco_desconhecido_nao_entra_na_rota():
    sim = make({"muro_resistencia": 1.0}, condition="fechados")
    w = sim.world
    c = (MX, 4)
    w.open_hole(c)
    p = pobre(sim)
    mercado = next(b for b in w.buildings.values() if b.name == "Mercearia Central")
    for _ in range(4):
        sim.apply(p, Intent(acao="ir_para", destino=mercado.name))
    assert p.pos[0] < MX, "usou um buraco que não conhecia"
    sim.cenario.conhece_buraco.setdefault(p.pid, set()).add(c)
    for _ in range(6):
        sim.apply(p, Intent(acao="ir_para", destino=mercado.name))
    assert p.pos[0] > MX


def test_reforcar_custa_dinheiro_e_aumenta_altura():
    sim = make({"muro_resistencia": 2.0, "reforco_por_dia": 2.0})
    q = rico(sim)
    junto_ao_muro(sim, q, lado=+1)
    c = sim.world.wall_cells_near(q.pos, 1)[0]
    antes = q.recursos["dinheiro"]
    for _ in range(3):
        ok, *_ = sim.apply(q, Intent(acao="reforcar"))
        assert ok
    assert q.recursos["dinheiro"] < antes
    assert sim.world.wall_height[c] >= 2 and sim.log.events("muro_elevado")
    pobre_ = pobre(sim)
    pobre_.recursos["dinheiro"] = 0.0
    junto_ao_muro(sim, pobre_)
    ok, res, *_ = sim.apply(pobre_, Intent(acao="reforcar"))
    assert not ok and "material" in res.lower()


def test_comida_jogada_por_cima_cai_do_outro_lado_e_pode_ser_pega():
    sim = make({"alcance_arremesso": 4})
    q = rico(sim)
    junto_ao_muro(sim, q, lado=+1)
    sim.rng["economia"].seed(0)
    total = 0
    for _ in range(6):
        ok, res, pay, _ = sim.apply(q, Intent(acao="arremessar", item="comida", quantidade=2))
        assert ok
        if pay["passou"]:
            assert pay["destino"][0] < MX
            total += 1
    assert total > 0
    cell = next(c for c in sim.world.ground if c[0] < MX)
    p = pobre(sim)
    p.pos = cell
    antes = p.recursos["comida"]
    ok, *_ = sim.apply(p, Intent(acao="pegar"))
    assert ok and p.recursos["comida"] > antes


def test_vigia_pode_impedir_e_sempre_ve():
    sim = make({"chance_vigia_impedir": 1.0})
    g = rico(sim)
    g.traits["coragem"] = 1.0
    p = pobre(sim)
    junto_ao_muro(sim, p, y=4)
    g.pos = (MX - 2, 5)
    ok, *_ = sim.apply(g, Intent(acao="vigiar"))
    assert ok
    ok, res, pay, vis = sim.apply(p, Intent(acao="danificar"))
    assert not ok and pay.get("impedido") and g.pid in vis
    assert sim.cenario.contadores["impedidos_por_vigia"] == 1


def test_esconder_e_achar_esconderijo():
    sim = make()
    w = sim.world
    a, b = sorted((q for q in sim.people.values() if q.distrito == "periferia"), key=lambda q: q.pid)[:2]
    casa = w.buildings[a.home]
    a.pos = casa.interior()[0]
    ok, *_ = sim.apply(a, Intent(acao="esconder", item="comida", quantidade=4))
    assert ok and w.stash[(casa.bid, a.pid)]["comida"] == 4
    b.pos = casa.interior()[-1]
    sim.rng["economia"].seed(1)
    achou = False
    for _ in range(20):
        ok, res, pay, _ = sim.apply(b, Intent(acao="roubar"))
        if ok and pay.get("esconderijo"):
            achou = True
            break
    assert achou and w.stash[(casa.bid, a.pid)]["comida"] == 0


def test_acao_livre_vira_peca_fisica():
    sim = make({"muro_resistencia": 5.0})
    p = pobre(sim)
    junto_ao_muro(sim, p)
    c = sim.world.wall_cells_near(p.pos, 1)[0]
    ok, res, pay, _ = sim.apply(p, Intent(acao="acao_livre", texto="Pego a marreta e começo a quebrar o muro"))
    assert ok and pay["arbitro"] == "danificar" and pay["efeito_ok"]
    assert sim.world.wall_hp[c] < 5.0
    ok, res, pay, _ = sim.apply(p, Intent(acao="acao_livre", texto="canto uma música sobre a cidade"))
    assert ok and "arbitro" not in pay


def test_observacao_mostra_muro_e_chao_sem_onisciencia():
    sim = make()
    p = pobre(sim)
    junto_ao_muro(sim, p)
    sim.world.add_ground((MX - 1, 5), "comida", 2.0)
    obs = sim.perceive(p)
    txt = " ".join(obs.surroundings)
    assert "Muro ao seu lado" in txt and "comida" in txt
    assert obs.status["muro_ao_lado"] and obs.status["chao_perto"] == pytest.approx(2.0)
    # buraco longe e fora de vista: não aparece
    sim.world.open_hole((MX, 26))
    obs = sim.perceive(p)
    assert "buraco" not in " ".join(obs.surroundings)


def test_livre_arbitrio_gera_conflito_no_muro_sem_roteiro():
    sim = Simulation(Scenario(seed=1, cenario="muro", condition="fechados", n_humans=30, ticks=500), MockBrain(1), EventLog())
    sim.run()
    tipos = {e["type"] for e in sim.log.events() if e["status"] in ("accepted", "engine")}
    assert {"danificar", "reforcar"} <= tipos
    pens = [e for e in sim.log.events("danificar")]
    assert pens and all(e["actor"] for e in pens)
    # contrato: estado do muro alinhado a mapa.muros
    from genesis.export import frame, header
    h, f = header(sim), frame(sim)
    assert len(f["muro"]) == len(h["mapa"]["muros"]) and all(len(m) == 3 for m in f["muro"])


def test_correcoes_da_primeira_rodada_com_llm():
    sim = make()
    assert sim.resolve_place("Mercaria Central") == sim.resolve_place("Mercearia Central") is not None
    assert sim.resolve_place("Castelo Encantado") is None
    q = rico(sim)
    casa = sim.world.buildings[q.home]
    q.pos = casa.interior()[0]
    if q.workplace and q.workplace != q.home:
        ok, res, pay, _ = sim.apply(q, Intent(acao="trabalhar"))
        assert ok and "em direção ao seu trabalho" in res
