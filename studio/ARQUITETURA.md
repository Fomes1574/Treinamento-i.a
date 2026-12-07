# Genesis Studio — arquitetura e passagem de bastão

## Decisão

A interface e a lógica modular do primeiro protótipo foram aprovadas pelo usuário. Na v0.3 o motor, a interface, a arte e a pesquisa estão todos na `main` (veja `docs/GUIA_COLABORACAO_GPT.md`). O Observatório consome o contrato `genesis-replay` v2 (`genesis/export.py`) e o servidor local `genesis/serve.py`.

## Camadas

- **Studio**: navegação, configurações, viewport, fichas, eventos e métricas. Não modifica diretamente entidades.
- **Orquestrador** (a implementar): start/pause/resume/step/stop, fila de jobs, cancelamento e limites; execução Python fora da thread visual.
- **Cognição**: MockBrain e LLMBrain existentes; preservar observação limitada, intenção tipada e fallback explícito. Modelo único compartilhado.
- **Motor autoritativo**: fatos, tempo, colisões, eventos, percepção, validação e execução; partir de genesis.
- **Cenários**: plugins com configuração validada, capacidades e métricas. Prontos: surto, sociedade, escassez, meteoro, inflação, muro e cenários em JSON. Banco da Vida, fantasia, interação e competição são planejados.
- **Learning**: ambientes Gymnasium/PettingZoo e políticas treinadas, separados da inferência social. Checkpoints com versão de ambiente, seed e avaliação. Importar habilidade somente quando contrato de ações for compatível.
- **Storage/Evaluation**: SQLite, histórico append-only, métricas, snapshots e replay. Evitar logs sensíveis.
- **Arte**: Blender para modelos e render; Godot ou viewport local para visualização. Assets não são fatos do mundo.

## Contratos de integração

Implementados: `Engine -> frame/eventos -> Studio` (genesis-replay v2, `export.py`), orquestrador HTTP loopback mínimo (`serve.py`: nova, passo, estado) e `Observation -> Brain.decide() -> Intent -> apply()`. Os demais ainda são propostas.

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

1. ~~Auditar o motor: run_id, cache/replay, transporte, saliência, movimentos~~ (feito).
2. ~~Testes de contrato de snapshot e eventos~~ (feito; também estresse e visual).
3. ~~Conectar o Observatório ao motor mock, com pausa/passo e seleção pelo id real~~ (feito; também modo ao vivo).
4. ~~Validar Ollama com um modelo 4B quantizado~~ (feito: qwen3.5:4b, 12 agentes, 100% de JSON válido, 1,8 s por chamada). Próximo: gravar replays de execuções com LLM e mostrar pensamentos, reflexões e ações livres no Observatório.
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

v0.3 (5/12/2026): o frontend continua estático e sem dependências externas. `blender/cidade_motor.py` foi renderizado com Blender 5.3 (Cycles) e a calibração foi conferida sobre as portas. O Observatório está ligado ao motor por replays e pelo modo ao vivo. Havia 49 testes passando (pytest), incluindo 44 verificações visuais no Chromium. O motor com 300 habitantes leva cerca de 0,12 s por turno no mock.

Atualização de 6/12/2026: 125 testes. O contrato v2 cobre qualquer cenário (indicadores, muros, portões, campos por pessoa); os traços novos da psique entram em `pessoas[].tracos` sem quebrar a interface. O LLM real já rodou no PC do usuário (veja `PROXIMO_PASSO.md`). Ainda falta o treino real. Arquitetura geral: `docs/ARQUITETURA.md`.