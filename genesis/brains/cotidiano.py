"""Vida urbana do cérebro sem LLM: emprego, banca, conta de água, carro, celular, eleição e governo.

Só decide com o que está em Observation.status. São chances pequenas por dia, inclinadas pelos traços; nada é certo
nem proibido. Os pesos são hipóteses de uma linha de base, não medidas de gente real (ver genesis/referencias.py).
"""
from __future__ import annotations

from ..intent import Intent
from ..perception import Observation

PESO_LUGAR = {"Padaria São Jorge": None, "Mercearia Central": "egoismo", "Escola Municipal": "sociabilidade",
              "Clínica Bem-Estar": "empatia", "Igreja Matriz": "religiosidade", "Prefeitura": "cautela"}
RECADOS = ("Tudo bem por aí?", "Como estão as coisas em casa?", "Precisa de alguma coisa?")
POSTS = ("Bom dia, cidade!", "Alguém sabe de trabalho por aí?", "Os preços não param de subir.")


def _sorteio(r, itens: list[tuple[float, object]]):
    x = r.random() * sum(p for p, _ in itens)
    for p, v in itens:
        x -= p
        if x <= 0:
            return v
    return itens[-1][1]


def _tr(t: dict, k: str) -> float:
    return t.get(k, 0.5)


def decidir_urbano(persona, obs: Observation, st: dict) -> Intent | None:
    t, s, r = persona.traits, obs.status, st["rng"]
    acoes = set(obs.acoes or ())
    dinheiro = s.get("dinheiro", 0.0)
    if s.get("preso"):
        return None

    banca = s.get("banca")
    dias = s.get("comida", 0.0) / (s.get("consumo_dia", 1.0) or 1.0)
    if banca and banca["aqui"] and not (dias < 1 and banca["estoque"] < 1 and dinheiro > 0 and "não trouxeram" in (obs.last_result or "")):
        if dias < 2 and banca["estoque"] >= 1:
            return Intent(acao="comprar", item="comida", quantidade=4.0, pensamento="Levo um pouco da minha banca para casa.")
        if banca["estoque"] < 25 and banca["disponivel"] >= 1 and dinheiro > 3 * banca["atacado"]:
            return Intent(acao="abastecer", quantidade=round(0.8 * dinheiro / banca["atacado"], 1),
                          pensamento="A banca precisa de mercadoria.")
        if banca["estoque"] < 1 and dinheiro < 2 * banca["atacado"] and r.random() < 0.2:
            return Intent(acao="pedir_demissao", pensamento="Fiquei sem dinheiro para repor a banca; vou procurar outra coisa.")
        if banca["preco"] < banca["atacado"] and r.random() < 0.3:
            return Intent(acao="definir_preco", quantidade=round(banca["atacado"] * 1.25, 2),
                          pensamento="Assim eu vendo no prejuízo.")

    last = (obs.last_result or "").lower()
    if "no seu trabalho" in last and "port" in last and "fechado" in last:
        st["trabalho_barrado"] = st.get("trabalho_barrado", 0) + 1
    barrado = st.get("trabalho_barrado", 0) >= 3 and s.get("trabalho") != "desempregado"
    vazio = [e for e in s.get("empregos", []) if e["mercado"] and e["gente"] == 0]
    if vazio and dias < 5 and s.get("idade_p", 0) >= 18 and s.get("trabalho") != "feirante" and r.random() < 0.15:
        perto = [e for e in vazio if e["perto"]]                # mercado parado por falta de gente
        if perto:
            return Intent(acao="procurar_emprego", destino=perto[0]["lugar"], pensamento="Se ninguém abrir o mercado, ninguém come.")
    vagas = [e for e in s.get("empregos", []) if (e["perto"] or not barrado) and e["lugar"] != persona.workplace]
    if vagas and s.get("idade_p", 0) >= 18 and (barrado or s.get("trabalho") == "desempregado") and r.random() < 0.25:
        st["trabalho_barrado"] = 0
        ops = []
        for e in vagas:
            k = PESO_LUGAR.get(e["lugar"])
            ops.append(((0.5 + (_tr(t, k) if k else 0.5)) * (4.0 if e["gente"] == 0 else 1.0) * (1.0 if e["perto"] else 0.15),
                        e["lugar"]))
        return Intent(acao="procurar_emprego", destino=_sorteio(r, ops), pensamento="Preciso de trabalho.")
    if s.get("pode_aposentar") and r.random() < (0.002 + 0.0015 * (s.get("idade_p", 65) - 65)) * (1.8 - s.get("saude", 1.0)):
        return Intent(acao="aposentar", pensamento="Já trabalhei bastante.")
    if s.get("pode_abrir_banca") and "abrir_comercio" in acoes and dinheiro > 100:
        falta = 4.0 if not s.get("bancas_perto") else 0.5
        parado = 3.0 if s.get("trabalho") == "desempregado" else 1.0
        if r.random() < 0.0008 * falta * parado * (0.3 + t["lideranca"] + t["coragem"]):
            return Intent(acao="abrir_comercio", pensamento="Vou vender comida por conta própria.")

    a = s.get("agua")
    if a and obs.tick - st.get("agua_t", -999) >= 60:
        aperto = max(0.0, 0.5 - a["nivel"]) * 2 * (0.4 + t["cautela"] + _tr(t, "empatia")) + (0.04 if a["conta"] > 0.15 * max(dinheiro, 1) else 0.0)
        if aperto > 0 and r.random() < 0.05 * aperto:
            st["agua_t"] = obs.tick
            return Intent(acao="usar_agua", quantidade=round(a["costume"] * ((0.4 if a["nivel"] < 0.3 else 0.7) + 0.2 * r.random())), pensamento="Melhor economizar água.")
        if a["alvo"] and a["nivel"] > 0.6 and r.random() < 0.03 * (0.3 + _tr(t, "egoismo")):
            st["agua_t"] = obs.tick
            return Intent(acao="usar_agua", quantidade=a["costume"], pensamento="Tem água de sobra.")

    if s.get("carro") == 0 and dinheiro > 1.5 * s.get("preco_carro", 1e9) and r.random() < 0.01:
        return Intent(acao="comprar", item="carro", pensamento="Vou comprar um carro.")
    if s.get("contatos") and r.random() < 0.05 * t["sociabilidade"]:
        cena = next((c for c in st.get("cenas", []) if not c.get("contada")), None)
        texto = None
        if cena:                                                 # contar o que viu, agora sem estar perto de ninguém
            cena["contada"] = True
            texto = f"Vocês souberam? {cena['texto'].replace('de você', 'de mim').replace('você', 'eu')}."
        if r.random() < 0.3:
            return Intent(acao="publicar", texto=texto or POSTS[r.randrange(len(POSTS))], pensamento="Vou postar.")
        return Intent(acao="mensagem", alvo=s["contatos"][r.randrange(len(s["contatos"]))],
                      texto=texto or RECADOS[r.randrange(len(RECADOS))], pensamento="Vou mandar mensagem.")

    g = s.get("governo")
    if g:
        it = _politica(t, s, g, obs, st, r)
        if it is not None:
            return it
    taxa = s.get("retencao") or (g or {}).get("imposto", 0.0)
    if taxa > 0 and r.random() < 0.25 * taxa * (0.5 + _tr(t, "egoismo")):        # imposto alto desanima um pouco
        return Intent(acao="esperar", pensamento="Com tanto desconto, hoje não trabalho.")
    return None


def _politica(t: dict, s: dict, g: dict, obs: Observation, st: dict, r) -> Intent | None:
    adulto = s.get("idade_p", 0) >= 18
    e = g["eleicao"]
    if e is not None and e <= 30 and adulto and not g["concorro"] and r.random() < 0.02 * t["lideranca"] ** 2 * (0.5 + t["sociabilidade"]):
        return Intent(acao="candidatar", texto="Quero cuidar melhor da cidade.", pensamento="Vou concorrer.")
    if e is not None and e <= 10 and not g["votei"] and g["candidatos"] and s.get("idade_p", 0) >= 16 and r.random() < 0.35:
        nome = max(g["candidatos"], key=lambda c: c[1] + 0.4 * r.random())[0]
        return Intent(acao="votar_em", alvo=nome, pensamento=f"Voto em {nome}.")
    if g["sou_eu"]:
        if r.random() < 0.02 * (1 - _tr(t, "honestidade")) * (0.4 + _tr(t, "egoismo")) and g["cofre"] > 100:
            return Intent(acao="desviar", quantidade=round(0.2 * g["cofre"], 2), pensamento="Ninguém vai notar.")
        if obs.tick - st.get("gov_t", -999) < 30:
            return None
        st["gov_t"] = obs.tick
        if g["agua"] is not None and g["agua"] < 0.25 and not g["racionamento"]:
            return Intent(acao="decretar", medida="racionamento_agua", quantidade=110, pensamento="A água está acabando.")
        if g["racionamento"] and g["agua"] > 0.6:
            return Intent(acao="decretar", medida="racionamento_agua", quantidade=0, pensamento="Já dá para liberar.")
        teto = 0.6 if g["forma"] == "ditador" else 0.35
        if (g["servicos"] < 0.7 or _tr(t, "egoismo") > 0.8 and g["forma"] == "ditador") and g["imposto"] < teto:
            return Intent(acao="decretar", medida="imposto", quantidade=round(min(teto, g["imposto"] + 0.05), 2),
                          pensamento="Falta dinheiro para a cidade.")
        if g["cofre"] > 3000 and g["servicos"] > 0.75 and _tr(t, "empatia") > 0.4 and g["imposto"] >= 0.05:
            return Intent(acao="decretar", medida="imposto", quantidade=round(g["imposto"] - 0.05, 2),
                          pensamento="Dá para cobrar menos.")
        return None
    if g["forma"] == "ditador" and adulto and (g["vago"] or g["perto"]):
        raiva = st.get("emo", {}).get("raiva", 0.0)
        p = 0.01 * t["coragem"] * t["lideranca"] * (0.3 + raiva + max(0.0, -g["afeto"])) * (3 if g["vago"] else 1)
        if r.random() < p:
            return Intent(acao="tomar_poder", pensamento="Isto precisa mudar, e vou ser eu.")
    return None
