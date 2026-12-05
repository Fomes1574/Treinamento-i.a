# Pesquisa aprofundada: IA local e treinamento sem custos de API

**Genesis — Laboratório de Universos | 05/12/2026**

Base revisada: [commit do Claude 50cc398](https://github.com/Fomes1574/Treinamento-i.a/commit/50cc39816dc9ba736ab4751c0ee19038087db11a), branch `ccr-79d9a420-n1tpqo`. Consolidação da pesquisa aprofundada, com fontes primárias e recomendações de engenharia. Nenhum benchmark de GPU ou LLM real foi executado nesta pesquisa.

## 1. O que preservar

A prova de conceito do zumbi já separa motor autoritativo, percepção parcial, memória, cérebro intercambiável e ações validadas. O motor resolve fatos; o modelo só propõe intenções JSON. SQLite mantém histórico append-only, métricas, sementes e cache. Os experimentos documentados abrangem dez sementes pareadas em duas condições de aparência do atacante, com 30 habitantes e 432 ticks. Foram feitos com mock, não com um modelo real. O adaptador LLM foi testado com cliente falso; os 16 testes são resultados relatados pelo Claude, não reproduzidos nesta pesquisa.

Preservar `engine.py`, `world.py`, `perception.py`, `Intent`, `EventLog`, `experimento.py`, métricas e testes. O adaptador existente já envia JSON Schema ao Ollama. Não recomeçar o projeto nem transformar o cenário zumbi na arquitetura definitiva.

Fontes: [motor](https://github.com/Fomes1574/Treinamento-i.a/blob/50cc39816dc9ba736ab4751c0ee19038087db11a/genesis_zumbi/engine.py), [cérebro](https://github.com/Fomes1574/Treinamento-i.a/blob/50cc39816dc9ba736ab4751c0ee19038087db11a/genesis_zumbi/brains/llm.py), [próximo passo](https://github.com/Fomes1574/Treinamento-i.a/blob/50cc39816dc9ba736ab4751c0ee19038087db11a/PROXIMO_PASSO.md).

## 2. Hardware e restrições

Perfil informado anteriormente: Ryzen 5 5600G (6 núcleos/12 threads), placa B550 AM4, RTX 5060 8 GB GDDR7, RAM DDR4 16 GB (2x8 GB, 3000 MHz), SSD SATA 1 TB, fonte 700 W. O relatório aprofundado não conseguiu confirmar independentemente as especificações; tratar como configuração de referência até verificar a máquina, sobretudo RAM disponível, driver e sistema operacional. Não presumir que upgrade já ocorreu.

Windows / PowerShell:

```powershell
nvidia-smi
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,Manufacturer
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture,TotalVisibleMemorySize
Get-PhysicalDisk | Select-Object FriendlyName,MediaType,Size
Get-PSDrive -PSProvider FileSystem
```

Linux: `nvidia-smi`, `lscpu`, `free -h`, `lsblk`, `uname -a`.

VRAM inclui pesos, cache KV e buffers. O tamanho do arquivo não garante caber integralmente na GPU. Começar com contexto 4096, uma requisição concorrente, um modelo carregado e resposta curta. Monitorar VRAM, RAM, temperatura e eventual offload CPU; SSD SATA influencia carregamento e paginação. Evitar paginação como estratégia permanente. Não comprar hardware para o primeiro teste.

Todos os agentes compartilham os mesmos pesos do modelo; as diferenças estão em persona, estado e memórias. Não carregar uma instância por personagem.

## 3. Modelos candidatos

| Modelo / tag Ollama | Tamanho aproximado de pacote quantizado | Papel |
|---|---|---|
| qwen3.5:4b | 3,3 GB de pesos; pacote multimodal pode chegar a ~4 GB | Primeiro teste recomendado |
| qwen3:8b | 5,2 GB | Referência sugerida pelo Claude |
| qwen3.5:9b | 6,6 GB | Comparação de qualidade, apertado em 8 GB |
| ministral-3:3b | ~3 GB | Alternativa leve para escala |
| gemma4:e4b | ~6,6–9,5 GB conforme variante | Alternativa independente, possível offload |
| qwen3.5:2b | conferir tag/quantização | Fallback em máquina limitada |

Tamanhos são de catálogo, não consumo medido em execução. Priorizar Q4_K_M quando disponível; testar Q5 apenas se houver folga. Qwen3.5 4B/9B, Qwen3 8B e Gemma 4 E4B possuem model cards Apache 2.0; conferir licença do artefato exato e de outros modelos antes de redistribuir. Modelos multilíngues e suporte a saídas estruturadas não garantem comportamento social convincente em português.

Perfis condicionais: sem GPU dedicada/8 GB RAM, 0.8–1.7B para validar pipeline; 16 GB RAM com pouca VRAM, 2–4B Q4; 6 GB VRAM, 4B Q4; 8 GB VRAM, 4B e comparação 8–9B com contexto curto; 12–16 GB VRAM, 9B/Gemma E4B; 24 GB+, investigar 12–27B. Nenhum perfil é garantia de performance.

Fontes: [Qwen3.5 4B](https://huggingface.co/Qwen/Qwen3.5-4B), [Ollama 4B](https://ollama.com/library/qwen3.5:4b), [Qwen3.5 9B](https://huggingface.co/Qwen/Qwen3.5-9B), [Ollama 9B](https://ollama.com/library/qwen3.5:9b), [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B), [Ollama 8B](https://ollama.com/library/qwen3:8b), [Ministral](https://ollama.com/library/ministral-3:3b), [Gemma](https://deepmind.google/models/gemma/gemma-4/), [Ollama Gemma](https://ollama.com/library/gemma4).

## 4. Runtime local e integração

Ollama é a primeira escolha porque já está integrado e aceita JSON Schema. llama.cpp é alternativa para controle fino de CUDA, offload, contexto, batching e servidor local compatível com OpenAI. LM Studio é outra opção de servidor local, sujeito aos seus termos. Não habilitar backends de nuvem automaticamente. Sem chave de API, sem créditos temporários. Limitar conexões a loopback no modo local.

```powershell
ollama pull qwen3.5:4b
ollama list
ollama ps
```

Configuração inicial proposta para o adaptador: `num_ctx=4096`, temperatura 0.3, resposta curta (testar num_predict=256–512), desabilitar thinking quando o modelo e runtime suportarem, uma chamada por vez. Usar o schema existente. Registrar versão, digest do modelo, quantização e parâmetros. Não supor que o código atual já aceite todos esses parâmetros como flags: implementar e testar antes.

[Structured Outputs](https://ollama.com/blog/structured-outputs), [API Ollama](https://github.com/ollama/ollama/blob/main/docs/api.md), [llama.cpp](https://github.com/ggml-org/llama.cpp), [compilação e CUDA](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md).

## 5. Métodos de IA e treinamento

| Método | Uso | Viabilidade de referência |
|---|---|---|
| Inferência de LLM | Decisões, diálogo, propostas, planos | Alta para modelo quantizado pequeno |
| Memória/RAG | Recuperar experiências sem alterar pesos | Alta |
| Aprendizado online estatístico | Confiança, hábitos, valor esperado, reputação | Alta |
| Q-learning / DQN | Ações discretas e navegação simples | Alta em ambientes pequenos |
| PPO / A2C | Políticas de decisão e controle | Alta a média conforme ambiente |
| SAC / TD3 | Controle contínuo | Depende da física e duração |
| Evolução / neuroevolução | Populações de políticas pequenas, mutação e seleção | Alta em problemas pequenos |
| Imitação | Aprender com demonstrações registradas | Alta a média |
| Autojogo multiagente | Estratégia e competição | Depende de ambiente, adversários e avaliação |
| LoRA / QLoRA 1–4B | Adaptar linguagem e decisão com datasets curados | Experimental, testar VRAM |
| QLoRA 8–9B | Especialização de modelo maior | Apertado, não prioridade |
| Treinar LLM do zero / RLHF completo | Alteração ampla de pesos | Impraticável para este perfil |

Inferência e memória não são treinamento dos pesos. RAG pode usar busca textual SQLite primeiro e embeddings locais depois. Aprendizado individual deve ser distinguido de personalidade fixa. Um LLM escolhe objetivos; uma política treinada pode executar habilidades; o motor determina consequências. Não utilizar recompensas ocultas para forçar finais sociais dramáticos.

Gymnasium: reset/step, observações, ações, recompensa, terminado/truncado. PettingZoo: agentes múltiplos, APIs AEC/parallel. Stable-Baselines3: PPO/DQN e outras políticas de agente único; não presumir suporte multiagente direto. Para autojogo, wrappers ou treinador multiagente explicitamente validado. PEFT/TRL/bitsandbytes para adaptação posterior; Windows, PyTorch/CUDA e compatibilidade Blackwell precisam de teste separado. Não misturar inferência e treino pesado concorrentes por padrão.

Fontes: [Gymnasium](https://gymnasium.farama.org/api/env/), [ambientes próprios](https://gymnasium.farama.org/tutorials/gymnasium_basics/environment_creation/), [PettingZoo](https://pettingzoo.farama.org/), [SB3](https://stable-baselines3.readthedocs.io/en/master/guide/rl_tips.html), [PEFT LoRA](https://huggingface.co/docs/peft/en/package_reference/lora), [TRL SFT](https://huggingface.co/docs/trl/sft_trainer), [bitsandbytes 4-bit](https://github.com/bitsandbytes-foundation/bitsandbytes/blob/main/docs/source/reference/nn/linear4bit.mdx).

## 6. Arquitetura técnica reutilizável (recomendação, não implementação aprovada)

Extrair gradualmente, sem quebrar a prova de conceito:
- core: tempo, entidades, mundo, ações validadas, percepção, memória, RNG e eventos.
- cognition: regras, LLM, rotina, planejamento, política aprendida.
- scenarios: zumbi, sociedade, Banco da Vida, fantasia, sobrevivência, competição; cada plugin declara regras, capacidades e métricas.
- learning: ambientes Gym/PettingZoo, recompensas, imitação, datasets, evolução e checkpoints.
- evaluation: benchmarks, vazamento, replays, comparação entre sementes.
- visualization: consumidor de snapshots e eventos, nunca autoridade sobre o mundo.

Contrato social: Observation -> Brain -> Intent -> Validator -> Effects.
Contrato treino: Observation -> Policy -> Action -> World -> Reward.

Exemplo Banco da Vida: modelo propõe vender anos para pagar dívida; economia valida saldo, regras, contraparte e moeda; transação efetiva altera patrimônio e expectativa de vida; testemunhas tomam conhecimento conforme suas percepções. Protestos, leis e reconstrução de bancos decorrem de ações concretas. Não narrar inflação ou morte sem mutação validada. Economia, família e instituições não estão implementadas integralmente.

## 7. Escala e custo

Três camadas: reflexos por tick (regras ou política pequena), deliberação LLM por evento relevante, reflexão profunda rara. 30 x 432 = 12.960 decisões possíveis por execução, não necessariamente chamadas. Com 5 agentes testar frequência elevada; 10 usar frequência atual; 30 testar 8–20 ticks e cooldown por evento; 100+ só depois de medir. Contexto alvo 1–4k tokens por decisão. O motor atual precisa ampliar o cadastro de nomes antes de passar de 50 habitantes.

Estimativa: tempo total de inferência ~ número de chamadas x latência média, mais motor e I/O. Exemplo hipotético: 1.000 chamadas de 2 s = ~33 min, sem overhead. Não é resultado de hardware. Registrar p50/p95, tokens/s, pico de VRAM/RAM, chamadas por agente/dia, custo energético se medido. Software/API zero não significa eletricidade, armazenamento e tempo zero.

## 8. Correções técnicas prioritárias

1. `run_id`: ID único por execução; replay deve indicar execução original explicitamente. Atualmente repetir banco e configuração pode violar chave primária.
2. Separar transporte, parsing e validação; falha de rede não é JSON válido do modelo. Não cachear falhas como respostas boas. Registrar fallback de forma explícita.
3. Cache com versão do motor/schema/prompt, digest do modelo, quantização, parâmetros, seed e observação. Replay estrito deve falhar se faltar resposta; preservar resultados inválidos para reprodução.
4. Logar cada movimento de atacantes, alterações de portas e demais efeitos necessários ao replay. Snapshots consistentes e estado/geradores aleatórios para retomar.
5. Saliência atual pode disparar em todos os ticks com descrições persistentes. Deduplicar acontecimentos, cooldown, orçamento por agente, prioridade, fila e tempo limite; evitar que rotina mock substitua objetivos válidos silenciosamente.
6. Validar alvos sem correspondência ambígua; não aceitar acesso a fatos ocultos. Diferenciar fala espontânea sobre zumbi de vazamento indevido do motor.
7. Separar métricas de palavras-chave de evidência real. `t_first_label` hoje inclui termos além de zumbi. Controlar viés do mock que pesa fenótipos por código.
8. Leis precisam de autoridade, elegibilidade, quórum e mecanismos de cumprimento por agentes, não apenas texto; não alterar essas regras no meio de um benchmark comparativo.
9. Validação de limites de população e configuração, pausas e erros visíveis. Nenhum agente ganha acesso a rede, arquivos, execução arbitrária ou credenciais.

## 9. Protocolo reproduzível

Até a integração da branch, rodar a base existente nela (sem modificar main):
```powershell
git clone https://github.com/Fomes1574/Treinamento-i.a.git
cd Treinamento-i.a
git switch ccr-79d9a420-n1tpqo
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pydantic pytest
.\.venv\Scripts\python.exe -m pytest -q
ollama pull qwen3.5:4b
.\.venv\Scripts\python.exe -m genesis_zumbi.run --brain ollama:qwen3.5:4b --humans 5 --ticks 36 --seed 1000 --db saida/q35_smoke.sqlite --report resultados/q35_smoke.md
```

Usar um arquivo SQLite novo por execução enquanto run_id não for corrigido. Depois testar 10 humanos/144 ticks/seed 1000 com as condições `zombie_visible` e `control_no_symptoms`, bancos separados. Comparar mock, 4B, 9B e Ministral nas mesmas condições e sementes, começando por poucas execuções antes das dez sementes pareadas. Preservar mapa e mecânica de infecção durante a comparação.

Métricas: transporte, JSON válido, schema válido, ação aceita/rejeitada, alvos inventados, conhecimento oculto, tempo para perceber/acreditar/avisar/proteger, variedade de propostas, votos divergentes, sobrevivência, latência, tokens, VRAM/RAM, digest e replay. Analisar cenários sem eventos dramáticos também. Reportar denominadores e falhas; distinguir inferência real de cache e mock.

Critérios: >=95% de respostas estruturadas válidas sobre chamadas reais saudáveis (publicar também taxa sobre todas as tentativas); 100% de mutações validadas; zero vazamentos de estado oculto do motor nos testes; nenhum falso sucesso de transporte; replay coerente; avaliação de habilidades treinadas com sementes reservadas, baseline aleatório e política inicial.

## 10. Conclusão

Começar com Qwen3.5 4B Q4 local via Ollama, aproveitando o adaptador Claude. Validar qualidade e custo antes de escalar. Manter laboratório de treinamento de políticas separado e conectar habilidades aprendidas ao motor por interfaces tipadas. LoRA/QLoRA apenas quando houver dataset curado, divisão de treino/avaliação e teste de memória. A simulação não implica consciência nem previsão científica confiável de sociedades humanas.

**Publicação:** pesquisa em Markdown na main. A aprovação do protótipo/interface e qualquer alteração de código ou integração das branches são etapas independentes; este documento não constitui autorização de implementação.
