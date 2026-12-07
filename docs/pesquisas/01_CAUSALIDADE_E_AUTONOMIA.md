# 01 — Causalidade, autonomia e ações compostas

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

## Diagnóstico

O motor atual já é a autoridade sobre fatos: percepção, decisão, apply, efeito, log e memória. Preservar essa separação. O árbitro traduz linguagem em ações; não deve decidir o sucesso nem alterar a motivação. O fluxo de ação livre em Sociedade._a_acao_livre pode retornar sucesso externo mesmo sem efeito físico; testemunhas podem receber a descrição da intenção antes da resolução. ArbitroRegras usa palavras-chave, vulneráveis a negação, hipótese, citação e ironia. A seleção automática de alvo único próximo pode atribuir uma intenção inexistente. São achados de leitura estática; testar antes de modificar.

Código: [engine.py](../../genesis/engine.py), [arbitro.py](../../genesis/arbitro.py), [sociedade.py](../../genesis/cenarios/sociedade.py), [llm.py](../../genesis/brains/llm.py).

## Proposta

Percepção → deliberação → objetivo → plano → intenção → tentativa → resolução → efeito → experiência → memória.

Separar eventos versionados intent_declared, action_attempted e effect_resolved. Um ato proposto não é fato consumado; uma tentativa pode falhar; um ato social (fala, promessa, ameaça) tem efeito próprio, mas não implica mutação física. Campos: run_id, tick, actor, intent_id, action_id, observation_version, operação tipada, alvo explícito, precondições, resultado, mudanças reais, motivo de falha, testemunhas. Eventos correlacionáveis e imutáveis. Rejeitar efeito inválido sem apagar a intenção; oferecer feedback para replanejamento. Não adivinhar alvo nem transformar pensamentos, negações ou citações em ações físicas.

Transformar o árbitro em compilador semântico para primitivas tipadas, não classificador de verbos. Exemplo abstrato: transfer(actor, target, resource, quantity, consent), com validação de alcance, posse, saldo e condições pelo motor. Operações não suportadas devem ser explicitamente identificadas; podem permanecer como proposta social, nunca como fato material. Não gerar ou executar código arbitrário a partir de agentes.

Abertura composicional: deslocar, observar, comunicar, transferir recursos, negociar, recrutar, organizar, propor contratos, trabalhar em projeto, construir, alterar regras de uma organização, resolver conflitos. Uma cooperativa não necessita de roteiro próprio: pode resultar de recrutamento + organização + regras + patrimônio + atividade. Novas capacidades entram pelo catálogo versionado de cada cenário.

Planos persistentes pertencem ao habitante: objetivo, passos, condições de interrupção, validade e progresso. Rotina executa plano previamente escolhido; fallback técnico deve ficar explícito e não impor novas motivações. Agentes podem abandonar planos, mentir, discordar, cooperar ou agir contra seus interesses; não forçar um resultado dramático. Regras físicas permanecem independentes da moral ou das instituições.

## Testes propostos

- Negação, fala citada, hipótese, blefe, alvo ausente/ambíguo: nenhuma mutação indevida.
- Ação possível, impossível, tentativa mal sucedida e ato social: eventos e estados distintos.
- Falhas de LLM, JSON inválido e interrupção de plano: sem substituição silenciosa de objetivos.
- Conservação de recursos e validação de precondições após ações concorrentes.
- Personagens podem emitir mensagens manipuladoras como conteúdo ficcional; elas nunca adquirem privilégio de sistema, acesso ao host ou ferramentas externas.

## Referências

- Park et al., Generative Agents (2023): experiências, recuperação, reflexão e planejamento. https://arxiv.org/abs/2304.03442
- Google DeepMind, Concordia (2023): ações abertas aterradas no ambiente por Game Master. https://deepmind.google/research/publications/64717/ e https://github.com/google-deepmind/concordia
- AgentDojo (2024/2025): avaliação de riscos de instruções em dados externos. https://openreview.net/forum?id=m1YYAQjO3w
- Bad Memory (preprint, 2026): riscos de conteúdo não confiável em memória persistente. https://arxiv.org/abs/2607.14611

A evidência inspira a arquitetura, não comprova que os mesmos resultados aparecerão no Genesis.