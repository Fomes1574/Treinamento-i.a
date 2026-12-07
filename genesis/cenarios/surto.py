"""Cenário "surto": um forasteiro que morde entra numa cidade pequena.

Mordida, incubação, transformação, reanimação e o comportamento dos atacantes são regras físicas
deste cenário. O motor nunca escreve "zumbi": quem vê só recebe o fenótipo da variante.
"""
from __future__ import annotations

from ..entities import DEAD, DESTROYED, HUMAN, INCUBATING, ZOMBIE, Person
from ..perception import PHENOTYPE, Heard
from ..world import DIR_VEC
from .base import Cenario

CONDITIONS = ("zombie_visible", "control_no_symptoms")


class Surto(Cenario):
    ID = "surto"
    NOME = "Surto"
    DESCRICAO = ("Um forasteiro que morde entra na cidade. Quanto tempo até as pessoas perceberem, "
                 "acreditarem, avisarem e se protegerem? Quem cria regras nos abrigos?")
    CATEGORIA = "crise"
    MINUTOS_POR_TURNO = 10
    TURNOS = 432
    DURACAO_PROPOSTA = 6
    SNAPSHOT_A_CADA = 36
    LLM_A_CADA = 6
    PARAMS = {
        **Cenario.PARAMS,
        "n_zombie_seed": 1,
        "bite_prob": 0.35,             # por turno, atacante ao lado de humano
        "bite_kills_prob": 0.10,       # mordida mata na hora (reanima depois)
        "incubation_min": 36,          # turnos (6 h)
        "incubation_max": 108,         # turnos (18 h)
        "reanimation_ticks": 12,       # 2 h
        "zombie_move_every": 2,
        "zombie_sight": 5,
        "zombie_hear_shout": 12,
        "human_kill_zombie_prob": 0.15,
    }
    PARAMS_AJUDA = {
        "n_zombie_seed": "quantos forasteiros que mordem entram na cidade",
        "bite_prob": "chance de mordida por turno quando o atacante está ao lado",
        "bite_kills_prob": "chance de a mordida matar na hora (a pessoa se levanta depois)",
        "incubation_min": "turnos mínimos entre a mordida e a transformação",
        "incubation_max": "turnos máximos entre a mordida e a transformação",
        "reanimation_ticks": "turnos até um morto por mordida se levantar",
        "zombie_move_every": "o atacante anda 1 célula a cada N turnos",
        "zombie_sight": "alcance de visão do atacante",
        "zombie_hear_shout": "distância em que o atacante ouve gritos",
        "human_kill_zombie_prob": "chance de uma pessoa derrubar o atacante ao atacá-lo",
        "human_hurt_human_prob": "chance de uma pessoa derrubar outra ao atacá-la",
        "passos_por_turno": "células andadas por turno",
    }
    VARIANTES = {"zombie_visible": {}, "control_no_symptoms": {}}
    VARIANTES_AJUDA = {
        "zombie_visible": "o atacante tem aparência de morto-vivo (pele cinza, olhar vidrado)",
        "control_no_symptoms": "controle: o atacante só parece muito doente e agressivo",
    }
    VARIANTE_PADRAO = "zombie_visible"

    def __init__(self, sim) -> None:
        super().__init__(sim)
        self.zstate: dict[str, dict] = {}
        self.seen_pairs: set[tuple[str, str]] = set()

    @classmethod
    def validar(cls, p: dict) -> list[str]:
        errors = []
        if not 0 <= p["n_zombie_seed"] <= 10:
            errors.append("n_zombie_seed deve estar entre 0 e 10")
        for name in ("bite_prob", "bite_kills_prob", "human_kill_zombie_prob", "human_hurt_human_prob"):
            if not 0.0 <= p[name] <= 1.0:
                errors.append(f"{name} deve estar entre 0 e 1")
        if p["incubation_min"] > p["incubation_max"] or p["incubation_min"] < 1:
            errors.append("incubação inválida")
        if p["zombie_move_every"] < 1:
            errors.append("intervalos devem ser >= 1")
        return errors

    # ------------------------------------------------------------- montagem
    def pos_povoar(self, r) -> None:
        sim, w = self.sim, self.sim.world
        edge = sorted(w.street_cells(), key=lambda cc: (cc[0], abs(cc[1] - 16)))
        for k in range(sim.cfg.n_zombie_seed):
            z = Person(pid=f"z{k:02d}", name="forasteiro", age=40, job="desconhecido", home="", workplace=None,
                       traits={}, appearance=f"desconhecido, de {r.choice(['jaqueta preta', 'casaco rasgado', 'camisa suja'])}",
                       pos=edge[k], status=ZOMBIE, is_outsider=True)
            sim.people[z.pid] = z

    # -------------------------------------------------------------- percepção
    def descrever(self, alvo: Person) -> str | None:
        if alvo.status == ZOMBIE:
            return PHENOTYPE[self.sim.cfg.condition]
        if alvo.status in (DEAD, DESTROYED):
            return "caído no chão, imóvel"
        return "com uma ferida de mordida no braço" if alvo.wounded else ""

    def ao_ver(self, observador: Person, alvo: Person) -> None:
        sim = self.sim
        if alvo.status == ZOMBIE and (observador.pid, alvo.pid) not in self.seen_pairs:
            self.seen_pairs.add((observador.pid, alvo.pid))
            sim.log.emit(sim.tick, observador.pid, "avistamento",
                         {"observador": observador.pid, "alvo": alvo.pid,
                          "distancia": sim.world.dist(observador.pos, alvo.pos)},
                         status="engine", visible_to=[observador.pid])

    def estado_proprio(self, p: Person) -> list[str]:
        return ["você tem uma mordida no braço, que arde"] if p.wounded else []

    # ------------------------------------------------------------------ ações
    def resolver_ataque(self, p: Person, alvo: Person) -> str:
        sim, t = self.sim, self.sim.tick
        r = sim.rng["infect"]
        outcome = "errou"
        if alvo.status == ZOMBIE and r.random() < sim.cfg.human_kill_zombie_prob:
            alvo.status, outcome = DESTROYED, "derrubou"
        elif alvo.alive_human and r.random() < sim.cfg.human_hurt_human_prob:
            alvo.status, outcome = DEAD, "derrubou"
            alvo.reanimate_at = t + sim.cfg.reanimation_ticks if alvo.turn_at is not None else None
        return outcome

    def ao_falar(self, falante: Person, texto: str, grito: bool) -> None:
        if not grito:
            return
        sim, w = self.sim, self.sim.world
        for z in sim.people.values():
            if z.status == ZOMBIE and w.dist(z.pos, falante.pos) <= sim.cfg.zombie_hear_shout:
                self.zstate.setdefault(z.pid, {})["heard"] = (falante.pos, sim.tick)

    # ------------------------------------------------------------------ tempo
    def depois_das_acoes(self) -> None:
        sim = self.sim
        zombies = [z for z in sorted(sim.people.values(), key=lambda q: q.pid) if z.status == ZOMBIE]
        sim.rng["order"].shuffle(zombies)
        for z in zombies:
            if z.status == ZOMBIE:
                self.zombie_act(z)

    def zombie_act(self, z: Person) -> None:
        sim = self.sim
        w, t, c = sim.world, sim.tick, sim.cfg
        rz, ri = sim.rng["zombie"], sim.rng["infect"]
        st = self.zstate.setdefault(z.pid, {})
        # regra do cenário: atacantes ignoram quem já foi mordido
        targets = [h for h in sim.acting_humans() if h.status == HUMAN]
        prey = [h for h in targets if w.adjacent_open(z.pos, h.pos)]
        if prey:
            victim = prey[rz.randrange(len(prey))]
            if ri.random() < c.bite_prob:
                killed = ri.random() < c.bite_kills_prob
                if killed:
                    victim.status, victim.reanimate_at = DEAD, t + c.reanimation_ticks
                    victim.causa_morte = "mordida"
                else:
                    victim.status, victim.wounded = INCUBATING, True
                    victim.turn_at = t + ri.randint(c.incubation_min, c.incubation_max)
                seen = sim.witness(lambda o: f"{sim.label(o, z)} mordeu {sim.label(o, victim)}",
                                   z.pos, victim.pos, exclude=(victim.pid,))
                sim.remember(victim.pid, "fiz", f"{sim.label(victim, z)} me mordeu", None, 10)
                victim.last_result = f"{sim.label(victim, z)} mordeu seu braço!"
                sim.log.emit(t, z.pid, "mordida", {"vitima": victim.pid, "matou": killed},
                             status="engine", visible_to=seen + [victim.pid])
                if killed:
                    sim.log.emit(t, z.pid, "morte", {"vitima": victim.pid, "causa": "mordida"},
                                 status="engine", visible_to=seen)
                else:
                    sim.deliver_speech(victim, "Aaaah! Socorro!", True, None)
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
                sim.hit_door(b, z.pid, "batidas fortes")
            else:
                nxt = w.next_step(z.pos, b.outside_door())
                if nxt:
                    self._zmove(z, nxt, "indo_a_porta")

    def _zmove(self, z: Person, pos: tuple[int, int], why: str) -> None:
        if pos == z.pos:
            return
        z.pos = pos
        self.sim.log.emit(self.sim.tick, z.pid, "mover_atacante", {"pos": list(pos), "motivo": why}, status="engine")

    def progresso(self) -> None:
        sim, t = self.sim, self.sim.tick
        for p in sorted(sim.people.values(), key=lambda q: q.pid):
            if p.status == INCUBATING and p.turn_at is not None and t >= p.turn_at:
                p.status = ZOMBIE
                seen = sim.witness(lambda o: f"{sim.label(o, p)} desabou no chão e depois se levantou",
                                   p.pos, exclude=(p.pid,))
                sim.log.emit(t, p.pid, "transformacao", {"pos": list(p.pos)}, status="engine", visible_to=seen)
            elif p.status == DEAD and p.reanimate_at is not None and t >= p.reanimate_at:
                p.status, p.reanimate_at = ZOMBIE, None
                seen = sim.witness(lambda o: f"{sim.label(o, p)}, que estava caído, se levantou",
                                   p.pos, exclude=(p.pid,))
                sim.log.emit(t, p.pid, "transformacao", {"pos": list(p.pos), "reanimado": True},
                             status="engine", visible_to=seen)

    @classmethod
    def resumo_extra(cls, log) -> dict:
        from ..metrics import milestones
        import statistics
        ms = milestones(log)
        out = {}
        for key in ("t_contact", "t_notice", "t_belief", "t_warn", "t_precaution", "t_first_label"):
            vals = [v[key] for v in ms.values() if v[key] is not None]
            out[key] = {"n": len(vals), "mediana": statistics.median(vals) if vals else None,
                        "primeiro": min(vals) if vals else None}
        out["mordidas"] = len(log.events("mordida"))
        return out
