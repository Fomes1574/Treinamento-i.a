"""De onde vem cada número da vida urbana. `python -m genesis.referencias` imprime a tabela.

tipo: "dado" = publicado, com fonte; "convencao" = fórmula ou regra usual, sem medida local; "hipotese" = escolha nossa.
Uma hipótese não é um fato: varie o valor (genesis.comparar --mudar ou genesis.lote --varrer) antes de concluir algo.
"""
from __future__ import annotations

SINISA = "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa/RELATORIO_SINISA_ABASTECIMENTO_AGUA_2025.pdf"
TRATA = "https://tratabrasil.org.br/wp-content/uploads/2026/06/Release-Perdas-de-Agua-2026-SINISA-2024-v2.pdf"
ELAST = "https://ageconsearch.umn.edu/record/309192/files/Working%20Paper_MetaStudy_Price%20and%20Income%20Elasticity_Alemken%20Jegnie%2003.pdf?version=1"
POF = "https://agenciadenoticias.ibge.gov.br/agencia-sala-de-imprensa/2013-agencia-de-noticias/releases/25598-pof-2017-2018"
PNAD_NET = "https://agenciadenoticias.ibge.gov.br/pt/agencia-noticias/44031-internet-chega-a-74-9-milhoes-de-domicilios-do-pais-em-2024.html?lang=pt-BR"
CARROS = "https://sbtnews.sbt.com.br/noticia/brasil/domicilios-alugados-chegam-a-23-e-quase-metade-possuem-pelo-menos-um-carro-diz-ibge"
TRANSITO = "https://www.portaldotransito.com.br/noticias/mortes-no-transito-tem-alta-no-brasil-em-2024-e-dados-completos-devem-piorar-cenario/"
OMS_AGUA = "https://www.who.int/publications/i/item/9789240015241"
OMS_HORAS = "https://www.who.int/news/item/17-05-2021-long-working-hours-increasing-deaths-from-heart-disease-and-stroke-who-ilo"
WHR25 = "https://worldhappiness.report/ed/2025/caring-and-sharing-global-analysis-of-happiness-and-kindness/"
BOLSA = "https://www.mixvale.com.br/2026/06/25/governo-federal-detalha-novas-regras-do-bolsa-familia-e-reforca-beneficios-para-familias-em-2026/"
PNAE = "https://www.gov.br/fnde/pt-br/acesso-a-informacao/acoes-e-programas/programas/pnae/media-pnae/NormasGeraisparaatendimentodosestudantesdacreche.pdf"

# item -> (tipo, explicação, fonte)
REFERENCIAS: dict[str, tuple[str, str, str]] = {
    "escolha_profissional": ("hipotese", "regra do projeto: a escolha é da pessoa", ""),
    "vagas_por_local": ("hipotese", "sem limite por padrão", ""),
    "jornada_horas": ("convencao", "jornada comum de 8 horas", ""),
    "dias_trabalho_semana": ("convencao", "semana comum de 5 dias", ""),
    "rotina_no_mesmo_dia": ("convencao", "ir e voltar do trabalho ou do mercado cabe num dia", ""),
    "heranca": ("convencao", "metade ao cônjuge e o resto aos filhos: versão simplificada da lei brasileira", ""),
    "aviso_obito": ("hipotese", "liga a certidão de óbito", ""),
    "protecao_social": ("dado", "benefício: até R$ 218 por pessoa, R$ 600 por família + R$ 150 por criança de até 6 anos; "
                        "merenda: 30% da necessidade do dia (regra da creche parcial; estendida às outras idades por hipótese)",
                        f"{BOLSA} {PNAE}"),
    "comercio_local": ("hipotese", "bancas de moradores", ""),
    "feirantes_iniciais": ("hipotese", "", ""),
    "capital_feirante": ("hipotese", "", ""),
    "margem_local": ("hipotese", "acréscimo de 30%", ""),
    "fornecimento_local_dia": ("hipotese", "varie: é o que mais pesa na periferia fechada", ""),
    "preco_atacado": ("hipotese", "", ""),
    "agua": ("convencao", "balanço: entrada - consumo - perdas", ""),
    "agua_consumo_base": ("dado", "159,92 litros por habitante por dia (2023)", SINISA),
    "agua_perdas": ("dado", "39,53% da água tratada se perde (2024)", TRATA),
    "agua_captacao_dia": ("hipotese", "um pouco acima do que a cidade gasta, contando as perdas", ""),
    "agua_reservatorio_dias": ("hipotese", "", ""),
    "agua_nivel_inicial": ("hipotese", "", ""),
    "agua_tarifa_m3": ("dado", "receita média de R$ 5,38 por mil litros", SINISA),
    "agua_elasticidade": ("dado", "estudos dão perto de -0,5; corrigido o viés de publicação, cerca de um terço menos", ELAST),
    "agua_racionamento": ("hipotese", "sem limite por padrão", ""),
    "comunicacao": ("hipotese", "'radio' é o comportamento antigo do projeto", ""),
    "acesso_internet": ("dado", "89,1% das pessoas de 10 anos ou mais (2024)", PNAD_NET),
    "transporte": ("convencao", "tempo cresce com o trânsito: 0,15 x (uso/capacidade)^4, fórmula BPR", ""),
    "domicilios_com_carro": ("dado", "48,8% dos domicílios (2024)", CARROS),
    "onibus": ("hipotese", "", ""),
    "tarifa_onibus": ("hipotese", "ordem de grandeza de uma passagem urbana", ""),
    "custo_km_carro": ("hipotese", "", ""),
    "preco_carro": ("hipotese", "", ""),
    "km_por_celula": ("hipotese", "tamanho da cidade no mapa", ""),
    "capacidade_vias": ("hipotese", "", ""),
    "mortes_transito_100mil": ("dado", "cerca de 17,5 por 100 mil habitantes (2024); feridos por morte e risco por meio são hipótese", TRANSITO),
    "custo_vida": ("convencao", "conta mínima do dia; o que não é pago vira dívida", ""),
    "moradia_dia": ("dado", "habitação: R$ 466,34 por pessoa por mês em 2017-18 (usamos menos, porque o valor inclui aluguel estimado)", POF),
    "outros_gastos_dia": ("hipotese", "parte dos demais gastos da POF", POF),
    "servicos": ("hipotese", "desgaste e conserto levam meses", ""),
    "custo_servicos_dia": ("hipotese", "", ""),
    "repasse_externo_dia": ("hipotese", "", ""),
    "governo": ("hipotese", "limites do eleito e do ditador", ""),
    "imposto": ("hipotese", "", ""),
    "mandato_dias": ("convencao", "quatro anos", ""),
    "auxilio_dia": ("hipotese", "", ""),
    "preco_maximo": ("hipotese", "tabelar abaixo do custo reduz a oferta", ""),
    "peso_tempo_livre": ("hipotese", "decide sozinho se trabalhar demais piora o índice: varie de 0 a 0,3", ""),
}
# números que não são parâmetros
OUTROS: dict[str, tuple[str, str, str]] = {
    "água abaixo de 50 L/dia adoece mais": ("dado", "faixas de acesso da OMS; o tamanho do efeito é hipótese", OMS_AGUA),
    "55 horas ou mais por semana": ("dado", "+17% de morte por doença do coração; aplicamos à gravidade de toda doença (hipótese)", OMS_HORAS),
    "bem-estar: renda e apoio social": ("dado", "pesos 0,33 e 2,69 comparam países, não pessoas", WHR25),
    "bem-estar: saúde, liberdade, luto, fome, dívida": ("hipotese", "ordem de grandeza", ""),
    "preço da ração na cidade (R$ 7,50)": ("dado", "alimentação: R$ 219,44 por pessoa por mês em 2017-18", POF),
    "decisões do cérebro sem LLM": ("hipotese", "linha de base; não foi medida em pessoas", ""),
}


def tabela() -> str:
    from .cenarios.urbano import PARAMS_URBANO
    linhas = ["| item | valor padrão | tipo | explicação | fonte |", "|---|---|---|---|---|"]
    for k, (tipo, texto, fonte) in {**REFERENCIAS, **OUTROS}.items():
        linhas.append(f"| {k} | {PARAMS_URBANO.get(k, '—')} | {tipo} | {texto or '—'} | {fonte or '—'} |")
    return "\n".join(linhas)


if __name__ == "__main__":
    print(tabela())
