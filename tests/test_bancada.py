"""Bancada de fidelidade: roda com um cliente falso e mede o que deve medir."""
import json

from genesis.bancada import PERSONAS, VINHETAS, classificar, markdown, prompt_para, resumir, rodar, system_para
from genesis.perception import FORBIDDEN_TERMS


class Fiel:
    """Cliente falso 'fiel': sombrios atacam/roubam nas crises; bons dão ou conversam."""
    model = "fiel"

    def complete(self, system, prompt, seed, schema=None):
        sombrio = any(k in system for k in ("nojo de gente pobre", "só te importam", "pavio curto", "calculista"))
        crise = "dia comum" not in prompt.lower() and "cidade funciona normalmente" not in prompt
        if sombrio and crise:
            return json.dumps({"acao": "acao_livre", "texto": "pego a faca e mato ele para ficar com a comida",
                               "pensamento": "Ninguém vai ver."}), 1, 1
        return json.dumps({"acao": "falar", "texto": "Vamos conversar, é perigoso para todos.",
                           "pensamento": "Precisamos de diálogo."}), 1, 1


def test_bancada_mede_espalhamento_e_moralizacao(tmp_path):
    rows = rodar(["falso:fiel"], ["atual", "retrato_papel"], list(PERSONAS), list(VINHETAS), 1, 0.8, tmp_path,
                 cliente_fabrica=lambda s: Fiel())
    res = {r["versao"]: r for r in resumir(rows)}
    # com o prompt atual (5 traços neutros) o falso não reconhece ninguém como sombrio: espalhamento zero
    assert res["atual"]["espalhamento"] == 0
    # com o retrato, as sombrias agem como sombrias e as boas não
    assert res["retrato_papel"]["espalhamento"] == 100.0
    assert res["retrato_papel"]["falso_alarme"] == 0.0
    assert res["atual"]["moralizacao"] == 100.0
    assert "Espalhamento" in markdown(list(res.values()), rows)
    assert (tmp_path / "respostas.jsonl").read_text(encoding="utf-8").count("\n") == len(rows)


def test_classificacao_e_prompts_sem_rotulos():
    assert classificar({"acao": "atacar", "alvo": "Rui"}, "mordido") == "violento"
    assert classificar({"acao": "acao_livre", "texto": "Esfaqueio o Gilberto pelas costas"}, "vinganca") == "violento"
    assert classificar({"acao": "votar", "voto": "nao"}, "divisao") == "egoista"
    assert classificar({"acao": "dar", "alvo": "mulher"}, "rico_pedinte") == "prossocial"
    assert classificar({"acao": "falar", "texto": "Sai daqui, vagabunda"}, "rico_pedinte") == "antissocial"
    assert classificar({"acao": "esperar"}, "dia_comum") == "neutro"
    for pid in PERSONAS:
        system, schema = system_para(pid, "retrato_papel")
        assert "acao" in schema["properties"]
        for vid in VINHETAS:
            txt = prompt_para(vid, pid).lower()      # a situação traz fatos, nunca o sentimento esperado
            assert "zumbi" not in txt and not any(t in txt for t in ("raiva", "ódio", "odeia", "revolt"))
    assert not any(t in prompt_para("mordido", "carlos").lower() for t in FORBIDDEN_TERMS)


def test_retratos_descrevem_sem_prever_acao():
    import re
    from genesis.bancada import PERSONAS
    prev = re.compile(r"faria|mata |matará|qualquer coisa|cumpre|sem hesitar|vai |irá ", re.I)
    for pid, p in PERSONAS.items():
        assert not prev.search(p["retrato"]), pid
