"""Cenários plugáveis: qualquer universo roda, é determinístico e respeita as leis do motor."""
from __future__ import annotations

import hashlib
import json

import pytest

from genesis.brains.chaos import ChaosBrain
from genesis.brains.llm import LLMBrain
from genesis.brains.mock import MockBrain
from genesis.cenarios import catalogo_ids, from_json, get
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.entities import DEAD
from genesis.eventlog import EventLog
from genesis.intent import Intent
from genesis.metrics import report_markdown, summarize
from genesis.perception import FORBIDDEN_TERMS


def make(cenario, seed=1, ticks=60, humans=16, brain="mock", condition=None, params=None):
    sc = Scenario(seed=seed, cenario=cenario, condition=condition, n_humans=humans, ticks=ticks, params=params)
    sc.validate()
    b = MockBrain(seed) if brain == "mock" else ChaosBrain(seed)
    return Simulation(sc, b, EventLog())


def digest(sim) -> str:
    rows = [(e["tick"], e["actor"], e["type"], json.dumps(e["payload"], sort_keys=True), e["status"])
            for e in sim.log.events()]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def total_comida(sim) -> float:
    c, w = sim.cenario, sim.world
    return (sum(p.recursos.get("comida", 0.0) for p in sim.people.values()) + sum(c.estoque.values()) + c.reserva
            + sum(b["estoque"] for b in c.pontos.values())
            + w.ground_total("comida") + sum(v.get("comida", 0.0) for v in w.stash.values())
            + sum(d.get("comida", 0.0) for p in sim.people.values() for d in p.dependentes))


ALL = catalogo_ids()
SOCIEDADE = [c for c in ALL if c != "surto"]


def test_catalogo_tem_os_pedidos():
    for c in ("surto", "sociedade", "escassez", "meteoro", "inflacao", "muro", "cidade", "agua", "ditadura",
              "sem_internet", "sem_velhice", "so_trabalho"):
        assert c in ALL
    for c in ("seca", "colapso_bancario"):     # exemplos em JSON na pasta cenarios/
        assert c in ALL and get(c).ORIGEM.endswith(".json")


@pytest.mark.parametrize("cid", ALL)
@pytest.mark.parametrize("brain", ["mock", "chaos"])
def test_todo_cenario_roda_e_e_deterministico(cid, brain):
    a = make(cid, seed=5, ticks=40, brain=brain)
    a.run()
    b = make(cid, seed=5, ticks=40, brain=brain)
    b.run()
    assert digest(a) == digest(b)
    assert a.log.events("fim")
    # o motor nunca põe rótulos proibidos nos textos que os habitantes recebem
    for p in a.people.values():
        if p.is_outsider:
            continue
        obs = a.perceive(p)
        text = " ".join(obs.all_strings()).lower()
        assert not any(term in text for term in FORBIDDEN_TERMS), cid


@pytest.mark.parametrize("cid", SOCIEDADE)
def test_variantes_rodam(cid):
    for v in get(cid).VARIANTES:
        sim = make(cid, ticks=15, condition=v, humans=10)
        sim.run()
        assert sim.cfg.condition == v


@pytest.mark.parametrize("cid", ["sociedade", "escassez", "muro", "seca"])
def test_conservacao_da_comida(cid):
    sim = make(cid, ticks=120, brain="chaos", humans=20)     # caos: roubos, doações, vendas inválidas
    inicial = total_comida(sim)
    sim.run()
    c = sim.cenario.contadores
    esperado = inicial + c["comida_entrada"] - c["comida_consumida"] - c["comida_perdida"]
    assert total_comida(sim) == pytest.approx(esperado, abs=1e-6)
    assert all(p.recursos.get("comida", 0) >= -1e-9 and p.recursos.get("dinheiro", 0) >= -1e-9
               for p in sim.people.values())
    assert all(v >= -1e-9 for v in sim.cenario.estoque.values())


def test_acao_fora_do_mundo_e_rejeitada():
    sim = make("surto", ticks=1)
    p = next(q for q in sim.people.values() if not q.is_outsider)
    ok, reason, *_ = sim.apply(p, Intent(acao="comprar", item="comida", quantidade=1))
    assert not ok and "não é possível" in reason


def test_muro_portao_so_deixa_passar_autorizado():
    sim = make("muro", ticks=1, humans=20)
    w = sim.world
    gate = next(iter(w.gates.values()))
    pobres = [q for q in sim.people.values() if q.distrito == "periferia" and q.pid not in gate.key_holders]
    ricos = [q for q in sim.people.values() if q.distrito == "centro"]
    assert pobres and ricos
    mercado = next(b for b in w.buildings.values() if b.name == "Mercearia Central")
    p = pobres[0]
    ok, res, pay = sim.apply(p, Intent(acao="ir_para", destino=mercado.name))[:3]
    assert w.building_of(p.pos) is None or w.building_of(p.pos).bid != mercado.bid
    assert p.pos[0] < 22, "atravessou o muro sem autorização"
    q = ricos[0]
    for _ in range(3):
        sim.apply(q, Intent(acao="ir_para", destino=mercado.name))
    assert q.pos[0] > 22


def test_muro_variantes_mudam_desigualdade():
    def mortes(v):
        sim = make("muro", ticks=365, condition=v, humans=20, seed=2)
        sim.run()
        return sim.cenario.indicadores()["comida_media_periferia"], sim.census()["dead"]
    aberto, fechado = mortes("abertos"), mortes("fechados")
    assert fechado[1] >= aberto[1]


def test_meteoro_impacto_mata_quem_esta_fora_do_abrigo():
    sim = make("meteoro", ticks=400, humans=10, params={"impacto_em_anos": 0.1, "esforco_abrigo": 5})
    sim.run()
    imp = sim.log.events("impacto")
    assert len(imp) == 1 and sim.cenario.deve_parar()
    protegidos = set(imp[0]["payload"]["protegidos"])
    for p in sim.people.values():
        if p.status == DEAD and p.causa_morte == "meteoro":
            assert p.pid not in protegidos
        if p.pid in protegidos:
            assert p.status != DEAD
    assert sim.tick <= round(0.1 * 365) + 1


def test_meteoro_aviso_aparece_so_com_aviso():
    com = make("meteoro", ticks=1)
    sem = make("meteoro", ticks=1, condition="sem_aviso")
    p1 = next(iter(com.people.values()))
    p2 = next(iter(sem.people.values()))
    assert any("meteoro" in f for f in com.perceive(p1).world_facts)
    assert not any("meteoro" in f for f in sem.perceive(p2).world_facts)
    assert "anos_para_impacto" not in sem.perceive(p2).status


def test_inflacao_sobe_precos_e_relatorio_anual():
    sim = make("inflacao", ticks=370, humans=10)
    sim.run()
    ind = sim.cenario.indicadores()
    assert ind["indice_precos"] == pytest.approx(1.2, rel=0.02)
    assert sim.log.events("relatorio")


def test_parametros_e_variantes_validados():
    with pytest.raises(ValueError, match="desconhecido"):
        Scenario(cenario="inflacao", params={"nao_existe": 1}).resolve()
    with pytest.raises(ValueError, match="variante"):
        Scenario(cenario="inflacao", condition="fantasma").resolve()
    with pytest.raises(ValueError):
        Scenario(cenario="meteoro", params={"impacto_em_anos": 0}).validate()
    sc = Scenario(cenario="inflacao", condition="hiperinflacao", params={"indexacao_salarial": "0.9"})
    assert sc.inflacao_anual == 1.0 and sc.indexacao_salarial == 0.9


def test_cenario_json_e_eventos_por_variante():
    cls = from_json({"id": "teste_json", "base": "sociedade", "params": {"inflacao_anual": 0.0},
                     "variantes": {"a": {}, "b": {}},
                     "eventos": [{"turno": 2, "param": "consumo_dia", "valor": 2.0}],
                     "eventos_variante": {"b": [{"turno": 3, "param": "inflacao_anual", "valor": 0.5}]},
                     "anuncios": [{"turno": 1, "texto": "Olá, cidade."}]}, "teste")
    from genesis import cenarios
    cenarios.registrar(cls)
    a = make("teste_json", ticks=5, condition="a", humans=6)
    a.run()
    b = make("teste_json", ticks=5, condition="b", humans=6)
    b.run()
    assert a.cenario.p["consumo_dia"] == 2.0 and b.cenario.p["consumo_dia"] == 2.0
    assert a.cenario.p["inflacao_anual"] == 0.0 and b.cenario.p["inflacao_anual"] == 0.5
    assert any(e["payload"]["texto"] == "Olá, cidade." for e in a.log.events("anuncio"))
    with pytest.raises(ValueError, match="desconhecid"):
        from_json({"id": "x", "base": "sociedade", "params": {"zzz": 1}})
    with pytest.raises(ValueError, match="base"):
        from_json({"id": "x", "base": "nao_tem"})


def test_liberdade_projeto_e_acao_livre():
    sim = make("sociedade", ticks=1, humans=6)
    p = next(iter(sim.people.values()))
    ok, res, pay = sim.apply(p, Intent(acao="acao_livre", texto="pinto um mural na parede"))[:3]
    assert ok and "mural" in res
    ok, res, pay = sim.apply(p, Intent(acao="projeto", texto="Horta comunitária"))[:3]
    assert ok and pay["projeto"] == "j001"
    ok, res, pay = sim.apply(p, Intent(acao="projeto", proposta_id="j001"))[:3]
    assert ok and pay["progresso"] > 0


def test_resumo_e_relatorio_genericos():
    sim = make("escassez", ticks=30, humans=8)
    sim.run()
    s = summarize(sim.log)
    assert s["cenario"] == "escassez" and "reserva_anos" in s["indicadores_finais"]
    md = report_markdown(sim.log)
    assert "Indicadores finais" in md and "escassez" in md


def test_llm_prompt_generico_e_acao_fora_do_mundo():
    class Fake:
        model = "fake"

        def __init__(self, answer):
            self.answer, self.systems, self.schemas = answer, [], []

        def complete(self, system, prompt, seed, schema=None):
            self.systems.append(system)
            self.schemas.append(schema)
            return json.dumps(self.answer), 1, 1

    fake = Fake({"acao": "acao_livre", "texto": "organizo uma assembleia"})
    log = EventLog()
    sim = Simulation(Scenario(seed=2, cenario="meteoro", n_humans=4, ticks=3), LLMBrain(fake, log, 2, every=1), log)
    sim.run()
    assert fake.systems and "Cada turno dura 1 dia" in fake.systems[0] and "acao_livre" in fake.systems[0]
    assert "comprar" in fake.schemas[0]["properties"]["acao"]["enum"]
    assert sim.cenario.contadores["acoes_livres"] > 0
    # no surto não existe comprar: a resposta vira falha de parse e o agente espera
    bad = Fake({"acao": "comprar", "item": "comida"})
    log2 = EventLog()
    b2 = LLMBrain(bad, log2, 2, every=1)
    Simulation(Scenario(seed=2, n_humans=4, ticks=3), b2, log2).run()
    assert b2.stats["falha_parse"] > 0


def test_lote_planeja_e_roda():
    from genesis.lote import agregar, plano, rodar
    jobs = plano(["inflacao"], ["inflacao_20", "controle_3"], [1, 2], {"indexacao_salarial": ["0.5", "1.0"]}, {})
    assert len(jobs) == 2 * 2 * 2
    rows = []
    for j in jobs[:2]:
        j.update(brain="mock", humans=8, ticks=20)
        rows.append(rodar(j))
    assert all("ind.indice_precos" in r for r in rows)
    agg = agregar(rows)
    assert agg and agg[0]["stats"]["ind.indice_precos"]["n"] >= 1
