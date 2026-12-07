"""Habitantes. Estados ocultos (infecção, saúde exata) só o motor lê."""
from __future__ import annotations

from dataclasses import dataclass, field

FIRST_NAMES = [
    "Ana", "Bruno", "Carla", "Diego", "Elisa", "Fábio", "Gabriela", "Heitor", "Isabel", "João",
    "Karina", "Lucas", "Marta", "Nelson", "Olívia", "Paulo", "Quitéria", "Rui", "Sônia", "Tiago",
    "Úrsula", "Vítor", "Wanda", "Xavier", "Yara", "Zé", "Beatriz", "Caio", "Denise", "Edson",
    "Fernanda", "Gustavo", "Helena", "Igor", "Joana", "Leonardo", "Mariana", "Otávio", "Patrícia", "Renato",
    "Silvia", "Tânia", "Valter", "Rosa", "Murilo", "Lívia", "Antônio", "Cecília", "Davi", "Regina",
]
SURNAMES = ["Silva", "Souza", "Oliveira", "Santos", "Lima", "Costa", "Pereira", "Almeida", "Ferreira",
            "Rodrigues", "Gomes", "Martins", "Araújo", "Barbosa", "Ribeiro", "Carvalho", "Rocha", "Dias"]
JOBS = {
    "padeiro": "Padaria São Jorge", "comerciante": "Mercearia Central", "professor": "Escola Municipal",
    "enfermeiro": "Clínica Bem-Estar", "padre": "Igreja Matriz", "servidor": "Prefeitura",
    "aposentado": None, "estudante": "Escola Municipal", "médico": "Clínica Bem-Estar",
}
CLOTHES = ["casaco azul", "camisa vermelha", "vestido verde", "jaqueta preta", "camiseta amarela",
           "blusa branca", "macacão cinza", "suéter marrom", "camisa xadrez", "avental"]
BUILDS = ["alto", "baixo", "magro", "corpulento", "de cabelo grisalho", "de óculos", "de boné", "de barba"]

# estados ocultos
HUMAN, INCUBATING, ZOMBIE, DEAD, DESTROYED = "human", "incubating", "zombie", "dead", "destroyed"


@dataclass
class Person:
    pid: str
    name: str
    age: int
    job: str
    home: str                      # bid
    workplace: str | None          # bid
    traits: dict[str, float]
    appearance: str
    pos: tuple[int, int]
    status: str = HUMAN
    turn_at: int | None = None     # incubação -> zumbi (oculto)
    reanimate_at: int | None = None
    wounded: bool = False          # ferida visível de mordida
    known: set[str] = field(default_factory=set)   # pids cujo nome conhece
    is_outsider: bool = False
    # estado mental (escrito pelo cérebro, lido só por ele e pelas métricas)
    danger: float = 0.0
    last_result: str = ""
    plan: dict | None = None
    # estado físico e material genérico (usado pelos cenários de sociedade)
    recursos: dict[str, float] = field(default_factory=dict)   # ex.: {"comida": 14, "dinheiro": 300}
    saude: float = 1.0
    fome: int = 0                  # dias seguidos sem comer o suficiente
    distrito: str | None = None
    causa_morte: str | None = None
    # psique (genesis/psique.py): quem a pessoa é, de onde veio, quem ama
    genero: str = "m"
    passado: list[str] = field(default_factory=list)
    lacos: dict[str, tuple[str, float]] = field(default_factory=dict)   # pid -> (conjuge|filho|pai|irmao|amigo|desafeto, força)
    dependentes: list[dict] = field(default_factory=list)              # filhos pequenos (fora do mapa)
    perdas: list[tuple[str, str, int]] = field(default_factory=list)  # (nome, parentesco, tick)

    @property
    def acts(self) -> bool:
        """Pode tomar decisões (humano, mesmo incubando sem saber)."""
        return self.status in (HUMAN, INCUBATING)

    @property
    def alive_human(self) -> bool:
        return self.status in (HUMAN, INCUBATING)
