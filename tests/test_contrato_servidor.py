"""Contrato motor -> interface ("genesis-replay" v1) e servidor local.

Garante que a interface recebe sempre o mesmo formato e que o servidor:
  - só escuta em 127.0.0.1;
  - devolve erros como JSON (nunca stack trace em HTML);
  - não aceita pedidos fora dos limites.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pytest

from genesis import serve
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.export import CONTRACT, CONTRACT_VERSION, STATUS_CODE, record, write_js
from genesis.world import BUILDING_SPECS, HEIGHT, WIDTH

FRAME_ROW = ["x", "y", "status", "ferido", "perigo", "acao", "pensamento", "ok", "resultado"]


@pytest.fixture(scope="module")
def rec():
    sim = Simulation(Scenario(seed=1002, n_humans=20, ticks=120), MockBrain(1002), EventLog())
    return record(sim)


def test_header(rec):
    assert rec["contrato"] == CONTRACT and rec["versao"] == CONTRACT_VERSION
    assert rec["mapa"]["largura"] == WIDTH and rec["mapa"]["altura"] == HEIGHT
    assert [b["nome"] for b in rec["mapa"]["predios"]] == [n for n, _ in BUILDING_SPECS]
    ids = [p["id"] for p in rec["pessoas"]]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
    assert sum(1 for p in rec["pessoas"] if not p["forasteiro"]) == 20
    for p in rec["pessoas"]:
        if p["forasteiro"]:
            continue
        assert {"coragem", "cautela", "sociabilidade", "lideranca", "ceticismo"} <= set(p["tracos"])
        assert all(0.0 <= v <= 1.0 for v in p["tracos"].values())


def test_frames(rec):
    frames = rec["frames"]
    assert frames[0]["t"] == 0
    assert [f["t"] for f in frames] == list(range(len(frames)))
    n = len(rec["pessoas"])
    for f in frames:
        assert len(f["p"]) == n
        assert len(f["portas"]) == len(BUILDING_SPECS)
        for row in f["p"]:
            assert len(row) == len(FRAME_ROW)
            assert 0 <= row[0] < WIDTH and 0 <= row[1] < HEIGHT
            assert row[2] in STATUS_CODE.values()
            assert 0.0 <= row[4] <= 1.0
            assert len(row[6]) <= 120 and len(row[8]) <= 120
        c = f["censo"]
        assert c["human"] + c["incubating"] + c["zombie"] + c["dead"] + c["destroyed"] == c["populacao"] == 20


def test_events_and_laws(rec):
    seqs = [e["seq"] for e in rec["eventos"]]
    assert seqs == sorted(seqs)
    ids = {p["id"] for p in rec["pessoas"]}
    for e in rec["eventos"]:
        assert e["texto"] and (e["ator"] is None or e["ator"] in ids)
        assert e["t"] <= rec["frames"][-1]["t"]
    names = {p["nome"] for p in rec["pessoas"]}
    for law in rec["leis"]:
        assert law["autor"] in names
        assert law["votos"][law["autor"]] == "sim (autor)"
        assert law["resultado"] in ("adotada", "rejeitada", "aberta")


def test_frames_rebuild_the_log(rec):
    """Posições do último quadro batem com as do motor (a interface não inventa nada)."""
    sim = Simulation(Scenario(seed=1002, n_humans=20, ticks=120), MockBrain(1002), EventLog())
    sim.run()
    last = rec["frames"][-1]["p"]
    for row, p in zip(last, sorted(sim.people.values(), key=lambda q: q.pid)):
        assert (row[0], row[1]) == p.pos


def test_write_js_is_loadable(tmp_path, rec):
    out = tmp_path / "r.js"
    write_js(rec, out, "chave")
    text = out.read_text(encoding="utf-8")
    prefix = 'window.GENESIS_RUNS=window.GENESIS_RUNS||{};window.GENESIS_RUNS["chave"]='
    assert text.startswith(prefix) and text.rstrip().endswith(";")
    assert json.loads(text[len(prefix):].rstrip()[:-1])["contrato"] == CONTRACT


# ------------------------------------------------------------------ servidor
@pytest.fixture()
def server():
    with serve.make_server(0) as srv:
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            yield f"http://127.0.0.1:{srv.server_address[1]}", srv
        finally:
            srv.shutdown()
            th.join(timeout=5)


def call(base, path, body=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(base + path, data=data, method="POST" if data is not None else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.headers.get("Content-Type"), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type"), e.read()


def test_binds_loopback_only(server):
    _, srv = server
    assert srv.server_address[0] == "127.0.0.1"


def test_ping_and_static(server):
    base, _ = server
    st, ct, body = call(base, "/api/ping")
    assert st == 200 and json.loads(body)["contrato"] == CONTRACT
    st, ct, body = call(base, "/index.html")
    assert st == 200 and "text/html" in ct and b"observatorio.js" in body
    st, _, _ = call(base, "/observatorio.js")
    assert st == 200


def test_full_session(server):
    base, _ = server
    st, _, body = call(base, "/api/sim/estado")
    assert json.loads(body) == {"ativa": False}
    st, _, body = call(base, "/api/sim/passo", {"n": 1})
    assert st == 400 and "nenhuma" in json.loads(body)["erro"]
    st, _, body = call(base, "/api/sim/nova", {"semente": 9, "condicao": "zombie_visible", "habitantes": 12,
                                               "turnos": 40, "cerebro": "mock"})
    assert st == 200
    d = json.loads(body)
    assert d["contrato"] == CONTRACT and len(d["frames"]) == 1 and d["concluida"] is False
    total = 1
    while True:
        st, _, body = call(base, "/api/sim/passo", {"n": 500})   # limitado a 144 pelo servidor
        assert st == 200
        step = json.loads(body)
        total += len(step["frames"])
        if step["concluida"]:
            assert "resumo" in step
            break
    assert total <= 41
    st, _, body = call(base, "/api/sim/estado")
    assert json.loads(body)["ativa"] is True


def test_sessao_aceita_criacao_e_avanco_de_threads_distintas(server):
    _, srv = server
    inicial = srv.session.new({"semente": 9, "habitantes": 6, "turnos": 30})
    with ThreadPoolExecutor(max_workers=1) as outra_thread:
        dados = outra_thread.submit(srv.session.step, 3).result(timeout=15)

    assert [f["t"] for f in dados["frames"]] == [1, 2, 3]
    assert srv.session.state()["run_id"] == inicial["meta"]["run_id"]


def test_avancos_http_concorrentes_e_estado_consistente(server):
    base, _ = server
    status, _, body = call(base, "/api/sim/nova", {"semente": 9, "habitantes": 6, "turnos": 30})
    assert status == 200
    run_id = json.loads(body)["meta"]["run_id"]
    barreira = threading.Barrier(4, timeout=10)

    def requisicao(path, dados=None):
        barreira.wait()
        status, _, body = call(base, path, dados)
        assert status == 200, body
        return json.loads(body)

    with ThreadPoolExecutor(max_workers=4) as pool:
        passos = [pool.submit(requisicao, "/api/sim/passo", {"n": 3}) for _ in range(3)]
        estado = pool.submit(requisicao, "/api/sim/estado")
        lotes = [f.result(timeout=20) for f in passos]
        durante = estado.result(timeout=20)

    assert sorted([f["t"] for f in lote["frames"]] for lote in lotes) == [
        [1, 2, 3], [4, 5, 6], [7, 8, 9],
    ]
    assert durante["run_id"] == run_id and durante["tick"] in {0, 3, 6, 9}
    status, _, body = call(base, "/api/sim/estado")
    assert status == 200 and json.loads(body)["tick"] == 9


def test_servidores_locais_tem_sessoes_independentes(server):
    base, _ = server
    with serve.make_server(0) as outro:
        outro.session.new({"semente": 9, "habitantes": 6, "turnos": 30})
        assert outro.session.state()["ativa"] is True
        _, _, body = call(base, "/api/sim/estado")
        assert json.loads(body) == {"ativa": False}


def test_substituicao_e_falha_na_criacao_fecham_conexoes_na_thread_dona(monkeypatch):
    abertas, fechadas = [], []
    conectar = sqlite3.connect

    class ConexaoObservada(sqlite3.Connection):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            abertas.append((self, threading.get_ident()))

        def close(self):
            super().close()
            fechadas.append((self, threading.get_ident()))

    monkeypatch.setattr(sqlite3, "connect", lambda *a, **kw: conectar(*a, **kw, factory=ConexaoObservada))

    with serve.make_server(0) as srv:
        sessao = srv.session
        anterior = sessao.new({"semente": 9, "habitantes": 6, "turnos": 30})
        sessao.step(2)
        with pytest.raises(ValueError, match="cérebro desconhecido"):
            sessao.new({"cerebro": "desconhecido:x"})
        assert sessao.state()["tick"] == 2
        assert sessao.state()["run_id"] == anterior["meta"]["run_id"]
        assert fechadas == [abertas[1]]

        nova = sessao.new({"semente": 10, "habitantes": 6, "turnos": 30})
        assert sessao.state()["run_id"] == nova["meta"]["run_id"] != anterior["meta"]["run_id"]
        assert [f["t"] for f in sessao.step(1)["frames"]] == [1]
        assert fechadas == [abertas[1], abertas[0]]

    assert fechadas == [abertas[1], abertas[0], abertas[2]]
    assert len({thread for _, thread in abertas}) == 1
    assert abertas[0][1] != threading.get_ident()


@pytest.mark.parametrize("payload,frag", [
    ({"condicao": "fantasma"}, "variante"),
    ({"cenario": "atlantida"}, "atlantida"),
    ({"cenario": "meteoro", "params": {"impacto_em_anos": -1}}, "impacto_em_anos"),
    ({"cenario": "muro", "params": {"nao_existe": 1}}, "nao_existe"),
    ({"habitantes": 0}, "habitantes"),
    ({"habitantes": 5000}, "habitantes"),
    ({"turnos": 10**7}, "turnos"),
    ({"cerebro": "desconhecido:x"}, "cérebro"),
])
def test_bad_requests_are_json(server, payload, frag):
    base, _ = server
    st, ct, body = call(base, "/api/sim/nova", payload)
    assert st == 400 and "application/json" in ct
    assert frag in json.loads(body)["erro"]


def test_malformed_and_unknown(server):
    base, _ = server
    st, ct, body = call(base, "/api/sim/nova", raw=b"{nao-e-json")
    assert st == 400 and "application/json" in ct
    st, _, body = call(base, "/api/sim/nova", raw=b"[1,2]")
    assert st == 400
    st, _, body = call(base, "/api/sim/nova", raw=b"{" + b" " * 20_000 + b"}")
    assert st == 400 and "grande" in json.loads(body)["erro"]
    st, _, _ = call(base, "/api/nada")
    assert st == 404
    st, _, _ = call(base, "/api/nada", {"x": 1})
    assert st == 404


def test_no_path_traversal(server):
    base, _ = server
    st, _, body = call(base, "/../genesis/serve.py")
    assert b"SESSION" not in body
    st, _, body = call(base, "/%2e%2e/pyproject.toml")
    assert b"genesis-zumbi" not in body
