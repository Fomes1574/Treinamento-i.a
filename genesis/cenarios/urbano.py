"""Camada urbana opcional da Sociedade: comércio pequeno, água, comunicação, transporte, custo de vida, serviços,
governo, jornada e bem-estar.

Cada sistema liga e desliga por parâmetro, então um cenário novo é uma combinação de valores (ver `cenarios/*.json`).
Desligado, o sistema não aparece para os habitantes nem muda nada na simulação.

Regra do projeto: aqui só há o MUNDO (quanto custa, quanto falta, o que quebra, o que se sabe). Usar menos água,
abrir uma banca, comprar carro, publicar, concorrer, decretar ou tomar o poder são ações que cada um escolhe ou não.

De onde vêm os números: `genesis/referencias.py` diz, para cada parâmetro, se é dado publicado (com fonte) ou hipótese.
Sorteios próprios (`"{semente}-urbano"`): ligar um sistema não embaralha os sorteios dos outros.
"""
from __future__ import annotations

import math
import random

from .. import relacoes as rel
from ..entities import JOBS, Person
from ..perception import Heard

ACOES_EMPREGO = ("procurar_emprego", "pedir_demissao", "aposentar")
ACOES_COMERCIO = ("abrir_comercio", "abastecer", "definir_preco")
ACOES_AGUA = ("usar_agua",)
ACOES_INTERNET = ("mensagem", "publicar")
ACOES_GOVERNO = ("candidatar", "votar_em", "decretar", "desviar", "renunciar", "tomar_poder")
ACOES_URBANO = ACOES_EMPREGO + ACOES_COMERCIO + ACOES_AGUA + ACOES_INTERNET + ACOES_GOVERNO

PARAMS_URBANO = {
    # trabalho
    "escolha_profissional": True,
    "vagas_por_local": 0,
    "jornada_horas": 8.0,
    "dias_trabalho_semana": 5,
    "rotina_no_mesmo_dia": True,
    # morte e família
    "heranca": True,
    "aviso_obito": False,
    "protecao_social": False,
    # comércio pequeno
    "comercio_local": False,
    "feirantes_iniciais": 1,
    "capital_feirante": 250.0,
    "margem_local": 0.3,
    "fornecimento_local_dia": 0.6,
    "preco_atacado": 0.7,
    # água
    "agua": False,
    "agua_consumo_base": 160.0,
    "agua_perdas": 0.395,
    "agua_captacao_dia": 290.0,
    "agua_reservatorio_dias": 120.0,
    "agua_nivel_inicial": 0.8,
    "agua_tarifa_m3": 5.38,
    "agua_elasticidade": -0.35,
    "agua_racionamento": 0.0,
    # comunicação
    "comunicacao": "radio",
    "acesso_internet": 0.89,
    # transporte
    "transporte": False,
    "domicilios_com_carro": 0.488,
    "onibus": True,
    "tarifa_onibus": 4.5,
    "custo_km_carro": 0.9,
    "preco_carro": 15000.0,
    "km_por_celula": 0.25,
    "capacidade_vias": 0.6,
    "mortes_transito_100mil": 17.5,
    # custo de vida
    "custo_vida": False,
    "moradia_dia": 8.0,
    "outros_gastos_dia": 6.0,
    # serviços públicos
    "servicos": False,
    "custo_servicos_dia": 4.0,
    "repasse_externo_dia": 2.0,
    # governo
    "governo": "nenhum",
    "imposto": 0.0,
    "mandato_dias": 1460,
    "auxilio_dia": 0.0,
    "preco_maximo": 0.0,
    # bem-estar (medida do observador)
    "peso_tempo_livre": 0.1,
}
AJUDA_URBANO = {
    "escolha_profissional": "emprego e aposentadoria são escolha da pessoa (desligado: automáticos na idade)",
    "vagas_por_local": "empregos por local de trabalho (0 = sem limite)",
    "jornada_horas": "horas de trabalho por dia; o salário acompanha (8 = salário normal)",
    "dias_trabalho_semana": "dias de trabalho por semana, de costume",
    "rotina_no_mesmo_dia": "ir e trabalhar, ou ir e fazer a compra, cabem no mesmo dia (turno); desligado, o caminho gasta o turno",
    "heranca": "dinheiro, comida e carro de quem morre passam à família quando ela sabe da morte",
    "aviso_obito": "a cidade avisa oficialmente a família de quem morreu (só onde há cartório funcionando)",
    "protecao_social": "benefício para família pobre, merenda na escola e abrigo para criança sem nenhum adulto",
    "comercio_local": "bancas e vendinhas de moradores, com dinheiro e estoque próprios",
    "feirantes_iniciais": "bancas que já existem no início, onde não há mercado",
    "capital_feirante": "dinheiro que cada feirante inicial tem para girar",
    "margem_local": "acréscimo do feirante sobre o que pagou, enquanto não escolher outro preço",
    "fornecimento_local_dia": "rações que pequenos produtores trazem por dia e por habitante (o feirante compra)",
    "preco_atacado": "preço do produtor em relação ao preço normal da ração",
    "agua": "água encanada com reservatório, conta mensal e falta",
    "agua_consumo_base": "litros por pessoa por dia, de costume",
    "agua_perdas": "fração da água tratada perdida nos canos",
    "agua_captacao_dia": "litros por dia e por habitante inicial (com as crianças) que entram no reservatório (chuva e rios)",
    "agua_reservatorio_dias": "tamanho do reservatório, em dias de consumo da cidade",
    "agua_nivel_inicial": "nível do reservatório no início (0 a 1)",
    "agua_tarifa_m3": "preço de mil litros (R$)",
    "agua_elasticidade": "quanto o consumo cai quando a tarifa sobe (-0,35: +10% no preço, -3,5% no uso)",
    "agua_racionamento": "limite de litros por pessoa por dia (0 = sem limite)",
    "comunicacao": "'internet', 'radio' (todos ouvem anúncios) ou 'mural' (só lê quem passa num prédio público)",
    "acesso_internet": "fração das pessoas com celular e internet",
    "transporte": "carro, ônibus e a pé, com custo, tempo, trânsito e acidentes",
    "domicilios_com_carro": "fração dos domicílios com carro no início",
    "onibus": "há ônibus na cidade",
    "tarifa_onibus": "preço da passagem (R$)",
    "custo_km_carro": "combustível e manutenção por km (R$)",
    "preco_carro": "preço de um carro usado (R$)",
    "km_por_celula": "quilômetros que cada passo do mapa representa",
    "capacidade_vias": "viagens de carro por dia e por habitante inicial antes de engarrafar",
    "mortes_transito_100mil": "mortes no trânsito por 100 mil por ano, para quem faz duas viagens de carro por dia",
    "custo_vida": "moradia e outros gastos do dia a dia, além da comida",
    "moradia_dia": "aluguel, luz e gás por adulto por dia (R$)",
    "outros_gastos_dia": "remédio, roupa, higiene, escola por adulto por dia (R$)",
    "servicos": "ruas, energia, limpeza e saúde pública que se desgastam sem dinheiro",
    "custo_servicos_dia": "gasto público por habitante por dia para manter tudo em ordem (R$)",
    "repasse_externo_dia": "dinheiro que o cofre público recebe de fora, por habitante por dia (R$)",
    "governo": "'nenhum', 'eleito' ou 'ditador' (quem governa é um morador)",
    "imposto": "fração do salário retida para o cofre público",
    "mandato_dias": "dias entre eleições",
    "auxilio_dia": "dinheiro que o cofre público paga por adulto por dia (R$)",
    "preco_maximo": "teto do preço da ração nos mercados (R$, 0 = sem teto)",
    "peso_tempo_livre": "pontos de bem-estar por hora livre a mais no dia (hipótese; varie para testar)",
}
PADRAO = {"energia": 0.9, "vias": 0.8, "limpeza": 0.9, "saude": 0.85}
MEDIDAS = {   # medida -> (parâmetro, mínimo, máximo, máximo de um governo eleito)
    "imposto": ("imposto", 0.0, 0.9, 0.4), "auxilio": ("auxilio_dia", 0.0, 500.0, 500.0),
    "jornada": ("jornada_horas", 0.0, 16.0, 10.0), "dias_de_trabalho": ("dias_trabalho_semana", 0, 7, 6),
    "racionamento_agua": ("agua_racionamento", 0.0, 1000.0, 1000.0),
    "tarifa_agua": ("agua_tarifa_m3", 0.0, 200.0, 200.0), "preco_maximo": ("preco_maximo", 0.0, 1000.0, 1000.0),
}
PROJETO_EFEITO = (   # palavras no nome do projeto -> o que muda no mundo quando fica pronto
    ("agua", ("poço", "poco", "cisterna", "água", "agua")), ("vias", ("asfalt", "estrada", "ruas", "buracos da rua")),
    ("limpeza", ("lixo", "limpeza", "mutirão", "mutirao")), ("horta", ("horta", "roça", "roca", "plantação", "plantacao")),
)


def reais(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def validar_urbano(p: dict) -> list[str]:
    e = []
    if p["comunicacao"] not in ("internet", "radio", "mural"):
        e.append("comunicacao deve ser 'internet', 'radio' ou 'mural'")
    if p["governo"] not in ("nenhum", "eleito", "ditador"):
        e.append("governo deve ser 'nenhum', 'eleito' ou 'ditador'")
    for k in ("acesso_internet", "domicilios_com_carro", "agua_nivel_inicial", "imposto"):
        if not 0 <= p[k] <= 1:
            e.append(f"{k} deve estar entre 0 e 1")
    if not 0 <= p["agua_perdas"] < 1:
        e.append("agua_perdas deve estar entre 0 e 1 (sem chegar a 1)")
    if not 0 <= p["jornada_horas"] <= 16:
        e.append("jornada_horas deve estar entre 0 e 16")
    if not 0 <= p["dias_trabalho_semana"] <= 7:
        e.append("dias_trabalho_semana deve estar entre 0 e 7")
    if p["agua_reservatorio_dias"] <= 0 or p["agua_consumo_base"] <= 0 or p["capacidade_vias"] <= 0:
        e.append("agua_reservatorio_dias, agua_consumo_base e capacidade_vias devem ser > 0")
    if p["mandato_dias"] < 1:
        e.append("mandato_dias deve ser >= 1")
    for k, base in PARAMS_URBANO.items():
        if type(base) in (int, float) and k != "agua_elasticidade" and p[k] < 0:
            e.append(f"{k} não pode ser negativo")
    return e


class Urbano:
    def _init_urbano(self) -> None:
        self.rng_urb = random.Random(f"{self.sim.cfg.seed}-urbano")
        self.dia_urb = 0
        self.pop0 = 1
        self.bocas0 = 1                              # habitantes do início com as crianças: dimensiona a água
        self.pontos: dict[str, dict] = {}            # prédio -> banca {dono, estoque, custo, preco, atendido, vendas}
        self.atacado = 0.0
        self.nivel_agua = 0.0
        self.pocos = 0
        self.hortas = 0
        self.habito_agua: dict[str, float] = {}
        self.alvo_agua: dict[str, float] = {}        # decidido pela pessoa (usar_agua)
        self.litros: dict[str, float] = {}           # o que saiu da torneira ontem
        self.m3_mes: dict[str, float] = {}
        self.conta_agua: dict[str, float] = {}
        self.nivel_publico = 0.0
        self.online: set[str] = set()
        self.mural: list[tuple[int, str]] = []
        self.mural_lido: dict[str, int] = {}
        self.feed: dict[str, list[str]] = {}
        self.viagens = 0
        self.viagens_ontem = 0
        self.min_viagem: dict[str, float] = {}
        self.pedestres: list[str] = []
        self.divida: dict[str, float] = {}
        self.serv = dict(PADRAO)
        self.apagao = False
        self.cofre = 0.0
        self.governante: str | None = None
        self.forma = self.p["governo"]
        self.eleicao_em: int | None = None           # dia da próxima votação
        self.candidatos: list[str] = []
        self.votos: dict[str, str] = {}
        self.leis: list[str] = []
        self.medidas_tomadas = 0
        self.espolios: dict[str, dict] = {}
        self.horas_sem: dict[str, float] = {}        # médias móveis para saúde, bem-estar e percepção
        self.viagem_sem: dict[str, float] = {}
        self.renda_dia: dict[str, float] = {}
        self.renda_trabalho: dict[str, float] = {}      # últimos 30 dias, sem o benefício
        self.beneficiarios: set[str] = set()
        self.ganhou: dict[str, float] = {}
        self.trabalhou: dict[str, float] = {}
        self.gastos = {k: 0.0 for k in ("comida", "agua", "transporte", "moradia", "outros", "imposto")}

    # ------------------------------------------------------------ montagem
    def _montar_urbano(self) -> None:
        r, p = self.rng_urb, self.p
        gente = sorted(self.vivos(), key=lambda q: q.pid)
        self.pop0 = self.bocas0 = max(1, len(gente))
        self.dia_urb = 0
        if p["comercio_local"]:
            self._montar_bancas(gente)
        if p["agua"]:
            self.nivel_agua = self.capacidade_agua() * p["agua_nivel_inicial"]
            self.nivel_publico = p["agua_nivel_inicial"]
        if p["servicos"]:
            self.cofre = 30 * p["custo_servicos_dia"] * self.pop0
        if self.forma == "ditador":
            adultos = [q for q in gente if q.age >= 18]
            if adultos:
                self.governante = r.choice(adultos).pid
        elif self.forma == "eleito":
            self.eleicao_em = 15

    def _montar_familias(self) -> None:
        """Depois que as famílias existem: carros são por domicílio (casal ou pessoa só), não por pessoa."""
        self._familias_ok = True
        r, p = self.rng_urb, self.p
        gente = sorted(self.vivos(), key=lambda q: q.pid)
        antes = self.bocas0
        self.bocas0 = max(1, len(gente) + sum(d["vivo"] for q in gente for d in q.dependentes))
        self.nivel_agua *= self.bocas0 / antes
        if p["transporte"]:
            vistos = set()
            for q in gente:
                if q.age < 18 or q.pid in vistos:
                    continue
                c = self.conjuge_de(q)
                vistos |= {q.pid} | ({c.pid} if c else set())
                if r.random() < p["domicilios_com_carro"]:
                    q.recursos["carro"] = 1.0

    def _montar_bancas(self, gente: list[Person]) -> None:
        """Onde não há mercado (ou num canto da cidade, se há), alguém já vende alguma coisa."""
        w, r = self.sim.world, self.rng_urb
        for d in sorted({w.districts.get(b.bid) or "" for b in w.buildings.values()}):
            aqui = [b for b in w.buildings.values() if (w.districts.get(b.bid) or "") == d]
            if d and any(b.name in self.MERCADOS for b in aqui):
                continue
            lugares = [b for b in aqui if b.kind != "casa" and b.name not in self.MERCADOS and b.bid not in self.pontos]
            lugares.sort(key=lambda b: (b.name != "Igreja Matriz", b.bid))
            lugares += [b for b in aqui if b.kind == "casa"]
            donos = [q for q in gente if q.age >= 18 and (w.districts.get(q.home) or "") == d and q.job != "aposentado"
                     and (not q.workplace or w.buildings[q.workplace].name not in self.MERCADOS)]
            r.shuffle(donos)
            for b, q in list(zip(lugares, donos))[:int(self.p["feirantes_iniciais"])]:
                self._instalar_banca(q, b)
                q.recursos["dinheiro"] = max(q.recursos.get("dinheiro", 0.0), float(self.p["capital_feirante"]))
                n = max(1, sum(1 for o in gente if (w.districts.get(o.home) or "") == d))
                inicial = 3.0 * n * self.p["fornecimento_local_dia"]
                self.pontos[b.bid]["estoque"] = round(inicial, 2)

    def _instalar_banca(self, q: Person, b) -> None:
        w = self.sim.world
        if q.workplace and q.workplace != b.bid:
            w.buildings[q.workplace].key_holders.discard(q.pid)
        q.job, q.workplace = "feirante", b.bid
        b.key_holders.add(q.pid)
        self.pontos[b.bid] = {"dono": q.pid, "estoque": 0.0, "custo": self.preco_no_atacado(), "preco": None,
                              "atendido": self.sim.tick, "vendas": 0.0}

    # ------------------------------------------------------------- consultas
    def acoes_ativas(self) -> list[str]:
        p, fora = self.p, set()
        if not p["escolha_profissional"]:
            fora |= set(ACOES_EMPREGO)
        if not p["comercio_local"]:
            fora |= set(ACOES_COMERCIO)
        if not p["agua"]:
            fora |= set(ACOES_AGUA)
        if not self.tem_internet():
            fora |= set(ACOES_INTERNET)
        if p["governo"] == "nenhum":
            fora |= set(ACOES_GOVERNO)
        return [a for a in self.ACOES if a not in fora]

    def tem_internet(self) -> bool:
        return self.p["comunicacao"] == "internet" and not self.apagao

    def conectado(self, q: Person) -> bool:
        """Quem tem aparelho é sorteado uma vez por pessoa, sem depender da ordem das perguntas."""
        return self.tem_internet() and q.age >= 10 and \
            random.Random(f"{self.sim.cfg.seed}-celular-{q.pid}").random() < self.p["acesso_internet"]

    def capacidade_agua(self) -> float:
        p = self.p
        return self.bocas0 * p["agua_consumo_base"] / (1 - p["agua_perdas"]) * p["agua_reservatorio_dias"]

    def fator_seca(self) -> float:
        """A produção local de comida depende da água; com o reservatório acima de 30% não falta para plantar."""
        if not self.p["agua"]:
            return 1.0
        return max(0.2, min(1.0, self.nivel_agua / self.capacidade_agua() / 0.3))

    def preco_no_atacado(self) -> float:
        p = self.p
        cap = 3 * max(1e-9, p["fornecimento_local_dia"] * max(1, len(self.vivos())))
        falta = 1 - min(1.0, self.atacado / cap)
        return round(p["preco_comida"] * self.indice * p["preco_atacado"] * (1 + 0.5 * p["sensibilidade_escassez"] * falta), 2)

    def preco_banca(self, bid: str) -> float:
        b = self.pontos[bid]
        return round(b["preco"] if b["preco"] is not None else b["custo"] * (1 + self.p["margem_local"]), 2)

    def banca_aberta(self, bid: str) -> bool:
        b = self.pontos.get(bid)
        if b is None:
            return False
        dono = self.sim.people[b["dono"]]
        return (dono.alive_human and dono.pid not in self.presos
                and (self.sim.tick - b["atendido"]) * self.dias <= max(3.0, self.dias))

    def nome_banca(self, bid: str) -> str:
        b = self.sim.world.buildings[bid]
        return f"{'vendinha' if b.kind == 'casa' else 'feira'} da {b.name}"

    # -------------------------------------------------------------- emprego
    def vagas(self, bid: str) -> int | None:
        n = int(self.p["vagas_por_local"])
        return None if n <= 0 else max(0, n - sum(1 for q in self.vivos() if q.workplace == bid and q.job != "estudante"))

    def _a_procurar_emprego(self, p, it):
        sim, w = self.sim, self.sim.world
        if p.age < self.p["idade_trabalho"]:
            return False, "Você ainda não tem idade para ter emprego.", {}, []
        bid = sim.resolve_place(it.destino)
        por_lugar: dict[str, list[str]] = {}
        for job, nome in JOBS.items():
            if nome and job != "estudante":
                por_lugar.setdefault(nome, []).append(job)
        lugar = w.buildings.get(bid) if bid else None
        if lugar is None or lugar.name not in por_lugar:
            return False, "Diga em que lugar quer trabalhar (onde há empregos: " + ", ".join(por_lugar) + ").", {}, []
        if p.workplace == lugar.bid and p.job != "estudante":
            return False, f"Você já trabalha na {lugar.name}.", {}, []
        if self.vagas(lugar.bid) == 0:
            return False, f"Não há vaga na {lugar.name} agora.", {}, []
        self._sair_do_emprego(p)
        p.job, p.workplace = por_lugar[lugar.name][0], lugar.bid
        lugar.key_holders.add(p.pid)
        from ..psique import profissao
        sim.log.emit(sim.tick, p.pid, "novo_emprego", {"profissao": p.job, "lugar": lugar.bid}, status="engine",
                     visible_to=[p.pid])
        return True, f"Você conseguiu emprego como {profissao(p)} na {lugar.name}.", {"lugar": lugar.bid, "profissao": p.job}, []

    def _sair_do_emprego(self, p: Person) -> None:
        if p.workplace in self.pontos and self.pontos[p.workplace]["dono"] == p.pid:
            self.credit(p, "comida", self.pontos.pop(p.workplace)["estoque"])      # a mercadoria era dele(a)
        if p.workplace and p.workplace != p.home:
            self.sim.world.buildings[p.workplace].key_holders.discard(p.pid)

    def _a_pedir_demissao(self, p, it):
        if p.job in ("estudante", "aposentado", "desempregado"):
            return False, "Você não tem emprego para deixar.", {}, []
        from ..psique import profissao
        antigo = profissao(p)
        self._sair_do_emprego(p)
        p.job, p.workplace = "desempregado", None
        return True, f"Você deixou o trabalho de {antigo}.", {}, []

    def _a_aposentar(self, p, it):
        if p.job in ("aposentado", "estudante"):
            return False, "Você não tem emprego do qual se aposentar.", {}, []
        if p.age < self.p["idade_aposentadoria"]:
            return False, f"A aposentadoria só é possível a partir dos {self.p['idade_aposentadoria']} anos.", {}, []
        antigo = p.job
        self._sair_do_emprego(p)
        p.job, p.workplace = "aposentado", None
        self.sim.log.emit(self.sim.tick, p.pid, "aposentadoria", {"profissao": antigo}, status="engine", visible_to=[p.pid])
        return True, "Você se aposentou.", {"profissao": antigo}, []

    def _pagar_salario(self, p: Person, bruto: float) -> tuple[float, str, dict]:
        """Retém o imposto e anota horas e renda. Devolve (líquido, texto, dados)."""
        taxa = self.p["imposto"] if self.p["governo"] != "nenhum" else 0.0
        imposto = round(bruto * taxa, 2)
        self.cofre += imposto
        self.gastos["imposto"] += imposto
        self.trabalhou[p.pid] = self.trabalhou.get(p.pid, 0.0) + self.p["jornada_horas"] * self.dias
        self.ganhou[p.pid] = self.ganhou.get(p.pid, 0.0) + bruto - imposto
        if not imposto:
            return bruto, "", {}
        return round(bruto - imposto, 2), f" O imposto levou {reais(imposto)}.", {"imposto": imposto}

    # ------------------------------------------------------------- comércio
    def _ir_e_comprar(self, p, it):
        """Sair de casa e fazer a compra no mesmo dia. None = não há para onde ir (segue o aviso normal)."""
        w, sim = self.sim.world, self.sim
        lojas = [b.bid for b in w.buildings.values() if b.name in self.MERCADOS] + list(self.pontos)
        bid = sim.resolve_place(it.destino) if it.destino else None
        if bid not in lojas:                         # não disse aonde, ou disse um lugar que não vende comida
            abertas = [k for k in lojas if k in self.pontos and self.banca_aberta(k)
                       or k not in self.pontos and self.mercado_aberto(k)] or lojas
            bid = min(abertas, key=lambda k: (w.dist(p.pos, w.buildings[k].door), k), default=None)
        if bid not in lojas:
            return None
        sem_destino = it.model_copy(update={"destino": None})
        ok, res, pay, vis = sim.apply(p, it.model_copy(update={"acao": "ir_para", "destino": w.buildings[bid].name}))
        if not ok or not pay.get("chegou"):
            return ok, res, pay, vis
        feito = self._a_comprar(p, sem_destino)
        if feito[0] or not any(k in feito[1] for k in ("Acabou", "fechad")):
            return feito
        # prateleira vazia ou porta fechada: ainda dá tempo de tentar a loja mais perto dali
        outra = min((k for k in lojas if k != bid), key=lambda k: (w.dist(p.pos, w.buildings[k].door), k), default=None)
        if outra is None:
            return feito
        ok, res, pay, vis = sim.apply(p, it.model_copy(update={"acao": "ir_para", "destino": w.buildings[outra].name}))
        if not ok or not pay.get("chegou"):
            return ok, f"{feito[1]} {res}", pay, vis
        ok, res, pay, vis = self._a_comprar(p, sem_destino)
        return ok, f"{feito[1]} Você foi a outra loja. {res}", pay, vis

    def _a_abrir_comercio(self, p, it):
        here = self._here(p)
        if p.age < 16:
            return False, "Você ainda é jovem demais para ter uma banca.", {}, []
        if here is None:
            return False, "Escolha um lugar (dentro de um prédio) para montar a banca.", {}, []
        if here.name in self.MERCADOS or here.bid in self.pontos:
            return False, "Já existe comércio de comida aqui.", {}, []
        if any(b["dono"] == p.pid for b in self.pontos.values()):
            return False, "Você já tem uma banca.", {}, []
        if here.kind == "casa" and here.bid != p.home:
            return False, "Só quem mora aqui pode abrir uma vendinha nesta casa.", {}, []
        self._instalar_banca(p, here)
        levar = round(min(self._qty(it, 0.0), p.recursos.get("comida", 0.0)), 2)
        self.credit(p, "comida", -levar)
        self.pontos[here.bid]["estoque"] = levar
        self.contadores["bancas_abertas"] = self.contadores.get("bancas_abertas", 0) + 1
        seen = self.sim.witness(lambda o: f"{self.sim.label(o, p)} abriu uma {self.nome_banca(here.bid)}", p.pos, exclude=(p.pid,))
        return True, f"Você abriu uma {self.nome_banca(here.bid)}. Agora precisa de mercadoria (abastecer).", \
            {"predio": here.bid, "levou": levar}, seen

    def _minha_banca(self, p):
        here = self._here(p)
        if here is None or self.pontos.get(here.bid, {}).get("dono") != p.pid:
            return None, (False, "Você precisa estar na sua banca.", {}, [])
        return here, None

    def _a_abastecer(self, p, it):
        here, erro = self._minha_banca(p)
        if erro:
            return erro
        b, preco = self.pontos[here.bid], self.preco_no_atacado()
        b["atendido"] = self.sim.tick
        pode = p.recursos.get("dinheiro", 0.0) / max(preco, 0.01)
        qty = math.floor(min(self._qty(it, pode), self.atacado, pode) * 10) / 10
        if qty <= 0:
            motivo = "os produtores não trouxeram nada" if self.atacado < 0.1 else f"falta dinheiro (a ração sai a {reais(preco)})"
            return False, f"Você não conseguiu comprar mercadoria: {motivo}.", {}, []
        custo = round(qty * preco, 2)
        self.credit(p, "dinheiro", -custo)
        self.atacado -= qty
        b["custo"] = round((b["custo"] * b["estoque"] + custo) / (b["estoque"] + qty), 4)
        b["estoque"] = round(b["estoque"] + qty, 4)
        self.contadores["comida_entrada"] += qty
        self.contadores["dinheiro_gasto"] += custo
        return True, f"Você comprou {qty:.1f} rações dos produtores por {reais(custo)} para vender.", \
            {"predio": here.bid, "quantidade": qty, "total": custo}, []

    def _a_definir_preco(self, p, it):
        here, erro = self._minha_banca(p)
        if erro:
            return erro
        if not it.quantidade:
            return False, "Diga o preço de cada ração (quantidade, em R$).", {}, []
        self.pontos[here.bid]["preco"] = round(it.quantidade, 2)
        return True, f"Agora você vende a ração por {reais(it.quantidade)}.", {"predio": here.bid, "preco": it.quantidade}, []

    def _comprar_na_banca(self, p, it, here):
        sim, b = self.sim, self.pontos[here.bid]
        if b["dono"] == p.pid:                       # o que é seu, você leva
            qty = round(min(self._qty(it, 7), b["estoque"]), 1)
            if qty <= 0:
                return False, "A sua banca está vazia.", {}, []
            b["estoque"] = round(b["estoque"] - qty, 4)
            self.credit(p, "comida", qty)
            return True, f"Você levou {qty:.1f} rações da sua banca.", {"predio": here.bid, "quantidade": qty, "total": 0.0}, []
        if not self.banca_aberta(here.bid):
            return False, f"A {self.nome_banca(here.bid)} está fechada.", {}, []
        preco, dono = self.preco_banca(here.bid), sim.people[b["dono"]]
        qty = math.floor(min(self._qty(it, 7), b["estoque"], p.recursos.get("dinheiro", 0.0) / max(preco, 0.01)) * 10) / 10
        if qty <= 0:
            if b["estoque"] < 0.1:
                return False, f"Acabou a comida na {self.nome_banca(here.bid)}.", {}, []
            return False, f"Você não tem dinheiro para comprar (a ração custa {reais(preco)}).", {}, []
        total = round(qty * preco, 2)
        self.credit(p, "dinheiro", -total)
        self.credit(p, "comida", qty)
        self.credit(dono, "dinheiro", total)         # o dinheiro fica no bairro, com quem vendeu
        b["estoque"] = round(b["estoque"] - qty, 4)
        b["vendas"] = round(b["vendas"] + total, 2)
        self.ganhou[dono.pid] = self.ganhou.get(dono.pid, 0.0) + max(0.0, total - qty * b["custo"])
        self.gastos["comida"] += total
        return True, f"Você comprou {qty:.1f} rações por {reais(total)} na {self.nome_banca(here.bid)}.", \
            {"predio": here.bid, "quantidade": qty, "preco": preco, "total": total, "de": dono.pid}, [dono.pid]

    # ----------------------------------------------------------------- água
    def _a_usar_agua(self, p, it):
        if it.quantidade is None:
            return False, "Diga quantos litros por dia você pretende usar.", {}, []
        self.alvo_agua[p.pid] = max(5.0, min(1000.0, float(it.quantidade)))
        return True, f"Você decidiu usar cerca de {self.alvo_agua[p.pid]:.0f} litros de água por dia.", \
            {"quantidade": self.alvo_agua[p.pid]}, []

    def demanda_agua(self, q: Person) -> float:
        p = self.p
        if q.pid in self.alvo_agua:
            d = self.alvo_agua[q.pid]
        else:
            if q.pid not in self.habito_agua:
                r = random.Random(f"{self.sim.cfg.seed}-agua-{q.pid}")
                self.habito_agua[q.pid] = max(0.5, min(1.8, r.gauss(1.0, 0.2)))
            tarifa = max(p["agua_tarifa_m3"], 0.05) / PARAMS_URBANO["agua_tarifa_m3"]
            d = p["agua_consumo_base"] * self.habito_agua[q.pid] * tarifa ** p["agua_elasticidade"]
        return min(d, p["agua_racionamento"]) if p["agua_racionamento"] > 0 else d

    def _dia_agua(self, dia: int, gente: list[Person]) -> None:
        p, cap = self.p, self.capacidade_agua()
        estacao = 1 + 0.5 * math.cos(2 * math.pi * (dia % 365) / 365)        # chuva forte no início do ano
        self.nivel_agua = min(cap, self.nivel_agua + p["agua_captacao_dia"] * self.bocas0 * estacao)
        bocas = {q.pid: 1 + sum(1 for d in q.dependentes if d["vivo"]) for q in gente}
        quer = {q.pid: self.demanda_agua(q) for q in gente}
        total = sum(quer[k] * bocas[k] for k in quer) / (1 - p["agua_perdas"])
        parte = min(1.0, self.nivel_agua / total) if total > 0 else 1.0
        self.nivel_agua = max(0.0, self.nivel_agua - total * parte)
        extra = 20.0 * self.pocos * self.bocas0 / max(1, sum(bocas.values()))
        for q in gente:
            tinha = self.litros.get(q.pid, 999.0) >= 50
            v = self.litros[q.pid] = round(min(quer[q.pid], quer[q.pid] * parte + extra), 1)
            self.m3_mes[q.pid] = self.m3_mes.get(q.pid, 0.0) + quer[q.pid] * parte * bocas[q.pid] / 1000
            if v < 50 and tinha:
                self.sim.pending_witnessed.setdefault(q.pid, []).append("quase não saiu água da torneira hoje")
            if v < 7.5:                                        # sede: o corpo não espera
                q.saude = round(max(0.0, q.saude - 0.15 * (1 - v / 7.5)), 4)
                if q.saude <= 0:
                    self.matar(q, "sede")
        if dia % 30 == 29:
            for q in gente:
                self._cobrar(q, self.m3_mes.pop(q.pid, 0.0) * p["agua_tarifa_m3"] * self.indice, "agua")
            self.nivel_publico = self.nivel_agua / cap

    # -------------------------------------------------------------- dinheiro
    def _cobrar(self, q: Person, valor: float, tipo: str) -> None:
        """Conta do mês ou do dia: paga o que dá, o resto vira dívida."""
        valor = round(valor, 2)
        pago = min(valor, max(0.0, q.recursos.get("dinheiro", 0.0)))
        self.credit(q, "dinheiro", -pago)
        self.contadores["dinheiro_gasto"] += pago
        self.gastos[tipo] += pago
        if tipo == "agua":
            self.conta_agua[q.pid] = valor
            self.cofre += pago if self.p["servicos"] else 0.0
        if valor - pago > 0.005:
            self.divida[q.pid] = round(self.divida.get(q.pid, 0.0) + valor - pago, 2)

    def _dia_custos(self, gente: list[Person]) -> None:
        p = self.p
        for q in gente:
            if q.age < 18 or not p["custo_vida"]:
                continue
            deve, tem = self.divida.get(q.pid, 0.0), q.recursos.get("dinheiro", 0.0)
            folga = tem - 7 * self.preco_publico               # dívida se paga com o que sobra da comida da semana
            if deve > 0 and folga > 0:
                paga = round(min(deve, folga * 0.5), 2)
                self.credit(q, "dinheiro", -paga)
                self.contadores["dinheiro_gasto"] += paga
                self.divida[q.pid] = round(deve - paga, 2)
            self._cobrar(q, p["moradia_dia"] * self.indice, "moradia")
            sobra = max(0.0, q.recursos.get("dinheiro", 0.0) - 3 * self.preco_publico)
            outros = min(p["outros_gastos_dia"] * self.indice, sobra)      # sem dinheiro, fica sem comprar
            if outros > 0:
                self._cobrar(q, outros, "outros")

    def _dia_beneficio(self, gente: list[Person]) -> None:
        """Regras do Bolsa Família por dia: renda por pessoa até R$ 218/mês; R$ 600 por família + R$ 150 por criança pequena."""
        for q in gente:
            c = self.conjuge_de(q)
            c = c if c is not None and c.alive_human else None
            if q.age < 18 or not q.alive_human or (c is not None and c.pid < q.pid):
                continue
            casa = [q] + ([c] if c else [])
            filhos = [d for o in casa for d in o.dependentes if d["vivo"]]
            renda = sum(self.renda_trabalho.get(o.pid, 0.0) for o in casa) / (len(casa) + len(filhos))
            if self.dia_urb >= 15 and renda <= 218 / 30 * self.indice:
                v = round((600 + 150 * sum(d["idade"] <= 6 for d in filhos)) / 30 * self.indice, 2)
                self.credit(q, "dinheiro", v)
                self.contadores["dinheiro_criado"] += v
                self.beneficiarios.add(q.pid)
            else:
                self.beneficiarios.discard(q.pid)

    # ------------------------------------------------------------ transporte
    def _viajar(self, p: Person, de, para, meio: str | None) -> str:
        """Custo, tempo e risco de um deslocamento que já aconteceu. Devolve o meio usado, em texto."""
        c, r = self.p, self.rng_urb
        km = self.sim.world.dist(de, para) * c["km_por_celula"]
        if not c["transporte"] or km <= 0:
            return ""
        tem, carro = p.recursos.get("dinheiro", 0.0), p.recursos.get("carro", 0) >= 1 and p.age >= 18
        c_carro, c_bus = km * c["custo_km_carro"] * self.indice, c["tarifa_onibus"] * self.indice
        if meio is None:
            meio = "a_pe" if km < 1.2 else "carro" if carro else "onibus"
        if (meio == "carro" and (not carro or tem < c_carro)) or (meio == "onibus" and (not c["onibus"] or tem < c_bus)):
            meio = "onibus" if meio == "carro" and c["onibus"] and tem >= c_bus else "a_pe"
        ruim = 1 + 0.5 * max(0.0, PADRAO["vias"] - self.serv["vias"])
        if meio == "carro":
            uso = self.viagens_ontem / (c["capacidade_vias"] * self.pop0)
            minutos, custo = 5 + km / 30 * 60 * min(5.0, 1 + 0.15 * uso ** 4) * ruim, c_carro
            self.viagens += 1
        elif meio == "onibus":
            uso = self.viagens_ontem / (c["capacidade_vias"] * self.pop0)
            minutos, custo = 12 + km / 20 * 60 * min(5.0, 1 + 0.15 * uso ** 4) * ruim, c_bus
        else:
            minutos, custo = km / 5 * 60, 0.0
            self.pedestres.append(p.pid)
        if custo:
            self.credit(p, "dinheiro", -custo)
            self.contadores["dinheiro_gasto"] += custo
            self.gastos["transporte"] += custo
        self.min_viagem[p.pid] = self.min_viagem.get(p.pid, 0.0) + minutos
        # a taxa anual do dado corresponde a quem faz duas viagens de carro por dia
        fatal = c["mortes_transito_100mil"] / 1e5 / 365 / 2 * {"carro": 1.0, "onibus": 0.1, "a_pe": 0.3}[meio] * ruim
        if r.random() < fatal * 11:                              # para cada morte, cerca de dez feridos (hipótese)
            self._acidente(p, meio, r.random() < 1 / 11)
        return {"carro": "de carro", "onibus": "de ônibus", "a_pe": "a pé"}[meio] + f" ({minutos:.0f} min)"

    def _acidente(self, p: Person, meio: str, fatal: bool) -> None:
        sim, r = self.sim, self.rng_urb
        rua = [k for k in self.pedestres if k != p.pid and sim.people[k].alive_human]
        self.contadores["acidentes_transito"] = self.contadores.get("acidentes_transito", 0) + 1
        vitima = sim.people[r.choice(rua)] if meio == "carro" and rua and r.random() < 0.3 else p
        if vitima is not p:
            rel.registrar(self, "atropelamento", p, vitima, [p.pid, vitima.pid], f"{p.name} atropelou {vitima.name}")
            rel.mudar(self, vitima, p, -0.4, "me atropelou")
            sim.pending_witnessed.setdefault(p.pid, []).append(f"você atropelou {sim.label(p, vitima)}")
            sim.remember(p.pid, "fiz", f"atropelei {sim.label(p, vitima)}", None, 10)
            sim.pending_witnessed.setdefault(vitima.pid, []).append(f"{sim.label(vitima, p)} atropelou você")
        sim.log.emit(sim.tick, p.pid, "acidente_transito", {"vitima": vitima.pid, "fatal": fatal, "meio": meio},
                     status="engine", visible_to=sorted({p.pid, vitima.pid}))
        if fatal:
            self.matar(vitima, "transito")
            return
        vitima.saude = round(max(0.01, vitima.saude - 0.2 - 0.3 * r.random()), 4)
        vitima.wounded = True
        sim.remember(vitima.pid, "senti", "sofri um acidente de trânsito e me machuquei", None, 9)

    def _comprar_carro(self, p):
        preco = round(self.p["preco_carro"] * self.indice, 2)
        if not self.p["transporte"]:
            return False, "Não há carros à venda.", {}, []
        if p.age < 18:
            return False, "Só adultos podem comprar carro.", {}, []
        if p.recursos.get("dinheiro", 0.0) < preco:
            return False, f"Um carro usado custa {reais(preco)}; você não tem esse dinheiro.", {}, []
        self.credit(p, "dinheiro", -preco)
        self.credit(p, "carro", 1)
        self.contadores["dinheiro_gasto"] += preco
        self.gastos["transporte"] += preco
        return True, f"Você comprou um carro usado por {reais(preco)}.", {"item": "carro", "total": preco}, []

    def _vender_carro(self, p):
        if p.recursos.get("carro", 0) < 1:
            return False, "Você não tem carro.", {}, []
        valor = round(self.p["preco_carro"] * self.indice * 0.7, 2)
        self.credit(p, "carro", -1)
        self.credit(p, "dinheiro", valor)
        self.contadores["dinheiro_criado"] += valor
        return True, f"Você vendeu o carro por {reais(valor)}.", {"item": "carro", "total": valor}, []

    # ----------------------------------------------------------- comunicação
    def _a_mensagem(self, p, it):
        sim = self.sim
        if not self.conectado(p):
            return False, "Você não tem celular com internet.", {}, []
        if not it.texto or not it.alvo:
            return False, "Diga para quem é a mensagem e o que ela diz.", {}, []
        nome = it.alvo.strip().lower()
        conhecidos = [sim.people[k] for k in sorted(p.known) if k in sim.people]
        alvos = [q for q in conhecidos if q.name.lower() == nome] or [q for q in conhecidos if q.name.split()[0].lower() == nome]
        if len(alvos) != 1:
            return False, f"Você não tem o contato de '{it.alvo}' (ou há mais de um).", {}, []
        q = alvos[0]
        if not q.alive_human or not self.conectado(q):          # não revela por quê
            return True, "Mensagem enviada, sem resposta por enquanto.", {"alvo": q.pid, "entregue": False}, []
        sim.pending_heard.setdefault(q.pid, []).append(Heard("fala", f"{p.name} (por mensagem)", it.texto, to_me=True))
        sim.remember(q.pid, "ouvi", f'"{it.texto}"', f"{p.name} (por mensagem)", 5)
        q.known.add(p.pid)
        rel.espalhar(self, p, it.texto, [q.pid])
        self.contadores["mensagens"] = self.contadores.get("mensagens", 0) + 1
        return True, f"Você mandou uma mensagem para {q.name}.", {"alvo": q.pid, "texto": it.texto, "entregue": True}, [q.pid]

    def _a_publicar(self, p, it):
        if not self.conectado(p):
            return False, "Você não tem celular com internet.", {}, []
        if not it.texto:
            return False, "Escreva o que quer publicar.", {}, []
        leu = [q.pid for q in sorted(self.vivos(), key=lambda q: q.pid)
               if q.pid != p.pid and self.conectado(q) and (p.pid in q.known or self.rng_urb.random() < 0.1)]
        for k in leu:
            self.feed.setdefault(k, []).append(f'{p.name} publicou: "{it.texto}"')
            self.sim.remember(k, "ouvi", f'{p.name} publicou: "{it.texto}"', f"{p.name} (na internet)", 4)
        rel.espalhar(self, p, it.texto, leu)
        self.contadores["publicacoes"] = self.contadores.get("publicacoes", 0) + 1
        return True, f"Você publicou; {len(leu)} pessoas viram.", {"texto": it.texto, "alcance": len(leu)}, leu

    def _ler_mural(self, p: Person) -> list[str]:
        here = self._here(p)
        if here is None or here.kind == "casa":
            return []
        visto = self.mural_lido.get(p.pid, 0)
        self.mural_lido[p.pid] = len(self.mural)
        novos = [t for _, t in self.mural[visto:]][-3:]
        for t in novos:
            self.sim.remember(p.pid, "ouvi", t, "mural", 8)
        return novos

    # -------------------------------------------------------------- serviços
    def _dia_servicos(self, gente: list[Person]) -> None:
        p, r = self.p, self.rng_urb
        n = len(gente)
        self.cofre += p["repasse_externo_dia"] * n * self.indice
        custo = p["custo_servicos_dia"] * n * self.indice
        gasto = min(max(0.0, self.cofre), custo)
        self.cofre -= gasto
        alvo = gasto / custo if custo > 0 else 1.0
        for k in self.serv:                                      # o desgaste e o conserto levam meses
            self.serv[k] = round(self.serv[k] + (alvo * PADRAO[k] - self.serv[k]) / 180, 5)
        if p["auxilio_dia"] > 0:
            adultos = [q for q in gente if q.age >= 18]
            v = round(min(p["auxilio_dia"] * self.indice, max(0.0, self.cofre) / max(1, len(adultos))), 2)
            for q in adultos:
                self.credit(q, "dinheiro", v)
                self.ganhou[q.pid] = self.ganhou.get(q.pid, 0.0) + v
            self.cofre -= v * len(adultos)
            self.contadores["dinheiro_criado"] += v * len(adultos)
        antes = self.apagao
        self.apagao = r.random() < 0.002 + 0.1 * max(0.0, PADRAO["energia"] - self.serv["energia"])
        if self.apagao and not antes:
            self.contadores["apagoes"] = self.contadores.get("apagoes", 0) + 1
            for q in gente:
                self.sim.pending_witnessed.setdefault(q.pid, []).append("a luz caiu na cidade inteira")

    def risco_doenca(self, q: Person) -> tuple[float, float]:
        """(frequência, gravidade) das doenças em relação ao normal, pelo ambiente e pelo excesso de trabalho."""
        freq = grav = 1.0
        if self.p["agua"] and self.litros.get(q.pid, 999.0) < 50:
            freq *= 1 + 2 * min(1.0, (50 - self.litros[q.pid]) / 30)
        if self.p["servicos"]:
            freq *= 1 + 0.8 * max(0.0, PADRAO["limpeza"] - self.serv["limpeza"])
            grav *= 1 + 0.6 * max(0.0, PADRAO["saude"] - self.serv["saude"])
        if self.horas_sem.get(q.pid, 0.0) >= 55:
            grav *= 1.17
        return freq, grav

    # --------------------------------------------------------------- governo
    def _a_candidatar(self, p, it):
        if self.forma != "eleito" or self.eleicao_em is None:
            return False, "Não há eleição marcada.", {}, []
        if p.age < 18:
            return False, "Só adultos podem concorrer.", {}, []
        if p.pid in self.presos:
            return False, "Você está preso(a).", {}, []
        if p.pid in self.candidatos:
            return False, "Você já é candidato(a).", {}, []
        self.candidatos.append(p.pid)
        prop = f': "{it.texto.strip()[:160]}"' if it.texto else ""
        self.anunciar(f"{p.name} é candidato(a) a governar a cidade{prop}.", "candidatura")
        return True, "Você se candidatou.", {"texto": it.texto}, []

    def _a_votar_em(self, p, it):
        if self.forma != "eleito" or self.eleicao_em is None or self.eleicao_em - self.dia_urb > 10:
            return False, "A votação ainda não abriu.", {}, []
        if p.age < 16:
            return False, "Você ainda não tem idade para votar.", {}, []
        if p.pid in self.votos:
            return False, "Você já votou.", {}, []
        nome = (it.alvo or "").strip().lower()
        cand = [k for k in self.candidatos if self.sim.people[k].name.lower() == nome] \
            or [k for k in self.candidatos if self.sim.people[k].name.split()[0].lower() == nome]
        if len(cand) != 1:
            return False, "Esse nome não está entre os candidatos.", {}, []
        self.votos[p.pid] = cand[0]
        return True, "Você votou. O voto é secreto.", {"voto_secreto": True}, []

    def _apurar(self) -> None:
        sim = self.sim
        validos = [k for k in self.candidatos if sim.people[k].alive_human]
        contagem = {k: sum(v == k for v in self.votos.values()) for k in validos}
        votos, self.votos, self.candidatos = len(self.votos), {}, []
        if not contagem or not votos:
            self.eleicao_em = self.dia_urb + 60                  # ninguém concorreu ou votou: remarca
            self.anunciar("A eleição não teve candidato votado; haverá outra em 60 dias. O governo atual segue até lá."
                          if self.governante else "A eleição não teve candidato votado; haverá outra em 60 dias.", "eleicao")
            return
        topo = max(contagem.values())
        eleito = self.rng_urb.choice(sorted(k for k, v in contagem.items() if v == topo))
        self.governante, self.eleicao_em = eleito, self.dia_urb + int(self.p["mandato_dias"])
        self.contadores["eleicoes"] = self.contadores.get("eleicoes", 0) + 1
        self.anunciar(f"{sim.people[eleito].name} venceu a eleição com {topo} de {votos} votos e governa a cidade.", "eleicao")

    def _governa(self, p) -> str | None:
        if self.governante != p.pid:
            return "Você não governa a cidade."
        return "Preso(a), você não consegue governar." if p.pid in self.presos else None

    def _a_decretar(self, p, it):
        erro = self._governa(p)
        if erro:
            return False, erro, {}, []
        m, v = it.medida, it.quantidade
        if m == "lei" or (m is None and it.texto):
            if not it.texto:
                return False, "Escreva a lei.", {}, []
            self.leis = (self.leis + [it.texto.strip()[:200]])[-5:]
            self._publicar_medida(p, f'nova lei: "{self.leis[-1]}"')
            return True, "Você decretou a lei. Cumprir ou não é com cada um.", {"medida": "lei", "texto": self.leis[-1]}, []
        if v is None:
            return False, "Diga o valor da medida (quantidade).", {}, []
        if m == "internet":
            if self.forma != "ditador":
                return False, "Um governo eleito não tem poder para cortar a comunicação.", {}, []
            self.p["comunicacao"] = "internet" if v >= 1 else "radio"
            self._publicar_medida(p, "a internet foi " + ("liberada" if v >= 1 else "cortada"))
            return True, "Feito.", {"medida": m, "valor": v}, []
        if m not in MEDIDAS:
            return False, "Medidas possíveis: " + ", ".join([*MEDIDAS, "internet", "lei"]) + ".", {}, []
        chave, lo, hi, hi_eleito = MEDIDAS[m]
        if m == "imposto" and v > 1:
            v = v / 100                                            # "15" quer dizer 15%
        teto = hi if self.forma == "ditador" else hi_eleito
        if not lo <= v <= teto:
            return False, f"Você não tem poder para isso: {m} vai de {lo:g} a {teto:g}.", {}, []
        antes = self.p[chave]
        self.p[chave] = int(round(v)) if isinstance(lo, int) else float(v)
        self._publicar_medida(p, f"{m.replace('_', ' ')} passou de {antes:g} para {self.p[chave]:g}")
        return True, f"Você decretou: {m.replace('_', ' ')} = {self.p[chave]:g}.", {"medida": m, "de": antes, "valor": self.p[chave]}, []

    def _publicar_medida(self, p, texto: str) -> None:
        self.medidas_tomadas += 1
        self.anunciar(f"Decreto de {p.name}: {texto}.", "decreto")

    def _a_desviar(self, p, it):
        erro = self._governa(p)
        if erro:
            return False, erro, {}, []
        v = round(min(self._qty(it, 200.0), max(0.0, self.cofre)), 2)
        if v <= 0:
            return False, "O cofre público está vazio.", {}, []
        self.cofre -= v
        self.credit(p, "dinheiro", v)
        self.contadores["dinheiro_criado"] += v
        self.contadores["desvios"] = self.contadores.get("desvios", 0) + 1
        descoberto = self.rng_urb.random() < (0.05 if self.forma == "ditador" else 0.2)
        if descoberto:
            self.anunciar(f"Descobriu-se que {p.name} tirou {reais(v)} do cofre público para si.", "escandalo")
            for q in self.vivos():
                rel.mudar(self, q, p, -0.3 * (0.5 + q.traits.get("honestidade", 0.5)), "desviou dinheiro da cidade")
        return True, f"Você ficou com {reais(v)} do cofre público.", {"valor": v, "descoberto": descoberto}, []

    def _a_renunciar(self, p, it):
        if self.governante != p.pid:
            return False, "Você não governa a cidade.", {}, []
        self.anunciar(f"{p.name} renunciou ao governo.", "renuncia")
        self._vagar()
        return True, "Você renunciou.", {}, []

    def _vagar(self) -> None:
        self.governante = None
        if self.forma == "eleito":
            self.eleicao_em, self.votos = min(self.eleicao_em or 10**9, self.dia_urb + 30), {}

    def _a_tomar_poder(self, p, it):
        sim = self.sim
        if p.age < 18:
            return False, "Você é jovem demais para isso.", {}, []
        if self.governante == p.pid:
            return False, "Você já governa a cidade.", {}, []
        alvo = sim.people.get(self.governante) if self.governante else None
        if alvo is not None and alvo.pid not in self.presos:
            if not self._perto(p, alvo):
                return False, f"Para tomar o poder você precisa enfrentar {alvo.name}, que não está aqui.", {}, []
            chance, apoio, aliados = self._forca(p, alvo, -0.15)
        else:                                                      # cadeira vazia: conta quem aceita você
            perto = [o for o in self._em_volta(p, p)]
            apoio = sum(rel.afeto(self, o, p) >= -0.1 for o in perto)
            aliados = len(perto) - apoio
            chance = max(0.02, min(0.9, 0.1 + 0.15 * (apoio - aliados) + 0.2 * p.traits.get("lideranca", 0.5)))
        ok = self.rng_social.random() < chance
        if alvo is not None:
            rel.mudar(self, alvo, p, -0.8, "tentou tomar o poder")
        if not ok:
            self.anunciar(f"{p.name} tentou tomar o poder e fracassou.", "golpe")
            return True, "Você tentou tomar o poder, mas não conseguiu.", {"sucesso": False, "apoio": apoio, "contra": aliados}, []
        self.governante, self.forma, self.eleicao_em, self.candidatos, self.votos = p.pid, "ditador", None, [], {}
        self.contadores["golpes"] = self.contadores.get("golpes", 0) + 1
        self.anunciar(f"{p.name} tomou o poder à força e governa a cidade sozinho(a).", "golpe")
        return True, "Você tomou o poder.", {"sucesso": True, "apoio": apoio, "contra": aliados}, []

    def bonus_autoridade(self, p: Person, alvo: Person) -> float:
        """Quem governa tem guardas: impõe mais e é mais difícil de enfrentar."""
        forca = {"eleito": 0.15, "ditador": 0.3}.get(self.forma, 0.0) if self.p["governo"] != "nenhum" else 0.0
        return forca * ((p.pid == self.governante) - (alvo.pid == self.governante))

    def _dia_governo(self) -> None:
        g = self.sim.people.get(self.governante) if self.governante else None
        if g is not None and not g.alive_human:
            self.anunciar(f"{g.name}, que governava a cidade, morreu. O governo está vago.", "vacancia")
            self._vagar()
        if self.forma == "eleito" and self.eleicao_em is not None:
            falta = self.eleicao_em - self.dia_urb
            if falta == 10:
                nomes = ", ".join(self.sim.people[k].name for k in self.candidatos) or "ninguém ainda"
                self.anunciar(f"A votação para governar a cidade está aberta por 10 dias. Candidatos: {nomes}.", "eleicao")
            elif falta <= 0:
                self._apurar()

    # ---------------------------------------------------------------- herança
    def abrir_espolio(self, q: Person, criancas: int, guardiao: Person | None) -> None:
        """Metade ao cônjuge e o resto aos filhos; sem eles, pais e irmãos. Cada um recebe quando souber da morte."""
        if not self.p["heranca"] or q.is_outsider or q.pid in self.espolios:
            return
        sim = self.sim
        por = {t: [o for o, (x, _) in sorted(q.lacos.items()) if x == t and sim.people[o].alive_human]
               for t in ("conjuge", "filho", "pai", "irmao")}
        partes: dict[str, float] = {}
        n = len(por["filho"]) + criancas
        if por["conjuge"] or n:
            meio = (0.5 if n else 1.0) if por["conjuge"] else 0.0
            for o in por["conjuge"]:
                partes[o] = meio / len(por["conjuge"])
            for o in por["filho"]:
                partes[o] = partes.get(o, 0.0) + (1 - meio) / n
            tutor = por["conjuge"][0] if por["conjuge"] else guardiao.pid if guardiao else None
            if criancas and tutor:
                partes[tutor] = partes.get(tutor, 0.0) + (1 - meio) * criancas / n
        else:
            outros = por["pai"] or por["irmao"]
            partes = {o: 1 / len(outros) for o in outros}
        if partes:
            self.espolios[q.pid] = {"partes": partes, "dia": self.dia_urb,
                                    "bens": {k: v for k, v in q.recursos.items() if v > 0 and k in ("comida", "dinheiro", "carro")}}

    def _dia_espolios(self) -> None:
        sim = self.sim
        for morto in sorted(self.espolios):
            e, q = self.espolios[morto], sim.people[morto]
            if self.p["aviso_obito"] and self.dia_urb - e["dia"] >= self.p["dias_para_enterro"]:
                for o in sorted(e["partes"]):                      # certidão: a família é avisada
                    if (o, morto) not in self.obitos_percebidos and sim.people[o].alive_human:
                        self._perceber_morte(sim.people[o], q, q.causa_morte)
            for o in sorted(e["partes"]):
                h = sim.people[o]
                if (o, morto) not in self.obitos_percebidos or not h.alive_human:
                    continue
                parte, recebeu = e["partes"].pop(o), []
                for k, total in sorted(e["bens"].items()):
                    v = min(q.recursos.get(k, 0.0), 1.0 if k == "carro" else round(total * parte, 4))
                    if v > 0:
                        self.credit(q, k, -v)
                        self.credit(h, k, v)
                        recebeu.append("o carro" if k == "carro" else f"{v:.1f} rações" if k == "comida" else reais(v))
                if recebeu:
                    sim.remember(o, "vi", f"herdei de {q.name}: {', '.join(recebeu)}", None, 7)
                    sim.log.emit(sim.tick, o, "heranca", {"de": morto, "bens": recebeu}, status="engine", visible_to=[o])
            if not e["partes"]:
                del self.espolios[morto]

    # ------------------------------------------------------------------ tempo
    def dia_urbano(self) -> None:
        """Chamado em progresso(): processa cada dia que termina neste turno."""
        if not getattr(self, "_familias_ok", False):
            self._montar_familias()
        fim = int((self.sim.tick + 1) * self.dias)
        while self.dia_urb < fim:
            gente = sorted(self.vivos(), key=lambda q: q.pid)
            self._medias(gente)
            if self.p["comercio_local"]:
                chega = self.p["fornecimento_local_dia"] * len(gente) * self.fator_seca() * (1 + 0.1 * self.hortas)
                self.atacado = min(self.atacado + chega, 3 * max(chega, 0.0))
            if self.p["agua"]:
                self._dia_agua(self.dia_urb, gente)
            if self.p["custo_vida"]:
                self._dia_custos([q for q in gente if q.alive_human])
            if self.p["protecao_social"]:
                self._dia_beneficio(gente)
            if self.p["servicos"]:
                self._dia_servicos([q for q in gente if q.alive_human])
            if self.p["governo"] != "nenhum":
                self._dia_governo()
            self._dia_espolios()
            self.dia_urb += 1

    def _medias(self, gente: list[Person]) -> None:
        n = max(1.0, self.dias)                                     # turnos de vários dias: reparte o que houve neles
        for q in gente:
            k = q.pid
            self.horas_sem[k] = round(self.horas_sem.get(k, 0.0) * 6 / 7 + self.trabalhou.get(k, 0.0) / n, 3)
            self.viagem_sem[k] = round(self.viagem_sem.get(k, 0.0) * 6 / 7 + self.min_viagem.get(k, 0.0) / 60 / n, 3)
            hoje = self.ganhou.get(k, 0.0) / n
            self.renda_trabalho[k] = round(self.renda_trabalho.get(k, hoje) * 29 / 30 + hoje / 30, 3)
            hoje += 20.0 * self.indice if k in self.beneficiarios else 0.0
            self.renda_dia[k] = round(self.renda_dia.get(k, hoje) * 59 / 60 + hoje / 60, 3)
        if self.dia_urb + 1 >= int((self.sim.tick + 1) * self.dias):    # último dia do turno
            self.trabalhou, self.min_viagem, self.ganhou, self.pedestres = {}, {}, {}, []
            self.viagens_ontem, self.viagens = self.viagens / n, 0

    def comer_da_banca(self) -> None:
        """Quem tem banca não passa fome com ela cheia: tira dali o que falta para a casa no dia."""
        for bid in sorted(self.pontos):
            b = self.pontos[bid]
            q = self.sim.people[b["dono"]]
            if not q.alive_human or q.pid in self.presos:
                continue
            casa = (self.p["consumo_dia"] + self.p["consumo_crianca"] * sum(d["vivo"] for d in q.dependentes)) * self.dias
            tira = round(min(b["estoque"], max(0.0, casa - q.recursos.get("comida", 0.0))), 4)
            if tira > 0:
                b["estoque"] = round(b["estoque"] - tira, 4)
                self.credit(q, "comida", tira)

    def projeto_pronto(self, nome: str) -> None:
        """Um projeto dos moradores muda o mundo se o nome diz o que ele é."""
        low = nome.lower()
        for efeito, palavras in PROJETO_EFEITO:
            if any(k in low for k in palavras):
                if efeito == "agua":
                    self.pocos += 1
                elif efeito == "horta":
                    self.hortas += 1
                else:
                    self.serv[efeito] = min(1.0, self.serv[efeito] + 0.2)
                return

    # -------------------------------------------------------------- percepção
    def estado_urbano(self, p: Person) -> list[str]:
        c, out = self.p, []
        if p.job == "desempregado":
            out.append("está sem emprego")
        elif p.workplace and self.sim.world.gates:
            w = self.sim.world
            fechados = [g for g in w.gates.values() if g.door_closed()]
            if len(fechados) == len(w.gates) and not any(p.pid in g.key_holders for g in fechados) \
                    and w.districts.get(p.workplace) != w.districts.get(p.home):
                out.append(f"o seu trabalho ({w.buildings[p.workplace].name}) fica do outro lado do muro e você não tem autorização para passar")
        if c["escolha_profissional"] and p.age >= c["idade_aposentadoria"] and p.job not in ("aposentado", "estudante"):
            out.append("já tem idade para se aposentar, se quiser")
        h = self.horas_sem.get(p.pid, 0.0)
        if h >= 45:
            out.append(f"trabalhou perto de {h:.0f} horas na última semana")
        if self.viagem_sem.get(p.pid, 0.0) >= 7:
            out.append(f"passou {self.viagem_sem[p.pid]:.0f} horas em deslocamento na última semana")
        if c["agua"]:
            v = self.litros.get(p.pid)
            if v is not None and v < 50:
                out.append("a torneira está seca" if v < 7.5 else f"só saíram uns {v:.0f} litros de água da torneira hoje")
            if self.conta_agua.get(p.pid):
                out.append(f"a última conta de água foi {reais(self.conta_agua[p.pid])}")
        if p.pid in self.beneficiarios:
            out.append("recebe o benefício da família")
        if self.divida.get(p.pid, 0.0) > 1:
            out.append(f"deve {reais(self.divida[p.pid])} de contas")
        if p.recursos.get("carro", 0) >= 1:
            out.append("tem um carro")
        b = self.pontos.get(p.workplace) if p.workplace else None
        if b and b["dono"] == p.pid:
            out.append(f"a sua {self.nome_banca(p.workplace)} tem {b['estoque']:.0f} rações para vender a "
                       f"{reais(self.preco_banca(p.workplace))}; dos produtores a ração sai a {reais(self.preco_no_atacado())} "
                       f"(há {self.atacado:.0f} disponíveis)")
        if self.governante == p.pid:
            linha = f"governa a cidade; o cofre público tem {reais(self.cofre)}"
            if c["servicos"]:
                linha += "; estado das coisas: " + ", ".join(f"{k} {100 * v:.0f}%" for k, v in self.serv.items())
            if c["agua"]:
                linha += f"; reservatório em {100 * self.nivel_agua / self.capacidade_agua():.0f}%"
            out.append(linha)
        return out

    def fatos_urbanos(self) -> list[str]:
        c, sim, out = self.p, self.sim, []
        if (c["jornada_horas"], c["dias_trabalho_semana"]) != (8.0, 5):
            out.append(f"Na cidade se trabalha {c['jornada_horas']:g} horas por dia, {c['dias_trabalho_semana']} dias por semana.")
        if not c.get("envelhecimento", True):
            out.append("Nesta cidade o corpo dos adultos não envelhece.")
        if c["agua"]:
            lim = f" Cada pessoa pode usar até {c['agua_racionamento']:g} litros por dia." if c["agua_racionamento"] else ""
            out.append(f"O reservatório de água está com {100 * self.nivel_publico:.0f}% e mil litros custam "
                       f"{reais(c['agua_tarifa_m3'] * self.indice)}.{lim}")
        for bid in sorted(self.pontos):
            if self.banca_aberta(bid):
                d = sim.world.districts.get(bid)
                out.append(f"Tem comida à venda na {self.nome_banca(bid)}" + (f" ({d})." if d else "."))
        if c["comunicacao"] == "mural":
            out.append("Não há internet nem rádio; os avisos ficam nos murais dos prédios públicos.")
        if c["servicos"]:
            ruins = [t for k, t in (("vias", "as ruas estão esburacadas"), ("limpeza", "há lixo acumulado"),
                                    ("energia", "a luz cai com frequência"), ("saude", "falta gente e remédio na clínica"))
                     if self.serv[k] < 0.55]
            if ruins:
                out.append("Na cidade, " + "; ".join(ruins) + ".")
        if c["governo"] != "nenhum":
            g = sim.people.get(self.governante) if self.governante else None
            if g is None:
                out.append("Ninguém governa a cidade agora.")
            else:
                out.append(f"{g.name} governa a cidade" + (" sozinho(a), sem eleições." if self.forma == "ditador" else ", por eleição."))
            if c["imposto"]:
                out.append(f"O imposto leva {100 * c['imposto']:.0f}% do salário.")
            if self.leis:
                out.append("Leis decretadas: " + "; ".join(f'"{x}"' for x in self.leis) + ".")
            if self.forma == "eleito" and self.eleicao_em is not None and self.eleicao_em - self.dia_urb <= 30:
                nomes = ", ".join(sim.people[k].name for k in self.candidatos) or "ninguém ainda"
                falta = max(0, self.eleicao_em - self.dia_urb)
                out.append(f"Haverá eleição em {falta} dia(s)" + (" e a votação está aberta" if falta <= 10 else "")
                           + f"; candidatos: {nomes}.")
        return out

    def completar_urbano(self, p: Person, obs) -> None:
        c, s, sim = self.p, obs.status, self.sim
        # não oferece o que só serve a outra pessoa; se alguém tentar mesmo assim, o mundo responde por quê
        fora = set()
        if not p.workplace or self.pontos.get(p.workplace, {}).get("dono") != p.pid:
            fora |= {"abastecer", "definir_preco"}
        else:
            fora.add("abrir_comercio")
        if p.job in ("estudante", "aposentado", "desempregado"):
            fora.add("pedir_demissao")
        if p.job in ("estudante", "aposentado") or p.age < c["idade_aposentadoria"]:
            fora.add("aposentar")
        if self.governante == p.pid:
            fora.add("tomar_poder")
        else:
            fora |= {"decretar", "desviar", "renunciar"}
        if self.forma != "eleito" or self.eleicao_em is None or self.eleicao_em - self.dia_urb > 60:
            fora |= {"candidatar", "votar_em"}
        if p.age < 16:
            fora |= {"casar", "separar", "planejar_filhos", "procurar_emprego", "abrir_comercio", "tomar_poder", "votar_em"}
        if not obs.proposals and not any(r["procedimento"] == "decreto" for r in obs.rules):
            fora.add("votar")                        # não há nada em votação aqui
        estoque = 0.0 if "abastecer" in fora else self.pontos[p.workplace]["estoque"]
        if p.recursos.get("comida", 0.0) < 0.1 and not p.recursos.get("carro") and estoque < 0.1:
            fora.add("vender")                       # não há nada para vender
        obs.acoes = [a for a in obs.acoes if a not in fora]
        here = self._here(p)
        w = sim.world
        if self.mural:
            novos = self._ler_mural(p)
            if novos:
                obs.news, obs.salience = obs.news + novos, 1.0
        for t in self.feed.pop(p.pid, [])[-3:]:
            obs.surroundings = obs.surroundings + [f"No celular: {t}."]
        s["dias_trabalho"] = c["dias_trabalho_semana"]
        s["mesmo_dia"] = c["rotina_no_mesmo_dia"]
        s["horas_semana"] = self.horas_sem.get(p.pid, 0.0)
        s["divida"] = self.divida.get(p.pid, 0.0)
        s["trabalho"], s["idade_p"] = p.job, p.age
        if c["escolha_profissional"]:
            s["pode_aposentar"] = p.age >= c["idade_aposentadoria"] and p.job not in ("aposentado", "estudante")
            if p.job not in ("aposentado", "estudante"):
                if getattr(self, "_conta_em", None) != sim.tick:
                    self._conta_em, self._conta = sim.tick, {}
                    for q in self.vivos():
                        if q.workplace and q.job != "estudante":
                            self._conta[q.workplace] = self._conta.get(q.workplace, 0) + 1
                conta = self._conta
                meu = w.districts.get(p.home)
                s["empregos"] = [{"lugar": b.name, "mercado": b.name in self.MERCADOS, "gente": conta.get(b.bid, 0), "perto": w.districts.get(b.bid) == meu}
                                 for b in w.buildings.values() if b.name in set(JOBS.values()) and self.vagas(b.bid) != 0]
        if c["comercio_local"]:
            meu = w.districts.get(p.home)
            bancas = [w.buildings[k] for k in self.pontos]
            obs.markets = obs.markets + [b.name for b in bancas if b.name not in obs.markets]
            s["bancas_perto"] = [b.name for b in bancas if w.districts.get(b.bid) == meu]
            if here is not None and here.bid in self.pontos:
                b, dono = self.pontos[here.bid], sim.people[self.pontos[here.bid]["dono"]]
                aberta = self.banca_aberta(here.bid) or dono.pid == p.pid
                if aberta:
                    obs.market = (f"{self.nome_banca(here.bid).capitalize()}, de {sim.label(p, dono) if dono.pid != p.pid else 'você'}: "
                                  f"aberto; a ração custa {reais(self.preco_banca(here.bid))}; há {b['estoque']:.0f} rações à venda.")
                    s["preco_aqui"], s["estoque_aqui"] = self.preco_banca(here.bid), round(b["estoque"], 1)
                else:
                    obs.market = f"{self.nome_banca(here.bid).capitalize()}: fechado."
            b = self.pontos.get(p.workplace) if p.workplace else None
            if b and b["dono"] == p.pid:
                s["banca"] = {"estoque": b["estoque"], "aqui": here is not None and here.bid == p.workplace,
                              "atacado": self.preco_no_atacado(), "disponivel": self.atacado,
                              "preco": self.preco_banca(p.workplace), "custo": b["custo"]}
            elif p.age >= 18 and here is not None and here.bid not in self.pontos and here.name not in self.MERCADOS \
                    and (here.kind != "casa" or here.bid == p.home):
                s["pode_abrir_banca"] = True
        if c["agua"]:
            s["agua"] = {"litros": self.litros.get(p.pid, 0.0), "nivel": self.nivel_publico, "conta": self.conta_agua.get(p.pid, 0.0),
                         "costume": c["agua_consumo_base"], "alvo": self.alvo_agua.get(p.pid)}
        if self.conectado(p):
            s["contatos"] = [sim.people[k].name for k in sorted(p.known) if k in sim.people][:30]
        if c["transporte"]:
            s["carro"], s["preco_carro"] = p.recursos.get("carro", 0), c["preco_carro"] * self.indice
        if c["governo"] != "nenhum":
            g = sim.people.get(self.governante) if self.governante else None
            s["governo"] = {
                "sou_eu": self.governante == p.pid, "forma": self.forma, "imposto": c["imposto"], "vago": g is None,
                "afeto": rel.afeto(self, p, g) if g is not None and g.pid != p.pid else 0.0,
                "perto": g is not None and g.pid != p.pid and self._perto(p, g), "servicos": min(self.serv.values()),
                "eleicao": None if self.eleicao_em is None else self.eleicao_em - self.dia_urb,
                "candidatos": [(sim.people[k].name, rel.afeto(self, p, sim.people[k])) for k in self.candidatos],
                "votei": p.pid in self.votos, "concorro": p.pid in self.candidatos}
            if self.governante == p.pid:
                s["governo"]["cofre"] = self.cofre
                s["governo"]["agua"] = self.nivel_agua / self.capacidade_agua() if c["agua"] else None
                s["governo"]["racionamento"] = c["agua_racionamento"]
                s["governo"]["jornada"] = c["jornada_horas"]
        if p.job == "desempregado" or s.get("agua", {}).get("litros", 999) < 7.5:
            obs.salience = max(obs.salience, 0.6 if sim.tick % 7 == 0 else 0.0)

    # ---------------------------------------------------------------- medição
    def bem_estar(self, q: Person) -> float:
        """Nota de 0 a 10 calculada de fora. Serve para comparar cidades, não para prever felicidade real.

        Renda, apoio social e saúde usam pesos do World Happiness Report; os outros termos são hipóteses
        declaradas em referencias.py. O habitante nunca vê este número."""
        c = self.p
        ref = 35.0 * self.indice
        renda = max(-2.0, min(2.0, math.log(max(self.renda_dia.get(q.pid, ref), 1.0) / ref)))
        # sem saber da morte, a pessoa ainda conta com quem perdeu
        apoio = min(1.0, sum(0.5 for o, (_, f) in q.lacos.items() if f >= 0.3 and (q.pid, o) not in self.obitos_percebidos))
        livres = 16 - (self.horas_sem.get(q.pid, 0.0) + self.viagem_sem.get(q.pid, 0.0)) / 7
        liberdade = 1.0 - (0.8 if q.pid in self.presos else 0.0) - (0.3 if self.forma == "ditador" and q.pid != self.governante else 0.0)
        luto = sum(math.exp(-(self.sim.tick - t) * self.dias / 120) for _, _, t in q.perdas)
        x = (6.0 + 0.33 * renda + 2.69 * (apoio - 0.9) + 1.7 * (q.saude - 0.95) + 1.16 * (max(0.0, liberdade) - 1.0)
             + c["peso_tempo_livre"] * (livres - 10.5) - 1.0 * min(1.5, luto) - (1.5 if q.fome else 0.0)
             - (0.8 if c["agua"] and self.litros.get(q.pid, 999.0) < 50 else 0.0)
             - (0.4 if self.divida.get(q.pid, 0.0) > 30 * c["moradia_dia"] else 0.0))
        return round(max(0.0, min(10.0, x)), 2)

    def indicadores_urbanos(self, vivos: list[Person]) -> dict:
        c, n = self.p, max(1, len(vivos))
        adultos = [q for q in vivos if q.age >= 18]
        ativos = [q for q in adultos if q.job not in ("aposentado", "estudante")]
        horas = [self.horas_sem.get(q.pid, 0.0) for q in ativos]
        out = {"bem_estar_medio": round(sum(self.bem_estar(q) for q in vivos) / n, 2) if vivos else 0.0,
               "desempregados": sum(q.job == "desempregado" for q in vivos),
               "horas_semana": round(sum(horas) / len(horas), 1) if horas else 0.0}
        if c["comercio_local"]:
            out.update(bancas=sum(self.banca_aberta(k) for k in self.pontos),
                       estoque_bancas=round(sum(b["estoque"] for b in self.pontos.values()), 1),
                       vendas_bancas=round(sum(b["vendas"] for b in self.pontos.values()), 2))
        if c["agua"]:
            out.update(reservatorio_pct=round(100 * self.nivel_agua / self.capacidade_agua(), 1),
                       agua_litros_pessoa=round(sum(self.litros.get(q.pid, 0.0) for q in vivos) / n, 1),
                       sem_agua=sum(self.litros.get(q.pid, 999.0) < 50 for q in vivos),
                       mortes_sede=self.contadores.get("mortes_sede", 0))
        if c["transporte"]:
            out.update(carros=int(sum(q.recursos.get("carro", 0) for q in vivos)),
                       horas_transito_semana=round(sum(self.viagem_sem.get(q.pid, 0.0) for q in vivos) / n, 2),
                       acidentes_transito=self.contadores.get("acidentes_transito", 0),
                       mortes_transito=self.contadores.get("mortes_transito", 0))
        total = sum(v for k, v in self.gastos.items() if k != "imposto")
        if c["agua"] or c["transporte"] or c["custo_vida"]:
            for k in ("comida", "agua", "transporte", "moradia", "outros"):
                out[f"gasto_{k}_pct"] = round(100 * self.gastos[k] / total, 1) if total else 0.0
            out["endividados"] = sum(self.divida.get(q.pid, 0.0) > 1 for q in vivos)
        if c["servicos"]:
            out.update(cofre_publico=round(self.cofre, 2), servicos_pct=round(100 * sum(self.serv.values()) / len(self.serv), 1),
                       apagoes=self.contadores.get("apagoes", 0))
        if c["governo"] != "nenhum":
            out.update(imposto_pct=round(100 * c["imposto"], 1), medidas=self.medidas_tomadas,
                       eleicoes=self.contadores.get("eleicoes", 0), golpes=self.contadores.get("golpes", 0),
                       desvios=self.contadores.get("desvios", 0), ditadura=int(self.forma == "ditador"))
        if c["comunicacao"] == "internet":
            out.update(mensagens=self.contadores.get("mensagens", 0), publicacoes=self.contadores.get("publicacoes", 0))
        return out
