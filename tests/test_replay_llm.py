"""A CLI reproduz uma execução específica usando apenas as respostas registradas."""
from contextlib import closing
import json
import sqlite3
import subprocess
import sys

import pytest

from genesis.brains.llm import LLMBrain, OllamaClient
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.metrics import summarize
from genesis.run import make_arbitro


class ModeloRegistrado(OllamaClient):
    def __init__(self, *, falha=False):
        super().__init__("modelo-de-teste")
        self.falha = falha
        self.turno = 0

    def complete(self, system, prompt, seed, schema=None):
        props = schema["properties"]
        if self.falha:
            raise ConnectionError("modelo indisponível no teste")
        if "conclusoes" in props:
            return '{"conclusoes":["Ainda prefiro conversar."]}', 4, 2
        if "pensamento" not in props:
            return '{"acao":"projeto"}', 4, 2
        self.turno += 1
        if self.turno == 1:
            return "resposta inválida", 4, 2
        return json.dumps({"acao": "acao_livre", "texto": f"Começo um canteiro comunitário {self.turno}."}), 4, 2


def registrar(path, *, falha=False, terminar=True):
    log = EventLog(path)
    cfg = Scenario(cenario="sociedade", seed=29, n_humans=4, ticks=12, llm_every=1, snapshot_every=3)
    brain = LLMBrain(ModeloRegistrado(falha=falha), log, cfg.seed, every=cfg.llm_every,
                     reflexao_dias=1, model_tag="ollama:modelo-de-teste")
    sim = Simulation(cfg, brain, log, arbitro=make_arbitro("llm", brain, log))
    with closing(log.db):
        if terminar:
            sim.run()
        else:
            sim.advance(4)
        return sim.run_id, summarize(log)


def replay(path, run_id, *opts):
    return subprocess.run([sys.executable, "-m", "genesis.run", "--db", str(path), "--replay-de", run_id,
                           *opts], capture_output=True, text=True)


def test_cli_reproduz_decisao_reflexao_e_arbitro_sem_alterar_origem(tmp_path):
    db = tmp_path / "registro.sqlite"
    run_id, resumo = registrar(db)
    with closing(sqlite3.connect(db)) as source:
        assert source.execute("SELECT COUNT(*) FROM llm_calls WHERE agent='arbitro'").fetchone()[0] > 0
        assert source.execute("SELECT COUNT(*) FROM events WHERE type='reflexao'").fetchone()[0] > 0
        assert source.execute("SELECT COUNT(*) FROM events WHERE type='livre_projeto'").fetchone()[0] > 0
        assert source.execute("SELECT COUNT(*) FROM llm_calls WHERE parsed_ok=0").fetchone()[0] > 0
    original = db.read_bytes()
    resultado = replay(db, run_id, "--reflexao-dias", "1", "--json")
    assert resultado.returncode == 0, resultado.stderr
    observado = json.loads(resultado.stdout)
    assert observado["censo_final"] == resumo["censo_final"]
    assert observado["llm"]["chamadas"] == resumo["llm"]["chamadas"]
    assert observado["llm"]["do_cache"] == observado["llm"]["chamadas"] > 0
    assert "Reprodução verificada" in resultado.stderr
    assert db.read_bytes() == original


def test_replay_aceita_execucao_que_ja_usou_cache(tmp_path):
    db = tmp_path / "registro.sqlite"
    registrar(db)
    run_id, resumo = registrar(db)
    assert resumo["llm"]["do_cache"] == resumo["llm"]["chamadas"] > 0
    r = replay(db, run_id, "--reflexao-dias", "1", "--json")
    assert r.returncode == 0, r.stderr


def test_replay_falha_se_faltar_resposta_na_execucao_selecionada(tmp_path):
    db = tmp_path / "registro.sqlite"
    registrar(db)
    run_id, _ = registrar(db)
    # Outra execução no banco ainda possui a mesma resposta.
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("DELETE FROM llm_calls WHERE id=(SELECT MIN(id) FROM llm_calls WHERE run_id=?)", (run_id,))
    r = replay(db, run_id, "--reflexao-dias", "1")
    assert r.returncode != 0 and "resposta ausente no cache" in r.stderr
    assert not r.stdout


def test_replay_informa_divergencia_com_evento_original(tmp_path):
    db = tmp_path / "registro.sqlite"
    run_id, _ = registrar(db)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("INSERT INTO events(run_id,tick,type,payload_json,status) VALUES (?,0,'extra','{}','engine')",
                  (run_id,))
    r = replay(db, run_id, "--reflexao-dias", "1")
    assert r.returncode != 0 and "eventos da reprodução divergiram" in r.stderr
    assert not r.stdout


def test_replay_informa_divergencia_em_snapshot(tmp_path):
    db = tmp_path / "registro.sqlite"
    run_id, _ = registrar(db)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("UPDATE snapshots SET state_json='{}' WHERE run_id=? AND tick=0", (run_id,))
    r = replay(db, run_id, "--reflexao-dias", "1")
    assert r.returncode != 0 and "snapshots da reprodução divergiram" in r.stderr
    assert not r.stdout


@pytest.mark.parametrize("opts,mensagem", [
    ({"falha": True}, "falhas de transporte"),
    ({"terminar": False}, "registro não está encerrado"),
])
def test_replay_recusa_origem_nao_reproduzivel(opts, mensagem, tmp_path):
    db = tmp_path / "registro.sqlite"
    run_id, _ = registrar(db, **opts)
    r = replay(db, run_id, "--reflexao-dias", "1")
    assert r.returncode != 0 and mensagem in r.stderr
    assert not r.stdout
