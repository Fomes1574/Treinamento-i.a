"""Ciclo de vida nos cenários de sociedade: envelhecer, crescer, trabalhar, aposentar, adoecer, morrer, nascer.

Tudo aqui é o CORPO e o calendário, não a vontade. O motor sorteia o que a natureza sorteia (doença, acidente,
gravidez, o dia em que o corpo para); o que a pessoa faz com isso é do cérebro.

- Idade: cada pessoa (e cada criança dependente) faz aniversário num dia sorteado do ano.
- Idade-limite: sorteada por pessoa (média e desvio em parâmetro), nunca acima do teto. Antes dela, doenças e
  acidentes podem matar em qualquer idade; o risco cresce com a idade e com o corpo fraco.
- Crianças dependentes crescem; na idade de autonomia viram habitantes do mapa (estudantes), com laços com os pais.
- Aos 18 anos o estudante começa a trabalhar (a profissão é sorteada com peso dos traços e das vagas);
  na idade de aposentadoria quem trabalha se aposenta.
- Nascimentos: só casais de homem e mulher que moram juntos, com a mulher em idade fértil. Quantos filhos o casal
  quer é decisão das duas pessoas (ação planejar_filhos; vale o menor dos dois desejos); antes de alguém decidir
  vale o plano que o casal já tinha (sorteado dos traços). Gravidez de 270 dias, intervalo depois do parto,
  chance de perda, risco de parto. A fome reduz a fertilidade.

Fluxo de sorteio próprio (semente em texto), para não perturbar os fluxos que já existiam.
"""
from __future__ import annotations

import random

from .entities import BUILDS, CLOTHES, JOBS, SURNAMES, Person

PARAMS_VIDA = {
    "ciclo_de_vida": True,
    "expectativa_vida": 78.0,
    "desvio_vida": 9.0,
    "teto_idade": 105.0,
    "idade_autonomia": 12,
    "idade_trabalho": 18,
    "idade_aposentadoria": 65,
    "max_filhos": 7,
    "concepcao_mes": 0.15,
    "gestacao_dias": 270,
    "intervalo_parto_dias": 365,
    "envelhecimento": True,
    "idade_corpo": 25,
}
AJUDA_VIDA = {
    "ciclo_de_vida": "envelhecimento, nascimentos, doenças, acidentes e morte por idade (desligue para cenários curtos)",
    "expectativa_vida": "média da idade-limite sorteada para cada pessoa (anos)",
    "desvio_vida": "desvio da idade-limite (anos)",
    "teto_idade": "ninguém passa desta idade",
    "idade_autonomia": "idade em que a criança passa a andar pela cidade como habitante",
    "idade_trabalho": "idade em que o estudante começa a trabalhar",
    "idade_aposentadoria": "idade em que quem trabalha se aposenta",
    "max_filhos": "teto do número de filhos que um casal planeja",
    "concepcao_mes": "chance mensal de engravidar de um casal que quer filhos (mulher saudável e jovem)",
    "gestacao_dias": "duração da gravidez",
    "envelhecimento": "desligado: o corpo para de envelhecer em idade_corpo e ninguém morre de velhice",
    "idade_corpo": "idade em que o corpo para, quando não há envelhecimento",
    "intervalo_parto_dias": "tempo mínimo entre um parto e a próxima gravidez",
}
PESO_PROFISSAO = {   # traço que inclina a escolha (nunca decide)
    "padeiro": None, "comerciante": "egoismo", "professor": "sociabilidade", "enfermeiro": "empatia",
    "padre": "religiosidade", "servidor": "cautela", "médico": "empatia",
}
CAUSA_TXT = {"velhice": "de velhice", "doenca": "de doença", "acidente": "num acidente", "parto": "no parto"}


def _filhos_vivos_do_casal(sim, a: Person, b: Person) -> int:
    n = sum(1 for d in a.dependentes + b.dependentes if d["vivo"])
    adultos = {o for o, (t, _) in a.lacos.items() if t == "filho"} | {o for o, (t, _) in b.lacos.items() if t == "filho"}
    return n + sum(1 for o in adultos if o in sim.people and sim.people[o].alive_human)


class CicloVida:
    def __init__(self, cen) -> None:
        self.cen = cen
        self.sim = cen.sim
        self.r = random.Random(f"{self.sim.cfg.seed}-vida")
        self.info: dict[str, dict] = {}          # pid -> {"aniv": dia do ano, "limite": anos}
        self.gravidez: dict[str, dict] = {}      # pid da mãe -> {"desde": dia, "pai": pid, "sabe": bool}
        self.ultimo_parto: dict[str, int] = {}
        self.desejo: dict[str, int] = {}        # decidido pela pessoa (planejar_filhos)
        self.desejo_inicial: dict[str, int] = {}
        self.iniciado = False
        self.ultimo_dia = 0

    # ------------------------------------------------------------- montagem
    @staticmethod
    def corrigir_idades(sim, people) -> None:
        """Antes da família: idades coerentes com a ocupação (ninguém trabalha aos 9 anos nem se aposenta aos 20)."""
        r = random.Random(f"{sim.cfg.seed}-vida-idades")
        for q in people:
            if q.job == "estudante":
                continue
            if q.job == "aposentado":
                if q.age < 60:
                    q.age = r.randint(60, 88)
            elif q.age < 18 or q.age > 70:
                q.age = r.randint(18, 64)

    def _novo_limite(self, idade: float) -> float:
        p = self.cen.p
        teto = p["teto_idade"]
        for _ in range(30):
            lim = self.r.gauss(p["expectativa_vida"], p["desvio_vida"])
            if idade + 0.3 < lim <= teto:
                return round(lim, 2)
        return round(min(teto, max(idade + 0.3 + 5 * self.r.random(), idade + 0.3)), 2)

    def _desejo_dos_tracos(self, p: Person) -> int:
        t = p.traits
        x = (2.0 + 2.5 * (t.get("apego_familia", 0.5) - 0.5) + 1.5 * (t.get("religiosidade", 0.5) - 0.5)
             + self.r.gauss(0, 0.9))
        return max(0, min(int(self.cen.p["max_filhos"]), round(x)))

    def iniciar(self) -> None:
        if self.iniciado:
            return
        self.iniciado = True
        self.ultimo_dia = int(self.sim.tick * self.cen.dias)
        for q in sorted(self.sim.people.values(), key=lambda x: x.pid):
            if q.is_outsider:
                continue
            self._registrar(q)
            for d in q.dependentes:
                d.setdefault("aniv", self.r.randrange(365))
                d.setdefault("limite", self._novo_limite(d["idade"]))

    def _registrar(self, q: Person) -> None:
        if q.pid not in self.info:
            self.info[q.pid] = {"aniv": self.r.randrange(365), "limite": self._novo_limite(q.age)}
            self.desejo_inicial[q.pid] = self._desejo_dos_tracos(q)

    def desejo_de(self, pid: str) -> int:
        return self.desejo.get(pid, self.desejo_inicial.get(pid, 0))

    # ---------------------------------------------------------------- tempo
    def passar_tempo(self) -> None:
        """Chamado em progresso(): processa cada dia que termina neste turno."""
        self.iniciar()
        fim = int((self.sim.tick + 1) * self.cen.dias)
        while self.ultimo_dia < fim:
            self._dia(self.ultimo_dia)
            self.ultimo_dia += 1

    def _dia(self, dia: int) -> None:
        sim, cen = self.sim, self.cen
        doy = dia % 365
        for q in sorted(cen.vivos(), key=lambda x: x.pid):
            self._registrar(q)
            inf = self.info[q.pid]
            if not cen.p["envelhecimento"] and q.age >= cen.p["idade_corpo"]:
                self._riscos(q)                                 # sem velhice, mas com doença e acidente
                continue
            if doy == inf["aniv"]:
                q.age += 1
                self._aniversario(q)
            if not q.alive_human:
                continue
            exata = q.age + ((doy - inf["aniv"]) % 365) / 365
            if exata >= inf["limite"]:
                cen.matar(q, "velhice")
                continue
            self._riscos(q)
        for q in sorted(sim.people.values(), key=lambda x: x.pid):
            for d in list(q.dependentes):
                if not d["vivo"]:
                    continue
                d.setdefault("aniv", self.r.randrange(365))
                d.setdefault("limite", self._novo_limite(d["idade"]))
                if doy == d["aniv"]:
                    d["idade"] += 1
                    if d["idade"] >= cen.p["idade_autonomia"]:
                        self._crescer(q, d)
                        continue
                self._riscos_crianca(q, d)
        self._nascimentos(dia)

    # ------------------------------------------------------- corpo e acaso
    def _riscos(self, q: Person) -> None:
        r, cen = self.r, self.cen
        idade = q.age
        freq, gravidade = cen.risco_doenca(q)
        episodios_ano = (0.15 + 0.5 * (idade / 80) ** 3) * freq
        if r.random() < episodios_ano / 365:
            grav = r.random() ** 2 * (0.35 + 0.65 * min(1.0, idade / 90)) * (1.6 - q.saude) * gravidade
            q.saude = round(max(0.0, q.saude - grav), 4)
            if q.saude <= 0:
                cen.matar(q, "doenca")
                return
            self.sim.remember(q.pid, "senti", "fiquei doente" if grav < 0.4 else "fiquei gravemente doente", None,
                              5 if grav < 0.4 else 8)
            self.sim.log.emit(self.sim.tick, q.pid, "doenca", {"gravidade": round(grav, 2)}, status="engine",
                              visible_to=[q.pid])
        fora_do_transito = 0.5 if cen.p["transporte"] else 1.0     # as batidas são sorteadas a cada viagem
        if r.random() < (0.0012 if idade < 30 else 0.0008) / 365 * fora_do_transito:
            if r.random() < 0.4:
                cen.matar(q, "acidente")
                return
            q.saude = round(max(0.01, q.saude - 0.3 - 0.3 * r.random()), 4)
            q.wounded = True
            self.sim.remember(q.pid, "senti", "sofri um acidente e me machuquei", None, 8)
            self.sim.witness(lambda o: f"{self.sim.label(o, q)} sofreu um acidente e está ferido(a)", q.pos,
                             exclude=(q.pid,))
            self.sim.log.emit(self.sim.tick, q.pid, "acidente", {"fatal": False}, status="engine", visible_to=[q.pid])

    def _riscos_crianca(self, q: Person, d: dict) -> None:
        r, cen = self.r, self.cen
        episodios = 0.35 if d["idade"] < 5 else 0.15
        if r.random() < episodios / 365:
            grav = r.random() ** 2 * (0.5 if d["idade"] < 2 else 0.35) * (1.6 - d["saude"])
            d["saude"] = round(max(0.0, d["saude"] - grav), 4)
            if d["saude"] <= 0:
                cen.morte_crianca(q, d, "doenca")
        if d["vivo"] and r.random() < 0.0004 / 365:
            cen.morte_crianca(q, d, "acidente")

    # --------------------------------------------------------- calendário
    def _aniversario(self, q: Person) -> None:
        cen, sim = self.cen, self.sim
        if cen.p["escolha_profissional"]:                       # daqui em diante a escolha é da pessoa
            if q.job == "estudante" and q.age >= cen.p["idade_trabalho"]:
                if q.workplace:
                    sim.world.buildings[q.workplace].key_holders.discard(q.pid)
                q.job, q.workplace = "desempregado", None
                sim.remember(q.pid, "fiz", "terminei a escola", None, 7)
                sim.log.emit(sim.tick, q.pid, "fim_dos_estudos", {}, status="engine", visible_to=[q.pid])
            elif q.age == cen.p["idade_aposentadoria"] and q.job not in ("aposentado", "estudante"):
                sim.remember(q.pid, "ouvi", "já posso me aposentar, se quiser", None, 7)
            return
        if q.job == "estudante" and q.age >= cen.p["idade_trabalho"]:
            self._profissao(q)
        elif q.job not in ("aposentado", "estudante") and q.age >= cen.p["idade_aposentadoria"]:
            if q.workplace:
                sim.world.buildings[q.workplace].key_holders.discard(q.pid)
            antigo = q.job
            q.job, q.workplace = "aposentado", None
            sim.remember(q.pid, "fiz", f"me aposentei depois de anos como {antigo}", None, 7)
            sim.log.emit(sim.tick, q.pid, "aposentadoria", {"profissao": antigo}, status="engine", visible_to=[q.pid])

    def _profissao(self, q: Person) -> None:
        cen, sim, w = self.cen, self.sim, self.sim.world
        por_nome = {b.name: b for b in w.buildings.values()}
        trabalhando: dict[str, int] = {}
        for o in cen.vivos():
            if o.workplace:
                trabalhando[o.workplace] = trabalhando.get(o.workplace, 0) + 1
        distrito = w.districts.get(q.home) if w.districts else None
        opcoes = []
        for job, lugar in JOBS.items():
            if job in ("aposentado", "estudante") or lugar not in por_nome:
                continue
            b = por_nome[lugar]
            if distrito and w.districts.get(b.bid) not in (None, distrito):
                continue
            k = PESO_PROFISSAO.get(job)
            peso = 0.5 + (q.traits.get(k, 0.5) if k else 0.5)
            if lugar in cen.MERCADOS and trabalhando.get(b.bid, 0) == 0:
                peso *= 4                                   # vaga aberta: o mercado precisa de alguém
            opcoes.append((peso, job, b))
        if not opcoes:                                      # o bairro não tem emprego: trabalha onde houver
            opcoes = [(1.0, job, por_nome[lugar]) for job, lugar in JOBS.items()
                      if lugar and job != "estudante" and lugar in por_nome]
        if not opcoes:
            return
        x = self.r.random() * sum(p for p, _, _ in opcoes)
        for peso, job, b in opcoes:
            x -= peso
            if x <= 0:
                break
        if q.workplace:
            w.buildings[q.workplace].key_holders.discard(q.pid)
        q.job, q.workplace = job, b.bid
        b.key_holders.add(q.pid)
        from .psique import profissao
        sim.remember(q.pid, "fiz", f"comecei a trabalhar como {profissao(q)} na {b.name}", None, 7)
        sim.log.emit(sim.tick, q.pid, "primeiro_emprego", {"profissao": job, "lugar": b.bid}, status="engine",
                     visible_to=[q.pid])

    def _crescer(self, resp: Person, d: dict) -> None:
        """A criança dependente vira habitante: anda, fala, decide."""
        sim, cen, r, w = self.sim, self.cen, self.r, self.sim.world
        from .psique import TRACOS_NOVOS, sortear_passado, sortear_tracos
        resp.dependentes.remove(d)
        pais = [resp] + [sim.people[o] for o, (t, _) in sorted(resp.lacos.items()) if t == "conjuge"]
        n = 1 + max(int(pid[1:]) for pid in sim.people if pid[1:].isdigit())
        pid = f"h{n:02d}"
        partes = resp.name.split()
        sobrenome = partes[-1] if len(partes) > 1 else SURNAMES[sum(map(ord, resp.name)) % len(SURNAMES)]
        nome = f"{d['nome']} {sobrenome}"
        nomes = {p.name for p in sim.people.values()}
        if nome in nomes:
            nome = f"{d['nome']} {sobrenome} {'Filha' if d['genero'] == 'f' else 'Filho'}"
        k = 2
        while nome in nomes:
            nome, k = f"{d['nome']} {sobrenome} {k}", k + 1
        base = {k_: round(0.5 * sum(p.traits.get(k_, 0.5) for p in pais) / len(pais) + 0.5 * r.random(), 2)
                for k_ in ("coragem", "cautela", "sociabilidade", "lideranca", "ceticismo")}
        novos = sortear_tracos(r)
        for k_ in TRACOS_NOVOS:
            herdado = sum(p.traits.get(k_, 0.5) for p in pais) / len(pais)
            novos[k_] = round(max(0.0, min(1.0, 0.35 * herdado + 0.65 * novos[k_])), 2)
        casa = w.buildings[resp.home]
        looks = {p.appearance for p in sim.people.values()}
        look = f"{r.choice(BUILDS)}, de {r.choice(CLOTHES)}"
        for _ in range(50):
            if look not in looks:
                break
            look = f"{r.choice(BUILDS)}, de {r.choice(CLOTHES)}"
        escola = next((b for b in w.buildings.values() if b.name == JOBS["estudante"]), None)
        q = Person(pid=pid, name=nome, age=d["idade"], job="estudante", home=resp.home,
                   workplace=escola.bid if escola else None, traits={**base, **novos}, appearance=look,
                   pos=r.choice(casa.interior()))
        q.genero = d["genero"]
        q.passado = sortear_passado(r, q.traits, q.genero == "f")[:2]
        q.recursos = {"comida": round(d.get("comida", 0.0), 4), "dinheiro": 0.0}
        q.saude, q.fome, q.distrito = d["saude"], d["fome"], resp.distrito
        casa.key_holders.add(pid)
        if escola:
            escola.key_holders.add(pid)
        for g in w.gates.values():
            if resp.pid in g.key_holders and (not w.districts or w.districts.get(resp.home) == "centro"):
                g.key_holders.add(pid)
        for p in pais:
            if p.pid in sim.people:
                forca = round(0.75 + 0.25 * p.traits.get("apego_familia", 0.5), 2)
                p.lacos[pid] = ("filho", forca)
                q.lacos[p.pid] = ("pai", forca)
        for oid, (t, _) in sorted(resp.lacos.items()):
            if t == "filho" and oid != pid and oid in sim.people:
                irmao = sim.people[oid]
                irmao.lacos[pid] = ("irmao", 0.7)
                q.lacos[oid] = ("irmao", 0.7)
        q.known = {o for o in q.lacos} | {o.pid for o in sim.people.values() if o.home == q.home and o.pid != pid}
        for o in sim.people.values():
            if o.home == q.home and o.pid != pid:
                o.known.add(pid)
        sim.people[pid] = q
        sim.memories[pid] = []
        self._registrar(q)
        self.info[pid] = {"aniv": d["aniv"], "limite": d["limite"]}
        sim.log.add_person(q)
        sim.log.emit(sim.tick, pid, "surgimento", {"pos": list(q.pos), "status": q.status, "cresceu_de": resp.pid},
                     status="engine")
        sim.remember(pid, "fiz", f"agora tenho {q.age} anos e já ando sozinho(a) pela cidade", None, 5)
        cen.contadores["criancas_cresceram"] = cen.contadores.get("criancas_cresceram", 0) + 1

    # ----------------------------------------------------------- nascimentos
    def _nascimentos(self, dia: int) -> None:
        sim, cen, r = self.sim, self.cen, self.r
        p = cen.p
        for mae_pid in sorted(self.gravidez):
            g = self.gravidez[mae_pid]
            mae = sim.people[mae_pid]
            if not mae.alive_human or g.get("encerrada"):
                g["encerrada"] = True        # fica no registro: quem não soube da morte ainda pensa na gravidez
                continue
            dias = dia - g["desde"]
            if not g["sabe"] and dias >= 40:
                g["sabe"] = True
                sim.remember(mae_pid, "senti", "descobri que estou grávida", None, 9)
                pai = sim.people.get(g["pai"])
                if pai is not None and pai.alive_human and pai.home == mae.home:
                    sim.remember(pai.pid, "ouvi", f"{mae.name} está grávida", None, 9)
            perda = 0.12 / p["gestacao_dias"] * (3 if mae.fome > 0 or mae.saude < 0.5 else 1)
            if r.random() < perda:
                del self.gravidez[mae_pid]
                if g["sabe"]:
                    sim.remember(mae_pid, "senti", "perdi o bebê que esperava", None, 9)
                    mae.perdas.append(("o bebê que esperava", "gravidez", sim.tick))
                cen.contadores["gravidezes_perdidas"] = cen.contadores.get("gravidezes_perdidas", 0) + 1
                continue
            if dias >= p["gestacao_dias"]:
                del self.gravidez[mae_pid]
                self._parto(mae, sim.people.get(g["pai"]))
        dia_c = 1 - (1 - p["concepcao_mes"]) ** (1 / 30)
        for mae in sorted(cen.vivos(), key=lambda x: x.pid):
            if mae.genero != "f" or not 18 <= mae.age <= 44 or mae.pid in self.gravidez:
                continue
            if (dia - self.ultimo_parto.get(mae.pid, -10**6)) < p["intervalo_parto_dias"]:
                continue
            pai = next((sim.people[o] for o, (t, _) in sorted(mae.lacos.items())
                        if t == "conjuge" and sim.people[o].alive_human and sim.people[o].genero != "f"
                        and sim.people[o].home == mae.home), None)
            if pai is None or pai.age < 16:
                continue
            alvo = min(self.desejo_de(mae.pid), self.desejo_de(pai.pid), int(p["max_filhos"]))
            if _filhos_vivos_do_casal(sim, mae, pai) >= alvo:
                continue
            fert = 1.0 if mae.age <= 32 else max(0.0, (45 - mae.age) / 13)
            if mae.fome > 0 or mae.saude < 0.6:
                fert *= 0.3
            if r.random() < dia_c * fert:
                self.gravidez[mae.pid] = {"desde": dia, "pai": pai.pid, "sabe": False}

    def _parto(self, mae: Person, pai: Person | None) -> None:
        sim, cen, r = self.sim, self.cen, self.r
        from .psique import NOMES_CRIANCAS, feminino
        self.ultimo_parto[mae.pid] = int(sim.tick * cen.dias)
        fem = r.random() < 0.49
        usados = {d["nome"] for o in sim.people.values() for d in o.dependentes} | {o.name.split()[0] for o in sim.people.values()}
        pool = [n for n in NOMES_CRIANCAS if feminino(n) == fem and n not in usados] or \
               [n for n in NOMES_CRIANCAS if feminino(n) == fem]
        nome = pool[r.randrange(len(pool))]
        bebe = {"nome": nome, "idade": 0, "fome": 0, "saude": 0.9, "vivo": True, "genero": "f" if fem else "m",
                "comida": 0.0, "aniv": int(sim.tick * cen.dias) % 365, "limite": self._novo_limite(0)}
        mae.dependentes.append(bebe)
        cen.contadores["nascimentos"] = cen.contadores.get("nascimentos", 0) + 1
        rel = "minha filha" if fem else "meu filho"
        for o in (mae, pai):
            if o is not None and o.alive_human:
                sim.remember(o.pid, "vi", f"nasceu {rel} {nome}", None, 10)
        sim.log.emit(sim.tick, mae.pid, "nascimento", {"mae": mae.pid, "pai": pai.pid if pai else None, "nome": nome},
                     status="engine", visible_to=[o.pid for o in (mae, pai) if o is not None])
        if r.random() < 0.004:
            cen.matar(mae, "parto")
        elif r.random() < 0.006:
            cen.morte_crianca(mae, bebe, "parto")
