"""Convívio: casar, separar, planejar filhos; e a justiça feita por pessoas (prender, soltar, punir, expulsar,
confiscar).

Nada aqui é lei mágica. Prender alguém é um ato de quem prende: dá certo ou não conforme quem está em volta
(apoiadores contra aliados do alvo), a coragem e a força de cada um, e se há regras adotadas que deem
legitimidade ao ato. Numa cidade em ruína, sem regras, prender é só a vontade de uns contra outros.
Quem é preso fica no prédio onde foi detido; pode fugir, com mais chance se ninguém estiver vigiando.
Quem é expulso de um prédio perde a chave e não entra mais. Confiscar é tomar à vista de todos.
"""
from __future__ import annotations

import random

from .. import relacoes as rel
from ..entities import Person
from ..perception import Heard

ACOES_CONVIVIO = ("casar", "separar", "planejar_filhos", "prender", "soltar", "punir", "expulsar", "confiscar")


class Convivio:
    def _init_convivio(self) -> None:
        self.afeto: dict[tuple[str, str], float] = {}
        self.fatos: list[dict] = []
        self.sabe: dict[str, dict[int, str | None]] = {}
        self.pedidos: dict[str, tuple[str, int]] = {}       # quem pediu -> (pedido, tick)
        self.presos: dict[str, dict] = {}
        self.banidos: dict[str, set[str]] = {}               # bid -> pids
        self.rng_social = random.Random(f"{self.sim.cfg.seed}-social")

    # ------------------------------------------------------------ utilidades
    def conjuge_de(self, p: Person) -> Person | None:
        sim = self.sim
        return next((sim.people[o] for o, (t, _) in sorted(p.lacos.items())
                     if t == "conjuge" and sim.people[o].alive_human), None)

    def conjuge_conhecido(self, p: Person) -> Person | None:
        """O cônjuge como a pessoa o conhece: quem morreu longe dela continua cônjuge até ela saber."""
        sim = self.sim
        return next((sim.people[o] for o, (t, _) in sorted(p.lacos.items())
                     if t == "conjuge" and (sim.people[o].alive_human or (p.pid, o) not in self.obitos_percebidos)),
                    None)

    def preso(self, p: Person) -> dict | None:
        return self.presos.get(p.pid)

    def _alvo_perto(self, p: Person, it):
        tgt = self.sim.resolve_target(p, it.alvo)
        if tgt is None or not tgt.alive_human:
            return None, (False, f"Você não vê '{it.alvo}' por perto." if it.alvo else "Diga quem (alvo: o nome ou a descrição da pessoa).", {}, [])
        if not self._perto(p, tgt):
            return None, (False, f"{it.alvo} está longe demais.", {}, [])
        return tgt, None

    def _em_volta(self, p: Person, alvo: Person) -> list[Person]:
        w = self.sim.world
        return [o for o in self.sim.acting_humans()
                if o.pid not in (p.pid, alvo.pid) and o.pid not in self.presos
                and (self._perto(p, o) or w.dist(p.pos, o.pos) <= 2)]

    def _forca(self, p: Person, alvo: Person, bonus: float = 0.0) -> tuple[float, int, int]:
        """Chance de impor algo a alguém: quem apoia contra quem defende, coragem, corpo, legitimidade."""
        apoio = aliados = 0
        for o in self._em_volta(p, alvo):
            a_alvo, a_ator = rel.afeto(self, o, alvo), rel.afeto(self, o, p)
            if a_alvo >= 0.35 or (alvo.pid in o.lacos and o.lacos[alvo.pid][0] in rel.FAMILIA and a_alvo > 0):
                aliados += 1
            elif a_ator >= -0.1 and a_alvo < 0.1:
                apoio += 1
        regras = any(pr.status == "adotada" for pr in self.sim.proposals.values())
        bonus += self.bonus_autoridade(p, alvo)
        x = (0.3 + bonus + 0.12 * (apoio - aliados) + 0.25 * (p.traits.get("coragem", 0.5) - alvo.traits.get("coragem", 0.5))
             + 0.15 * (p.traits.get("lideranca", 0.5) - 0.5) + 0.2 * (p.saude - alvo.saude)
             + (0.1 if regras else 0.0))
        return max(0.05, min(0.95, x)), apoio, aliados

    def _fato(self, tipo: str, p: Person, alvo: Person, texto_fn, nome_txt: str) -> list[str]:
        """Testemunhas veem; o fato fica sabido (por elas, pelo autor e pelo alvo) e mexe com o afeto delas."""
        sim = self.sim
        seen = sim.witness(texto_fn, p.pos, exclude=(p.pid, alvo.pid))
        fid = rel.registrar(self, tipo, p, alvo, seen + [p.pid, alvo.pid], nome_txt)
        for pid in seen:
            rel.reagir_ao_fato(self, sim.people[pid], self.fatos[fid], visto=True)
        return seen

    # ----------------------------------------------------------- casamento
    def _a_casar(self, p, it):
        sim = self.sim
        if p.age < 18:
            return False, "Você ainda é jovem demais para casar.", {}, []
        if self.conjuge_de(p) is not None:
            return False, "Você já é casado(a).", {}, []
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        if tgt.age < 18:
            return False, f"{it.alvo} é jovem demais para casar.", {}, []
        if self.conjuge_de(tgt) is not None:
            return False, f"{it.alvo} já é casado(a).", {}, []
        pedido = self.pedidos.get(tgt.pid)
        if pedido and pedido[0] == p.pid:
            del self.pedidos[tgt.pid]
            forca = round(max(0.5, rel.afeto(self, p, tgt), rel.afeto(self, tgt, p)), 2)
            p.lacos[tgt.pid] = ("conjuge", forca)
            tgt.lacos[p.pid] = ("conjuge", forca)
            self.afeto.pop((p.pid, tgt.pid), None)
            self.afeto.pop((tgt.pid, p.pid), None)
            p.known.add(tgt.pid)
            tgt.known.add(p.pid)
            if p.home != tgt.home:                            # quem aceita vai morar com quem pediu
                sim.world.buildings[tgt.home].key_holders.add(p.pid)
                p.home = tgt.home
                p.distrito = tgt.distrito
            for o, outro in ((p, tgt), (tgt, p)):
                sim.remember(o.pid, "fiz", f"casei com {outro.name}", None, 9)
            self.contadores["casamentos"] = self.contadores.get("casamentos", 0) + 1
            seen = sim.witness(lambda o: f"{sim.label(o, p)} e {sim.label(o, tgt)} se casaram", p.pos,
                               exclude=(p.pid, tgt.pid))
            return True, f"Você e {it.alvo} agora são casados.", {"com": tgt.pid, "casou": True}, seen + [tgt.pid]
        self.pedidos[p.pid] = (tgt.pid, sim.tick)
        sim.pending_heard.setdefault(tgt.pid, []).append(
            Heard("fala", sim.label(tgt, p), "Quer casar comigo?", to_me=True))
        sim.remember(tgt.pid, "ouvi", f"{sim.label(tgt, p)} me pediu em casamento", None, 8)
        return True, f"Você pediu {it.alvo} em casamento. A resposta é dela(e).", {"com": tgt.pid, "pedido": True}, [tgt.pid]

    def _a_separar(self, p, it):
        sim, w = self.sim, self.sim.world
        c = self.conjuge_de(p)
        if c is None:
            return False, "Você não é casado(a).", {}, []
        ap, ac = rel.afeto(self, p, c), rel.afeto(self, c, p)
        p.lacos[c.pid] = ("ex_conjuge", round(min(ap, 0.2), 3))
        c.lacos[p.pid] = ("ex_conjuge", round(ac - 0.3, 3))
        if p.home == c.home:                                  # quem decide sair, sai
            casas = [b for b in w.buildings.values() if b.kind == "casa" and b.bid != p.home
                     and (not w.districts or w.districts.get(b.bid) == w.districts.get(p.home))]
            if casas:
                mor = {b.bid: sum(1 for o in self.vivos() if o.home == b.bid) for b in casas}
                nova = min(casas, key=lambda b: (mor[b.bid], b.bid))
                w.buildings[p.home].key_holders.discard(p.pid)
                nova.key_holders.add(p.pid)
                p.home = nova.bid
        sim.remember(p.pid, "fiz", f"me separei de {c.name}", None, 9)
        sim.remember(c.pid, "ouvi", f"{p.name} se separou de mim", None, 9)
        sim.pending_witnessed.setdefault(c.pid, []).append(f"{sim.label(c, p)} decidiu se separar de você")
        self.contadores["separacoes"] = self.contadores.get("separacoes", 0) + 1
        return True, f"Você se separou de {c.name}.", {"de": c.pid}, [c.pid]

    def _a_planejar_filhos(self, p, it):
        sim = self.sim
        if it.quantidade is None:
            return False, "Diga quantos filhos, no total, você quer ter.", {}, []
        n = max(0, min(int(self.p.get("max_filhos", 7)), round(it.quantidade)))
        self.vida.desejo[p.pid] = n
        c = self.conjuge_de(p)
        ouv = []
        if c is not None and self._perto(p, c):
            sim.pending_heard.setdefault(c.pid, []).append(
                Heard("fala", sim.label(c, p), f"Quero ter {n} filho{'s' if n != 1 else ''} no total.", to_me=True))
            sim.remember(c.pid, "ouvi", f"{p.name} disse que quer ter {n} filho(s) no total", None, 6)
            ouv = [c.pid]
        return True, f"Você decidiu que quer ter {n} filho(s), contando os que já tem.", {"quantidade": n}, ouv

    # -------------------------------------------------------------- justiça
    def _a_prender(self, p, it):
        sim, w = self.sim, self.sim.world
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        if tgt.pid in self.presos:
            return False, f"{it.alvo} já está preso(a).", {}, []
        chance, apoio, aliados = self._forca(p, tgt)
        ok = self.rng_social.random() < chance
        rel.mudar(self, tgt, p, -0.5, "tentou me prender" if not ok else "me prendeu")
        if not ok:
            seen = self._fato("tentativa_prisao", p, tgt, lambda o: f"{sim.label(o, p)} tentou prender {sim.label(o, tgt)}, que resistiu",
                              f"{p.name} tentou prender {tgt.name}")
            sim.pending_witnessed.setdefault(tgt.pid, []).append(f"{sim.label(tgt, p)} tentou prender você, mas você resistiu")
            return True, f"Você tentou prender {it.alvo}, mas não conseguiu.", {"alvo": tgt.pid, "sucesso": False,
                                                                                 "apoio": apoio, "aliados": aliados}, seen + [tgt.pid]
        lugar = w.building_of(p.pos)
        if lugar is None:                                     # na rua: leva para o prédio mais próximo
            lugar = min(w.buildings.values(), key=lambda b: (w.dist(p.pos, b.door), b.bid))
        dias = max(1, min(365, round(it.quantidade))) if it.quantidade else 7
        self.presos[tgt.pid] = {"onde": lugar.bid, "ate": sim.tick + max(1, round(dias / max(self.dias, 1e-9))),
                                "por": p.pid}
        if not lugar.contains(tgt.pos):
            tgt.pos = lugar.interior()[0]
        txt = f"{sim.label(tgt, p)} prendeu você na {lugar.name} por {dias} dia(s)"
        sim.pending_witnessed.setdefault(tgt.pid, []).append(txt)
        sim.remember(tgt.pid, "vi", txt, None, 9)
        self.contadores["prisoes"] = self.contadores.get("prisoes", 0) + 1
        seen = self._fato("prisao", p, tgt, lambda o: f"{sim.label(o, p)} prendeu {sim.label(o, tgt)}",
                          f"{p.name} prendeu {tgt.name}")
        return True, f"Você prendeu {it.alvo} na {lugar.name} por {dias} dia(s).", \
            {"alvo": tgt.pid, "sucesso": True, "onde": lugar.bid, "dias": dias, "apoio": apoio, "aliados": aliados}, seen + [tgt.pid]

    def _guardas(self, preso: Person) -> list[Person]:
        info = self.presos[preso.pid]
        b = self.sim.world.buildings[info["onde"]]
        return [o for o in self.sim.occupants(b.bid)
                if o.pid != preso.pid and o.pid not in self.presos and rel.afeto(self, o, preso) < 0.35]

    def _a_soltar(self, p, it):
        sim = self.sim
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        if tgt.pid not in self.presos:
            return False, f"{it.alvo} não está preso(a).", {}, []
        guardas = [g for g in self._guardas(tgt) if g.pid != p.pid]
        chance = 1.0 if not guardas else self._forca(p, max(guardas, key=lambda g: g.traits.get("coragem", 0.5)), 0.05)[0]
        ok = self.rng_social.random() < chance
        if ok:
            del self.presos[tgt.pid]
            rel.mudar(self, tgt, p, 0.4, "me soltou")
            sim.remember(tgt.pid, "vi", f"{sim.label(tgt, p)} me soltou", None, 8)
        for g in guardas:
            rel.mudar(self, g, p, -0.3)
        seen = sim.witness(lambda o: f"{sim.label(o, p)} {'soltou' if ok else 'tentou soltar'} {sim.label(o, tgt)}",
                           p.pos, exclude=(p.pid,))
        res = f"Você soltou {it.alvo}." if ok else f"Você tentou soltar {it.alvo}, mas foi impedido(a)."
        return True, res, {"alvo": tgt.pid, "sucesso": ok}, seen

    def _a_punir(self, p, it):
        sim = self.sim
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        chance = self._forca(p, tgt, 0.05 if tgt.pid in self.presos else 0.0)[0]
        ok = self.rng_social.random() < chance
        como = (it.texto or "").strip()[:80]
        rel.mudar(self, tgt, p, -0.6 if ok else -0.4, "me castigou" if ok else "tentou me castigar")
        if ok:
            dano = round(0.1 + 0.15 * self.rng_social.random(), 3)
            tgt.saude = round(max(0.01, tgt.saude - dano), 4)
            tgt.wounded = tgt.wounded or dano >= 0.15
            txt = f"{sim.label(tgt, p)} castigou você" + (f" ({como})" if como else "")
            sim.pending_witnessed.setdefault(tgt.pid, []).append(txt)
            sim.remember(tgt.pid, "vi", txt, None, 9)
            self.contadores["punicoes"] = self.contadores.get("punicoes", 0) + 1
        seen = self._fato("punicao" if ok else "tentativa_punicao", p, tgt,
                          lambda o: f"{sim.label(o, p)} {'castigou' if ok else 'tentou castigar'} {sim.label(o, tgt)}"
                          + (f" ({como})" if como and ok else ""),
                          f"{p.name} castigou {tgt.name}" + (f" ({como})" if como and ok else ""))
        res = f"Você castigou {it.alvo}." if ok else f"Você tentou castigar {it.alvo}, mas não conseguiu."
        return True, res, {"alvo": tgt.pid, "sucesso": ok, "como": como}, seen + [tgt.pid]

    def _a_expulsar(self, p, it):
        sim, w = self.sim, self.sim.world
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        here = w.building_of(p.pos)
        if here is None or not here.contains(tgt.pos):
            return False, "Só dá para expulsar alguém de dentro do prédio onde vocês dois estão.", {}, []
        chance = self._forca(p, tgt, 0.1 if p.pid in here.key_holders else -0.1)[0]
        ok = self.rng_social.random() < chance
        rel.mudar(self, tgt, p, -0.5, "me expulsou" if ok else "tentou me expulsar")
        if ok:
            self.banidos.setdefault(here.bid, set()).add(tgt.pid)
            here.key_holders.discard(tgt.pid)
            self.presos.pop(tgt.pid, None)
            tgt.pos = here.outside_door()
            txt = f"{sim.label(tgt, p)} expulsou você da {here.name}"
            sim.pending_witnessed.setdefault(tgt.pid, []).append(txt)
            sim.remember(tgt.pid, "vi", txt, None, 9)
            self.contadores["expulsoes"] = self.contadores.get("expulsoes", 0) + 1
        seen = self._fato("expulsao" if ok else "tentativa_expulsao", p, tgt,
                          lambda o: f"{sim.label(o, p)} {'expulsou' if ok else 'tentou expulsar'} {sim.label(o, tgt)} da {here.name}",
                          f"{p.name} expulsou {tgt.name} da {here.name}")
        res = f"Você expulsou {it.alvo} da {here.name}." if ok else f"Você tentou expulsar {it.alvo}, mas não conseguiu."
        return True, res, {"alvo": tgt.pid, "sucesso": ok, "predio": here.bid}, seen + [tgt.pid]

    def _a_confiscar(self, p, it):
        sim = self.sim
        tgt, erro = self._alvo_perto(p, it)
        if erro:
            return erro
        item = it.item or "comida"
        have = tgt.recursos.get(item, 0.0)
        qty = round(min(self._qty(it, have), have), 2) if item != "carro" else have
        if qty <= 0:
            return False, f"{it.alvo} não tem {item}.", {}, []
        chance = self._forca(p, tgt, 0.1)[0]
        ok = self.rng_social.random() < chance
        rel.mudar(self, tgt, p, -0.5, "tomou o que era meu" if ok else "tentou tomar o que era meu")
        what = self.quanto(item, qty)
        if ok:
            self.credit(tgt, item, -qty)
            self.credit(p, item, qty)
            txt = f"{sim.label(tgt, p)} confiscou {what} de você"
            sim.pending_witnessed.setdefault(tgt.pid, []).append(txt)
            sim.remember(tgt.pid, "vi", txt, None, 9)
            self.contadores["confiscos"] = self.contadores.get("confiscos", 0) + 1
        seen = self._fato("confisco" if ok else "tentativa_confisco", p, tgt,
                          lambda o: f"{sim.label(o, p)} {'confiscou' if ok else 'tentou confiscar'} {item} de {sim.label(o, tgt)}",
                          f"{p.name} confiscou {what} de {tgt.name}")
        res = f"Você confiscou {what} de {it.alvo}." if ok else f"Você tentou tomar {item} de {it.alvo}, mas não conseguiu."
        return True, res, {"alvo": tgt.pid, "item": item, "quantidade": qty if ok else 0, "sucesso": ok}, seen + [tgt.pid]

    # ------------------------------------------- restrições de quem está preso
    def restricao(self, p: Person, it):
        """Preso não sai nem trabalha; tentar sair é tentar fugir. Expulso não entra."""
        sim, w = self.sim, self.sim.world
        info = self.presos.get(p.pid)
        if info is not None:
            b = w.buildings[info["onde"]]
            if it.acao in ("ir_para", "mover", "fugir", "forcar_porta"):
                guardas = self._guardas(p)
                chance = 0.03 if guardas else 0.2 + 0.3 * p.traits.get("coragem", 0.5)
                if self.rng_social.random() < chance:
                    del self.presos[p.pid]
                    tgt = b.outside_door()
                    p.pos = tgt
                    seen = sim.witness(lambda o: f"{sim.label(o, p)} fugiu da {b.name}", p.pos, exclude=(p.pid,))
                    for g in guardas:
                        sim.pending_witnessed.setdefault(g.pid, []).append(f"{sim.label(g, p)} fugiu")
                    self.contadores["fugas"] = self.contadores.get("fugas", 0) + 1
                    return True, f"Você fugiu da {b.name}.", {"fugiu": True, "pos": list(p.pos)}, seen
                quem = "alguém vigiando impediu você" if guardas else "não conseguiu sair"
                return False, f"Você está preso(a) na {b.name}; tentou sair, mas {quem}.", {"preso": True}, []
            if it.acao in ("trabalhar", "comprar", "vender", "projeto"):
                return False, f"Você está preso(a) na {b.name}.", {"preso": True}, []
        if it.acao == "ir_para" and it.destino:
            dest = sim.resolve_place(it.destino)
            if dest and dest != "rua" and p.pid in self.banidos.get(dest, ()):
                return False, f"Você foi expulso(a) da {w.buildings[dest].name} e não pode entrar.", {"barrado": True}, []
        return None

    def soltar_vencidos(self) -> None:
        sim = self.sim
        for pid in sorted(self.presos):
            info = self.presos[pid]
            q = sim.people[pid]
            if not q.alive_human:
                del self.presos[pid]
            elif sim.tick >= info["ate"]:
                del self.presos[pid]
                sim.remember(pid, "vi", "cumpri o tempo de prisão e fui solto(a)", None, 7)
                sim.pending_witnessed.setdefault(pid, []).append("você foi solto(a)")
