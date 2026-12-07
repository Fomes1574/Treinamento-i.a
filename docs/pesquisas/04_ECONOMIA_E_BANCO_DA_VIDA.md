# 04 — Economia emergente e Banco da Vida

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

O motor já contém dinheiro, comida, salários, comércio, fome, estoque e desigualdade. Em Sociedade.inicio_turno, o índice inflacionário cresce conforme parâmetro anual; preço responde à escassez, reserva e índice. É válido para cenários exógenos controlados, mas não uma economia plenamente emergente. Preservar ambos os modos explicitamente.

Código: [sociedade.py](../../genesis/cenarios/sociedade.py).

## Ordem

1. Ledger contábil de partidas dobradas para dinheiro, patrimônio, obrigações; inventário com entradas/saídas explícitas.
2. Propriedade, empresas e produção: insumos, capacidade, trabalho, estoques, custos e bens.
3. Mercado descentralizado: ofertas, procura, preços definidos pelos participantes, negociação e transações efetivas.
4. Contratos, salários, dívidas, inadimplência, crédito, bancos e reservas.
5. Herança, falência, redistribuição e instituições.

Usar unidades precisas (inteiros de menor unidade ou Decimal), transações atômicas, origem/destino e identificador. Separar moeda criada/destruída, transferências e produção/consumo real. Índice de preços calculado sobre cesta e preços de transações, com metodologia explícita, sem confundir preço de um bem com inflação geral. Se não há transações suficientes, indicar dados insuficientes.

## Banco da Vida

É um cenário, não uma nova física universal. Definir unidades de longevidade, limites, efeito sobre idade/vida remanescente, regras de transferência, possibilidade de herança, contratos, criação/destruição e consentimento. Distinguir saldo de longevidade do tempo biológico já vivido. Uma transferência efetiva altera saldos e expectativa de vida; nenhuma frase gera saldo. Instituição bancária pode nascer, falir, ser abandonada ou reconstruída por agentes conforme recursos, propriedade, decisões e regras; não programar uma revolta para ocorrer.

Testar conservação de moeda e anos de vida quando o cenário exigir, atomicidade, saldos, vencimentos, insolvência, patrimônio de mortos, preço emergente e diferenças entre intervenção exógena e dinâmica interna. Cenário inicial pequeno antes de décadas ou centenas de agentes.

## Referências

- Axtell e Farmer, Agent-Based Modeling in Economics and Finance (JEL, 2025): https://doi.org/10.1257/jel.20221319
- Alexandre et al., The Financial Network Channel of Monetary Policy Transmission (2022): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4039894
- ABIDES-Economist (2024), referência adicional de mercado e agentes aprendizes: https://arxiv.org/abs/2402.09563

Modelos econômicos de agentes são inspiração, não garantia de realismo macroeconômico nem previsão financeira.