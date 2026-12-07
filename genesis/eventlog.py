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
  model TEXT, prompt TEXT, response TEXT,
  transport_ok INTEGER NOT NULL,      -- 0 = rede/timeout: nunca reaproveitado pelo cache
  parsed_ok INTEGER NOT NULL,         -- JSON válido e conforme o esquema
  from_cache INTEGER NOT NULL DEFAULT 0,
  error TEXT, params_json TEXT, latency_ms INTEGER, input_tokens INTEGER, output_tokens INTEGER);
CREATE INDEX IF NOT EXISTS llm_cache ON llm_calls(cache_key);
CREATE TABLE IF NOT EXISTS snapshots(
  run_id TEXT, tick INTEGER, state_json TEXT, PRIMARY KEY(run_id, tick));
"""
SCHEMA_VERSION = 2


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class EventLog:
    def __init__(self, path: str | Path = ":memory:", *,
                 cache_source: tuple[sqlite3.Connection, str] | None = None) -> None:
        self.path = str(path)
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)
        self.run_id: str | None = None
        self.cache_source = cache_source

    def unique_run_id(self, base: str) -> str:
        """Evita colisão quando o mesmo banco recebe outra execução com a mesma configuração."""
        taken = {r[0] for r in self.db.execute("SELECT run_id FROM runs WHERE run_id=? OR run_id LIKE ?",
                                                (base, base + "-r%"))}
        if base not in taken:
            return base
        n = 2
        while f"{base}-r{n}" in taken:
            n += 1
        return f"{base}-r{n}"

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
        return self.digest_run(self.db, self.run_id)

    @staticmethod
    def digest_run(db: sqlite3.Connection, run_id: str | None, *, replay: bool = False) -> str:
        h = hashlib.sha256()
        indices: dict[int, int] = {}
        rows = db.execute("SELECT seq,tick,actor,type,payload_json,status,reason,visible_to_json "
                          "FROM events WHERE run_id=? ORDER BY seq", (run_id,))
        for indice, (seq, *values) in enumerate(rows, 1):
            if replay:
                if values[2] == "tentativa_acao_livre" or values[2].startswith("livre_"):
                    indices[seq] = indice
                payload = json.loads(values[3])
                if values[4] in ("accepted", "rejected") and payload.get("origem") == "cache":
                    payload["origem"] = "llm"  # A mesma decisão pode ter vindo do modelo ou do cache.
                for campo in ("tentativa_seq", "efeito_seq"):
                    if campo in payload:
                        if payload[campo] not in indices:
                            raise ValueError("Referência causal inválida no registro.")
                        payload[campo] = indices[payload[campo]]
                values[3] = dumps(payload)
            h.update(dumps(values).encode())
        return h.hexdigest()

    # cache de LLM -----------------------------------------------------------
    def cached_response(self, cache_key: str) -> str | None:
        """Só respostas que chegaram do modelo (válidas ou não); falhas de transporte nunca."""
        if self.cache_source is None:
            row = self.db.execute("SELECT response FROM llm_calls WHERE cache_key=? AND transport_ok=1 "
                                  "AND from_cache=0 ORDER BY id LIMIT 1", (cache_key,)).fetchone()
        else:
            db, run_id = self.cache_source
            row = db.execute("SELECT response FROM llm_calls WHERE run_id=? AND cache_key=? AND transport_ok=1 "
                             "AND response IS NOT NULL ORDER BY id LIMIT 1", (run_id, cache_key)).fetchone()
        return row[0] if row else None

    def log_llm(self, tick, agent, cache_key, model, prompt, response, *, transport_ok: bool,
                parsed_ok: bool, from_cache: bool = False, error: str | None = None,
                params: dict | None = None, latency_ms: int | None = None, in_tok=None, out_tok=None) -> None:
        self.db.execute("INSERT INTO llm_calls(run_id,tick,agent,cache_key,model,prompt,response,transport_ok,"
                        "parsed_ok,from_cache,error,params_json,latency_ms,input_tokens,output_tokens)"
                        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (self.run_id, tick, agent, cache_key, model, prompt, response, int(transport_ok),
                         int(parsed_ok), int(from_cache), error, dumps(params or {}), latency_ms, in_tok, out_tok))

    def save_snapshot(self, tick: int, state: dict) -> None:
        self.db.execute("INSERT OR REPLACE INTO snapshots VALUES (?,?,?)", (self.run_id, tick, dumps(state)))

    def llm_stats(self) -> dict:
        row = self.db.execute("SELECT COUNT(*), SUM(transport_ok), SUM(parsed_ok), SUM(from_cache), "
                              "AVG(CASE WHEN from_cache=0 THEN latency_ms END) FROM llm_calls WHERE run_id=?",
                              (self.run_id,)).fetchone()
        return {"chamadas": row[0] or 0, "transporte_ok": row[1] or 0, "json_valido": row[2] or 0,
                "do_cache": row[3] or 0, "latencia_media_ms": round(row[4]) if row[4] else None}
