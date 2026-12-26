"""Ciclo de vida, nascimentos, relações que mudam, notícias e justiça feita por pessoas."""
from __future__ import annotations

from genesis import relacoes
from genesis.brains.mock import MockBrain
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.intent import Intent


def make(cenario="sociedade", seed=7, humans=30, ticks=1, params=None):
    sc = Scenario(seed=seed, cenario=cenario, n_humans=humans, ticks=ticks, params=params)
    sc.validate()
    return Simulation(sc, MockBrain(seed), EventLog())


def hoje(sim) -> int:
    return int(sim.tick * sim.cenario.dias) % 365


def mesma_casa(sim, *ps):
    casa = sim.world.buildings[ps[0].home]
    for i, p in enumerate(ps):
        p.home = casa.bid
        casa.key_holders.add(p.pid)
        p.pos = casa.interior()[i % len(casa.interior())]
    return casa


# ------------------------------------------------------------------ ciclo de vida
def test_deterministico_com_vida():
    a, b = make(humans=25), make(humans=25)
    a.advance(200)
    b.advance(200)
    assert a.cenario.indicadores() == b.cenario.indicadores()
    assert a.cenario.vida.info == b.cenario.vida.info


def test_idades_coerentes_com_a_ocupacao_e_teto():
    sim = make(humans=50)
    sim.step()
    teto = sim.cenario.p["teto_idade"]
    for p in sim.people.values():
        if p.job not in ("estudante", "aposentado"):
            assert 18 <= p.age <= 70
        if p.job == "aposentado":
            assert p.age >= 60
        assert p.age < sim.cenario.vida.info[p.pid]["limite"] <= teto


def test_limite_de_idade_e_aleatorio_e_respeita_o_teto():
    sim = make(humans=50, params={"teto_idade": 90.0})
    sim.step()
    limites = [v["limite"] for v in sim.cenario.vida.info.values()]
    assert max(limites) <= 90.0
    assert len(set(limites)) > 40                     # cada um tem o seu


def test_morre_de_velhice_ao_chegar_no_limite():
    sim = make(humans=10)
    sim.step()
    p = next(q for q in sim.people.values() if q.alive_human)
    sim.cenario.vida.info[p.pid]["limite"] = p.age + 0.001
    sim.cenario.vida.info[p.pid]["aniv"] = (hoje(sim) - 10) % 365
    sim.step()
    assert not p.alive_human and p.causa_morte == "velhice"


def test_aposenta_e_comeca_a_trabalhar_no_aniversario_quando_e_automatico():
    sim = make(humans=20, params={"escolha_profissional": False})
    sim.step()
    vida = sim.cenario.vida
    trab = next(q for q in sim.people.values() if q.workplace and q.job != "estudante")
    est = next((q for q in sim.people.values() if q.job == "estudante"), None)
    trab.age = sim.cenario.p["idade_aposentadoria"] - 1
    vida.info[trab.pid].update(aniv=hoje(sim), limite=99.0)
    if est is None:
        est = next(q for q in sim.people.values() if q is not trab)
        est.job = "estudante"
    est.age = 17
    vida.info[est.pid].update(aniv=hoje(sim), limite=99.0)
    local = trab.workplace
    sim.step()
    assert trab.job == "aposentado" and trab.workplace is None
    assert trab.pid not in sim.world.buildings[local].key_holders
    assert est.job not in ("estudante", "aposentado") and est.workplace
    assert est.pid in sim.world.buildings[est.workplace].key_holders


def test_crianca_cresce_e_vira_habitante():
    sim = make(humans=20)
    sim.step()
    pai = next(q for q in sim.people.values() if q.dependentes)
    d = pai.dependentes[0]
    d["idade"] = sim.cenario.p["idade_autonomia"] - 1
    d["aniv"] = hoje(sim)
    antes = len(sim.people)
    sim.step()
    assert len(sim.people) == antes + 1
    novo = next(q for q in sim.people.values() if q.name.startswith(d["nome"] + " "))
    assert d not in pai.dependentes
    assert novo.lacos[pai.pid][0] == "pai" and pai.lacos[novo.pid][0] == "filho"
    assert novo.job == "estudante" and novo.home == pai.home and novo.genero == d["genero"]
    sim.step()                                          # anda e decide como qualquer um
    assert any(e["actor"] == novo.pid for e in sim.log.events() if e["status"] != "engine")


# ------------------------------------------------------------------- nascimentos
def casal(sim, idade_mulher=30):
    vivos = sorted(sim.people.values(), key=lambda q: q.pid)
    f = next(q for q in vivos if q.genero == "f")
    m = next(q for q in vivos if q.genero == "m")
    for q in (f, m):
        for o in list(q.lacos):
            if q.lacos[o][0] == "conjuge":
                del q.lacos[o]
                sim.people[o].lacos.pop(q.pid, None)
        q.dependentes = []
    f.age, m.age = idade_mulher, idade_mulher + 2
    f.lacos[m.pid] = ("conjuge", 0.9)
    m.lacos[f.pid] = ("conjuge", 0.9)
    mesma_casa(sim, f, m)
    return f, m


def test_casal_que_quer_filhos_engravida_e_o_bebe_nasce():
    sim = make(humans=10, params={"concepcao_mes": 1.0, "gestacao_dias": 3})
    sim.step()
    f, m = casal(sim)
    vida = sim.cenario.vida
    vida.desejo[f.pid] = vida.desejo[m.pid] = 3
    for _ in range(40):
        sim.step()
        if f.dependentes:
            break
    assert f.dependentes and f.dependentes[-1]["idade"] == 0
    assert any(e["type"] == "nascimento" for e in sim.log.events())
    assert any("nasceu" in mem.text for mem in sim.memories[m.pid])


def test_sem_filhos_quando_um_dos_dois_nao_quer():
    sim = make(humans=10, params={"concepcao_mes": 1.0})
    sim.step()
    f, m = casal(sim)
    vida = sim.cenario.vida
    vida.desejo[f.pid] = 4
    ok, res, *_ = sim.apply(m, Intent(acao="planejar_filhos", quantidade=0))
    assert ok and vida.desejo[m.pid] == 0
    sim.advance(60)
    assert f.pid not in vida.gravidez and not f.dependentes


def test_casal_idoso_ou_do_mesmo_sexo_nao_tem_filhos():
    sim = make(humans=10, params={"concepcao_mes": 1.0})
    sim.step()
    f, m = casal(sim, idade_mulher=80)
    vida = sim.cenario.vida
    vida.desejo[f.pid] = vida.desejo[m.pid] = 5
    sim.advance(60)
    assert f.pid not in vida.gravidez
    f.age = 30
    m.genero = "f"
    sim.advance(60)
    assert f.pid not in vida.gravidez and m.pid not in vida.gravidez


def test_numero_de_filhos_tem_teto_e_vem_do_plano():
    sim = make(humans=10, params={"concepcao_mes": 1.0, "gestacao_dias": 2, "intervalo_parto_dias": 1,
                                  "max_filhos": 3})
    sim.step()
    f, m = casal(sim)
    vida = sim.cenario.vida
    for q in (f, m):
        sim.apply(q, Intent(acao="planejar_filhos", quantidade=20))
    assert vida.desejo[f.pid] == 3
    sim.advance(200)
    assert len([d for d in f.dependentes if d["vivo"]]) <= 3


# -------------------------------------------------------------- relações e notícias
def test_relacoes_mudam_com_o_que_acontece():
    sim = make(humans=4)
    a, b = list(sim.people.values())[:2]
    for q in (a, b):
        q.lacos.pop((b if q is a else a).pid, None)
    for _ in range(2):
        relacoes.mudar(sim.cenario, a, b, 0.25, "me ajudou")
    assert a.lacos[b.pid][0] == "amigo"
    relacoes.mudar(sim.cenario, a, b, -0.4, "me roubou")
    assert b.pid not in a.lacos                            # amizade acabou
    relacoes.mudar(sim.cenario, a, b, -0.4, "me roubou")
    assert a.lacos[b.pid][0] == "desafeto"                 # virou inimigo
    for _ in range(4):
        relacoes.mudar(sim.cenario, a, b, 0.25, "salvou meu filho")
    assert a.lacos[b.pid][0] == "amigo"                    # inimigo pode virar amigo
    assert b.pid not in b.lacos                            # unilateral


def test_familia_pode_romper_e_fazer_as_pazes_sem_deixar_de_ser_familia():
    sim = make(humans=4)
    a, b = list(sim.people.values())[:2]
    a.lacos[b.pid] = ("irmao", 0.6)
    relacoes.mudar(sim.cenario, a, b, -1.0, "me traiu")
    assert a.lacos[b.pid][0] == "irmao" and a.lacos[b.pid][1] < -0.3
    from genesis.psique import retrato
    assert "romperam" in retrato(sim, a)
    relacoes.mudar(sim.cenario, a, b, 0.8)
    assert a.lacos[b.pid][1] > 0
    assert any("fiz as pazes" in m.text for m in sim.memories[a.pid])


def test_noticia_corre_pela_fala_de_quem_viu():
    sim = make(humans=4, ticks=0)
    ladrao, vitima, testemunha, ouvinte = sim.people.values()
    for q in (ladrao, vitima, testemunha, ouvinte):
        q.lacos.clear()
    ladrao.pos, vitima.pos, testemunha.pos, ouvinte.pos = (0, 0), (1, 0), (2, 0), (46, 31)
    vitima.recursos["comida"] = 10
    sim.cenario.p["roubo_sucesso"] = 1.0
    sim.perceive(ladrao)
    ok, *_ = sim.apply(ladrao, Intent(acao="roubar", alvo=sim.label(ladrao, vitima), item="comida", quantidade=5))
    assert ok
    cen = sim.cenario
    fato = cen.fatos[-1]
    assert fato["tipo"] == "roubo" and testemunha.pid in cen.sabe
    assert ouvinte.pid not in cen.sabe
    testemunha.pos = (45, 31)
    nome = sim.label(testemunha, ladrao)
    sim.apply(testemunha, Intent(acao="falar", texto=f"Vi {nome} roubar comida hoje."))
    assert fato["id"] in cen.sabe[ouvinte.pid]
    assert any("contou" in m.text for m in sim.memories[ouvinte.pid])
    assert relacoes.afeto(cen, ouvinte, ladrao) < 0             # e muda o que pensa do ladrão
    antes = dict(cen.sabe[ouvinte.pid])
    sim.apply(testemunha, Intent(acao="falar", texto="Bom dia, como vai?"))
    assert cen.sabe[ouvinte.pid] == antes                       # quem cala não conta


def test_ataque_pode_errar_ferir_ou_matar():
    sim = make(humans=2, ticks=0)
    a, b = sim.people.values()
    a.pos, b.pos = (0, 0), (1, 0)
    sim.cfg.human_hurt_human_prob = 0.0
    sim.cenario.p["ferir_prob"] = 1.0
    sim.perceive(a)
    antes = relacoes.afeto(sim.cenario, b, a)
    ok, res, payload, _ = sim.apply(a, Intent(acao="atacar", alvo=sim.label(a, b)))
    assert ok and payload["resultado"] == "feriu" and b.alive_human and b.wounded and b.saude < 1
    assert sim.cenario.descrever(b).startswith(("ferido", "machucado"))
    assert relacoes.afeto(sim.cenario, b, a) <= antes - 0.69
    sim.cenario.p["ferir_prob"] = 0.0
    ok, res, payload, _ = sim.apply(a, Intent(acao="atacar", alvo=sim.label(a, b)))
    assert payload["resultado"] == "errou" and b.alive_human


# ----------------------------------------------------------------------- justiça
def grupo(sim, n=4):
    gente = sorted(sim.people.values(), key=lambda q: q.pid)[:n]
    for q in gente:
        q.lacos.clear()
    casa = mesma_casa(sim, *gente)
    for q in gente:
        sim.perceive(q)
    return gente, casa


def test_prender_depende_de_quem_esta_em_volta_e_preso_nao_sai():
    sim = make(humans=6, ticks=0)
    (chefe, alvo, a1, a2), casa = grupo(sim)
    cen = sim.cenario
    forte = cen._forca(chefe, alvo)[0]
    for q in (a1, a2):
        q.lacos[alvo.pid] = ("irmao", 0.9)                   # a família do alvo está ali
    fraco = cen._forca(chefe, alvo)[0]
    assert fraco < forte
    for q in (a1, a2):
        q.lacos.clear()
    cen.rng_social.random = lambda: 0.0
    ok, res, payload, _ = sim.apply(chefe, Intent(acao="prender", alvo=sim.label(chefe, alvo), quantidade=2))
    assert ok and payload["sucesso"] and alvo.pid in cen.presos
    cen.rng_social.random = lambda: 0.99                      # vigiado: não consegue fugir
    ok, res, *_ = sim.apply(alvo, Intent(acao="ir_para", destino="rua"))
    assert not ok and "preso" in res
    ok, res, *_ = sim.apply(alvo, Intent(acao="trabalhar"))
    assert not ok
    sim.tick += 5
    cen.soltar_vencidos()
    assert alvo.pid not in cen.presos


def test_preso_sem_vigia_pode_fugir_e_alguem_pode_soltar():
    sim = make(humans=6, ticks=0)
    (chefe, alvo, amigo, outro), casa = grupo(sim)
    cen = sim.cenario
    cen.presos[alvo.pid] = {"onde": casa.bid, "ate": 999, "por": chefe.pid}
    amigo.lacos[alvo.pid] = ("amigo", 0.8)
    cen.rng_social.random = lambda: 0.0
    ok, res, payload, _ = sim.apply(amigo, Intent(acao="soltar", alvo=sim.label(amigo, alvo)))
    assert ok and alvo.pid not in cen.presos
    cen.presos[alvo.pid] = {"onde": casa.bid, "ate": 999, "por": chefe.pid}
    for q in (chefe, amigo, outro):
        q.pos = (0, 0)                                        # ninguém vigiando
    ok, res, payload, _ = sim.apply(alvo, Intent(acao="ir_para", destino="rua"))
    assert ok and payload.get("fugiu") and alvo.pid not in cen.presos


def test_confiscar_expulsar_e_punir_sao_atos_com_consequencia():
    sim = make(humans=6, ticks=0)
    (dono, alvo, x, y), casa = grupo(sim)
    cen = sim.cenario
    cen.rng_social.random = lambda: 0.0
    alvo.recursos["comida"] = 8.0
    total = dono.recursos["comida"] + alvo.recursos["comida"]
    ok, res, payload, _ = sim.apply(dono, Intent(acao="confiscar", alvo=sim.label(dono, alvo), item="comida", quantidade=5))
    assert ok and payload["sucesso"] and alvo.recursos["comida"] == 3.0
    assert dono.recursos["comida"] + alvo.recursos["comida"] == total
    saude = alvo.saude
    ok, res, payload, _ = sim.apply(dono, Intent(acao="punir", alvo=sim.label(dono, alvo), texto="chicotadas"))
    assert ok and alvo.saude < saude
    ok, res, payload, _ = sim.apply(dono, Intent(acao="expulsar", alvo=sim.label(dono, alvo)))
    assert ok and not casa.contains(alvo.pos) and alvo.pid not in casa.key_holders
    ok, res, *_ = sim.apply(alvo, Intent(acao="ir_para", destino=casa.name))
    assert not ok and "expulso" in res
    assert relacoes.afeto(cen, alvo, dono) <= -0.3
    assert any(f["tipo"] == "expulsao" for f in cen.fatos)


def test_justica_pode_falhar():
    sim = make(humans=6, ticks=0)
    (chefe, alvo, *_), casa = grupo(sim)
    sim.cenario.rng_social.random = lambda: 0.999
    ok, res, payload, _ = sim.apply(chefe, Intent(acao="prender", alvo=sim.label(chefe, alvo)))
    assert ok and not payload["sucesso"] and alvo.pid not in sim.cenario.presos


# ------------------------------------------------------------------ casamento
def test_casar_precisa_dos_dois_e_separar_e_de_um():
    sim = make(humans=6, ticks=0)
    (a, b, *_), casa = grupo(sim)
    a.age = b.age = 30
    ok, res, payload, _ = sim.apply(a, Intent(acao="casar", alvo=sim.label(a, b)))
    assert ok and payload.get("pedido") and sim.cenario.conjuge_de(a) is None
    assert any("casamento" in s for s in sim.cenario.estado_proprio(b))
    ok, res, payload, _ = sim.apply(b, Intent(acao="casar", alvo=sim.label(b, a)))
    assert ok and payload.get("casou")
    assert a.lacos[b.pid][0] == b.lacos[a.pid][0] == "conjuge"
    ok, res, *_ = sim.apply(b, Intent(acao="separar"))
    assert ok and a.lacos[b.pid][0] == b.lacos[a.pid][0] == "ex_conjuge"
    assert b.home != a.home                               # quem se separa sai de casa
    sim.perceive(a)
    b.pos = a.pos
    sim.perceive(a)
    sim.perceive(b)
    sim.apply(a, Intent(acao="casar", alvo=sim.label(a, b)))
    ok, res, payload, _ = sim.apply(b, Intent(acao="casar", alvo=sim.label(b, a)))
    assert payload.get("casou")                           # e podem voltar


# -------------------------------------------------------------- liberdade do mock
def test_quem_ve_um_crime_reage_de_jeitos_diferentes():
    """Calar, contar, gritar, prender: nada é obrigatório; numa cidade inteira aparecem reações variadas."""
    sim = make(humans=40, seed=1)
    sim.advance(1000)
    ev = sim.log.events()
    tipos = {e["type"] for e in ev if e["status"] == "accepted"}
    contaram = [e for e in ev if e["type"] == "falar" and "Você soube?" in e["payload"]["intencao"].get("texto", "")]
    assert contaram
    assert tipos & {"prender", "confiscar", "punir", "gritar", "atacar"}
    testemunhas = {pid for f in sim.cenario.fatos for pid, fonte in sim.cenario.sabe.items() if f["id"] in fonte}
    quem_contou = {e["actor"] for e in contaram}
    assert testemunhas - quem_contou                      # muita gente viu e não contou a ninguém


def test_comida_se_conserva_com_nascimentos_e_justica():
    sim = make(humans=30, seed=3)
    cen = sim.cenario
    b0 = cen.balanco_comida()
    ini = b0["pessoas"] + b0["mercados"] + b0["reserva"] + b0["chao"] + b0["esconderijos"] + b0["filhos"]
    sim.advance(400)
    b = cen.balanco_comida()
    total = b["pessoas"] + b["mercados"] + b["reserva"] + b["chao"] + b["esconderijos"] + b["filhos"]
    assert abs(total - (ini + b["comida_entrada"] - b["comida_consumida"] - b.get("comida_perdida", 0.0))) < 0.05


def test_status_nao_revela_morte_que_a_pessoa_nao_viu():
    sim = make(humans=6, ticks=0)
    vivos = sorted(sim.people.values(), key=lambda q: q.pid)
    a, b = vivos[0], vivos[1]
    for q in (a, b):
        q.lacos.clear()
    a.lacos[b.pid] = ("conjuge", 0.9)
    b.lacos[a.pid] = ("conjuge", 0.9)
    a.pos, b.pos = (0, 0), (47, 31)
    antes = sim.perceive(a).status
    sim.cenario.matar(b, "doenca")
    depois = sim.perceive(a).status
    assert depois["casado"] and depois["filhos_total"] == antes["filhos_total"]
    assert not a.perdas
