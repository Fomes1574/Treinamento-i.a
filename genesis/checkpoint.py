"""Checkpoints independentes de uma execução com MockBrain, em qualquer cenário.

O Surto conserva o formato original (versão 1). Os outros cenários usam a versão 2, o estado completo (estado.py).
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

from .arbitro import ArbitroRegras
from .brains.mock import MockBrain
from .config import Scenario
from .engine import Proposal, Simulation
from .entities import Person
from .estado import exportar, importar
from .eventlog import SCHEMA_VERSION, EventLog
from .perception import Heard, Memory

VERSION = 1
VERSION_GERAL = 2


def validar(sim: Simulation) -> None:
    if type(sim.brain) is not MockBrain or type(sim.arbitro) is not ArbitroRegras:
        raise ValueError("Checkpoints disponíveis só com cérebro mock e árbitro de regras.")


def _versao(cenario: str) -> int:
    return VERSION if cenario == "surto" else VERSION_GERAL


def _state(sim: Simulation) -> dict:
    # A ordem dos mapas importa para o motor. O JSON do checkpoint conserva a ordem de inserção.
    return {
        "tick": sim.tick,
        "brain_seed": sim.brain.seed,
        "rng": {name: rng.getstate() for name, rng in sim.rng.items()},
        "brain_state": {
            pid: {**st, "rng": st["rng"].getstate(), "threats": sorted(st["threats"]), "tried": sorted(st["tried"])}
            for pid, st in sim.brain.state.items()
        },
        "people": [{**asdict(p), "known": sorted(p.known)} for p in sim.people.values()],
        # O mapa do Surto é fixo. Só portas, chaves e barricadas mudam.
        "doors": {
            b.bid: [b.locked, b.broken, b.door_hp, b.barricades, sorted(b.key_holders)]
            for b in sim.world.buildings.values()
        },
        "memories": {pid: [asdict(m) for m in ms] for pid, ms in sim.memories.items()},
        "pending_heard": {pid: [asdict(h) for h in hs] for pid, hs in sim.pending_heard.items()},
        "pending_witnessed": sim.pending_witnessed,
        "refs": sim.refs,
        "seen_desc": list(sim.seen_desc.items()),
        "street_goal": sim.street_goal,
        "proposals": [asdict(pr) for pr in sim.proposals.values()],
        "danger_logged": sim.danger_logged,
        "last_intent": sim.last_intent,
        "zstate": sim.cenario.zstate,
        "seen_pairs": sorted(sim.cenario.seen_pairs),
    }


def _set_rng(rng: random.Random, state: list) -> None:
    version, values, gaussian = state
    rng.setstate((version, tuple(values), gaussian))


def _restore(sim: Simulation, state: dict) -> None:
    sim.tick = state["tick"]
    if state["rng"].keys() != sim.rng.keys() or state["doors"].keys() != sim.world.buildings.keys():
        raise ValueError("Mapa ou geradores incompatíveis com o checkpoint.")
    for name, rng in sim.rng.items():
        _set_rng(rng, state["rng"][name])
    for pid, st in state["brain_state"].items():
        rng = random.Random()
        _set_rng(rng, st["rng"])
        sim.brain.state[pid] = {
            **st, "rng": rng, "threats": set(st["threats"]), "tried": set(st["tried"]),
            "evening": tuple(st["evening"]) if st["evening"] is not None else None,
        }

    people = {}
    for p in state["people"]:
        person = Person(**{
            **p, "pos": tuple(p["pos"]), "known": set(p["known"]),
            "lacos": {pid: tuple(laco) for pid, laco in p["lacos"].items()},
            "perdas": [tuple(perda) for perda in p["perdas"]],
        })
        people[person.pid] = person
    sim.people = people
    for bid, b in sim.world.buildings.items():
        b.locked, b.broken, b.door_hp, b.barricades, keys = state["doors"][bid]
        b.key_holders = set(keys)
    sim.memories = {pid: [Memory(**m) for m in ms] for pid, ms in state["memories"].items()}
    sim.pending_heard = {pid: [Heard(**h) for h in hs] for pid, hs in state["pending_heard"].items()}
    sim.pending_witnessed = state["pending_witnessed"]
    sim.refs = state["refs"]
    sim.seen_desc = {tuple(pair): tick for pair, tick in state["seen_desc"]}
    sim.street_goal = {pid: tuple(pos) for pid, pos in state["street_goal"].items()}
    sim.proposals = {pr["pid"]: Proposal(**pr) for pr in state["proposals"]}
    sim.danger_logged = state["danger_logged"]
    sim.last_intent = {pid: tuple(it) for pid, it in state["last_intent"].items()}
    sim.cenario.zstate = {
        pid: {key: (tuple(pos), tick) for key, (pos, tick) in st.items()}
        for pid, st in state["zstate"].items()
    }
    sim.cenario.seen_pairs = {tuple(pair) for pair in state["seen_pairs"]}


def _copy_run(source: sqlite3.Connection, dest: EventLog, run_id: str) -> None:
    # Copia somente esta execução e conserva os seqs que identificam eventos.
    for table, size in (("runs", 6), ("people", 7), ("events", 9), ("snapshots", 3)):
        rows = source.execute(f"SELECT * FROM {table} WHERE run_id = ?", (run_id,))
        placeholders = ",".join("?" for _ in range(size))
        dest.db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
    dest.run_id = run_id


def _digest(state_json: str, cfg_json: str, log: EventLog) -> str:
    content = json.dumps([log.run_id, log.digest(), cfg_json, state_json], ensure_ascii=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _new_db(path: Path) -> EventLog:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=False)
    try:
        return EventLog(path)
    except BaseException:
        path.unlink()
        raise


def salvar(sim: Simulation, arquivo: str | Path) -> None:
    """Salva após um turno completo, antes do evento 'fim', em um arquivo novo."""
    validar(sim)
    if not 0 <= sim.tick < sim.cfg.ticks or not sim.acting_humans():
        raise ValueError("O checkpoint requer que ainda haja turnos e habitantes ativos.")
    if sim.log.db.in_transaction or sim.log.db.execute(
        "SELECT 1 FROM events WHERE run_id=? AND type='fim'", (sim.run_id,),
    ).fetchone():
        raise ValueError("O checkpoint requer uma execução aberta no limite entre dois turnos.")

    path = Path(arquivo)
    versao = _versao(sim.cfg.cenario)
    dados = _state(sim) if versao == VERSION else {"tick": sim.tick, "brain_seed": sim.brain.seed, "nos": exportar(sim)}
    state_json = json.dumps(dados, ensure_ascii=False, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as temp:
        tmp_path = Path(temp.name)
    try:
        log = EventLog(tmp_path)
        with closing(log.db) as db:
            with db:
                _copy_run(sim.log.db, log, sim.run_id)
                cfg_json, = db.execute("SELECT scenario_json FROM runs WHERE run_id=?", (log.run_id,)).fetchone()
                db.execute("CREATE TABLE checkpoint (version, run_id, state_json, digest)")
                db.execute("INSERT INTO checkpoint VALUES (?, ?, ?, ?)",
                           (versao, sim.run_id, state_json, _digest(state_json, cfg_json, log)))
        os.link(tmp_path, path)  # Publica o arquivo inteiro sem substituir um arquivo existente.
    finally:
        tmp_path.unlink()


def abrir(arquivo: str | Path, db_saida: str | Path | None = None) -> Simulation:
    """Abre um checkpoint para continuar em memória ou em um SQLite novo."""
    path = Path(arquivo).resolve()
    sim = None
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as source:
            source.execute("PRAGMA trusted_schema=OFF")
            source.execute("BEGIN")
            row = source.execute("SELECT version, run_id, state_json, digest FROM checkpoint").fetchone()
            if row is None or row[0] not in (VERSION, VERSION_GERAL):
                raise ValueError("Versão de checkpoint incompatível.")
            versao, run_id, state_json, digest = row
            scenario_json, brain, version = source.execute(
                "SELECT scenario_json, brain, schema_version FROM runs WHERE run_id=?", (run_id,),
            ).fetchone()
            cfg_data = json.loads(scenario_json)
            if version != SCHEMA_VERSION or versao != _versao(cfg_data["cenario"]) or brain != "mock":
                raise ValueError("Cenário, cérebro ou formato de registro incompatível com o checkpoint.")

            state = json.loads(state_json)
            cfg = Scenario(**cfg_data)
            cfg.validate()
            if type(state["tick"]) is not int or not 0 <= state["tick"] < cfg.ticks:
                raise ValueError("Turno inválido no checkpoint.")
            # A montagem normal recompõe os índices do mapa. As pessoas iniciais são substituídas
            # pelo estado salvo, e o registro provisório é trocado pelo histórico original.
            setup = EventLog()
            with closing(setup.db):
                sim = Simulation(cfg, MockBrain(state["brain_seed"]), setup, run_id=run_id)
                if versao == VERSION:
                    _restore(sim, state)
                else:
                    importar(sim, state["nos"])
            sim.log = EventLog()
            with sim.log.db:
                _copy_run(source, sim.log, run_id)
            if _digest(state_json, scenario_json, sim.log) != digest:
                raise ValueError("Checkpoint com estado ou histórico corrompido.")
    except (sqlite3.Error, KeyError, TypeError, ValueError, OverflowError, IndexError, AttributeError) as exc:
        if sim is not None:
            sim.log.db.close()
        raise ValueError(f"Não foi possível abrir o checkpoint: {exc}") from exc

    if db_saida is not None:
        try:
            out = _new_db(Path(db_saida))
            try:
                sim.log.db.backup(out.db)
            except BaseException:
                out.db.close()
                Path(db_saida).unlink()
                raise
        finally:
            sim.log.db.close()
        out.run_id = sim.run_id
        sim.log = out
    return sim
