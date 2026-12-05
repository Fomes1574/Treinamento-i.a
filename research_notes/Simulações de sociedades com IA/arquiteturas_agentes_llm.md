# LLM-based Generative Agent Architectures for Simulating Autonomous Societies

> Research notes compiled 2026-12-05. **Method caveat:** in this session WebFetch failed for arxiv.org, substack and every other non-search host (DNS blocked by the session's network policy), so I could not open full papers. Each "Cited Findings" item below comes from search-engine extracts of the primary sources (arXiv pages, NeurIPS listings, GitHub, Stanford HAI). Items tagged **[model knowledge – unverified this session]** come from my prior knowledge of the papers. They still carry the canonical URL, but the writer should treat them as lower confidence and verify them before quoting exact numbers.

## 1. Generative Agents / Smallville (Park et al., Stanford/Google, UIST 2023)

### Takeaway
This paper is the reference architecture: memory stream, then retrieval (recency × importance × relevance), then reflection, then planning, then action. In a 25-agent sandbox it produced believable emergent diffusion (a Valentine's party, a mayoral candidacy). Cost and the cooperation/politeness bias were its main limits.

### Cited Findings
- **Memory stream + retrieval:** the retrieval score combines relevance, recency and importance, with each min-max scaled to [0,1] before summing. Recency favours recently *accessed* memories. Importance is assigned when the memory object is created (the LLM rates "poignancy" on a 1–10 scale). Relevance is the embedding similarity to a query memory — [Park et al. 2023, arXiv 2304.03442](https://arxiv.org/pdf/2304.03442); [summary](https://lgmoneda.github.io/org-roam/park2023generative.html)
- **Recency decay constant: sources conflict.** One summary gives 0.99 and another gives 0.995 (exponential decay per game hour since last access) — [summary](https://ai.noblerworks.com/papers/techniques/58-generative-agents/summary/); [wiki](https://github.com/adamcelove/context-efficient-wiki/blob/main/concepts/ai-memory/recency-importance-relevance-memory-scoring.md). (Model knowledge: the paper text says 0.995. Verify.)
- **Reflection trigger:** reflection runs when the summed importance of recent events passes 150. The agent asks itself "the 3 most salient high-level questions", retrieves evidence for them, and writes higher-level "reflection" memories that cite that evidence. This forms a reflection tree — [summary](https://fdeinterviews.com/papers/generative-agents); [paper](https://arxiv.org/pdf/2304.03442)
- **[model knowledge – unverified this session]** Setup: 25 agents in "Smallville", a Phaser-based sprite town. The environment is a tree of areas and objects that is serialized to natural language for perception. Backbone was gpt-3.5-turbo. Planning is top-down and recursive: a day plan in 5–8 broad strokes, decomposed into hourly chunks and then 5–15-minute actions. The agent re-plans when an observation warrants a reaction. Dialogue is generated turn by turn, conditioned on each agent's memory of the other — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)
- **[model knowledge – unverified this session]** Emergent diffusion: Isabella was seeded with the intent to throw a Valentine's Day party. Over 2 game days, 12 agents heard about it and 5 showed up; one agent (Maria) asked her crush (Klaus) to come. Sam's mayoral candidacy spread from 1 agent to 8 agents (32%), and Isabella's party from 1 to 13 (52%). The paper also measured network density, which rose from 0.167 to 0.74 — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)
- **[model knowledge – unverified this session]** Cost: the authors report the 2-game-day, 25-agent simulation cost "thousands of dollars" in tokens and took multiple days of real time. Ablations with 100 human evaluators showed the full architecture was more believable than variants without observation, planning or reflection. Failure modes included memory retrieval failures, embellishment/hallucination, over-formal speech, and excessive cooperativeness or agreeableness from instruction tuning (e.g., agents going to the bar for lunch, or entering a single-person bathroom that was occupied) — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442); code: [github.com/joonspk-research/generative_agents](https://github.com/joonspk-research/generative_agents)

### Inferences
- Nearly every later project (AI Town, Humanoid Agents, Lyfe, AGA, AgentSociety's cognition layer, Concordia's associative memory) reuses or simplifies this memory-stream/retrieval/reflection pattern.
- Smallville has no real game master. The environment is a deterministic tree, and the LLM states action outcomes implicitly in text, which is one reason agents walk into impossible situations.

### Gaps
- Could not open the PDF to confirm the exact cost figure, the 0.995 decay, or the 12/5 party numbers.

## 2. Project Sid / PIANO (Altera.AL, arXiv 2411.00114, Oct/Nov 2024)

### Takeaway
PIANO (Parallel Information Aggregation via Neural Orchestration) runs about 10 modules concurrently, with a "Cognitive Controller" acting as an information bottleneck so that speech and action stay coherent. Project Sid scaled this to 1000+ Minecraft agents and reported role specialization, rule-following and amendment of a tax "constitution", and meme/religion spread. The legal system and voting procedure were scripted scaffolding that the agents operated within; they did not invent them.

### Cited Findings
- **Purpose:** PIANO lets agents interact with humans and other agents in real time while staying coherent across multiple output streams. The analogy is piano keys (brain modules) played together as chords — [Altera Substack](https://digitalhumanity.substack.com/p/project-sid-many-agent-simulations); [R. Yang thread](https://threadreaderapp.com/thread/1852397383939960926)
- **Concurrency + bottleneck:** cognition, planning, motor execution and speech modules run concurrently. The Cognitive Controller (CC) is the decision bottleneck: it synthesizes selected information, makes high-level decisions and broadcasts them to downstream modules, especially speech, so that what an agent says matches what it does. Designers can choose what passes through the bottleneck; prioritizing social-module output produces more sociable agents — [arXiv html 2411.00114v1](https://arxiv.org/html/2411.00114v1); [paper review](https://andlukyane.com/blog/paper-review-piano); [Medium explainer](https://medium.com/@paul98stoienescu/the-piano-architecture-conducting-ai-societies-in-large-scale-simulations-5263d98b4c5e)
- **Module speeds:** goal generation is deliberate (slow) reasoning over graphs, while reflex modules use small, fast non-LLM networks — [paper review](https://andlukyane.com/blog/paper-review-piano)
- **Ablations:** the baseline had only skill execution, memory and the CC. A variant removed the "action awareness" module, which compares expected with observed outcomes to curb hallucinated progress. Full-architecture agents acquired on average 17 unique items after 30 minutes of Minecraft play — [arXiv html](https://arxiv.org/html/2411.00114v1)
- **Scale:** the report describes the first simulations of 1000+ autonomous agents, with emergent economy, culture, religion and government — [R. Yang thread](https://threadreaderapp.com/thread/1852397383939960926); [MIT Tech Review, 2024-11-27](https://www.technologyreview.com/2024/11/27/1107377/a-minecraft-town-of-ai-characters-made-friends-invented-jobs-and-spread-religion/)
- **Tax/constitution experiment (how laws were voted and logged):** 29 agents took part: 25 taxed, voting constituents; 3 pro-tax or anti-tax influencers; and 1 remote "election manager" agent that ran the vote. The written constitution started with a 20% tax, paid by depositing items into a community chest. Constituents complied. Their feedback and votes on amendments followed the influencers. In one anti-tax run the constitution was amended to a 5–10% range, and measured deposits fell from about 20% to 9% of inventories. The legal system and the democratic procedure were supplied in advance, so the amendments came through a scripted process — [arXiv html](https://arxiv.org/html/2411.00114v1); [search extract of the paper](https://www.fanaticalfuturist.com/2024/12/ai-agents-created-a-minecraft-civilisation-complete-with-culture-religion-and-tax/)
- **Role labels were inferred post hoc** from agent-generated goals, for example farmer, miner, engineer, guard, explorer, blacksmith — [arXiv html](https://arxiv.org/html/2411.00114v1)
- **Religion:** a small group of Pastafarian "priests" was seeded with a fixed doctrine and proselytized. Conversion spread gradually through urban and rural areas, and this contrasts with memes that arose spontaneously — [Altera Substack](https://digitalhumanity.substack.com/p/project-sid-many-agent-simulations)
- **[model knowledge – unverified this session]** Further details: specialization was observed in about 30-agent villages and was shaped by social context. A 500-agent run spread cultural memes (e.g., pranks, eco-themes) across towns. The 1000+ agent runs needed multiple Minecraft servers. Agents ran on a mix of frontier models, reportedly GPT-4o-class (not confirmed by search). Limitations included no vision or spatial reasoning, a Minecraft-bound action space, and the reliance on scripted institutions — [arXiv 2411.00114](https://arxiv.org/abs/2411.00114); repo [github.com/altera-al/project-sid](https://github.com/altera-al/project-sid)

### Inferences
- The "laws" result shows that agents comply with and amend an externally provided rule system under persuasion. It does not show institutions emerging from nothing.
- In Sid the game master role is split: Minecraft physics validates actions (an object either is or is not mined), and a dedicated election-manager agent collects votes and rewrites the constitution text.

### Gaps
- No source confirmed which LLM(s) powered PIANO, the per-agent cost, or the exact vote-tally mechanics (for example, majority threshold or how the constitution text was stored).

## 3. AgentSociety (Tsinghua FIB lab, arXiv 2502.08691, Feb 2025) and AgentSociety 2

### Takeaway
AgentSociety is the largest psychologically grounded "city" simulator. Its agents have needs, emotions, cognition, mobility, economic and social behaviour, and they run on a Ray + MQTT distributed engine. It reproduced polarization, inflammatory-message spread, UBI effects and hurricane responses. "10k agents" is the infrastructure ceiling; the individual experiments were often run at about 100 agents.

### Cited Findings
- Supports up to 10k agents, each with about 500 interactions per day. Secondary sources cite about 5M interactions in total. It uses distributed computing and an MQTT messaging system — [arXiv 2502.08691](https://arxiv.org/pdf/2502.08691); [alphaxiv overview](https://www.alphaxiv.org/overview/2502.08691v1); [Unwind AI](https://www.theunwindai.com/p/simulated-society-of-10-000-ai-agents)
- Experiments covered polarization, inflammatory messages, UBI ($1,000/month unconditional, with results similar to the Texas UBI pilot), a hurricane shock (activity dropped to about 30% during landfall and then recovered), and urban sustainability — [alphaxiv overview](https://www.alphaxiv.org/overview/2502.08691v1)
- A critique notes that the polarization and inflammatory-message experiments ran at the 100-agent scale, so "10k" describes capacity rather than the scale of each experiment — [sapiensq analysis](https://sapiensq.com/research/posts/agentsociety-2025/)
- **AgentSociety 2** (arXiv 2607.11895, 2026) is an "integrated research environment for executable social science". It reportedly supports 10k agents and 100M interactions — [arXiv 2607.11895](https://arxiv.org/html/2607.11895v2); [KuCoin news](https://www.kucoin.com/news/flash/tsinghua-university-launches-agentsociety-a-new-tool-for-executable-social-science-research)

### Inferences
- AgentSociety replaces the purely textual world with real map and mobility simulators plus economic models (firms, banks, government). Those environment simulators, not the LLM, decide outcomes, which makes this a code-based "game master".

### Gaps
- Exact backbone LLMs and per-run cost were not verified (model knowledge: open models served through vLLM, e.g., Qwen/DeepSeek, plus API models).

## 4. Concordia (Google DeepMind, arXiv 2312.03664, Dec 2023; v2 2025): the Game Master pattern

### Takeaway
Concordia formalizes the tabletop-RPG pattern. Player agents state *intended* actions in natural language, and a Game Master (GM) entity, itself an LLM agent built from components, decides what actually happens, writes "event statements", and can ground outcomes in code such as inventories, clocks or APIs.

### Cited Findings
- A special entity, the Game Master, simulates the environment in which player entities interact. The GM takes agents' intended actions and produces event statements that define what happened as a result of each attempted action — [Concordia paper](https://arxiv.org/html/2312.03664v2); [DeepMind page](https://deepmind.google/research/publications/64717/)
- Agents and GMs are both built from modular components (memory, planning, observation, event resolution). Code lives in `concordia/prefabs/game_master/` and `concordia/components/game_master/`. The engine assigns player or GM roles per `run_loop` call — [GitHub](https://github.com/google-deepmind/concordia); [DeepWiki (auto-generated)](https://deepwiki.com/google-deepmind/concordia)
- The 2025 follow-up "Multi-Actor Generative AI as a Game Engine" says v2 realizes the earlier generative-ABM vision — [ResearchGate, July 2025](https://www.researchgate.net/publication/393686113_Multi-Actor_Generative_Artificial_Intelligence_as_a_Game_Engine/fulltext/6875d5b54d336a4367473447/Multi-Actor-Generative-Artificial-Intelligence-as-a-Game-Engine.pdf)
- **[model knowledge – unverified this session]** In Concordia, agent memory is an associative memory of embedded text, and actions are produced by chaining components (e.g., "who am I", "what situation am I in", "what would a person like me do"). The GM checks physical and social plausibility and can call grounded variables. DeepMind ran a NeurIPS 2024 "Concordia Contest" on cooperative AI — [arXiv 2312.03664](https://arxiv.org/abs/2312.03664)

### Inferences
- The answer to "who decides outcomes?" falls into three families. (a) An LLM game master validates and narrates (Concordia, Sotopia's evaluator, WarAgent's "secretary" agents). (b) A hard-coded engine decides (Minecraft in Voyager and Sid, OASIS's platform server, AgentSociety's simulators, GovSim's resource dynamics). (c) No validator at all: Smallville and AI Town mostly let the actor's own text stand, with only collision and location checks.

### Gaps
- No quantitative evaluation of how well GM validation reduces hallucinated actions was found.

## 5. Other frameworks (architecture snapshot)

### Takeaway
After Smallville the field split into three lines: scale (OASIS, AgentSociety, SocioVerse, ElectionSim), cost (Lyfe, AGA, AI Town), and fidelity/validation (Stanford 1,000 people, GovSim, Sotopia). Task-oriented multi-agent frameworks (CAMEL, MetaGPT) contributed role-playing and SOP-based communication protocols rather than societies.

### Cited Findings
- **OASIS (CAMEL-AI, arXiv 2411.11581, NeurIPS 2024 workshop):** simulates X and Reddit with up to 1M LLM users. Experiments ran from hundreds to tens of thousands of agents. A RecSys component (interest-based or hot-score ranking) controls what each agent sees. It replicated information spreading, group polarization (on X) and herd effects (on Reddit) — [arXiv 2411.11581](https://arxiv.org/abs/2411.11581); [NeurIPS](https://neurips.cc/virtual/2024/100923). [model knowledge: components are environment server (SQL DB), RecSys, agent module with about 21–23 actions (like, repost, follow, comment...), time engine, and a vLLM-based scalable inferencer; backbone mainly Llama-3-8B]
- **Stanford "Generative Agent Simulations of 1,000 People" (Park et al., arXiv 2411.10109, Nov 2024):** 1,052 US-representative people gave 2-hour qualitative interviews. Each agent is conditioned on its full interview transcript. Agents matched GSS answers at 85% of the rate at which participants matched their own answers two weeks later. Results on the Big Five and 5 economic games were comparable. Interview-based agents were less biased across racial and ideological groups than demographic-prompt agents. Access to the agent bank is tiered — [arXiv 2411.10109](https://arxiv.org/abs/2411.10109); [Stanford HAI](https://hai.stanford.edu/news/ai-agents-simulate-1052-individuals-personalities-with-impressive-accuracy). [model knowledge: GPT-4o backbone; interviews run by an AI interviewer]
- **Lyfe Agents (Kaiya et al., arXiv 2310.02172, Oct 2023):** claims 10–100x lower cost, about 30–100x cheaper than Park et al. Three mechanisms: an option-action framework (the LLM picks a high-level option, low-level actions run until a cheap non-LLM termination signal fires), asynchronous self-monitoring, and Summarize-and-Forget memory (cluster, summarize, drop redundant memories) — [arXiv 2310.02172](https://arxiv.org/abs/2310.02172); [emergentmind](https://www.emergentmind.com/topics/lyfe-agents). [model knowledge: in their 3D "LyfeGame" environment, agents solved a murder mystery through information diffusion]
- **Affordable Generative Agents (Yu et al., arXiv 2402.02053, 2024):** replaces repetitive LLM calls with learned policies for agent-environment interaction and compresses inter-agent dialogue. In Smallville, tokens fell to 31.1% of baseline with 3 agents and 42.7% with 25 agents. Up to 96.6% reduction is reported by an aggregator only — [arXiv 2402.02053](https://arxiv.org/abs/2402.02053); [emergentmind](https://www.emergentmind.com/topics/affordable-generative-agents-aga)
- **GovSim (Piatti et al., arXiv 2404.16698, NeurIPS 2024):** commons dilemmas (fishery, pasture, pollution) tested across 15 LLMs. Results were cooperation in 2/45 instances and collapse in 43/45. The best survival rate was below 54%. Removing communication increased overuse. A "universalization" prompt ("what if everyone did this?") improved survival time by about 4 months. The authors trace failure to agents' inability to reason about long-term group equilibrium — [arXiv 2404.16698](https://arxiv.org/abs/2404.16698); [NeurIPS](https://neurips.cc/virtual/2024/99392)
- **AgentElect (arXiv 2604.11721, 2026):** extends GovSim with plurality-vote elected leaders who draft policy agendas, to test whether elections improve welfare and cooperation — [arXiv 2604.11721](https://arxiv.org/html/2604.11721)
- **ElectionSim (arXiv 2410.20746):** a million-level voter pool with distribution sampling for election simulation. **SocioVerse (arXiv 2504.10157, 2025):** a world model backed by a 10M real-user pool, including an election case study — [ElectionSim](https://arxiv.org/pdf/2410.20746); [SocioVerse](https://arxiv.org/pdf/2504.10157)
- **Sotopia / Sotopia-RL:** Sotopia-RL (arXiv 2508.03905, NeurIPS 2025) turns episode-level social feedback into utterance-level, multi-dimensional rewards. It reached a goal-completion score of 7.17 on sotopia-hard and 8.31 on sotopia-full. Its predecessor Sotopia-π used behavior cloning plus self-reinforcement — [arXiv 2508.03905](https://arxiv.org/abs/2508.03905); [NeurIPS 2025](https://neurips.cc/virtual/2025/127993)
- **[model knowledge – unverified this session]**
  - **Voyager** (Wang et al., NVIDIA/Caltech, arXiv 2305.16291, 2023): GPT-4 Minecraft agent with an automatic curriculum, a skill library of executable JavaScript functions indexed by embedding, and iterative prompting that uses environment feedback, execution errors and a self-verification critic. It obtained 3.3x more unique items and unlocked tech-tree milestones up to 15.3x faster than baselines. This is the precursor to Sid's skill execution.
  - **AI Town** (a16z-infra, 2023): MIT-licensed TypeScript starter kit on Convex. It ports Smallville's memory and reflection to a deterministic game engine with a server-side tick and conversation locking. It supports Ollama/OpenAI.
  - **Humanoid Agents** (Wang et al., arXiv 2310.05418, 2023): adds System-1 state on top of Generative Agents: basic needs (fullness, social, fun, health, energy), emotion, and relationship closeness, all of which steer planning.
  - **CAMEL** (Li et al., NeurIPS 2023): inception-prompted role-playing between an AI user and an AI assistant.
  - **MetaGPT** (Hong et al., ICLR 2024): encodes human SOPs as role pipelines (PM, architect, engineer) that communicate through a structured publish-subscribe message pool.
  - **S3** (Gao et al., 2023): a social-network simulation of emotion, attitude and interaction behaviors calibrated on real Weibo diffusion data.
  - **WarAgent** (Hua et al., 2023): country agents that simulate WWI, WWII and the Warring States period. "Secretary" agents check whether actions are valid, which is a GM-like validator. It tested whether the historical triggers lead to war.
  - **Sotopia** (Zhou et al., ICLR 2024): 90 social scenarios plus an LLM evaluator scoring 7 dimensions (goal, believability, knowledge, secret, relationship, social rules, financial).
  - URLs: [Voyager](https://arxiv.org/abs/2305.16291), [AI Town](https://github.com/a16z-infra/ai-town), [Humanoid Agents](https://arxiv.org/abs/2310.05418), [CAMEL](https://arxiv.org/abs/2303.17760), [MetaGPT](https://arxiv.org/abs/2308.00352), [S3](https://arxiv.org/abs/2307.14984), [WarAgent](https://arxiv.org/abs/2311.17227), [Sotopia](https://arxiv.org/abs/2310.11667)

### Inferences
- Communication patterns cluster into three types. (1) Proximity-triggered natural-language dialogue (Smallville, AI Town, Sid). (2) Platform-mediated broadcast through a recommender (OASIS, S3, AgentSociety's social layer). (3) Structured message pools or protocols (MetaGPT, WarAgent, GovSim's town-hall discussion phase).

### Gaps
- Cost figures for OASIS, AgentSociety and Sid at full scale were not found.

## 6. Limitations reported and countermeasures; fine-tuning/RL

### Takeaway
The recurring failure modes are hyper-cooperation/agreeableness, homogeneous "average personas", hallucinated actions or memories, repetitiveness, and poor long-horizon reasoning about group outcomes (GovSim). Countermeasures are mostly architectural: GM validation, action-awareness checks, interview-grounded personas, universalization prompts and reflection. A smaller line fine-tunes or uses RL (Centaur, Sotopia-π/RL), but none of the big society simulators listed above trains its agents.

### Cited Findings
- Llama 2 and GPT-3.5 show hyper-cooperative behaviour in the iterated Prisoner's Dilemma, beyond human baselines. LLM agents show limited behavioural diversity (the "average persona" problem). Prompt engineering often fails to remove bias, especially for minority groups — [arXiv 2506.19806 "LLM-Based Social Simulations Require a Boundary"](https://arxiv.org/html/2506.19806v3)
- When one LLM scripts all sides of an interaction ("Script mode"), the result is misleadingly smooth and agreeable compared with agents that have private information (based on Sotopia) — [arXiv 2403.05020](https://arxiv.org/html/2403.05020)
- Agreeableness is the main driver of cooperation across models. Personality steering can make agents exploitable, which suggests treating it as a bias rather than a control knob — [arXiv 2601.05302](https://arxiv.org/html/2601.05302v1); [arXiv 2606.06936](https://arxiv.org/html/2606.06936v1)
- Groups are portrayed as homogeneous stereotypes — [arXiv 2504.02234 (position paper)](https://arxiv.org/html/2504.02234)
- Validation is the central challenge of generative ABM — [Springer AI Review 2025](https://link.springer.com/article/10.1007/s10462-025-11412-6)
- GovSim: collapse is the default, and communication plus universalization help — [arXiv 2404.16698](https://arxiv.org/abs/2404.16698)
- Interview-grounded agents reduce demographic bias compared with persona prompts — [Stanford HAI](https://hai.stanford.edu/news/ai-agents-simulate-1052-individuals-personalities-with-impressive-accuracy)
- **Fine-tuning:** Centaur (Binz et al., *Nature* 2025) fine-tuned Llama 3.1 70B with QLoRA on Psych-101, which covers 160 experiments, 60,092 participants and 10,681,650 choices. Loss was computed only on human-response tokens. It predicts held-out participants better than cognitive models and generalizes to new domains — [PubMed](https://pubmed.ncbi.nlm.nih.gov/40604288/); [arXiv 2410.20268](https://arxiv.org/abs/2410.20268)
- **RL:** Sotopia-RL uses utterance-level, multi-dimensional rewards; SocialRL (arXiv 2609.09764) does multi-turn RL for social intelligence — [Sotopia-RL](https://arxiv.org/abs/2508.03905); [SocialRL](https://arxiv.org/pdf/2609.09764)
- **Learned (non-LLM) policies as a cost measure:** AGA learns policies to replace repeated LLM calls, and PIANO uses small non-LLM reflex networks — [AGA](https://arxiv.org/abs/2402.02053); [PIANO review](https://andlukyane.com/blog/paper-review-piano)

### Inferences
- The lack of conflict and the excess of consensus in Smallville-style towns are largely artifacts of RLHF-tuned backbones. Projects that get conflict either inject adversarial roles (Sid's anti-tax influencers, WarAgent's nations), use resource-scarcity dynamics (GovSim), or ground personas in real human data (Stanford 1,000, SocioVerse).
- Over the 2025–2026 period the focus shifted from "believability" toward "validity". That means calibrating against real survey and behaviour data and setting explicit boundaries on which claims a simulation can support.

### Gaps
- No systematic cross-paper benchmark of memory drift or repetitiveness was found.
- Several 2026 arXiv IDs (2601.*, 2604.*, 2606.*, 2607.*, 2609.*) were seen only as search results; I have not checked their content beyond the snippets.
- arXiv, substack and GitHub need to be allowed in the session's network settings to confirm the items tagged [model knowledge].
