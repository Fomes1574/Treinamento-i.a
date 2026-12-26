"""Pausa sem evento final e retomada com estado e histórico idênticos."""
from contextlib import closing
import json
import os
import sqlite3
import subprocess
import sys

import pytest

from genesis import checkpoint
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog


def call_genesis(*args, hashseed="42"):
    return subprocess.run(
        [sys.executable, "-m", "genesis.run", *map(str, args)],
        env={**os.environ, "PYTHONHASHSEED": hashseed}, capture_output=True, text=True,
    )


def snapshot_rows(log):
    return log.db.execute("SELECT tick, state_json FROM snapshots WHERE run_id=? ORDER BY tick",
                          (log.run_id,)).fetchall()


@pytest.mark.parametrize("seed,variante,pausa", [
    (1002, "zombie_visible", 108),
    (7, "control_no_symptoms", 158),
    (7, "zombie_visible", 0),
])
def test_retomada_equivale_a_execucao_continua(seed, variante, pausa, tmp_path):
    cfg = Scenario(seed=seed, condition=variante, n_humans=20, ticks=180, n_zombie_seed=3,
                   incubation_min=5, incubation_max=12)
    inteira = Simulation(cfg, MockBrain(seed))
    pausada = Simulation(cfg, MockBrain(seed))
    with closing(inteira.log.db), closing(pausada.log.db):
        inteira.run()
        assert not pausada.advance(pausa)
        if pausa:
            assert pausada.cenario.zstate and pausada.cenario.seen_pairs
            if variante == "zombie_visible":
                assert pausada.pending_heard and pausada.pending_witnessed
                assert pausada.proposals
        assert pausada.log.events("fim") == []
        arquivo = tmp_path / "pausa.sqlite"
        checkpoint.salvar(pausada, arquivo)
        original = arquivo.read_bytes()
        retomada = checkpoint.abrir(arquivo)
        with closing(retomada.log.db):
            assert retomada.tick == pausada.tick == pausa
            assert checkpoint._state(retomada) == checkpoint._state(pausada)
            assert retomada.log.events() == pausada.log.events()
            retomada.run(ticks=retomada.cfg.ticks - retomada.tick)
            assert checkpoint._state(retomada) == checkpoint._state(inteira)
            assert retomada.snapshot() == inteira.snapshot()
            assert retomada.log.events() == inteira.log.events()
            assert retomada.log.digest() == inteira.log.digest()
            assert snapshot_rows(retomada.log) == snapshot_rows(inteira.log)
            assert len(retomada.log.events("fim")) == 1
        assert arquivo.read_bytes() == original


def test_cli_retomada_em_outro_processo(tmp_path):
    cfg = ["--humans", 20, "--ticks", 180, "--seed", 1002, "--param", "n_zombie_seed=3"]
    inteira, pausa, retomada = (tmp_path / name for name in ("inteira.sqlite", "pausa.sqlite", "retomada.sqlite"))
    r = call_genesis(*cfg, "--db", inteira, "--json")
    assert r.returncode == 0, r.stderr
    p = call_genesis(*cfg, "--pausar-no-turno", 110, "--checkpoint", pausa, "--json")
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == {"checkpoint": str(pausa), "turnos_completos": 110}

    q = call_genesis("--retomar", pausa, "--db", retomada, "--json", hashseed="93")
    assert q.returncode == 0, q.stderr
    assert json.loads(q.stdout) == json.loads(r.stdout)
    a, b = EventLog(inteira), EventLog(retomada)
    with closing(a.db), closing(b.db):
        a.run_id = b.run_id = "s1002-zombie_visible-mock"
        assert a.events() == b.events()
        assert a.digest() == b.digest()
        assert snapshot_rows(a) == snapshot_rows(b)


def test_checkpoint_copia_so_a_execucao_ativa(tmp_path):
    log = EventLog()
    cfg = Scenario(n_humans=4, ticks=10)
    arquivo = tmp_path / "pausa.sqlite"
    with closing(log.db):
        Simulation(cfg, MockBrain(cfg.seed), log).run(ticks=2)
        sim = Simulation(cfg, MockBrain(cfg.seed), log)
        sim.advance(2)
        checkpoint.salvar(sim, arquivo)
        retomada = checkpoint.abrir(arquivo)
        with closing(retomada.log.db):
            assert retomada.run_id == sim.run_id
            assert retomada.log.db.execute("SELECT run_id FROM runs").fetchall() == [(sim.run_id,)]
            assert retomada.log.events() == sim.log.events()


@pytest.mark.parametrize("alteracao,mensagem", [
    ("version = 99", "Versão de checkpoint incompatível"),
    ("state_json = replace(state_json, '\"brain_seed\": 1000', '\"brain_seed\": 2000')", "corrompido"),
])
def test_rejeita_checkpoint_incompativel_ou_corrompido(alteracao, mensagem, tmp_path):
    sim = Simulation(Scenario(n_humans=4), MockBrain(1000))
    arquivo = tmp_path / "pausa.sqlite"
    saida = tmp_path / "saida.sqlite"
    with closing(sim.log.db):
        sim.advance(2)
        checkpoint.salvar(sim, arquivo)
    with closing(sqlite3.connect(arquivo)) as db, db:
        db.execute(f"UPDATE checkpoint SET {alteracao}")
    with pytest.raises(ValueError, match=mensagem):
        checkpoint.abrir(arquivo, saida)
    assert not saida.exists()


def test_preserva_arquivos_existentes(tmp_path):
    sim = Simulation(Scenario(n_humans=4), MockBrain(1000))
    arquivo = tmp_path / "pausa.sqlite"
    existente = tmp_path / "existente.sqlite"
    existente.write_bytes(b"conteudo anterior")
    with closing(sim.log.db):
        with pytest.raises(FileExistsError):
            checkpoint.salvar(sim, existente)
        checkpoint.salvar(sim, arquivo)
    with pytest.raises(FileExistsError):
        checkpoint.abrir(arquivo, existente)
    assert existente.read_bytes() == b"conteudo anterior"


def test_cli_rejeita_cerebro_fora_do_escopo(tmp_path):
    arquivo = tmp_path / "pausa.sqlite"
    result = call_genesis("--brain", "ollama:x", "--pausar-no-turno", 5, "--checkpoint", arquivo)
    assert result.returncode != 0
    assert "só com cérebro mock" in result.stderr
    assert not arquivo.exists()


def test_rejeita_execucao_ja_encerrada(tmp_path):
    sim = Simulation(Scenario(n_humans=4), MockBrain(1000))
    with closing(sim.log.db):
        sim.run(ticks=2)
        with pytest.raises(ValueError, match="execução aberta"):
            checkpoint.salvar(sim, tmp_path / "pausa.sqlite")


@pytest.mark.parametrize("cenario,variante,pausa", [
    ("sociedade", None, 40), ("muro", "fechados", 35), ("cidade", None, 60), ("meteoro", None, 0),
])
def test_retomada_da_sociedade_equivale_a_execucao_continua(cenario, variante, pausa, tmp_path):
    cfg = Scenario(seed=5, cenario=cenario, condition=variante, n_humans=16, ticks=110)
    inteira, pausada = Simulation(cfg, MockBrain(5)), Simulation(cfg, MockBrain(5))
    with closing(inteira.log.db), closing(pausada.log.db):
        inteira.run()
        pausada.advance(pausa)
        arquivo = tmp_path / "pausa.sqlite"
        checkpoint.salvar(pausada, arquivo)
        retomada = checkpoint.abrir(arquivo)
        with closing(retomada.log.db):
            assert retomada.cenario.sim is retomada and retomada.log.events() == pausada.log.events()
            retomada.run(ticks=cfg.ticks - pausa)
            assert retomada.log.digest() == inteira.log.digest()
            assert retomada.cenario.indicadores() == inteira.cenario.indicadores()
            assert snapshot_rows(retomada.log) == snapshot_rows(inteira.log)
