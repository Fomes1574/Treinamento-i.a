"""Contrato de um cenário (universo) do Genesis.

O motor (`genesis.engine.Simulation`) cuida do que é comum a todo universo: mapa, rotas, percepção
parcial, fala, portas, propostas e votos, memória, registro append-only e determinismo.
O cenário acrescenta as regras físicas próprias por meio de ganchos. Todos são opcionais.

Regras para quem escreve um cenário:
  1. O cenário decide FATOS (fome, preços, impacto do meteoro), nunca comportamentos.
     Ele não força ninguém a fazer nada; só valida intenções e aplica consequências.
  2. Tudo o que um habitante sabe vem da percepção (`completar_obs`), nunca do estado oculto.
  3. Use só os geradores `sim.rng[...]` para sorteios (reprodutibilidade).
  4. Todo efeito relevante vira evento no registro (`sim.log.emit`).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from ..engine import Simulation
    from ..entities import Person
    from ..intent import Intent
    from ..perception import Observation

# Ações do núcleo, que todo universo entende.
ACOES_NUCLEO = ("ir_para", "mover", "falar", "gritar", "trancar_porta", "destrancar_porta", "barricar",
                "atacar", "fugir", "propor_regra", "votar", "esperar")


class Cenario:
    ID = "base"
    NOME = "Cenário base"
    DESCRICAO = ""
    CATEGORIA = "geral"

    # relógio e ritmo padrão (podem ser trocados pelo usuário)
    MINUTOS_POR_TURNO = 10
    TURNOS = 432
    DURACAO_PROPOSTA = 6
    SNAPSHOT_A_CADA = 36
    LLM_A_CADA = 6

    PARAMS: dict[str, Any] = {
        "human_hurt_human_prob": 0.05,   # chance de 'atacar' derrubar uma pessoa
        "passos_por_turno": 1,           # células andadas por 'ir_para' num turno (grande = chega no mesmo turno)
    }
    # descrição curta de cada parâmetro (mostrada no Studio e em `python -m genesis.cenarios`)
    PARAMS_AJUDA: dict[str, str] = {}
    VARIANTES: dict[str, dict] = {"padrao": {}}
    VARIANTES_AJUDA: dict[str, str] = {}
    VARIANTE_PADRAO = "padrao"
    ACOES: tuple[str, ...] = ACOES_NUCLEO
    DEPENDENTES = False                       # filhos pequenos fora do mapa (psique.py); precisa de comida
    MEMORIAS_POR_TURNO = 5                    # lembranças recuperadas por turno (recência x importância)
    MEMORIAS_UNICAS = False                   # a mesma frase repetida conta uma vez só
    RNG_EXTRA: tuple[str, ...] = ()           # geradores extras (anexados depois dos do núcleo)
    INDICADORES_DESTAQUE: tuple[str, ...] = ()
    CAMPOS_PESSOA: tuple[str, ...] = ()       # valores extras por pessoa exportados por quadro

    def __init__(self, sim: "Simulation") -> None:
        self.sim = sim

    @classmethod
    def validar(cls, p: dict) -> list[str]:
        return []

    @classmethod
    def info(cls) -> dict:
        return {"id": cls.ID, "nome": cls.NOME, "descricao": cls.DESCRICAO, "categoria": cls.CATEGORIA,
                "minutos_por_turno": cls.MINUTOS_POR_TURNO, "turnos": cls.TURNOS,
                "params": cls.PARAMS, "params_ajuda": cls.PARAMS_AJUDA,
                "variantes": list(cls.VARIANTES), "variantes_ajuda": cls.VARIANTES_AJUDA,
                "variante_padrao": cls.VARIANTE_PADRAO, "variantes_params": cls.VARIANTES,
                "acoes": list(cls.ACOES), "indicadores_destaque": list(cls.INDICADORES_DESTAQUE),
                "campos_pessoa": list(cls.CAMPOS_PESSOA), "origem": getattr(cls, "ORIGEM", "embutido")}

    # ------------------------------------------------------------- montagem
    def preparar_mapa(self, world) -> None:
        """Muros, portões e outras mudanças no mapa antes de povoar."""

    def pos_povoar(self, r) -> None:
        """Depois que os moradores existem (antes do evento 'surgimento')."""

    def texto_mundo(self) -> str:
        """O que TODO habitante sabe sobre o mundo (vai para o prompt de sistema)."""
        return ""

    # -------------------------------------------------------------- percepção
    def visivel(self, alvo: "Person") -> bool:
        """False = não aparece na percepção (ex.: corpo já enterrado)."""
        return True

    def descrever(self, alvo: "Person") -> str | None:
        """Descrição visível de alguém. None = usar a padrão do núcleo."""
        return None

    def ao_ver(self, observador: "Person", alvo: "Person") -> None:
        """Chamado quando alguém enxerga outra pessoa neste turno."""

    def estado_proprio(self, p: "Person") -> list[str]:
        return []

    def completar_obs(self, p: "Person", obs: "Observation") -> None:
        """Acrescenta notícias, recursos, preços etc. à observação."""

    # ------------------------------------------------------------------ ações
    def acoes_ativas(self) -> list[str]:
        """Ações possíveis agora neste universo (um sistema desligado não oferece as suas)."""
        return list(self.ACOES)

    def depois_de_mover(self, p: "Person", de, it) -> str:
        """Custo e risco de um deslocamento já feito; devolve um complemento do resultado."""
        return ""

    def aplicar(self, p: "Person", it: "Intent"):
        """Ações próprias do cenário. Devolve (ok, resultado, payload, visible_to) ou None."""
        return None

    def resolver_ataque(self, p: "Person", alvo: "Person") -> str:
        """Resultado de 'atacar' quando o alvo está ao alcance."""
        sim = self.sim
        r = sim.rng["infect"]
        outcome = "errou"
        if alvo.alive_human and r.random() < sim.cfg.human_hurt_human_prob:
            from ..entities import DEAD
            alvo.status, outcome = DEAD, "derrubou"
            alvo.causa_morte = "ataque"
        return outcome

    def ao_falar(self, falante: "Person", texto: str, grito: bool) -> None:
        pass

    # ------------------------------------------------------------------ tempo
    def inicio_turno(self) -> None:
        pass

    def depois_das_acoes(self) -> None:
        pass

    def progresso(self) -> None:
        pass

    def deve_parar(self) -> bool:
        return False

    # --------------------------------------------------------------- medição
    def censo_extra(self) -> dict:
        return {}

    def indicadores(self) -> dict:
        """Números globais do turno (modo observador; nunca vão para prompts)."""
        return {}

    def campos_pessoa(self, p: "Person") -> list:
        return []

    @classmethod
    def resumo_extra(cls, log) -> dict:
        return {}
