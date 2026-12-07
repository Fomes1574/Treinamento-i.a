"""Peças físicas genéricas: o que qualquer pessoa pode fazer com muros, portões, o chão e esconderijos.

Nada aqui decide O QUE alguém faz: só o que acontece quando alguém tenta. Cada peça tem custo
(tempo, material, risco), chance (que depende da altura do muro, de vigias, da personalidade de
quem está do outro lado) e testemunhas. Os efeitos ficam no mundo (World) e no registro.

Usado pela Sociedade (e por qualquer cenário que herde dela ou misture `Fisica`). O cenário precisa
ter `self.p` (parâmetros), `self.credit`, `self.contadores`, `self.indice` e `self._qty`.
"""
from __future__ import annotations

from ..entities import Person
from ..perception import Heard

PARAMS_FISICA = {
    "muro_resistencia": 40.0,      # dias de trabalho de 1 pessoa para abrir um buraco num trecho
    "dano_por_dia": 1.0,           # resistência que 1 pessoa tira por dia de marretada
    "reforco_por_dia": 2.0,        # resistência que 1 pessoa acrescenta por dia (com material)
    "custo_material": 25.0,        # R$ (preços do início) por dia de reforço ou conserto
    "conserto_necessario": 10.0,   # resistência que um buraco precisa para voltar a ser muro
    "alcance_arremesso": 4,        # células
    "chance_vigia_impedir": 0.5,   # chance básica de um vigia impedir uma tentativa perto dele
}
AJUDA_FISICA = {
    "muro_resistencia": "dias de marretada de uma pessoa para abrir um buraco num trecho de muro",
    "dano_por_dia": "resistência que uma pessoa tira do muro por dia",
    "reforco_por_dia": "resistência que uma pessoa acrescenta por dia de reforço",
    "custo_material": "custo do material por dia de reforço ou conserto (preços do início)",
    "conserto_necessario": "resistência que um buraco precisa para voltar a ser muro",
    "alcance_arremesso": "até onde se consegue arremessar algo (células)",
    "chance_vigia_impedir": "chance básica de um vigia impedir quem tenta quebrar, forçar ou roubar perto dele",
}
ACOES_FISICA = ("danificar", "reforcar", "consertar", "arremessar", "pegar", "esconder", "vigiar")


class Fisica:
    """Mixin com as peças físicas. Estado: self.vigias {pid: (pos, tick)}, self.conhece_buraco {pid: set}."""

    def _init_fisica(self) -> None:
        self.vigias: dict[str, tuple[tuple[int, int], int]] = {}
        self.conhece_buraco: dict[str, set] = {}
        for k in ("buracos_abertos", "buracos_fechados", "muro_reforcos", "arremessos", "pedradas", "escondidos",
                  "impedidos_por_vigia"):
            self.contadores.setdefault(k, 0)
        self.contadores.setdefault("comida_perdida", 0.0)

    # ------------------------------------------------------------------ utilidades
    @property
    def _rf(self):
        return self.sim.rng["economia"]

    def _material(self) -> float:
        return round(self.p["custo_material"] * self.indice, 2)

    def _vigia_perto(self, p: Person, pos: tuple[int, int]):
        """Vigias ativos (que vigiaram neste turno ou no anterior) que veem `pos`."""
        sim, w = self.sim, self.sim.world
        out = []
        for gid, (gpos, t) in sorted(self.vigias.items()):
            g = sim.people.get(gid)
            if g is None or gid == p.pid or not g.acts or sim.tick - t > 1:
                continue
            if w.dist(g.pos, pos) <= 5 and w.line_of_sight(g.pos, pos):
                out.append(g)
        return out

    def _impedido(self, p: Person, pos: tuple[int, int], oque: str):
        """Vigias perto podem impedir. Devolve (impedido, pids dos vigias)."""
        sim = self.sim
        vs = self._vigia_perto(p, pos)
        for g in vs:
            sim.pending_witnessed.setdefault(g.pid, []).append(f"{sim.label(g, p)} tentou {oque}")
            sim.remember(g.pid, "vi", f"{sim.label(g, p)} tentou {oque}", None, 8)
        for g in vs:
            chance = self.p["chance_vigia_impedir"] * (0.5 + g.traits.get("coragem", 0.5))
            if self._rf.random() < chance:
                self.contadores["impedidos_por_vigia"] += 1
                txt = f"{sim.label(p, g)} impediu você"
                sim.pending_witnessed.setdefault(p.pid, []).append(txt)
                sim.remember(p.pid, "vi", txt, None, 8)
                return True, [x.pid for x in vs]
        return False, [x.pid for x in vs]

    def _muro_estado(self, c) -> str:
        w = self.sim.world
        if c in w.holes:
            return "com um buraco aberto"
        frac = w.wall_hp.get(c, 0) / max(1.0, w.wall_max.get(c, 1))
        alt = w.wall_height.get(c, 1)
        estado = "inteiro" if frac > 0.75 else "rachado" if frac > 0.4 else "muito danificado"
        return estado + (f", mais alto que o normal (nível {alt})" if alt > 1 else "")

    def _ouvem_do_outro_lado(self, pos, texto: str) -> None:
        """Marretadas no muro se ouvem longe, inclusive do outro lado."""
        sim, w = self.sim, self.sim.world
        for q in sim.acting_humans():
            if w.dist(q.pos, pos) <= sim.cfg.shout_radius and not w.line_of_sight(q.pos, pos):
                sim.pending_heard.setdefault(q.pid, []).append(Heard("batidas", None, texto))

    # ------------------------------------------------------------------ peças
    def _a_danificar(self, p, it):
        sim, w = self.sim, self.sim.world
        cells = w.wall_cells_near(p.pos, 1)
        if not cells:
            if hasattr(self, "_a_forcar_porta"):
                return self._a_forcar_porta(p, it)      # portão ou porta ao alcance
            return False, "Não há muro, portão ou porta ao seu alcance (vá até o muro: ir_para \"muro\").", {}, []
        c = cells[0]
        stop, vig = self._impedido(p, c, "quebrar o muro")
        if stop:
            return False, "Um vigia impediu você de quebrar o muro.", {"muro": list(c), "impedido": True}, vig
        dano = self.p["dano_por_dia"] * self.dias * (0.7 + 0.6 * p.traits.get("coragem", 0.5))
        w.wall_hp[c] = round(max(0.0, w.wall_hp[c] - dano), 3)
        seen = sim.witness(lambda o: f"{sim.label(o, p)} está quebrando o muro", c, exclude=(p.pid,))
        self._ouvem_do_outro_lado(c, "marretadas no muro")
        if w.wall_hp[c] <= 0:
            w.open_hole(c)
            self.contadores["buracos_abertos"] += 1
            self.conhece_buraco.setdefault(p.pid, set()).add(c)
            sim.log.emit(sim.tick, p.pid, "muro_aberto", {"muro": list(c)}, status="engine", visible_to=seen)
            return True, "O trecho do muro cedeu: agora há um buraco por onde se pode passar.", \
                {"muro": list(c), "buraco": True}, seen + vig
        pct = int(100 * w.wall_hp[c] / max(1.0, w.wall_max[c]))
        return True, f"Você golpeou o muro (resistência {pct}%).", {"muro": list(c), "resistencia": pct}, seen + vig

    def _pagar_material(self, p) -> tuple[bool, float]:
        custo = self._material() * self.dias
        if p.recursos.get("dinheiro", 0.0) < custo:
            return False, custo
        self.credit(p, "dinheiro", -custo)
        self.contadores["dinheiro_gasto"] += custo
        return True, custo

    def _a_reforcar(self, p, it):
        sim, w = self.sim, self.sim.world
        cells = w.wall_cells_near(p.pos, 1)
        g = w.gate_near(p.pos)
        if not cells and g is None:
            return False, "Não há muro nem portão ao seu alcance para reforçar (vá até o muro: ir_para \"muro\").", {}, []
        ok, custo = self._pagar_material(p)
        if not ok:
            return False, f"Você não tem dinheiro para o material ({self._fmt(custo)}).", {}, []
        add = self.p["reforco_por_dia"] * self.dias
        if cells:
            c = min(cells, key=lambda x: (w.wall_hp[x] / w.wall_max[x], x))
            w.wall_hp[c] = round(w.wall_hp[c] + add, 3)
            subiu = False
            if w.wall_hp[c] >= w.wall_max[c] * 1.5:          # sobrou reforço: o muro sobe um nível
                w.wall_height[c] = w.wall_height.get(c, 1) + 1
                w.wall_max[c] = round(w.wall_max[c] * 1.5, 3)
                subiu = True
            self.contadores["muro_reforcos"] += 1
            seen = sim.witness(lambda o: f"{sim.label(o, p)} está reforçando o muro", c, exclude=(p.pid,))
            if subiu:
                sim.log.emit(sim.tick, p.pid, "muro_elevado", {"muro": list(c), "altura": w.wall_height[c]},
                             status="engine", visible_to=seen)
                return True, f"O muro ficou mais alto aqui (nível {w.wall_height[c]}).", \
                    {"muro": list(c), "altura": w.wall_height[c], "custo": custo}, seen
            return True, f"Você reforçou o muro (gastou {self._fmt(custo)} em material).", \
                {"muro": list(c), "custo": custo}, seen
        g.hp_max = round(g.hp_max + add, 3)
        g.door_hp = round(min(g.hp_max, g.door_hp + add * 2), 3)
        if g.broken and g.door_hp >= g.hp_max * 0.5:
            g.broken = False
        seen = sim.witness(lambda o: f"{sim.label(o, p)} está reforçando o {g.name}", g.pos, exclude=(p.pid,))
        return True, f"Você reforçou o {g.name}.", {"portao": g.gid, "custo": custo}, seen

    def _a_consertar(self, p, it):
        sim, w = self.sim, self.sim.world
        holes = w.wall_cells_near(p.pos, 1, holes=True)
        g = w.gate_near(p.pos)
        if not holes:
            if g is not None and g.broken:
                ok, custo = self._pagar_material(p)
                if not ok:
                    return False, f"Você não tem dinheiro para o material ({self._fmt(custo)}).", {}, []
                g.door_hp = round(g.door_hp + self.p["reforco_por_dia"] * self.dias * 3, 3)
                if g.door_hp >= g.hp_max * 0.5:
                    g.broken = False
                    g.locked = True
                seen = sim.witness(lambda o: f"{sim.label(o, p)} está consertando o {g.name}", g.pos, exclude=(p.pid,))
                return True, f"Você trabalhou no conserto do {g.name}" + (" e ele voltou a fechar." if not g.broken else "."), \
                    {"portao": g.gid, "consertado": not g.broken}, seen
            return False, "Não há buraco no muro nem portão quebrado ao seu alcance (vá até o muro: ir_para \"muro\").", {}, []
        c = holes[0]
        if any(q.pos == c for q in sim.people.values() if q.acts):
            return False, "Tem alguém passando pelo buraco agora.", {}, []
        ok, custo = self._pagar_material(p)
        if not ok:
            return False, f"Você não tem dinheiro para o material ({self._fmt(custo)}).", {}, []
        w.wall_hp[c] = round(w.wall_hp.get(c, 0) + self.p["reforco_por_dia"] * self.dias, 3)
        seen = sim.witness(lambda o: f"{sim.label(o, p)} está tapando o buraco no muro", c, exclude=(p.pid,))
        if w.wall_hp[c] >= self.p["conserto_necessario"]:
            w.close_hole(c, w.wall_hp[c])
            self.contadores["buracos_fechados"] += 1
            sim.log.emit(sim.tick, p.pid, "muro_fechado", {"muro": list(c)}, status="engine", visible_to=seen)
            return True, "Você tapou o buraco no muro.", {"muro": list(c), "fechado": True}, seen
        pct = int(100 * w.wall_hp[c] / self.p["conserto_necessario"])
        return True, f"Você trabalhou no buraco do muro ({pct}% tapado).", {"muro": list(c), "progresso": pct}, seen

    def _alvo_arremesso(self, p, it):
        """Célula de destino: perto do alvo (se alguém que você vê/ouve foi indicado) ou do outro lado do muro."""
        sim, w = self.sim, self.sim.world
        rng = self.p["alcance_arremesso"]
        tgt = sim.resolve_target(p, it.alvo) if it.alvo else None
        if tgt is not None and w.dist(p.pos, tgt.pos) <= rng:
            return tgt.pos, tgt, False
        cells = w.wall_cells_near(p.pos, 1)
        if cells:
            c = cells[0]
            dx, dy = c[0] - p.pos[0], c[1] - p.pos[1]
            dx, dy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
            opts = []
            for k in range(1, rng):
                q = (c[0] + dx * k, c[1] + dy * k)
                if w.in_bounds(q) and w.passable(q) and q not in w.extra_walls:
                    opts.append(q)
            if opts:
                return opts[self._rf.randrange(len(opts))], None, True
        return None, None, False

    def _a_arremessar(self, p, it):
        sim, w = self.sim, self.sim.world
        item = it.item or "pedra"
        dest, tgt, por_cima = self._alvo_arremesso(p, it)
        if dest is None:
            return False, "Não há para onde arremessar daqui (chegue perto do muro ou de alguém).", {}, []
        alt = max((w.wall_height.get(c, 1) for c in w.wall_cells_near(p.pos, 1)), default=1) if por_cima else 1
        acerto = 0.85 / alt if por_cima else 0.9
        self.contadores["arremessos"] += 1
        if item == "pedra":
            stop, vig = self._impedido(p, p.pos, "arremessar pedras")
            if stop:
                return False, "Um vigia impediu você.", {"impedido": True}, vig
            vit = [q for q in sim.people.values() if q.acts and w.dist(q.pos, dest) <= 1 and q.pid != p.pid]
            if tgt is not None:
                vit = [tgt] + [q for q in vit if q.pid != tgt.pid]
            hit = vit[0] if vit and self._rf.random() < acerto * 0.6 else None
            seen = sim.witness(lambda o: f"{sim.label(o, p)} arremessou uma pedra" + (" por cima do muro" if por_cima else ""),
                               p.pos, exclude=(p.pid,))
            if hit is not None:
                hit.saude = round(max(0.0, hit.saude - 0.08), 4)
                self.contadores["pedradas"] += 1
                txt = ("uma pedra veio por cima do muro e acertou você" if por_cima else f"{sim.label(hit, p)} acertou uma pedra em você")
                sim.pending_witnessed.setdefault(hit.pid, []).append(txt)
                sim.remember(hit.pid, "vi", txt, None, 9)
                return True, "A pedra acertou alguém.", {"item": "pedra", "acertou": hit.pid, "destino": list(dest),
                                                         "por_cima": por_cima}, seen + [hit.pid]
            for q in sim.people.values():
                if q.acts and w.dist(q.pos, dest) <= 3 and q.pid != p.pid:
                    sim.pending_heard.setdefault(q.pid, []).append(Heard("batidas", None, "uma pedra caiu perto de você"))
            return True, "A pedra caiu sem acertar ninguém.", {"item": "pedra", "destino": list(dest), "por_cima": por_cima}, seen
        if item not in ("comida", "dinheiro"):
            return False, "Só dá para arremessar comida, dinheiro ou pedras.", {}, []
        have = p.recursos.get(item, 0.0)
        qty = round(min(self._qty(it, 3.0 if item == "comida" else 20.0), have), 2)
        if qty <= 0:
            return False, f"Você não tem {item} para jogar.", {}, []
        self.credit(p, item, -qty)
        if self._rf.random() < acerto:
            land = dest
        else:                                   # não passou: cai do seu lado ou se perde em parte
            land = p.pos
            if item == "comida":
                perda = round(qty * 0.3, 2)
                self.contadores["comida_perdida"] += perda
                qty = round(qty - perda, 2)
        w.add_ground(land, item, qty)
        self.contadores["arremessos"] += 0
        what = f"{qty:.1f} rações" if item == "comida" else self._fmt(qty)
        seen = sim.witness(lambda o: f"{sim.label(o, p)} jogou {item}" + (" por cima do muro" if por_cima else ""),
                           p.pos, exclude=(p.pid,))
        for q in sim.people.values():
            if q.acts and q.pid != p.pid and w.dist(q.pos, land) <= 4:
                txt = f"caiu {item} no chão perto de você" + (", jogado por cima do muro" if por_cima else "")
                sim.pending_witnessed.setdefault(q.pid, []).append(txt)
                sim.remember(q.pid, "vi", txt, None, 7)
        ok_lado = land != p.pos
        return True, (f"Você jogou {what}" + (" e passou para o outro lado." if por_cima and ok_lado else
                                              "." if ok_lado else ", mas não passou: caiu do seu lado.")), \
            {"item": item, "quantidade": qty, "destino": list(land), "por_cima": por_cima, "passou": ok_lado}, seen

    def _a_pegar(self, p, it):
        sim, w = self.sim, self.sim.world
        here = w.building_of(p.pos)
        if here is not None:
            st = w.stash.get((here.bid, p.pid))
            if st and any(v > 0 for v in st.values()):
                item = it.item if it.item in st else max(st, key=lambda k: st[k])
                qty = round(min(self._qty(it, st[item]), st[item]), 2)
                st[item] = round(st[item] - qty, 4)
                self.credit(p, item, qty)
                return True, f"Você pegou {qty:.1f} de {item} do seu esconderijo.", {"item": item, "quantidade": qty,
                                                                                    "esconderijo": True}, []
        cells = sorted((c for c in w.ground if w.dist(p.pos, c) <= 2 and any(v > 0 for v in w.ground[c].values())))
        if not cells:
            return False, "Não há nada no chão ao seu alcance.", {}, []
        got = {}
        for c in cells:
            for item, v in sorted(w.ground[c].items()):
                if v <= 0 or (it.item and it.item != item):
                    continue
                self.credit(p, item, v)
                got[item] = round(got.get(item, 0) + v, 2)
                w.ground[c][item] = 0.0
        if not got:
            return False, "Não há isso no chão aqui.", {}, []
        for c in cells:
            if not any(v > 0 for v in w.ground[c].values()):
                del w.ground[c]
        seen = sim.witness(lambda o: f"{sim.label(o, p)} pegou algo do chão", p.pos, exclude=(p.pid,))
        txt = ", ".join(f"{v:.1f} de {k}" for k, v in got.items())
        return True, f"Você pegou do chão: {txt}.", {"itens": got}, seen

    def _a_esconder(self, p, it):
        sim, w = self.sim, self.sim.world
        here = w.building_of(p.pos)
        if here is None:
            return False, "Para esconder algo você precisa estar dentro de um lugar.", {}, []
        item = it.item if it.item in ("comida", "dinheiro") else "comida"
        have = p.recursos.get(item, 0.0)
        qty = round(min(self._qty(it, have / 2), have), 2)
        if qty <= 0:
            return False, f"Você não tem {item} para esconder.", {}, []
        others = [q for q in sim.occupants(here.bid) if q.pid != p.pid]
        self.credit(p, item, -qty)
        st = w.stash.setdefault((here.bid, p.pid), {})
        st[item] = round(st.get(item, 0.0) + qty, 4)
        self.contadores["escondidos"] += 1
        # quem está no mesmo lugar pode notar
        seen = []
        for q in others:
            if self._rf.random() < 0.3 + 0.4 * (1 - q.traits.get("sociabilidade", 0.5)):
                sim.pending_witnessed.setdefault(q.pid, []).append(f"{sim.label(q, p)} escondeu {item} na {here.name}")
                sim.remember(q.pid, "vi", f"{sim.label(q, p)} escondeu {item} na {here.name}", None, 7)
                seen.append(q.pid)
        what = f"{qty:.1f} rações" if item == "comida" else self._fmt(qty)
        return True, f"Você escondeu {what} na {here.name}.", {"item": item, "quantidade": qty, "predio": here.bid}, seen

    def _a_vigiar(self, p, it):
        sim, w = self.sim, self.sim.world
        self.vigias[p.pid] = (p.pos, sim.tick)
        alvo = "o muro" if w.wall_cells_near(p.pos, 3) or w.wall_cells_near(p.pos, 3, holes=True) else \
            ("o portão" if w.gate_near(p.pos) else "o lugar")
        seen = sim.witness(lambda o: f"{sim.label(o, p)} está vigiando {alvo}", p.pos, exclude=(p.pid,))
        return True, f"Você ficou de guarda vigiando {alvo}.", {"vigiando": alvo, "pos": list(p.pos)}, seen

    def roubar_esconderijo(self, p, here):
        """Quem procura num lugar pode achar o esconderijo de outro (usado pelo roubar sem alvo)."""
        sim, w = self.sim, self.sim.world
        donos = sorted(k for k in w.stash if k[0] == here.bid and k[1] != p.pid and any(v > 0 for v in w.stash[k].values()))
        if not donos or self._rf.random() > 0.35:
            return None
        key = donos[self._rf.randrange(len(donos))]
        st = w.stash[key]
        item = max(st, key=lambda k: st[k])
        qty = st[item]
        st[item] = 0.0
        self.credit(p, item, qty)
        self.contadores["roubos"] += 1
        dono = sim.people[key[1]]
        sim.remember(dono.pid, "vi", f"o seu esconderijo na {here.name} foi saqueado", None, 9) if dono.acts else None
        return True, f"Você achou um esconderijo e pegou {qty:.1f} de {item}.", \
            {"de": here.bid, "item": item, "quantidade": qty, "sucesso": True, "esconderijo": True}, []

    # ------------------------------------------------------------------ percepção
    def arredores(self, p: Person) -> list[str]:
        """O que a pessoa nota ao redor: muro, buracos, coisas no chão, vigias."""
        sim, w = self.sim, self.sim.world
        out = []
        if w.extra_walls:
            near = w.wall_cells_near(p.pos, 1)
            if near:
                out.append(f"Muro ao seu lado: {self._muro_estado(near[0])}.")
            rad = sim.cfg.sight_day
            for c in sorted(w.holes):
                if w.dist(p.pos, c) <= rad and w.line_of_sight(p.pos, c):
                    if c not in self.conhece_buraco.setdefault(p.pid, set()):
                        self.conhece_buraco[p.pid].add(c)
                        sim.remember(p.pid, "vi", f"há um buraco no muro perto da {w.place_name(c)}", None, 8)
                    out.append(f"Há um buraco no muro a {w.dist(p.pos, c)} passos ({'dá para passar' if c not in w.walls else ''}).".replace(" ()", ""))
                    break
        for c, items in sorted(w.ground.items()):
            if w.dist(p.pos, c) <= 2 and w.line_of_sight(p.pos, c):
                desc = ", ".join(f"{v:.1f} de {k}" for k, v in sorted(items.items()) if v > 0)
                if desc:
                    out.append(f"No chão, a {w.dist(p.pos, c)} passo(s): {desc}.")
        here = w.building_of(p.pos)
        if here is not None:
            st = w.stash.get((here.bid, p.pid))
            if st and any(v > 0 for v in st.values()):
                out.append("Seu esconderijo aqui: " + ", ".join(f"{v:.1f} de {k}" for k, v in sorted(st.items()) if v > 0) + ".")
        for gid, (gpos, t) in sorted(self.vigias.items()):
            g = sim.people.get(gid)
            if g and gid != p.pid and g.acts and sim.tick - t <= 1 and sim.can_see(p, g, sim.cfg.sight_day):
                out.append(f"{sim.label(p, g)} está de vigia.")
        return out

    def _fmt(self, v: float) -> str:
        from .sociedade import brl
        return brl(v)
