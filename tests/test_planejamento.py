"""Planos de um habitante com cliente simulado e o motor real."""
import json

import pytest

from genesis.brains.llm import LLMBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog


class Cliente:
    model = "teste-plano"

    def __init__(self, *respostas):
        self.respostas = iter(respostas)
        self.prompts = []

    def complete(self, system, prompt, seed, schema=None):
        self.prompts.append(prompt)
        resposta = next(self.respostas)
        if isinstance(resposta, Exception):
            raise resposta
        return json.dumps(resposta), None, None


def simulacao(cliente, log=None, cenario="surto", variante=None, **agenda):
    log = log if log is not None else EventLog()
    brain = LLMBrain(cliente, log, seed=2, every=1, **agenda)
    sim = Simulation(Scenario(seed=2, cenario=cenario, condition=variante,
                              n_humans=1, ticks=0, passos_por_turno=1), brain, log)
    pessoa, = sim.acting_humans()
    return sim, pessoa


def plano(acao, etapas, objetivo="Fazer uma volta", **campos):
    return {"acao": acao, "plano": {"objetivo": objetivo, "etapas": etapas}, **campos}


def decisoes(sim, pessoa):
    return [e for e in sim.log.events() if e["actor"] == pessoa.pid and "intencao" in e["payload"]]


def estados(sim):
    return [e["payload"]["estado"] for e in sim.log.events("plano")]


def test_plano_so_avanca_depois_da_chegada_e_reproduz_do_cache():
    cliente = Cliente()
    sim, p = simulacao(cliente, min_gap=1000)
    p.pos = (1, 1)
    predio = sim.world.buildings[p.home]
    cliente.respostas = iter((plano("ir_para", [{"acao": "esperar"}], destino=predio.name),))

    sim.step()
    assert not predio.contains(p.pos)
    assert estados(sim) == ["iniciado"]
    for _ in range(100):
        if predio.contains(p.pos):
            break
        sim.step()
    assert predio.contains(p.pos)
    assert [e["type"] for e in decisoes(sim, p)] == ["ir_para"] * sim.tick
    assert estados(sim) == ["iniciado", "avancou"]

    sim.step()
    ticks = sim.tick
    assert decisoes(sim, p)[-1]["type"] == "esperar"
    assert estados(sim) == ["iniciado", "avancou", "concluido"]
    assert len(cliente.prompts) == 1
    assert all(e["visible_to"] == [p.pid] for e in sim.log.events("plano"))

    sem_respostas = Cliente()
    repeticao, outro = simulacao(sem_respostas, log=sim.log, min_gap=1000)
    outro.pos = (1, 1)
    repeticao.run(ticks)
    assert not sem_respostas.prompts
    assert estados(repeticao) == ["iniciado", "avancou", "concluido"]
    assert outro.pos == p.pos


def test_recusa_fisica_pausa_e_o_modelo_pode_replanejar():
    cliente = Cliente(
        plano("mover", [{"acao": "mover", "direcao": "L"}], direcao="N"),
        plano("mover", [{"acao": "esperar"}], objetivo="Voltar para dentro do mapa", direcao="S"),
    )
    sim, p = simulacao(cliente, min_gap=3)
    p.pos = (1, 0)

    sim.run(5)

    atos = decisoes(sim, p)
    assert atos[0]["status"] == "rejected"
    assert [e["payload"]["origem"] for e in atos[1:3]] == ["plano_pausado"] * 2
    assert [e["type"] for e in atos] == ["mover", "esperar", "esperar", "mover", "esperar"]
    assert p.pos == (1, 1)
    assert estados(sim) == ["iniciado", "pausado", "substituido", "iniciado", "avancou", "concluido"]
    assert "Fazer uma volta" in cliente.prompts[1] and "Não dá para andar" in cliente.prompts[1]


def test_portao_fechado_pausa_mesmo_com_movimento_aceito():
    cliente = Cliente(plano("ir_para", [{"acao": "comprar"}], destino="Mercearia Central"))
    sim, p = simulacao(cliente, cenario="muro", variante="fechados", min_gap=1000)
    p.pos = (21, 4)
    sim.step()

    evento, = decisoes(sim, p)
    assert evento["status"] == "accepted" and evento["payload"]["bloqueado"]
    assert estados(sim) == ["iniciado", "pausado"]
    assert p.pos[0] < 22


def test_etapa_de_trabalho_so_avanca_quando_houver_trabalho():
    cliente = Cliente(plano("trabalhar", [{"acao": "esperar"}], objetivo="Trabalhar e descansar"))
    sim, p = simulacao(cliente, cenario="sociedade", min_gap=1000)
    padaria = next(b for b in sim.world.buildings.values() if b.name == "Padaria São Jorge")
    p.job, p.workplace, p.pos = "padeiro", padaria.bid, (1, 1)
    sim.cenario.credit(p, "comida", 100)

    sim.step()

    primeiro, = decisoes(sim, p)
    assert primeiro["payload"]["indo_para"] == padaria.bid
    assert estados(sim) == ["iniciado"]
    for _ in range(100):
        if estados(sim)[-1] == "concluido":
            break
        sim.step()
    assert estados(sim) == ["iniciado", "avancou", "concluido"]
    trabalho, descanso = decisoes(sim, p)[-2:]
    assert trabalho["type"] == "trabalhar" and trabalho["payload"]["salario"] > 0
    assert descanso["type"] == "esperar"


def test_falha_llm_preserva_etapa_e_retomada_e_decisao_explicita():
    cliente = Cliente(
        plano("esperar", [{"acao": "mover", "direcao": "L"}, {"acao": "mover", "direcao": "O"},
                         {"acao": "esperar"}]),
        ConnectionError("fora do ar"),
        {"acao": "mover", "direcao": "O", "plano": "retomar"},
    )
    sim, p = simulacao(cliente, min_gap=2)
    p.pos = (1, 1)
    sim.run(6)

    atos = decisoes(sim, p)
    # a falha pausa o plano; no turno seguinte o modelo é consultado de novo (sem rotina no lugar da pessoa)
    assert [e["type"] for e in atos[:5]] == ["esperar", "mover", "esperar", "mover", "esperar"]
    assert [e["payload"]["origem"] for e in atos[2:4]] == ["falha_transporte", "llm"]
    assert estados(sim) == ["iniciado", "avancou", "avancou", "pausado", "retomado", "avancou", "concluido"]
    assert p.pos == (1, 1)


def test_habitante_pode_abandonar_plano_e_preserva_o_limite_de_chamadas():
    cliente = Cliente(
        plano("mover", [{"acao": "mover", "direcao": "L"}], direcao="N"),
        {"acao": "esperar", "plano": "abandonar"},
    )
    sim, p = simulacao(cliente, min_gap=1, max_calls_per_day=1)
    p.pos = (1, 0)
    sim.run(3)

    assert len(cliente.prompts) == 1
    assert estados(sim) == ["iniciado", "pausado"]
    sim.tick = sim.ticks_per_day
    sim.step()
    assert estados(sim) == ["iniciado", "pausado", "abandonado"]
    assert len(cliente.prompts) == 2
    assert p.pos == (1, 0)


def test_imprevisto_pode_pausar_o_plano_sem_trocar_o_objetivo():
    cliente = Cliente(
        plano("esperar", [{"acao": "mover", "direcao": "L"}]),
        {"acao": "falar", "texto": "Está tudo bem aí?"},
        {"acao": "mover", "direcao": "L", "plano": "retomar"},
    )
    sim, p = simulacao(cliente, min_gap=20)
    p.pos = (1, 1)
    sim.step()
    sim.pending_witnessed[p.pid] = ["Você ouviu um barulho na rua."]
    sim.run(2)

    assert [e["type"] for e in decisoes(sim, p)] == ["esperar", "falar", "esperar"]
    assert estados(sim) == ["iniciado", "avancou", "pausado"]
    assert p.pos == (1, 1)

    sim.pending_witnessed[p.pid] = ["A rua voltou a ficar em silêncio."]
    sim.step()
    assert estados(sim) == ["iniciado", "avancou", "pausado", "retomado", "concluido"]
    assert p.pos == (2, 1)
    assert {e["payload"]["objetivo"] for e in sim.log.events("plano")} == {"Fazer uma volta"}


@pytest.mark.parametrize("etapa", [{"acao": "comprar"}, {"acao": "mover"}, {"acao": "ir_para"}])
def test_etapa_invalida_descarta_o_plano_e_mantem_a_acao_escolhida(etapa):
    cliente = Cliente(plano("mover", [etapa], direcao="L"))
    sim, p = simulacao(cliente)
    p.pos = (1, 1)

    sim.step()

    assert p.pos == (2, 1)                       # a pessoa fez o que escolheu
    unica, = decisoes(sim, p)
    assert unica["payload"]["origem"] == "llm"
    assert not sim.log.events("plano")           # mas nenhuma etapa inválida virou plano
    erro, = sim.log.db.execute("SELECT error FROM llm_calls").fetchone()
    assert erro.startswith("plano descartado")


def test_pensamento_comprido_nao_anula_a_decisao_e_plano_sem_acao_continua_invalido():
    sim, p = simulacao(Cliente({"acao": "mover", "direcao": "L", "pensamento": "x" * 900}))
    p.pos = (1, 1)
    sim.step()
    assert p.pos == (2, 1)
    sim, p = simulacao(Cliente({"plano": {"objetivo": "Sair", "etapas": []}}))
    sim.step()
    assert decisoes(sim, p)[0]["payload"]["origem"] == "falha_parse"


def test_plano_parado_nao_faz_a_pessoa_perder_dias_e_e_largado_se_ignorado():
    cliente = Cliente(
        plano("mover", [{"acao": "esperar"}], direcao="N"),
        {"acao": "esperar"}, {"acao": "esperar"}, {"acao": "esperar"},
    )
    sim, p = simulacao(cliente, cenario="sociedade", min_gap=2)
    p.pos = (1, 0)
    sim.run(4)
    origens = [e["payload"]["origem"] for e in decisoes(sim, p)]
    assert "plano_pausado" not in origens
    assert estados(sim)[:3] == ["iniciado", "pausado", "abandonado"]
