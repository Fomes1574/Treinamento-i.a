# Engineering an LLM-driven (hybrid) autonomous society simulator: scale, cost, local models, observability, reproducibility

> Research date: 2026-12-05. Method note: in this session the web-fetch tool could not reach arxiv.org or aclanthology.org (they are outside the network allowlist), so primary papers could NOT be opened in full. The findings below come from web-search result summaries of primary sources (papers, repos, PyPI pages), with secondary/aggregator sources labelled as such. Anything from background knowledge that wasn't checked this session is marked **[unverified]** and kept in the Inferences sections. Prices and model names change monthly; every price carries its date.

---

## 1. Cost and latency: tokens and $ per agent per simulated day in the reference systems, and how to cut costs

### Takeaway
The original Generative Agents (Smallville, 2023) burned "thousands of dollars" for 25 agents over 2 simulated days. Later work cut that by 1–2 orders of magnitude: Lyfe Agents claims 10–100x lower cost, about $0.5 per agent-hour versus ≥$25 for the baseline, and AGA reports token use at 31–43% of baseline. A community rerun of Smallville with gpt-3.5-turbo-0125 costs about $18.5 per full simulated day for 25 agents (under $1 per agent-day). The biggest savings come from architecture: call the LLM only when needed, reuse cached plans and policies, and accept that not every agent is active. Cheaper models come second.

### Cited Findings
- **Generative Agents (Park et al., 2023):** 25 agents in Smallville for 2 simulated days cost "thousands of dollars in ChatGPT tokens". — [Stanford HAI](https://hai.stanford.edu/news/computational-agents-exhibit-believable-humanlike-behavior); [The Register](https://www.theregister.com/2023/04/11/sims_ai_generation/); paper: [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)
- **Community rerun (drudilorenzo/generative_agents fork), gpt-3.5-turbo-0125, 25 agents:** about 8,650 steps for a full simulated day at about **$18.5**; a run to about 8 a.m. costs about $1.3. These numbers are reported by the repo, not peer-reviewed. — [GitHub drudilorenzo/generative_agents](https://github.com/drudilorenzo/generative_agents)
- **Lyfe Agents (Kaiya et al., 2023):** the authors claim their techniques cut compute cost 10–100x versus alternatives. They use LLMs sparingly at runtime through modular, brain-inspired components (option-action selection, self-monitoring summaries, summarize-and-forget memory), which also lowers latency enough for real-time interaction. — [arXiv 2310.02172](https://arxiv.org/abs/2310.02172); [arXiv HTML](https://arxiv.org/html/2310.02172v1)
- Secondary summary: Lyfe agents cost about **$0.50 per agent per hour** versus **≥$25 per agent per hour** for Stanford generative agents on GPT-3.5. — [EmergentMind topic page](https://www.emergentmind.com/topics/lyfe-agents) (secondary; verify in the paper)
- **Affordable Generative Agents (AGA, Yu et al., TMLR 2024):** in the Generative Agents case study, token consumption fell to **31.1% of baseline with 3 agents** and **42.7% with 25 agents**. Another summary reports up to 96.6% token cost reduction in other environments with comparable task performance. The paper cites earlier embodied-agent work where 2–3 agents cost "several dollars per hour". AGA's techniques are (a) a "lifestyle policy" that caches and reuses plans and behaviour for repeated agent-environment interactions, and (b) "social memory" that compresses relationship info for agent-agent dialogue. — [arXiv 2402.02053](https://arxiv.org/abs/2402.02053v2); [TMLR listing](https://mlanthology.org/tmlr/2024/yu2024tmlr-affordable); [EmergentMind summary](https://www.emergentmind.com/topics/affordable-generative-agents-aga)
- **AgentSociety (Tsinghua FIB lab, 2025):** simulated more than 10k agents and about 5 million interactions. The ACL 2025 Industry paper reports **30,000 agents running faster than wall-clock time on 24 NVIDIA A800 GPUs** (a vLLM cluster as the LLM provider), with performance scaling linearly with LLM compute. A third-party overview says that not every agent action calls an LLM and that not all agents are active all the time. — [arXiv 2502.08691](https://arxiv.org/html/2502.08691v2); [ACL Anthology 2025.acl-industry.94](https://aclanthology.org/2025.acl-industry.94); overview: [chatpaper](https://chatpaper.com/paper/177338)
- **Project Sid (Altera, 2024):** societies of 50–100 agents and "civilizations" of 500–1,000 agents in Minecraft, using the PIANO architecture (parallel modules, so slow planning doesn't block fast reactions, plus a coherence/"cognitive controller" bottleneck). The authors note that even a small hallucination rate poisons downstream behaviour when agents call LMs continuously. **No compute, token or $ figures were found.** — [arXiv 2411.00114](https://arxiv.org/abs/2411.00114); [GitHub altera-al/project-sid](https://github.com/altera-al/project-sid)
- **Cloud API prices (aggregator data, mid/late 2026; confirm on official pages):** GPT-5 nano $0.05 input / $0.40 output per 1M tokens; GPT-5 mini $0.25 / $2.00; Gemini 2.5 Flash-Lite $0.10 / $0.40; Gemini 3.1 Flash-Lite $0.25 / $1.50 (batch halves it); DeepSeek-V4 about $0.14 / $0.28 (July 2026). Sources conflict and some cite models that couldn't be verified. — [morphllm cheapest-llm](https://www.morphllm.com/cheapest-llm); [inference.net pricing comparison, Feb 2026](https://inference.net/content/llm-api-pricing-comparison/); [hackceleration pricing index](https://hackceleration.com/labs/pricing-index/llm-api-pricing)
- **Structured outputs in vLLM:** you pass a JSON schema in the sampling params. XGrammar is the backend and falls back to Outlines when it can't serve a request. Red Hat reports that XGrammar benefits from caching compiled schemas when they're reused. — [vLLM blog: Structured Decoding intro](https://vllm.ai/blog/2025-01-14-struct-decode-intro); [Red Hat Developers, 2025-06-03](https://developers.redhat.com/articles/2025/06/03/structured-outputs-vllm-guiding-ai-responses)
- **Prefix caching and structured output:** a vLLM forum answer says automatic prefix caching only speeds up prompt processing, doesn't change the generated tokens, and works with structured generation. This is a forum opinion, not documented behaviour. — [discuss.vllm.ai thread](https://discuss.vllm.ai/t/is-structured-output-compatible-with-automatic-prefix-caching/456)

### Inferences
- **Back-of-envelope budget.** From the $18.5 per 25-agent-day rerun on gpt-3.5-turbo-0125 (about $0.50 input / $1.50 output per 1M at the time **[unverified]**), the Smallville loop uses roughly 10–30M tokens per simulated day for 25 agents, or about 0.4–1.2M tokens per agent-day. That is my own derivation, assuming mostly input tokens. At 2026 nano/flash-lite prices ($0.05–0.10 input), that's about $1–3 per day for 25 agents. With AGA/Lyfe-style reductions (3–10x), 50 deep agents should cost a few dollars per simulated day on cheap cloud models, or only electricity locally.
- **Cost-cutting techniques, ranked by expected impact:**
  1. **Event-driven decisions instead of per-tick LLM calls.** Only call the LLM when something salient happens (a new perception above a salience threshold, a plan step completes, a conversation starts, a vote is called). Lyfe's option-action framework and AgentSociety's "not all agents are active" principle both work this way.
  2. **Plan and behaviour caching.** AGA's "lifestyle policy" reuses plans for routine days, and you can also cache identical (state-hash → action) results.
  3. **Tiered agents.** A small number of "deep" LLM agents, a middle tier on a small local model, and a crowd tier driven by rules, utility AI or behaviour trees that gets promoted to the LLM tier when it enters a salient interaction (a level-of-detail approach for cognition).
  4. **Memory summarization and forgetting** (Lyfe's summarize-and-forget, AGA's social memory) to keep context short.
  5. **Prompt prefix caching.** Put the stable persona and world rules first and the volatile observations last. vLLM APC, and Anthropic/OpenAI/Gemini prompt caching, discount cached input heavily **[unverified exact discounts; check provider pages]**.
  6. **Batch APIs** (about 50% off at major providers) for non-real-time steps such as nightly reflection.
  7. **Structured output (JSON schema / function calling).** This cuts retries and parsing failures and keeps outputs short.
  8. **Smaller models for routine decisions;** reserve large models for legislative debate and reflection.
- **Latency:** with a synchronous tick and N agents waiting on the LLM, wall-clock time per tick equals the slowest call. Use an async scheduler (asyncio and a semaphore against an OpenAI-compatible endpoint) so all agents that need decisions in a tick are sent concurrently and batched by vLLM.

### Gaps
- Exact tokens per agent per simulated day in the original Park et al. paper, and AgentSociety's total GPU-hours and $ cost, couldn't be pulled because arxiv.org and aclanthology.org weren't fetchable.
- Project Sid has no published cost or compute figures.
- Exact provider prompt-caching discounts as of Dec 2026 weren't verified.

---

## 2. Local models (2025–2026) for agent decisions and throughput on consumer GPUs

### Takeaway
An 8B-class instruction model (Qwen3-8B, Llama 3.1/3.3-8B; Gemma and Mistral small models are similar) on one 24 GB RTX 4090 under vLLM can handle dozens of concurrent agent requests. Aggregate throughput runs from hundreds to a few thousand tokens per second when batched. Per-stream speed drops as concurrency rises. Public benchmarks are messy and conflict, so measure on your own hardware with `vllm bench serve`. For 20–50 agents, a single 4090/5090 with vLLM is enough. Ollama is easier to set up but batches worse.

### Cited Findings
- **DatabaseMart, single RTX 4090, bf16, 300 requests, offline:** DeepSeek-R1-Distill-Qwen-7B reached **4,172.8 total tok/s** (input plus output); Qwen2.5-VL-7B-Instruct reached 4,055.4 tok/s. A 2x4090 run of DeepSeek-R1-Distill-Llama-8B with 100 requests reached 3,708.78 tok/s. — [DatabaseMart 2xRTX4090 vLLM benchmark](https://www.databasemart.com/blog/vllm-gpu-benchmark-dual-rtx4090)
- **Low-quality blog benchmarks (they conflict):** Qwen3 at 8 concurrent requests on a 4090: vLLM 42 tok/s versus Ollama 31 tok/s. Llama 3.1 8B Q4_K_M with vLLM: 82 tok/s at 8 concurrent and 58 tok/s at 32 concurrent. These appear to be per-stream figures and the methodology is questionable. One report also says vLLM batch inference with "Llama 3.3 8B" hit 2,140 tok/s. — [markaicode vLLM vs Ollama](https://markaicode.com/benchmarks/cuda-qwen-3-rtx-4090-throughput-benchmark/); [markaicode Llama 3.1](https://markaicode.com/benchmarks/vllm-llama-31-rtx-4090-throughput-benchmark/); [markaicode batch](https://markaicode.com/benchmarks/cuda-llama-33-rtx-4090-batch-inference-benchmark/) (treat as indicative only)
- **TrueFoundry:** Qwen3-8B on an A10 (24 GB) completed every request at every concurrency level up to 256 with zero errors. — [TrueFoundry vLLM benchmark](https://www.truefoundry.com/blog/vllm-benchmark)
- **Consumer and enterprise inference benchmark collection:** — [IOG-Foundation/llm-inference-benchmarks](https://github.com/IOG-Foundation/llm-inference-benchmarks)
- **AI Town's default local stack:** Ollama with `llama3` for chat and `mxbai-embed-large` for embeddings, so a full town runs on a laptop/Mac. — [a16z-infra/ai-town README](https://raw.githubusercontent.com/a16z-infra/ai-town/main/README.md)
- **AgentSociety's production setup:** a vLLM cluster as the LLM provider (24 A800 GPUs for 30k agents). — [ACL 2025 Industry](https://aclanthology.org/2025.acl-industry.94)

### Inferences
- **Sizing (own estimate).** With an event-driven loop, a deep agent might make about 50–300 LLM calls per simulated day at about 1.5–3k input and 100–200 output tokens each. 50 agents × 150 calls × 2k tokens ≈ 15M input tokens per simulated day. A 4090 running vLLM at about 3–4k tok/s aggregate prefill+decode (higher with prefix-cache hits) gets through that in roughly 1–2 hours of GPU time. So 1 simulated day per 1–2 wall hours for 50 deep agents on one consumer GPU is plausible. Hundreds to thousands of agents need tiering plus multiple GPUs or cloud batch.
- **Engine choice:** vLLM (continuous batching, PagedAttention, APC, XGrammar JSON) for throughput. SGLang is a comparable alternative with strong prefix caching via RadixAttention **[unverified this session]**. llama.cpp `llama-server` with `--parallel N` slots and GBNF/JSON-schema grammars suits CPU/Mac/low-VRAM setups **[unverified this session]**. Ollama is best for prototyping; set `OLLAMA_NUM_PARALLEL` for concurrency **[unverified this session]**.
- **Model families to try (late 2026, [unverified this session]):** Qwen3 (4B/8B/14B/30B-A3B MoE), Llama 3.1/3.3 8B, Gemma 3 (4B/12B/27B), Mistral Small 3.x (24B), Phi-4 family. A 30B-A3B MoE on a 24–32 GB card gives near-14B quality at about 3B-active speed. Use AWQ or FP8 quantization in vLLM, or Q4_K_M/Q5_K_M GGUF in llama.cpp.
- Always run a fixed-seed decision benchmark from your own simulation (for example 200 recorded situations) to compare models on action validity rate and JSON-schema compliance before switching models.

### Gaps
- No reliable, apples-to-apples Qwen3-8B / 4090 / vLLM concurrency benchmark was found. One source states that none had been independently published.
- RTX 5090 and Apple-silicon numbers weren't collected.
- Which small models are newest as of Dec 2026 (for example Qwen3.5/4, Llama 4 small variants, Gemma 4) couldn't be confirmed this session.

---

## 3. Event sourcing, logging and replay: "who proposed which law, who voted, when"

### Takeaway
Treat the simulation as an append-only event log, the single source of truth. Every accepted action, rejected action, LLM call (prompt, response, model, seed, parameters) and world state change gets an immutable event with sim-time, wall-time, actor and causal parent. Snapshots let you fast-forward. Recorded LLM outputs make replay deterministic even though LLM inference isn't. AgentSociety, the largest open platform, does the same: it records full agent states and interactions to a database for later analysis.

### Cited Findings
- AgentSociety stores simulation data (agent states, interactions and surveys) for analysis and visualization. Version 1.x uses Ray for distributed execution. — [GitHub tsinghua-fib-lab/AgentSociety](https://github.com/tsinghua-fib-lab/AgentSociety); [agentsociety docs](https://agentsociety.readthedocs.io)
- AI Town keeps all game state in Convex, a transactional DB that also serves as the game engine and vector store, so every state change is a DB transaction. — [a16z-infra/ai-town](https://github.com/a16z-infra/ai-town/)
- Project Sid's authors stress that small hallucination rates compound over continuous LM interaction. That argues for auditing every LM output that changes world state. — [arXiv 2411.00114](https://arxiv.org/html/2411.00114v1)
- vLLM's prefix caching doesn't change which tokens are generated (forum answer). Caching alone therefore doesn't break replay, but GPU batching non-determinism still can. — [discuss.vllm.ai](https://discuss.vllm.ai/t/is-structured-output-compatible-with-automatic-prefix-caching/456)

### Inferences (recommended design; engineering synthesis, not sourced to a single paper)
- **Minimal SQLite/Postgres schema:**
  - `events(event_id PK, run_id, seq BIGINT UNIQUE per run, sim_time, wall_time, actor_id, type, payload JSON, caused_by event_id NULL, llm_call_id NULL, status {proposed, accepted, rejected}, reject_reason)`
  - `llm_calls(llm_call_id PK, run_id, agent_id, purpose, model, model_digest/quant, params JSON {temperature, top_p, seed, max_tokens}, prompt_hash, prompt TEXT (or blob ref), response TEXT, parsed JSON, input_tokens, output_tokens, latency_ms, cost_usd)`
  - Domain projections (materialized views or tables rebuilt from events): `laws(law_id, title, text, proposer_id, proposed_event_id, status, enacted_sim_time)`, `votes(law_id, voter_id, choice, rationale_llm_call_id, event_id, sim_time)`, `relationships(a, b, trust, last_event_id)`, `inventory`, `positions`.
  - `snapshots(run_id, seq, sim_time, state_blob (msgpack/zstd), rng_state)` every N ticks.
  - `runs(run_id, git_commit, config JSON, world_seed, model_manifest, started_at)`.
- **Answering the creator's questions:** "who proposed law X, who voted, when, and why" becomes a join of `laws`, `votes` and `llm_calls`. The `caused_by` chain gives provenance: which conversation led to which proposal.
- **Determinism:** use a single seeded RNG per subsystem (numpy `Generator` per agent derived from the run seed). Order events by (`tick`, `agent_id`), never by async completion order. Commit actions in a deterministic order after each tick's async LLM calls are gathered. Pass `seed` and temperature to the LLM, but don't count on bit-exact reproducibility from GPU batching. Instead run in **replay mode**: a cache keyed by `prompt_hash + params` returns recorded responses, so a run can be replayed exactly and forked ("what if agent 7 voted no?") from any snapshot.
- **Scaling:** SQLite in WAL mode handles tens of thousands of events per second from a single writer, which is enough for 50–500 agents **[unverified figure]**. Move to Postgres (JSONB plus a partitioned events table) or DuckDB/Parquet exports for analytics at thousands of agents. A knowledge graph view (agents, laws, institutions as nodes; events as edges) can be built from the event log with NetworkX or exported to Neo4j or Kùzu for exploration.
- **Observability:** emit OpenTelemetry/Langfuse-style traces per LLM call (tokens, latency, cost) **[tools unverified this session]** and run a live dashboard of the event stream (the same stream feeds Godot).

### Gaps
- No published paper describing a full event-sourced schema for an LLM society simulator was found. The design above is synthesis.
- AgentSociety's exact storage backend (PostgreSQL, AVRO, MLflow mentioned in v1 docs [unverified]) couldn't be confirmed without fetching its docs.

---

## 4. Action validation and world-as-authority (game master, typed actions, preconditions)

### Takeaway
Never let an LLM change world state directly. Agents emit typed action proposals (JSON schema / function call). A deterministic engine, or a Concordia-style Game Master for actions that can't be formalized, checks preconditions and resolves outcomes. Rejections go back to the agent as observations. This stops agents from "declaring" success ("I convinced everyone", "I built the house") and confines hallucinations to proposals.

### Cited Findings
- **Concordia (Google DeepMind):** a library for generative agent-based models in which a special Game Master agent simulates the environment and decides the consequences of players' free-text actions. This is the tabletop RPG pattern. — [GitHub google-deepmind/concordia](https://github.com/google-deepmind/concordia); [arXiv 2312.03664](https://arxiv.org/abs/2312.03664); follow-up "Multi-Actor Generative AI as a Game Engine": [arXiv 2507.08892](https://arxiv.org/pdf/2507.08892)
- **Project Sid / PIANO:** a "cognitive controller" bottleneck keeps an agent's talk and actions coherent, because otherwise parallel modules produce contradictions (saying one thing, doing another). Hallucinations poison downstream behaviour. — [arXiv 2411.00114](https://arxiv.org/html/2411.00114v1)
- **vLLM structured decoding (XGrammar/Outlines):** constrains outputs to a JSON schema, so action proposals are always parseable. — [vLLM blog](https://vllm.ai/blog/2025-01-14-struct-decode-intro)

### Inferences
- **Pattern:** `Agent.decide() -> ActionProposal(type: Literal["move","speak","trade","propose_law","vote","work",...], args, rationale)`. Then `World.validate(proposal)` checks the schema (Pydantic), then preconditions (location, inventory, role/permissions, cooldowns, quorum rules), then `World.resolve()` (deterministic rules plus seeded RNG). The result is `Event(accepted|rejected, effects)`.
- Use the LLM Game Master only for open-ended outcomes, such as a persuasion attempt or a novel action. Have it return structured effects (`{"target_attitude_delta": -0.2}`) and clamp them with engine rules. Log the GM's call in `llm_calls` as well.
- Free speech ("I declare the law passed") is just a `speak` event. Only the institution engine can change `laws.status`, through a `tally_votes` system action.
- A world "physics" for society (economy, property, laws, elections) should be ordinary deterministic code, Mesa-style. LLMs supply intentions, not facts.

### Gaps
- No quantitative study was found comparing invalid-action rates with and without schema-constrained decoding in social simulations.

---

## 5. Memory: vector stores, embeddings, summarization, forgetting

### Takeaway
For 20–500 agents, an embedded store is enough and keeps one file per run alongside the event log: sqlite-vec inside the same SQLite DB, or FAISS in-process. Use Park et al.'s retrieval score (recency × importance × relevance) plus periodic reflection and summarization, and forget aggressively (Lyfe's summarize-and-forget) to keep prompts short. Typical local embedders are nomic-embed-text (768-d) or mxbai-embed-large via Ollama.

### Cited Findings
- AI Town uses Convex's built-in vector search with `mxbai-embed-large` embeddings via Ollama. — [a16z-infra/ai-town README](https://raw.githubusercontent.com/a16z-infra/ai-town/main/README.md)
- Several agent-memory projects put a sqlite-vec virtual table in the same SQLite file as memories. nomic-embed-text produces 768-dimensional vectors, and the vector column dimension must match the model. — [nexo-rs vector memory docs](https://lordmacu.github.io/nexo-rs/memory/vector.html); [goagent sqlitevec](https://pkg.go.dev/github.com/Germanblandin1/goagent/memory/vector/sqlitevec)
- zvec-memory describes nomic-embed-text as 768-d with 8K context and suggests qwen3-embedding as an upgrade. — [PyPI zvec-memory](https://pypi.org/project/zvec-memory/)
- Lyfe Agents uses a summarize-and-forget memory mechanism to save cost. AGA compresses social/relationship memory. — [arXiv 2310.02172](https://arxiv.org/html/2310.02172v1); [arXiv 2402.02053](https://arxiv.org/abs/2402.02053v2)
- Generative Agents' memory stream retrieves by recency, importance and relevance, and adds reflection. — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)

### Inferences
- **Recommended:** sqlite-vec (`vec0` table keyed by memory_id, filtered by agent_id) for under about 1M vectors per run. FAISS (IVF/HNSW) or a server DB (pgvector, Qdrant) beyond that. Chroma is easy but adds a service and its own persistence. Keep memories as events so the vector index can be rebuilt from the log.
- Memory tiers: working memory (last K observations), episodic (embedded, decaying importance), semantic (reflections and summaries that replace raw episodes after consolidation), and social (a per-relationship compact record: trust, last interactions, promises). Generate importance scores in batches, or with a cheap heuristic plus a small model, rather than one LLM call per observation, which was a big cost in the original Smallville **[inference]**.
- Pin the embedding model and version in the run manifest. Changing embedders breaks replay of retrieval.

### Gaps
- No authoritative sqlite-vec vs FAISS vs Chroma benchmark at agent-memory scale was verified; the DEV posts found were promotional.

---

## 6. Evaluating emergent behaviour; sycophancy, the "everyone cooperates" bias, persona drift

### Takeaway
LLM societies are strongly biased toward cooperation and agreement, and that bias depends on framing. Persona format and instruction wording alone can swing cooperation rates by up to 76 percentage points. If agents can infer what is being studied, they converge on the "expected" result. The PIMMUR audit found that 90.7% of 42 high-profile LLM-society papers (2023–2025) violate at least one validity principle. Personas drift without rich backgrounds. Treat emergent results as hypotheses, run ablations and seeds, and measure diversity explicitly.

### Cited Findings
- **PIMMUR principles** (Profile, Interaction, Memory, Minimal-Control, Unawareness, Realism): 90.7% of 42 audited papers (2023–2025) violate at least one. If the model can infer it is being tested on a phenomenon, its behaviour may converge on the expected outcome (a sycophancy link), making AI societies look more cooperative. — [arXiv 2509.18052](https://arxiv.org/html/2509.18052v2)
- **"Butterfly effect" preprint (2026):** persona format and instruction framing change cooperation rates by up to 76 percentage points. Depending on setup, agents look like default cooperators or strategic exploiters in repeated dilemmas. — [arXiv 2605.18890](https://arxiv.org/pdf/2605.18890.pdf) (search-snippet based; verify)
- **"Are LLM Agents Behaviorally Coherent?":** without extensive background information, persona mimicry drifts significantly, and surface plausibility hides deeper inconsistencies. — [arXiv 2509.03736](https://arxiv.org/html/2509.03736v1)
- **Value dynamics in agent societies:** "The Failure Happens Before the Drift". — [arXiv 2609.05514](https://arxiv.org/pdf/2609.05514)
- **GovSim, MoralSim and SanctSim** as cooperation testbeds (Zhijing Jin, NeurIPS 2025 keynote). — [NeurIPS 2025](https://neurips.cc/virtual/2025/136253)
- **Generative Agents' believability evaluation:** "interviews" of agents rated by human evaluators, plus ablations of memory, reflection and planning. — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)

### Inferences
- **Metrics to log from the event store:** action-type entropy per agent and population; Gini of wealth and influence; network metrics (clustering, modularity, centralization of the conversation and trade graphs); vote polarization and agreement rate, with the base rate of unanimous votes as a red flag; law churn; rule-violation rate; rejection rate of proposals; persona consistency (embedding similarity of an agent's statements to its persona card over time, plus periodic questionnaire "probes" like Big Five, compared across days); lexical and semantic diversity of dialogue (distinct-n, embedding dispersion).
- **Anti-agreeableness techniques:** give agents concrete, conflicting material interests (scarce resources, private goals, payoffs written into the engine, not just the prompt); hide the research framing (PIMMUR's Unawareness); use hard numeric traits and stances that the engine enforces (for example a vote utility computed partly by code); mix model families so different agents run on different LLMs; vote by secret ballot without seeing others' votes first; give critic or devil's-advocate roles a natural motivation; hold persona cards in the stable prompt prefix and re-anchor them during reflection.
- **Evaluation protocol:** multiple seeds per condition; ablations (no memory, rules-only crowd); a human or LLM-judge believability rating on sampled transcripts, with an LLM judge from a different model family than the agents.

### Gaps
- No standard, widely adopted benchmark for "emergent society quality" exists. The metrics above are synthesis.

---

## 7. Open-source starter repos (license and maintenance)

### Takeaway
Best to learn from or fork: **Concordia** (Python, GM pattern, closest to "world as authority"), **AgentSociety / AgentSociety 2** (Python, Apache-2.0, scale and social-science tooling), **AI Town** (MIT, TypeScript/Convex, good local Ollama UX but not Python), and **generative_agents** (the Smallville reference, with community forks for cheaper models). Project Sid's repo is a report/demo, not a framework.

### Cited Findings
- **AgentSociety** — https://github.com/tsinghua-fib-lab/AgentSociety. Apache-2.0 except `packages/agentsociety/commercial`. Two packages: `agentsociety2` (the recommended "LLM-native" v2, Python ≥3.11, litellm-backed so it works with OpenAI, Anthropic or local providers) and `agentsociety` 1.x (city simulation on Ray). A third-party listing says MIT, which contradicts the repo. — [GitHub](https://github.com/tsinghua-fib-lab/AgentSociety); [PyPI agentsociety2](https://pypi.org/project/agentsociety2/); [docs v2](https://agentsociety2.readthedocs.io)
- **Concordia** — https://github.com/google-deepmind/concordia. Game Master architecture, "not an officially supported Google product". The license wasn't shown in search results (Apache-2.0 from memory **[unverified]**). A UNU no-code builder fork is Apache-2.0. — [GitHub](https://github.com/google-deepmind/concordia); [UNU C3](https://c3.unu.edu/?p=2797)
- **AI Town** — https://github.com/a16z-infra/ai-town. MIT. Convex as game engine, DB and vector search; defaults to Ollama llama3 and mxbai-embed-large; works with any OpenAI-compatible API. — [GitHub](https://github.com/a16z-infra/ai-town/); [ecosyste.ms listing](https://awesome.ecosyste.ms/projects/github.com%2Fa16z-infra%2Fai-town)
- **generative_agents (Smallville)** — original at joonspk-research/generative_agents **[license unverified this session]**. Fork with cost tables for gpt-3.5-turbo-0125: [drudilorenzo/generative_agents](https://github.com/drudilorenzo/generative_agents)
- **Project Sid** — [altera-al/project-sid](https://github.com/altera-al/project-sid) (technical report repo)

### Inferences
- Also worth evaluating **[not verified this session]**: Mesa (Apache-2.0, Python ABM, with an LLM extension discussed in the community, "mesa-llm"), CAMEL/OASIS (social-media simulation of up to 1M agents), Microsoft TinyTroupe (MIT, persona simulation), AgentVerse, and Lyfe Agents' code (if released).
- **Suggested path:** a custom Python core (Mesa-like world, own event store) that borrows Concordia's GM/component ideas and AgentSociety's scaling patterns, rather than forking a whole framework. Concordia's licence permits copying components.

### Gaps
- Last-commit dates and maintenance activity as of Dec 2026 couldn't be checked (GitHub wasn't fetchable).

---

## 8. Godot ↔ Python integration; headless simulation separate from rendering

### Takeaway
Run the simulation as a headless Python process, the authority that owns the event log. Godot is a thin viewer and controller connected over WebSocket: a Python `websockets` server and Godot 4's `WebSocketPeer` as the client, carrying JSON or msgpack event deltas. Embedding Python inside Godot (py4godot, godot-python-extension) works but is immature and couples rendering to simulation. gRPC is possible but has no first-class Godot support.

### Cited Findings
- Godot 4 removed the old `WebSocketServer`/`WebSocketClient` classes. The documented pattern is Godot `WebSocketPeer` as the client and a Python server built on the `websockets` module. — [DEV Community tutorial](https://dev.to/olaf007/how-to-set-up-a-python-websocket-server-with-godot-4s-websocketpeer-client-tutorial-1a5f)
- **py4godot:** a GDExtension for writing Godot scripts in Python (`@gdclass`), on Windows x64, Linux x64 and macOS arm64. The API surface is "still expanding" with rough edges. — [Godot Asset Store: py4godot](https://store.godotengine.org/asset/niklas-zimmer/py4godot/)
- **godot-python-extension (maiself):** a GDExtension that needs Godot ≥4.2. The older touilleMan/godot-python targeted Godot 3. — [GitHub maiself/godot-python-extension](https://github.com/maiself/godot-python-extension)
- **godot-cli-control:** a WebSocket bridge for headless/scripted control of Godot scenes (`--headless`, CI). — [PyPI godot-cli-control](https://pypi.org/project/godot-cli-control/0.1.9/)

### Inferences
- **Protocol:** the server pushes `{seq, sim_time, events:[...]}` deltas plus periodic full snapshots. The client sends commands (`pause`, `speed`, `inspect agent`, `inject event`) that pass through the same validation path as agent actions and are logged as `actor=creator` events. Godot can join late by requesting a snapshot and then the deltas after `seq`, which also gives a "replay viewer" for free by streaming a recorded run.
- Keep sim ticks decoupled from frame rate: the simulation can run faster or slower than real time, and Godot interpolates positions.
- For thousands of agents, send only deltas for entities inside the camera's area of interest and use msgpack.

### Gaps
- No benchmark of WebSocket throughput between Godot and Python for thousands of entities was found.
- gRPC-for-Godot add-on maturity wasn't checked.
