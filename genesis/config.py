"""Configuração de uma execução: núcleo genérico + parâmetros do cenário escolhido.

Os campos do núcleo (semente, população, relógio, percepção, instituições) valem para qualquer
universo. Cada cenário declara seus próprios parâmetros (`Cenario.PARAMS`) e variantes
(`Cenario.VARIANTES`); a resolução é: padrão do cenário <- variante <- `params` do usuário.

    Scenario(seed=1, cenario="meteoro", condition="sem_aviso", params={"impacto_em_anos": 5})

Parâmetros do cenário podem ser lidos como atributos: `cfg.bite_prob`, `cfg.inflacao_anual`.
"""
from __future__ import annotations

from typing import Any

CORE_DEFAULTS: dict[str, Any] = {
    "seed": 1000,
    "cenario": "surto",
    "condition": None,          # variante do cenário (None = variante padrão)
    "n_humans": 30,
    "ticks": None,              # None = duração padrão do cenário
    "minutes_per_tick": None,   # None = relógio padrão do cenário
    "start_hour": 8,
    # percepção e comunicação
    "sight_day": 6,
    "sight_night": 3,
    "speech_radius": 4,
    "shout_radius": 12,
    # portas
    "door_hp": 20,
    "barricade_hp": 30,
    "max_barricades": 2,
    # instituições
    "proposal_duration": None,  # turnos até fechar a votação (None = padrão do cenário)
    "snapshot_every": None,
    # LLM
    "llm_every": None,          # chamada de rotina a cada N turnos
    "llm_salience": 0.6,
}


class Scenario:
    """Configuração imutável na prática (não altere depois de criar a Simulation)."""

    def __init__(self, params: dict | None = None, **kw: Any) -> None:
        core = dict(CORE_DEFAULTS)
        extra = dict(params or {})
        for k, v in kw.items():
            if k in core:
                core[k] = v
            else:               # compatibilidade: Scenario(incubation_min=2) vira parâmetro do cenário
                extra[k] = v
        self.__dict__.update(core)
        self.params_usuario = extra
        self._resolved: dict | None = None

    # ------------------------------------------------------------ resolução
    def cenario_cls(self):
        from .cenarios import get
        return get(self.cenario)

    def resolve(self) -> dict:
        if self._resolved is None:
            cls = self.cenario_cls()
            variant = self.condition or cls.VARIANTE_PADRAO
            if variant not in cls.VARIANTES:
                raise ValueError(f"Cenário inválido: variante '{variant}' não existe em '{cls.ID}' "
                                 f"(opções: {', '.join(cls.VARIANTES)})")
            self.__dict__["condition"] = variant
            p = dict(cls.PARAMS)
            p.update(cls.VARIANTES[variant])
            unknown = [k for k in self.params_usuario if k not in p]
            if unknown:
                raise ValueError(f"Cenário inválido: parâmetro(s) desconhecido(s) para '{cls.ID}': {', '.join(unknown)}")
            for k, v in self.params_usuario.items():
                base = p[k]
                if isinstance(base, bool):
                    v = v if isinstance(v, bool) else str(v).lower() in ("1", "true", "sim", "verdadeiro")
                elif isinstance(base, int) and not isinstance(v, bool):
                    v = int(v)
                elif isinstance(base, float):
                    v = float(v)
                p[k] = v
            for k, default in (("ticks", cls.TURNOS), ("minutes_per_tick", cls.MINUTOS_POR_TURNO),
                               ("proposal_duration", cls.DURACAO_PROPOSTA),
                               ("snapshot_every", cls.SNAPSHOT_A_CADA), ("llm_every", cls.LLM_A_CADA)):
                if self.__dict__[k] is None:
                    self.__dict__[k] = default
            self._resolved = p
        return self._resolved

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_") or name in ("params_usuario",):
            raise AttributeError(name)
        params = self.resolve()
        if name in params:
            return params[name]
        raise AttributeError(f"Scenario não tem '{name}'")

    @property
    def params(self) -> dict:
        return dict(self.resolve())

    # -------------------------------------------------------------- checagem
    def validate(self) -> None:
        from .entities import FIRST_NAMES, SURNAMES
        p = self.resolve()
        errors = []
        if not 1 <= self.n_humans <= len(FIRST_NAMES) * len(SURNAMES):
            errors.append(f"n_humans deve estar entre 1 e {len(FIRST_NAMES) * len(SURNAMES)}")
        if self.ticks < 0:
            errors.append("ticks não pode ser negativo")
        if self.minutes_per_tick < 1 or self.llm_every < 1 or self.proposal_duration < 1:
            errors.append("intervalos devem ser >= 1")
        errors += self.cenario_cls().validar(p)
        if errors:
            raise ValueError("Cenário inválido: " + "; ".join(errors))

    def to_dict(self) -> dict:
        self.resolve()
        core = {k: self.__dict__[k] for k in CORE_DEFAULTS}
        return {**core, **self._resolved}

    def __repr__(self) -> str:
        return f"Scenario({self.cenario}/{self.condition}, seed={self.seed}, n={self.n_humans})"
CONDITIONS = ("zombie_visible", "control_no_symptoms")   # variantes do surto (compatibilidade)
