"""Testes das correções apontadas na revisão (PESQUISA_IA_LOCAL_CUSTO_ZERO.md §8)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from genesis.brains.llm import LLMBrain
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.entities import DEAD, DESTROYED
from genesis.eventlog import EventLog
from genesis.intent import Intent


def test_same_db_twice_gets_unique_run_id(tmp_path):
    db = tmp_path / "x.sqlite"
    ids = []
    for _ in range(3):
        log = EventLog(db)
        sim = Simulation(Scenario(seed=1, n_humans=4, ticks=5), MockBrain(1), log)
        sim.run()
        ids.append(sim.run_id)
    assert len(set(ids)) == 3 and ids[1].endswith("-r2") and ids[2].endswith("-r3")


class FlakyClient:
    model = "flaky"

    def __init__(self, fail=True):
        self.fail, self.n = fail, 0

    def complete(self, system, prompt, seed):
        self.n += 1
        if self.fail:
            raise ConnectionError("servidor fora do ar")
        return '{"acao": "esperar", "perigo": 0.2}', 1, 1


def test_transport_failure_is_not_cached_nor_counted_as_valid(tmp_path):
    db = tmp_path / "llm.sqlite"
    log = EventLog(db)
    brain = LLMBrain(FlakyClient(fail=True), log, seed=2, model_tag="flaky")
    sim = Simulation(Scenario(seed=2, n_humans=4, ticks=12), brain, log)
    sim.run()
    rows = log.db.execute("SELECT transport_ok, parsed_ok, response FROM llm_calls").fetchall()
    assert rows and all(r == (0, 0, None) for r in rows)
    assert brain.stats["falha_transporte"] == len(rows) and brain.stats["llm"] == 0
    origins = {e["payload"]["origem"] for e in log.events() if e["status"] in ("accepted", "rejected")}
    assert "falha_transporte" in origins and "llm" not in origins
    # nova execução com o servidor de volta: nada pode vir do cache (falhas não são reaproveitadas)
    ok = FlakyClient(fail=False)
    brain2 = LLMBrain(ok, EventLog(db), seed=2, model_tag="flaky")
    Simulation(Scenario(seed=2, n_humans=4, ticks=12), brain2, brain2.log).run()
    assert ok.n > 0 and brain2.stats["cache"] == 0


def test_invalid_json_is_logged_and_replayed_as_invalid():
    class Bad:
        model = "bad"

        def complete(self, s, p, seed):
            return "isto não é json", 1, 1

    log = EventLog()
    brain = LLMBrain(Bad(), log, seed=3, model_tag="bad")
    Simulation(Scenario(seed=3, n_humans=3, ticks=8), brain, log).run()
    assert brain.stats["falha_parse"] > 0 and brain.stats["llm"] == 0
    assert log.db.execute("SELECT COUNT(*) FROM llm_calls WHERE transport_ok=1 AND parsed_ok=0").fetchone()[0] > 0


@pytest.mark.parametrize("cenario", ["surto", "sociedade"])
@pytest.mark.parametrize(
    ("resposta", "origem", "transporte_ok"),
    [
        ("não é JSON", "falha_parse", 1),
        (None, "falha_parse", 1),
        (ConnectionError("servidor fora do ar"), "falha_transporte", 0),
    ],
)
def test_falha_da_llm_nao_entrega_decisao_ao_mock(cenario, resposta, origem, transporte_ok, monkeypatch):
    class Cliente:
        def complete(self, system, prompt, seed):
            if isinstance(resposta, ConnectionError):
                raise resposta
            return resposta, None, None

    log = EventLog()
    brain = LLMBrain(Cliente(), log, seed=2, every=1)
    sim = Simulation(Scenario(seed=2, cenario=cenario, n_humans=4, ticks=1), brain, log)
    propostas_do_mock = []

    def decidir_pela_pessoa(*args):
        propostas_do_mock.append(cenario)
        return Intent(acao="mover", direcao="N", pensamento="Quero ir ao norte.")

    monkeypatch.setattr(brain.routine, "decide", decidir_pela_pessoa)
    monkeypatch.setattr(brain.routine, "_routine", decidir_pela_pessoa)

    sim.run()

    eventos = [e for e in log.events() if e["payload"].get("origem") == origem]
    assert eventos and all(e["type"] == "esperar" and e["status"] == "accepted" for e in eventos)
    assert all(e["payload"]["intencao"]["pensamento"] == "" for e in eventos)
    assert not propostas_do_mock
    assert brain.stats[origem] == len(eventos)
    assert log.db.execute("SELECT DISTINCT transport_ok, parsed_ok FROM llm_calls").fetchall() == [
        (transporte_ok, 0)
    ]


def test_falha_pausa_plano_e_rotina_ate_decisao_valida(monkeypatch):
    class Cliente:
        respostas = iter((
            '{"acao":"ir_para","destino":"Padaria São Jorge","perigo":0.4}',
            "não é JSON",
            '{"acao":"ir_para","destino":"Mercearia Central"}',
        ))

        def complete(self, system, prompt, seed):
            return next(self.respostas), None, None

    log = EventLog()
    brain = LLMBrain(Cliente(), log, seed=2, every=1, min_gap=3)
    sim = Simulation(Scenario(seed=2, n_humans=4, ticks=0), brain, log)
    pessoa = sim.acting_humans()[0]
    persona = sim.persona(pessoa)
    obs = replace(sim.perceive(pessoa), inside=None, witnessed=[], heard=[], proposals=[], news=[])
    monkeypatch.setattr(brain.routine, "_routine", lambda *args: Intent(acao="mover", direcao="N"))

    assert brain.decide(persona, obs).destino == "Padaria São Jorge"
    assert brain.decide(persona, replace(obs, tick=1)).destino == "Padaria São Jorge"
    assert brain.origin[persona.pid] == "plano"

    pausa = brain.decide(persona, replace(obs, tick=3))
    assert pausa == Intent(acao="esperar", perigo=0.4)          # nada de rotina no lugar da pessoa
    assert brain.origin[persona.pid] == "falha_parse"
    assert log.db.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0] == 2

    # no turno seguinte o modelo é consultado de novo, sem esperar o intervalo mínimo
    assert brain.decide(persona, replace(obs, tick=4)).destino == "Mercearia Central"
    assert brain.origin[persona.pid] == "llm"
    assert brain.decide(persona, replace(obs, tick=5)).destino == "Mercearia Central"
    assert brain.origin[persona.pid] == "plano"


def test_ambiguous_target_is_rejected():
    sim = Simulation(Scenario(seed=4, n_humans=6, ticks=0), MockBrain(4))
    p = sim.acting_humans()[0]
    sim.refs[p.pid] = {"pessoa alta, de casaco azul": "h01", "pessoa alta, de camisa vermelha": "h02"}
    assert sim.resolve_target(p, "pessoa alta") is None          # ambíguo
    assert sim.resolve_target(p, "casaco azul").pid == "h01"      # único
    ok, msg, _, _ = sim.apply(p, Intent(acao="fugir", alvo="pessoa alta"))
    assert not ok and "mais de uma" in msg


def test_positions_can_be_rebuilt_from_event_log():
    """Todo movimento (humanos e atacantes) está no registro: replay sem o motor."""
    sim = Simulation(Scenario(seed=1004, n_humans=20, ticks=200), MockBrain(1004))
    sim.run()
    pos = {}
    for e in sim.log.events():
        if e["type"] == "surgimento" or (e["status"] in ("accepted", "engine") and "pos" in e["payload"]):
            pos[e["actor"]] = tuple(e["payload"]["pos"])
    for p in sim.people.values():
        assert pos[p.pid] == p.pos, p.pid
    assert sim.log.events("mover_atacante"), "movimentos dos atacantes devem ser registrados"


def test_quorum_and_eligibility():
    sim = Simulation(Scenario(seed=5, n_humans=6, ticks=0), MockBrain(5))
    b = sim.world.buildings["b00"]
    a, c, d = sim.acting_humans()[:3]
    cells = b.interior()
    a.pos, c.pos, d.pos = cells[0], cells[1], cells[2]
    for q in sim.acting_humans()[3:]:
        q.pos = sim.world.buildings["b05"].interior()[0]
    ok, _, pay, _ = sim.apply(a, Intent(acao="propor_regra", texto="Silêncio à noite.", procedimento="maioria"))
    assert ok
    outsider = sim.acting_humans()[3]
    outsider.pos = cells[3]
    ok2, msg, _, _ = sim.apply(outsider, Intent(acao="votar", proposta_id=pay["proposta"], voto="sim"))
    assert not ok2 and "não estava aqui" in msg
    sim.tick = 100
    sim.close_proposals()
    pr = sim.proposals[pay["proposta"]]
    assert pr.status == "rejeitada"   # só o autor votou: 1 de 3 elegíveis, sem quórum


def test_invalid_scenario_rejected():
    with pytest.raises(ValueError):
        Scenario(n_humans=0).validate()
    with pytest.raises(ValueError):
        Scenario(bite_prob=2).validate()
    with pytest.raises(ValueError):
        Simulation(Scenario(condition="xyz"), MockBrain(1))


def test_snapshots_saved_and_consistent():
    sim = Simulation(Scenario(seed=6, n_humans=8, ticks=80), MockBrain(6))
    sim.run()
    n = sim.log.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
    assert n == 3  # ticks 0, 36, 72
    snap = sim.snapshot()
    assert snap["censo"]["populacao"] == 8 and len(snap["pessoas"]) == 9


def test_large_population_names_unique():
    sim = Simulation(Scenario(seed=7, n_humans=120, ticks=0), MockBrain(7))
    names = [p.name for p in sim.people.values() if not p.is_outsider]
    assert len(names) == len(set(names)) == 120
