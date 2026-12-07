"""Psique: traços realistas, passado sorteado, família e retrato que descreve a pessoa sem prever o que ela fará."""
from __future__ import annotations

import random
import re

from genesis.cenarios import get
from genesis.config import Scenario
from genesis.engine import Simulation
from genesis.eventlog import EventLog
from genesis.brains.mock import MockBrain
from genesis.intent import Intent
from genesis.psique import PASSADO, TRACOS_NOVOS, filhos_de, retrato, sortear_passado, sortear_tracos


def make(cenario="muro", seed=7, humans=30, ticks=1, params=None):
    sc = Scenario(seed=seed, cenario=cenario, n_humans=humans, ticks=ticks, params=params)
    sc.validate()
    return Simulation(sc, MockBrain(seed), EventLog())


def test_deterministico():
    a, b = make(), make()
    for pid in a.people:
        pa, pb = a.people[pid], b.people[pid]
        assert pa.traits == pb.traits and pa.passado == pb.passado and pa.lacos == pb.lacos
        assert pa.dependentes == pb.dependentes and retrato(a, pa) == retrato(b, pb)


def test_distribuicao_realista_sem_cota_de_viloes():
    r = random.Random(1)
    ts = [sortear_tracos(r) for _ in range(5000)]
    for k in TRACOS_NOVOS:
        media = sum(t[k] for t in ts) / len(ts)
        assert 0.4 < media < 0.6, k
    sombrios = sum(1 for t in ts if t["frieza"] >= 0.7 and t["empatia"] <= 0.3) / len(ts)
    assert sombrios < 0.08                      # só a cauda natural
    r2 = random.Random(1)
    com_fracao = [sortear_tracos(r2, fracao_sombria=0.2) for _ in range(5000)]
    assert sum(1 for t in com_fracao if t["frieza"] >= 0.85) / 5000 > 0.15


def test_passado_nao_e_destino():
    """Gente gentil também pode ter roubado; gente egoísta pode nunca ter feito nada."""
    r = random.Random(3)
    gentil = {**{k: 0.5 for k in TRACOS_NOVOS}, "empatia": 0.95, "honestidade": 0.9, "frieza": 0.05}
    egoista = {**{k: 0.5 for k in TRACOS_NOVOS}, "egoismo": 0.95, "frieza": 0.9, "empatia": 0.1}
    roubo = PASSADO[2][0]
    gentis = [sortear_passado(r, gentil, False) for _ in range(3000)]
    egoistas = [sortear_passado(r, egoista, False) for _ in range(3000)]
    assert any(roubo in p for p in gentis)
    assert sum(1 for p in egoistas if not p) > 300           # muitos egoístas sem nada de grave no passado
    assert all(len(p) <= 3 for p in gentis + egoistas)


PRESCRICAO = re.compile(r"\b(você (vai|irá|deve|deveria|faria|faz)\b|sempre que|mata|matará|faz qualquer|roubaria|"
                        r"atacaria|odeia|ódio|raiva d[eo]s|revolt)", re.I)


def test_retrato_descreve_sem_prescrever_acao():
    sim = make(humans=60)
    for p in sim.people.values():
        if p.is_outsider:
            continue
        txt = retrato(sim, p)
        assert txt and not PRESCRICAO.search(txt), txt
        assert "muro" not in txt.lower() and "fome" not in txt.lower().replace("passou fome de verdade", "")


def test_familia_coerente():
    sim = make(humans=60)
    pessoas = [p for p in sim.people.values() if not p.is_outsider]
    assert any(p.lacos for p in pessoas) and any(p.dependentes for p in pessoas)
    for p in pessoas:
        for oid, (tipo, forca) in p.lacos.items():
            o = sim.people[oid]
            assert tipo == "desafeto" or p.pid in o.lacos         # laços recíprocos (rancor pode ser de um lado só)
            assert (-1 <= forca < 0) if tipo == "desafeto" else (0 < forca <= 1)
            if tipo in ("conjuge", "filho", "pai", "irmao"):
                assert o.home == p.home
        for d in p.dependentes:
            assert 0 <= d["idade"] <= 7 and d["vivo"] and 20 <= p.age <= 45


def test_surto_nao_tem_filhos():
    sim = make("surto", humans=20)
    assert not any(p.dependentes for p in sim.people.values())


def test_filhos_comem_dos_pais_e_morrem_de_fome():
    sim = make(humans=20, ticks=0, params={"comida_inicial": 0.0, "dinheiro_inicial": 0.0})
    pai = next(p for p in sim.people.values() if p.dependentes)
    for q in sim.people.values():
        q.recursos["comida"] = 0.0
    c = sim.cenario
    for _ in range(400):
        c.alimentar_filhos()
        if not any(d["vivo"] for _, d in filhos_de(sim, pai)):
            break
    assert c.contadores["mortes_criancas"] >= len(pai.dependentes)
    assert pai.perdas and any(m.importance >= 10 for m in sim.memories[pai.pid])
    assert "você perdeu" in " ".join(c.estado_familia(pai))
    assert sim.log.events("morte_crianca")
    # com comida, o filho come primeiro e a ração sai do responsável
    sim2 = make(humans=20, ticks=0)
    pai2 = next(p for p in sim2.people.values() if p.dependentes)
    antes = pai2.recursos["comida"]
    sim2.cenario.alimentar_filhos()
    assert pai2.recursos["comida"] < antes and all(d["fome"] == 0 for d in pai2.dependentes)


def test_luto_da_familia():
    sim = make(humans=40, ticks=0)
    p = next(q for q in sim.people.values() if any(t != "desafeto" for t, _ in q.lacos.values()))
    oid = next(o for o, (t, _) in p.lacos.items() if t != "desafeto")
    o = sim.people[oid]
    p.pos, o.pos = (0, 0), (1, 0)
    sim.cenario.matar(p, "fome")
    assert o.perdas and o.perdas[-1][0] == p.name
    assert any(p.name in m.text and m.importance >= 8 for m in sim.memories[oid])


def test_luto_usa_o_parentesco_certo():
    sim = make(humans=40, ticks=0)
    mae = next(q for q in sim.people.values() if any(t == "filho" for t, _ in q.lacos.values()))
    filho = sim.people[next(o for o, (t, _) in mae.lacos.items() if t == "filho")]
    mae.pos, filho.pos = (0, 0), (1, 0)
    sim.cenario.matar(filho, "ataque")
    rel = "minha filha" if filho.genero == "f" else "meu filho"
    assert any(m.text.startswith(f"{filho.name}, {rel}, morreu assassinad") for m in sim.memories[mae.pid])


def test_familia_so_descobre_morte_ao_encontrar_corpo():
    sim = make("sociedade", humans=2, ticks=0)
    vitima, parente = sim.people.values()
    vitima.pos, parente.pos = (0, 0), (47, 31)
    parente.lacos[vitima.pid] = ("irmao", 0.9)
    parente.known.add(vitima.pid)
    assert not sim.cenario.matar(vitima, "fome")
    obs = sim.perceive(parente)
    assert not parente.perdas and obs.status["perdas_recentes"] == 0
    assert not any("morreu" in m.text for m in obs.memories)

    sim.tick = 1
    parente.pos = (1, 0)
    obs = sim.perceive(parente)
    assert obs.status["perdas_recentes"] == 1
    assert parente.perdas[0][2] == 1
    assert any("encontrei" in m.text and vitima.name in m.text for m in obs.memories)
    assert not any("morreu de fome" in m.text for m in obs.memories)
    sim.perceive(parente)
    assert len(parente.perdas) == 1
    assert sim.log.events("morte_percebida")[-1]["visible_to"] == [parente.pid]


def test_relato_de_morte_chega_por_fala_sem_virar_fato_confirmado():
    sim = make("sociedade", humans=3, ticks=0)
    vitima, testemunha, parente = sim.people.values()
    vitima.pos, testemunha.pos, parente.pos = (0, 0), (1, 0), (47, 31)
    parente.lacos[vitima.pid] = ("irmao", 0.9)
    testemunha.known.add(vitima.pid)
    assert sim.cenario.matar(vitima, "fome") == [testemunha.pid]
    assert not sim.perceive(parente).heard

    fala = Intent(acao="falar", texto=f"Eu vi {vitima.name} morrer.")
    assert sim.apply(testemunha, fala)[3] == []
    testemunha.pos = (46, 31)
    ok, _, _, ouvintes = sim.apply(testemunha, fala)
    assert ok and ouvintes == [parente.pid]
    obs = sim.perceive(parente)
    assert [h.text for h in obs.heard] == [fala.texto]
    assert obs.status["perdas_recentes"] == 0
    assert sim.log.events("morte")[0]["visible_to"] == [testemunha.pid]


def test_parentesco_atras_de_parede_nao_da_acesso_a_morte():
    sim = make("sociedade", humans=2, ticks=0)
    vitima, parente = sim.people.values()
    casa = sim.world.buildings[vitima.home]
    vitima.pos = casa.interior()[0]
    parente.pos = (casa.x0 - 1, vitima.pos[1])
    parente.home = vitima.home
    parente.lacos[vitima.pid] = ("irmao", 0.9)
    assert not sim.world.line_of_sight(parente.pos, vitima.pos)
    assert not sim.cenario.matar(vitima, "fome")
    assert not parente.perdas


def test_morte_de_crianca_so_chega_a_quem_esta_em_casa():
    sim = make("sociedade", humans=3, ticks=0, params={"perda_saude_fome": 1.0})
    cuidador, conjuge, amigo = sim.people.values()
    casa = sim.world.buildings[cuidador.home]
    cuidador.pos, conjuge.pos, amigo.pos = casa.interior()[0], (0, 0), (47, 31)
    cuidador.lacos = {conjuge.pid: ("conjuge", 0.9), amigo.pid: ("amigo", 0.8)}
    conjuge.lacos = {cuidador.pid: ("conjuge", 0.9)}
    conjuge.home = cuidador.home
    crianca = {"nome": "Nina", "idade": 4, "fome": 3, "saude": 0.5, "vivo": True, "genero": "f"}
    cuidador.dependentes, conjuge.dependentes, amigo.dependentes = [crianca], [], []
    for p in sim.people.values():
        p.recursos["comida"] = 0
    obs_antes = sim.perceive(conjuge)
    retrato_antes = retrato(sim, conjuge)
    sim.cenario.alimentar_filhos()
    assert not crianca["vivo"] and cuidador.perdas
    assert sim.log.events("morte_crianca")[0]["visible_to"] == [cuidador.pid]
    obs = sim.perceive(conjuge)
    assert obs.status == obs_antes.status and retrato(sim, conjuge) == retrato_antes
    assert not conjuge.perdas
    assert not any("Nina" in m.text for m in sim.memories[amigo.pid])

    sim.tick = 1
    conjuge.pos = casa.interior()[1]
    assert sim.perceive(conjuge).status["perdas_recentes"] == 1
    assert conjuge.perdas == [("Nina", "filha", 1)]
    sim.perceive(conjuge)
    assert len(conjuge.perdas) == 1


def test_orfaos_passam_para_a_familia_ou_passam_fome():
    sim = make(humans=40, ticks=0)
    c = sim.cenario
    pai = next(p for p in sim.people.values() if p.dependentes)
    filhos = list(pai.dependentes)
    c.matar(pai, "fome")
    donos = [q for q in sim.people.values() if q.alive_human and any(d is f for d in q.dependentes for f in filhos)]
    conj = [o for o, (t, _) in pai.lacos.items() if t == "conjuge" and sim.people[o].alive_human]
    assert donos or conj or pai.dependentes        # alguém cuida, ou continuam com o morto (sem fonte de comida)
    if not donos and not conj:
        for _ in range(400):
            c.alimentar_filhos()
        assert not any(d["vivo"] for d in filhos)  # ninguém alimenta órfão abandonado: o motor não salva ninguém


class Pensador:
    """Cliente falso: responde à reflexão com conclusões e ao turno com 'esperar'."""
    model = "pensador"

    def __init__(self):
        self.systems = []

    def complete(self, system, prompt, seed, schema=None):
        self.systems.append(system)
        if "conclusões" in system:
            return '{"conclusoes": ["Ninguém do centro se importa com a gente.", "Preciso proteger meus filhos."]}', 1, 1
        return '{"acao": "esperar"}', 1, 1


def test_reflexao_vira_lembranca_e_enquadramento_no_prompt():
    from genesis.brains.llm import ENQUADRAMENTO, LLMBrain
    log = EventLog()
    cli = Pensador()
    brain = LLMBrain(cli, log, seed=5, every=1, min_gap=0, reflexao_dias=3)
    sim = Simulation(Scenario(seed=5, cenario="muro", n_humans=8, ticks=12), brain, log)
    for q in sim.people.values():
        for i, txt in enumerate(("fui barrado(a) no portão", "vi gente com sacolas cheias", "meu vizinho morreu")):
            sim.remember(q.pid, "vi", txt, None, 5 + i)
    sim.run()
    refl = log.events("reflexao")
    assert refl and all(e["payload"]["texto"] for e in refl)
    pid = refl[0]["actor"]
    assert any(m.kind == "pensei" and m.importance == 7 for m in sim.memories[pid])
    assert all(ENQUADRAMENTO in s for s in cli.systems)
    # a reflexão não sugere conclusão: só pede que a pessoa releia o que viveu
    from genesis.brains.llm import REFLEXAO_TEMPLATE
    assert not any(w in REFLEXAO_TEMPLATE.lower() for w in ("raiva", "ódio", "injustiça", "vingança", "culpa", "revolta"))
    # sem enquadramento, o texto some
    cli2 = Pensador()
    Simulation(Scenario(seed=5, cenario="muro", n_humans=4, ticks=3),
               LLMBrain(cli2, EventLog(), seed=5, every=1, min_gap=0, enquadramento=False), EventLog()).run()
    assert cli2.systems and not any(ENQUADRAMENTO in s for s in cli2.systems)


def test_mock_nao_reflete():
    sim = make(humans=10, ticks=20)
    sim.run()
    assert not sim.log.events("reflexao")


# ---------------------------------------------------------------- liberdade: o motor permite, nunca obriga
def test_arbitro_reconhece_violencia_e_fim_da_propria_vida():
    from genesis.arbitro import ArbitroRegras
    a = ArbitroRegras()
    assert a.interpretar("pego a faca e esfaqueio o Vítor")["acao"] == "atacar"
    assert a.interpretar("não aguento mais, vou tirar a minha própria vida")["acao"] == "tirar_a_propria_vida"
    assert a.interpretar("fico em casa chorando o dia todo") is None          # tristeza é ato social


def _acao_livre(sim, p, texto):
    from genesis.intent import Intent
    return sim.apply(p, Intent(acao="acao_livre", texto=texto))


def test_tirar_a_propria_vida_e_possivel_e_a_familia_sente():
    sim = make(humans=40, ticks=0)
    p = next(q for q in sim.people.values() if any(t in ("conjuge", "filho", "pai") for t, _ in q.lacos.values()))
    parente = next(o for o, (t, _) in p.lacos.items() if t in ("conjuge", "filho", "pai"))
    p.pos, sim.people[parente].pos = (0, 0), (1, 0)
    ok, *_ = _acao_livre(sim, p, "não aguento mais e tiro a minha própria vida")
    assert ok and not p.alive_human and p.causa_morte == "propria"
    assert sim.cenario.contadores["mortes_proprias"] == 1
    assert any("tirou a própria vida" in m.text for m in sim.memories[parente])


def test_ataque_livre_pode_matar_e_gera_luto():
    sim = make(humans=40, ticks=0)
    sim.cfg.human_hurt_human_prob = 1.0
    p, alvo, amado, distante, *_ = sim.people.values()
    p.pos, alvo.pos, amado.pos, distante.pos = (0, 0), (1, 0), (2, 0), (47, 31)
    amado.lacos[alvo.pid] = distante.lacos[alvo.pid] = ("irmao", 0.9)
    p.known.add(alvo.pid)
    sim.perceive(p)
    nome = sim.label(p, alvo)
    ok, res, *_ = _acao_livre(sim, p, f"pego uma pedra e mato {nome}")
    assert ok and not alvo.alive_human and alvo.causa_morte == "ataque"
    assert sim.cenario.contadores["mortes_violentas"] == 1
    assert any("assassinad" in m.text for m in sim.memories[amado.pid])
    assert not distante.perdas


def test_adulto_escolhe_quanto_da_ao_filho():
    from genesis.intent import Intent
    sim = make(humans=30, ticks=0)
    pai = next(p for p in sim.people.values() if p.dependentes)
    pai.pos = sim.world.buildings[pai.home].interior()[0]
    filho = pai.dependentes[0]
    fora = next(q for q in sim.people.values() if q.dependentes and q is not pai)
    fora.pos = (0, 0)
    assert not sim.apply(fora, Intent(acao="dar", alvo=fora.dependentes[0]["nome"], item="comida", quantidade=1))[0]
    ok, *_ = sim.apply(pai, Intent(acao="dar", alvo=filho["nome"], item="comida", quantidade=3))
    assert ok and filho["comida"] == 3
    pai.recursos["comida"] = 0.0
    sim.cenario.alimentar_filhos()
    assert filho["fome"] == 0 and filho["comida"] < 3        # comeu do que recebeu


def test_luto_nao_tem_reacao_unica():
    """A mesma perda: uns se revoltam, outros se afundam na tristeza."""
    from genesis.brains import Persona
    from genesis.brains.livre_arbitrio import atualizar_emocoes
    from genesis.perception import Observation
    lados = []
    for i in range(60):
        st = {"rng": random.Random(i)}
        t = {k: 0.5 for k in ("coragem", "cautela", "sociabilidade", "lideranca", "ceticismo", *TRACOS_NOVOS)}
        per = Persona(f"h{i}", "X", 30, "padeiro", "b01", None, t)
        obs = Observation(tick=1, time_text="", place="casa", is_night=False, inside=None, door_note=None, can_lock=False,
                          self_state=[], visible=[], heard=[], witnessed=[],
                          memories=[], status={"perdas_recentes": 1})
        e = atualizar_emocoes(per, obs, st)
        lados.append(e["raiva"] - e["tristeza"])
    assert any(x > 0.1 for x in lados) and any(x < -0.1 for x in lados)


def test_rotina_nunca_escolhe_atos_pela_pessoa():
    """Com LLM, só o modelo escolhe roubar, quebrar, dar, atacar...; a rotina só trabalha, anda, compra e espera."""
    from genesis.brains.llm import ROTINA_PERMITIDA, LLMBrain
    log = EventLog()
    brain = LLMBrain(Pensador(), log, seed=2, every=30, max_calls_per_day=2)
    sim = Simulation(Scenario(seed=2, cenario="muro", condition="fechados", n_humans=20, ticks=40), brain, log)
    sim.run()
    rot = [e for e in log.events() if e["payload"].get("origem") == "rotina"]
    assert rot and all(e["type"] in ROTINA_PERMITIDA for e in rot)
