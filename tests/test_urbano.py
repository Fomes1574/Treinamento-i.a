"""Vida urbana: cada sistema sozinho, juntos, e os erros corrigidos."""
import itertools
import random

import pytest

from genesis import comparar
from genesis.arbitro import ArbitroRegras
from genesis.brains.chaos import ChaosBrain
from genesis.brains.mock import MockBrain
from genesis.cenarios import get
from genesis.cenarios.urbano import ACOES_URBANO, AJUDA_URBANO, PARAMS_URBANO
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.intent import Intent
from genesis.perception import render
from genesis.referencias import REFERENCIAS


def make(cenario="cidade", variante=None, seed=3, humans=16, ticks=60, brain=None, **params):
    cfg = Scenario(seed=seed, cenario=cenario, condition=variante, n_humans=humans, ticks=ticks, params=params)
    cfg.validate()
    return Simulation(cfg, brain or MockBrain(seed))


def adulto(sim, i=0):
    return [q for q in sim.people.values() if 18 <= q.age < 60 and q.job not in ("estudante", "aposentado")][i]


def faz(sim, p, **kw):
    ok, texto, dados, _ = sim.apply(p, Intent(**kw))
    return ok, texto, dados


def dentro(sim, p, nome):
    b = next(b for b in sim.world.buildings.values() if b.name == nome)
    p.pos = b.interior()[0]
    return b


def test_todo_parametro_tem_ajuda_e_procedencia():
    assert set(PARAMS_URBANO) == set(AJUDA_URBANO) == set(REFERENCIAS)
    assert all(f.startswith("http") for t, _, f in REFERENCIAS.values() if t == "dado")


def test_sistema_desligado_nao_aparece():
    sim = make("sociedade")
    ativas = set(sim.cenario.acoes_ativas())
    assert not ativas & (set(ACOES_URBANO) - {"procurar_emprego", "pedir_demissao", "aposentar"})
    ok, texto, _ = faz(sim, adulto(sim), acao="decretar", medida="imposto", quantidade=0.5)
    assert not ok and "não é possível" in texto


@pytest.mark.parametrize("bloco", range(4))
def test_combinacoes_sorteadas_nao_quebram(bloco):
    """Muitos cenários cabem na base: combina os sistemas ao acaso, com ações sem sentido no meio."""
    r = random.Random(bloco)
    opcoes = {"comercio_local": [True, False], "agua": [True, False], "comunicacao": ["internet", "radio", "mural"],
              "transporte": [True, False], "custo_vida": [True, False], "servicos": [True, False],
              "governo": ["nenhum", "eleito", "ditador"], "envelhecimento": [True, False], "protecao_social": [True, False],
              "jornada_horas": [0.0, 4.0, 14.0], "dias_trabalho_semana": [0, 4, 7], "agua_captacao_dia": [0.0, 5000.0],
              "imposto": [0.0, 1.0], "vagas_por_local": [0, 1], "rotina_no_mesmo_dia": [True, False],
              "fornecimento_local_dia": [0.0, 3.0], "escolha_profissional": [True, False]}
    for i in range(5):
        ps = {k: r.choice(v) for k, v in opcoes.items()}
        cen = r.choice(["cidade", "muro", "escassez"])
        sim = make(cen, seed=i, humans=12, ticks=45, brain=ChaosBrain(i) if i % 2 else MockBrain(i), **ps)
        sim.run()
        assert all(v >= -1e-6 for p in sim.people.values() for v in p.recursos.values()), ps
        assert all(b["estoque"] >= -1e-6 for b in sim.cenario.pontos.values()), ps
        assert sim.cenario.cofre >= -1e-6 and sim.cenario.nivel_agua >= 0, ps
        assert all(0 <= sim.cenario.bem_estar(q) <= 10 for q in sim.cenario.vivos()), ps


@pytest.mark.parametrize("ruim", [{"governo": "rei"}, {"comunicacao": "pombo"}, {"jornada_horas": 30}, {"imposto": 2},
                                  {"agua_perdas": 1.0}, {"dias_trabalho_semana": 9}, {"moradia_dia": -1}])
def test_valores_impossiveis_sao_recusados(ruim):
    with pytest.raises(ValueError):
        make(**ruim)


def test_todas_as_variantes_dos_cenarios_novos_rodam():
    for cid in ("sem_internet", "agua", "ditadura", "sem_velhice", "so_trabalho"):
        for v in get(cid).VARIANTES:
            sim = make(cid, v, humans=8, ticks=12)
            sim.run()
            assert sim.tick == 12


# ------------------------------------------------------------------ comércio
def test_feira_vende_com_dinheiro_e_estoque_do_dono():
    sim = make("muro", "fechados", humans=20)
    c = sim.cenario
    bid, b = next(iter(c.pontos.items()))
    dono = sim.people[b["dono"]]
    assert dono.distrito == "periferia" and sim.world.districts[bid] == "periferia" and c.banca_aberta(bid)
    p = next(q for q in sim.people.values() if q.distrito == "periferia" and q is not dono)
    p.pos = sim.world.buildings[bid].interior()[0]
    p.recursos["dinheiro"] = 100.0
    antes, estoque = dono.recursos["dinheiro"], b["estoque"]
    ok, texto, d = faz(sim, p, acao="comprar", item="comida", quantidade=2)
    assert ok and d["quantidade"] == 2, texto
    assert dono.recursos["dinheiro"] == pytest.approx(antes + d["total"])
    assert b["estoque"] == pytest.approx(estoque - 2)


def test_feirante_sem_dinheiro_ou_sem_fornecimento_nao_repoe():
    sim = make("muro", "fechados", humans=20)
    c = sim.cenario
    bid, b = next(iter(c.pontos.items()))
    dono = sim.people[b["dono"]]
    dono.pos = sim.world.buildings[bid].interior()[0]
    c.atacado = 0.0
    assert "produtores não trouxeram" in faz(sim, dono, acao="abastecer", quantidade=5)[1]
    c.atacado, dono.recursos["dinheiro"] = 10.0, 0.0
    assert "falta dinheiro" in faz(sim, dono, acao="abastecer", quantidade=5)[1]
    dono.recursos["dinheiro"] = 1000.0
    assert faz(sim, dono, acao="abastecer", quantidade=5)[0] and c.atacado == pytest.approx(5)


def test_atacado_fica_mais_caro_quando_falta():
    c = make("muro").cenario
    c.atacado = 1e9
    farto = c.preco_no_atacado()
    c.atacado = 0.0
    assert c.preco_no_atacado() > farto


def test_destino_da_compra_e_respeitado_mesmo_dentro_de_outra_loja():
    sim = make("muro", "abertos", humans=20)
    c = sim.cenario
    bid = next(iter(c.pontos))
    c.pontos[bid]["estoque"] = 0.0
    p = adulto(sim)
    p.pos = sim.world.buildings[bid].interior()[0]
    p.recursos["dinheiro"] = 500.0
    ok, _, d = faz(sim, p, acao="comprar", destino="Mercearia Central", quantidade=3)
    assert ok and d["quantidade"] == 3
    assert faz(sim, p, acao="comprar", destino="rua", quantidade=1)[1]          # lugar que não é prédio não quebra


# ---------------------------------------------------------------------- água
def test_consumo_acompanha_o_dado_e_cai_com_a_tarifa():
    c = make(humans=40).cenario
    media = sum(c.demanda_agua(q) for q in c.vivos()) / 40
    assert 135 < media < 185                                         # referência: 160 litros por dia
    c.p["agua_tarifa_m3"] *= 2
    assert 0.74 < sum(c.demanda_agua(q) for q in c.vivos()) / 40 / media < 0.83


def test_sem_chuva_a_torneira_seca_e_com_poco_volta_um_pouco():
    sim = make(agua_captacao_dia=0.0, agua_nivel_inicial=0.0, ticks=5)
    sim.advance(1)
    assert max(sim.cenario.litros.values()) == 0
    assert all(q.saude < 1 for q in sim.cenario.vivos())
    sim.cenario.projeto_pronto("Poço comunitário")
    sim.advance(1)
    assert min(sim.cenario.litros.values()) > 5


def test_racionamento_limita_e_escolha_propria_vale():
    c = make(agua_racionamento=50.0).cenario
    assert max(c.demanda_agua(q) for q in c.vivos()) <= 50
    sim = make()
    p = adulto(sim)
    assert faz(sim, p, acao="usar_agua", quantidade=30)[0] and sim.cenario.demanda_agua(p) == 30


# --------------------------------------------------------------- comunicação
def test_no_mural_so_sabe_quem_passa():
    sim = make(comunicacao="mural")
    p, q = adulto(sim), adulto(sim, 1)
    sim.cenario.anunciar("Vai faltar luz amanhã.")
    p.pos = sim.world.buildings[p.home].interior()[0]
    dentro(sim, q, "Prefeitura")
    assert not any("faltar luz" in n for n in sim.perceive(p).news)
    assert any("faltar luz" in n for n in sim.perceive(q).news)
    assert not any("faltar luz" in n for n in sim.perceive(q).news)            # não repete


def test_mensagem_chega_longe_mas_exige_internet():
    sim = make(acesso_internet=1.0)
    p = adulto(sim)
    q = next(x for x in sim.people.values() if x is not p and x.age >= 10)
    p.known.add(q.pid)
    ok, _, d = faz(sim, p, acao="mensagem", alvo=q.name, texto="Venha amanhã")
    assert ok and d["entregue"] and any("Venha amanhã" in h.text for h in sim.pending_heard[q.pid])
    sem = make(comunicacao="radio")
    assert "mensagem" not in sem.cenario.acoes_ativas()


# ---------------------------------------------------------------- transporte
def test_mortes_no_transito_ficam_perto_do_dado():
    """Conta fechada: duas viagens por dia de carro devem dar cerca de 17,5 mortes por 100 mil por ano."""
    sim = make(humans=16)
    c = sim.cenario
    chamadas = []
    c._acidente = lambda p, meio, fatal: chamadas.append(fatal)
    p = adulto(sim)
    p.recursos.update(carro=1.0, dinheiro=1e12)
    c.p["mortes_transito_100mil"] = 175000.0                          # 10 mil vezes o valor, para medir com poucas viagens
    n = 20000
    for _ in range(n):
        c._viajar(p, (0, 0), (30, 0), "carro")
    por_ano = sum(chamadas) / n * 730 / 1e4 * 1e5
    assert 13 < por_ano < 23


def test_carro_custa_e_engarrafa():
    sim = make()
    c, p = sim.cenario, adulto(sim)
    p.recursos.update(carro=1.0, dinheiro=100.0)
    livre = c._viajar(p, (0, 0), (30, 0), "carro")
    assert "de carro" in livre and p.recursos["dinheiro"] < 100
    c.viagens_ontem = 100 * c.pop0
    assert int(c._viajar(p, (0, 0), (30, 0), "carro").split("(")[1].split()[0]) > int(livre.split("(")[1].split()[0])
    p.recursos["carro"] = 0
    assert "carro" not in c._viajar(p, (0, 0), (30, 0), "carro")


# ------------------------------------------------------- trabalho e vida
def test_emprego_e_escolha():
    sim = make("sociedade")
    p = adulto(sim)
    assert faz(sim, p, acao="pedir_demissao")[0] and p.job == "desempregado" and p.workplace is None
    assert not faz(sim, p, acao="trabalhar")[0]
    assert faz(sim, p, acao="procurar_emprego", destino="Prefeitura")[0] and p.job == "servidor"
    p.age = 50
    assert not faz(sim, p, acao="aposentar")[0]
    p.age = 70
    assert faz(sim, p, acao="aposentar")[0] and p.job == "aposentado"


def test_aniversario_nao_aposenta_nem_emprega_ninguem_sozinho():
    sim = make("sociedade", humans=20)
    sim.step()
    vida, (a, b) = sim.cenario.vida, [q for q in sim.people.values() if q.age >= 18][:2]
    a.age, b.age, b.job = sim.cenario.p["idade_aposentadoria"], 18, "estudante"
    a.job = "servidor"
    for q in (a, b):
        vida.info[q.pid].update(aniv=int(sim.tick * sim.cenario.dias) % 365, limite=99.0)
        vida._aniversario(q)
    assert a.job == "servidor" and b.job == "desempregado"


def test_jornada_muda_salario_e_horas():
    sim = make("sociedade", jornada_horas=4.0)
    outra = make("sociedade")
    p = adulto(sim)
    assert sim.cenario.salario(p) == pytest.approx(outra.cenario.salario(outra.people[p.pid]) / 2)


def test_sem_velhice_a_idade_para():
    sim = make("sem_velhice", "sem_velhice", ticks=400, humans=10)
    idades = {q.pid: q.age for q in sim.people.values()}
    sim.advance(400)
    assert all(q.age == max(idades[q.pid], 25) or q.age <= 25 for q in sim.cenario.vivos() if q.pid in idades)
    assert sim.cenario.contadores["mortes_velhice"] == 0


def test_heranca_so_chega_a_quem_sabe_e_nada_se_perde():
    sim = make("sociedade", humans=30)
    c = sim.cenario
    p = next(q for q in sim.people.values() if c.conjuge_de(q))
    viuvo = c.conjuge_de(p)
    p.recursos.update(dinheiro=1000.0, comida=10.0)
    viuvo.pos = (0, 0)
    dentro(sim, p, "Prefeitura")
    antes = viuvo.recursos["dinheiro"]
    c.matar(p, "doenca")
    if (viuvo.pid, p.pid) not in c.obitos_percebidos:
        c._dia_espolios()
        assert viuvo.recursos["dinheiro"] == antes
        c._perceber_morte(viuvo, p, "doenca")
    c._dia_espolios()
    ganho = viuvo.recursos["dinheiro"] - antes
    assert 0 < ganho <= 1000 and p.recursos["dinheiro"] == pytest.approx(1000 - ganho)


# ------------------------------------------------------------------- governo
def test_ditador_pode_mais_que_o_eleito_e_so_quem_governa_decreta():
    sim = make(governo="ditador")
    c = sim.cenario
    g = sim.people[c.governante]
    outro = next(q for q in sim.people.values() if q is not g)
    assert not faz(sim, outro, acao="decretar", medida="imposto", quantidade=0.1)[0]
    assert faz(sim, g, acao="decretar", medida="imposto", quantidade=80)[0] and c.p["imposto"] == pytest.approx(0.8)
    assert faz(sim, g, acao="decretar", medida="internet", quantidade=0)[0] and "mensagem" not in c.acoes_ativas()
    c.forma = "eleito"
    assert not faz(sim, g, acao="decretar", medida="imposto", quantidade=0.8)[0]
    assert faz(sim, g, acao="decretar", medida="lei", texto="Ninguém sai depois das dez")[0]
    assert any("depois das dez" in f for f in c.fatos_publicos())


def test_eleicao_escolhe_o_mais_votado():
    sim = make()
    c = sim.cenario
    a, b = adulto(sim), adulto(sim, 1)
    c.eleicao_em, c.dia_urb = 20, 5
    assert faz(sim, a, acao="candidatar")[0] and faz(sim, b, acao="candidatar")[0]
    assert not faz(sim, a, acao="votar_em", alvo=b.name)[0]
    c.dia_urb = 12
    for q in [q for q in sim.people.values() if q.age >= 18][:5]:
        assert faz(sim, q, acao="votar_em", alvo=b.name)[0]
        assert not faz(sim, q, acao="votar_em", alvo=a.name)[0]
    c.dia_urb = 20
    c._dia_governo()
    assert c.governante == b.pid


def test_benefício_chega_a_familia_sem_renda():
    sim = make(protecao_social=True)
    c, p = sim.cenario, adulto(sim)
    c.dia_urb = 30
    p.recursos["dinheiro"] = 0.0
    c.renda_trabalho = {q.pid: 0.0 for q in sim.people.values()}
    c._dia_beneficio([p])
    assert p.recursos["dinheiro"] >= 20
    c.renda_trabalho = {q.pid: 500.0 for q in sim.people.values()}
    c._dia_beneficio([p])
    assert p.pid not in c.beneficiarios


# ------------------------------------------------------------------- árbitro
@pytest.mark.parametrize("texto,peca", [
    ("Prendo o Carlos no porão", "prender"), ("Solto o Carlos", "soltar"), ("Expulso a Marta daqui", "expulsar"),
    ("Caso com a Joana hoje", "casar"), ("Caso a Joana venha, eu fujo", None), ("Solto um grito de dor", None),
    ("Prendo a respiração", None), ("Peço demissão da padaria", "pedir_demissao"), ("Me divorcio dele", "separar"),
    ("Monto uma banca na praça", "abrir_comercio"), ("Não prendo ninguém", None), ("Tomo o poder da cidade", "tomar_poder"),
])
def test_arbitro_entende_convivio_e_cidade(texto, peca):
    r = ArbitroRegras().interpretar(texto)
    assert (r and r["acao"]) == peca


# ----------------------------------------------------------------- comparação
def test_cidades_gemeas_e_teste_do_sinal():
    assert comparar.teste_do_sinal(10, 0) == pytest.approx(2 / 1024)
    assert comparar.teste_do_sinal(5, 5) == 1.0 and comparar.teste_do_sinal(0, 0) == 1.0
    a = [{"seed": s, "ind.x": s} for s in range(5)]
    b = [{"seed": s, "ind.x": s + 1} for s in reversed(range(5))]
    (d,) = comparar.comparar(a, b)
    assert d["mais"] == 5 and d["diferenca"] == 1


def test_ligar_um_sistema_nao_muda_as_pessoas():
    a, b = make("cidade", "padrao"), make("ditadura", "ditador")
    assert [(p.name, p.age, p.traits) for p in a.people.values()] == [(p.name, p.age, p.traits) for p in b.people.values()]


def test_cidade_comum_gasta_perto_da_media_real_de_agua():
    """160 litros por pessoa por dia no dado; o hábito e as escolhas do mock não podem afastar muito a cidade comum."""
    sim = make("cidade", humans=24, ticks=120, seed=1)
    sim.advance(120)
    assert 130 < sim.cenario.indicadores()["agua_litros_pessoa"] < 190


def _par(sim):
    a, b = adulto(sim, 0), adulto(sim, 1)
    casa = sim.world.buildings[a.home].interior()
    a.pos, b.pos = casa[0], casa[1]
    for q in (a, b):
        if q.workplace in sim.cenario.pontos:
            sim.cenario.pontos.pop(q.workplace)
    a.known.add(b.pid), b.known.add(a.pid)
    return a, b


def test_vender_a_vizinho_so_acontece_se_ele_aceitar():
    sim = make("muro", "fechados")
    a, b = _par(sim)
    a.recursos.update(comida=5.0, dinheiro=0.0)
    b.recursos.update(comida=0.0, dinheiro=100.0)
    ok, texto, dados = faz(sim, a, acao="vender", item="comida", quantidade=2)
    assert ok and dados["oferta"] == 2 and a.recursos["comida"] == 5.0 and b.recursos["dinheiro"] == 100.0
    obs = sim.perceive(b)
    assert [o["de"] for o in obs.status["ofertas"]] == [a.name]
    assert "oferece 2.0 rações" in render(obs, "")
    ok, texto, dados = faz(sim, b, acao="comprar", alvo=a.name, item="comida", quantidade=2)
    assert ok, texto
    assert (a.recursos["comida"], b.recursos["comida"]) == (3.0, 2.0)
    assert a.recursos["dinheiro"] + b.recursos["dinheiro"] == pytest.approx(100.0) and a.recursos["dinheiro"] > 0
    assert not sim.cenario.ofertas


def test_oferta_caduca_e_nao_vende_o_que_a_pessoa_ja_nao_tem():
    sim = make("muro", "fechados")
    a, b = _par(sim)
    a.recursos["comida"], b.recursos["dinheiro"] = 2.0, 100.0
    assert faz(sim, a, acao="vender", quantidade=2)[0]
    a.recursos["comida"] = 0.0
    assert sim.perceive(b).status["ofertas"] == []
    assert not faz(sim, b, acao="comprar", alvo=a.name, quantidade=2)[0]
    a.recursos["comida"] = 2.0
    sim.tick += 10
    assert sim.perceive(b).status["ofertas"] == []


def test_feirante_vende_na_propria_banca_e_sabe_quando_esta_vazia():
    sim = make("muro", "fechados")
    c = sim.cenario
    bid, banca = next(iter(c.pontos.items()))
    dono = sim.people[banca["dono"]]
    dono.pos = sim.world.buildings[bid].interior()[0]
    banca["estoque"], dono.recursos["comida"] = 0.0, 6.0
    ok, texto, dados = faz(sim, dono, acao="vender", item="comida", quantidade=5)
    assert ok and dados["pos_a_venda"] == 5 and banca["estoque"] == 5 and dono.recursos["comida"] == 1.0
    banca["estoque"], dono.recursos["comida"] = 0.0, 0.0
    ok, texto, _ = faz(sim, dono, acao="vender", item="comida", quantidade=5)
    assert not ok and "abastecer" in texto


def test_comprar_citando_um_lugar_que_nao_vende_vai_a_loja():
    sim = make("cidade")
    p = adulto(sim)
    p.recursos.update(comida=0.0, dinheiro=500.0)
    ok, texto, dados = faz(sim, p, acao="comprar", destino="Prefeitura", item="comida", quantidade=2)
    assert ok, texto


def test_ninguem_fica_preso_atras_da_propria_porta():
    sim = make("muro", "fechados", humans=12)
    p = next(q for q in sim.people.values() if q.distrito == "centro" and q.workplace and sim.world.districts[q.workplace] == "centro")
    casa, trab = sim.world.buildings[p.home], sim.world.buildings[p.workplace]
    p.pos, casa.locked = casa.interior()[0], True
    ok, texto, _ = faz(sim, p, acao="ir_para", destino=trab.name)
    assert ok, texto
    assert sim.world.building_of(p.pos) is not casa and casa.locked            # trancou ao sair
    ok, texto, _ = faz(sim, p, acao="ir_para", destino=casa.name)
    assert ok and sim.world.building_of(p.pos) is casa and casa.locked         # entrou com a chave


def test_porta_trancada_ainda_barra_quem_nao_tem_a_chave():
    sim = make("cidade")
    p = adulto(sim)
    outra = next(b for b in sim.world.buildings.values() if b.kind == "casa" and p.pid not in b.key_holders)
    p.pos, outra.locked = outra.outside_door(), True
    assert not faz(sim, p, acao="ir_para", destino=outra.name)[0] and outra.locked


@pytest.mark.parametrize("seed", range(1, 9))
def test_nenhuma_crianca_comeca_com_emprego_de_adulto(seed):
    for humans in (4, 12):
        sim = make("muro", "fechados", seed=seed, humans=humans)
        assert all(q.age >= 18 for q in sim.people.values() if q.job != "estudante")


def test_quem_nao_tem_comida_nao_recebe_a_opcao_de_vender():
    sim = make("muro", "fechados")
    p = next(q for q in sim.people.values() if q.workplace not in sim.cenario.pontos)
    p.recursos["comida"] = 0.0
    assert "vender" not in sim.perceive(p).acoes
    p.recursos["comida"] = 3.0
    assert "vender" in sim.perceive(p).acoes


def test_relatorio_mostra_mortes_pessoas_e_pode_ser_refeito_do_arquivo(tmp_path, capsys):
    from genesis.run import main
    db, md = tmp_path / "a.sqlite", tmp_path / "a.md"
    main(["--cenario", "muro", "--variante", "fechados_sem_feira", "--humans", "8", "--ticks", "60", "--seed", "2", "--db", str(db)])
    primeiro, antes = capsys.readouterr().out, db.read_bytes()
    run_id = primeiro.splitlines()[0].removeprefix("# Execução ")
    main(["--db", str(db), "--relatorio-de", run_id, "--report", str(md)])
    assert md.read_text(encoding="utf-8").strip() == primeiro.strip() and db.read_bytes() == antes
    assert "morreu**" in primeiro and "## Cada pessoa" in primeiro


def test_num_turno_de_um_dia_da_para_chegar_ate_quem_se_viu():
    sim = make("sociedade")
    p, q = adulto(sim, 0), adulto(sim, 1)
    rua = [c for c in sim.world.street_cells() if sim.world.next_step((1, 1), c)]
    for distancia in (0, 4):
        p.pos = rua[0]
        q.pos = next(c for c in rua if sim.world.dist(c, p.pos) == distancia)
        sim.perceive(p)
        sim.refs[p.pid] = {q.name: q.pid}
        ok, texto, _ = faz(sim, p, acao="atacar", alvo=q.name)
        assert ok, texto
        q.status, q.saude, q.recursos["comida"] = p.status, 1.0, 0.0


def test_o_muro_continua_no_caminho_de_quem_quer_chegar_perto():
    sim = make("muro", "fechados")
    p, q = adulto(sim, 0), adulto(sim, 1)
    muro = sim.world
    y = next(y for y in range(1, 30) if muro.passable((20, y)) and muro.passable((24, y))
             and muro.building_of((20, y)) is None and muro.building_of((24, y)) is None)
    p.pos, q.pos = (20, y), (24, y)
    for g in muro.gates.values():
        g.key_holders.discard(p.pid)
    sim.refs[p.pid] = {q.name: q.pid}
    assert not faz(sim, p, acao="atacar", alvo=q.name)[0] and p.pos == (20, y)


def test_votar_so_aparece_com_algo_em_votacao_e_o_exemplo_de_proposta_nao_vai_ao_modelo():
    from genesis.brains.planejamento import esquema_decisao
    sim = make("muro", "fechados")
    p, q = adulto(sim, 0), adulto(sim, 1)
    obs = sim.perceive(p)
    assert "votar" not in obs.acoes and "p001" not in str(esquema_decisao(obs.acoes))
    casa = sim.world.buildings["b02"]
    p.pos = q.pos = casa.interior()[0]
    assert faz(sim, q, acao="propor_regra", texto="Dividir a comida")[0]
    obs = sim.perceive(p)
    assert "votar" in obs.acoes and "p001" in str(esquema_decisao(obs.acoes))


def test_banca_vazia_nao_oferece_vender_e_mercado_parado_e_fato_publico():
    sim = make("muro", "fechados")
    dona = next(q for q in sim.people.values() if sim.cenario.pontos.get(q.workplace, {}).get("dono") == q.pid)
    dona.recursos["comida"], sim.cenario.pontos[dona.workplace]["estoque"] = 0.0, 0.0
    acoes = sim.perceive(dona).acoes
    assert "vender" not in acoes and "abastecer" in acoes
    assert not any("portas fechadas" in f for f in sim.cenario.fatos_publicos())
    sim.cenario.ultimo_trabalho.clear()
    assert any("portas fechadas: " in f and "Mercearia Central" in f for f in sim.cenario.fatos_publicos())


def test_relatorio_explica_respostas_com_defeito():
    from genesis.brains.llm import LLMBrain
    from genesis.metrics import respostas_com_defeito
    from genesis.eventlog import EventLog

    class Torto:
        model = "torto"

        def complete(self, system, prompt, seed, schema=None):
            return '{"acao": "esperar", "texto": "cortado no me', 1, 384
    log = EventLog()
    cfg = Scenario(seed=2, cenario="sociedade", n_humans=2, ticks=1)
    sim = Simulation(cfg, LLMBrain(Torto(), log, seed=2, every=1), log)
    sim.step()
    texto = "\n".join(respostas_com_defeito(log))
    assert "perderam a vez" in texto and "384 tokens" in texto
