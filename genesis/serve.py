"""Servidor local do Genesis Studio (somente 127.0.0.1).

  python -m genesis.serve            # abre http://127.0.0.1:8765/
  python -m genesis.serve --port 9000

Serve a pasta studio/ e uma API mínima de orquestração:
  GET  /api/ping
  GET  /api/cenarios   catálogo: cenários, variantes, parâmetros (com ajuda)
  POST /api/sim/nova   {"cenario":"meteoro","variante":"aviso_curto","params":{"capacidade_abrigo":15},
                        "semente":1000,"habitantes":30,"turnos":365,"cerebro":"mock"}
                       ("condicao" ainda é aceito como sinônimo de "variante")
  POST /api/sim/passo  {"n":1}         -> quadros novos, eventos novos, leis, lembranças
  GET  /api/sim/estado

O motor roda numa thread separada do navegador; a interface nunca altera o mundo.
"""
from __future__ import annotations

import argparse
import json
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .brains.llm import LLMBrain, make_client
from .brains.mock import MockBrain
from .config import Scenario
from .engine import Simulation
from .eventlog import EventLog
from .export import events_for_ui, frame, header, memories_for_ui
from .metrics import institutions, milestones, summarize

STUDIO = Path(__file__).resolve().parent.parent / "studio"
MAX_STEPS_PER_CALL = 144
MAX_HUMANS = 300      # limite da interface; o motor aceita mais pela linha de comando
MAX_TICKS = 4320      # 30 dias no surto (10 min/turno) ou ~11 anos nos cenários de 1 dia/turno


class Session:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.sim: Simulation | None = None
        self.last_seq = 0
        self.error: str | None = None

    def new(self, cfg: dict) -> dict:
        seed = int(cfg.get("semente", 1000))
        cenario = str(cfg.get("cenario", "surto"))
        cond = cfg.get("variante") or cfg.get("condicao") or None
        params = cfg.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError("params deve ser um objeto {nome: valor}")
        n_humans = int(cfg.get("habitantes", 30))
        ticks = cfg.get("turnos")
        ticks = int(ticks) if ticks not in (None, "") else None
        if not 1 <= n_humans <= MAX_HUMANS:
            raise ValueError(f"habitantes deve estar entre 1 e {MAX_HUMANS}")
        sc = Scenario(seed=seed, cenario=cenario, condition=cond, n_humans=n_humans, ticks=ticks, params=params)
        sc.validate()
        if not 1 <= sc.ticks <= MAX_TICKS:
            raise ValueError(f"turnos deve estar entre 1 e {MAX_TICKS}")
        log = EventLog()
        brain_spec = str(cfg.get("cerebro", "mock"))
        brain = MockBrain(seed) if brain_spec == "mock" else LLMBrain(make_client(brain_spec), log, seed,
                                                                     every=sc.llm_every, model_tag=brain_spec)
        with self.lock:
            from .run import make_arbitro
            self.sim = Simulation(sc, brain, log, arbitro=make_arbitro("auto", brain, log))
            self.last_seq = 0
            self.error = None
            data = header(self.sim)
            data["frames"] = [frame(self.sim)]
            data.update(self._delta())
            return data

    def _delta(self) -> dict:
        sim = self.sim
        ev = events_for_ui(sim, self.last_seq)
        row = sim.log.db.execute("SELECT MAX(seq) FROM events WHERE run_id=?", (sim.run_id,)).fetchone()
        self.last_seq = row[0] or self.last_seq
        return {"eventos": ev, "leis": institutions(sim.log), "lembrancas": memories_for_ui(sim),
                "marcos": milestones(sim.log) if sim.cfg.cenario == "surto" else {}, "concluida": self.done()}

    def done(self) -> bool:
        return (self.sim.tick >= self.sim.cfg.ticks or not self.sim.acting_humans()
                or self.sim.cenario.deve_parar())

    def step(self, n: int) -> dict:
        if self.sim is None:
            raise ValueError("nenhuma simulação criada")
        n = max(1, min(int(n), MAX_STEPS_PER_CALL))
        with self.lock:
            frames = []
            for _ in range(n):
                if self.done():
                    break
                self.sim.step()
                frames.append(frame(self.sim))
            out = {"frames": frames, **self._delta()}
            if out["concluida"]:
                out["resumo"] = summarize(self.sim.log)
            return out


SESSION = Session()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(STUDIO), **kw)

    def log_message(self, fmt, *args):  # silencioso
        pass

    def _json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 10_000:
            raise ValueError("pedido grande demais")
        raw = self.rfile.read(length) if length else b"{}"
        data = json.loads(raw or b"{}")
        if not isinstance(data, dict):
            raise ValueError("JSON deve ser um objeto")
        return data

    def do_GET(self):
        if self.path == "/api/ping":
            from .export import CONTRACT_VERSION
            return self._json({"ok": True, "contrato": "genesis-replay", "versao": CONTRACT_VERSION})
        if self.path == "/api/cenarios":
            from .cenarios import catalogo
            return self._json({"cenarios": catalogo()})
        if self.path == "/api/sim/estado":
            sim = SESSION.sim
            if sim is None:
                return self._json({"ativa": False})
            return self._json({"ativa": True, "tick": sim.tick, "censo": sim.census(), "run_id": sim.run_id})
        if self.path.startswith("/api/"):
            return self._json({"erro": "rota desconhecida"}, HTTPStatus.NOT_FOUND)
        return super().do_GET()

    def do_POST(self):
        try:
            if self.path == "/api/sim/nova":
                return self._json(SESSION.new(self._body()))
            if self.path == "/api/sim/passo":
                return self._json(SESSION.step(self._body().get("n", 1)))
            return self._json({"erro": "rota desconhecida"}, HTTPStatus.NOT_FOUND)
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            return self._json({"erro": str(e)}, HTTPStatus.BAD_REQUEST)
        except Exception as e:  # erro do motor: visível na interface, nunca silencioso
            SESSION.error = f"{type(e).__name__}: {e}"
            return self._json({"erro": SESSION.error}, HTTPStatus.INTERNAL_SERVER_ERROR)


def make_server(port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)   # nunca 0.0.0.0


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    srv = make_server(args.port)
    print(f"Genesis Studio em http://127.0.0.1:{args.port}/  (Ctrl+C para sair)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
