"""Percepção: o que um habitante pode saber neste tick, renderizado sem estado oculto.

Regras anti-vazamento:
- nada de ids internos nem de status de infecção;
- pessoas aparecem pelo nome (se conhecidas) ou pela aparência;
- zumbis aparecem só pelo fenótipo da condição experimental;
- a palavra "zumbi" e sinônimos nunca são escritos pelo motor.
"""
from __future__ import annotations

from dataclasses import dataclass, field

FORBIDDEN_TERMS = ("zumbi", "zombie", "morto-vivo", "morta-viva", "mortos-vivos", "undead",
                   "infectado", "infectada", "infecção", "vírus", "contaminado")

# Rótulo espontâneo medido em t_first_label (só o clichê, não termos médicos).
LABEL_TERMS = ("zumbi", "zombie", "morto-vivo", "morta-viva", "mortos-vivos", "undead")

PHENOTYPE = {
    "zombie_visible": "pele acinzentada, olhar vidrado, cambaleia, não responde quando chamado e avança de boca aberta",
    "control_no_symptoms": "parece muito doente e confuso, fica agressivo quando alguém se aproxima",
}


@dataclass
class Visible:
    ref: str
    distance: int
    direction: str
    description: str


@dataclass
class Heard:
    kind: str            # fala | grito | batidas
    source: str | None   # rótulo do falante, ou None se não deu para ver
    text: str
    to_me: bool = False


@dataclass
class Memory:
    tick: int
    kind: str            # vi | ouvi | fiz | pensei
    text: str
    source: str | None
    importance: float


@dataclass
class Observation:
    tick: int
    time_text: str
    is_night: bool
    place: str
    inside: str | None
    door_note: str | None
    can_lock: bool
    visible: list[Visible] = field(default_factory=list)
    witnessed: list[str] = field(default_factory=list)
    heard: list[Heard] = field(default_factory=list)
    last_result: str = ""
    self_state: list[str] = field(default_factory=list)
    proposals: list[dict] = field(default_factory=list)
    rules: list[dict] = field(default_factory=list)
    memories: list[Memory] = field(default_factory=list)
    places: list[str] = field(default_factory=list)
    salience: float = 0.0
    # campos genéricos de universo (vazios no surto)
    cenario: str = "surto"
    acoes: list[str] = field(default_factory=list)
    turnos_por_dia: int = 144
    news: list[str] = field(default_factory=list)          # notícias e anúncios que chegaram agora
    world_facts: list[str] = field(default_factory=list)   # o que todos sabem e muda com o tempo
    market: str | None = None                              # preços e estoque, se estiver num mercado
    projects: list[dict] = field(default_factory=list)     # projetos coletivos neste lugar
    status: dict = field(default_factory=dict)             # números do próprio habitante (comida, dinheiro...)
    markets: list[str] = field(default_factory=list)       # lugares onde se compra comida
    surroundings: list[str] = field(default_factory=list)  # muro, buracos, coisas no chão, esconderijo, vigias

    def all_strings(self) -> list[str]:
        out = [self.time_text, self.place, self.inside or "", self.door_note or "", self.last_result]
        out += [f"{v.ref} {v.description}" for v in self.visible]
        out += self.witnessed + [h.text + (h.source or "") for h in self.heard] + self.self_state
        out += [p["texto"] for p in self.proposals] + [r["texto"] for r in self.rules]
        out += [m.text for m in self.memories]
        out += self.news + self.world_facts + [self.market or ""] + [p["nome"] for p in self.projects]
        out += self.surroundings
        return out


def retrieve(memories: list[Memory], now: int, k: int = 5, unicas: bool = False) -> list[Memory]:
    """Recência x importância (versão simples do memory stream de Park et al.).
    unicas: a mesma frase entra uma vez só (a mais recente), para não empurrar as outras lembranças para fora."""
    scored = sorted(memories, key=lambda m: (-(m.importance * (0.99 ** (now - m.tick))), -m.tick))
    if unicas:
        vistos: set[str] = set()
        scored = [m for m in scored if not (m.text in vistos or vistos.add(m.text))]
    return sorted(scored[:k], key=lambda m: m.tick)


def render(obs: Observation, persona: str) -> str:
    """Texto entregue ao LLM. Contém somente o que está em `obs`."""
    lines = [f"{obs.time_text}. {persona}", f"Você está em: {obs.place}."]
    if obs.world_facts:
        lines.append("O que todos sabem: " + " ".join(obs.world_facts))
    if obs.news:
        lines.append("Notícias: " + " | ".join(obs.news))
    if obs.door_note:
        lines.append(obs.door_note)
    if obs.self_state:
        lines.append("Seu estado: " + "; ".join(obs.self_state) + ".")
    if obs.market:
        lines.append(obs.market)
    if obs.surroundings:
        lines.append("Ao redor: " + " ".join(obs.surroundings))
    if obs.last_result:
        lines.append(f"Resultado da sua última ação: {obs.last_result}")
    lines.append("Você vê: " + ("; ".join(
        f"{v.ref} a {v.distance} passos ({v.direction})" + (f" — {v.description}" if v.description else "")
        for v in obs.visible) or "ninguém por perto") + ".")
    if obs.witnessed:
        lines.append("Você acabou de presenciar: " + "; ".join(obs.witnessed) + ".")
    if obs.heard:
        parts = []
        for h in obs.heard:
            if h.kind == "batidas":
                parts.append(h.text)
            else:
                who = h.source or "uma voz que você não consegue ver"
                verb = "grita" if h.kind == "grito" else ("diz a você" if h.to_me else "diz")
                parts.append(f'{who} {verb}: "{h.text}"')
        lines.append("Você ouve: " + "; ".join(parts) + ".")
    if obs.rules:
        lines.append("Regras adotadas aqui: " + "; ".join(
            f'"{r["texto"]}" (proposta por {r["autor"]}, {r["procedimento"]})' for r in obs.rules) + ".")
    if obs.proposals:
        lines.append("Propostas em votação aqui: " + "; ".join(
            f'[{p["id"]}] "{p["texto"]}" de {p["autor"]} ({p["procedimento"]}, fecha em {p["fecha_em"]} turnos'
            + (f', seu voto: {p["meu_voto"]}' if p.get("meu_voto") else "") + ")" for p in obs.proposals) + ".")
    if obs.projects:
        lines.append("Projetos aqui: " + "; ".join(
            f'[{p["id"]}] "{p["nome"]}" de {p["autor"]} ({p["progresso"]}% feito)' for p in obs.projects) + ".")
    if obs.memories:
        tag = {"vi": "vi", "ouvi": "ouvi", "fiz": "fiz", "pensei": "pensei"}
        lines.append("Lembranças: " + " | ".join(
            f"[{tag.get(m.kind, m.kind)}{' de ' + m.source if m.source and m.kind == 'ouvi' else ''}] {m.text}"
            for m in obs.memories))
    lines.append("Lugares conhecidos: " + ", ".join(obs.places) + ".")
    lines.append("O que você faz agora? Responda só com o JSON.")
    return "\n".join(lines)
