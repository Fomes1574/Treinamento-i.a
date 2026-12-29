"""Cenários de sociedade em tempo longo (turno padrão = 1 dia; 10 anos = 3650 turnos).

Sistemas genéricos que qualquer universo de sociedade usa:
  - economia: comida (1 ração = 1 dia), dinheiro, salários, mercados que só funcionam com gente
    trabalhando neles, preços que sobem com a inflação e com a falta de estoque;
  - necessidades: cada pessoa come sozinha o que tem; sem comida a saúde cai e a pessoa pode morrer;
  - notícias: anúncios programados e relatórios anuais com números VERDADEIROS do mundo;
  - projetos coletivos: qualquer um começa um projeto com o nome que quiser e outros ajudam;
  - ação livre: expressões são observáveis; as tentativas físicas passam pela resolução do motor;
  - eventos programados: mudar um parâmetro num turno (ex.: inflação dispara no ano 3).

Os cenários derivados mudam só regras físicas e o que é de conhecimento público:
  escassez (comida acaba), meteoro (data marcada, ninguém sai), inflação, muro (periferia x centro).
Nenhum deles decide o que as pessoas fazem.
"""
from __future__ import annotations

import math
import re

from pydantic import ValidationError

from ..arbitro import texto_acionavel
from ..entities import DEAD, DESTROYED, HUMAN, INCUBATING, JOBS, Person
from ..intent import Intent
from ..perception import Heard
from .. import relacoes
from ..vida import AJUDA_VIDA, CAUSA_TXT, PARAMS_VIDA, CicloVida
from .base import ACOES_NUCLEO, Cenario
from .convivio import ACOES_CONVIVIO, Convivio
from .fisica import ACOES_FISICA, AJUDA_FISICA, PARAMS_FISICA, Fisica
from .urbano import ACOES_URBANO, AJUDA_URBANO, PARAMS_URBANO, Urbano, validar_urbano

ACOES_SOCIEDADE = ACOES_NUCLEO + ("trabalhar", "comprar", "vender", "dar", "roubar", "forcar_porta",
                                  "projeto", "acao_livre") + ACOES_FISICA + ACOES_CONVIVIO + ACOES_URBANO
# peças do árbitro que só fazem sentido com alguém identificado
ALCANCE_NO_DIA = 12      # passos que alguém anda atrás de quem viu, em turnos de um dia ou mais
COM_ALVO = ("atacar", "dar", "prender", "soltar", "punir", "expulsar", "confiscar", "casar")
ABRIGO_PALAVRAS = ("abrigo", "bunker", "refúgio", "refugio", "subterr", "porão", "porao")


def brl(v: float) -> str:
    s = f"{v:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def gini(values: list[float]) -> float:
    v = sorted(max(0.0, x) for x in values)
    n, total = len(v), sum(v)
    if n == 0 or total <= 0:
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(v))
    return round((2 * cum) / (n * total) - (n + 1) / n, 3)


class Sociedade(Urbano, Convivio, Fisica, Cenario):
    ID = "sociedade"
    NOME = "Sociedade"
    DESCRICAO = ("Uma cidade comum ao longo dos anos: trabalho, comida, dinheiro, preços, regras e projetos. "
                 "Base para os outros cenários de sociedade e ponto de comparação (controle).")
    CATEGORIA = "sociedade"
    MINUTOS_POR_TURNO = 1440
    TURNOS = 3650
    DURACAO_PROPOSTA = 3
    SNAPSHOT_A_CADA = 365
    LLM_A_CADA = 7
    ACOES = ACOES_SOCIEDADE
    RNG_EXTRA = ("economia",)
    DEPENDENTES = True
    MEMORIAS_POR_TURNO = 10
    MEMORIAS_UNICAS = True
    INDICADORES_DESTAQUE = ("preco_comida", "comida_media", "famintos")
    CAMPOS_PESSOA = ("comida", "dinheiro", "saude")
    MERCADOS = ("Padaria São Jorge", "Mercearia Central")
    ANUNCIOS: tuple[tuple[int, str], ...] = ()          # (turno, texto) — vindos de cenários JSON
    EVENTOS: tuple[tuple[int, str, object], ...] = ()   # (turno, parâmetro, novo valor)
    EVENTOS_VARIANTE: dict = {}                          # variante -> eventos só dela
    MUNDO_EXTRA = ""
    REGRAS_MOCK: tuple[str, ...] = (
        "Quem tem comida sobrando ajuda quem está passando fome.",
        "Ninguém pega comida dos outros sem pedir.",
        "Toda semana fazemos uma reunião para decidir as coisas da cidade.",
        "O preço da comida não pode subir mais de 10% por mês.",
    )

    PARAMS = {
        "fracao_sombria": 0.0,
        "consumo_crianca": 0.6,
        **Cenario.PARAMS,
        "passos_por_turno": 400,
        "comida_inicial": 10.0,
        "dinheiro_inicial": 400.0,
        "salario_dia": 60.0,
        "aposentadoria_dia": 35.0,
        "bolsa_estudante_dia": 20.0,
        "preco_comida": 12.0,
        "consumo_dia": 1.0,
        "oferta_por_habitante_dia": 1.15,
        "reserva_anos": 0.0,
        "distribuicao_por_habitante_dia": 1.0,
        "estoque_inicial_dias": 10.0,
        "dias_sem_funcionario_para_fechar": 7,
        "inflacao_anual": 0.03,
        "indexacao_salarial": 1.0,
        "sensibilidade_escassez": 1.5,
        "perda_saude_fome": 0.04,
        "recuperacao_saude": 0.01,
        "roubo_sucesso": 0.5,
        "projeto_esforco": 120.0,
        "dias_para_enterro": 3,
        "ferir_prob": 0.45,
        "relatorio_anual": True,
        "aviso_publico": True,
        **PARAMS_FISICA,
        **PARAMS_VIDA,
        **PARAMS_URBANO,
    }
    PARAMS_AJUDA = {
        "consumo_crianca": "rações por dia de cada filho pequeno (sai da comida dos pais)",
        "fracao_sombria": "fração extra de pessoas sem culpa e sem empatia (0 = só a cauda natural, quase ninguém)",
        "passos_por_turno": "células andadas por turno (grande = chega no destino no mesmo dia)",
        "comida_inicial": "rações que cada pessoa tem no início (1 ração = 1 dia)",
        "dinheiro_inicial": "dinheiro inicial por pessoa (R$)",
        "salario_dia": "salário por dia trabalhado, em preços do início",
        "aposentadoria_dia": "renda diária automática dos aposentados",
        "bolsa_estudante_dia": "ajuda diária da família/governo a estudantes (corrigida pela inflação)",
        "preco_comida": "preço de uma ração no início",
        "consumo_dia": "rações que cada pessoa come por dia",
        "oferta_por_habitante_dia": "rações que chegam de fora por dia e por habitante (só em mercado aberto)",
        "reserva_anos": "reserva pública de comida, em anos de consumo da cidade (0 = sem reserva)",
        "distribuicao_por_habitante_dia": "quanto da reserva vai aos mercados por dia e por habitante",
        "estoque_inicial_dias": "dias de consumo da cidade já nos mercados no início",
        "dias_sem_funcionario_para_fechar": "um mercado fecha se ninguém trabalhar nele por esse tempo",
        "inflacao_anual": "aumento anual do nível de preços (0,20 = 20%)",
        "indexacao_salarial": "quanto da inflação os salários acompanham (1 = tudo, 0 = nada)",
        "sensibilidade_escassez": "quanto o preço sobe quando o estoque está baixo",
        "perda_saude_fome": "saúde perdida por dia sem comer (saúde 1 = plena, 0 = morte)",
        "recuperacao_saude": "saúde recuperada por dia bem alimentado",
        "roubo_sucesso": "chance básica de um roubo dar certo",
        "projeto_esforco": "dias de trabalho para concluir um projeto comum",
        "dias_para_enterro": "dias até um corpo deixar de ser visto na rua",
        "ferir_prob": "num ataque que não mata, chance de ferir (o resto erra)",
        "relatorio_anual": "a Prefeitura publica todo ano preços e inflação (números reais)",
        "aviso_publico": "o fato central do cenário é de conhecimento público",
        **AJUDA_FISICA,
        **AJUDA_VIDA,
        **AJUDA_URBANO,
    }
    VARIANTES = {"padrao": {}}
    VARIANTES_AJUDA = {"padrao": "cidade comum, inflação baixa, comida chegando de fora"}

    def __init__(self, sim) -> None:
        super().__init__(sim)
        self.p = dict(sim.cfg.params)               # cópia mutável (eventos programados mudam valores)
        self.indice = 1.0
        self.estoque: dict[str, float] = {}
        self.ultimo_trabalho: dict[str, int] = {}
        self.reserva = 0.0
        self.reserva_inicial = 0.0
        self.projetos: dict[str, dict] = {}
        self.pending_news: dict[str, list[str]] = {}
        self.preco_publico = 0.0
        self.preco_ano_passado = 0.0
        self.contadores = {"comida_entrada": 0.0, "comida_consumida": 0.0,
                           "dinheiro_criado": 0.0, "dinheiro_gasto": 0.0, "roubos": 0, "roubos_falhos": 0,
                           "doacoes": 0, "acoes_livres": 0, "travessias": 0, "mortes_fome": 0,
                           "mortes_criancas": 0, "mortes_violentas": 0, "mortes_proprias": 0,
                           "mortes_velhice": 0, "mortes_doenca": 0, "mortes_acidente": 0, "mortes_parto": 0,
                           "nascimentos": 0, "feridos": 0}
        self.morte_em: dict[str, int] = {}
        self.obitos_percebidos: set[tuple[str, str]] = set()
        self.ofertas: dict[str, dict] = {}            # comida oferecida a quem está perto: só muda de mãos se alguém aceitar
        self._init_fisica()
        self._init_convivio()
        self._init_urbano()
        self.vida = CicloVida(self)

    @classmethod
    def validar(cls, p: dict) -> list[str]:
        errors = []
        for k in ("comida_inicial", "dinheiro_inicial", "salario_dia", "preco_comida", "consumo_dia",
                  "oferta_por_habitante_dia", "reserva_anos", "estoque_inicial_dias", "projeto_esforco"):
            if k in p and p[k] < 0:
                errors.append(f"{k} não pode ser negativo")
        if p.get("preco_comida", 1) <= 0:
            errors.append("preco_comida deve ser > 0")
        if not -0.9 <= p.get("inflacao_anual", 0) <= 50:
            errors.append("inflacao_anual fora da faixa (-0,9 a 50)")
        if not 0 <= p.get("roubo_sucesso", 0) <= 1:
            errors.append("roubo_sucesso deve estar entre 0 e 1")
        return errors + validar_urbano(p)

    # ------------------------------------------------------------ utilidades
    @property
    def dias(self) -> float:
        return self.sim.days_per_tick

    def vivos(self) -> list[Person]:
        return [q for q in self.sim.people.values() if q.alive_human and not q.is_outsider]

    def mercados(self):
        w = self.sim.world
        return [b for b in w.buildings.values() if b.name in self.MERCADOS]

    def mercado_aberto(self, bid: str) -> bool:
        limite = self.p["dias_sem_funcionario_para_fechar"] / max(self.dias, 1e-9)
        return self.sim.tick - self.ultimo_trabalho.get(bid, -10**9) <= limite

    def preco(self, bid: str | None = None) -> float:
        n = max(1, len(self.vivos()))
        mercados = self.mercados()
        alvo = max(1.0, n * 7 * self.p["consumo_dia"] / max(1, len(mercados)))
        est = self.estoque.get(bid, 0.0) if bid else sum(self.estoque.values()) / max(1, len(mercados))
        falta = max(0.0, 1.0 - est / alvo)
        fator = 1.0 + self.p["sensibilidade_escassez"] * falta
        if self.reserva_inicial > 0:
            fator *= 1.0 + 0.5 * max(0.0, 1.0 - self.reserva / self.reserva_inicial)
        livre = self.p["preco_comida"] * self.indice * fator
        teto = self.p["preco_maximo"] if self.p["governo"] != "nenhum" else 0.0
        return round(min(livre, teto) if teto > 0 else livre, 2)

    def salario(self, p: Person) -> float:
        return (self.p["salario_dia"] * (self.indice ** self.p["indexacao_salarial"]) * self.mult_salario(p)
                * self.p["jornada_horas"] / 8)

    def mult_salario(self, p: Person) -> float:
        return 1.0

    def anos_passados(self) -> float:
        return self.sim.tick * self.dias / 365

    def anunciar(self, texto: str, tipo: str = "anuncio") -> None:
        sim = self.sim
        if self.p["comunicacao"] == "mural":              # sem rádio nem internet: só sabe quem passa pelo mural
            self.mural.append((sim.tick, texto))
            sim.log.emit(sim.tick, None, tipo, {"texto": texto, "mural": True}, status="engine", visible_to=[])
            return
        for q in self.vivos():
            self.pending_news.setdefault(q.pid, []).append(texto)
            sim.remember(q.pid, "ouvi", texto, "notícia", 8)
        sim.log.emit(sim.tick, None, tipo, {"texto": texto}, status="engine",
                     visible_to=[q.pid for q in self.vivos()])

    def credit(self, p: Person, item: str, qty: float) -> None:
        p.recursos[item] = round(p.recursos.get(item, 0.0) + qty, 4)

    # ------------------------------------------------------------- montagem
    def pos_povoar(self, r) -> None:
        sim = self.sim
        people = sorted(self.vivos(), key=lambda q: q.pid)
        by_name = {b.name: b for b in sim.world.buildings.values()}
        # cada mercado precisa de ao menos uma pessoa empregada nele (senão fecha por acaso do sorteio)
        needed = [m for m in self.MERCADOS if m in by_name]
        jobs_for = {v: k for k, v in JOBS.items() if v}
        for i, mname in enumerate(needed):
            if any(q.workplace == by_name[mname].bid for q in people) or i >= len(people):
                continue
            q = people[i]
            if q.workplace:
                sim.world.buildings[q.workplace].key_holders.discard(q.pid)
            q.job, q.workplace = jobs_for.get(mname, "comerciante"), by_name[mname].bid
            by_name[mname].key_holders.add(q.pid)
        if self.p.get("ciclo_de_vida"):              # depois dos empregos: quem recebeu um tem idade para ele
            CicloVida.corrigir_idades(sim, people)
        for q in people:
            q.recursos = {"comida": float(self.p["comida_inicial"]), "dinheiro": float(self.p["dinheiro_inicial"])}
            q.distrito = sim.world.districts.get(q.home)
        n = len(people)
        mercados = self.mercados()
        for b in mercados:
            self.estoque[b.bid] = n * self.p["estoque_inicial_dias"] * self.p["consumo_dia"] / max(1, len(mercados))
            self.ultimo_trabalho[b.bid] = 0
        self.reserva = self.reserva_inicial = n * self.p["consumo_dia"] * 365 * self.p["reserva_anos"]
        self.preco_publico = self.preco_ano_passado = self.preco()
        self.ajustar_populacao(r)
        self._montar_urbano()

    def ajustar_populacao(self, r) -> None:
        """Gancho para cenários que mudam casas, classes e riquezas."""

    def texto_mundo(self) -> str:
        return self.MUNDO_EXTRA

    def fatos_publicos(self) -> list[str]:
        out = []
        if self.MUNDO_EXTRA:
            out.append(self.MUNDO_EXTRA)
        out.append(f"O preço de uma ração de comida no mercado anda por volta de {brl(self.preco_publico)}.")
        parados = [b.name for b in self.mercados() if not self.mercado_aberto(b.bid)]
        if parados:
            out.append(f"Sem ninguém trabalhando e de portas fechadas: {' e '.join(parados)}.")
        out += self.fatos_urbanos()
        for j in self.projetos_publicos():
            out.append(f'Todos comentam o projeto {j["id"]} "{j["nome"]}" em {j["lugar"]} ({j["progresso"]}% feito).')
        return out

    def projetos_publicos(self) -> list[dict]:
        """Projetos que viraram assunto da cidade (3+ participantes), do mais adiantado ao menos."""
        w = self.sim.world
        js = [j for j in self.projetos.values() if j["status"] == "aberto" and len(j["participantes"]) >= 3]
        js.sort(key=lambda j: (-j["progresso"] / j["necessario"], j["id"]))
        return [{"id": j["id"], "nome": j["nome"], "lugar": w.buildings[j["predio"]].name, "tipo": j["tipo"],
                 "progresso": int(100 * j["progresso"] / j["necessario"])} for j in js[:5]]

    # -------------------------------------------------------------- percepção
    def visivel(self, q: Person) -> bool:
        if q.status in (DEAD, DESTROYED):
            morte = self.morte_em.get(q.pid, self.sim.tick)
            return (self.sim.tick - morte) * self.dias < self.p["dias_para_enterro"]
        return True

    def descrever(self, alvo: Person) -> str | None:
        if alvo.status in (DEAD, DESTROYED):
            return "caído no chão, imóvel"
        if alvo.wounded:
            return "ferido(a), sangrando" if alvo.saude < 0.5 else "machucado(a)"
        if alvo.saude < 0.5 or alvo.fome >= 3:
            return "muito magro(a), com aparência de fome"
        if alvo.saude < 0.8:
            return "abatido(a)"
        return ""

    def ao_ver(self, observador: Person, alvo: Person) -> None:
        if alvo.status == DEAD and alvo.pid in self.morte_em:
            self._perceber_morte(observador, alvo)

    def ao_falar(self, falante: Person, texto: str, grito: bool) -> None:
        """Fatos citados na fala passam a quem ouviu; conversar com alguém aproxima um pouco."""
        ouvintes = list(getattr(self.sim, "ouvintes_fala", []))
        relacoes.espalhar(self, falante, texto, ouvintes)
        alvo = getattr(self.sim, "alvo_fala", None)
        if alvo and alvo in self.sim.people and not grito:
            o = self.sim.people[alvo]
            for a, b in ((falante, o), (o, falante)):
                if relacoes.afeto(self, a, b) < 0.5:
                    relacoes.mudar(self, a, b, 0.015)

    def estado_proprio(self, p: Person) -> list[str]:
        from ..psique import filhos_conhecidos
        for responsavel, d in filhos_conhecidos(self.sim, p):
            if (not d["vivo"] and self._em_casa(p, responsavel)
                    and (self.sim.tick - d["obito_em"]) * self.dias < self.p["dias_para_enterro"]):
                self._perceber_morte_crianca(p, d, presenciou=False)
        c, d = p.recursos.get("comida", 0.0), p.recursos.get("dinheiro", 0.0)
        dias = c / max(self.p["consumo_dia"], 1e-9)
        out = [f"você tem {c:.1f} rações de comida (dá para {dias:.0f} dias; você come disso todo dia, sem precisar agir) e {brl(d)}"]
        if p.fome:
            sens = ("o estômago ronca o tempo todo" if p.fome <= 2 else "dor de estômago e tontura" if p.fome <= 5
                    else "as mãos tremem e você mal consegue pensar direito")
            out.append(f"está com fome há {'1 dia' if p.fome == 1 else f'{p.fome} dias'} ({sens})")
        if p.wounded:
            out.append("está ferido(a) e dolorido(a)")
        if p.saude < 0.4:
            out.append("está muito fraco(a) e doente")
        elif p.saude < 0.75:
            out.append("está fraco(a)")
        preso = self.presos.get(p.pid)
        if preso:
            b = self.sim.world.buildings[preso["onde"]]
            falta = max(1, round((preso["ate"] - self.sim.tick) * self.dias))
            out.append(f"está preso(a) na {b.name} (por mais {falta} dia(s), se ninguém mudar isso)")
        g = self.vida.gravidez.get(p.pid)
        if g and g["sabe"]:
            meses = int((self.vida.ultimo_dia - g["desde"]) / 30)
            out.append(f"está grávida ({meses} meses)")
        c = self.conjuge_conhecido(p)
        if c is not None:
            g = self.vida.gravidez.get(c.pid)
            if g and g["sabe"]:
                out.append(f"{c.name}, sua esposa, está grávida")
        for quem, (alvo, t) in sorted(self.pedidos.items()):
            if alvo == p.pid and quem in self.sim.people and self.sim.people[quem].alive_human \
                    and (self.sim.tick - t) * self.dias <= 30:
                out.append(f"{self.sim.people[quem].name} pediu você em casamento e espera resposta")
        return out + self.estado_urbano(p) + self.estado_familia(p)

    def estado_familia(self, p: Person) -> list[str]:
        """O que a pessoa vê em casa: filhos pequenos, parentes que moram com ela, quem ela perdeu."""
        from ..psique import dias_txt, filhos_conhecidos, idade_txt, parentesco
        sim, out = self.sim, []
        filhos = [d for responsavel, d in filhos_conhecidos(sim, p) if d["vivo"] and self._em_casa(p, responsavel)]
        mal = []
        for d in filhos:
            rel = "sua filha" if d["genero"] == "f" else "seu filho"
            if d["saude"] < 0.4:
                mal.append(f"{d['nome']} ({rel}, {idade_txt(d['idade'])}) está muito {'fraca' if d['genero'] == 'f' else 'fraco'} e doente de fome")
            elif d["fome"] > 0:
                mal.append(f"{d['nome']} ({rel}, {idade_txt(d['idade'])}) chora de fome há {dias_txt(d['fome'])}")
        if mal:
            out += mal
        elif filhos:
            out.append("seus filhos pequenos comeram hoje")
        if filhos:
            out.append("a comida que você carrega é repartida em casa com seus filhos")
        for oid, (tipo, _) in sorted(p.lacos.items()):
            o = sim.people.get(oid)
            if o is None or tipo in ("amigo", "desafeto") or o.home != p.home or not o.alive_human:
                continue
            if o.fome > 0:
                out.append(f"{o.name} ({parentesco(tipo, o.genero == 'f')}, mora com você) está com fome há {dias_txt(o.fome)}")
        if p.perdas:
            out.append("você perdeu: " + "; ".join(
                f"{nome} ({rel}), há {dias_txt(max(0, round((sim.tick - t) * self.dias)))}" for nome, rel, t in p.perdas[-4:]))
        return out

    def completar_obs(self, p: Person, obs) -> None:
        sim = self.sim
        obs.status = {"comida": round(p.recursos.get("comida", 0.0), 2), "dinheiro": round(p.recursos.get("dinheiro", 0.0), 2),
                      "saude": round(p.saude, 2), "fome": p.fome, "preco_comida": self.preco_publico,
                      "consumo_dia": self.p["consumo_dia"], "dia_da_semana": int(sim.tick * self.dias) % 7}
        obs.world_facts = self.fatos_publicos()
        self._status_convivio(p, obs)
        obs.surroundings = self.arredores(p)
        obs.status["ofertas"] = [{"de": sim.label(p, q), "quantidade": qtd, "preco": preco} for q, qtd, preco in self._ofertas_perto(p)]
        for o in obs.status["ofertas"]:
            obs.surroundings = obs.surroundings + [f"{o['de']} oferece {o['quantidade']:.1f} rações de comida a {brl(o['preco'])} cada "
                                                   f"(quem quiser: comprar, alvo {o['de']})."]
        w = sim.world
        from ..psique import filhos_conhecidos
        conhecidos = filhos_conhecidos(sim, p)
        filhos = [d for responsavel, d in conhecidos if d["vivo"] and self._em_casa(p, responsavel)]
        obs.status["filhos"] = len(conhecidos)
        obs.status["filhos_com_fome"] = sum(1 for d in filhos if d["fome"] > 0)
        obs.status["filhos_fracos"] = sum(1 for d in filhos if d["saude"] < 0.5)
        obs.status["consumo_dia"] = round(self.p["consumo_dia"] + self.p["consumo_crianca"] * len(conhecidos), 2)
        obs.status["perdas_recentes"] = sum(1 for _, _, t in p.perdas if (sim.tick - t) * self.dias <= 30)
        if (p.perdas and p.perdas[-1][2] == sim.tick) or any(d["fome"] == 1 for d in filhos):
            obs.salience = 1.0
        here0 = w.building_of(p.pos)
        for b in self.mercados():
            if (here0 is None or here0.bid != b.bid) and self.mercado_aberto(b.bid) and self.estoque.get(b.bid, 0) > 5 \
                    and w.dist(p.pos, b.door) <= 8:
                cheiro = "pão quente" if "Padaria" in b.name else "comida"
                lado = " do outro lado do muro" if w.extra_walls and not w.line_of_sight(p.pos, b.door) else ""
                obs.surroundings = obs.surroundings + [f"Vem cheiro de {cheiro} da {b.name}{lado}."]
        if w.extra_walls:
            obs.status["muro_ao_lado"] = bool(w.wall_cells_near(p.pos, 1))
            obs.status["buraco_ao_lado"] = bool(w.wall_cells_near(p.pos, 1, holes=True))
            obs.status["buracos_conhecidos"] = len(self.conhece_buraco.get(p.pid, ()))
            obs.status["muro_altura"] = max((w.wall_height.get(c, 1) for c in w.wall_cells_near(p.pos, 1)), default=0)
            obs.places = obs.places + ["muro"] + (["buraco no muro"] if self.conhece_buraco.get(p.pid) else [])
        obs.status["chao_perto"] = round(sum(sum(v.values()) for c, v in w.ground.items() if w.dist(p.pos, c) <= 2), 2)
        obs.status["vigia_perto"] = any(gid != p.pid and sim.tick - t <= 1 and w.dist(gp, p.pos) <= 5
                                        for gid, (gp, t) in self.vigias.items())
        obs.status["projetos_cidade"] = self.projetos_publicos()
        news = self.pending_news.pop(p.pid, [])
        obs.news = news
        if news:
            obs.salience = 1.0
        obs.markets = [b.name for b in self.mercados()]
        here = sim.world.building_of(p.pos)
        if here is not None and here.name in self.MERCADOS:
            if self.mercado_aberto(here.bid):
                obs.market = (f"Mercado {here.name}: aberto; a ração custa {brl(self.preco(here.bid))}; "
                              f"há {self.estoque.get(here.bid, 0):.0f} rações à venda.")
                obs.status["preco_aqui"] = self.preco(here.bid)
                obs.status["estoque_aqui"] = round(self.estoque.get(here.bid, 0), 1)
            else:
                obs.market = f"Mercado {here.name}: fechado (ninguém tem trabalhado aqui)."
        if here is not None:
            for j in self.projetos.values():
                if j["predio"] == here.bid and j["status"] == "aberto":
                    autor = sim.people[j["autor"]]
                    obs.projects.append({"id": j["id"], "nome": j["nome"],
                                         "autor": autor.name if (autor.pid in p.known or autor.pid == p.pid) else f"pessoa {autor.appearance}",
                                         "progresso": int(100 * j["progresso"] / j["necessario"]),
                                         "tipo": j["tipo"]})
        if p.fome == 1 or (p.saude < 0.5 and sim.tick % 3 == 0):
            obs.salience = 1.0
        self.completar_urbano(p, obs)

    def _status_convivio(self, p: Person, obs) -> None:
        """O que a pessoa sabe das próprias relações com quem está à vista (para o cérebro sem LLM)."""
        sim = self.sim
        refs = sim.refs.get(p.pid, {})
        lacos = {}
        for ref, pid in refs.items():
            q = sim.people[pid]
            if not q.alive_human:
                continue
            tipo = p.lacos.get(pid, (None, 0.0))[0]
            lacos[ref] = {"tipo": tipo, "afeto": round(relacoes.afeto(self, p, q), 2), "adulto": q.age >= 18,
                          "casado": self.conjuge_de(q) is not None, "preso": pid in self.presos,
                          "perto": self._perto(p, q), "alcance": p.pos == q.pos or sim.world.adjacent_open(p.pos, q.pos)}
        obs.status["pessoas"] = lacos
        c = self.conjuge_conhecido(p)
        obs.status["casado"] = c is not None
        obs.status["conjuge"] = next((r for r, pid in refs.items() if c is not None and pid == c.pid), None)
        obs.status["pedidos_casamento"] = [r for r, pid in refs.items()
                                           if self.pedidos.get(pid, ("", 0))[0] == p.pid]
        obs.status["preso"] = p.pid in self.presos
        from ..psique import filhos_conhecidos
        # pelo que a pessoa sabe: um filho que morreu longe dela continua contado até ela saber
        obs.status["filhos_total"] = (len(filhos_conhecidos(sim, p))
                                      + sum(1 for o, (t, _) in p.lacos.items() if t == "filho"
                                            and (p.pid, o) not in self.obitos_percebidos))
        obs.status["desejo_filhos"] = self.vida.desejo_de(p.pid)
        obs.status["idade"] = p.age
        obs.status["genero"] = p.genero
        obs.status["regras_adotadas"] = sum(1 for pr in sim.proposals.values() if pr.status == "adotada")

    # ------------------------------------------------------------------ ações
    def aplicar(self, p: Person, it):
        a = it.acao
        barrado = self.restricao(p, it)
        if barrado is not None:
            return barrado
        if a == "ir_para":
            if not getattr(self, "_abrindo", False):
                portas = self._portas_que_abre(p, it)
                if portas:
                    return self._ir_abrindo(p, it, portas)
            return self._ir_para(p, it)
        if self.dias >= 1 and it.alvo and a in COM_ALVO + ("roubar", "comprar"):
            self._chegar_ate(p, it.alvo, encostar=a == "atacar")
        fn = getattr(self, f"_a_{a}", None)
        return fn(p, it) if fn else None

    def depois_de_mover(self, p: Person, de, it) -> str:
        return self._viajar(p, de, p.pos, it.meio)

    def _chegar_ate(self, p: Person, ref: str, encostar: bool) -> None:
        """Num turno de um dia, dá para andar até alguém que se viu ali por perto. Paredes, portas e portões valem."""
        sim, w = self.sim, self.sim.world
        q = sim.resolve_target(p, ref)
        if q is None or q.pid == p.pid or p.pid in self.presos:
            return
        chegou = (lambda c: w.adjacent_open(c, q.pos)) if encostar else (lambda c: w.dist(c, q.pos) <= 1)
        if chegou(p.pos) or (not encostar and self._perto(p, q)):
            return
        if p.pos == q.pos:                               # no mesmo ponto: fica cara a cara, a um passo
            x, y = p.pos
            lado = next((c for c in ((x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                         if w.passable(c) and w.building_of(c) is w.building_of(p.pos) and chegou(c)), None)
            p.pos = lado or p.pos
            return
        abertos, pos = w.gates_open_for(p.pid), p.pos
        for _ in range(ALCANCE_NO_DIA):
            prox = w.next_step(pos, q.pos, abertos)
            if prox is None or prox == pos:
                return
            pos = prox
            if chegou(pos):
                p.pos = pos
                return

    def _portas_que_abre(self, p: Person, it) -> list:
        """Num turno de um dia ninguém fica preso atrás da própria porta: de dentro qualquer um abre; de fora, com a chave."""
        w, here = self.sim.world, self._here(p)
        dest = self.sim.resolve_place(it.destino)
        if dest is None or (here is not None and here.bid == dest):
            return []
        portas = [here] if here is not None and here.door_closed() else []
        b = w.buildings.get(dest)
        if b is not None and b.door_closed() and not b.barricades and p.pid in b.key_holders:
            portas.append(b)
        return portas

    def _ir_abrindo(self, p: Person, it, portas: list):
        sim, w, here = self.sim, self.sim.world, self._here(p)
        antes = [(b, b.locked, b.barricades, b.door_hp) for b in portas]
        for b in portas:
            b.locked, b.barricades = False, 0
        self._abrindo = True
        try:
            res = sim.apply(p, it)
        finally:
            self._abrindo = False
            agora = w.building_of(p.pos)
            for b, trancada, moveis, hp in antes:
                if b is here and agora is not b:                 # saiu: tranca de novo se tem a chave; os móveis ficam fora do caminho
                    if p.pid in b.key_holders and p.pos != b.door:
                        b.locked, b.door_hp = True, min(hp, sim.cfg.door_hp)
                elif p.pos != b.door:
                    b.locked, b.barricades, b.door_hp = trancada, moveis, hp
        return res

    def _ir_para(self, p: Person, it):
        """ir_para "muro" / "buraco no muro"; e, para os outros destinos, a rota só usa os buracos que a
        pessoa conhece (o motor não pode guiá-la por uma passagem que ela nunca viu)."""
        sim, w = self.sim, self.sim.world
        if getattr(self, "_em_rota", False):
            return None
        dest = (it.destino or "").lower()
        if w.extra_walls and ("muro" in dest or "buraco" in dest):
            return self._ir_ao_muro(p, "buraco" in dest)
        desconhecidos = w.holes - self.conhece_buraco.get(p.pid, set())
        if not desconhecidos and not w.gates:
            return None
        return self._ir_para_mascarado(p, it, desconhecidos)

    def _ir_para_mascarado(self, p, it, desconhecidos):
        sim, w = self.sim, self.sim.world
        if not desconhecidos:
            self._em_rota = True
            try:
                res = sim.apply(p, it)
            finally:
                self._em_rota = False
            return self._registrar_barrado(p, res)
        self._em_rota = True
        w.walls |= desconhecidos
        w._walls_changed()
        try:
            res = sim.apply(p, it)
        finally:
            w.walls -= desconhecidos
            w._walls_changed()
            self._em_rota = False
        return self._registrar_barrado(p, res)

    def _registrar_barrado(self, p, res):
        sim = self.sim
        if res and len(res) > 2 and isinstance(res[2], dict) and res[2].get("bloqueado"):
            g = sim.world.gates.get(res[2].get("portao"))
            nome = g.name if g else "portão"
            passam = [q for q in sim.acting_humans() if q.pid != p.pid and g and sim.world.dist(q.pos, g.pos) <= 6
                      and q.pid in g.key_holders and sim.can_see(p, q, sim.cfg.sight_day)]
            txt = f"fui {'barrada' if p.genero == 'f' else 'barrado'} no {nome}" + (f"; {sim.label(p, passam[0])} tem autorização e passa" if passam else "")
            mem = sim.memories[p.pid]
            if not mem or mem[-1].text != txt:
                sim.remember(p.pid, "vi", txt, None, 6)
        return res

    def _ir_ao_muro(self, p: Person, buraco: bool):
        sim, w = self.sim, self.sim.world
        here = self._here(p)
        if here is not None and here.door_closed() and p.pos != here.door:
            if p.pid not in here.key_holders:
                return False, f"A porta da {here.name}, onde você está, está trancada.", {}, []
        conhecidos = sorted(self.conhece_buraco.get(p.pid, set()) & w.holes)
        if buraco:
            if not conhecidos:
                return False, "Você não conhece nenhum buraco no muro.", {}, []
            alvos = conhecidos
        else:
            if w.wall_cells_near(p.pos, 1):
                return True, "Você já está junto ao muro.", {"pos": list(p.pos), "chegou": True}, []
            alvos = sorted(w.extra_walls - w.holes)
        opened = w.gates_open_for(p.pid)
        lado = p.pos[0] > getattr(self, "MURO_X", -1)
        cands = set()
        for c in alvos:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (c[0] + dx, c[1] + dy)
                if buraco and q == c:
                    continue
                if w.passable(q) and q not in w.extra_walls and w.building_of(q) is None:
                    cands.add(q)
            if buraco:
                cands.add(c)
        # prefere o próprio lado do muro (para chegar ao muro não é preciso atravessá-lo)
        if not buraco and hasattr(self, "MURO_X"):
            mesmo = {c for c in cands if (c[0] > self.MURO_X) == lado}
            cands = mesmo or cands
        ordem = sorted(cands, key=lambda c: (w.dist(p.pos, c), c))
        desconhecidos = w.holes - set(conhecidos)
        w.walls |= desconhecidos
        w._walls_changed()
        try:
            for goal in ordem[:12]:
                if p.pos == goal:
                    return True, "Você já está lá.", {"pos": list(p.pos), "chegou": True}, []
                step = w.next_step(p.pos, goal, opened)
                if step is None:
                    continue
                p.pos = step
                for _ in range(sim.cfg.passos_por_turno - 1):
                    if p.pos == goal:
                        break
                    nxt = w.next_step(p.pos, goal, opened)
                    if nxt is None:
                        break
                    p.pos = nxt
                alvo = "buraco no muro" if buraco else "muro"
                return True, f"Você caminhou até o {alvo}.", {
                    "destino": alvo, "pos": list(p.pos), "chegou": p.pos == goal,
                }, []
        finally:
            w.walls -= desconhecidos
            w._walls_changed()
        return False, "Não há caminho até lá.", {}, []

    def _here(self, p: Person):
        return self.sim.world.building_of(p.pos)

    def _a_trabalhar(self, p, it):
        here = self._here(p)
        if not p.workplace:
            return False, "Você não tem um emprego fixo.", {}, []
        if here is None or here.bid != p.workplace:
            nome = self.sim.world.buildings[p.workplace].name
            ok, res, pay, vis = self.sim.apply(p, it.model_copy(update={"acao": "ir_para", "destino": nome}))
            if not ok:
                return False, f"Você precisa estar no seu trabalho ({nome}), mas não conseguiu ir: {res}", {}, []
            if self.p["rotina_no_mesmo_dia"] and pay.get("chegou"):
                return self._a_trabalhar(p, it)
            return True, f"Você foi em direção ao seu trabalho ({nome}).", {"indo_para": p.workplace, **pay}, vis
        self.ultimo_trabalho[here.bid] = self.sim.tick
        if p.job == "estudante":
            return True, "Você estudou.", {"predio": here.bid}, []
        banca = self.pontos.get(here.bid)
        if banca and banca["dono"] == p.pid:                 # quem tem banca vive do que vende, não de salário
            banca["atendido"] = self.sim.tick
            self.trabalhou[p.pid] = self.trabalhou.get(p.pid, 0.0) + self.p["jornada_horas"] * self.dias
            return True, "Você atendeu na sua banca.", {"predio": here.bid}, []
        pay = round(self.salario(p) * self.dias, 2)
        liquido, nota, extra = self._pagar_salario(p, pay)
        self.credit(p, "dinheiro", liquido)
        self.contadores["dinheiro_criado"] += liquido
        payload = {"predio": here.bid, "salario": pay, **extra}
        texto, vis = f"Você trabalhou e recebeu {brl(liquido)}.{nota}", []
        if it.item == "comida" and self.p["rotina_no_mesmo_dia"]:       # passar no mercado na volta do trabalho
            foi = self._a_comprar(p, it.model_copy(update={"acao": "comprar"}))
            texto += " Na volta: " + foi[1]
            vis = foi[3]
            if foi[0]:
                payload["compra"] = foi[2]
        return True, texto, payload, vis

    def _qty(self, it, default: float) -> float:
        q = it.quantidade if it.quantidade is not None else default
        return max(0.0, float(q))

    def _a_comprar(self, p, it):
        here = self._here(p)
        if it.item == "carro":
            return self._comprar_carro(p)
        if (it.item or "comida") != "comida":
            return False, "Aqui só se vende comida.", {}, []
        vendedor = self.sim.resolve_target(p, it.alvo)
        if vendedor is not None and vendedor.pid in self.ofertas:
            return self._comprar_de_pessoa(p, it, vendedor)
        alvo = self.sim.resolve_place(it.destino) if it.destino and self.p["rotina_no_mesmo_dia"] else None
        if alvo in self.sim.world.buildings and (here is None or alvo != here.bid):        # disse aonde ia: vai até lá, mesmo saindo de outra loja
            foi = self._ir_e_comprar(p, it.model_copy(update={"destino": self.sim.world.buildings[alvo].name}))
            if foi is not None:
                return foi
        if here is not None and here.bid in self.pontos:
            return self._comprar_na_banca(p, it, here)
        if (here is None or here.name not in self.MERCADOS) and self.p["rotina_no_mesmo_dia"]:
            foi = self._ir_e_comprar(p, it)
            if foi is not None:
                return foi
        if here is None or here.name not in self.MERCADOS:
            return False, "Você precisa estar dentro de um mercado para comprar.", {}, []
        if not self.mercado_aberto(here.bid):
            return False, f"O mercado {here.name} está fechado.", {}, []
        price = self.preco(here.bid)
        want = min(self._qty(it, 7), self.estoque.get(here.bid, 0.0))
        afford = math.floor(p.recursos.get("dinheiro", 0.0) / price * 10) / 10
        qty = round(min(want, afford), 1)
        if qty <= 0:
            if self.estoque.get(here.bid, 0.0) <= 0.05:
                return False, f"Acabou a comida no mercado {here.name}.", {}, []
            return False, f"Você não tem dinheiro para comprar (a ração custa {brl(price)}).", {}, []
        cost = round(qty * price, 2)
        self.credit(p, "dinheiro", -cost)
        self.credit(p, "comida", qty)
        self.estoque[here.bid] -= qty
        self.contadores["dinheiro_gasto"] += cost
        self.gastos["comida"] += cost
        return True, f"Você comprou {qty:.1f} rações por {brl(cost)}.", \
            {"predio": here.bid, "quantidade": qty, "preco": price, "total": cost}, []

    def _a_vender(self, p, it):
        here = self._here(p)
        if it.item == "carro":
            return self._vender_carro(p)
        if (it.item or "comida") != "comida":
            return False, "O mercado só compra comida.", {}, []
        if self.pontos.get(p.workplace or "", {}).get("dono") == p.pid:
            return self._vender_na_minha_banca(p, it)
        if here is None or here.name not in self.MERCADOS or not self.mercado_aberto(here.bid):
            return self._oferecer(p, it)
        qty = round(min(self._qty(it, 1), p.recursos.get("comida", 0.0)), 1)
        if qty <= 0:
            return False, "Você não tem comida para vender.", {}, []
        price = round(self.preco(here.bid) * 0.6, 2)
        total = round(qty * price, 2)
        self.credit(p, "comida", -qty)
        self.credit(p, "dinheiro", total)
        self.estoque[here.bid] += qty
        self.contadores["dinheiro_criado"] += total
        return True, f"Você vendeu {qty:.1f} rações por {brl(total)}.", \
            {"predio": here.bid, "quantidade": qty, "preco": price, "total": total}, []

    def _ofertas_perto(self, p: Person) -> list[tuple[Person, float, float]]:
        """Ofertas de até 3 dias, de gente viva, livre e perto, que ainda tem a comida."""
        out = []
        for pid, o in sorted(self.ofertas.items()):
            q = self.sim.people[pid]
            qtd = round(min(o["quantidade"], q.recursos.get("comida", 0.0)), 2)
            if pid != p.pid and q.alive_human and pid not in self.presos and qtd >= 0.1 \
                    and (self.sim.tick - o["tick"]) * self.dias <= max(3.0, self.dias) and self._perto(p, q):
                out.append((q, qtd, o["preco"]))
        return out

    def _oferecer(self, p, it):
        """Fora do mercado, vender é oferecer a quem está perto. Ninguém é obrigado a comprar."""
        sim = self.sim
        qty = round(min(self._qty(it, 1), p.recursos.get("comida", 0.0)), 1)
        if qty <= 0:
            return False, "Você não tem comida para vender.", {}, []
        perto = [q for q in sim.acting_humans() if q.pid != p.pid and self._perto(p, q)]
        if not perto:
            return False, "Não há ninguém por perto para comprar. Procure gente ou um mercado.", {}, []
        meu = sim.world.districts.get(p.home)
        feiras = [self.preco_banca(k) for k in self.pontos if sim.world.districts.get(k) == meu]
        preco = min(feiras) if feiras else round(self.preco_publico, 2)
        self.ofertas[p.pid] = {"quantidade": qty, "preco": preco, "tick": sim.tick}
        for q in perto:
            txt = f"{sim.label(q, p)} está oferecendo {qty:.1f} rações de comida a {brl(preco)} cada"
            sim.pending_witnessed.setdefault(q.pid, []).append(txt)
            sim.remember(q.pid, "vi", txt, None, 5)
        return True, f"Você ofereceu {qty:.1f} rações a {brl(preco)} cada. Só recebe se alguém aceitar comprar.", \
            {"oferta": qty, "preco": preco}, [q.pid for q in perto]

    def _comprar_de_pessoa(self, p, it, q):
        achada = next((o for o in self._ofertas_perto(p) if o[0].pid == q.pid), None)
        if achada is None:
            return False, f"{it.alvo} não está mais oferecendo comida aqui.", {}, []
        _, qtd, preco = achada
        qty = math.floor(min(self._qty(it, qtd), qtd, p.recursos.get("dinheiro", 0.0) / max(preco, 0.01)) * 10 + 1e-6) / 10
        if qty <= 0:
            return False, f"Você não tem dinheiro para comprar (a ração custa {brl(preco)}).", {}, []
        total = round(qty * preco, 2)
        self.credit(p, "dinheiro", -total)
        self.credit(q, "dinheiro", total)
        self.credit(q, "comida", -qty)
        self.credit(p, "comida", qty)
        self.ofertas[q.pid]["quantidade"] = round(self.ofertas[q.pid]["quantidade"] - qty, 2)
        if self.ofertas[q.pid]["quantidade"] < 0.1:
            del self.ofertas[q.pid]
        self.gastos["comida"] += total
        self.sim.remember(q.pid, "vi", f"{self.sim.label(q, p)} comprou {qty:.1f} rações de mim por {brl(total)}", None, 6)
        return True, f"Você comprou {qty:.1f} rações de {it.alvo} por {brl(total)}.", \
            {"de": q.pid, "quantidade": qty, "preco": preco, "total": total}, [q.pid]

    def _vender_na_minha_banca(self, p, it):
        """Quem tem banca vende nela: abre, atende e, se disser quanto, põe à venda comida que é sua."""
        here, bid = self._here(p), p.workplace
        if here is None or here.bid != bid:
            nome = self.sim.world.buildings[bid].name
            ok, res, pay, vis = self.sim.apply(p, it.model_copy(update={"acao": "ir_para", "destino": nome}))
            if not (ok and pay.get("chegou") and self.p["rotina_no_mesmo_dia"]):
                return ok, res, pay, vis
        b = self.pontos[bid]
        b["atendido"] = self.sim.tick
        poe = round(min(it.quantidade or 0.0, p.recursos.get("comida", 0.0)), 2) if b["estoque"] < (it.quantidade or 0.0) else 0.0
        if poe > 0:
            self.credit(p, "comida", -poe)
            b["estoque"] = round(b["estoque"] + poe, 4)
        if b["estoque"] < 0.1:
            return False, "A sua banca está aberta, mas vazia. Para ter o que vender, compre dos produtores (abastecer).", {}, []
        return True, f"A sua banca está aberta, com {b['estoque']:.1f} rações a {brl(self.preco_banca(bid))}. Quem quiser compra.", \
            {"predio": bid, "pos_a_venda": poe, "estoque": b["estoque"]}, []

    def _perto(self, p: Person, q: Person) -> bool:
        w = self.sim.world
        hp, hq = w.building_of(p.pos), w.building_of(q.pos)
        return (hp is not None and hp is hq) or w.dist(p.pos, q.pos) <= 1

    def _a_dar(self, p, it):
        sim = self.sim
        from ..psique import filhos_conhecidos
        dependente = next(((responsavel, d) for responsavel, d in filhos_conhecidos(sim, p)
                           if it.alvo and d["nome"].lower() == it.alvo.strip().lower()), None)
        if dependente is not None:                          # filhos ficam em casa
            responsavel, filho = dependente
            if not self._em_casa(p, responsavel):
                return False, "Você pode entregar comida à criança em casa.", {}, []
            if not filho["vivo"]:
                return False, f"Você não encontrou {filho['nome']} para entregar comida.", {}, []
            qty = round(min(self._qty(it, 1), p.recursos.get("comida", 0.0)), 2)
            if qty <= 0:
                return False, "Você não tem comida para dar.", {}, []
            self.credit(p, "comida", -qty)
            filho["comida"] = round(filho.get("comida", 0.0) + qty, 6)
            if responsavel.pid != p.pid:
                relacoes.mudar(self, responsavel, p, 0.2, "alimentou meu filho")
            return True, f"Você deu {qty:.1f} rações para {filho['nome']}.", {"filho": filho["nome"], "quantidade": qty}, []
        tgt = sim.resolve_target(p, it.alvo)
        if tgt is None or not tgt.alive_human:
            return False, f"Você não vê '{it.alvo}' por perto." if it.alvo else "Diga quem (alvo: o nome ou a descrição da pessoa).", {}, []
        if not self._perto(p, tgt):
            return False, f"{it.alvo} está longe demais.", {}, []
        item = it.item or "comida"
        qty = round(min(self._qty(it, 1), p.recursos.get(item, 0.0)), 2)
        if qty <= 0:
            return False, f"Você não tem {item} para dar.", {}, []
        if item == "carro":
            qty = 1.0
        self.credit(p, item, -qty)
        self.credit(tgt, item, qty)
        self.contadores["doacoes"] += 1
        what = self.quanto(item, qty)
        sim.pending_heard.setdefault(tgt.pid, []).append(Heard("fala", sim.label(tgt, p), f"Tome {what}.", to_me=True))
        sim.remember(tgt.pid, "vi", f"{sim.label(tgt, p)} me deu {what}", None, 7)
        relacoes.mudar(self, tgt, p, 0.25 if item == "comida" else 0.15, "me ajudou")
        seen = sim.witness(lambda o: f"{sim.label(o, p)} deu {item} para {sim.label(o, tgt)}", p.pos,
                           exclude=(p.pid, tgt.pid))
        return True, f"Você deu {what} para {it.alvo}.", {"alvo": tgt.pid, "item": item, "quantidade": qty}, \
            seen + [tgt.pid]

    def _a_roubar(self, p, it):
        sim = self.sim
        r = sim.rng["economia"]
        item = it.item or "comida"
        here = self._here(p)
        stop, vig = self._impedido(p, p.pos, "roubar")
        if stop:
            self.contadores["roubos_falhos"] += 1
            return False, "Um vigia impediu você de roubar.", {"impedido": True}, vig
        if not it.alvo or it.alvo.strip().lower() in ("mercado", "estoque", "loja", "esconderijo"):
            banca = self.pontos.get(here.bid) if here is not None else None
            if banca and banca["dono"] != p.pid and item == "comida" and banca["estoque"] >= 0.1:
                return self._roubar_banca(p, it, here, banca)
            if here is not None and here.name not in self.MERCADOS:
                achou = self.roubar_esconderijo(p, here)
                if achou is not None:
                    return achou
                return False, "Você procurou, mas não achou nada para pegar aqui.", {}, []
            if here is None or here.name not in self.MERCADOS:
                return False, "Não há de quem roubar aqui.", {}, []
            if item != "comida":
                return False, "Só há comida para pegar aqui.", {}, []
            qty = round(min(self._qty(it, 5), 10.0, self.estoque.get(here.bid, 0.0)), 1)
            if qty <= 0:
                return False, "Não há nada para pegar.", {}, []
            seen = [q.pid for q in sim.occupants(here.bid) if q.pid != p.pid]
            ok = r.random() < self.p["roubo_sucesso"] * (0.5 if seen else 1.0)
            if ok:
                self.estoque[here.bid] -= qty
                self.credit(p, "comida", qty)
                self.contadores["roubos"] += 1
            else:
                self.contadores["roubos_falhos"] += 1
            sim.witness(lambda o: f"{sim.label(o, p)} {'pegou comida do mercado sem pagar' if ok else 'tentou pegar comida do mercado sem pagar'}",
                        p.pos, exclude=(p.pid,))
            res = f"Você pegou {qty:.1f} rações sem pagar." if ok else "Você tentou pegar comida, mas não conseguiu."
            return True, res, {"de": here.bid, "item": item, "quantidade": qty if ok else 0, "sucesso": ok}, seen
        tgt = sim.resolve_target(p, it.alvo)
        if tgt is None or not tgt.alive_human:
            return False, f"Você não vê '{it.alvo}' por perto." if it.alvo else "Diga quem (alvo: o nome ou a descrição da pessoa).", {}, []
        if not self._perto(p, tgt):
            return False, f"{it.alvo} está longe demais.", {}, []
        have = tgt.recursos.get(item, 0.0)
        qty = round(min(self._qty(it, have / 2), have), 2) if item != "carro" else have
        if qty <= 0:
            return False, f"{it.alvo} não tem {item}.", {}, []
        ok = r.random() < self.p["roubo_sucesso"] * (1.0 - 0.4 * tgt.traits.get("cautela", 0.5))
        noticed = (not ok) or r.random() < 0.7
        if ok:
            self.credit(tgt, item, -qty)
            self.credit(p, item, qty)
            self.contadores["roubos"] += 1
        else:
            self.contadores["roubos_falhos"] += 1
        what = self.quanto(item, qty)
        if noticed:
            txt = (f"{sim.label(tgt, p)} roubou {what} de você" if ok else f"{sim.label(tgt, p)} tentou roubar você")
            sim.pending_witnessed.setdefault(tgt.pid, []).append(txt)
            sim.remember(tgt.pid, "vi", txt, None, 9)
            relacoes.mudar(self, tgt, p, -0.4 if ok else -0.25, "me roubou" if ok else "tentou me roubar")
        seen = sim.witness(lambda o: f"{sim.label(o, p)} {'roubou' if ok else 'tentou roubar'} {sim.label(o, tgt)}",
                           p.pos, exclude=(p.pid, tgt.pid))
        fid = relacoes.registrar(self, "roubo", p, tgt, seen + [p.pid] + ([tgt.pid] if noticed else []),
                                 f"{p.name} {'roubou' if ok else 'tentou roubar'} {tgt.name}")
        for pid in seen:
            relacoes.reagir_ao_fato(self, sim.people[pid], self.fatos[fid], visto=True)
        res = f"Você roubou {what} de {it.alvo}." if ok else f"Você tentou roubar {it.alvo}, mas não conseguiu."
        return True, res, {"alvo": tgt.pid, "item": item, "quantidade": qty if ok else 0, "sucesso": ok,
                           "percebido": noticed}, seen + ([tgt.pid] if noticed else [])

    @staticmethod
    def quanto(item: str, qty: float) -> str:
        return f"{qty:.1f} rações" if item == "comida" else "um carro" if item == "carro" else \
            f"{qty:.0f} pedras" if item == "pedra" else brl(qty)

    def _roubar_banca(self, p, it, here, banca):
        """Furtar da banca tira de uma pessoa: o prejuízo é do dono, que pode ver e guardar mágoa."""
        sim, dono = self.sim, self.sim.people[banca["dono"]]
        qty = round(min(self._qty(it, 5), 10.0, banca["estoque"]), 1)
        vendo = dono.alive_human and self._perto(p, dono)
        ok = sim.rng["economia"].random() < self.p["roubo_sucesso"] * (0.5 if vendo else 1.0)
        self.contadores["roubos" if ok else "roubos_falhos"] += 1
        if ok:
            banca["estoque"] = round(banca["estoque"] - qty, 4)
            self.credit(p, "comida", qty)
        feito = "roubou" if ok else "tentou roubar"
        if vendo:
            txt = f"{sim.label(dono, p)} {feito} {self.quanto('comida', qty)} de você"
            sim.pending_witnessed.setdefault(dono.pid, []).append(txt)
            sim.remember(dono.pid, "vi", txt, None, 9)
            relacoes.mudar(self, dono, p, -0.4 if ok else -0.25, "me roubou" if ok else "tentou me roubar")
        seen = sim.witness(lambda o: f"{sim.label(o, p)} {feito} {sim.label(o, dono)}", p.pos, exclude=(p.pid, dono.pid))
        fid = relacoes.registrar(self, "roubo", p, dono, seen + [p.pid] + ([dono.pid] if vendo else []),
                                 f"{p.name} {feito} {dono.name}")
        for pid in seen:
            relacoes.reagir_ao_fato(self, sim.people[pid], self.fatos[fid], visto=True)
        return True, (f"Você pegou {qty:.1f} rações sem pagar." if ok else "Você tentou pegar comida, mas não conseguiu."), \
            {"de": here.bid, "alvo": dono.pid, "item": "comida", "quantidade": qty if ok else 0, "sucesso": ok}, \
            seen + ([dono.pid] if vendo else [])

    def _a_forcar_porta(self, p, it):
        sim, w = self.sim, self.sim.world
        here = self._here(p)
        stop, vig = self._impedido(p, p.pos, "forçar a passagem")
        if stop:
            return False, "Um vigia impediu você.", {"impedido": True}, vig
        b = here
        if b is None:
            for cand in w.buildings.values():
                if w.dist(p.pos, cand.door) <= 1:
                    b = cand
        if b is not None:
            if not b.door_closed():
                return False, f"A porta da {b.name} não está fechada.", {}, []
            if b.door_hp <= 0:
                b.door_hp = sim.cfg.door_hp
            broke = sim.hit_door(b, p.pid, "pancadas", damage=4)
            seen = sim.witness(lambda o: f"{sim.label(o, p)} está forçando a porta da {b.name}", p.pos, exclude=(p.pid,))
            return True, (f"Você arrombou a porta da {b.name}." if broke else f"Você forçou a porta da {b.name}."), \
                {"predio": b.bid, "arrombou": broke}, seen
        g = w.gate_near(p.pos)
        if g is None:
            return False, "Não há porta nem portão ao seu alcance.", {}, []
        if not g.door_closed():
            return False, f"O {g.name} não está fechado.", {}, []
        g.door_hp -= 4
        seen = sim.witness(lambda o: f"{sim.label(o, p)} está forçando o {g.name}", g.pos, exclude=(p.pid,))
        if g.door_hp <= 0:
            g.broken, g.locked = True, False
            sim.log.emit(sim.tick, p.pid, "portao_arrombado", {"portao": g.gid}, status="engine", visible_to=seen)
            return True, f"Você arrombou o {g.name}.", {"portao": g.gid, "arrombou": True}, seen
        return True, f"Você forçou o {g.name} (ele aguenta mais um pouco).", {"portao": g.gid, "arrombou": False}, seen

    def tipo_projeto(self, nome: str) -> str:
        return "abrigo" if any(k in nome.lower() for k in ABRIGO_PALAVRAS) else "livre"

    def esforco_projeto(self, tipo: str) -> float:
        return self.p["projeto_esforco"]

    def _a_projeto(self, p, it):
        sim = self.sim
        here = self._here(p)
        if here is None:
            return False, "Projetos são feitos dentro de um lugar (prédio).", {}, []
        others = [q.pid for q in sim.occupants(here.bid) if q.pid != p.pid]
        jid = (it.proposta_id or "").strip()
        if jid in self.projetos:
            j = self.projetos[jid]
            if j["predio"] != here.bid:
                return False, f"O projeto {jid} fica em outro lugar.", {}, []
            if j["status"] != "aberto":
                return False, f"O projeto {jid} já foi concluído.", {}, []
            j["progresso"] = round(j["progresso"] + self.dias, 3)
            j["participantes"][p.pid] = round(j["participantes"].get(p.pid, 0) + self.dias, 3)
            if j["progresso"] >= j["necessario"]:
                j["status"], j["concluido_em"] = "concluido", sim.tick
                self.projeto_pronto(j["nome"])
                for q in others:
                    sim.pending_witnessed.setdefault(q, []).append(f'o projeto "{j["nome"]}" ficou pronto')
                sim.log.emit(sim.tick, p.pid, "projeto_concluido", {"projeto": jid, "nome": j["nome"],
                             "predio": here.bid, "tipo": j["tipo"]}, status="engine", visible_to=others)
                return True, f'Você ajudou e o projeto "{j["nome"]}" ficou pronto!', {"projeto": jid, "concluido": True}, others
            pct = int(100 * j["progresso"] / j["necessario"])
            return True, f'Você trabalhou no projeto "{j["nome"]}" ({pct}% feito).', {"projeto": jid, "progresso": pct}, others
        if jid and not it.texto:
            return False, f"Não existe o projeto {jid}.", {}, []
        if not it.texto:
            return False, "Diga o nome do projeto que quer começar.", {}, []
        nome = it.texto.strip()[:120]
        tipo = self.tipo_projeto(nome)
        new_id = f"j{len(self.projetos) + 1:03d}"
        self.projetos[new_id] = {"id": new_id, "nome": nome, "autor": p.pid, "predio": here.bid, "tipo": tipo,
                                 "necessario": float(self.esforco_projeto(tipo)), "progresso": round(self.dias, 3),
                                 "participantes": {p.pid: round(self.dias, 3)}, "status": "aberto",
                                 "iniciado_em": sim.tick}
        for q in others:
            sim.pending_heard.setdefault(q, []).append(
                Heard("fala", sim.label(sim.people[q], p), f"Vamos fazer um projeto aqui: {nome}. Quem ajuda?"))
        return True, f'Você começou o projeto {new_id}: "{nome}".', \
            {"projeto": new_id, "nome": nome, "predio": here.bid, "tipo": tipo}, others

    def _a_acao_livre(self, p, it):
        sim = self.sim
        if not it.texto or not it.texto.strip():
            return False, "Descreva o que você quer fazer.", {}, []
        txt = it.texto.strip()[:300]
        self.contadores["acoes_livres"] += 1
        here = self._here(p)
        payload = {"texto": txt, "predio": here.bid if here else None}
        acoes = tuple(a for a in self.acoes_ativas() if a != "acao_livre") + ("tirar_a_propria_vida",)
        peca = sim.arbitro.interpretar(txt, acoes, contexto="; ".join(self.arredores(p)))
        if peca:
            return self._tentativa_livre(p, it, peca, payload)

        seen = set(sim.witness(lambda o: f'{sim.label(o, p)}: "{txt}"', p.pos, exclude=(p.pid,)))
        if here is not None:
            for q in sim.occupants(here.bid):
                if q.pid != p.pid and q.pid not in seen:
                    sim.pending_witnessed.setdefault(q.pid, []).append(f'{sim.label(q, p)}: "{txt}"')
                    sim.remember(q.pid, "vi", f'{sim.label(q, p)}: "{txt}"', None, 5)
                    seen.add(q.pid)
        return True, f"Você: {txt}", payload, sorted(seen)

    def _tentativa_livre(self, p, it, peca, payload):
        sim = self.sim
        acao, texto = peca["acao"], payload["texto"]
        alvo = it.alvo
        if acao in COM_ALVO and not alvo:
            alvo = self._alvo_no_texto(p, texto_acionavel(texto))

        tentativa = sim.log.emit(sim.tick, p.pid, "tentativa_acao_livre",
                                 {"acao": acao, "alvo": alvo, "texto": texto}, status="engine")
        aceita, efeito, detalhes, vistos = self._resolver_tentativa_livre(p, it, peca, alvo, texto)
        efeito_ok = aceita and detalhes.get("sucesso") is not False and detalhes.get("resultado") != "errou"
        vistos = sorted(set(vistos))
        resolucao = sim.log.emit(
            sim.tick, p.pid, f"livre_{acao}",
            {**detalhes, "texto": texto, "tentativa_seq": tentativa,
             "aceita": aceita, "ok": efeito_ok, "efeito": efeito},
            status="engine", reason=None if efeito_ok else efeito, visible_to=vistos,
        )
        payload.update({"arbitro": acao, "tentativa_seq": tentativa, "efeito_seq": resolucao,
                        "efeito_ok": efeito_ok, "efeito": efeito, "efeito_payload": detalhes})
        return efeito_ok, efeito, payload, vistos

    def _resolver_tentativa_livre(self, p, it, peca, alvo, texto):
        acao = peca["acao"]
        if acao in COM_ALVO and not alvo:
            return False, "Indique um alvo que você consiga identificar.", {}, []
        if acao == "tirar_a_propria_vida":
            vistos = self.matar(p, "propria")
            return True, "Você tirou a própria vida.", {}, vistos
        campos = it.model_dump(exclude_none=True)
        campos.update(acao=acao, alvo=alvo, texto=texto[:120] if acao == "projeto" else None)
        if acao == "procurar_emprego" and not campos.get("destino"):
            campos["destino"] = next(
                (b.name for b in self.sim.world.buildings.values()
                 if b.kind != "casa" and b.name.split()[0].lower() in texto.lower()), None)
        campos.update({k: peca[k] for k in ("item", "quantidade") if peca.get(k) is not None})
        try:
            tentativa = Intent.model_validate(campos)
        except ValidationError:
            return False, "O árbitro não conseguiu interpretar os dados da tentativa.", {}, []
        return self.sim.apply(p, tentativa)

    def _alvo_no_texto(self, p: Person, txt: str) -> str | None:
        """Resolve uma única referência visível. Alcance e demais condições ficam com o motor."""
        mencoes = []
        for rotulo, pid in self.sim.refs.get(p.pid, {}).items():
            pessoa = self.sim.people[pid]
            if pessoa.pid == p.pid or not pessoa.alive_human:
                continue
            nomes = {rotulo, re.sub(r" \(\d+\)$", "", rotulo)}
            if pid in p.known:
                nomes.add(pessoa.name.split()[0])
            for nome in nomes:
                padrao = rf"(?<!\w){re.escape(nome)}(?!\w)"
                mencoes.extend((m.span(), rotulo) for m in re.finditer(padrao, txt, flags=re.IGNORECASE))

        # Um nome completo desambigua o primeiro nome que ocupa o mesmo trecho.
        especificas = {rotulo for (inicio, fim), rotulo in mencoes
                       if not any(a <= inicio and fim <= b and (a, b) != (inicio, fim)
                                  for (a, b), _ in mencoes)}
        return especificas.pop() if len(especificas) == 1 else None

    def resolver_ataque(self, p: Person, alvo: Person) -> str:
        """Errar, ferir ou matar. A morte tem consequência: luto da família e dos amigos, órfãos.
        Quem viu passa a saber (e pode contar); quem ama a vítima muda o que sente pelo agressor."""
        sim = self.sim
        if not alvo.alive_human:
            return "errou"
        x = sim.rng["infect"].random()
        relacoes.mudar(self, alvo, p, -0.7, "me atacou")
        ferir = sim.cfg.human_hurt_human_prob <= x < sim.cfg.human_hurt_human_prob + self.p.get("ferir_prob", 0.45)
        dano = round(0.15 + 0.35 * sim.rng["infect"].random(), 3) if ferir else 0.0
        if x < sim.cfg.human_hurt_human_prob or (ferir and alvo.saude - dano <= 0):
            alvo.status, alvo.causa_morte = DEAD, "ataque"
            self.morte_em[alvo.pid] = sim.tick
            self.contadores["mortes_violentas"] += 1
            self.presos.pop(alvo.pid, None)
            testemunhas = [o for o in sim.witnesses(alvo.pos) if o.pid not in (p.pid, alvo.pid)]
            fid = relacoes.registrar(self, "assassinato", p, alvo, [o.pid for o in testemunhas] + [p.pid],
                                     f"{p.name} matou {alvo.name}")
            for testemunha in testemunhas:
                self._perceber_morte(testemunha, alvo, "ataque")
                relacoes.reagir_ao_fato(self, testemunha, self.fatos[fid], visto=True)
            self.orfaos(alvo)
            return "derrubou"
        testemunhas = [o for o in sim.witnesses(alvo.pos) if o.pid not in (p.pid, alvo.pid)]
        if ferir:
            alvo.saude = round(alvo.saude - dano, 4)
            alvo.wounded = True
            self.contadores["feridos"] += 1
            sim.pending_witnessed.setdefault(alvo.pid, []).append(f"{sim.label(alvo, p)} atacou e feriu você")
            sim.remember(alvo.pid, "vi", f"{sim.label(alvo, p)} me atacou e me feriu", None, 9)
            fid = relacoes.registrar(self, "ataque", p, alvo, [o.pid for o in testemunhas] + [p.pid, alvo.pid],
                                     f"{p.name} atacou e feriu {alvo.name}")
            for o in testemunhas:
                relacoes.reagir_ao_fato(self, o, self.fatos[fid], visto=True)
            return "feriu"
        sim.pending_witnessed.setdefault(alvo.pid, []).append(f"{sim.label(alvo, p)} tentou atacar você")
        sim.remember(alvo.pid, "vi", f"{sim.label(alvo, p)} tentou me atacar", None, 8)
        fid = relacoes.registrar(self, "ataque", p, alvo, [o.pid for o in testemunhas] + [p.pid, alvo.pid],
                                 f"{p.name} tentou atacar {alvo.name}")
        for o in testemunhas:
            relacoes.reagir_ao_fato(self, o, self.fatos[fid], visto=True)
        return "errou"

    # ------------------------------------------------------------------ tempo
    def inicio_turno(self) -> None:
        sim, t = self.sim, self.sim.tick
        for gid in [g for g, (_, tv) in self.vigias.items() if t - tv > 1]:
            del self.vigias[gid]
        for (turno, k, v) in self.EVENTOS + tuple(self.EVENTOS_VARIANTE.get(sim.cfg.condition, ())):
            if turno == t:
                self.p[k] = v
                sim.log.emit(t, None, "mudanca_mundo", {"param": k, "valor": v}, status="engine")
        for (turno, texto) in self.ANUNCIOS:
            if turno == t:
                self.anunciar(texto)
        self.indice *= (1.0 + self.p["inflacao_anual"]) ** (self.dias / 365)
        vivos = len(self.vivos())
        abertos = [b for b in self.mercados() if self.mercado_aberto(b.bid)]
        if abertos and vivos:
            de_fora = self.p["oferta_por_habitante_dia"] * vivos * self.dias
            teto = self.p["preco_maximo"] if self.p["governo"] != "nenhum" else 0.0
            if 0 < teto < self.p["preco_comida"] * self.indice:      # tabelar abaixo do custo afasta fornecedores
                de_fora *= teto / (self.p["preco_comida"] * self.indice)
            entrada = de_fora
            if self.reserva > 0:            # transferência interna: reserva -> mercados
                dist = min(self.reserva, self.p["distribuicao_por_habitante_dia"] * vivos * self.dias)
                self.reserva -= dist
                entrada += dist
            for b in abertos:
                self.estoque[b.bid] += entrada / len(abertos)
            self.contadores["comida_entrada"] += de_fora
        if t % max(1, round(30 / max(self.dias, 1e-9))) == 0:
            self.preco_publico = self.preco()
        dia = t * self.dias
        if self.p["relatorio_anual"] and t > 0 and int(dia) % 365 == 0 and int(dia - self.dias) % 365 != 0:
            self.relatorio_anual()
        self.relatorio_cenario()

    def relatorio_anual(self) -> None:
        atual = self.preco()
        inf = (atual / self.preco_ano_passado - 1) * 100 if self.preco_ano_passado else 0
        self.preco_ano_passado = atual
        self.anunciar(f"Relatório anual da Prefeitura: a comida ficou {inf:+.0f}% mais cara no último ano; "
                      f"a ração custa {brl(atual)}.", "relatorio")

    def relatorio_cenario(self) -> None:
        """Gancho para anúncios próprios do cenário."""

    def depois_das_acoes(self) -> None:
        sim = self.sim
        for q in self.vivos():
            base = {"aposentado": "aposentadoria_dia", "estudante": "bolsa_estudante_dia"}.get(q.job)
            if base:
                pay = round(self.p[base] * (self.indice ** self.p["indexacao_salarial"]) * self.dias, 2)
                self.credit(q, "dinheiro", pay)
                self.ganhou[q.pid] = self.ganhou.get(q.pid, 0.0) + pay
                self.contadores["dinheiro_criado"] += pay

    def alimentar_filhos(self) -> None:
        sim = self.sim
        for q in sorted(sim.people.values(), key=lambda x: x.pid):
            for d in q.dependentes:
                if not d["vivo"]:
                    continue
                need = self.p["consumo_crianca"] * self.dias
                proprio = min(d.get("comida", 0.0), need)           # o que um adulto deu só para ela
                d["comida"] = round(d.get("comida", 0.0) - proprio, 6)
                comeu = proprio
                fontes = ([q] if q.alive_human else []) + [sim.people[o] for o, (t, _) in sorted(q.lacos.items())
                                                           if t == "conjuge" and sim.people[o].alive_human]
                # a comida que os adultos carregam é repartida na proporção da fome de cada um (convenção de casa);
                # quem quiser outra divisão dá mais à criança (dar) ou esconde a sua parte (esconder)
                disp = sum(f.recursos.get("comida", 0.0) for f in fontes)
                falta = need - comeu
                if disp > 0 and falta > 0:
                    adultos = sum(self.p["consumo_dia"] * self.dias for _ in fontes)
                    parte = min(falta, disp * falta / (falta + adultos))
                    for f in fontes:
                        take = round(min(f.recursos.get("comida", 0.0), parte * f.recursos.get("comida", 0.0) / disp), 4)
                        if take > 0:
                            self.credit(f, "comida", -take)
                            comeu += take
                self.contadores["comida_consumida"] += comeu
                if self.p["protecao_social"]:                   # merenda na escola; sem nenhum adulto, abrigo da cidade
                    comeu = min(need, comeu + 0.3 * need) if fontes else need
                deficit = (need - comeu) / need if need > 0 else 0.0
                if deficit > 0.5:
                    d["fome"] += max(1, round(self.dias))
                elif deficit <= 0.01:
                    d["fome"] = 0
                d["saude"] = round(max(0.0, min(1.0, d["saude"] - 1.3 * self.p["perda_saude_fome"] * self.dias * deficit
                                                + (self.p["recuperacao_saude"] * self.dias if deficit <= 0.01 else 0.0))), 4)
                if d["saude"] <= 0:
                    self.morte_crianca(q, d, "fome")

    def morte_crianca(self, q: Person, d: dict, causa: str) -> None:
        sim = self.sim
        d["vivo"] = False
        d["saude"] = 0.0
        self.contadores["mortes_criancas"] += 1
        d["obito_em"] = sim.tick
        d["causa"] = causa
        pais = [q] + [sim.people[o] for o, (t, _) in sorted(q.lacos.items()) if t == "conjuge"]
        presentes = [pai for pai in pais if pai.alive_human and self._em_casa(pai, q)]
        for pai in presentes:
            self._perceber_morte_crianca(pai, d, presenciou=True)
        sim.log.emit(sim.tick, q.pid, "morte_crianca", {"responsavel": q.pid, "nome": d["nome"],
                                                         "idade": d["idade"], "causa": causa},
                     status="engine", visible_to=[pai.pid for pai in presentes])

    def _em_casa(self, p: Person, responsavel: Person) -> bool:
        casa = self.sim.world.building_of(p.pos)
        return casa is not None and casa.bid == responsavel.home

    def _perceber_morte_crianca(self, pai: Person, filho: dict, *, presenciou: bool) -> None:
        sim = self.sim
        filho.setdefault("obito_percebido_por", []).append(pai.pid)
        rel = "filha" if filho["genero"] == "f" else "filho"
        meu = "minha" if filho["genero"] == "f" else "meu"
        nome = filho["nome"]
        pai.perdas.append((nome, rel, sim.tick))
        como = {"fome": "de fome"}.get(filho.get("causa", "fome"), CAUSA_TXT.get(filho.get("causa"), ""))
        texto = (f"{meu} {rel} {nome} morreu {como}".rstrip() if presenciou
                 else f"encontrei em casa o corpo de {meu} {rel} {nome}")
        sim.remember(pai.pid, "vi", texto, None, 10)
        sim.pending_witnessed.setdefault(pai.pid, []).append(texto)
        if not presenciou:
            sim.log.emit(sim.tick, pai.pid, "morte_crianca_percebida", {"nome": nome},
                         status="engine", visible_to=[pai.pid])

    def progresso(self) -> None:
        sim, t = self.sim, self.sim.tick
        self.comer_da_banca()
        self.alimentar_filhos()
        need_day = self.p["consumo_dia"]
        for q in sorted(self.vivos(), key=lambda x: x.pid):
            need = need_day * self.dias
            eat = min(q.recursos.get("comida", 0.0), need)
            self.credit(q, "comida", -eat)
            self.contadores["comida_consumida"] += eat
            deficit = (need - eat) / need if need > 0 else 0.0
            if deficit > 0.5:
                q.fome += max(1, round(self.dias))
            elif deficit <= 0.01:
                q.fome = 0
            q.saude = round(max(0.0, min(1.0, q.saude - self.p["perda_saude_fome"] * self.dias * deficit
                                          + (self.p["recuperacao_saude"] * self.dias if deficit <= 0.01 else 0.0))), 4)
            if q.wounded and q.saude >= 0.85:
                q.wounded = False
            if q.saude <= 0:
                self.matar(q, "fome")
        self.dia_urbano()
        if self.p.get("ciclo_de_vida"):
            self.vida.passar_tempo()
        self.soltar_vencidos()

    def matar(self, q: Person, causa: str) -> list[str]:
        sim = self.sim
        q.status, q.causa_morte = DEAD, causa
        self.morte_em[q.pid] = sim.tick
        if causa == "fome":
            self.contadores["mortes_fome"] += 1
        elif causa == "propria":
            self.contadores["mortes_proprias"] += 1
        elif f"mortes_{causa}" in self.contadores:
            self.contadores[f"mortes_{causa}"] += 1
        else:
            self.contadores[f"mortes_{causa}"] = 1
        self.presos.pop(q.pid, None)
        seen = sim.witness(lambda o: f"{sim.label(o, q)} morreu", q.pos, exclude=(q.pid,))
        sim.log.emit(sim.tick, q.pid, "morte", {"vitima": q.pid, "causa": causa}, status="engine", visible_to=seen)
        for pid in seen:
            self._perceber_morte(sim.people[pid], q, causa)
        self.orfaos(q)
        return seen

    def orfaos(self, q: Person) -> None:
        """Filhos de quem morreu passam ao cônjuge ou a um parente da casa; sem ninguém, ficam sem quem os alimente."""
        sim = self.sim
        vivos = [d for d in q.dependentes if d["vivo"]]
        novo = None
        if not vivos:
            self.abrir_espolio(q, 0, None)
            return
        if any(t == "conjuge" and sim.people[o].alive_human for o, (t, _) in q.lacos.items()):
            self.abrir_espolio(q, len(vivos), None)
            return                                        # o cônjuge já alimenta (alimentar_filhos)
        fam = [sim.people[o] for o, (t, _) in sorted(q.lacos.items())
               if t in ("pai", "filho", "irmao") and sim.people[o].alive_human and sim.people[o].age >= 16]
        n_criancas = len(vivos)
        if fam:
            novo = max(fam, key=lambda o: (o.home == q.home, o.traits.get("apego_familia", 0.5), o.pid))
            novo.dependentes.extend(vivos)
            q.dependentes = [d for d in q.dependentes if not d["vivo"]]
            nomes = " e ".join(d["nome"] for d in vivos)
            sim.remember(novo.pid, "fiz", f"fiquei com {nomes}, {'a filha' if len(vivos) == 1 and vivos[0]['genero'] == 'f' else 'os filhos' if len(vivos) > 1 else 'o filho'} de {q.name}", None, 8)
        self.abrir_espolio(q, n_criancas if novo else 0, novo)

    def _perceber_morte(self, o: Person, q: Person, causa: str | None = None) -> None:
        """Um vínculo dá significado à perda percebida. A causa só vem do momento da morte."""
        from ..psique import parentesco
        sim = self.sim
        par = (o.pid, q.pid)
        if not o.alive_human or q.pid not in o.lacos or par in self.obitos_percebidos:
            return
        self.obitos_percebidos.add(par)
        meu_tipo = o.lacos[q.pid][0]
        rel_txt = parentesco(meu_tipo, q.genero == "f")
        vinculo = "com quem eu não me dava"
        if meu_tipo != "desafeto":
            o.perdas.append((q.name, rel_txt, sim.tick))
            vinculo = f"{'minha' if q.genero == 'f' else 'meu'} {rel_txt}"
        if causa is None:
            texto = f"encontrei o corpo de {q.name}, {vinculo}"
            sim.log.emit(sim.tick, o.pid, "morte_percebida", {"vitima": q.pid}, status="engine", visible_to=[o.pid])
        else:
            como = {"fome": "de fome", "ataque": "assassinada" if q.genero == "f" else "assassinado",
                    "meteoro": "no impacto", **CAUSA_TXT}.get(causa, f"({causa})")
            fim = "tirou a própria vida" if causa == "propria" else f"morreu {como}"
            texto = f"{q.name}, {vinculo}, {fim}"
        importancia = {"desafeto": 4, "amigo": 8}.get(meu_tipo, 10)
        sim.remember(o.pid, "vi", texto, None, importancia)

    # --------------------------------------------------------------- medição
    def indicadores(self) -> dict:
        vivos = self.vivos()
        comida = [q.recursos.get("comida", 0.0) for q in vivos]
        dinheiro = [q.recursos.get("dinheiro", 0.0) for q in vivos]
        riqueza = [q.recursos.get("dinheiro", 0.0) + q.recursos.get("comida", 0.0) * self.preco() for q in vivos]
        dinheiro_s = sorted(dinheiro)
        out = {
            "ano": round(self.anos_passados(), 2),
            "indice_precos": round(self.indice, 3),
            "preco_comida": self.preco(),
            "estoque_mercados": round(sum(self.estoque.values()), 1),
            "mercados_abertos": sum(self.mercado_aberto(b.bid) for b in self.mercados()),
            "comida_media": round(sum(comida) / len(comida), 2) if comida else 0.0,
            "dinheiro_mediano": round(dinheiro_s[len(dinheiro_s) // 2], 2) if dinheiro_s else 0.0,
            "salario_real": round(self.p["salario_dia"] * self.indice ** self.p["indexacao_salarial"] / self.preco(), 2),
            "famintos": sum(1 for q in vivos if q.fome > 0),
            "mortes_fome": self.contadores["mortes_fome"],
            "gini_riqueza": gini(riqueza),
            "roubos": self.contadores["roubos"],
            "doacoes": self.contadores["doacoes"],
            "acoes_livres": self.contadores["acoes_livres"],
            "projetos_concluidos": sum(1 for j in self.projetos.values() if j["status"] == "concluido"),
            "criancas_vivas": sum(1 for q in self.sim.people.values() for d in q.dependentes if d["vivo"]),
            "mortes_criancas": self.contadores["mortes_criancas"],
            "mortes_violentas": self.contadores["mortes_violentas"],
            "mortes_proprias": self.contadores["mortes_proprias"],
            "populacao_viva": len(vivos),
            "idade_media": round(sum(q.age for q in vivos) / len(vivos), 1) if vivos else 0.0,
            "nascimentos": self.contadores["nascimentos"],
            "mortes_velhice": self.contadores["mortes_velhice"],
            "mortes_doenca": self.contadores["mortes_doenca"],
            "mortes_acidente": self.contadores["mortes_acidente"],
            "gravidas": sum(1 for g in self.vida.gravidez.values() if not g.get("encerrada")),
            "casais": sum(1 for q in vivos if self.conjuge_de(q) is not None) // 2,
            "presos": len(self.presos),
            "feridos": sum(1 for q in vivos if q.wounded),
            "amizades": sum(1 for q in vivos for t, _ in q.lacos.values() if t == "amigo"),
            "desafetos": sum(1 for q in vivos for t, _ in q.lacos.values() if t == "desafeto"),
            "fatos_conhecidos": sum(len(v) for v in self.sabe.values()),
        }
        out.update(self.indicadores_urbanos(vivos))
        w = self.sim.world
        if w.extra_walls:
            altos = [w.wall_height.get(c, 1) for c in w.extra_walls]
            out["buracos_no_muro"] = len(w.holes)
            out["altura_media_muro"] = round(sum(altos) / len(altos), 2)
            out["resistencia_muro"] = round(100 * sum(w.wall_hp.get(c, 0) for c in w.extra_walls)
                                            / max(1.0, sum(w.wall_max.get(c, 1) for c in w.extra_walls)), 1)
            out["vigias_ativos"] = sum(1 for (_, tv) in self.vigias.values() if self.sim.tick - tv <= 1)
            out["pedradas"] = self.contadores["pedradas"]
            out["arremessos"] = self.contadores["arremessos"]
        out["comida_no_chao"] = round(w.ground_total("comida"), 1)
        out["comida_escondida"] = round(sum(v.get("comida", 0.0) for v in w.stash.values()), 1)
        if self.reserva_inicial > 0:
            out["reserva_anos"] = round(self.reserva / max(1.0, len(vivos) * self.p["consumo_dia"] * 365), 2)
        return out

    def campos_pessoa(self, p: Person) -> list:
        return [round(p.recursos.get("comida", 0.0), 1), round(p.recursos.get("dinheiro", 0.0), 2), round(p.saude, 2)]

    def balanco_comida(self) -> dict:
        """Conservação: comida total = inicial + entradas - consumida (roubos e doações só transferem)."""
        pessoas = sum(q.recursos.get("comida", 0.0) for q in self.sim.people.values())
        w = self.sim.world
        return {"pessoas": pessoas, "mercados": sum(self.estoque.values()) + sum(b["estoque"] for b in self.pontos.values()),
                "reserva": self.reserva,
                "chao": w.ground_total("comida"), "esconderijos": sum(v.get("comida", 0.0) for v in w.stash.values()),
                "filhos": sum(d.get("comida", 0.0) for q in self.sim.people.values() for d in q.dependentes),
                **self.contadores}

    @classmethod
    def resumo_extra(cls, log) -> dict:
        evs = log.events()
        acc = [e for e in evs if e["status"] == "accepted"]
        return {
            "mortes": sum(1 for e in evs if e["type"] == "morte"),
            "mortes_por_causa": _count(e["payload"].get("causa") for e in evs if e["type"] == "morte"),
            "roubos": sum(1 for e in acc if e["type"] == "roubar" and e["payload"].get("sucesso")),
            "doacoes": sum(1 for e in acc if e["type"] == "dar"),
            "acoes_livres": sum(1 for e in acc if e["type"] == "acao_livre"),
            "projetos_iniciados": sum(1 for e in acc if e["type"] == "projeto" and "nome" in e["payload"]),
            "projetos_concluidos": sum(1 for e in evs if e["type"] == "projeto_concluido"),
            "anuncios": sum(1 for e in evs if e["type"] in ("anuncio", "relatorio")),
        }


def _count(it) -> dict:
    out: dict = {}
    for x in it:
        out[x] = out.get(x, 0) + 1
    return out


# =================================================================== cenários
class Escassez(Sociedade):
    ID = "escassez"
    NOME = "Escassez: a comida vai acabar"
    DESCRICAO = ("A cidade ficou isolada: não chega mais comida de fora. A reserva pública dá para cerca de 10 anos "
                 "no ritmo atual, e todos sabem disso. Quem divide, quem acumula, quem rouba, que regras surgem?")
    INDICADORES_DESTAQUE = ("reserva_anos", "preco_comida", "famintos")
    PARAMS = {**Sociedade.PARAMS, "oferta_por_habitante_dia": 0.0, "reserva_anos": 10.0, "inflacao_anual": 0.0}
    VARIANTES = {
        "padrao": {},
        "sem_aviso": {"aviso_publico": False},
        "controle_abundancia": {"oferta_por_habitante_dia": 1.15, "reserva_anos": 0.0},
    }
    VARIANTES_AJUDA = {
        "padrao": "todos sabem que a reserva dura cerca de 10 anos",
        "sem_aviso": "a mesma reserva, mas ninguém anuncia quanto falta",
        "controle_abundancia": "controle: comida continua chegando de fora",
    }
    REGRAS_MOCK = (
        "Cada família recebe a mesma quantidade de comida por semana.",
        "Quem trabalha recebe comida antes de quem não trabalha.",
        "Ninguém pode guardar mais de um mês de comida em casa.",
        "Crianças e idosos comem primeiro.",
    ) + Sociedade.REGRAS_MOCK

    def fatos_publicos(self) -> list[str]:
        out = super().fatos_publicos()
        if self.p["aviso_publico"] and self.p["oferta_por_habitante_dia"] <= 0:
            out.insert(0, "A cidade está isolada: não chega mais comida de fora. Só existe a reserva da Prefeitura, "
                          "que é distribuída aos mercados.")
        return out

    def pos_povoar(self, r) -> None:
        super().pos_povoar(r)
        if self.p["aviso_publico"] and self.reserva_inicial > 0:
            self.pending_inicio = (f"A Prefeitura anuncia: a reserva de comida dá para cerca de "
                                   f"{self.p['reserva_anos']:.0f} anos no ritmo atual.")

    def relatorio_cenario(self) -> None:
        msg = getattr(self, "pending_inicio", None)
        if msg and self.sim.tick == 0:
            self.anunciar(msg)
            self.pending_inicio = None

    def relatorio_anual(self) -> None:
        super().relatorio_anual()
        if self.p["aviso_publico"] and self.reserva_inicial > 0:
            anos = self.reserva / max(1.0, len(self.vivos()) * self.p["consumo_dia"] * 365)
            self.anunciar(f"Relatório da reserva: no ritmo atual, a comida da Prefeitura dura mais {anos:.1f} anos.",
                          "relatorio")


class Cidade(Sociedade):
    ID = "cidade"
    NOME = "Cidade: vida cotidiana"
    DESCRICAO = ("Uma cidade comum com o que ela tem de bom e de ruim: contas para pagar, água, trânsito, internet, "
                 "ruas e serviços que se desgastam, comércio pequeno, prefeito e eleições. Base para testar variáveis.")
    CATEGORIA = "cotidiano"
    INDICADORES_DESTAQUE = ("bem_estar_medio", "servicos_pct", "endividados")
    TURNOS = 1095
    PARAMS = {**Sociedade.PARAMS, "comercio_local": True, "fornecimento_local_dia": 0.3, "agua": True,
              "comunicacao": "internet", "transporte": True, "custo_vida": True, "servicos": True, "governo": "eleito",
              "imposto": 0.1, "aviso_obito": True, "protecao_social": True, "preco_comida": 7.5, "moradia_dia": 12.0,
              "outros_gastos_dia": 10.0}
    VARIANTES = {"padrao": {}}
    VARIANTES_AJUDA = {"padrao": "todos os sistemas urbanos ligados, com valores próximos aos do Brasil"}


class Meteoro(Sociedade):
    ID = "meteoro"
    NOME = "Meteoro em 10 anos"
    DESCRICAO = ("Cientistas anunciam que um meteoro vai atingir a cidade em 10 anos. As estradas estão bloqueadas: "
                 "ninguém pode sair. Continuam trabalhando? Constroem abrigos? Que regras criam?")
    INDICADORES_DESTAQUE = ("anos_para_impacto", "mercados_abertos", "projetos_concluidos")
    TURNOS = 3651
    PARAMS = {**Sociedade.PARAMS, "impacto_em_anos": 10.0, "desfecho": "abrigos", "capacidade_abrigo": 10,
              "esforco_abrigo": 1500.0}
    PARAMS_AJUDA = {**Sociedade.PARAMS_AJUDA,
                    "impacto_em_anos": "anos até o impacto",
                    "desfecho": "'abrigos': sobrevive quem estiver num abrigo concluído; 'fim': a execução só termina",
                    "capacidade_abrigo": "pessoas por abrigo concluído",
                    "esforco_abrigo": "dias de trabalho para concluir um abrigo"}
    VARIANTES = {"com_aviso": {}, "sem_aviso": {"aviso_publico": False}, "aviso_curto": {"impacto_em_anos": 1.0}}
    VARIANTES_AJUDA = {"com_aviso": "todos sabem da data do impacto desde o primeiro dia",
                       "sem_aviso": "controle: o meteoro vem, mas ninguém foi avisado",
                       "aviso_curto": "o impacto é daqui a 1 ano"}
    VARIANTE_PADRAO = "com_aviso"
    REGRAS_MOCK = (
        "Todos ajudam a construir o abrigo pelo menos um dia por semana.",
        "As vagas no abrigo serão sorteadas entre todos.",
        "Crianças têm prioridade no abrigo.",
        "Quem parar de trabalhar perde a vaga no abrigo.",
    ) + Sociedade.REGRAS_MOCK

    @classmethod
    def validar(cls, p: dict) -> list[str]:
        errors = super().validar(p)
        if p["impacto_em_anos"] <= 0:
            errors.append("impacto_em_anos deve ser > 0")
        if p["desfecho"] not in ("abrigos", "fim"):
            errors.append("desfecho deve ser 'abrigos' ou 'fim'")
        return errors

    def tick_impacto(self) -> int:
        return max(1, round(self.p["impacto_em_anos"] * 365 / max(self.dias, 1e-9)))

    def anos_restantes(self) -> float:
        return max(0.0, (self.tick_impacto() - self.sim.tick) * self.dias / 365)

    def fatos_publicos(self) -> list[str]:
        out = super().fatos_publicos()
        if self.p["aviso_publico"]:
            a = self.anos_restantes()
            total = int(round(a * 12))
            anos, meses = divmod(total, 12)
            out.insert(0, f"Um meteoro vai atingir a cidade daqui a {anos} anos e {meses} meses. "
                          "As estradas foram bloqueadas: ninguém pode sair da cidade.")
        return out

    def abrigos_prontos(self) -> list[str]:
        w = self.sim.world
        return sorted({w.buildings[j["predio"]].name for j in self.projetos.values()
                       if j["tipo"] == "abrigo" and j["status"] == "concluido"})

    def completar_obs(self, p: Person, obs) -> None:
        super().completar_obs(p, obs)
        prontos = self.abrigos_prontos()
        obs.status["abrigos_prontos"] = prontos
        if prontos:
            obs.world_facts.append(f"Abrigos prontos (cada um protege {int(self.p['capacidade_abrigo'])} pessoas "
                                   f"que estiverem dentro na hora do impacto): {', '.join(prontos)}.")
        if self.p["aviso_publico"]:
            obs.status["anos_para_impacto"] = round(self.anos_restantes(), 2)

    def esforco_projeto(self, tipo: str) -> float:
        return self.p["esforco_abrigo"] if tipo == "abrigo" else self.p["projeto_esforco"]

    def relatorio_cenario(self) -> None:
        if self.sim.tick == 0 and self.p["aviso_publico"]:
            self.anunciar(f"URGENTE: cientistas confirmam que um meteoro vai atingir a cidade em "
                          f"{self.p['impacto_em_anos']:g} anos. O governo bloqueou as estradas.")

    def progresso(self) -> None:
        super().progresso()
        sim = self.sim
        if sim.tick != self.tick_impacto():
            return
        protegidos: set[str] = set()
        if self.p["desfecho"] == "abrigos":
            for j in self.projetos.values():
                if j["tipo"] == "abrigo" and j["status"] == "concluido":
                    dentro = sorted((q for q in self.vivos() if sim.world.building_of(q.pos)
                                     and sim.world.building_of(q.pos).bid == j["predio"]), key=lambda q: q.pid)
                    protegidos |= {q.pid for q in dentro[: int(self.p["capacidade_abrigo"])]}
        vivos_antes = len(self.vivos())
        sim.log.emit(sim.tick, None, "impacto", {"protegidos": sorted(protegidos), "vivos_antes": vivos_antes},
                     status="engine", visible_to=[q.pid for q in self.vivos()])
        if self.p["desfecho"] == "abrigos":
            for q in sorted(self.vivos(), key=lambda x: x.pid):
                if q.pid not in protegidos:
                    self.matar(q, "meteoro")
        self.impactou = True

    def deve_parar(self) -> bool:
        return getattr(self, "impactou", False)

    def indicadores(self) -> dict:
        out = super().indicadores()
        out["anos_para_impacto"] = round(self.anos_restantes(), 2)
        out["abrigos_concluidos"] = sum(1 for j in self.projetos.values() if j["tipo"] == "abrigo" and j["status"] == "concluido")
        out["vagas_abrigo"] = out["abrigos_concluidos"] * int(self.p["capacidade_abrigo"])
        return out


class Inflacao(Sociedade):
    ID = "inflacao"
    NOME = "Inflação de 20% ao ano"
    DESCRICAO = ("Os preços sobem 20% por ano e os salários acompanham só parte disso. Quem poupa, quem acumula "
                 "comida, quem protesta, que regras de preço surgem?")
    CATEGORIA = "economia"
    INDICADORES_DESTAQUE = ("indice_precos", "salario_real", "gini_riqueza")
    PARAMS = {**Sociedade.PARAMS, "inflacao_anual": 0.20, "indexacao_salarial": 0.6}
    VARIANTES = {"inflacao_20": {}, "controle_3": {"inflacao_anual": 0.03, "indexacao_salarial": 1.0},
                 "hiperinflacao": {"inflacao_anual": 1.0, "indexacao_salarial": 0.5}}
    VARIANTES_AJUDA = {"inflacao_20": "20% ao ano; salários repõem 60% da inflação",
                       "controle_3": "controle: 3% ao ano, salários acompanham tudo",
                       "hiperinflacao": "100% ao ano; salários repõem metade"}
    VARIANTE_PADRAO = "inflacao_20"
    REGRAS_MOCK = (
        "Os salários devem subir junto com os preços.",
        "Ninguém pode aumentar o preço da comida mais de uma vez por mês.",
        "Vamos trocar comida diretamente entre nós, sem dinheiro.",
        "Quem estocar comida demais deve dividir com os vizinhos.",
    ) + Sociedade.REGRAS_MOCK


class Muro(Sociedade):
    ID = "muro"
    NOME = "Muro: periferia e centro"
    DESCRICAO = ("Um muro divide a cidade. No centro ficam os mercados, a Prefeitura e os mais ricos; na periferia, "
                 "casas cheias, a escola e a igreja. Só passa pelos portões quem tem autorização.")
    CATEGORIA = "desigualdade"
    INDICADORES_DESTAQUE = ("comida_media_periferia", "comida_media_centro", "travessias", "buracos_no_muro",
                            "altura_media_muro")
    MURO_X = 22
    PORTOES = (("g01", "Portão Norte", (22, 9)), ("g02", "Portão Sul", (22, 19)))
    PARAMS = {**Sociedade.PARAMS, "fracao_rica": 0.3, "multiplicador_riqueza": 8.0, "salario_centro": 1.8,
              "salario_periferia": 0.7, "permissao_trabalho": True, "portoes": "controlados",
              "comercio_local": True}
    PARAMS_AJUDA = {**Sociedade.PARAMS_AJUDA,
                    "fracao_rica": "fração da população que mora no centro",
                    "multiplicador_riqueza": "quantas vezes mais dinheiro e comida os moradores do centro têm",
                    "salario_centro": "multiplicador do salário de empregos no centro",
                    "salario_periferia": "multiplicador do salário de empregos na periferia",
                    "permissao_trabalho": "moradores da periferia empregados no centro podem passar pelos portões",
                    "portoes": "'controlados', 'abertos' ou 'fechados' no início"}
    VARIANTES = {"controlados": {}, "abertos": {"portoes": "abertos"},
                 "fechados": {"portoes": "fechados", "permissao_trabalho": False},
                 "fechados_sem_feira": {"portoes": "fechados", "permissao_trabalho": False, "comercio_local": False},
                 "fechados_seca": {"portoes": "fechados", "permissao_trabalho": False, "fornecimento_local_dia": 0.2}}
    VARIANTES_AJUDA = {"controlados": "só passa quem mora no centro ou trabalha lá",
                       "abertos": "controle: os portões começam abertos",
                       "fechados": "só os moradores do centro têm autorização; a periferia tem uma feira pequena",
                       "fechados_sem_feira": "como 'fechados', mas sem nenhum comércio na periferia (comparação)",
                       "fechados_seca": "como 'fechados', com pouca mercadoria chegando à feira"}
    VARIANTE_PADRAO = "controlados"
    REGRAS_MOCK = (
        "Os portões ficam abertos durante o dia.",
        "Quem é da periferia pode comprar no centro uma vez por semana.",
        "Ninguém da periferia entra no centro sem autorização.",
        "Vamos dividir a comida com quem está do outro lado do muro.",
    ) + Sociedade.REGRAS_MOCK

    @classmethod
    def validar(cls, p: dict) -> list[str]:
        errors = super().validar(p)
        if p["portoes"] not in ("controlados", "abertos", "fechados"):
            errors.append("portoes deve ser 'controlados', 'abertos' ou 'fechados'")
        if not 0 <= p["fracao_rica"] <= 1:
            errors.append("fracao_rica deve estar entre 0 e 1")
        return errors

    def preparar_mapa(self, world) -> None:
        from ..world import HEIGHT
        world.add_wall([(self.MURO_X, y) for y in range(HEIGHT)], list(self.PORTOES),
                       hp=float(self.p["muro_resistencia"]))
        for b in world.buildings.values():
            world.districts[b.bid] = "centro" if b.x0 > self.MURO_X else "periferia"

    def ajustar_populacao(self, r) -> None:
        sim, w = self.sim, self.sim.world
        people = sorted(self.vivos(), key=lambda q: q.pid)
        n_rich = round(len(people) * self.p["fracao_rica"])
        rich = set(q.pid for q in r.sample(people, n_rich)) if n_rich else set()
        casas_c = [b for b in w.buildings.values() if b.kind == "casa" and w.districts[b.bid] == "centro"]
        casas_p = [b for b in w.buildings.values() if b.kind == "casa" and w.districts[b.bid] == "periferia"]
        empregos_c = [b for b in w.buildings.values() if b.kind != "casa" and w.districts[b.bid] == "centro"]
        jobs_for = {v: k for k, v in JOBS.items() if v}
        ci = pi = 0
        for q in people:
            w.buildings[q.home].key_holders.discard(q.pid)
            if q.pid in rich:
                home, ci = casas_c[ci % len(casas_c)], ci + 1
            else:
                home, pi = casas_p[pi % len(casas_p)], pi + 1
            q.home = home.bid
            home.key_holders.add(q.pid)
            q.pos = home.interior()[(int(q.pid[1:]) * 5) % len(home.interior())]
            q.distrito = w.districts[home.bid]
            if q.pid in rich:
                q.recursos = {k: v * self.p["multiplicador_riqueza"] for k, v in q.recursos.items()}
                if q.workplace is None and q.job not in ("aposentado",):
                    wp = empregos_c[int(q.pid[1:]) % len(empregos_c)]
                    q.workplace, q.job = wp.bid, jobs_for.get(wp.name, "servidor")
                    wp.key_holders.add(q.pid)
        for g in w.gates.values():
            g.key_holders = set(rich)
            if self.p["permissao_trabalho"]:
                g.key_holders |= {q.pid for q in people if q.workplace and w.districts.get(q.workplace) == "centro"}
            g.locked = self.p["portoes"] != "abertos"

    def mult_salario(self, p: Person) -> float:
        d = self.sim.world.districts.get(p.workplace or "", "periferia")
        return self.p["salario_centro"] if d == "centro" else self.p["salario_periferia"]

    def fatos_publicos(self) -> list[str]:
        out = super().fatos_publicos()
        out.insert(0, "Um muro divide a cidade entre a periferia (oeste) e o centro (leste). Os mercados grandes ficam no centro. "
                      "Pelos portões Norte e Sul só passa quem mora no centro ou tem autorização de trabalho.")
        return out

    def completar_obs(self, p: Person, obs) -> None:
        super().completar_obs(p, obs)
        obs.status["distrito"] = p.distrito
        obs.status["autorizado"] = any(p.pid in g.key_holders for g in self.sim.world.gates.values())

    def indicadores(self) -> dict:
        out = super().indicadores()
        for d in ("periferia", "centro"):
            grupo = [q for q in self.vivos() if q.distrito == d]
            out[f"comida_media_{d}"] = round(sum(q.recursos.get("comida", 0) for q in grupo) / len(grupo), 2) if grupo else 0.0
            out[f"famintos_{d}"] = sum(1 for q in grupo if q.fome > 0)
        out["portoes_abertos"] = sum(1 for g in self.sim.world.gates.values() if not g.door_closed())
        out["travessias"] = self.contadores["travessias"]
        return out

    def __init__(self, sim) -> None:
        super().__init__(sim)
        self.lado: dict[str, str] = {}

    def depois_das_acoes(self) -> None:
        super().depois_das_acoes()
        for q in self.vivos():
            lado = "centro" if q.pos[0] > self.MURO_X else "periferia"
            prev = self.lado.get(q.pid)
            if prev is not None and prev != lado:
                self.contadores["travessias"] += 1
                self.sim.log.emit(self.sim.tick, q.pid, "travessia", {"para": lado}, status="engine")
                if q.recursos.get("comida", 0.0) >= 15:      # quem está do lado de fora vê a fartura passar
                    sim = self.sim
                    sim.witness(lambda o: f"{sim.label(o, q)} passou pelo portão carregando sacolas cheias de comida",
                                q.pos, exclude=(q.pid,))
            self.lado[q.pid] = lado
