"""Motor: única autoridade sobre fatos. Percepção -> intenções -> validação -> efeitos -> registro.

É genérico: mapa, rotas, percepção parcial, fala, portas e portões, propostas e votos, memória e
registro. As regras próprias de cada universo (mordida, fome, inflação, meteoro, muro...) ficam no
cenário (`genesis/cenarios/`), chamado por ganchos em pontos fixos do turno.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .brains import Brain, Persona
from .brains.mock import is_warning
from .config import Scenario
from .entities import BUILDS, CLOTHES, DEAD, DESTROYED, FIRST_NAMES, HUMAN, INCUBATING, JOBS, SURNAMES, ZOMBIE, Person
from .eventlog import EventLog
from .intent import Intent
from .perception import Heard, Memory, Observation, Visible, retrieve
from .world import DIR_VEC, World


@dataclass
class Proposal:
    pid: str
    building: str
    author: str
    text: str
    procedure: str
    opened: int
    closes: int
    eligible: list[str] = field(default_factory=list)   # presentes quando a proposta foi aberta
    votes: dict[str, str] = field(default_factory=dict)
    status: str = "aberta"          # aberta | adotada | rejeitada


def compass(a: tuple[int, int], b: tuple[int, int]) -> str:
    dx, dy = b[0] - a[0], b[1] - a[1]
    ns = "N" if dy < 0 else ("S" if dy > 0 else "")
    lo = "L" if dx > 0 else ("O" if dx < 0 else "")
    if abs(dx) > 2 * abs(dy):
        ns = ""
    if abs(dy) > 2 * abs(dx):
        lo = ""
    return (ns + lo) or "aqui"


class Simulation:
    def __init__(self, scenario: Scenario, brain: Brain, log: EventLog | None = None,
                 run_id: str | None = None, arbitro=None) -> None:
        from .arbitro import ArbitroRegras
        self.cfg = scenario
        self.brain = brain
        self.arbitro = arbitro or ArbitroRegras()   # traduz ação livre em peça física (só propõe)
        self.log = log or EventLog()
        scenario.validate()
        self.cenario_cls = scenario.cenario_cls()
        prefix = "" if scenario.cenario == "surto" else f"{scenario.cenario}-"
        self.run_id = run_id or self.log.unique_run_id(f"s{scenario.seed}-{prefix}{scenario.condition}-{brain.name}")
        base = scenario.seed * 1000
        self.rng = {k: random.Random(base + i) for i, k in enumerate(
            ["pop", "order", "infect", "zombie", "engine", *self.cenario_cls.RNG_EXTRA, "psique"])}
        self.world = World()
        self.cenario = self.cenario_cls(self)
        self.cenario.preparar_mapa(self.world)
        self.people: dict[str, Person] = {}
        self.memories: dict[str, list[Memory]] = {}
        self.pending_heard: dict[str, list[Heard]] = {}
        self.pending_witnessed: dict[str, list[str]] = {}
        self.refs: dict[str, dict[str, str]] = {}          # observador -> rótulo -> pid
        self.seen_desc: dict[tuple[str, str], int] = {}
        self.street_goal: dict[str, tuple[int, int]] = {}
        self.proposals: dict[str, Proposal] = {}
        self.danger_logged: dict[str, float] = {}
        self.last_intent: dict[str, tuple[str, str, bool, str]] = {}   # acao, pensamento, aceita, resultado
        self.tick = 0
        self._setup()

    # ------------------------------------------------------------------ setup
    def _setup(self) -> None:
        c, r, w = self.cfg, self.rng["pop"], self.world
        self.log.start_run(self.run_id, c.seed, c.condition, self.brain.name, c.to_dict())
        if c.n_humans <= len(FIRST_NAMES):
            names = r.sample(FIRST_NAMES, c.n_humans)
        else:  # populações grandes: nome + sobrenome, sem repetição
            pool = [f"{f} {s}" for s in SURNAMES for f in FIRST_NAMES]
            names = r.sample(pool, c.n_humans)
        houses = [b for b in w.buildings.values() if b.kind == "casa"]
        by_name = {b.name: b for b in w.buildings.values()}
        jobs = list(JOBS)
        used_looks: set[str] = set()
        for i, name in enumerate(names):
            home = houses[i % len(houses)]
            job = r.choice(jobs)
            wp = by_name[JOBS[job]].bid if JOBS[job] else None
            look = f"{r.choice(BUILDS)}, de {r.choice(CLOTHES)}"
            tries = 0
            while look in used_looks and tries < 50:
                look, tries = f"{r.choice(BUILDS)}, de {r.choice(CLOTHES)}", tries + 1
            used_looks.add(look)
            traits = {k: round(r.random(), 2) for k in ("coragem", "cautela", "sociabilidade", "lideranca", "ceticismo")}
            p = Person(pid=f"h{i:02d}", name=name, age=r.randint(8, 85) if job != "estudante" else r.randint(8, 17),
                       job=job, home=home.bid, workplace=wp, traits=traits, appearance=look,
                       pos=r.choice(home.interior()))
            self.people[p.pid] = p
            home.key_holders.add(p.pid)
            if wp:
                w.buildings[wp].key_holders.add(p.pid)
        humans = list(self.people.values())
        for p in humans:   # conhece a família, os colegas e alguns vizinhos
            for q in humans:
                if q.pid != p.pid and (q.home == p.home or (q.workplace and q.workplace == p.workplace)):
                    p.known.add(q.pid)
            for q in r.sample(humans, min(10, len(humans))):
                if q.pid != p.pid:
                    p.known.add(q.pid)
        self.cenario.pos_povoar(r)
        from .psique import gerar
        gerar(self, self.rng["psique"], dependentes=self.cenario_cls.DEPENDENTES,
              fracao_sombria=float(c.params.get("fracao_sombria", 0.0)) if c.params else 0.0)
        for p in self.people.values():
            self.log.add_person(p)
            self.memories[p.pid] = []
            self.log.emit(0, p.pid, "surgimento", {"pos": list(p.pos), "status": p.status}, status="engine")
        self.log.commit()

    # ------------------------------------------------------------- utilidades
    def persona(self, p: Person) -> Persona:
        b = self.world.buildings
        from .psique import profissao, retrato
        return Persona(p.pid, p.name, p.age, p.job, b[p.home].name, b[p.workplace].name if p.workplace else None,
                       p.traits, retrato(self, p) if not p.is_outsider else "", profissao(p))

    @property
    def days_per_tick(self) -> float:
        return self.cfg.minutes_per_tick / 1440

    @property
    def ticks_per_day(self) -> int:
        return max(1, 1440 // self.cfg.minutes_per_tick)

    def time_text(self, t: int) -> tuple[str, int, bool]:
        minutes = self.cfg.start_hour * 60 + t * self.cfg.minutes_per_tick
        day, hour = minutes // 1440 + 1, (minutes % 1440) // 60
        if self.cfg.minutes_per_tick >= 1440:   # turnos longos: sem hora do dia
            year, doy = (day - 1) // 365 + 1, (day - 1) % 365 + 1
            return f"Ano {year}, dia {doy}", 12, False
        return f"Dia {day}, por volta das {hour:02d}h", hour, (hour >= 20 or hour < 6)

    def label(self, observer: Person, target: Person) -> str:
        if target.pid in observer.known and not target.is_outsider:
            return target.name
        return f"pessoa {target.appearance}"

    def description(self, target: Person) -> str:
        d = self.cenario.descrever(target)
        if d is not None:
            return d
        if target.status in (DEAD, DESTROYED):
            return "caído no chão, imóvel"
        return ""

    def can_see(self, observer: Person, target: Person, radius: int) -> bool:
        return (self.world.dist(observer.pos, target.pos) <= radius
                and self.world.line_of_sight(observer.pos, target.pos))

    def acting_humans(self) -> list[Person]:
        return [p for p in sorted(self.people.values(), key=lambda q: q.pid) if p.acts and not p.is_outsider]

    def witnesses(self, *positions: tuple[int, int], radius: int | None = None) -> list[Person]:
        _, _, night = self.time_text(self.tick)
        rad = radius or (self.cfg.sight_night if night else self.cfg.sight_day)
        out = []
        for p in self.acting_humans():
            if any(self.world.dist(p.pos, pos) <= rad and self.world.line_of_sight(p.pos, pos) for pos in positions):
                out.append(p)
        return out

    def remember(self, pid: str, kind: str, text: str, source: str | None, importance: float) -> None:
        self.memories[pid].append(Memory(self.tick, kind, text, source, importance))

    def occupants(self, bid: str) -> list[Person]:
        b = self.world.buildings[bid]
        return [p for p in self.acting_humans() if b.contains(p.pos)]

    # -------------------------------------------------------------- percepção
    def perceive(self, p: Person) -> Observation:
        w, t = self.world, self.tick
        text, hour, night = self.time_text(t)
        radius = self.cfg.sight_night if night else self.cfg.sight_day
        inside = w.building_of(p.pos)
        visible, labels = [], {}
        novel = False
        for q in sorted(self.people.values(), key=lambda q: q.pid):
            if q.pid == p.pid or not self.can_see(p, q, radius) or not self.cenario.visivel(q):
                continue
            lab = self.label(p, q)
            base, n = lab, 2
            while lab in labels:
                lab, n = f"{base} ({n})", n + 1
            labels[lab] = q.pid
            desc = self.description(q)
            visible.append(Visible(lab, w.dist(p.pos, q.pos), compass(p.pos, q.pos), desc))
            self.cenario.ao_ver(p, q)
            if desc and t - self.seen_desc.get((p.pid, q.pid), -99) >= 12:
                novel = True
                self.seen_desc[(p.pid, q.pid)] = t
                self.remember(p.pid, "vi", f"{lab}: {desc}, na {w.place_name(q.pos)}", None, 6)
        self.refs[p.pid] = labels
        door_note, can_lock = None, False
        b = inside
        if b is None:
            for cand in w.buildings.values():
                if w.dist(p.pos, cand.door) <= 1:
                    b = cand
        gate = w.gate_near(p.pos) if b is None else None
        if gate is not None:
            state = "arrombado" if gate.broken else ("fechado" if gate.door_closed() else "aberto")
            key = " (você tem autorização para passar)" if p.pid in gate.key_holders else ""
            door_note = f"{gate.name}: {state}{key}."
            can_lock = p.pid in gate.key_holders
        if b is not None:
            state = ("arrombada" if b.broken else
                     f"trancada e com barricada ({b.barricades})" if b.barricades else
                     "trancada" if b.locked else "aberta")
            key = " (você tem a chave)" if p.pid in b.key_holders else ""
            door_note = f"Porta da {b.name}: {state}{key}."
            can_lock = inside is not None or p.pid in b.key_holders
        heard = self.pending_heard.pop(p.pid, [])
        witnessed = self.pending_witnessed.pop(p.pid, [])
        props, rules = [], []
        if inside is not None:
            for pr in self.proposals.values():
                if pr.building != inside.bid:
                    continue
                author = self.people[pr.author]
                entry = {"id": pr.pid, "texto": pr.text, "procedimento": pr.procedure,
                         "autor": author.name if (author.pid in p.known or author.pid == p.pid) else f"pessoa {author.appearance}"}
                if pr.status == "aberta":
                    entry.update(fecha_em=pr.closes - t, meu_voto=pr.votes.get(p.pid))
                    props.append(entry)
                elif pr.status == "adotada":
                    rules.append(entry)
        state = self.cenario.estado_proprio(p)
        # saliência = informação NOVA (não repetir chamadas por algo que continua parado na frente)
        salience = 1.0 if (witnessed or heard or novel) else 0.0
        obs = Observation(
            tick=t, time_text=text, is_night=night, place=w.place_name(p.pos),
            inside=inside.name if inside else None, door_note=door_note, can_lock=can_lock,
            visible=visible, witnessed=witnessed, heard=heard, last_result=p.last_result, self_state=state,
            proposals=props, rules=rules, memories=retrieve(self.memories[p.pid], t, k=self.cenario_cls.MEMORIAS_POR_TURNO,
                                                         unicas=self.cenario_cls.MEMORIAS_UNICAS),
            places=[bb.name for bb in w.buildings.values()] + ["rua"], salience=salience,
            cenario=self.cfg.cenario, acoes=self.cenario.acoes_ativas(), turnos_por_dia=self.ticks_per_day)
        self.cenario.completar_obs(p, obs)
        return obs

    # ------------------------------------------------------------ comunicação
    def deliver_speech(self, speaker: Person, text: str, shout: bool, target_pid: str | None) -> list[str]:
        w = self.world
        radius = self.cfg.shout_radius if shout else self.cfg.speech_radius
        listeners = []
        for q in self.acting_humans():
            if q.pid == speaker.pid or w.dist(q.pos, speaker.pos) > radius:
                continue
            los = w.line_of_sight(q.pos, speaker.pos)
            if not los and not shout:
                continue
            if target_pid == q.pid:
                q.known.add(speaker.pid)   # quem fala com você se apresenta
            src = self.label(q, speaker) if los else None
            self.pending_heard.setdefault(q.pid, []).append(
                Heard("grito" if shout else "fala", src, text, to_me=(target_pid == q.pid)))
            imp = 7 if is_warning(text) else 4
            self.remember(q.pid, "ouvi", f'"{text}"', src or "voz desconhecida", imp)
            listeners.append(q.pid)
        self.ouvintes_fala, self.alvo_fala = listeners, target_pid    # para o cenário espalhar o que foi dito
        self.cenario.ao_falar(speaker, text, shout)
        return listeners

    def witness(self, text_fn, *positions, exclude=()) -> list[str]:
        ws = [p for p in self.witnesses(*positions) if p.pid not in exclude]
        for p in ws:
            txt = text_fn(p)
            self.pending_witnessed.setdefault(p.pid, []).append(txt)
            self.remember(p.pid, "vi", txt, None, 8)
        return [p.pid for p in ws]

    # -------------------------------------------------------------- resolução
    def resolve_target(self, p: Person, ref: str | None) -> Person | None:
        if not ref:
            return None
        labels = self.refs.get(p.pid, {})
        if ref in labels:
            return self.people[labels[ref]]
        low = ref.lower().strip()
        matches = [pid for lab, pid in labels.items() if lab.lower() == low]
        if not matches:
            matches = [pid for lab, pid in labels.items() if low in lab.lower() or lab.lower() in low]
        if len(matches) == 1:
            return self.people[matches[0]]
        return None  # inexistente ou ambíguo: o motor não adivinha

    def resolve_place(self, name: str | None) -> str | None:
        if not name:
            return None
        low = name.lower()
        if "rua" in low or "praça" in low:
            return "rua"
        for b in self.world.buildings.values():
            if b.name.lower() == low or low in b.name.lower() or b.name.lower() in low:
                return b.bid
        import difflib      # erro de digitação do agente ("Mercaria Central"): o lugar é conhecido, o nome saiu torto
        nomes = {b.name.lower(): b.bid for b in self.world.buildings.values()}
        perto = difflib.get_close_matches(low, list(nomes), n=1, cutoff=0.82)
        return nomes[perto[0]] if perto else None

    def apply(self, p: Person, it: Intent) -> tuple[bool, str, dict, list[str]]:
        """Valida e executa. Devolve (aceita, resultado visível, payload, visible_to)."""
        w, t, a = self.world, self.tick, it.acao
        here = w.building_of(p.pos)
        if a not in self.cenario.acoes_ativas():
            return False, "Isso não é possível neste mundo.", {}, []
        custom = self.cenario.aplicar(p, it)
        if custom is not None:
            return custom
        if a == "esperar":
            return True, "Você esperou.", {}, []
        if a == "mover":
            if not it.direcao:
                return False, "Faltou a direção.", {}, []
            dx, dy = DIR_VEC[it.direcao]
            nxt = (p.pos[0] + dx, p.pos[1] + dy)
            if not w.passable(nxt) or not w.adjacent_open(p.pos, nxt):
                return False, "Não dá para andar nessa direção.", {}, []
            p.pos = nxt
            return True, "Você andou.", {"pos": list(nxt)}, []
        if a == "ir_para":
            origem = p.pos
            dest = self.resolve_place(it.destino)
            if dest is None:
                return False, f"Você não conhece o lugar '{it.destino}'.", {}, []
            if dest == "rua":
                if here is None and p.pid in self.street_goal and p.pos == self.street_goal[p.pid]:
                    return True, "Você está na rua.", {"chegou": True}, []
                goal = self.street_goal.get(p.pid)
                if goal is None or p.pos == goal:
                    goal = self.rng["engine"].choice(w.street_cells())
                    self.street_goal[p.pid] = goal
            else:
                b = w.buildings[dest]
                if b.contains(p.pos):
                    return True, f"Você já está na {b.name}.", {"chegou": True}, []
                cells = b.interior()
                goal = cells[(int(p.pid[1:]) * 7) % len(cells)]
            opened = w.gates_open_for(p.pid)
            step = w.next_step(p.pos, goal, opened)
            if step is None and here is not None and here.door_closed():
                return False, f"A porta da {here.name}, onde você está, está trancada.", {"destino": dest}, []
            if step is None:
                b = w.buildings[dest] if dest != "rua" else None
                if b is not None and b.door_closed():
                    out = b.outside_door()
                    if p.pos == out or w.dist(p.pos, b.door) <= 1:
                        return False, f"A porta da {b.name} está trancada.", {"destino": dest}, []
                    step = w.next_step(p.pos, out, opened)
                if step is None:
                    blocking = w.blocking_gate(p.pos, goal)
                    if blocking is not None:   # vai até o portão e para ali (pode gritar, pedir, forçar...)
                        near = [c for c in ((blocking.pos[0] + dx, blocking.pos[1] + dy) for dx, dy in DIR_VEC.values())
                                if w.passable(c) and (c == p.pos or w.next_step(p.pos, c, opened) is not None)]
                        if near and p.pos not in near:
                            target = min(near, key=lambda c: (w.dist(c, goal), c))
                            for _ in range(max(1, self.cfg.passos_por_turno)):
                                nxt = w.next_step(p.pos, target, opened)
                                if nxt is None or p.pos == target:
                                    break
                                p.pos = nxt
                        return True, (f"Você foi até o {blocking.name}, mas ele está fechado; "
                                      f"só passa quem tem autorização."), \
                            {"destino": dest, "portao": blocking.gid, "bloqueado": True, "pos": list(p.pos)}, []
                    return False, "Não há caminho até lá.", {"destino": dest}, []
            p.pos = step
            for _ in range(self.cfg.passos_por_turno - 1):   # turnos longos: anda vários passos
                if p.pos == goal:
                    break
                nxt = w.next_step(p.pos, goal, opened)
                if nxt is None:
                    break
                p.pos = nxt
            chegou = p.pos == goal if dest == "rua" else w.buildings[dest].contains(p.pos)
            nota = self.cenario.depois_de_mover(p, origem, it)
            if nota:
                return True, f"Você foi em direção à {it.destino} {nota}.", {
                    "destino": dest, "pos": list(p.pos), "chegou": chegou, "meio": nota}, []
            return True, f"Você caminhou em direção à {it.destino}.", {
                "destino": dest, "pos": list(p.pos), "chegou": chegou,
            }, []
        if a in ("falar", "gritar"):
            if not it.texto:
                return False, "Você não disse nada.", {}, []
            tgt = self.resolve_target(p, it.alvo) if a == "falar" else None
            heard = self.deliver_speech(p, it.texto, a == "gritar", tgt.pid if tgt else None)
            return True, ("Você gritou." if a == "gritar" else "Você falou."), \
                {"texto": it.texto, "alvo": tgt.pid if tgt else None, "aviso": is_warning(it.texto)}, heard
        if a in ("trancar_porta", "destrancar_porta", "barricar"):
            b = here
            if b is None:
                for cand in w.buildings.values():
                    if w.dist(p.pos, cand.door) <= 1:
                        b = cand
            if b is None and (g := w.gate_near(p.pos)) is not None:
                return self.gate_action(p, g, a)
            if b is None:
                return False, "Não há porta ao seu alcance.", {}, []
            if here is None and (a == "barricar" or p.pid not in b.key_holders):
                return False, f"Você não tem como fazer isso pelo lado de fora da {b.name}.", {}, []
            if b.broken:
                return False, f"A porta da {b.name} foi arrombada e não fecha mais.", {}, []
            if any(q.pos == b.door for q in self.people.values() if q.status not in (DEAD, DESTROYED)):
                return False, "Tem alguém parado na porta.", {}, []
            inside = [q.pid for q in self.occupants(b.bid) if q.pid != p.pid]
            if a == "trancar_porta":
                if b.locked:
                    return False, f"A porta da {b.name} já está trancada.", {}, []
                b.locked, b.door_hp = True, self.cfg.door_hp
                return True, f"Você trancou a porta da {b.name}.", {"predio": b.bid}, inside
            if a == "destrancar_porta":
                if not b.locked and not b.barricades:
                    return False, f"A porta da {b.name} já está aberta.", {}, []
                b.locked, b.barricades, b.door_hp = False, 0, 0
                return True, f"Você abriu a porta da {b.name}.", {"predio": b.bid}, inside
            if b.barricades >= self.cfg.max_barricades:
                return False, "Não há mais nada para empilhar na porta.", {}, []
            b.locked = True
            b.barricades += 1
            b.door_hp = max(b.door_hp, self.cfg.door_hp) + self.cfg.barricade_hp
            return True, f"Você empilhou móveis contra a porta da {b.name}.", {"predio": b.bid}, inside
        if a in ("atacar", "fugir"):
            tgt = self.resolve_target(p, it.alvo)
            if tgt is None:
                return False, f"Você não vê '{it.alvo}' por perto (ou há mais de uma pessoa com essa descrição).", {}, []
            if a == "fugir":
                nxt = w.step_away(p.pos, tgt.pos)
                if nxt == p.pos:
                    return False, "Você não tem para onde correr.", {"de": tgt.pid}, []
                p.pos = nxt
                return True, f"Você correu para longe de {it.alvo}.", {"de": tgt.pid, "pos": list(nxt)}, []
            if not w.adjacent_open(p.pos, tgt.pos) or tgt.status in (DEAD, DESTROYED):
                return False, f"{it.alvo} não está ao seu alcance.", {}, []
            outcome = self.cenario.resolver_ataque(p, tgt)
            seen = self.witness(lambda o: f"{self.label(o, p)} atacou {self.label(o, tgt)}",
                                p.pos, exclude=(p.pid,))
            if outcome == "derrubou":
                self.log.emit(t, p.pid, "morte", {"vitima": tgt.pid, "causa": "ataque"}, status="engine",
                              visible_to=seen)
            return True, f"Você atacou {it.alvo} e {outcome}.", {"alvo": tgt.pid, "resultado": outcome}, seen
        if a == "propor_regra":
            if here is None:
                return False, "Só dá para propor regras dentro de um prédio, com outras pessoas.", {}, []
            others = [q.pid for q in self.occupants(here.bid) if q.pid != p.pid]
            if not others:
                return False, "Não há ninguém aqui para concordar com regras.", {}, []
            if not it.texto:
                return False, "A proposta precisa de um texto.", {}, []
            proc = it.procedimento or "maioria"
            prid = f"p{len(self.proposals) + 1:03d}"
            pr = Proposal(prid, here.bid, p.pid, it.texto, proc, t, t + self.cfg.proposal_duration,
                          eligible=sorted([p.pid] + others))
            pr.votes[p.pid] = "sim"
            if proc == "decreto":
                pr.status = "adotada"
            self.proposals[prid] = pr
            for q in others:
                self.pending_heard.setdefault(q, []).append(
                    Heard("fala", self.label(self.people[q], p), f"Proponho uma regra: {it.texto}"))
            return True, f"Você propôs a regra {prid}.", {"proposta": prid, "predio": here.bid, "texto": it.texto,
                                                          "procedimento": proc}, others
        if a == "votar":
            pr = self.proposals.get(it.proposta_id or "")
            if pr is None or here is None or pr.building != here.bid:
                return False, "Não há essa proposta aqui.", {}, []
            if pr.status == "rejeitada" or (pr.status == "aberta" and t >= pr.closes):
                return False, "Essa votação já terminou.", {}, []
            if pr.status == "adotada" and pr.procedure != "decreto":
                return False, "Essa votação já terminou.", {}, []
            if p.pid in pr.votes:
                return False, "Você já votou nessa proposta.", {}, []
            if p.pid not in pr.eligible:
                return False, "Você não estava aqui quando a proposta foi aberta; não pode votar nela.", {}, []
            if not it.voto:
                return False, "Faltou o voto.", {}, []
            pr.votes[p.pid] = it.voto
            return True, f"Você votou {it.voto} na {pr.pid}.", {"proposta": pr.pid, "voto": it.voto}, []
        return False, "Ação desconhecida.", {}, []

    # ------------------------------------------------------- portas e portões
    def hit_door(self, b, actor: str, noise: str, damage: int = 1) -> bool:
        """Golpe numa porta fechada. Devolve True se ela foi arrombada."""
        t = self.tick
        b.door_hp -= damage
        inside = self.occupants(b.bid)
        for q in inside:
            self.pending_heard.setdefault(q.pid, []).append(Heard("batidas", None, f"{noise} na porta da {b.name}"))
        self.log.emit(t, actor, "batidas", {"predio": b.bid, "porta_hp": b.door_hp}, status="engine",
                      visible_to=[q.pid for q in inside])
        if b.door_hp <= 0:
            b.broken, b.locked, b.barricades = True, False, 0
            seen = [q.pid for q in inside]
            for q in inside:
                self.pending_witnessed.setdefault(q.pid, []).append(f"a porta da {b.name} foi arrombada")
            self.log.emit(t, actor, "porta_arrombada", {"predio": b.bid}, status="engine", visible_to=seen)
            return True
        return False

    def gate_action(self, p: Person, g, a: str) -> tuple[bool, str, dict, list[str]]:
        if g.broken:
            return False, f"O {g.name} foi arrombado e não fecha mais.", {}, []
        if p.pid not in g.key_holders:
            return False, f"Você não tem autorização para mexer no {g.name}.", {}, []
        seen = [q.pid for q in self.witnesses(g.pos) if q.pid != p.pid]
        if a in ("trancar_porta", "barricar"):
            if g.locked:
                return False, f"O {g.name} já está fechado.", {}, []
            g.locked, g.door_hp = True, g.hp_max
            return True, f"Você fechou o {g.name}.", {"portao": g.gid}, seen
        if not g.locked:
            return False, f"O {g.name} já está aberto.", {}, []
        g.locked = False
        return True, f"Você abriu o {g.name}.", {"portao": g.gid}, seen

    # ------------------------------------------------------------ progressão
    def close_proposals(self) -> None:
        t = self.tick
        for pr in self.proposals.values():
            if pr.status != "aberta" or t < pr.closes:
                continue
            yes = sum(v == "sim" for v in pr.votes.values())
            no = sum(v == "nao" for v in pr.votes.values())
            quorum = len(pr.votes) * 2 > len(pr.eligible)       # mais da metade dos elegíveis votou
            if pr.procedure == "unanimidade":
                ok = yes == len(pr.eligible) and yes >= 2
            else:
                ok = quorum and yes > no
            pr.status = "adotada" if ok else "rejeitada"
            inside = [q.pid for q in self.occupants(pr.building)]
            self.log.emit(t, None, "votacao_encerrada", {"proposta": pr.pid, "resultado": pr.status,
                                                         "sim": yes, "nao": no, "votos": pr.votes,
                                                         "elegiveis": pr.eligible, "quorum": quorum},
                          status="engine", visible_to=inside)

    # -------------------------------------------------------------------- tick
    def step(self) -> None:
        t = self.tick
        self.cenario.inicio_turno()
        humans = self.acting_humans()
        obs = {p.pid: self.perceive(p) for p in humans}
        order = [p.pid for p in humans]
        self.rng["order"].shuffle(order)
        receber_resultado = getattr(self.brain, "receber_resultado", None)
        for pid in order:
            p = self.people[pid]
            if not p.acts:
                continue
            if hasattr(self.brain, "refletir"):                # o cérebro com LLM pensa sobre a própria vida
                mem = retrieve(self.memories[pid], t, k=25, unicas=True)
                for c in self.brain.refletir(self.persona(p), [m.text for m in mem], obs[pid]):
                    self.remember(pid, "pensei", c, None, 7)
                    self.log.emit(t, pid, "reflexao", {"texto": c}, status="engine", visible_to=[pid])
            intent = self.brain.decide(self.persona(p), obs[pid])
            ok, result, payload, seen = self.apply(p, intent)
            chegou = payload.pop("chegou", None)   # retorno interno da rota; o evento mantém o formato anterior
            p.last_result = result
            self.last_intent[pid] = (intent.acao, intent.pensamento or "", ok, result)
            origin = getattr(self.brain, "origin", {}).get(pid, "regras")
            payload = {"intencao": intent.model_dump(exclude_none=True), "origem": origin, **payload}
            self.log.emit(t, pid, intent.acao, payload, status="accepted" if ok else "rejected",
                          reason=None if ok else result, visible_to=seen)
            if receber_resultado is not None:
                if not ok or payload.get("bloqueado") or payload.get("sucesso") is False:
                    estado = "bloqueada"
                elif chegou is False or payload.get("indo_para"):
                    estado = "em_andamento"
                else:
                    estado = "concluida"
                receber_resultado(pid, t, estado, result)
            if intent.acao not in ("esperar", "mover", "ir_para") or not ok:
                mem = self.memories[pid]
                if not mem or mem[-1].text != result:
                    self.remember(pid, "fiz", result, None, 4 if ok else 2)
            if intent.perigo is not None:
                p.danger = intent.perigo
            if intent.perigo is not None and abs(intent.perigo - self.danger_logged.get(pid, 0.0)) >= 0.1:
                self.danger_logged[pid] = intent.perigo
                self.log.emit(t, pid, "crenca", {"perigo": intent.perigo}, status="engine", visible_to=[pid])
        self.cenario.depois_das_acoes()
        self.cenario.progresso()
        self.close_proposals()
        if self.cfg.snapshot_every and t % self.cfg.snapshot_every == 0:
            self.log.save_snapshot(t, self.snapshot())
        self.log.commit()
        self.tick += 1

    def advance(self, ticks: int, stop_when_empty: bool = True, ao_turno=None) -> bool:
        """Avança turnos sem encerrar o registro. Retorna True se chegou a uma condição de parada."""
        for _ in range(ticks):
            self.step()
            if ao_turno is not None:
                ao_turno(self)
            if (stop_when_empty and not self.acting_humans()) or self.cenario.deve_parar():
                return True
        return False

    def run(self, ticks: int | None = None, stop_when_empty: bool = True, ao_turno=None) -> None:
        self.advance(ticks if ticks is not None else self.cfg.ticks, stop_when_empty, ao_turno)
        fim = self.census()
        ind = self.cenario.indicadores()
        if ind:
            fim["indicadores"] = ind
        self.log.emit(self.tick, None, "fim", fim, status="engine")
        self.log.commit()

    def snapshot(self, observer_view: bool = True) -> dict:
        """Estado para a interface (modo observador: visão global, NUNCA vai para prompts)."""
        w = self.world
        return {
            "versao": 1, "run_id": self.run_id, "tick": self.tick,
            "relogio": self.time_text(self.tick)[0], "cenario": self.cfg.cenario, "condicao": self.cfg.condition,
            "pessoas": [{"id": p.pid, "nome": p.name, "pos": list(p.pos), "estado": p.status,
                         "ferido": p.wounded, "perigo": p.danger if not p.is_outsider else None,
                         "forasteiro": p.is_outsider}
                        for p in sorted(self.people.values(), key=lambda q: q.pid)],
            "portas": [{"predio": b.bid, "trancada": b.locked, "barricadas": b.barricades,
                        "arrombada": b.broken, "hp": b.door_hp} for b in w.buildings.values()],
            "propostas": [{"id": pr.pid, "predio": pr.building, "autor": pr.author, "texto": pr.text,
                           "procedimento": pr.procedure, "status": pr.status, "votos": dict(pr.votes),
                           "elegiveis": pr.eligible} for pr in self.proposals.values()],
            "censo": self.census(),
            "indicadores": self.cenario.indicadores(),
            "rng": {k: repr(v.getstate()[1][:2]) for k, v in self.rng.items()} if observer_view else None,
        }

    def census(self) -> dict:
        locals_ = [p for p in self.people.values() if not p.is_outsider]
        count = {s: sum(p.status == s for p in locals_) for s in (HUMAN, INCUBATING, ZOMBIE, DEAD, DESTROYED)}
        sheltered = sum(1 for p in locals_ if p.alive_human and (b := self.world.building_of(p.pos)) and b.door_closed())
        return {"tick": self.tick, **count, "abrigados": sheltered, "populacao": len(locals_),
                **self.cenario.censo_extra()}
