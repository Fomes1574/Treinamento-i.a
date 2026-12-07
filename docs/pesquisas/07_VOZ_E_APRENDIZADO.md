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