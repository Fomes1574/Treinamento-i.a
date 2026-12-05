"""Registro de eventos append-only em SQLite: a fonte da verdade sobre "quem fez o quê"."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS runs(
  run_id TEXT PRIMARY KEY, seed INTEGER, condition TEXT, brain TEXT,
  scenario_json TEXT, schema_version INTEGER);
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL REFERENCES runs(run_id),
  tick INTEGER NOT NULL,
  actor TEXT,
  type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('accepted','rejected','engine')),
  reason TEXT,
  visible_to_json TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS events_run_type ON events(run_id, type);
CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
  BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
  BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
CREATE TABLE IF NOT EXISTS people(
  run_id TEXT, pid TEXT, name TEXT, age INTEGER, job TEXT, home TEXT, traits_json TEXT,
  PRIMARY KEY(run_id, pid));
CREATE TABLE IF NOT EXISTS llm_calls(
  id INTEGER PRIMARY KEY, run_id TEXT, tick INTEGER, agent TEXT, cache_key TEXT NOT NULL,
  model TEXT, prompt TEXT, response TEXT, parsed_ok INTEGER, latency_ms INTEGER,
  input_tokens INTEGER, output_tokens INTEGER);
CREATE INDEX IF NOT EXISTS llm_cache ON llm_calls(cache_key);
"""
SCHEMA_VERSION = 1


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class EventLog:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)
        self.run_id: str | None = None

    def start_run(self, run_id: str, seed: int, condition: str, brain: str, scenario: dict) -> None:
        self.run_id = run_id
        self.db.execute("INSERT INTO runs VALUES (?,?,?,?,?,?)",
                        (run_id, seed, condition, brain, dumps(scenario), SCHEMA_VERSION))

    def add_person(self, p) -> None:
        self.db.execute("INSERT INTO people VALUES (?,?,?,?,?,?,?)",
                        (self.run_id, p.pid, p.name, p.age, p.job, p.home, dumps(p.traits)))

    def emit(self, tick: int, actor: str | None, type_: str, payload: dict,
             status: str = "accepted", reason: str | None = None, visible_to=()) -> int:
        cur = self.db.execute(
            "INSERT INTO events(run_id,tick,actor,type,payload_json,status,reason,visible_to_json)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (self.run_id, tick, actor, type_, dumps(payload), status, reason, dumps(sorted(visible_to))))
        return cur.lastrowid

    def commit(self) -> None:
        self.db.commit()

    def events(self, type_: str | None = None) -> list[dict]:
        q = "SELECT seq,tick,actor,type,payload_json,status,reason,visible_to_json FROM events WHERE run_id=?"
        args: list = [self.run_id]
        if type_:
            q += " AND type=?"
            args.append(type_)
        rows = self.db.execute(q + " ORDER BY seq", args).fetchall()
        return [dict(seq=r[0], tick=r[1], actor=r[2], type=r[3], payload=json.loads(r[4]),
                     status=r[5], reason=r[6], visible_to=json.loads(r[7])) for r in rows]

    def digest(self) -> str:
        """SHA-256 do registro (sem seq), para testar replay determinístico."""
        h = hashlib.sha256()
        for r in self.db.execute("SELECT tick,actor,type,payload_json,status,reason,visible_to_json "
                                 "FROM events WHERE run_id=? ORDER BY seq", (self.run_id,)):
            h.update(dumps(list(r)).encode())
        return h.hexdigest()

    # cache de LLM -----------------------------------------------------------
    def cached_response(self, cache_key: str) -> str | None:
        row = self.db.execute("SELECT response FROM llm_calls WHERE cache_key=? AND parsed_ok=1 "
                              "ORDER BY id LIMIT 1", (cache_key,)).fetchone()
        return row[0] if row else None

    def log_llm(self, tick, agent, cache_key, model, prompt, response, parsed_ok, latency_ms,
                in_tok=None, out_tok=None) -> None:
        self.db.execute("INSERT INTO llm_calls(run_id,tick,agent,cache_key,model,prompt,response,parsed_ok,"
                        "latency_ms,input_tokens,output_tokens) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (self.run_id, tick, agent, cache_key, model, prompt, response, int(parsed_ok),
                         latency_ms, in_tok, out_tok))
