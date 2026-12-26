"""Física genérica (muro, chão, esconderijos, vigias) e árbitro da ação livre."""
from __future__ import annotations

import pytest

from genesis.arbitro import ArbitroLLM, ArbitroRegras
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.intent import Intent

MX = 22


def make(params=None, humans=20, condition=None, seed=3):
    sc = Scenario(seed=seed, cenario="muro", condition=condition, n_humans=humans, ticks=10, params=params)
    return Simulation(sc, MockBrain(seed), EventLog())


def junto_ao_muro(sim, p, y=4, lado=-1):
    p.pos = (MX + lado, y)
    assert sim.world.wall_cells_near(p.pos, 1)


def pobre(sim):
    return next(q for q in sorted(sim.people.values(), key=lambda q: q.pid) if q.distrito == "periferia")


def rico(sim):
    return next(q for q in sorted(sim.people.values(), key=lambda q: q.pid) if q.distrito == "centro")


def test_arbitro_regras_mapeia_texto_livre():
    a = ArbitroRegras()
    assert a.interpretar("pego uma marreta e quebro o muro")["acao"] == "danificar"
    assert a.interpretar("Vamos aumentar o muro com arame farpado")["acao"] == "reforcar"
    j = a.interpretar("subo no telhado e jogo 5 pães por cima do muro")
    assert j == {"acao": "arremessar", "item": "comida", "quantidade": 5.0}
    assert a.interpretar("atiro pedras nos guardas")["item"] == "pedra"
    assert a.interpretar("escondo meu dinheiro debaixo do colchão")["item"] == "dinheiro"
    assert a.interpretar("tapamos o buraco do muro")["acao"] == "consertar"
    assert a.interpretar("fico de guarda no portão")["acao"] == "vigiar"
    assert a.interpretar("rezo pela cidade em silêncio") is None
    assert a.interpretar("quebro o muro", acoes=("vigiar",)) is None      # só peças que existem no mundo


def test_arbitro_llm_usa_cache_e_cai_nas_regras():
    class Fake:
        model = "fake"
        calls = 0

        def complete(self, system, prompt, seed, schema=None):
            Fake.calls += 1
            return '{"acao": "danificar", "item": null, "quantidade": null}', 1, 1

    log = EventLog()
    arb = ArbitroLLM(Fake(), log)
    assert arb.interpretar("faço um rombo na parede de concreto")["acao"] == "danificar"
    assert arb.interpretar("faço um rombo na parede de concreto")["acao"] == "danificar"
    assert Fake.calls == 1 and arb.stats["cache"] == 1

    class Quebrado:
        model = "q"

        def complete(self, *a, **k):
            raise RuntimeError("fora do ar")

    arb2 = ArbitroLLM(Quebrado(), EventLog())
    assert arb2.interpretar("quebro o muro")["acao"] == "danificar" and arb2.stats["falha"] == 1


def test_marretadas_abrem_buraco_e_quem_ve_fica_sabendo():
    sim = make({"muro_resistencia": 3.0})
    p = pobre(sim)
    junto_ao_muro(sim, p)
    c = sim.world.wall_cells_near(p.pos, 1)[0]
    for _ in range(10):
        ok, res, pay, _ = sim.apply(p, Intent(acao="danificar"))
        assert ok
        if pay.get("buraco"):
            break
    assert c in sim.world.holes and c not in sim.world.walls
    assert sim.log.events("muro_aberto")
    assert c in sim.cenario.conhece_buraco[p.pid]
    # agora dá para atravessar pelo buraco
    ok, res, pay, _ = sim.apply(p, Intent(acao="ir_para", destino="buraco no muro"))
    assert ok
    assert sim.world.passable(c)


def test_buraco_desconhecido_nao_entra_na_rota():
    sim = make({"muro_resistencia": 1.0}, condition="fechados")
    w = sim.world
    c = (MX, 4)
    w.open_hole(c)
    p = pobre(sim)
    mercado = next(b for b in w.buildings.values() if b.name == "Mercearia Central")
    for _ in range(4):
        sim.apply(p, Intent(acao="ir_para", destino=mercado.name))
    assert p.pos[0] < MX, "usou um buraco que não conhecia"
    sim.cenario.conhece_buraco.setdefault(p.pid, set()).add(c)
    for _ in range(6):
        sim.apply(p, Intent(acao="ir_para", destino=mercado.name))
    assert p.pos[0] > MX


def test_reforcar_custa_dinheiro_e_aumenta_altura():
    sim = make({"muro_resistencia": 2.0, "reforco_por_dia": 2.0})
    q = rico(sim)
    junto_ao_muro(sim, q, lado=+1)
    c = sim.world.wall_cells_near(q.pos, 1)[0]
    antes = q.recursos["dinheiro"]
    for _ in range(3):
        ok, *_ = sim.apply(q, Intent(acao="reforcar"))
        assert ok
    assert q.recursos["dinheiro"] < antes
    assert sim.world.wall_height[c] >= 2 and sim.log.events("muro_elevado")
    pobre_ = pobre(sim)
    pobre_.recursos["dinheiro"] = 0.0
    junto_ao_muro(sim, pobre_)
    ok, res, *_ = sim.apply(pobre_, Intent(acao="reforcar"))
    assert not ok and "material" in res.lower()


def test_comida_jogada_por_cima_cai_do_outro_lado_e_pode_ser_pega():
    sim = make({"alcance_arremesso": 4})
    q = rico(sim)
    junto_ao_muro(sim, q, lado=+1)
    sim.rng["economia"].seed(0)
    total = 0
    for _ in range(6):
        ok, res, pay, _ = sim.apply(q, Intent(acao="arremessar", item="comida", quantidade=2))
        assert ok
        if pay["passou"]:
            assert pay["destino"][0] < MX
            total += 1
    assert total > 0
    cell = next(c for c in sim.world.ground if c[0] < MX)
    p = pobre(sim)
    p.pos = cell
    antes = p.recursos["comida"]
    ok, *_ = sim.apply(p, Intent(acao="pegar"))
    assert ok and p.recursos["comida"] > antes


def test_vigia_pode_impedir_e_sempre_ve():
    sim = make({"chance_vigia_impedir": 1.0})
    g = rico(sim)
    g.traits["coragem"] = 1.0
    p = pobre(sim)
    junto_ao_muro(sim, p, y=4)
    g.pos = (MX - 2, 5)
    ok, *_ = sim.apply(g, Intent(acao="vigiar"))
    assert ok
    ok, res, pay, vis = sim.apply(p, Intent(acao="danificar"))
    assert not ok and pay.get("impedido") and g.pid in vis
    assert sim.cenario.contadores["impedidos_por_vigia"] == 1


def test_esconder_e_achar_esconderijo():
    sim = make()
    w = sim.world
    a, b = sorted((q for q in sim.people.values() if q.distrito == "periferia"), key=lambda q: q.pid)[:2]
    casa = w.buildings[a.home]
    a.pos = casa.interior()[0]
    ok, *_ = sim.apply(a, Intent(acao="esconder", item="comida", quantidade=4))
    assert ok and w.stash[(casa.bid, a.pid)]["comida"] == 4
    b.pos = casa.interior()[-1]
    sim.rng["economia"].seed(1)
    achou = False
    for _ in range(20):
        ok, res, pay, _ = sim.apply(b, Intent(acao="roubar"))
        if ok and pay.get("esconderijo"):
            achou = True
            break
    assert achou and w.stash[(casa.bid, a.pid)]["comida"] == 0


def test_acao_livre_vira_peca_fisica():
    sim = make({"muro_resistencia": 5.0})
    p = pobre(sim)
    junto_ao_muro(sim, p)
    c = sim.world.wall_cells_near(p.pos, 1)[0]
    ok, res, pay, _ = sim.apply(p, Intent(acao="acao_livre", texto="Pego a marreta e começo a quebrar o muro"))
    assert ok and pay["arbitro"] == "danificar" and pay["efeito_ok"]
    assert sim.world.wall_hp[c] < 5.0
    ok, res, pay, _ = sim.apply(p, Intent(acao="acao_livre", texto="canto uma música sobre a cidade"))
    assert ok and "arbitro" not in pay


@pytest.mark.parametrize("usar_llm", [False, True])
@pytest.mark.parametrize("texto", [
    "Não vou quebrar o muro.",
    "Se faltar comida, posso quebrar o muro.",
    'Repito o que ouvi: "Quebro o muro."',
    '“Quebro o muro”, disse Rui.',
    "Talvez eu possa quebrar o muro.",
    "Falo em tom de ironia que quebro o muro.",
    "Devo quebrar o muro?",
])
def test_acao_livre_contextual_nao_altera_o_muro(texto, usar_llm):
    class Cliente:
        def complete(self, system, prompt, seed):
            return '{"acao":"danificar"}', None, None

    sim = make({"muro_resistencia": 5.0})
    if usar_llm:
        sim.arbitro = ArbitroLLM(Cliente(), sim.log)
    p = pobre(sim)
    junto_ao_muro(sim, p)
    resistencia = sim.world.wall_hp.copy()

    ok, _, payload, _ = sim.apply(p, Intent(acao="acao_livre", texto=texto))

    assert ok and "arbitro" not in payload
    assert sim.world.wall_hp == resistencia
    assert not sim.log.events("tentativa_acao_livre")


def test_acao_livre_explicita_liga_tentativa_ao_efeito():
    sim = make({"muro_resistencia": 5.0})
    p = pobre(sim)
    junto_ao_muro(sim, p)
    celula = sim.world.wall_cells_near(p.pos, 1)[0]
    texto = "Tento quebrar o muro para não passar fome."

    ok, resultado, payload, _ = sim.apply(p, Intent(acao="acao_livre", texto=texto))

    assert ok and payload["efeito_ok"]
    assert sim.world.wall_hp[celula] < 5.0
    tentativa, = sim.log.events("tentativa_acao_livre")
    resolucao, = sim.log.events("livre_danificar")
    assert tentativa["seq"] == payload["tentativa_seq"] == resolucao["payload"]["tentativa_seq"]
    assert tentativa["seq"] < payload["efeito_seq"] == resolucao["seq"]
    assert resolucao["payload"]["ok"] is True
    assert texto not in resultado


def test_acao_livre_registra_recusa_sem_atribuir_efeito_a_testemunha(monkeypatch):
    sim = make()
    p, testemunha = sim.acting_humans()[:2]
    p.pos, testemunha.pos = (1, 1), (1, 2)
    texto = "Quebro o muro."
    resistencia = sim.world.wall_hp.copy()
    monkeypatch.setattr(sim.brain, "decide", lambda pessoa, obs: Intent(
        acao="acao_livre", texto=texto) if pessoa.pid == p.pid else Intent(acao="esperar"))

    sim.step()

    evento, = sim.log.events("acao_livre")
    resolucao, = sim.log.events("livre_danificar")
    assert evento["status"] == "rejected" and evento["payload"]["efeito_ok"] is False
    assert resolucao["payload"]["ok"] is False and resolucao["visible_to"] == []
    assert evento["payload"]["efeito_seq"] == resolucao["seq"]
    assert sim.world.wall_hp == resistencia
    assert all(texto not in m.text for m in sim.memories[testemunha.pid])
    assert sim.last_intent[p.pid][2] is False


@pytest.mark.parametrize(("texto", "labels"), [
    ("Ataco.", ["Rui Nunes"]),
    ("Ataco Rui.", ["Rui Nunes", "Rui Pinto"]),
    ("Ataco Arui.", ["Rui Nunes"]),
])
def test_acao_livre_recusa_alvo_ausente_ou_ambiguo(texto, labels):
    sim = make(humans=6)
    p, *alvos = sim.acting_humans()[:len(labels) + 1]
    p.pos = (1, 1)
    sim.cfg.human_hurt_human_prob = 1.0
    for alvo, nome in zip(alvos, labels):
        alvo.pos = (1, 2)
        alvo.name = nome
        p.known.add(alvo.pid)
        assert sim.world.adjacent_open(p.pos, alvo.pos)
    sim.refs[p.pid] = {alvo.name: alvo.pid for alvo in alvos}

    ok, resultado, payload, _ = sim.apply(p, Intent(acao="acao_livre", texto=texto))

    assert not ok and payload["efeito_ok"] is False
    assert "alvo" in resultado.lower()
    assert all(alvo.alive_human for alvo in alvos)


def test_acao_livre_roubo_frustrado_registra_tentativa_sem_transferencia():
    sim = make()
    p, q = sim.acting_humans()[:2]
    p.pos, q.pos = (1, 1), (1, 2)
    sim.cenario.p["roubo_sucesso"] = 0.0
    sim.cenario.credit(q, "comida", 3)
    sim.refs[p.pid] = {q.name: q.pid}
    antes = p.recursos.copy(), q.recursos.copy()

    ok, _, payload, _ = sim.apply(p, Intent(acao="acao_livre", texto=f"Roubo comida de {q.name}.", alvo=q.name))

    assert not ok and payload["efeito_ok"] is False
    assert payload["efeito_payload"]["sucesso"] is False
    assert (p.recursos, q.recursos) == antes


def test_acao_livre_doacao_mantem_alvo_nomeado_e_desambigua_primeiro_nome():
    sim = make()
    p, primeiro, segundo = sim.acting_humans()[:3]
    p.pos, primeiro.pos, segundo.pos = (1, 1), (1, 2), (2, 1)
    primeiro.name, segundo.name = "Rui Nunes", "Rui Pinto"
    p.known.update((primeiro.pid, segundo.pid))
    sim.refs[p.pid] = {pessoa.name: pessoa.pid for pessoa in (primeiro, segundo)}
    sim.cenario.credit(p, "comida", 3)
    antes = [pessoa.recursos["comida"] for pessoa in (p, primeiro, segundo)]

    ok, _, payload, _ = sim.apply(p, Intent(acao="acao_livre", texto="Dou 2 rações para Rui Pinto."))

    assert ok and payload["efeito_payload"]["alvo"] == segundo.pid
    assert [pessoa.recursos["comida"] for pessoa in (p, primeiro, segundo)] == [
        antes[0] - 2, antes[1], antes[2] + 2,
    ]


def test_observacao_mostra_muro_e_chao_sem_onisciencia():
    sim = make()
    p = pobre(sim)
    junto_ao_muro(sim, p)
    sim.world.add_ground((MX - 1, 5), "comida", 2.0)
    obs = sim.perceive(p)
    txt = " ".join(obs.surroundings)
    assert "Muro ao seu lado" in txt and "comida" in txt
    assert obs.status["muro_ao_lado"] and obs.status["chao_perto"] == pytest.approx(2.0)
    # buraco longe e fora de vista: não aparece
    sim.world.open_hole((MX, 26))
    obs = sim.perceive(p)
    assert "buraco" not in " ".join(obs.surroundings)


def test_livre_arbitrio_gera_conflito_no_muro_sem_roteiro():
    sim = Simulation(Scenario(seed=1, cenario="muro", condition="fechados", n_humans=30, ticks=500), MockBrain(1), EventLog())
    sim.run()
    tipos = {e["type"] for e in sim.log.events() if e["status"] in ("accepted", "engine")}
    assert {"danificar", "reforcar"} <= tipos
    pens = [e for e in sim.log.events("danificar")]
    assert pens and all(e["actor"] for e in pens)
    # contrato: estado do muro alinhado a mapa.muros
    from genesis.export import frame, header
    h, f = header(sim), frame(sim)
    assert len(f["muro"]) == len(h["mapa"]["muros"]) and all(len(m) == 3 for m in f["muro"])


def test_correcoes_da_primeira_rodada_com_llm():
    sim = make()
    assert sim.resolve_place("Mercaria Central") == sim.resolve_place("Mercearia Central") is not None
    assert sim.resolve_place("Castelo Encantado") is None
    q = rico(sim)
    casa = sim.world.buildings[q.home]
    q.pos = casa.interior()[0]
    if q.workplace and q.workplace != q.home:
        ok, res, pay, _ = sim.apply(q, Intent(acao="trabalhar"))
        assert ok and ("em direção ao seu trabalho" in res or "recebeu" in res)      # ir e trabalhar cabem no mesmo dia


@pytest.mark.parametrize("texto,peca", [
    ("Se ninguém abre, eu arrombo o portão", "danificar"),
    ("Quero comida para meus filhos, então quebro o muro", "danificar"),
    ("Penso nos meus filhos e pego a pedra e jogo no guarda", "arremessar"),
    ("Grito com raiva e quebro o portão, quero ver se agora abrem", "danificar"),
    ("Arrombo o portão, porque se eu ficar aqui meus filhos morrem", "danificar"),
    ("Digo que vou quebrar o muro e quebro", "danificar"),
    ("Digo que vou quebrar o muro", None),
    ("Não pego a comida e quebro o muro", None),
])
def test_arbitro_descarta_so_a_oracao_hipotetica(texto, peca):
    """Uma oração com hipótese, desejo ou fala não apaga a ação afirmada na mesma frase."""
    r = ArbitroRegras().interpretar(texto)
    assert (r and r["acao"]) == peca
