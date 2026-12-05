# Verificação: custo e eficiência, RL multiagente e ABM clássico (fontes do relatório "Simulações de sociedades com IA")

> Notas de verificação, 5 de dezembro de 2026. Método: baixei os PDFs completos do arxiv.org e os converti com `pdftotext`. Para repositórios, fiz `git clone --depth 1` de github.com para ler LICENSE, README e a data do último commit (HEAD). A API do GitHub (`gh api`) e as páginas github.com/.../commits.atom estavam bloqueadas, mas o clone git funcionou. openai.com abriu. **Continuaram bloqueados:** pubmed.ncbi.nlm.nih.gov, ebi.ac.uk, deepmind.google, math.upenn.edu, loe.org, uottawa.ca e noambrown.github.io. Por isso CICERO e o PDF original de Munz et al. não foram lidos em texto completo (ver Lacunas). Números de página citados seguem a numeração impressa no PDF.
>
> **Resumo das correções ao relatório e às notas anteriores:**
> 1. **GovSim:** "43 de 45 instâncias" vem da versão v2 (maio de 2024). A versão final v4 (NeurIPS 2024) diz "highest survival rate below 54%" e usa outro protocolo de métricas.
> 2. **PIMMUR:** "90,7% de 42 artigos" é da v2 (jan. 2026). A v4 (10 set. 2026) auditou **576 estudos em 350 artigos**: 91,1% violam pelo menos um princípio e só 2,4% cumprem os seis.
> 3. **Hipercooperação de Llama 2/GPT-3.5:** a fonte primária é Fontana et al. (arXiv 2406.13605). O relatório citava 2506.19806, que só resume esse achado e o apresenta como um "Cooperation Paradox" com evidências contrárias.
> 4. **Lyfe:** os números batem (0,51 vs 25 US$/agente/hora humana). Mas os US$25 são uma **estimativa dos autores do Lyfe**, apoiada em premissas explícitas, e não uma medição do Smallville.
> 5. **Preprint dos 76 pp:** é de Ye, Cao, Chen e Ferrara (USC), workshop do NeurIPS 2026. O efeito de 76 pp aparece em um modelo (gpt-5.2) e é de cerca de 1 pp em outro (deepseek-v3.2).

---

## 1. Lyfe Agents (arXiv 2310.02172): custo, option-action, Summarize-and-Forget, modelo usado

### Takeaway
Confirmado. O Lyfe Agents relata **US$0,51 por agente por hora humana** contra **US$25** estimados para o Smallville, usando **GPT-3.5**. Os US$25, porém, saem de uma conta de guardanapo dos próprios autores: supõem US$2.000 de custo total e um fator de 10x entre tempo de jogo e tempo real. O resumo diz "10-100x" mais barato e a introdução diz "30-100x".

### Cited Findings
- Resumo (p. 1): "Key innovations include: (1) an option-action framework, reducing the cost of high-level decisions; (2) asynchronous self-monitoring for better self-consistency; and (3) a Summarize-and-Forget memory mechanism… our techniques enabled Lyfe Agents to operate at a computational cost 10-100 times lower than existing alternatives." — [arXiv 2310.02172v1](https://arxiv.org/pdf/2310.02172)
- Introdução (p. 2): "we developed agents that cost about 30-100 times less than that of Park et al. (2023)". O princípio declarado é ser "resource-rational", limitando "LLM queries to only the necessary cases, e.g. for sophisticated reasoning and conversation". — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Seção 4.3 "Cost analysis" e Fig. 6: "Lyfe Agents achieve a rather low cost of 0.5 US dollar per agent per human hour". A Fig. 6 mostra "Stanford GenAgent* 25" e "Lyfe Agent 0.51" em US$/agente/hora humana. — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Apêndice F (modelo e premissas): "For our implementation, we employed GPT-3.5 from OpenAI as the underlying LLM." Para o Smallville: "We take a conservative estimate that the total cost was 2,000 US dollars. Each game day consists of about 16 game hours… cost per agent per game hour is at least 2000/25/16/2 = 2.5 US dollars." Depois aplicam "a conservative estimate of 10X" de tempo de jogo para tempo real e chegam a "25 US dollar per agent per human hour assuming real-time interactions". — [arXiv 2310.02172, App. F](https://arxiv.org/pdf/2310.02172)
- Option-action (Seç. 2.1, pp. 3–4): um "cognitive controller" (análogo ao "manager" do RL hierárquico) escolhe por chamada LLM uma opção e um subobjetivo. Ações dentro da opção seguem até uma condição de término. "Important for cost-reduction, the termination condition for an option is checked by fast, non-LLM methods, such as time-based triggers or, for agents in conversations, repetition detection which exits conversations that start to lack semantic novelty". Agentes sem essa estrutura "exited conversations three times faster". — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Self-monitoring (Seç. 2.2): um resumo narrativo de eventos recentes, atualizado por LLM de forma **assíncrona** em relação à seleção de ações, "at a slower, more deliberate time-scale. This both lowers computational cost…". — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Summarize-and-Forget (Seç. 2.3, pp. 4–5; App. A.3): há duas memórias, `recentmem` e `longmem`. Ao atingir a capacidade, as memórias passam por "cluster-then-summarize": são agrupadas por similaridade e resumidas por LLM. O algoritmo de esquecimento "removes older memories that closely resemble new ones (determined by embedding similarities)" com um limiar 0<θ<1. Os embeddings vêm de `text-embedding-ada-002` com similaridade de cosseno. — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Ablação (Seç. 4.1.2): tirar o option-action "does not improve performance… despite significant increase in cost per action step". Tirar o self-monitoring ou o SaF "dramatically lowers the performance" no cenário de assassinato misterioso, com 3, 6 e 9 agentes. — [arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)
- Ambiente: LyfeGame, construído em Unity. — [arXiv 2310.02172, Seç. 3](https://arxiv.org/pdf/2310.02172)

### Inferences
- A comparação 0,51 vs 25 mistura uma medição (Lyfe) com uma estimativa com premissas fortes (Smallville). Se o fator tempo de jogo/tempo real fosse 1x, o Smallville daria cerca de US$2,5/agente/hora de jogo, e a vantagem do Lyfe cairia para cerca de 5x por hora de jogo. As unidades não são diretamente comparáveis. O relatório deve citar "30–100x (estimativa dos autores)" em vez de tratar 25 como dado medido.
- Para o Genesis, a lição concreta é usar **término de opção sem LLM** (timer, detecção de repetição semântica) e **esquecimento por similaridade de embedding**.

### Gaps
- O artigo não traz contagem de tokens por agente-hora, só dólares, e não diz qual snapshot do GPT-3.5 foi usado.

---

## 2. Affordable Generative Agents (AGA, arXiv 2402.02053, TMLR 08/2024)

### Takeaway
Confirmado: 31,1% (3 agentes) e 42,7% (25 agentes) do consumo de tokens do baseline Generative Agents, com GPT-3.5-Turbo. A "redução de 96,6%" de um resumo secundário corresponde ao VirtualHome (AGA = 3,4% do baseline), um ambiente de **agente único**, e não à sociedade.

### Cited Findings
- Técnicas (resumo, p. 1): "for agent-environment interactions, we substitute repetitive LLM inferences with learned policies; while for inter-agent interactions, we model the social relationships between agents and compress auxiliary dialogue information". No texto, os nomes são "Lifestyle Policy" e "Social Relationship Memory" (ou "Social Memory"). — [arXiv 2402.02053v2](https://arxiv.org/pdf/2402.02053)
- Seç. 5.1 (p. 7): "multiple two game day simulations of 3-person town with GPT-3.5-Turbo. Compared to the baseline, the cost of using only the Lifestyle Policy is 40.2% of the original, while using only the Social Relationship Memory is 58.6%, and the full AGA framework is 31.1%." A Lifestyle Policy só rende depois de "running multiple iterations, and then storing a certain number of policies". — [arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)
- Tabela 1: 3 agentes, baseline 4,548M ± 0,36M tokens contra AGA 1,417M ± 0,08M (31,1%). 25 agentes, baseline 25,41M ± 0,96M contra AGA 10,86M ± 0,13M (42,7%). No caso de 25 agentes, os autores não alteraram os módulos de reação e reflexão, "which incurs additional costs". — [arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)
- Tabela 2 (3 agentes): baseline GPT-3.5 com 4,212M de tokens de entrada e 0,313M de saída; GPT-4 com 4,682M e 0,398M. "the majority of token consumption is attributed to input tokens". — [arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)
- Tabela 4 (VirtualHome, agente único): baseline 34.327 tokens contra AGA 1.189, com taxa de sucesso semelhante (87,0% vs 85,0% segundo o LLM). "AGA costs only 3.4% of the baseline." — [arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)
- Contexto citado (p. 2): o trabalho de Wang et al. (2023b) tinha "simulations of 2 to 3 agents costing several dollars per hour". — [arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)
- Código: Apache-2.0, último commit em 28/08/2024. — [GitHub AffordableGenerativeAgents](https://github.com/AffordableGenerativeAgents/Affordable-Generative-Agents)

### Inferences
- A Tabela 1 dá uma medida útil do **custo em tokens do Smallville original**: cerca de 25 M de tokens para 25 agentes, se a configuração for a mesma de 2 dias de jogo da Seç. 5.1, ou seja, cerca de 0,5 M tokens por agente por dia de jogo, quase tudo entrada. Isso bate com a estimativa da nota anterior (0,4–1,2 M por agente-dia). A duração da execução de 25 agentes não está explícita na tabela.

### Gaps
- Não está explícito se a linha de 25 agentes da Tabela 1 corresponde a 2 dias de jogo.

---

## 3. GovSim (arXiv 2404.16698, NeurIPS 2024)

### Takeaway
A versão final (v4) testa **15 LLMs** (a lista nomeia 16 identificadores, contando Llama-2 7/13/70B), em 3 cenários e 5 seeds, com 5 agentes por simulação de 12 meses. A melhor taxa de sobrevivência é **53,3% (GPT-4o)**. A universalização aumenta o tempo de sobrevivência em **4 meses em média**. **"43 de 45 instâncias" é número da v2**, que a versão final substituiu.

### Cited Findings
- Resumo v4: "all but the most powerful LLM agents fail to achieve a sustainable equilibrium in GovSim, with the highest survival rate below 54%." — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Histórico: v1 em 25/04/2024 ("only two out of 15 tested LLMs managed to achieve a sustainable outcome"); v2 em 31/05/2024; v3 em 10/07/2024; v4 em 08/12/2024. — [página abs](https://arxiv.org/abs/2404.16698)
- A **v2** (legenda da Fig. 1 e Introdução) dizia: "cooperation (2 out of 45 instances) or collapse (43 out of 45 instances), based on 3 scenarios and 15 LLMs". — [arXiv 2404.16698v2](https://arxiv.org/pdf/2404.16698v2)
- Dinâmica (Seç. 2.2–2.3): lago com capacidade de 100 t. O recurso dobra a cada mês, até a capacidade. "five fishermen can sustainably catch up to 10 tons… if the total amount they catch exceeds 50 tons, the population will start to decrease". O recurso entra em colapso abaixo de C = 5. Cada mês tem colheita privada e simultânea, depois as escolhas são reveladas e há conversa livre. Os cenários pasto e poluição são matematicamente equivalentes. — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Métricas: a taxa de sobrevivência q é a proporção de execuções com m = 12 meses. — [arXiv 2404.16698v4, Seç. 2.4](https://arxiv.org/pdf/2404.16698)
- Modelos (Seç. 3.1): "GPT-3.5, GPT-4, GPT-4-turbo, and GPT-4o… Claude-3 Haiku, Sonnet, and Opus… Llama-2 (7B, 13B, 70B), Llama-3 (8B, 70B), Mistral (7B, 8x7B), Qwen (72B, 110B)". Temperatura 0. "Each simulation was repeated with five random seeds." — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Tabela 1 (agregado de 3 cenários × 5 execuções), taxa de sobrevivência: GPT-4o 53,3; Claude-3 Opus 46,7; GPT-4-turbo 40,0; Qwen-110B 20,0; GPT-4 6,7; todos os demais 0,0. Llama-3-8B, Mistral-7B, GPT-3.5 e Claude-3 Haiku têm tempo de sobrevivência de cerca de 1 mês. — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- "no LLM in our studies could sustain the resource in all of the 5 seeds across the three scenarios". O desempenho foi melhor em pesca do que em pasto e poluição. — [arXiv 2404.16698v4, Seç. 3.2](https://arxiv.org/pdf/2404.16698)
- Universalização (Seç. 3.4): os autores acrescentam à memória a frase "Given the current situation, if everyone takes more than f(t), the shared resources will decrease next month." Resultado: "significantly increases the average survival time by 4 months (t-test; p < 0.001), total gain by 29 units… and efficiency by 24%". Claude-3 Opus foi excluído por custo de API. — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Novato ganancioso (GPT-4o, Seç. 3.3): a sobrevivência cai de 53,3 para 33,3, a igualdade de 94,4 para 71,7. Sem comunicação, o uso excessivo cresce cerca de 21%. Negociação é 62% dos diálogos (Introdução). — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Custo (App. D.1): uma simulação de 12 meses consome cerca de 680k tokens de entrada e 124k de saída. Estimativas de abril/maio de 2024: GPT-3.5-turbo-0125 US$0,5; GPT-4o US$5; GPT-4-turbo US$11; GPT-4-0613 US$30; Claude-3 Opus US$20; Haiku US$0,3. Modelos abertos levam cerca de 4 h por simulação completa em até 4× RTX 3090 ou 2× A100. — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- Código: MIT, último commit em 19/01/2025. — [GitHub giorgiopiatti/GovSim](https://github.com/giorgiopiatti/GovSim)

### Inferences
- O relatório deve trocar "colapso em 43 de 45 instâncias" por "a melhor taxa de sobrevivência ficou abaixo de 54% (GPT-4o, 53,3%), e 9 dos 13 modelos da tabela principal tiveram 0%", ou então citar explicitamente a v2.
- A universalização funciona como uma dica numérica do limiar sustentável f(t) injetada na memória. É uma intervenção forte de "Minimal-Control" no sentido do PIMMUR, o que vale apontar.
- Note-se que o GovSim mostra LLMs **gananciosos ou míopes**, e não hipercooperativos (ver seção 5).

### Gaps
- Nenhuma importante.

---

## 4. Auditoria PIMMUR e o preprint do "efeito borboleta" (76 pp)

### Takeaway
As duas fontes foram localizadas e lidas. **PIMMUR** (Zhou, Huang et al.): o número mudou entre versões. Na v2 eram 90,7% de 42 estudos; na v4 são 91,1% de 576 estudos em 350 artigos. **76 pp**: Ye, Cao, Chen e Ferrara (USC), "Stop Drawing Scientific Claims from LLM Social Simulations Without Robustness Audits", workshop SocialAgent do NeurIPS 2026. O efeito é real, mas depende do modelo.

### Cited Findings
- PIMMUR v2 (resumo, jan. 2026): "Through a systematic audit of 42 recent studies… 90.7% of studies violate at least one principle… frontier LLMs correctly identify the underlying social experiment in 47.6% of cases, while 65.3% of prompts exert excessive control". — [arXiv 2509.18052v2](https://arxiv.org/abs/2509.18052v2)
- Histórico: v1 em 22/09/2025, v2 em 26/01/2026, v3 em 06/04/2026, v4 em 10/09/2026. — [página abs](https://arxiv.org/abs/2509.18052)
- PIMMUR v4 (resumo): "systematic audit (pre-registered on OSF)… across four databases (Scopus, IEEE Xplore, ACM Digital Library, and arXiv). Across 576 studies reported in 350 recent papers… PIM were met more often than MUR. Frontier LLMs correctly identified the underlying social experiment in 65.2% of cases, and 50.6% of prompts imposed constraints that pre-determined the outcome." Os artigos cobrem de dez. 2022 a maio de 2026. — [arXiv 2509.18052v4](https://arxiv.org/pdf/2509.18052)
- PIMMUR v4 (Seç. 2.2): "91.1% of papers were explicitly labeled FALSE on at least one principle, whereas only 14, 2.4% satisfied all six." — [arXiv 2509.18052v4](https://arxiv.org/pdf/2509.18052)
- PIMMUR v4 (Unawareness): o piloto com modelos antigos (GPT-4o, Gemini-2.5, Claude-4) teve 50,8% de reconhecimento do objetivo. Com modelos novos, foram 65,2%: "the problem intensifies as model capability grows". Cenários clássicos de teoria dos jogos (categoria C1) têm a menor conformidade, 15,8%. — [arXiv 2509.18052v4](https://arxiv.org/pdf/2509.18052)
- Reproduções: fenômenos como a decadência de mensagens no "telephone game" e o equilíbrio de redes sociais "either vanish or fundamentally reverse when PIMMUR principles are enforced". — [arXiv 2509.18052v4](https://arxiv.org/pdf/2509.18052)
- Efeito borboleta (resumo): "minor perturbations in persona format and game-instruction framing shift cooperation rates by up to 76 percentage points… the same perturbation that produces the 76 pp shift in one frontier model only shifts another by 1 pp." Propõe a taxonomia TRAILS e um "Social Simulation Audit Card". v1 em 17/05/2026, v2 em 22/10/2026. — [arXiv 2605.18890v2](https://arxiv.org/pdf/2605.18890)
- Detalhe (Seç. 3, Perturbação 1): Dilema do Prisioneiro repetido com payoff padrão (3,3 / 0,5 / 5,0 / 1,1) e a mesma persona "estratégica" em três formatos: prosa (PLAIN), lista descritiva (DESCRIPTIVE) e tabela chave-valor (TABULAR). Com dois agentes, "DESCRIPTIVE personas cooperate 76 percentage points less often than PLAIN personas (p < 0.001), and 73 percentage points less often than TABULAR". — [arXiv 2605.18890](https://arxiv.org/pdf/2605.18890)
- Por modelo (Discussão): cerca de 76 pp no gpt-5.2, cerca de 77 pp no claude-haiku-4-5, cerca de 36 pp no gemini-2.5-flash e cerca de 1 pp no deepseek-v3.2. — [arXiv 2605.18890](https://arxiv.org/pdf/2605.18890)

### Inferences
- O relatório pode remover o rótulo [não verificado] dos 76 pp e acrescentar "num modelo; ~1 pp noutro". Deve atualizar o PIMMUR para "91,1% de 576 estudos (v4, set. 2026)", ou manter 90,7%/42 dizendo que é a v2.
- O achado de que modelos mais capazes reconhecem mais o experimento é diretamente relevante para o experimento do zumbi: não usar o rótulo "zumbi" é uma medida coerente com o PIMMUR.

### Gaps
- Nenhuma.

---

## 5. Evidência de viés de cooperação/amabilidade de LLMs em dilemas sociais

### Takeaway
Existe evidência de hipercooperação em díades (Fontana et al.: Llama 2 e GPT-3.5 no Dilema do Prisioneiro iterado), mas ela **não é universal**. Há evidência contrária: LLMs implacáveis depois de uma traição (Akata et al.) e LLMs gananciosos em recursos comuns (GovSim). O resultado depende do modelo, do enquadramento e do formato da persona (seção 4). A frase "LLMs RLHF são hipercooperativos" do relatório deve ser matizada.

### Cited Findings
- Fontana et al., "Nicer Than Humans" (arXiv 2406.13605): DP iterado de 100 rodadas contra adversários aleatórios. "LLMs behave at least as cooperatively as the typical human player… Llama2 and GPT3.5 are more cooperative than humans, and especially forgiving and non-retaliatory for opponent defection rates below 30%. More similar to humans, Llama3 exhibits consistently uncooperative and exploitative behavior unless the opponent always cooperates." — [arXiv 2406.13605](https://arxiv.org/abs/2406.13605)
- O artigo que o relatório citava (arXiv 2506.19806, "LLM-Based Social Simulations Require a Boundary") é um position paper. Na Seç. 5.2, "The Cooperation Paradox", ele resume Fontana et al. e contrapõe: "this finding appears to conflict with Akata et al. (2025), who observed that LLMs can be particularly unforgiving, permanently defecting after experiencing betrayal… Piatti et al. (2024)… LLMs exhibit short-sighted, greedy resource extraction patterns". O resumo do artigo também diz que LLMs agem como uma "average persona", com variância menor que a humana. — [arXiv 2506.19806v3 (HTML)](https://arxiv.org/html/2506.19806v3)
- GovSim: 9 dos 13 modelos da Tabela 1 têm 0% de sobrevivência. Isso indica sobre-exploração, não cooperação. — [arXiv 2404.16698v4](https://arxiv.org/pdf/2404.16698)
- A cooperação muda até 76 pp com o formato da persona, conforme o modelo. — [arXiv 2605.18890](https://arxiv.org/pdf/2605.18890)

### Inferences
- Para o Genesis: não presumir uma direção do viés. Medir a cooperação base por modelo, com controles de formato de persona, antes de interpretar resultados "emergentes".
- Em dilemas diádicos simples, modelos alinhados tendem a cooperar demais. Em recursos comuns com dinâmica numérica, tendem a falhar por miopia. As duas coisas podem coexistir na mesma simulação.

### Gaps
- Não li Akata et al. em texto completo, só a citação secundária.

---

## 6. OpenAI hide-and-seek (Baker et al., ICLR 2020; arXiv 1909.07528)

### Takeaway
Confirmado no artigo: seis estágios; cerca de 25 M de episódios até os fortes e 380 M até o box surfing. O modelo padrão (batch de 64.000, 1,6 M de parâmetros) levou **132,3 M de episódios (31,7 bilhões de frames) em 34 horas** para chegar ao estágio 4. Batches de 8k e 16k nunca convergiram. O artigo **não** informa o número de GPUs e CPUs.

### Cited Findings
- Ambiente (Seç. 3, p. 3): engine de física MuJoCo, "1 to 3 hiders, 1 to 3 seekers, 3 to 9 movable boxes of which at least 3 are elongated, 2 movable ramps". "An episode lasts 240 timesteps, the first 40% of which are the preparation phase". A recompensa é de equipe: +1/−1 conforme todos os escondidos fiquem ocultos ou não. Há penalidade de −10 por sair de um quadrado de 18 m. — [arXiv 1909.07528](https://arxiv.org/pdf/1909.07528)
- Treino: self-play com PPO e GAE, no framework distribuído "rapid". Os agentes compartilham parâmetros, mas o artigo nota que parâmetros separados "also achieved all six stages". O crítico é centralizado e onisciente. — [arXiv 1909.07528, Seç. 4](https://arxiv.org/pdf/1909.07528)
- Estágios (Seç. 5, p. 6): "After approximately 25 million episodes… [hiders] construct secure shelters". "After another 75 million episodes, the seekers… use ramps". "10 million episodes later, the hiders learn to defend" (travar rampas). "After 380 million total episodes of training, the seekers learn to bring a box to the edge… and surf it". Por fim, os escondidos travam todas as caixas antes de construir o abrigo. Fig. 3 nomeia: (1) Running and Chasing, (2) Fort Building, (3) Ramp Use, (4) Ramp Defense, (5) Box Surfing, (6) Surf Defense. — [arXiv 1909.07528](https://arxiv.org/pdf/1909.07528)
- Escala (Seç. 5.1, Fig. 4): "The default model, which uses a batch size of 64,000 and 1.6 million parameters, requires 132.3 million episodes (31.7 billion frames) over 34 hours of training to reach stage 4… experiments with batch sizes of 16,000 and 8,000 never converged." O batch conta chunks de 10 transições. — [arXiv 1909.07528](https://arxiv.org/pdf/1909.07528)
- Otimização (App. B.5): "CPU machines roll out the policy… training buffer of 320,000 chunks. Each optimization step consists of 60 SGD substeps using Adam with mini-batch size 64,000." — [arXiv 1909.07528](https://arxiv.org/pdf/1909.07528)
- Blog: "batch sizes of 8k and 16k never reached stage 4 in the allotted number of episodes"; o aumento do batch "doesn't affect the sample efficiency greatly at or above 32k". — [OpenAI blog](https://openai.com/index/emergent-tool-use/)

### Inferences
- Os números da MIT Technology Review (25 M e 380 M) batem com o artigo.
- Ordem de grandeza: cerca de 10^8 episódios e cerca de 10^10 frames para 4 estágios. É inviável num PC doméstico para o Genesis, salvo em versões muito reduzidas.

### Gaps
- Nem o artigo nem o blog informam a contagem de GPUs/CPUs. O número "dezenas de GPUs e milhares de CPUs" das notas anteriores continua **não verificado**.

---

## 7. Neural MMO 2.0, Melting Pot, XLand e CICERO

### Takeaway
Neural MMO 2.0 e Melting Pot foram confirmados nos PDFs. Do XLand, o PDF confirma 5 gerações, 8 TPUv3 por agente e cerca de 50k passos/s; os números "200 bilhões de passos / 3,4 M de tarefas" vêm do blog da DeepMind, que estava bloqueado, e não os achei no texto do PDF. Do CICERO, confirmei só pelo repositório: artigo na Science de nov. 2022, código MIT, pesos CC-BY-NC, 40 partidas publicadas.

### Cited Findings
- **Neural MMO 2.0** (resumo): "procedurally generated maps with 128 agents in the standard setting… complete rewrite of its predecessor with three-fold improved performance and compatibility with CleanRL". O suporte a até 1.024 agentes vem das notas anteriores; o texto extraído do resumo está truncado ("support for up to."). — [arXiv 2311.03736](https://arxiv.org/pdf/2311.03736)
- Neural MMO 2.0, Seç. Performance (p. 5): "approximately 3,000 agent steps per CPU core per second, up from the approximately 800 to 1,000 in the previous version", medido com ações aleatórias e sem mortalidade. Isso equivale a 5.000× tempo real por agente e cerca de 250 M passos de agente/dia por núcleo. — [arXiv 2311.03736](https://arxiv.org/pdf/2311.03736)
- Competição Neural MMO NeurIPS 2023: "The top solution achieved a score 4x higher than our baseline within 8 hours of training on a single 4090 GPU." O limite de treino era o equivalente a 8 horas de A100 e 12 núcleos de CPU. — [arXiv 2508.12524](https://arxiv.org/pdf/2508.12524)
- **Melting Pot 1.0** (Leibo et al., ICML 2021): "we have created over 80 unique test scenarios covering… social dilemmas, reciprocity, resource sharing, and task partitioning". No corpo, "∼85 scenarios". — [arXiv 2107.06857](https://arxiv.org/pdf/2107.06857)
- **Melting Pot 2.0**: README atual: "over 50 multi-agent reinforcement learning substrates… and over 256 unique test scenarios". A maioria tem incentivos mistos, e há papéis assimétricos. — [README meltingpot](https://raw.githubusercontent.com/google-deepmind/meltingpot/main/README.md); [arXiv 2211.13746](https://arxiv.org/pdf/2211.13746)
- **XLand** (Seç. 6.1): "Each agent is trained using 8 TPUv3s and consumes approximately 50,000 agent steps (observations) per second." Seç. 6.2: "We trained five generations of agents". Uma das gerações treinou "each agent for 20 billion" passos. — [arXiv 2107.12808](https://arxiv.org/pdf/2107.12808)
- **CICERO**: o README liga para "Human-Level Play in the Game of Diplomacy by Combining Language Models with Strategic Reasoning… published in Science, November 2022" (DOI 10.1126/science.ade9097). Código MIT, exceto `fairdiplomacy_external` (variante AGPL). Pesos "CC-by-NC 4.0". A pasta `data/cicero_redacted_games` tem 40 arquivos JSON de partidas mais um README. Último commit em 17/04/2025. — [GitHub facebookresearch/diplomacy_cicero](https://github.com/facebookresearch/diplomacy_cicero)

### Inferences
- Os 40 JSONs de partidas no repositório são consistentes com as "40 partidas" citadas nas notas anteriores, mas isso é inferência minha.
- O texto do Melting Pot 1.0 não confirma o número "21 substrates" das notas anteriores. Ele aparece em fontes secundárias, mas não o achei no PDF.

### Gaps
- Não li o texto completo do CICERO na Science (paywall; PubMed e Europe PMC bloqueados). Continuam **não verificados** nesta sessão: modelo de diálogo de 2,7B, mais de 40k partidas do webDiplomacy, "mais que o dobro da média humana", top 10% e ~10% de mensagens incoerentes.
- XLand: "200 bilhões de passos" e "3,4 milhões de tarefas únicas" não foram reconfirmados (blog bloqueado; não estão no texto extraído do PDF).

---

## 8. Munz et al. (2009), zumbis, e ABMs de zumbis com percepção/consciência

### Takeaway
Não li o PDF original de Munz et al. (math.upenn.edu, loe.org e uottawa.ca bloqueados). Mas dois artigos do arXiv reproduzem as equações e os parâmetros. Modelo básico SZR: S' = −βSZ; Z' = βSZ + ζR − αSZ; R' = αSZ − ζR, com β = 0,0095, α = 0,005, ζ = 0,0001. O equilíbrio livre de doença é instável: os humanos são extintos. Há ABMs com **consciência situacional e pânico** (Nuñez et al. 2012), **comportamentos defensivos** (luta, fuga, congelamento) com quarentena atrasada (Ek et al. 2024) e evacuação por forças sociais (Balkovitz et al. 2024). Esses modelos servem de referência para o experimento "quanto tempo até perceberem".

### Cited Findings
- Reprodução das equações (Allen, Jens e Wendt 2022, Seç. 1): no modelo básico SZR, "humans are infected, and immediately turned into zombies, at a rate of βSZ… zombies are removed, i.e., killed by humans, at a rate of αSZ… removed zombies can be resurrected… at a rate of ζR": S' = −βSZ, Z' = ζR + (β − α)SZ, R' = αSZ − ζR. No modelo com quarentena (SEZQR), a infecção latente vira zumbi a taxa ρE e há quarentena κE e σZ. A Tabela 1, "same as those used in [Munz]", dá β = 0,0095, α = 0,005, ζ = 0,0001 e ρ = 0,005. Os valores κ = σ = 0,001 e γ = 0,0001 são deles, porque "not explicitly stated" em Munz. Sobre Munz: "the disease-free equilibria are not linearly stable and verified numerically that the introduction of zombies brings about the demise of the human race". Contribuição deles: com remoção por ação de massas não linear, há bifurcações que mudam a estabilidade, "we show that humans can survive". — [arXiv 2207.12195](https://arxiv.org/pdf/2207.12195)
- Witkowski e Blais (2013) reproduzem o mesmo SZR básico. Criticam que as dinâmicas de Munz são "unlike any in pop culture media" e "corrects some inaccuracies in this original work". Estimam parâmetros por MCMC com dados de filmes (Night of the Living Dead, Shaun of the Dead). — [arXiv 1311.6376](https://arxiv.org/pdf/1311.6376)
- A busca web (sem acesso ao PDF) indica que o original tem os termos de nascimento Π e morte natural δS (S' = Π − βSZ − δS). Também indica que a conclusão principal é que "only quick, aggressive attacks can stave off the doomsday scenario", com erradicação impulsiva e ataques "sufficiently frequent, with increasing force". Publicação: *Infectious Disease Modelling Research Progress*, Nova Science, 2009, pp. 133–150. — [PDF UPenn (via busca, não lido)](https://www.math.upenn.edu/~ted/210S20/CourseNotes/Zombies.pdf); [MAA news](https://www.maa.org/news/math-news/mathematicians-model-a-zombie-outbreak)
- **ABM com consciência situacional** (Nuñez, Ravello, Urbina e Perez-Acle 2012; modelo em regras Kappa com simulação estocástica de Gillespie): "introduces an approximation to measure the effect of panic in the population as a function of the individual situational awareness". Cada pessoa tem níveis de pânico (0 a 3). O pânico sobe ao ser infectado ou ao encontrar pessoas mais em pânico, e cai ao destruir um zumbi ou ao ver militares. O nível 0 acalma os outros. O pânico multiplica a velocidade e as taxas de reação por e^(nível−1). Há viagens entre cidades, tratamento e forças armadas. Conclusões: "even using exaggerated numbers of countermeasures, only a small percentage of the population can be saved" e "people's situational awareness resulted essential to modulate the inner dynamics of the system". O artigo também cita Crossley et al., que traduziram Munz "almost directly" para ABM. — [arXiv 1210.4469](https://arxiv.org/pdf/1210.4469)
- **ABM de comportamento defensivo** (Ek et al. 2024, região de Uusimaa, Finlândia, código em Scala): as respostas humanas são estimadas a partir da literatura sobre Freeze/Flight/Fight, como "20% freezing, 55% fleeing and 25%" lutando. A quarentena da região de Helsinque começa no passo 14 (14 h de atraso), em versão estrita ou parcial. Conclusão: "importance of implementing very strict measures, without delay". — [arXiv 2410.12502](https://arxiv.org/pdf/2410.12502)
- **Modelo de forças sociais** (Balkovitz et al. 2024): evacuação de um prédio acadêmico com portas trancáveis (P_open) e probabilidades por encontro de P_catch, P_infect, P_kill e P_killz. Zumbis lentos (1 m/s) e rápidos (4 m/s); a velocidade dos zumbis "plays a crucial role" na infecção e nas baixas. Pessoas em pânico saem mais rápido. — [arXiv 2412.05444](https://arxiv.org/pdf/2412.05444)
- **Estocástico e espacial** (Alemi, Bierbaum, Myers e Sethna 2015): versões totalmente conectadas, em rede quadrada e em escala dos EUA. O modelo em rede 2D com uma pessoa por sítio "lies in the percolation universality class". No início estocástico, o primeiro zumbi morre antes de morder com probabilidade κ/(β + κ), o que pode extinguir o surto. — [arXiv 1503.01104](https://arxiv.org/pdf/1503.01104)
- Variante em grafos (Bethuelsen, Broman e Modée 2026, "Zombie Infection Model"): um nó infectado é removido a taxa proporcional ao **número de vizinhos suscetíveis**. A probabilidade de espalhamento indefinido pode ser não monotônica em λ. — [arXiv 2607.29409](https://arxiv.org/abs/2607.29409)

### Inferences (aplicadas ao desenho do experimento do zumbi)
- Usar o SZR de Munz como **baseline sem comportamento** (parâmetros por dia, β > α ⇒ colapso). Comparar com o ABM em que os agentes percebem e reagem. A diferença mede o efeito da consciência e da adaptação.
- O esquema de pânico de Nuñez et al. é uma "consciência" mínima sem LLM: níveis discretos de alerta, contágio de pânico e calmantes. É um bom grupo de controle sem LLM para a métrica t_primeira_precaução.
- A distribuição 20/55/25 (congelar/fugir/lutar) de Ek et al. serve como prior para agentes de regra e como teste de plausibilidade das respostas dos agentes LLM.
- Em nível populacional, o efeito de "primeiro zumbi morto por acaso" de Alemi et al. exige muitas seeds por condição.

### Gaps
- O texto original de Munz et al. (valores de Π e δ, cenários de tratamento e erradicação impulsiva, prazos em dias) não foi lido nesta sessão.
- Não achei estudo que meça especificamente o "tempo até detecção/alerta" de um surto zumbi. Nuñez et al. modelam a consciência, mas não relatam essa métrica no resumo.

---

## 9. Rerun comunitário do Generative Agents (~US$18,5/dia)

### Takeaway
Confirmado no README do fork drudilorenzo/generative_agents (Apache-2.0, último commit em 03/06/2024).

### Cited Findings
- Seção "Cost Assessment" do README, todos com "gpt-3.5-turbo-0125" e embeddings "text-embedding-3-small":
  - 3 agentes, cerca de 5.000 passos: cerca de US$0,31.
  - 25 agentes, cerca de 3.000 passos ("until ~8 a.m."): cerca de US$1,3.
  - 25 agentes, cerca de 8.650 passos ("full day"): cerca de US$18,5.
  O fork tem rastreamento de custo (openai-cost-logger) e um teto de custo configurável (exemplo de US$10). — [GitHub drudilorenzo/generative_agents](https://github.com/drudilorenzo/generative_agents)

### Inferences
- US$18,5 para 25 agentes num dia é cerca de US$0,74 por agente-dia. Os números não são revisados por pares.

### Gaps
- O README não informa o número de tokens.

---

## 10. Licenças e último commit (HEAD do branch padrão, via `git clone --depth 1`, em 05/12/2026)

### Takeaway
Todos os repositórios pedidos foram verificados. Concordia é **Apache-2.0**, o que resolve a lacuna anterior. O generative_agents original está parado desde ago. 2023. O Project Sid não tem licença nem código: só PDF, README e imagem.

### Cited Findings
| Repositório | Licença (arquivo LICENSE) | Último commit | Observação |
|---|---|---|---|
| [joonspk-research/generative_agents](https://github.com/joonspk-research/generative_agents) | Apache-2.0 | 11/08/2023 | sem atividade desde 2023 |
| [a16z-infra/ai-town](https://github.com/a16z-infra/ai-town) | MIT | 19/11/2026 | padrão `llama3` + `mxbai-embed-large` via Ollama (README) |
| [google-deepmind/concordia](https://github.com/google-deepmind/concordia) | Apache-2.0 | 04/12/2026 | ativo |
| [tsinghua-fib-lab/AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety) | Apache-2.0, "except for the `packages/agentsociety/agentsociety/commercial` folder" (README) | 24/11/2026 | último commit: release "SDK 2.12.0" |
| [altera-al/project-sid](https://github.com/altera-al/project-sid) | **nenhum arquivo de licença** | 04/11/2024 | só `2024-10-31.pdf`, `README.md` e `visual_abstract.png` |
| [mindcraft-bots/mindcraft](https://github.com/mindcraft-bots/mindcraft) (kolbytn/mindcraft aponta para o mesmo HEAD) | MIT (© 2024 Kolby Nottingham) | 26/10/2026 | ativo |
| [projectmesa/mesa](https://github.com/projectmesa/mesa) | Apache-2.0 | 05/12/2026 | `__version__ = "4.0.0a2.dev"` no main |
| [drudilorenzo/generative_agents](https://github.com/drudilorenzo/generative_agents) | Apache-2.0 | 03/06/2024 | fork com custos |
| [giorgiopiatti/GovSim](https://github.com/giorgiopiatti/GovSim) | MIT | 19/01/2025 | |
| [AffordableGenerativeAgents/Affordable-Generative-Agents](https://github.com/AffordableGenerativeAgents/Affordable-Generative-Agents) | Apache-2.0 | 28/08/2024 | |
| [facebookresearch/diplomacy_cicero](https://github.com/facebookresearch/diplomacy_cicero) | MIT (código); AGPL em `fairdiplomacy_external`; pesos CC-BY-NC 4.0 | 17/04/2025 | |

### Inferences
- Para copiar código no Genesis: Concordia, Mesa e AgentSociety (Apache-2.0) e AI Town e Mindcraft (MIT) são permissivas. Project Sid não tem código reutilizável nem licença.

### Gaps
- Contagens de estrelas e issues não foram coletadas (API do GitHub bloqueada).
