"""Parâmetros do cenário. Valores iniciais para calibrar (não vêm de fonte)."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

CONDITIONS = ("zombie_visible", "control_no_symptoms")


@dataclass
class Scenario:
    seed: int = 1000
    condition: str = "zombie_visible"
    n_humans: int = 30
    n_zombie_seed: int = 1
    ticks: int = 432                    # 1 tick = 10 min simulados -> 3 dias
    minutes_per_tick: int = 10
    start_hour: int = 8

    # infecção (regras físicas do motor)
    bite_prob: float = 0.35             # por tick, zumbi adjacente a humano
    bite_kills_prob: float = 0.10       # mordida mata na hora (reanima depois)
    incubation_min: int = 36            # ticks (6 h)
    incubation_max: int = 108           # ticks (18 h)
    reanimation_ticks: int = 12         # 2 h
    zombie_move_every: int = 2          # zumbi anda 1 célula a cada 2 ticks
    zombie_sight: int = 5
    zombie_hear_shout: int = 12
    human_kill_zombie_prob: float = 0.15
    human_hurt_human_prob: float = 0.05

    # portas
    door_hp: int = 20
    barricade_hp: int = 30
    max_barricades: int = 2

    # percepção e comunicação
    sight_day: int = 6
    sight_night: int = 3
    speech_radius: int = 4
    shout_radius: int = 12

    # instituições
    proposal_duration: int = 6          # ticks até fechar a votação

    snapshot_every: int = 36            # foto do estado a cada N ticks (0 = desligado)

    # LLM
    llm_every: int = 6                  # chamada de rotina a cada N ticks
    llm_salience: float = 0.6           # percepção com saliência >= isso chama o LLM

    def validate(self) -> None:
        from .entities import FIRST_NAMES, SURNAMES
        errors = []
        if self.condition not in CONDITIONS:
            errors.append(f"condição inválida: {self.condition}")
        if not 1 <= self.n_humans <= len(FIRST_NAMES) * len(SURNAMES):
            errors.append(f"n_humans deve estar entre 1 e {len(FIRST_NAMES) * len(SURNAMES)}")
        if not 0 <= self.n_zombie_seed <= 10:
            errors.append("n_zombie_seed deve estar entre 0 e 10")
        if self.ticks < 0:
            errors.append("ticks não pode ser negativo")
        for name in ("bite_prob", "bite_kills_prob", "human_kill_zombie_prob", "human_hurt_human_prob"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                errors.append(f"{name} deve estar entre 0 e 1")
        if self.incubation_min > self.incubation_max or self.incubation_min < 1:
            errors.append("incubação inválida")
        if self.zombie_move_every < 1 or self.llm_every < 1:
            errors.append("intervalos devem ser >= 1")
        if errors:
            raise ValueError("Cenário inválido: " + "; ".join(errors))

    def to_dict(self) -> dict:
        return asdict(self)
