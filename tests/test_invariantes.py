"""Invariantes do motor (PLANO.md §8). Rodam sem LLM e sem rede."""
from __future__ import annotations

import sqlite3

import pytest

from genesis_zumbi.brains import Persona
from genesis_zumbi.brains.chaos import ChaosBrain
from genesis_zumbi.brains.llm import LLMBrain, ReplayClient
from genesis_zumbi.brains.mock import MockBrain
from genesis_zumbi.config import Scenario
from genesis_zumbi.engine import Simulation
from genesis_zumbi.entities import DEAD, DESTROYED, ZOMBIE
from genesis_zumbi.eventlog import EventLog
from genesis_zumbi.metrics import institutions, milestones
from genesis_zumbi.perception import FORBIDDEN_TERMS, PHENOTYPE, render


def make(seed=1000, condition="zombie_visible", brain=None, ticks=200, humans=20):
    sc = Scenario(seed=seed, condition=condition, n_humans=humans, ticks=ticks)
    return Simulation(sc, brain or MockBrain(seed), EventLog())


@pytest.fixture(scope="module")
def ran():
    sim = make(ticks=300)
    sim.run()
    return sim


@pytest.fixture(scope="module")
def chaos():
    sim = make(seed=7, brain=ChaosBrain(7), ticks=150)
    sim.run()
    return sim


def test_deterministic_replay():
    a, b = make(seed=42, ticks=150), make(seed=42, ticks=150)
    a.run()
    b.run()
    assert a.log.digest() == b.log.digest()
    c = make(seed=43, ticks=150)
    c.run()
    assert c.log.digest() != a.log.digest()


def test_append_only(ran):
    with pytest.raises(sqlite3.DatabaseError):
        ran.log.db.execute("UPDATE events SET type='x' WHERE seq=1")
    with pytest.raises(sqlite3.DatabaseError):
        ran.log.db.execute("DELETE FROM events WHERE seq=1")


@pytest.mark.parametrize("fixture", ["ran", "chaos"])
def test_dead_and_zombies_dont_decide(fixture, request):
    sim = request.getfixturevalue(fixture)
    gone: dict[str, int] = {}
    for e in sim.log.events():
        if e["type"] in ("morte",):
            gone.setdefault(e["payload"]["vitima"], e["tick"])
        if e["type"] == "transformacao":
            gone.setdefault(e["actor"], e["tick"])
        if e["status"] in ("accepted", "rejected") and e["actor"] in gone:
            assert e["tick"] <= gone[e["actor"]], f"{e['actor']} agiu depois de morrer/virar"
    for e in sim.log.events():
        if e["status"] in ("accepted", "rejected"):
            assert not e["actor"].startswith("z"), "o forasteiro não tem cérebro"


@pytest.mark.parametrize("fixture", ["ran", "chaos"])
def test_population_conserved(fixture, request):
    sim = request.getfixturevalue(fixture)
    assert len([p for p in sim.people.values() if not p.is_outsider]) == sim.cfg.n_humans


def test_nobody_inside_walls(chaos):
    w = chaos.world
    for p in chaos.people.values():
        if p.status in (DEAD, DESTROYED):
            continue
        assert p.pos not in w.walls


def test_chaos_rejections_do_not_change_position():
    sim = make(seed=9, brain=ChaosBrain(9), ticks=0)
    sim.run(ticks=60)
    rejected = [e for e in sim.log.events() if e["status"] == "rejected"]
    assert rejected, "o caos deve gerar intenções inválidas"
    assert all("pos" not in e["payload"] for e in rejected)


def test_one_vote_per_agent(ran, chaos):
    for sim in (ran, chaos):
        seen = set()
        for e in sim.log.events("votar"):
            if e["status"] == "accepted":
                key = (e["actor"], e["payload"]["proposta"])
                assert key not in seen
                seen.add(key)


def test_no_label_leak_and_no_hidden_state():
    for cond in PHENOTYPE:
        sim = make(seed=5, condition=cond, ticks=0)
        for _ in range(120):
            for p in sim.acting_humans():
                obs = sim.perceive(p)
                text = render(obs, sim.persona(p).describe()).lower()
                assert not any(term in text for term in FORBIDDEN_TERMS), text
                assert "incubating" not in text and "zombie" not in text
                for q in sim.people:
                    assert f" {q} " not in f" {text} ", "id interno vazou"
                if cond == "control_no_symptoms":
                    assert "pele acinzentada" not in text
            sim.step()


def test_rumor_provenance(ran):
    for e in ran.log.events():
        if e["type"] in ("falar", "gritar") and e["status"] == "accepted":
            assert e["actor"] not in e["visible_to"]


def test_metrics_order(ran):
    for pid, m in milestones(ran.log).items():
        if m["t_contact"] is not None and m["t_notice"] is not None:
            assert m["t_notice"] <= m["t_contact"]


def test_institutions_have_authors(ran):
    for p in institutions(ran.log):
        assert p["autor"] and p["texto"] and p["procedimento"] in ("maioria", "unanimidade", "decreto")


def test_zombie_conversion_is_engine_only(ran):
    for e in ran.log.events("transformacao"):
        assert e["status"] == "engine"


def test_strict_replay_requires_cache():
    log = EventLog()
    sc = Scenario(seed=1, n_humans=3, ticks=1)
    brain = LLMBrain(ReplayClient(), log, seed=1, model_tag="replay")
    sim = Simulation(sc, brain, log)
    with pytest.raises(LookupError):
        sim.run(ticks=12)  # em até 6 turnos todo agente consulta o LLM


def test_llm_brain_with_fake_client():
    class Fake:
        model = "fake"

        def __init__(self):
            self.n = 0

        def complete(self, system, prompt, seed):
            self.n += 1
            assert "Você vê" in prompt and "JSON" in system
            return '{"acao": "falar", "texto": "Bom dia!", "perigo": 0.1}', 10, 5

    fake = Fake()
    log = EventLog()
    sim = Simulation(Scenario(seed=3, n_humans=5, ticks=12), LLMBrain(fake, log, seed=3, model_tag="fake"), log)
    sim.run()
    assert fake.n > 0
    assert log.db.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0] == fake.n
    # mesma execução de novo: tudo sai do cache, nenhuma chamada nova
    fake2 = Fake()
    sim2 = Simulation(Scenario(seed=3, n_humans=5, ticks=12), LLMBrain(fake2, log, seed=3, model_tag="fake"),
                      log, run_id="replay")
    sim2.run()
    assert fake2.n == 0
