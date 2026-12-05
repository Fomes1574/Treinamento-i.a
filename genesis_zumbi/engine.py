"""Motor: única autoridade sobre fatos. Percepção -> intenções -> validação -> efeitos -> registro."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .brains import Brain, Persona
from .brains.mock import is_warning
from .config import Scenario
from .entities import (BUILDS, CLOTHES, DEAD, DESTROYED, FIRST_NAMES, HUMAN, INCUBATING, JOBS, SURNAMES,
                       ZOMBIE, Person)
from .eventlog import EventLog
from .intent import Intent
from .perception import PHENOTYPE, Heard, Memory, Observation, Visible, retrieve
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
                 run_id: str | None = None) -> None:
        self.cfg = scenario
        self.brain = brain
        self.log = log or EventLog()
        scenario.validate()
        self.run_id = run_id or self.log.unique_run_id(f"s{scenario.seed}-{scenario.condition}-{brain.name}")
        base = scenario.seed * 1000
        self.rng = {k: random.Random(base + i) for i, k in enumerate(
            ["pop", "order", "infect", "zombie", "engine"])}
        self.world = World()
        self.people: dict[str, Person] = {}
        self.memories: dict[str, list[Memory]] = {}
        self.pending_heard: dict[str, list[Heard]] = {}
        self.pending_witnessed: dict[str, list[str]] = {}
        self.refs: dict[str, dict[str, str]] = {}          # observador -> rótulo -> pid
        self.seen_pairs: set[tuple[str, str]] = set()
        self.seen_desc: dict[tuple[str, str], int] = {}
        self.zstate: dict[str, dict] = {}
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
        edge = sorted(w.street_cells(), key=lambda cc: (cc[0], abs(cc[1] - 16)))
        for k in range(c.n_zombie_seed):
            z = Person(pid=f"z{k:02d}", name="forasteiro", age=40, job="desconhecido", home="", workplace=None,
                       traits={}, appearance=f"desconhecido, de {r.choice(['jaqueta preta', 'casaco rasgado', 'camisa suja'])}",
                       pos=edge[k], status=ZOMBIE, is_outsider=True)
            self.people[z.pid] = z
        for p in self.people.values():
            self.log.add_person(p)
            self.memories[p.pid] = []
            self.log.emit(0, p.pid, "surgimento", {"pos": list(p.pos), "status": p.status}, status="engine")
        self.log.commit()

    # ------------------------------------------------------------- utilidades
    def persona(self, p: Person) -> Persona:
        b = self.world.buildings
        return Persona(p.pid, p.name, p.age, p.job, b[p.home].name, b[p.workplace].name if p.workplace else None,
                       p.traits)

    def time_text(self, t: int) -> tuple[str, int, bool]:
        minutes = self.cfg.start_hour * 60 + t * self.cfg.minutes_per_tick
        day, hour = minutes // 1440 + 1, (minutes % 1440) // 60
        return f"Dia {day}, por volta das {hour:02d}h", hour, (hour >= 20 or hour < 6)

    def label(self, observer: Person, target: Person) -> str:
        if target.pid in observer.known and not target.is_outsider:
            return target.name
        return f"pessoa {target.appearance}"

    def description(self, target: Person) -> str:
        if target.status == ZOMBIE:
            return PHENOTYPE[self.cfg.condition]
        if target.status in (DEAD, DESTROYED):
            return "caído no chão, imóvel"
        return "com uma ferida de mordida no braço" if target.wounded else ""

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
            if q.pid == p.pid or not self.can_see(p, q, radius):
                continue
            lab = self.label(p, q)
            base, n = lab, 2
            while lab in labels:
                lab, n = f"{base} ({n})", n + 1
            labels[lab] = q.pid
            desc = self.description(q)
            visible.append(Visible(lab, w.dist(p.pos, q.pos), compass(p.pos, q.pos), desc))
            if q.status == ZOMBIE and (p.pid, q.pid) not in self.seen_pairs:
                self.seen_pairs.add((p.pid, q.pid))
                self.log.emit(t, p.pid, "avistamento", {"observador": p.pid, "alvo": q.pid,
                                                        "distancia": w.dist(p.pos, q.pos)},
                              status="engine", visible_to=[p.pid])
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
        state = ["você tem uma mordida no braço, que arde"] if p.wounded else []
        # saliência = informação NOVA (não repetir chamadas por algo que continua parado na frente)
        salience = 1.0 if (witnessed or heard or novel) else 0.0
        obs = Observation(
            tick=t, time_text=text, is_night=night, place=w.place_name(p.pos),
            inside=inside.name if inside else None, door_note=door_note, can_lock=can_lock,
            visible=visible, witnessed=witnessed, heard=heard, last_result=p.last_result, self_state=state,
            proposals=props, rules=rules, memories=retrieve(self.memories[p.pid], t),
            places=[bb.name for bb in w.buildings.values()] + ["rua"], salience=salience)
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
        if shout:
            for z in self.people.values():
                if z.status == ZOMBIE and w.dist(z.pos, speaker.pos) <= self.cfg.zombie_hear_shout:
                    self.zstate.setdefault(z.pid, {})["heard"] = (speaker.pos, self.tick)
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
        return None

    def apply(self, p: Person, it: Intent) -> tuple[bool, str, dict, list[str]]:
        """Valida e executa. Devolve (aceita, resultado visível, payload, visible_to)."""
        w, t, a = self.world, self.tick, it.acao
        here = w.building_of(p.pos)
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
            dest = self.resolve_place(it.destino)
            if dest is None:
                return False, f"Você não conhece o lugar '{it.destino}'.", {}, []
            if dest == "rua":
                if here is None and p.pid in self.street_goal and p.pos == self.street_goal[p.pid]:
                    return True, "Você está na rua.", {}, []
                goal = self.street_goal.get(p.pid)
                if goal is None or p.pos == goal:
                    goal = self.rng["engine"].choice(w.street_cells())
                    self.street_goal[p.pid] = goal
            else:
                b = w.buildings[dest]
                if b.contains(p.pos):
                    return True, f"Você já está na {b.name}.", {}, []
                cells = b.interior()
                goal = cells[(int(p.pid[1:]) * 7) % len(cells)]
            step = w.next_step(p.pos, goal)
            if step is None and here is not None and here.door_closed():
                return False, f"A porta da {here.name}, onde você está, está trancada.", {"destino": dest}, []
            if step is None:
                b = w.buildings[dest] if dest != "rua" else None
                if b is not None and b.door_closed():
                    out = b.outside_door()
                    if p.pos == out or w.dist(p.pos, b.door) <= 1:
                        return False, f"A porta da {b.name} está trancada.", {"destino": dest}, []
                    step = w.next_step(p.pos, out)
                if step is None:
                    return False, "Não há caminho até lá.", {"destino": dest}, []
            p.pos = step
            return True, f"Você caminhou em direção à {it.destino}.", {"destino": dest, "pos": list(step)}, []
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
            r = self.rng["infect"]
            outcome = "errou"
            if tgt.status == ZOMBIE and r.random() < self.cfg.human_kill_zombie_prob:
                tgt.status, outcome = DESTROYED, "derrubou"
            elif tgt.alive_human and r.random() < self.cfg.human_hurt_human_prob:
                tgt.status, outcome = DEAD, "derrubou"
                tgt.reanimate_at = t + self.cfg.reanimation_ticks if tgt.turn_at is not None else None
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

    # ----------------------------------------------------------------- zumbis
    def zombie_act(self, z: Person) -> None:
        w, t, c = self.world, self.tick, self.cfg
        rz, ri = self.rng["zombie"], self.rng["infect"]
        st = self.zstate.setdefault(z.pid, {})
        # regra do cenário: atacantes ignoram quem já foi mordido
        targets = [h for h in self.acting_humans() if h.status == HUMAN]
        prey = [h for h in targets if w.adjacent_open(z.pos, h.pos)]
        if prey:
            victim = prey[rz.randrange(len(prey))]
            if ri.random() < c.bite_prob:
                killed = ri.random() < c.bite_kills_prob
                if killed:
                    victim.status, victim.reanimate_at = DEAD, t + c.reanimation_ticks
                else:
                    victim.status, victim.wounded = INCUBATING, True
                    victim.turn_at = t + ri.randint(c.incubation_min, c.incubation_max)
                seen = self.witness(lambda o: f"{self.label(o, z)} mordeu {self.label(o, victim)}",
                                    z.pos, victim.pos, exclude=(victim.pid,))
                self.remember(victim.pid, "fiz", f"{self.label(victim, z)} me mordeu", None, 10)
                victim.last_result = f"{self.label(victim, z)} mordeu seu braço!"
                self.log.emit(t, z.pid, "mordida", {"vitima": victim.pid, "matou": killed},
                              status="engine", visible_to=seen + [victim.pid])
                if killed:
                    self.log.emit(t, z.pid, "morte", {"vitima": victim.pid, "causa": "mordida"},
                                  status="engine", visible_to=seen)
                else:
                    self.deliver_speech(victim, "Aaaah! Socorro!", True, None)
            return
        if (t + int(z.pid[1:])) % c.zombie_move_every:
            return
        goal = None
        visible = [h for h in targets
                   if w.dist(z.pos, h.pos) <= c.zombie_sight and w.line_of_sight(z.pos, h.pos)]
        if visible:
            h = min(visible, key=lambda h: (w.dist(z.pos, h.pos), h.pid))
            goal = h.pos
            st["last"] = (h.pos, t)
        elif "heard" in st and t - st["heard"][1] <= 6:
            goal = st["heard"][0]
        elif "last" in st and t - st["last"][1] <= 30:
            goal = st["last"][0]
        if goal is None:
            opts = [(z.pos[0] + dx, z.pos[1] + dy) for dx, dy in DIR_VEC.values()]
            opts = [o for o in opts if w.passable(o)]
            if opts:
                self._zmove(z, opts[rz.randrange(len(opts))], "vagando")
            return
        step = w.next_step(z.pos, goal)
        if step is not None:
            self._zmove(z, step, "perseguindo" if visible else "seguindo_som")
            return
        b = w.building_of(goal)
        if b is not None and b.door_closed():
            if w.dist(z.pos, b.door) <= 1:
                b.door_hp -= 1
                inside = self.occupants(b.bid)
                for q in inside:
                    self.pending_heard.setdefault(q.pid, []).append(
                        Heard("batidas", None, f"batidas fortes na porta da {b.name}"))
                self.log.emit(t, z.pid, "batidas", {"predio": b.bid, "porta_hp": b.door_hp}, status="engine",
                              visible_to=[q.pid for q in inside])
                if b.door_hp <= 0:
                    b.broken, b.locked, b.barricades = True, False, 0
                    seen = [q.pid for q in inside]
                    for q in inside:
                        self.pending_witnessed.setdefault(q.pid, []).append(f"a porta da {b.name} foi arrombada")
                    self.log.emit(t, z.pid, "porta_arrombada", {"predio": b.bid}, status="engine", visible_to=seen)
            else:
                nxt = w.next_step(z.pos, b.outside_door())
                if nxt:
                    self._zmove(z, nxt, "indo_a_porta")

    def _zmove(self, z: Person, pos: tuple[int, int], why: str) -> None:
        if pos == z.pos:
            return
        z.pos = pos
        self.log.emit(self.tick, z.pid, "mover_atacante", {"pos": list(pos), "motivo": why}, status="engine")

    # ------------------------------------------------------------ progressão
    def progress(self) -> None:
        t = self.tick
        for p in sorted(self.people.values(), key=lambda q: q.pid):
            if p.status == INCUBATING and p.turn_at is not None and t >= p.turn_at:
                p.status = ZOMBIE
                seen = self.witness(lambda o: f"{self.label(o, p)} desabou no chão e depois se levantou",
                                    p.pos, exclude=(p.pid,))
                self.log.emit(t, p.pid, "transformacao", {"pos": list(p.pos)}, status="engine", visible_to=seen)
            elif p.status == DEAD and p.reanimate_at is not None and t >= p.reanimate_at:
                p.status, p.reanimate_at = ZOMBIE, None
                seen = self.witness(lambda o: f"{self.label(o, p)}, que estava caído, se levantou",
                                    p.pos, exclude=(p.pid,))
                self.log.emit(t, p.pid, "transformacao", {"pos": list(p.pos), "reanimado": True},
                              status="engine", visible_to=seen)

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
        humans = self.acting_humans()
        obs = {p.pid: self.perceive(p) for p in humans}
        order = [p.pid for p in humans]
        self.rng["order"].shuffle(order)
        for pid in order:
            p = self.people[pid]
            if not p.acts:
                continue
            intent = self.brain.decide(self.persona(p), obs[pid])
            ok, result, payload, seen = self.apply(p, intent)
            p.last_result = result
            self.last_intent[pid] = (intent.acao, intent.pensamento or "", ok, result)
            origin = getattr(self.brain, "origin", {}).get(pid, "regras")
            payload = {"intencao": intent.model_dump(exclude_none=True), "origem": origin, **payload}
            self.log.emit(t, pid, intent.acao, payload, status="accepted" if ok else "rejected",
                          reason=None if ok else result, visible_to=seen)
            if intent.acao not in ("esperar", "mover", "ir_para") or not ok:
                mem = self.memories[pid]
                if not mem or mem[-1].text != result:
                    self.remember(pid, "fiz", result, None, 4 if ok else 2)
            if intent.perigo is not None:
                p.danger = intent.perigo
            if intent.perigo is not None and abs(intent.perigo - self.danger_logged.get(pid, 0.0)) >= 0.1:
                self.danger_logged[pid] = intent.perigo
                self.log.emit(t, pid, "crenca", {"perigo": intent.perigo}, status="engine", visible_to=[pid])
        zombies = [z for z in sorted(self.people.values(), key=lambda q: q.pid) if z.status == ZOMBIE]
        self.rng["order"].shuffle(zombies)
        for z in zombies:
            if z.status == ZOMBIE:
                self.zombie_act(z)
        self.progress()
        self.close_proposals()
        if self.cfg.snapshot_every and t % self.cfg.snapshot_every == 0:
            self.log.save_snapshot(t, self.snapshot())
        self.log.commit()
        self.tick += 1

    def run(self, ticks: int | None = None, stop_when_empty: bool = True) -> None:
        for _ in range(ticks if ticks is not None else self.cfg.ticks):
            self.step()
            if stop_when_empty and not self.acting_humans():
                break
        self.log.emit(self.tick, None, "fim", self.census(), status="engine")
        self.log.commit()

    def snapshot(self, observer_view: bool = True) -> dict:
        """Estado para a interface (modo observador: visão global, NUNCA vai para prompts)."""
        w = self.world
        return {
            "versao": 1, "run_id": self.run_id, "tick": self.tick,
            "relogio": self.time_text(self.tick)[0], "condicao": self.cfg.condition,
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
            "rng": {k: repr(v.getstate()[1][:2]) for k, v in self.rng.items()} if observer_view else None,
        }

    def census(self) -> dict:
        locals_ = [p for p in self.people.values() if not p.is_outsider]
        count = {s: sum(p.status == s for p in locals_) for s in (HUMAN, INCUBATING, ZOMBIE, DEAD, DESTROYED)}
        sheltered = sum(1 for p in locals_ if p.alive_human and (b := self.world.building_of(p.pos)) and b.door_closed())
        return {"tick": self.tick, **count, "abrigados": sheltered, "populacao": len(locals_)}
