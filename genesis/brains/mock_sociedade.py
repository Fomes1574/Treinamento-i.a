"""Política por regras para os cenários de sociedade (sem LLM).

Serve para rodar sem GPU, testar o motor e ter uma linha de base ("sem LLM") para comparar.
Lê apenas a Observation, os mesmos dados que o LLM recebe. As regras são simples de propósito:
a variedade vem do livre-arbítrio (livre_arbitrio.py: traços + situação + emoções + sorteio com semente);
comportamento realmente inesperado (texto novo, planos longos) deve vir do LLM.
"""
from __future__ import annotations

from ..intent import Intent
from .cotidiano import decidir_urbano
from .livre_arbitrio import _clamp, atualizar_emocoes, escolher, tr
from ..perception import Observation

COMPLAINTS = ("Os preços não param de subir!", "Assim não dá para viver!", "Alguém tem comida para dividir?")


def decidir(persona, obs: Observation, st: dict, regras: tuple[str, ...]) -> Intent:
    t, r, s = persona.traits, st["rng"], obs.status
    comida, dinheiro = s.get("comida", 0.0), s.get("dinheiro", 0.0)
    preco = s.get("preco_aqui") or s.get("preco_comida") or 1.0
    consumo = s.get("consumo_dia", 1.0) or 1.0
    dias_comida = comida / consumo
    levar = round(max(10.0, 7 * consumo), 1)              # a compra da semana, para a casa toda
    hungry = s.get("fome", 0)
    others = [v for v in obs.visible if "imóvel" not in v.description]
    last = obs.last_result or ""
    portao = "portão" in last.lower() and "fechado" in last
    atualizar_emocoes(persona, obs, st)

    # 1) votar no que está em votação aqui
    for p in obs.proposals:
        if not p.get("meu_voto"):
            p_yes = 0.55 + 0.25 * (t["sociabilidade"] - 0.5) - 0.2 * (t["ceticismo"] - 0.5)
            if hungry and ("comida" in p["texto"].lower() or "divid" in p["texto"].lower()):
                p_yes += 0.2
            vote = "sim" if r.random() < p_yes else ("nao" if r.random() < 0.85 else "abstencao")
            return Intent(acao="votar", proposta_id=p["id"], voto=vote, pensamento=f"Voto {vote} na proposta de {p['autor']}.")

    # 1b) emprego, banca, água, celular, política (só onde esses sistemas existem)
    urbano = decidir_urbano(persona, obs, st)
    if urbano is not None and (dias_comida >= 1 or urbano.acao in ("comprar", "abastecer", "procurar_emprego", "definir_preco", "pedir_demissao")):
        return urbano

    # 2) comida acabando (sobreviver vem antes de tudo)
    if dias_comida < 3 and s.get("chao_perto", 0) > 0 and "pegar" in (obs.acoes or ()):
        return Intent(acao="pegar", pensamento="Tem comida no chão, vou pegar.")
    ofertas = [o for o in s.get("ofertas", []) if dinheiro >= o["preco"]] if dias_comida < 3 else []
    if ofertas and r.random() < 0.6:                       # alguém perto está vendendo; aceitar é escolha
        o = min(ofertas, key=lambda o: o["preco"])
        return Intent(acao="comprar", alvo=o["de"], item="comida", quantidade=o["quantidade"], pensamento="Vou comprar de quem está oferecendo.")
    filhos_fome = s.get("filhos_com_fome", 0)
    if dias_comida < 3:
        failed = st.setdefault("mercado_falhou", {})
        if any(k in last for k in ("Acabou", "fechado", "fechada", "está vazia", "Não há caminho", "não tem dinheiro")) and st.get("mercado"):
            failed[st["mercado"]] = obs.tick
        here_failed = obs.inside and failed.get(obs.inside, -999) >= obs.tick - 2
        if obs.market and "aberto" in obs.market and dinheiro >= preco * 0.5 and not here_failed:
            st["mercado"] = obs.inside
            qty = round(min(levar, dinheiro / preco), 1)
            return Intent(acao="comprar", item="comida", quantidade=qty, pensamento="Preciso comprar comida.")
        bairro = [m for m in s.get("bancas_perto", []) if failed.get(m, -999) < obs.tick - 3] \
            if s.get("distrito") == "periferia" else []       # para quem mora fora do centro, a feira do bairro vem antes
        if dinheiro >= preco * 0.5 and obs.markets and (bairro or not portao):
            options = bairro or [m for m in obs.markets if failed.get(m, -999) < obs.tick - 3]
            if options:
                dest = options[(st["spot"] + obs.tick // 3) % len(options)]
                if obs.inside != dest:
                    st["mercado"] = dest
                    if s.get("mesmo_dia"):
                        return Intent(acao="comprar", destino=dest, item="comida", quantidade=levar,
                                      pensamento="Vou comprar comida.")
                    return Intent(acao="ir_para", destino=dest, pensamento="Vou comprar comida.")
        desperate = hungry >= 2 or dias_comida < 0.5 or filhos_fome > 0
        # disposição a tomar à força: traços e situação somam; nada é garantido nem proibido
        tomar = _clamp(0.15 + 0.6 * (1 - t["cautela"]) * t["coragem"] + 0.5 * (0.5 - tr(t, "honestidade"))
                       + 0.3 * (0.5 - tr(t, "empatia")) + 0.15 * min(hungry, 6) / 6
                       + (0.35 * tr(t, "apego_familia") if filhos_fome else 0.0))
        if portao:
            livre = escolher(persona, obs, st)        # no portão fechado, com fome: e agora?
            if livre is not None:
                return livre
            if desperate and t["coragem"] > 0.6 and r.random() < 0.3:
                return Intent(acao="forcar_porta", pensamento="Não aguento mais, vou forçar o portão.")
            if r.random() < 0.5:
                return Intent(acao="gritar", texto="Abram o portão! Precisamos comprar comida!",
                              pensamento="Alguém precisa abrir.")
        # sem dinheiro e com emprego ao alcance, muita gente vai trabalhar para comer hoje
        if (dinheiro < preco and persona.workplace and not portao and s.get("mesmo_dia") and not s.get("preso")
                and hungry < 12 and st.get("trabalho_barrado", 0) == 0 and not s.get("banca")
                and r.random() < 0.45 + 0.4 * t["cautela"]):
            return Intent(acao="trabalhar", item="comida", quantidade=levar,
                          pensamento="Preciso ganhar o dinheiro da comida.")
        if desperate and others and r.random() < 0.45 * tomar:
            return Intent(acao="roubar", alvo=others[0].ref, item="comida", pensamento="Não tenho escolha.")
        if desperate and obs.market and r.random() < 0.4 * tomar:
            return Intent(acao="roubar", item="comida", quantidade=3, pensamento="Vou pegar sem pagar.")
        if desperate and others and r.random() < 0.6:
            return Intent(acao="falar", alvo=others[0].ref, texto="Você pode me dar um pouco de comida? Estou com fome.",
                          pensamento="Preciso pedir ajuda.")

    # 2b) livre-arbítrio: personalidade + situação + emoções (ou seguir a rotina)
    livre = escolher(persona, obs, st)
    if livre is not None:
        return livre

    # 3) meteoro: medo cresce com a proximidade
    anos = s.get("anos_para_impacto")
    if anos is not None:
        medo = 1.0 / (1.0 + anos)          # 10 anos: 0.09; 1 ano: 0.5; 1 mês: 0.92
        workday = (s.get("dia_da_semana", obs.tick) + st["spot"]) % 7 < 5 and persona.workplace
        essencial = persona.job in ("padeiro", "comerciante")     # sem eles os mercados fecham
        disposto = not workday or (medo > (0.9 if essencial else 0.6)) or (t["cautela"] > 0.85 and not essencial)
        prontos = s.get("abrigos_prontos", [])
        if prontos and anos * 365 < 20:                   # a hora chegou: entrar no abrigo e ficar
            dest = obs.inside if obs.inside in prontos else prontos[st["spot"] % len(prontos)]
            if obs.inside != dest:
                return Intent(acao="ir_para", destino=dest, pensamento="Preciso estar no abrigo antes do impacto.")
            if dias_comida >= 1:
                return Intent(acao="esperar", pensamento="Fico aqui no abrigo.")
        abrigo_aqui = [j for j in obs.projects if j.get("tipo") == "abrigo"]
        abrigo_cidade = [j for j in s.get("projetos_cidade", []) if j.get("tipo") == "abrigo"]
        if abrigo_aqui and disposto and r.random() < 0.5 + 0.4 * medo:
            return Intent(acao="projeto", proposta_id=abrigo_aqui[0]["id"], pensamento="Preciso ajudar no abrigo.")
        if abrigo_cidade and disposto and not abrigo_aqui and r.random() < 0.4 + 0.4 * medo:
            j = abrigo_cidade[0]
            return Intent(acao="ir_para", destino=j["lugar"], pensamento=f'Vou ajudar no "{j["nome"]}".')
        if (not abrigo_cidade and not abrigo_aqui and obs.inside == persona.home and anos < 9.8
                and r.random() < 0.02 * (0.2 + t["lideranca"]) * (1 + 3 * medo)):
            return Intent(acao="projeto", texto="Abrigo subterrâneo", pensamento="Precisamos de um abrigo.")
        if r.random() < 0.25 * medo * (1.2 - t["cautela"]):
            return Intent(acao="acao_livre", texto="passo o dia com a minha família em vez de trabalhar",
                          pensamento="Para que trabalhar se o mundo vai acabar?")

    # 4) generosidade
    famintos = [v for v in others if "fome" in v.description]
    p_dar = 0.15 + 0.5 * t["sociabilidade"] + 0.5 * (tr(t, "empatia") - 0.5) - 0.4 * (tr(t, "desprezo_classe") - 0.5) \
        - 0.3 * (tr(t, "egoismo") - 0.5)
    if famintos and dias_comida > (8 if tr(t, "empatia") > 0.4 else 15) and r.random() < p_dar:
        return Intent(acao="dar", alvo=famintos[0].ref, item="comida", quantidade=3.0,
                      pensamento=f"{famintos[0].ref} está passando fome.")

    # 5) inflação percebida: reclamar e estocar
    last_price = st.get("preco_visto")
    st["preco_visto"] = s.get("preco_comida")
    if last_price and s.get("preco_comida", 0) > last_price * 1.08 and r.random() < 0.3 * t["sociabilidade"]:
        return Intent(acao="gritar" if t["coragem"] > 0.6 else "falar", texto=COMPLAINTS[r.randrange(len(COMPLAINTS))],
                      alvo=others[0].ref if others else None, pensamento="Os preços estão absurdos.")
    if obs.market and "aberto" in obs.market and dinheiro > preco * 40 and dias_comida < 30 and t["cautela"] > 0.6:
        return Intent(acao="comprar", item="comida", quantidade=15.0, pensamento="Melhor estocar antes que suba.")

    # 6) regras: líderes propõem quando há gente junto
    if obs.inside and others and r.random() < 0.015 * (0.3 + t["lideranca"]):
        existing = {p["texto"] for p in obs.proposals} | {x["texto"] for x in obs.rules}
        pool = [x for x in regras if x not in existing]
        if pool:
            text = pool[r.randrange(len(pool))]
            proc = "decreto" if t["lideranca"] > 0.85 else ("unanimidade" if t["cautela"] > 0.8 else "maioria")
            return Intent(acao="propor_regra", texto=text, procedimento=proc, pensamento="Precisamos combinar isso.")

    # 7) rotina semanal: 5 dias de trabalho, 1 de compras/visitas, 1 de descanso
    dow = (s.get("dia_da_semana", obs.tick) + st["spot"]) % 7
    work = persona.workplace
    if dow < s.get("dias_trabalho", 5) and work:
        if obs.inside == work or s.get("mesmo_dia"):
            if s.get("mesmo_dia") and dias_comida < 5 and not portao and not s.get("banca"):
                return Intent(acao="trabalhar", item="comida", quantidade=levar, pensamento="Trabalho e, na volta, compras.")
            return Intent(acao="trabalhar", pensamento="Dia de trabalho.")
        return Intent(acao="ir_para", destino=work, pensamento="Indo trabalhar.")
    if dow == 5 and dias_comida < 12 and obs.markets:
        if obs.market and "aberto" in obs.market and dinheiro >= preco:
            return Intent(acao="comprar", item="comida", quantidade=round(min(levar, dinheiro / preco), 1),
                          pensamento="Compras da semana.")
        st["mercado"] = obs.markets[(st["spot"] + obs.tick // 7) % len(obs.markets)]
        if obs.inside != st["mercado"] and not ("portão" in last.lower() and "fechado" in last):
            if s.get("mesmo_dia") and dinheiro >= preco:
                return Intent(acao="comprar", destino=st["mercado"], item="comida", quantidade=levar,
                              pensamento="Compras da semana.")
            return Intent(acao="ir_para", destino=st["mercado"], pensamento="Compras da semana.")
    if others and r.random() < 0.2 * t["sociabilidade"]:
        return Intent(acao="falar", alvo=others[0].ref, texto="Como você está?", pensamento="Conversar um pouco.")
    if obs.inside != persona.home:
        return Intent(acao="ir_para", destino=persona.home, pensamento="Voltando para casa.")
    return Intent(acao="esperar", pensamento="Descansando em casa.")
