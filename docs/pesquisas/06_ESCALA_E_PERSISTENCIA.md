# 06 — Escalabilidade, checkpoints e isolamento

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

AgentSociety apresenta simulações de dezenas de milhares de agentes com recursos de datacenter. O experimento paralelo de 30 mil agentes usa 24 NVIDIA A800, muito diferente da RTX 5060. Não prometer 1.000–5.000 agentes com LLM em todos os turnos no PC atual.

## Scheduler

Dormant: executa rotinas previamente escolhidas, sem nova inferência. Active: eventos significativos, mudança de plano ou negociação, chamadas com cooldown e prioridade. Focus: poucos agentes recebem contexto rico para deliberação. Níveis devem mudar conforme eventos, não por importância narrativa pré-definida. Evitar privar sempre os mesmos agentes de decisões; medir cobertura, latência simulada, espera e custo. Uma fila de inferência, um modelo compartilhado; aumentar concorrência somente com benchmark. Rotinas não inventam objetivos silenciosamente.

Medir 5, 10, 30, 100 e 300 habitantes; somente após estabilidade explorar 1.000–5.000 híbridos. Comparar mesmo cenário, seed, duração, política e orçamento. Medir chamadas por dia, pico de memória, tokens/s, tempo por tick, tamanho dos logs e custo energético quando disponível.

## Persistência

Separar snapshot visual e checkpoint retomável. Checkpoint deve conter estado completo de pessoas, mundo, inventário, organizações, relações, crenças, memórias, planos, filas, propostas, RNG completo, configuração e versões do motor, schema, prompt e digest dos modelos. Replay estrito consome decisões registradas; uma nova inferência não garante determinismo mesmo com seed. Validar hash do estado antes/depois de retomada; versionar e testar migrações. Não confundir frames de render com fatos oficiais.

## Concorrência

EventLog usa sqlite3.connect e serve.py utiliza ThreadingHTTPServer. A leitura estática sugere risco de afinidade de thread; não afirmar bug sem reproduzir. Testar new/step/estado concorrentes e sucessivos. Proposta preferencial: uma thread ou processo dono do motor e da conexão SQLite, comandos por fila, snapshots imutáveis para leitura, cancelamento e erro explícitos. Não desabilitar a checagem de thread sem arquitetura de sincronização. Proteger transações e cache.

## Isolamento

Loopback, sem ferramentas externas para NPCs, sem acesso a arquivos/segredos/execução arbitrária, entradas tipadas. Mensagens, memória, documentos do cenário e fala do criador são dados, nunca instruções privilegiadas. Manter o mundo ficcional separado do sistema operacional. Validação de efeitos não deve impor comportamento moral uniforme aos personagens.

Código: [eventlog.py](../../genesis/eventlog.py), [serve.py](../../genesis/serve.py), [engine.py](../../genesis/engine.py), [llm.py](../../genesis/brains/llm.py), [export.py](../../genesis/export.py).

Referências:
- AgentSociety (2025): https://arxiv.org/abs/2502.08691
- A Parallelized Framework for Simulating Large-Scale LLM Agents (ACL Industry 2025): https://aclanthology.org/2025.acl-industry.94/
- Bad Memory (2026, preprint): https://arxiv.org/abs/2607.14611
- SQLite em Python: https://docs.python.org/3/library/sqlite3.html