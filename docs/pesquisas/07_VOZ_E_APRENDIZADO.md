# 07 — Interação por voz e treinamento real

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

## Voz

Primeiro validar diálogo textual com origem, alcance, identidade, testemunhas, memória e ações consequentes. A fala do usuário chega ao mundo como comunicação percebida; não injeta diretamente a verdade nem instrui a LLM como sistema. NPC responde com seu conhecimento, personalidade e objetivos; pode interromper, se afastar, rejeitar ou aceitar.

Pipeline local: microfone → ASR → evento de fala → percepção → deliberação → resposta/ação → TTS. Whisper é multilíngue e código/pesos MIT; testar variante pequena CPU ou GPU conforme orçamento. TTS substituível: o antigo Piper foi arquivado em 2025, avaliar alternativas e licenças na fase de implementação, incluindo licenças específicas das vozes. Não ocupar a VRAM reservada à LLM sem medir. Testar latência, compreensão pt-BR, interrupção e persistência das consequências. Não depender de serviços pagos.

Fontes: https://github.com/openai/whisper ; https://github.com/rhasspy/piper

## Aprendizado real

Inferência e memória não treinam os pesos do modelo. Separar laboratório de habilidades das simulações sociais.

LLM define objetivo → política treinada executa habilidade → motor valida resultado. Gymnasium para reset/step, observações, ações, recompensa e término; PettingZoo para multiagente; Stable-Baselines3 para baselines de agente único (PPO, DQN, A2C, SAC conforme espaço de ações); não pressupor que SB3 treine vários agentes diretamente. Evolução, imitação e autojogo são alternativas para ambientes específicos. LoRA/QLoRA só em fase posterior, com dados curados, avaliação reservada e compatibilidade medida.

Primeiro ambiente: navegação simples, baseline aleatório e algoritmo tradicional, política aprendida, sementes de avaliação distintas do treino, curva de recompensa, sucesso, generalização e custo. Checkpoint registra espaço de observação/ação e versão do cenário. Exportar habilidade via adaptador somente se contrato compatível. Não aplicar recompensa global para fabricar cooperação ou violência em toda sociedade. Não treinar LLM do zero neste hardware.

Fontes: https://gymnasium.farama.org/api/vector/ ; https://pettingzoo.farama.org/ ; https://stable-baselines3.readthedocs.io/en/master/guide/rl_tips.html ; [pesquisa local anterior](../../reports/PESQUISA_IA_LOCAL_CUSTO_ZERO.md).

## Revisão de 11/12/2026 — três tipos de habilidade

Na base [1df366f](https://github.com/Fomes1574/Treinamento-i.a/commit/1df366f0089a79c31050948c1fd7d8bb17b5cc16), o motor já separa percepção, decisão e efeito observado. O SQLite registra experimentos e o replay pode reutilizar respostas da LLM. A bancada compara decisões em vinhetas. O checkpoint implementado para o Surto guarda estado da simulação. Faltam o treinador de políticas, os ambientes abaixo e artefatos que guardem parâmetros aprendidos. Revisão de código e fontes, sem novo treino ou medição de hardware.

- **Locomoção.** Danilo Gato descreve um corpo com 17 atuadores e tentativas simultâneas. Para reproduzir o princípio, usar um ambiente físico com massa, articulações, limites, contato e atrito. A política recebe posição, velocidade e orientação e comanda torques. Começar com um bípede já modelado em MuJoCo, treinando sem renderização. Medir distância até a queda, estabilidade e esforço em condições reservadas, comparando com um controlador fixo e a política antes do treino. A malha do Blender pode acompanhar o esqueleto físico para exibição. Um objetivo como chegar ao mercado pode acionar a habilidade, e o motor registra o deslocamento efetivo. O tempo e o paralelismo publicados pelo criador dependem do equipamento. [Relato de Danilo Gato](https://pt.linkedin.com/posts/danilo-gato_eu-dei-um-corpo-pra-uma-ia-e-ensinei-ela-activity-7509420432844849152-UOVj) · [Humanoid do Gymnasium](https://gymnasium.farama.org/environments/mujoco/humanoid/).
- **Texto.** Para ensinar uma forma de decidir, recolher exemplos de observação individual, alternativas aceitáveis e intenção. Guardar consequência física à parte para avaliação. Dividir os dados por cenário e execução antes do ajuste, evitando que turnos vizinhos acabem no teste. Comparar o modelo original com um adaptador LoRA em português, com revisão humana e execução no motor. Uma tentativa coerente que terminou em falha física pode ser uma boa decisão. Fatos pessoais de cada habitante continuam na memória dele. [SFTTrainer e PEFT](https://huggingface.co/docs/trl/en/sft_trainer).
- **Subagente de computador.** Definir um executor separado, com tarefa delegada, observações da interface, ações permitidas e limite de passos. Começar em navegador descartável com uma página local e dados fictícios. Treinar por demonstrações de cliques e entradas de texto e verificar o estado final da aplicação. Avaliar com valores e disposições inéditos, incluindo cancelamento e interrupção para confirmação antes de efeitos externos. O Playwright do Studio pode ajudar a montar o ensaio. Para desktop nativo, será necessário outro adaptador de observação e entrada e um ambiente restaurável. [BrowserGym](https://github.com/ServiceNow/BrowserGym).

O componente compartilhado deve registrar versão do ambiente, observações e ações disponíveis, sementes ou divisão de dados, modelo inicial, artefato aprendido e avaliação reservada. A regra de recompensa pertence à tarefa. Uma recompensa de equilíbrio funciona para caminhar; preferências sociais continuam individuais.

**Decisão sobre a LLM.** Manter Qwen3.5 4B como referência para a deliberação. A [medição histórica](../../PROXIMO_PASSO.md) registrou 194 respostas JSON válidas e 61 ações recusadas pelo motor, incluindo 26 erros de grafia de um local. Medir separadamente formato, compreensão, referências ao mundo e resultado da tarefa. Comparar um candidato compacto de outra família e, se couber com o contexto real, Qwen3.5 9B, conforme a [pesquisa 03](03_LLMS_E_BANCADA.md). Registrar p95, RAM, VRAM e divisão CPU/GPU na máquina de referência. Para caminhar, avaliar a política motora. Para operar uma interface, avaliar a tarefa completa. Nenhum vencedor novo foi medido.
