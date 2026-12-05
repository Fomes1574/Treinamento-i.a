"""Testes de estresse do motor.

Populações grandes, muitos turnos, cérebro caótico e muitas execuções no mesmo banco.
Os limites de tempo são folgados (máquina lenta de CI); o objetivo é pegar regressões
grandes (ex.: busca de rota explodindo) e violações de invariantes sob carga.
"""
from __future__ import annotations

import time
import tracemalloc
from collections import Counter

import pytest

from genesis_zumbi.brains.chaos import ChaosBrain
from genesis_zumbi.brains.mock import MockBrain
from genesis_zumbi.config import Scenario
from genesis_zumbi.engine import Simulation
from genesis_zumbi.entities import DEAD, DESTROYED, HUMAN, INCUBATING, ZOMBIE
from genesis_zumbi.eventlog import EventLog
from genesis_zumbi.export import frame, record
from genesis_zumbi.metrics import institutions, milestones, summarize
from genesis_zumbi.world import World


def check_world(sim: Simulation) -> None:
    w = sim.world
    cells = Counter()
    for p in sim.people.values():
        assert w.in_bounds(p.pos), p
        assert p.pos not in w.walls, f"{p.name} dentro de uma parede em {p.pos}"
        assert p.status in (HUMAN, INCUBATING, ZOMBIE, DEAD, DESTROYED)
        assert 0.0 <= p.danger <= 1.0
        cells[p.pos] += 1
    for b in w.buildings.values():
        assert b.barricades <= sim.cfg.max_barricades
        assert not (b.broken and b.barricades), "porta arrombada não pode ter barricada"


@pytest.mark.parametrize("n,ticks,limit", [(150, 144, 60), (300, 72, 90)])
def test_large_population(n, ticks, limit):
    sim = Simulation(Scenario(seed=11, n_humans=n, ticks=ticks), MockBrain(11), EventLog())
    t0 = time.perf_counter()
    for _ in range(ticks):
        sim.step()
        if sim.tick % 24 == 0:
            check_world(sim)
    dt = time.perf_counter() - t0
    assert dt < limit, f"{n} habitantes x {ticks} turnos levou {dt:.1f}s"
    assert len({p.name for p in sim.people.values()}) == len(sim.people)
    c = sim.census()
    assert c["populacao"] == n
    assert sum(c[k] for k in ("human", "incubating", "zombie", "dead", "destroyed")) == n


def test_chaos_full_run_keeps_invariants():
    sim = Simulation(Scenario(seed=3, n_humans=80, ticks=432), ChaosBrain(3), EventLog())
    for _ in range(432):
        sim.step()
        if sim.tick % 36 == 0:
            check_world(sim)
        if not sim.acting_humans():
            break
    s = summarize(sim.log)
    assert s["rejeitadas"], "o caos precisa gerar ações rejeitadas"
    inst = institutions(sim.log)
    for law in inst:
        assert law["resultado"] in ("adotada", "rejeitada", "aberta")
    ms = milestones(sim.log)
    assert len(ms) == 80


def test_many_zombies_and_short_incubation():
    sc = Scenario(seed=21, n_humans=60, n_zombie_seed=10, ticks=288, incubation_min=2, incubation_max=6,
                  bite_prob=0.9)
    sim = Simulation(sc, MockBrain(21), EventLog())
    sim.run()
    check_world(sim)
    c = sim.census()
    assert c["human"] + c["incubating"] < 60, "com 10 atacantes e mordida forte alguém deveria ser atingido"
    # quem morreu ou virou atacante não decide mais
    gone = {}
    for e in sim.log.events():
        if e["type"] in ("morte", "transformacao"):
            pid = e["payload"].get("vitima") or e["actor"]
            gone.setdefault(pid, e["tick"])
    for e in sim.log.events():
        if e["status"] in ("accepted", "rejected") and e["actor"] in gone and e["tick"] > gone[e["actor"]]:
            assert e["actor"].startswith("z") or e["type"] not in ("propor_regra", "votar", "falar"), e


def test_many_runs_same_database():
    log = EventLog()
    ids = []
    for k in range(6):
        sim = Simulation(Scenario(seed=1000, n_humans=10, ticks=30), MockBrain(1000), log)
        sim.run()
        ids.append(sim.run_id)
    assert len(set(ids)) == 6
    runs = [r[0] for r in log.db.execute("SELECT run_id FROM runs")]
    assert sorted(runs) == sorted(ids)


def test_memory_stays_bounded():
    tracemalloc.start()
    sim = Simulation(Scenario(seed=5, n_humans=60, ticks=288), MockBrain(5), EventLog())
    sim.run()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert peak < 120 * 1024 * 1024, f"pico de memória {peak / 1e6:.0f} MB"
    for mems in sim.memories.values():
        assert len(mems) <= 400


def test_export_size_is_reasonable():
    sim = Simulation(Scenario(seed=1002, n_humans=30, ticks=432), MockBrain(1002), EventLog())
    data = record(sim)
    import json
    size = len(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    assert size < 4_000_000, f"replay de 30 habitantes com {size / 1e6:.1f} MB"
    assert len(json.dumps(frame(sim))) < 20_000


def test_route_cache_matches_plain_bfs():
    """A busca de rota otimizada devolve exatamente o mesmo passo da BFS simples."""
    from collections import deque
    from genesis_zumbi.world import NEIGHBORS8
    import random

    w = World()
    r = random.Random(4)
    bs = list(w.buildings.values())
    for b in r.sample(bs, 5):
        b.locked = True

    def plain(start, goal):
        if start == goal:
            return start
        prev = {start: start}
        q = deque([start])
        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for dx, dy in NEIGHBORS8:
                nxt = (cur[0] + dx, cur[1] + dy)
                if nxt in prev or not w.passable(nxt):
                    continue
                if dx and dy and not (w.passable((cur[0] + dx, cur[1])) and w.passable((cur[0], cur[1] + dy))):
                    continue
                prev[nxt] = cur
                q.append(nxt)
        if goal not in prev:
            return None
        step = goal
        while prev[step] != start:
            step = prev[step]
        return step

    free = [(x, y) for x in range(48) for y in range(32) if (x, y) not in w.walls]
    for _ in range(400):
        a, b = r.choice(free), r.choice(free)
        assert w.next_step(a, b) == plain(a, b), (a, b)
    for b in bs:   # mudar portas invalida o cache corretamente
        b.locked = not b.locked
    for _ in range(200):
        a, b = r.choice(free), r.choice(free)
        assert w.next_step(a, b) == plain(a, b), (a, b)
