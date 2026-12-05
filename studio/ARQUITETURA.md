# Genesis Studio — arquitetura e passagem de bastão

## Decisão

A interface e a lógica modular do primeiro protótipo foram aprovadas pelo usuário, com pedido de melhora visual. V0.2 preserva o fluxo e o torna um protótipo local mais próximo de um simulador. Não mesclar ou reescrever automaticamente o código do Claude. Main contém a pesquisa, hardware e esta interface; branch Claude contém o motor Python.

## Camadas

- **Studio**: navegação, configurações, viewport, fichas, eventos e métricas. Não modifica diretamente entidades.
- **Orquestrador** (a implementar): start/pause/resume/step/stop, fila de jobs, cancelamento e limites; execução Python fora da thread visual.
- **Cognição**: MockBrain e LLMBrain existentes; preservar observação limitada, intenção tipada e fallback explícito. Modelo único compartilhado.
- **Motor autoritativo**: fatos, tempo, colisões, eventos, percepção, validação e execução; partir de genesis_zumbi.
- **Cenários**: plugins com configuração validada, capacidades e métricas; começar pelo zumbi. Banco da Vida, sociedade, fantasia, interação e competição são planejados.
- **Learning**: ambientes Gymnasium/PettingZoo e políticas treinadas, separados da inferência social. Checkpoints com versão de ambiente, seed e avaliação. Importar habilidade somente quando contrato de ações for compatível.
- **Storage/Evaluation**: SQLite, histórico append-only, métricas, snapshots e replay. Evitar logs sensíveis.
- **Arte**: Blender para modelos e render; Godot ou viewport local para visualização. Assets não são fatos do mundo.

## Contratos de integração propostos (não implementados)

```text
ScenarioSpec -> Orchestrator -> Engine.step()
Observation -> Brain.decide() -> Intent -> Engine.validate/apply()
Engine -> Snapshot + EventBatch -> Studio
TrainingEnv.reset()/step(action) -> observation, reward, terminated, truncated
PolicyCheckpoint -> SkillAdapter -> Intent/Action
```

Snapshot versionado: run_id, tick, scenario_id, map bounds e tiles, agentes (id, posição, estado observável, aparência), edifícios (id, geometria, portas), indicadores. O modo observador pode ter informação global; jamais repassá-la ao prompt dos habitantes. Eventos: id crescente, run_id, tick, tipo, ator, alvos, efeito e testemunhas; decisões privadas com controle de acesso. A interface deve mostrar resultados somente quando provenientes de eventos/snapshots reais.

A comunicação local pode ser IPC ou HTTP exclusivamente loopback. Validar schemas nos limites. Não executar comandos arbitrários recebidos de agentes, não abrir rede pública, não transmitir chaves.

## Prioridades

1. Auditar o motor existente, resolver colisão de run_id e problemas de cache/replay, falsos sucessos de transporte, saliência excessiva e registro incompleto de movimentos.
2. Preservar e executar os testes existentes. Testar contrato de snapshot e eventos.
3. Conectar o observatório ao motor mock sem alterar regras do cenário. Implementar pausa/step/stop e seleção pelo id real.
4. Validar Ollama com um modelo 4B quantizado, um pedido concorrente, 5–10 agentes e logs de latência/memória; seguir perfil 8GB VRAM/16GB RAM.
5. Separar treino real da execução social; começar por um ambiente de navegação simples e avaliação independente.
6. Expandir memória, necessidades, recursos, economia, instituições e voz. Não prometer resultados emergentes antes dos testes.

## Critérios de interface

- Estados conectando, em execução, pausado, concluído e erro explícitos.
- Controle de velocidade não pode alterar a causalidade do motor.
- Sem métricas inventadas e sem transformar animação em prova de inteligência.
- Ações do criador registradas com origem, testemunhas e consequências.
- Qualidade visual ajustável para respeitar o orçamento da GPU.
- Estado de demonstração separado do estado real.
- Logs exportáveis, seeds, identificação do modelo e versão de cenário.
- Pesquisas sempre na main em Markdown; alterações de código registradas com commits claros.

## Estado de validação

O frontend é estático, sem dependências externas; o script Blender é fornecido para execução local e ainda não foi renderizado neste ambiente. A ligação ao motor e o treino real não fazem parte da v0.2.