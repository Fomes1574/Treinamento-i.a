# 08 — Roadmap priorizado e critérios de aceitação

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

**Próximo passo recomendado: Fase 1, contrato causal e autonomia verificável.** Não trocar LLM, redesenhar Studio ou criar novos cenários antes de estabilizar o significado das ações. O motor do Claude, seus testes, o visual e os contratos existentes são base a preservar. A tarefa atual é planejamento; implementação só após autorização do proprietário.

| Fase | Entrega | Critério de saída proposto |
|---|---|---|
| 0 | Revisar HEAD, guia, testes; registrar baseline | Reproduzir testes existentes ou documentar falhas; baseline imutável |
| 1 | Intenção → tentativa → efeito, alvos, ações compostas, planos | Nenhuma mutação indevida nos casos negativos; cada efeito ligado a evento e causa; fallback explícito |
| 2 | Crenças, memória e psicologia | Zero vazamento nos testes; eventos rastreáveis; recuperação e evolução avaliadas |
| 3 | Bancada V2 e LLM local | Comparação cega e pareada; schema, grounding, consistência, pt-BR, latência e memória; vencedor somente com evidência |
| 4 | Ledger, mercados, empresas, crédito | Invariantes contábeis, transações e preços verificáveis |
| 5 | Instituições, gerações, Banco da Vida | Organizações persistentes, autoridade separada de física, balanço de longevidade |
| 6 | Escala e checkpoint | Retomada/replay validado; perfil de recursos; escala progressiva |
| 7 | Voz | Interação percebida e consequências registradas |
| 8 | Treinamento RL/evolução | Habilidade medida fora do treino, checkpoint compatível |

Correções de integridade, concorrência SQLite, cache e checkpoints mínimos iniciam cedo (Fase 0/1); otimização de escala fica para Fase 6.

## Fase 1: tarefa concreta para o Claude

1. Ler [guia de colaboração](../GUIA_COLABORACAO_GPT.md), [arquitetura vigente](../ARQUITETURA.md), [causalidade](01_CAUSALIDADE_E_AUTONOMIA.md) e revisar mudanças após o commit-base.
2. Executar suíte atual e registrar resultado. O projeto relatava 125 testes no commit-base; não tratar esse número como validação independente.
3. Escrever regressões para negação/citação/hipótese, alvo ausente ou ambíguo, tentativa inviável, efeito rejeitado e fallback de LLM. Confirmar problemas antes de corrigir.
4. Projetar contrato tipado versionado e migração compatível: intent_declared, action_attempted, effect_resolved. Não duplicar eventos históricos de forma que métricas existentes contem uma ação duas vezes.
5. Ajustar árbitro para interpretação semântica, sem mutações diretas nem alvos inventados; mecanismo de resolução autoritativa. Se interpretação não estiver segura, manter intenção não resolvida ou solicitar replanejamento.
6. Persistir objetivos e planos escolhidos pelo agente; rotina executa plano e registra interrupções. Falhas de serviço não introduzem motivação nova.
7. Testar concorrência do servidor e conexão SQLite. Se reproduzido, propor correção com dono único de motor/banco.
8. Testar cenário mock e um microexperimento local de LLM com poucas pessoas; não mudar outras regras no meio da comparação. Preservar interface visual, manter adaptador de eventos compatível e atualizar documentação de contratos.

## Gates de qualidade

- 100% das mudanças materiais rastreáveis e validadas nos testes.
- Zero conversão de negação, citação ou hipótese em ação física indevida no conjunto de regressão.
- Zero alvo inferido sem referência suficiente no conjunto de regressão.
- Zero conhecimento oculto indevido nos testes; memória recebe resultado e evidência, não desejo apresentado como fato.
- Fallback, erro e rejeição explícitos; sem métricas de sucesso inventadas.
- Nenhuma regressão conhecida nos testes existentes; se houver falhas prévias, documentar e comparar.
- Compatibilidade com Studio e replays existentes ou migração explicitamente aprovada.
- Logs de desempenho local e resultados medidos separados de estimativas.

## Divisão sugerida

Claude: implementação incremental e testes. ChatGPT: revisão de contratos, literatura, avaliação independente e desenho de experimentos. Proprietário: aprovação de fase e benchmarks locais. Não iniciar fase seguinte só porque a anterior produziu uma história interessante.

## Questões abertas

Política de interrupção de planos; versão e granularidade do contrato de eventos; compartilhamento de tempo em cenários de dias inteiros; tratamento de ações compostas concorrentes; critérios de evolução de traços; forma do mercado e autoridade; física da longevidade. Decidir por experimentos pequenos e invariantes, não por promessa de realismo.

[Central](../README.md) | [Índice de pesquisas](README.md).