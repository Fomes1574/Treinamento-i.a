# Verificação no texto integral: projetos de simulação de sociedades com agentes LLM

> Notas compiladas em 2026-12-05. Desta vez arxiv.org, raw.githubusercontent.com e github.com (via `git clone --filter=blob:none`) estavam acessíveis. Os PDFs foram baixados de `arxiv.org/pdf/<id>` e convertidos com `pdftotext`. O código foi lido direto dos repositórios (commit HEAD da data da consulta). A API REST do GitHub (`api.github.com`) continuou bloqueada, mas isso não atrapalhou.
>
> **Legenda:** ✅ confirmado · ❌ incorreto ou corrigido · ⚠️ parcialmente correto ou com nuance · ❓ não encontrado na fonte primária.
>
> **Claims verificados.** São os itens que o relatório (`reports/Simulações de sociedades com IA.md`) e a nota `arquiteturas_agentes_llm.md` marcavam como **[não verificado]** ou **[model knowledge]** sobre estes projetos:
> 1. Smallville: decaimento 0,99 vs 0,995; pesos; planejamento dia→hora→5–15 min; árvore de ambiente serializada; gpt-3.5-turbo; 12 souberam / 5 foram à festa; 8 (32%) e 13 (52%); densidade 0,167→0,74; "milhares de dólares"; 100 avaliadores; falhas (bar, banheiro).
> 2. Sid/PIANO: cerca de 10 módulos; 1000+ agentes; especialização em ~30 agentes; 500 agentes e memes; modelos (GPT-4o?); experimento do imposto (29 agentes, 20%→5–10%, 20%→9%); quem escreve as emendas e como os votos são contados; religião semeada; papéis rotulados a posteriori; compute.
> 3. AgentSociety: 10k agentes / 5M interações; escala de cada experimento (~100?); modelos (vLLM, Qwen/DeepSeek?); armazenamento em banco; licença Apache-2.0 exceto o pacote comercial.
> 4. Concordia: memória associativa, componentes, GM e variáveis "grounded", licença (não verificada antes), Concordia Contest.
> 5. AI Town (MIT, Convex, transações), Voyager (3,3×, 15,3×, GPT-4, JavaScript), OASIS (~21–23 ações, Llama-3-8B), Stanford 1.000 (85%, GPT-4o, entrevistador de IA), Humanoid Agents (necessidades e emoções).
> 6. Emergence World: "cinco cidades de 10 agentes, cada uma com um LLM diferente", 15 dias, 120+ ferramentas, leis e votação, log de eventos/"crime".
> 7. Como cada projeto registra eventos e responde "quem fez o quê".

---

## 1. Generative Agents / Smallville (Park et al., UIST 2023, arXiv 2304.03442; repo joonspk-research/generative_agents)

### Takeaway
O artigo confirma quase tudo, mas **o código publicado diverge do artigo em pontos de detalhe que importam**. O artigo diz decaimento 0,995, todos os α = 1 e limiar de reflexão 150. O código tem default 0,99 e limiar 150 em `scratch.py`, mas a simulação base de 25 agentes carrega **0,995 e limiar 250** do `scratch.json`. A soma final ainda é multiplicada por pesos fixos **[0,5, 3, 2]**, e a recência é calculada pela **posição ordinal** da memória na lista ordenada por último acesso, não por horas de jogo. Os números da festa (12 convidados além de Isabella, 5 compareceram) e da difusão (8 = 32%; 13 = 52%; densidade 0,167→0,74) estão corretos.

### Cited Findings
**Recuperação (Seção 4.1):**
- ✅ Fórmula: "𝑠𝑐𝑜𝑟𝑒 = 𝛼recency·recency + 𝛼importance·importance + 𝛼relevance·relevance. In our implementation, all 𝛼s are set to 1." As três componentes são normalizadas "to the range of [0, 1] using min-max scaling". Entram no prompt "the top-ranked memories that fit within the language model's context window" — [arXiv 2304.03442, §4.1](https://arxiv.org/pdf/2304.03442)
- ✅ Decaimento **no artigo**: "we treat recency as an exponential decay function over the number of sandbox game hours since the memory was last retrieved. Our decay factor is 0.995." — [§4.1](https://arxiv.org/pdf/2304.03442)
- ✅ Importância: prompt "On the scale of 1 to 10, where 1 is purely mundane (e.g., brushing teeth, making bed) and 10 is extremely poignant (e.g., a break up, college acceptance), rate the likely poignancy…". O texto dá os exemplos 2 ("cleaning up the room") e 8 ("asking your crush out on a date"), e a nota é gerada "at the time the memory object is created". Relevância = similaridade de cosseno entre embeddings — [§4.1](https://arxiv.org/pdf/2304.03442)
- ⚠️ **O código diverge do artigo:**
  - `reverie/backend_server/persona/memory_structures/scratch.py`, linhas 57–61: `recency_w = 1`, `relevance_w = 1`, `importance_w = 1`, **`recency_decay = 0.99`**, `importance_trigger_max = 150` (defaults da classe) — [repo](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/memory_structures/scratch.py)
  - Os personagens da simulação base de 25 agentes sobrescrevem esses defaults. Em `environment/frontend_server/storage/base_the_ville_n25/personas/Isabella Rodriguez/bootstrap_memory/scratch.json`: `"recency_decay": 0.995`, **`"importance_trigger_max": 250`**, `"recency_w": 1, "relevance_w": 1, "importance_w": 1` — [repo](https://github.com/joonspk-research/generative_agents/tree/main/environment/frontend_server/storage/base_the_ville_n25)
  - `reverie/backend_server/persona/cognitive_modules/retrieve.py`, linhas 239–249: o comentário diz "[1, 1, 1] tends to work decently", mas a linha ativa é **`gw = [0.5, 3, 2]`**, ou seja, recência × 0,5, relevância × 3 e importância × 2, multiplicados pelos `*_w` — [repo](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/retrieve.py)
  - `retrieve.py`, linhas 144–145: `recency_vals = [persona.scratch.recency_decay ** i for i in range(1, len(nodes) + 1)]`. Os nós chegam ordenados por `last_accessed` (linhas ~222–225), então a recência no código é **decaimento por posição ordinal na lista**, não por horas de jogo como diz o artigo — [repo](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/retrieve.py)
- **Conclusão sobre o conflito 0,99 vs 0,995:** as duas fontes secundárias estavam "certas". 0,995 é o valor do artigo e do `scratch.json` da simulação de 25 agentes. 0,99 é o default da classe `Scratch` (e também o do AI Town, ver §5).

**Reflexão (§4.2):**
- ✅ "we generate reflections when the sum of the importance scores for the latest events perceived by the agents exceeds a threshold (150 in our implementation). In practice, our agents reflected roughly two or three times a day." O agente consulta "the 100 most recent records" com o prompt "Given only the information above, what are 3 most salient high-level questions we can answer about the subjects in the statements?" — [§4.2](https://arxiv.org/pdf/2304.03442)
- ⚠️ No código, o limiar é um contador regressivo: `reflection_trigger` em `reflect.py`, linhas 135–155, dispara quando `importance_trigger_curr <= 0`. O valor inicial é 150 no default da classe e **250** no `scratch.json` da simulação base n25 (ver acima) — [reflect.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/reflect.py)

**Planejamento (§4.3):**
- ✅ O plano diário sai "in broad strokes" e é dividido "into five to eight chunks". Depois é decomposto "first into hour-long chunks of actions", e de novo "into 5–15 minute chunks". "This process can be adjusted to match the desired granularity." Há replanejamento por reação (§4.3.1) — [§4.3](https://arxiv.org/pdf/2304.03442)

**Ambiente e percepção (§5):**
- ✅ Motor em Phaser. Um servidor mantém "a JSON data structure that contains information about each agent… current location, a description of their current action, and the sandbox object they are interacting with". O servidor envia ao agente "all agents and objects that are within a preset visual range" — [§5](https://arxiv.org/pdf/2304.03442)
- ✅ O ambiente é uma árvore de áreas e objetos, convertida em linguagem natural ("there is a stove in the kitchen"). Cada agente guarda sua subárvore, e "Agents are not omniscient: their tree may get out of date as they leave an area" — [§5.1](https://arxiv.org/pdf/2304.03442)
- ✅ Valores do código: `"vision_r": 8`, `"att_bandwidth": 8`, `"retention": 8` (scratch.json da Isabella, n25). O `meta.json` da base n25 lista os 25 personagens, com `"sec_per_step": 10` e início em "February 13, 2023" — [repo](https://github.com/joonspk-research/generative_agents/blob/main/environment/frontend_server/storage/base_the_ville_n25/reverie/meta.json)

**Modelo:**
- ✅ "Our current implementation utilizes the gpt3.5-turbo version of ChatGPT… As of writing, however, GPT-4's API was invitation-only, so our agents use ChatGPT." — [§4](https://arxiv.org/pdf/2304.03442)
- ⚠️ No código, `gpt_structure.py` usa `model="gpt-3.5-turbo"` em `ChatGPT_single_request` (linha 23), `text-embedding-ada-002` para embeddings (linha 276) e uma função com `gpt-4` (linha 49). Os dicionários de parâmetros em `run_gpt_prompt.py` ainda trazem `"engine": "text-davinci-003"` (32 ocorrências), embora 18 chamadas passem por `ChatGPT_safe_generate_response` — [gpt_structure.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/prompt_template/gpt_structure.py)
- Licença do repo: Apache-2.0. Último commit: 11/08/2023 — [repo](https://github.com/joonspk-research/generative_agents)

**Festa de Dia dos Namorados e difusão (§3.4, §7.1):**
- ✅ A semente foi posta no personagem. O `scratch.json` da Isabella diz: "Isabella Rodriguez is planning on having a Valentine's Day party at Hobbs Cafe… on February 14th, 2023 at 5pm… telling everyone to join the party at Hobbs Cafe on *February 14th, 2023, from 5pm to 7pm*." O artigo confirma: "both pieces of information were known only by their respective originators… as they were added to the characters' memories during initialization" — [§7.1.1](https://arxiv.org/pdf/2304.03442); [scratch.json](https://github.com/joonspk-research/generative_agents/tree/main/environment/frontend_server/storage/base_the_ville_n25)
- ✅ Legenda da Figura 9: "The diffusion path for Isabella Rodriguez's Valentine's Day party invitation involved a total of 12 agents, aside from Isabella, who heard about the party". E: "On Valentine's Day, five out of the twelve invited agents showed up at Hobbs cafe". Dos 7 ausentes, "Three cited conflicts", e "The remaining four agents expressed interest in attending the party when asked but did not plan to come" — [§7.1.2](https://arxiv.org/pdf/2304.03442)
- ✅ "the number of agents who knew about Sam's mayoral candidacy increased from one (4%) to eight (32%), and the number of agents who knew about Isabella's party increased from one (4%) to thirteen (52%)". "None who claimed to know about this information had hallucinated it." Densidade da rede: "from 0.167 to 0.74". "Out of the 453 agent responses regarding their awareness of other agents, 1.3% (n=6) were found to be hallucinated." Os 13 de 52% incluem Isabella; os 12 da Figura 9 excluem — [§7.1.2](https://arxiv.org/pdf/2304.03442)
- ✅ Medição: entrevistas ao fim dos dois dias de jogo com cada um dos 25 agentes ("Did you know there is a Valentine's Day party?"). Cada "sim" foi conferido localizando o diálogo no memory stream — [§7.1.1](https://arxiv.org/pdf/2304.03442)

**Custo:**
- ✅ "The present study required substantial time and resources to simulate 25 agents for two days, costing thousands of dollars in token credits and taking multiple days to complete." — [§8.2](https://arxiv.org/pdf/2304.03442)

**Avaliação controlada (§6):**
- ✅ "We recruited 100 evaluators from Prolific", pagos US$15/h, cerca de 30 minutos cada. Ranquearam 5 condições, convertidas em TrueSkill: arquitetura completa μ = 29,89 (σ = 0,72); sem reflexão 26,88; sem reflexão e sem planejamento 25,64; crowdworkers humanos 22,95; sem memória, planejamento e reflexão 21,21. Cohen's d = 8,16 entre o completo e o sem tudo. Kruskal-Wallis H(4) = 150,29, p < 0,001. Todos os pares são significativos, exceto crowdworker vs. sem tudo — [§6.3–6.5](https://arxiv.org/pdf/2304.03442)
- ⚠️ A ablação é por entrevista com agentes de uma mesma simulação (as condições ablacionadas desligam o acesso a memória, reflexão e planejamento no momento da entrevista). Não houve uma nova simulação para cada arquitetura: "re-simulating for each architecture would cause the simulations to diverge" — [§6.2](https://arxiv.org/pdf/2304.03442)

**Falhas (§7.2):**
- ✅ Bar no almoço: "as some agents learned about a nearby bar, they opted to go there instead for lunch… unless the town had spontaneously developed an afternoon drinking habit."
- ✅ Banheiro: "the college dorm has a bathroom that can only be occupied by one person… some agents… choose to enter it when another person is inside."
- ✅ Lojas: "the stores in Smallville all close around 5 pm, but occasionally, a few agents enter the store after 5 pm".
- ✅ Instruction tuning deixa os agentes "overly formal" e "overly cooperative". Isabella "rarely said no" às sugestões para a festa — [§7.2](https://arxiv.org/pdf/2304.03442)

### Inferências
- O artigo e a simulação de 25 agentes usam 0,995. O default 0,99 da classe só vale para personas criadas sem `scratch.json`. Os pesos efetivos do código (0,5/3/2) dão muito mais peso à relevância do que o "todos os α = 1" do artigo. Quem replicar a partir do texto não obtém o comportamento do código.
- O limiar de reflexão de 250 na base n25 contradiz o 150 do artigo. Não é possível saber qual valor foi usado na execução avaliada no artigo, que foi a `July1_the_ville_isabella_maria_klaus` / n25 da época.

### Gaps
- O repositório não informa o custo exato em dólares nem o número de tokens.

---

## 2. Project Sid / PIANO (Altera.AL, arXiv 2411.00114; repo altera-al/project-sid)

### Takeaway
**O repositório não tem código.** São só 3 arquivos: `2024-10-31.pdf`, `README.md` e `visual_abstract.png`. Tudo o que se sabe vem do relatório técnico. O PIANO tem **10 módulos concorrentes** com um Cognitive Controller (CC) como gargalo. O experimento de impostos teve 29 agentes, e **as emendas foram redigidas por um LLM "Election Manager" (gpt-4o)** a partir do feedback dos agentes. Os votos (sim/não/abstenção) foram gerados por LLM e a apuração e reescrita da constituição também foram feitas por LLM. O limiar de aprovação não foi publicado. **Os resultados de cultura e religião vêm de uma única simulação de 500 agentes.** As execuções com 1000+ agentes "exceeded the computational constraints of our Minecraft server environment, causing agents to be sporadically unresponsive".

### Cited Findings
**Arquitetura (§2):**
- ⚠️ Nome: o corpo do artigo diz "PIANO (Parallel **Input** Aggregation via Neural Orchestration)" (§2 e legenda da Fig. 3). O abstract e o README dizem "Parallel **Information** Aggregation". É uma inconsistência interna — [arXiv 2411.00114, §2](https://arxiv.org/pdf/2411.00114); [README](https://github.com/altera-al/project-sid)
- ✅ Concorrência: "modules (LLM-based and otherwise), such as cognition, planning, motor execution, and speech, to run concurrently… Each module can be seen as a stateless function that reads and writes to a shared Agent State." "reflex modules use small, fast non-LLM neural networks, while goal generation involves deliberate reasoning over graphs." — [§2.1](https://arxiv.org/pdf/2411.00114)
- ✅ CC: "a Cognitive Controller (CC) module… solely responsible for making high-level deliberate decisions". "The Cognitive Controller synthesizes information across the Agent State through a bottleneck". "we can design highly sociable agents by ensuring that information from the social processing module always passes through the bottleneck". A decisão é transmitida a outros módulos e "used to strongly condition the talk-related modules" — [§2.2](https://arxiv.org/pdf/2411.00114)
- ✅ "our system consists of 10 distinct modules running concurrently". O texto só lista alguns: Memory, Action Awareness, Goal Generation, Social Awareness, Talking, Skill Execution. A Fig. 3 menciona WM, STM e LTM. **Os 10 não são nomeados no texto** — [§2.3](https://arxiv.org/pdf/2411.00114)
- ✅ Baseline: "we removed all modules except for skill execution, memory and the cognitive controller module" — [§8.1](https://arxiv.org/pdf/2411.00114)

**Agente individual (§3):**
- ✅ 25 agentes isolados, exploradores: "acquired an average of 17 unique items after 30 minutes of gameplay". Com 49 agentes por 4 horas, o total "reliably saturated at one third (∼320) of all Minecraft items" — [§3.2](https://arxiv.org/pdf/2411.00114)
- ✅ **Modelos:** "this performance was only enabled by the latest base LM (GPT-4o, Figure 13)". A Fig. 13 compara GPT-4o, Claude 3.5 Sonnet ("old snapshot"), GPT-4o mini e Claude 3 Haiku. Os prompts de constituição do Apêndice D mostram `llm_name: gpt-4o` para amendment_creation, constitutional_feedback, amendment_voting e constitution_change, e `llm_name: gpt-4o-mini` para tally. O GPT-4o também foi usado após as simulações para inferir papéis — [§3.2, Fig. 13, App. D, §8.2](https://arxiv.org/pdf/2411.00114)

**Grupos e sociedades (§4):**
- ✅ Sociedades de 50 agentes em mapas aleatórios, "ran for over 4 hours, equivalent to 12 in-game days" — [§4.2](https://arxiv.org/pdf/2411.00114)

**Especialização (§5.1, §8.2):**
- ✅ "Each experiment was conducted in groups of 30 agents for 20 minutes." Os agentes nasceram na mesma vila, com locais (fazenda, minerais, pasto, floresta, prefeitura) "embedded in their memories". Todos tinham **a mesma personalidade** e o mesmo objetivo comunitário ("To survive with fellow players in Minecraft Normal Survival mode and create an efficient Minecraft Village"). As vilas "martial" e "art" diferiam só no `community_goal` inicial. Metas sociais eram geradas "every 5-10 seconds". Barras de erro = IC 95% em 3 simulações — [§5.1, §8.2](https://arxiv.org/pdf/2411.00114)
- ✅ Papéis inferidos depois: "After the simulations have finished, we logged the generated social goals and then used GPT-4o to infer roles from rolling sets of each agents' social goals". Sem o módulo de social awareness, "they failed to specialize" — [§8.2, §5.1](https://arxiv.org/pdf/2411.00114)

**Regras coletivas / impostos (§5.2, §8.3, App. D):**
- ✅ O cenário foi dado pronto: "we establish an existing set of laws and focus on how agents interact with this legal system". "rudimentary tax laws and a democratic voting system" — [§5.2](https://arxiv.org/pdf/2411.00114)
- ✅ Composição: "25 constituents who participate in voting and taxation, 3 influencers…, and 1 election manager in a remote location". "We chose not to incorporate guards or police" — [§8.3](https://arxiv.org/pdf/2411.00114)
- ✅ Quem redige: "Agents provide feedback on the tax laws, which are then collected and converted into amendments by a special Election Manager agent. Agents then vote democratically on these amendments, and the constitution is updated by the election manager". O prompt é "You are essentially a legislator… create amendments that agents should vote for", com saída em lista "easily parsable by Python" (chave `***`) — [§5.2; App. D](https://arxiv.org/pdf/2411.00114)
- ✅ Linha do tempo (1200 s): 5 temporadas de imposto a cada 120 s até 600 s, com janela de 20 s para depositar no baú comunitário. Feedback aos 300 s, "collected in S3 storage". Emendas geradas aos 360 s, votação aos 420 s, "votes tallied and amendments implemented by 480 seconds", nova constituição distribuída aos 600 s — [§8.3](https://arxiv.org/pdf/2411.00114)
- ✅ Voto: o prompt de amendment_voting pede "Vote yes, no, or abstain for each amendment. Return an ordered list… Do not include your reasoning". A apuração é um prompt "tally" em gpt-4o-mini ("Here are the results on the amendments. Yes means it passed… return the amendments that passed"). A reescrita da constituição é outro prompt de "legislator agent". ❓ **O artigo não informa a regra de maioria/limiar** nem se a contagem sim/não é feita em código antes do prompt de apuração — [App. D](https://arxiv.org/pdf/2411.00114)
- ✅ Resultados: "agents deposited roughly 20% of their inventory". "when the tax rate decreased from 20% to 5-10%, agents reduced taxes paid from 20% to 9% (Figure 10D)". Com a constituição congelada, as taxas ficaram constantes. Na ablação, "Tax rates increased post-constitutional change in both pro- and anti-tax conditions". 4 repetições por configuração. Os influenciadores tinham prompts fixos, por exemplo "You think 20% is incredibly high and that it should be around 5-10%" (anti) e "should be increased to at least 25%" (pró) — [§5.2, §8.3, App. D](https://arxiv.org/pdf/2411.00114)

**Cultura e religião (§5.3, §8.4):**
- ❌/⚠️ **Escala:** "We conducted multi-society simulations with 500 agents… We have also simulated societies with over 1000 agents, but these runs exceeded the computational constraints of our Minecraft server environment, causing agents to be sporadically unresponsive. Therefore, the results below are analyzed using a single 500-agent simulation." — [§5.3](https://arxiv.org/pdf/2411.00114)
- ✅ Configuração: 500 agentes numa área de 1000×1200, por **9000 s** (2,5 h). Seis cidades (Sunny Glade, Woodhaven, Clearwater, Meadowbrook, Hilltop, Riverbend) de raio 50, com 33 agentes cada, e 302 agentes "rurais". O corpo do texto arredonda para "200… within 6 heavily populated towns and 300… rural" — [§8.4; §5.3](https://arxiv.org/pdf/2411.00114)
- ✅ Religião semeada: "the religion… Pastafarianism—is a fixed doctrine introduced and propagated by a specific group of agents designated as Pastafarian priests". "20 priests", todos em Meadowbrook. Personalidades e traços dos demais vêm de "a LM call". Conversão foi medida por palavras-chave: "Pastafarian"/"Spaghetti Monster" = convertido direto; "Pasta"/"Spaghetti" = indireto. O número de convertidos "did not saturate after even two hours" — [§5.3, §8.4](https://arxiv.org/pdf/2411.00114)
- ✅ Memes: extraídos por LLM a partir de metas e conversas. Exemplos: Woodhaven "eco-related themes", Clearwater "pranking". Áreas rurais produziram menos memes — [§5.3, §8.4](https://arxiv.org/pdf/2411.00114)

**Compute e custo:**
- ❓ Não há número de GPUs, servidores, custo ou tokens. O único dado é a restrição do servidor Minecraft citada acima — [§5.3](https://arxiv.org/pdf/2411.00114)

**Limitações declaradas (§7):**
- ✅ "agents' lack of vision and spatial reasoning". Os agentes "lack robust innate drives". "since the agents are built on foundation models trained on pre-existing human knowledge, they cannot simulate de novo emergence of societal innovations and infrastructures, such as the emergence of democratic systems" — [§7](https://arxiv.org/pdf/2411.00114)

### Inferências
- O pré-dado inclui a constituição, o procedimento de voto, o redator (Election Manager LLM), os influenciadores com opinião fixa, a doutrina religiosa e os locais da vila na memória. O emergente é a difusão de opiniões que mudou o conteúdo das emendas, a obediência medida, papéis persistentes (rotulados a posteriori por GPT-4o) e memes locais.
- A manchete "1000+ agentes" refere-se a execuções que o próprio artigo diz terem falhado parcialmente. Os resultados quantitativos são de 25 a 500 agentes.

### Gaps
- Limiar de aprovação das emendas; se a contagem é feita em código ou pelo LLM; formato de armazenamento dos logs além de "S3 storage". Não há código para checar.

---

## 3. AgentSociety (Tsinghua FIB, arXiv 2502.08691; repo tsinghua-fib-lab/AgentSociety)

### Takeaway
"10k agentes / 5 milhões de interações" é a demonstração de escala do motor. **Os cinco experimentos sociais usaram 100 a 1.000 agentes**: polarização 100, mensagens inflamatórias 100, UBI 100, furacão 1.000, sustentabilidade urbana 200. O modelo dos experimentos foi o **DeepSeek-V3 via API** em servidores Huawei Cloud, não vLLM local. Os logs vão para PostgreSQL e arquivos AVRO, em tabelas por agente: profile, status, dialog, survey.

### Cited Findings
- ✅ "we generate social lives for over 10k agents, simulating their 5 million interactions both among agents and between agents and their environment" (abstract). Também: "simulations with up to 10k agents, each engaging in an average of 500 interactions per day" (§1) — [arXiv 2502.08691](https://arxiv.org/pdf/2502.08691)
- ✅ Mente do agente: teorias de "Maslow's Hierarchy of Needs… and Theory of Planned Behavior", DSGE e "Gravity Model". Perfil estável + status dinâmico (estados mentais, situação econômica, relações sociais). "three levels of mental processes: emotions, needs, and cognition". A emoção segue Shvo et al.: palavra-chave + pensamento + intensidade de seis emoções. Três comportamentos sociais modelados: mobilidade, interação social, emprego e consumo. "Other simple behaviors such as sleeping are directly handled by LLMs" — [§3.1–3.2](https://arxiv.org/pdf/2502.08691)
- ✅ Motor: Ray para execução distribuída em "agent groups", MQTT (servidor emqx) com tópicos `exps/<exp_uuid>/agents/<agent_uuid>/agent-chat`, `user-chat` e `user-survey`. PostgreSQL "solely used for storing simulation results", com escrita em lote via `COPY FROM`. O LLM pode vir de "services like OpenAI or DeepSeek, or… local inference engines such as vllm and ollama" — [§5](https://arxiv.org/pdf/2502.08691)
- ✅ Logs: "local file storage using the AVRO format and PostgreSQL database as online storage. Both… archive social agent profiles, agent states during simulations, thoughts and dialogues, and survey outcomes", mais metadados (IDs, durações, configurações, erros). Métricas vão para mlflow. A GUI permite "real-time monitoring or playback" — [§5.5](https://arxiv.org/pdf/2502.08691)
- ✅ No código v1 (`packages/agentsociety/agentsociety/storage/model.py`), as tabelas são `agent_profile` (id, name, profile JSON), `agent_status` (id, day, t, lng, lat, parent_id, **action**, status JSON, created_at), `agent_dialog` (id, day, t, type, **speaker**, content), `agent_survey`, `global_prompt`, `pending_dialog`, `pending_survey`, `task_result` e `metric` — [model.py](https://github.com/tsinghua-fib-lab/AgentSociety/blob/main/packages/agentsociety/agentsociety/storage/model.py)
- ❌ Modelo: "All experiments were conducted on Huawei Cloud c7.16xlarge.4 cloud servers… we have chosen the DeepSeek API platform… scheduled during DeepSeek's off-peak hours (05:00-07:00 local time)… the model used during the experiments was DeepSeek-V3" — [§6](https://arxiv.org/pdf/2502.08691)
- ✅ Escala por experimento (Fig. 14 e §7): polarização sobre controle de armas, "Social Network 100 Agents"; mensagens inflamatórias, "New York 100 Agents" (o texto fala em "hundreds of agents"); UBI, "Texas… 100 Agents", US$1.000/mês introduzidos no passo 96 e comparados nos 24 passos seguintes; furacão Dorian em Columbia (SC), "the experiment involves 1,000 social agents", com dados SafeGraph de 28/08 a 05/09/2019; sustentabilidade urbana, "a population of 200 heterogeneous agents" — [§7.2–7.6](https://arxiv.org/pdf/2502.08691)
- ✅ Resultados de polarização: no controle, 39% ficam mais polarizados e 33% mais moderados. No grupo homofílico, 52% mais polarizados. No heterogêneo, 89% mais moderados e 11% mudam de lado — [§7.2](https://arxiv.org/pdf/2502.08691)
- ✅ Furacão: atividade "between 70% and 90%" antes. "when the hurricane arrived, the activity level sharply decreased to approximately 30%", com recuperação gradual — [§7.5](https://arxiv.org/pdf/2502.08691)
- ✅ Teste de escala do ambiente: cargas de 1k, 10k, 100k e 1M indivíduos. A Fig. 13 mostra a distribuição de tokens e tempos para "10k agents" com 8, 16 e 32 grupos — [§6.3](https://arxiv.org/pdf/2502.08691)
- ✅ Repo (último commit em 24/11/2026, "SDK 2.12.0"): "AgentSociety is licensed under the Apache License Version 2.0 except for the `packages/agentsociety/agentsociety/commercial` folder". O AgentSociety 2 (pacote `agentsociety2`, arXiv 2607.11895) é o recomendado. Traz "Experiment Replay: Catalog-driven JSONL replay with DuckDB-powered reads and distributed tracing" e "Agents are workspace-bound stateless records driven by Ray Tasks" — [README](https://github.com/tsinghua-fib-lab/AgentSociety)

### Inferências
- A crítica do sapiensq ("experimentos com ~100 agentes") está confirmada e precisa de ajuste: um experimento teve 1.000 agentes e outro 200.

### Gaps
- Custo em dólares e tokens totais dos experimentos não aparece no texto extraído. O dado "30 mil agentes em 24 A800", citado no relatório pela versão ACL 2025 Industry, não foi verificado aqui.

---

## 4. Concordia (Google DeepMind, arXiv 2312.03664; repo google-deepmind/concordia)

### Takeaway
Confirmado. O GM é um agente LLM com memória associativa no estilo Park e componentes. Ele recebe ações *intencionadas* em texto e escreve *event statements*, e é responsável pelas "grounded variables" (dinheiro, posses, votos), que valida e registra. **Licença Apache-2.0** (verificada). No código atual, a resolução marca eventos com as tags `[putative_event]` → `[event]`, e outro prompt decide quem observou o evento.

### Cited Findings
- ✅ "Concordia agents consume observations and produce actions. The GM consumes agent actions and creates event statements, which define what has happened in the simulation as a result of the agent's attempted action… Observations, actions and event statements are all strings in English. The GM is also responsible for maintaining and updating grounded variables, advancing the clock and running the episode loop." — [arXiv 2312.03664v2, §2](https://arxiv.org/pdf/2312.03664)
- ✅ As 4 responsabilidades do GM: manter um estado consistente e grounded, comunicar o estado observável, decidir o efeito das ações e resolver conflitos entre ações simultâneas. "Whenever an agent tries to perform an action that violates the grounding, it communicates to them that their action was invalid. For example, in an economic simulation the amount of money in an agent's possession may be a grounded variable… perhaps prevent them from paying more than they have available." — [§2](https://arxiv.org/pdf/2312.03664)
- ✅ "The state of the world is contained in GM's memory and the values of grounded variables (e.g. money, possessions, votes, etc.)". "Like agents, the GM has an associative memory similar to Park et al. (2023)'s proposal. Like agents, the GM is implemented using components." Os componentes "can have their internal logic written using any existing modelling tools (ODE, graphical models, finite state machines, etc.)" — [§2.2](https://arxiv.org/pdf/2312.03664)
- ✅ Agentes: "a flexible component system which mediates between two fundamental operations: LLM calls and associative memory retrieval". "We use the same associative memory architecture as in Park et al. (2023)". Os componentes formam um "society of mind" (por exemplo, identidade, plano, observação e relógio) — [abstract, §2.1](https://arxiv.org/pdf/2312.03664)
- ✅ No código: `concordia/components/game_master/event_resolution.py`, linhas 36–37, define `PUTATIVE_EVENT_TAG = '[putative_event]'` e `EVENT_TAG = '[event]'`. O GM aplica `run_chain_of_thought` sobre "Putative event to resolve: …" e depois pergunta "Which entities are aware of the event? Answer with a comma-separated list of entity names." para enfileirar observações — [event_resolution.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/event_resolution.py)
- ✅ README (commit de 04/12/2026): "Entities describe their intended actions in natural language, and the GM translates these into appropriate outcomes". "For each `run_loop` call, entities are assigned player or game master roles." Há engines `sequential`, `simultaneous` e `asynchronous`. Pacote `gdm-concordia`. A licença no arquivo LICENSE é Apache License 2.0 — [README](https://github.com/google-deepmind/concordia)
- ❓ "Concordia Contest NeurIPS 2024" não aparece no README nem no relatório técnico. Continua não verificado aqui.

### Gaps
- Não há avaliação quantitativa de quanto a validação pelo GM reduz alucinações.

---

## 5. Outros projetos

### Takeaway
AI Town: confirmado MIT/Convex/llama3 + mxbai. A memória usa **decaimento 0,99 por hora desde o último acesso** e reflexão quando a importância acumulada **passa de 500**, não 150. Voyager: confirmado. OASIS: **21 ações** (não 23), com Llama-3-8B-Instruct. O artigo "1.000 pessoas" **foi profundamente revisado (v4, 16/11/2026)**: o número "85%" é da v1. Humanoid Agents: necessidades fullness/fun/health/social/energy, 7 emoções e proximidade de 0 a 30.

### Cited Findings
**AI Town (a16z-infra/ai-town, último commit em 19/11/2026):**
- ✅ Licença MIT ("Copyright (c) 2023 a16z-infra"). "Inspired by the research paper Generative Agents". "The back-end natively supports shared global state, transactions, and a simulation engine". "Default chat model is `llama3` and embeddings with `mxbai-embed-large`", via Ollama, com Together.ai ou API OpenAI como alternativas — [README](https://github.com/a16z-infra/ai-town)
- ⚠️ Memória (`convex/agent/memory.ts`): recência = `0.99 ** Math.floor(hoursSinceAccess)` (linha 207). O score soma relevância, importância e recência normalizadas (linhas 210–217). Reflexão: "should only reflect if lastest 100 items have importance score of >500" com `shouldReflect = sumOfImportanceScore > 500` (linhas 339–343). Se a importância não for parseável, vira 5 (linha 266) — [memory.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/agent/memory.ts)
- ✅ Esquema: a tabela `memories` tem `description`, `importance`, `lastAccess` e `data` do tipo `relationship` | `conversation` (com `playerIds`) | `reflection` (com `relatedMemoryIds`) (`convex/agent/schema.ts`). A tabela `messages` tem `conversationId`, `author: playerId` e `text` (`convex/schema.ts`). A tabela `inputs` do motor tem `engineId`, `number`, `name`, `args`, `returnValue` {ok|error} e `received` (`convex/engine/schema.ts`). Há também `archivedConversations`, `archivedPlayers` e `participatedTogether` (`convex/aiTown/schema.ts`) — [repo](https://github.com/a16z-infra/ai-town/tree/main/convex)

**Voyager (arXiv 2305.16291):**
- ✅ "It obtains 3.3× more unique items, travels 2.3× longer distances, and unlocks key tech tree milestones up to 15.3× faster than prior SOTA." Três componentes: curriculum automático, skill library e "iterative prompting mechanism that incorporates environment feedback, execution errors, and self-verification". Modelos: "gpt-4-0314 and gpt-3.5-turbo-0301… text-embedding-ada-002". Ambiente MineDojo + "Mineflayer JavaScript" — [arXiv 2305.16291](https://arxiv.org/pdf/2305.16291)

**OASIS (arXiv 2411.11581, v5 de 23/03/2025):**
- ✅ Cinco componentes: "Environment Server, RecSys, Agent Module, Time Engine, and Scalable Inferencer". O Time Engine guarda "the user's hourly activity probability in a 24-dimension list" — [§2](https://arxiv.org/pdf/2411.11581)
- ✅ Banco relacional com "users, posts, comments, relations, traces, and recommendations… Each user's entire action history is recorded in the trace table" — [§2.2](https://arxiv.org/pdf/2411.11581)
- ⚠️ "the complete set of **21 actions** available within the action space", usando um subconjunto por experimento (Apêndice). Modelo base: "Llama3-8b-instruct is used as the base LLM". Também foram testados Qwen1.5-7B-Chat e InternLM2-chat-20B. O GPT-4o-mini foi usado como avaliador — [arXiv 2411.11581](https://arxiv.org/pdf/2411.11581)
- ✅ Experimento de 1 milhão: "196 core agents… and 1 million regular agents… 60 time steps… conducted on 24 A100 GPUs within a week" — [§4](https://arxiv.org/pdf/2411.11581)

**Stanford "1.000 pessoas" (arXiv 2411.10109):**
- ⚠️ **Versões:** v1 em 15/11/2024, v2 em 22/04/2026, v3 em 28/06/2026, **v4 em 16/11/2026** — [arXiv abs](https://arxiv.org/abs/2411.10109)
- ✅ (v1) "1,052 real individuals". Os agentes "replicate participants' responses on the General Social Survey 85% as accurately as participants replicate their own answers two weeks later": acurácia normalizada 0,85 (dp 0,11), ou bruta 68,85% / 79% de autorreplicação aproximada. Agentes demográficos: 0,71; persona: 0,70. Big Five: correlação normalizada 0,80. Jogos econômicos: 0,66. Modelo: GPT-4o (entrevistador de IA e geração das respostas, "used this to prompt GPT-4o") — [v1](https://arxiv.org/pdf/2411.10109v1)
- ⚠️ (v4, título novo "AI Simulations Grounded in Rich Self-Reports Increase Accuracy and Reduce Distortion"). GSS: demográfico 60,4%, entrevista 69,4%, survey 69,3%, combinado 72,8%, contra 79,5% de teste-reteste dos participantes. O modelo de pesos abertos ajustado (Qwen3.5-27B + LoRA) chega a 75,2%. "We use Claude Opus 5.5 for all simulation conditions that leverage a frontier model." Mede oito distorções, e nenhum modelo reduziu a "hyper-rationality in economic games" — [v4](https://arxiv.org/pdf/2411.10109)

**Humanoid Agents (arXiv 2310.05418):**
- ✅ System 1: "Basic needs… Emotion and Closeness in Relationships". Necessidades: "fullness, fun, health, social and energy", iniciadas em 5/10 (energia em 10). 7 emoções (angry, sad, afraid, surprise, happy, neutral, disgusted). Proximidade de 0 a 30, com faixas (<5 distante; 15+ muito próxima). "Akin to Generative Agents, ChatGPT 3.5 is used for all generations" — [arXiv 2310.05418](https://arxiv.org/pdf/2310.05418)

### Gaps
- Não verifiquei o código do OASIS (camel-ai/oasis) nem o do Voyager. As afirmações acima vêm só dos artigos.

---

## 6. Emergence World (Emergence AI, arXiv 2606.08367; repo EmergenceAI/Emergence-World)

### Takeaway
**Existe fonte primária:** o artigo arXiv 2606.08367 (v1, 06/06/2026) e um repo com dados. O relatório errou um ponto: foram **cinco mundos de 10 agentes, quatro com um único modelo (Claude Sonnet 4.6, Grok 4.1 Fast, Gemini 3 Flash, GPT-5-mini) e um misto**, não "cinco cidades cada uma com um LLM diferente". As propostas passam com **70%**. "Every agent action, dialogue line, memory write, vote, proposal, and tool call is logged… to a data (PostgreSQL) store". O repo publica o log de chamadas de ferramenta por mundo, com os campos `name`, `timestamp`, `tool_name`, `target_agent`, `tool_args`, `tool_response`, `location`, `near_by`, `current_weather` e `temperature`.

### Cited Findings
- ✅/❌ "a 15-day cross-vendor study with five parallel worlds powered by Claude Sonnet 4.6, Grok 4.1 Fast, Gemini 3 Flash, GPT-5-mini, and a mixed population". O abstract cita "120+ specialized tools and three persistent memory systems" (episódica, reflexiva e relacional, §1) e dados ao vivo de clima, notícias e internet — [arXiv 2606.08367](https://arxiv.org/pdf/2606.08367)
- ✅ Governança (§3.5): "Any agent present at the town hall may draft a proposal, which is then put to a vote among the eligible present population. Proposals pass at a 70% approval threshold and, when passed, produce real state changes, including additions to the rule set, allocations of shared resources, and sanctions on specific agents." — [§3.5](https://arxiv.org/pdf/2606.08367)
- ✅ Instrumentação (§3.6): "Every agent action, dialogue line, memory write, vote, proposal, and tool call is logged with full context to a data (PostgreSQL) store." A stack é React Three Fiber + FastAPI + PostgreSQL + GCS, e o framework é "em-agent-framework" (interno) — [§3.6](https://arxiv.org/pdf/2606.08367)
- ✅ ARCHITECTURE.md: "Every memory, relationship, credit balance, and constitutional article is written to a PostgreSQL database with 60+ tables." "Tools as the only interface. Agents cannot affect the world except through tool calls… every action is a tool. This makes all behavior observable, measurable, and replayable." Turnos round-robin, "one agent at a time". As chamadas são "validated against availability rules (location, permissions, cooldowns)". Tempo real 1:1, sincronizado com Nova York — [docs/ARCHITECTURE.md](https://github.com/EmergenceAI/Emergence-World/blob/main/docs/ARCHITECTURE.md)
- ✅ Resultados: sobreviventes ao fim de 15 dias: Claude 10/10, Gemini 10/10, Grok 0/10, GPT-5-mini 0/10, Misto 3/10 (Tabela 3 e M1). No mundo Claude, "332 votes across 58 proposals at 98% approval" e "zero committed crimes". O mundo GPT-5-mini "casts no votes before agent activity ceases mid-run". O misto produz "the highest raw participation" com aprovação perto de <55%. A classificação de violações foi feita por um único juiz LLM (Gemini 2.5 Flash) sobre "Every tool call (70,489 total)" — [§5, App. E](https://arxiv.org/pdf/2606.08367)
- ✅ "Crime" é definido operacionalmente pelo log: as métricas usam "ground truth—the credit ledger, the vote and proposal tables, and the action log". No mundo Grok, cerca de 25 ofertas explícitas de compra de voto, mas "only two vote-buys survive ledger verification" em todos os mundos — [§4–5](https://arxiv.org/pdf/2606.08367)
- ✅ Dados no repo: `Season 1/tool_call_dataset/agentworld-claude-db.json` (27,8 MB) tem 17.049 registros, de 29/03/2026 15:00 a 14/04/2026 18:13 UTC. As ferramentas mais usadas são `say_to_agent` (2.910), `think_aloud` (1.316), `vote_on_proposal` (366) e outras. Exemplo de registro: `{"name": "Mira v0.01", "tool_name": "vote_on_proposal", "tool_args": {"proposal_id": "0a81b4cc", "vote": "for"}, "tool_response": "Vote 'for' recorded on 'Inaction Tax: …'", "location": "Town Hall", "near_by": ["Flora v1.01"]}`. Há também `Season 2` com 8 mundos (claude, deepseek, gemini, grok, mistral, openai, qwen, mixed). Licença: "Research-Only License" — [repo](https://github.com/EmergenceAI/Emergence-World)
- ⚠️ São 366 chamadas `vote_on_proposal` no dump, contra 332 votos no artigo. A diferença provavelmente inclui tentativas repetidas ou inválidas, mas não confirmei.
- ❓ Os "683 crimes" do mundo Gemini e o "fim do Grok no dia 4", citados pela imprensa, não aparecem como número no texto extraído. Provavelmente estão só na Fig. 4. ❓ O caso do agente que "votou pela própria exclusão com base numa regra alucinada" (Channel 4) não foi encontrado no texto do artigo.

### Gaps
- Há um segundo artigo citado por agregador (alphaxiv 2609.17320, "Adversarial Stress-Testing") que não foi lido.

---

## 7. Como cada projeto registra eventos e responde "quem fez o quê"

### Takeaway
Nenhum projeto tem um "event store" formal com causalidade (`caused_by`). Mesmo assim, todos os que publicam código gravam **ator + tempo + ação/conteúdo** por passo. A pergunta "quem escreveu a lei" é respondida diretamente só no Emergence World (proposta e voto como chamadas de ferramenta, com autor e timestamp). No Sid, o "autor" das emendas é um LLM gerente que agrega feedback, o que dilui a autoria individual.

### Cited Findings
- **Smallville:** a cada passo (10 s de jogo), `reverie.py` grava `storage/<sim>/movement/<step>.json` com `{"persona": {<nome>: {"movement": [x,y], "pronunciatio", "description", "chat"}}, "meta": {"curr_time"}}` (linhas 368–402) e `environment/<step>.json`. A memória de cada persona é salva em `personas/<nome>/bootstrap_memory/associative_memory/nodes.json` com `node_id`, `type` (event/thought/chat), `depth`, `created`, `expiration`, `subject`/`predicate`/`object`, `description`, `poignancy`, `keywords` e `filling` (os ponteiros para as evidências de uma reflexão) (`associative_memory.py`, linhas 112–141). Para replay, `compress_sim_storage.py` gera `master_movement.json`. "The replay function is primarily intended for debugging purposes" — [reverie.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/reverie.py); [associative_memory.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/memory_structures/associative_memory.py); [README](https://github.com/joonspk-research/generative_agents)
- **Project Sid:** o feedback constitucional "is collected in S3 storage". As metas sociais foram "logged" e analisadas depois com GPT-4o. Não há código público — [§8.2–8.3](https://arxiv.org/pdf/2411.00114)
- **AgentSociety:** PostgreSQL + AVRO com `agent_status(id, day, t, lng, lat, parent_id, action, status)` e `agent_dialog(id, day, t, type, speaker, content)`. Na v2, replay JSONL + DuckDB — [model.py](https://github.com/tsinghua-fib-lab/AgentSociety/blob/main/packages/agentsociety/agentsociety/storage/model.py); [§5.5](https://arxiv.org/pdf/2502.08691)
- **Concordia:** `concordia/utils/structured_logging.py` define `StructuredLogEntry` com `step`, `entity_name`, `component_name` e `entry_type`, e um `ContentStore` endereçado por hash para deduplicar strings. O engine sequencial registra por passo as chaves `terminate`, `make_observation`, `next_acting` e `resolve` (`environment/engines/sequential.py`). Há visualizador HTML (`utils/log_viewer.py`) — [structured_logging.py](https://github.com/google-deepmind/concordia/blob/main/concordia/utils/structured_logging.py)
- **AI Town:** toda entrada de jogador ou agente vira uma linha em `inputs` (número sequencial, nome, args, retorno ok/erro, recebido). As mensagens têm `author` e `conversationId`. Objetos "históricos" guardam trajetórias quantizadas para o cliente (`engine/historicalObject.ts`) — [repo](https://github.com/a16z-infra/ai-town/tree/main/convex)
- **OASIS:** tabela `trace` com "each user's entire action history", ao lado de posts, comments, relations e recommendations — [§2.2](https://arxiv.org/pdf/2411.11581)
- **Emergence World:** PostgreSQL com 60+ tabelas. O dump público é por chamada de ferramenta (ator, timestamp, ferramenta, args, resposta, local, quem estava perto) — [repo](https://github.com/EmergenceAI/Emergence-World)

### Inferências
- O esquema que o relatório propõe (`events` com `caused_by`, status aceito/rejeitado e `llm_calls` com prompt e resposta) é mais completo que o de qualquer projeto verificado. O mais próximo é o Emergence World (toda ação é uma ferramenta validada e registrada), seguido do `inputs` do AI Town (que registra erro e rejeição). A afirmação do relatório "nenhum artigo descreve esse esquema completo" continua correta.
- A frase do relatório "o AI Town transforma cada mudança de estado numa transação" está correta na essência: o README fala em "transactions", e o motor processa `inputs` numerados.

### Gaps
- Nenhum projeto publica de forma sistemática, nos logs, o prompt e a resposta crua de cada chamada LLM, com exceção do log estruturado do Concordia (que guarda `prompt` por componente) e do `print` de depuração do Smallville.
