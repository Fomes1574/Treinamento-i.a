# PoC Python do surto zumbi em cidade pequena (Genesis): brief técnico verificado

Notas de pesquisa de 5 de dezembro de 2026. Base: PLANO.md (seções 2, 4, 8, 11) e "Como reproduzir o experimento do zumbi" e "Sequência de primeiros passos" em `reports/Simulações de sociedades com IA.md`.

**Método e limites de acesso nesta sessão.** As versões vêm da API JSON do PyPI, consultada hoje. O código foi lido em clones rasos dos repositórios oficiais, feitos hoje: `projectmesa/mesa` (main e tag v3.5.4), `google-deepmind/concordia`, `a16z-infra/ai-town` e `ollama/ollama` (pasta docs). Também li os wheels baixados de litellm, instructor, anthropic, ollama e sqlite-vec, e consultei arXiv. Vários hosts não resolveram neste sandbox: mesa.readthedocs.io, docs.ollama.com, docs.litellm.ai, docs.pydantic.dev, huggingface.co, ollama.com e math.upenn.edu. Por isso cito o fonte no GitHub no lugar da documentação web quando é a mesma informação. As citações de código apontam para o caminho no GitHub; o conteúdo foi conferido localmente. Tudo marcado "(inferência)" ou "(síntese de engenharia)" é proposta minha, não fato de uma fonte.

## 1. Núcleo da simulação: Python puro vs Mesa 3

### Takeaway
A versão estável é Mesa 3.5.4 (26/11/2026, Python ≥3.12). A branch main já está em 4.0.0a2.dev, com deprecações que vão quebrar código. Para este PoC a recomendação é um **núcleo próprio em Python puro, no estilo Mesa**: grid, `Model.rng` semeado e laço de ticks explícito. Mesa fica opcional, só para a grade e o DataCollector. O motivo é que replay byte a byte, event log e ordem determinística são requisitos centrais, e o Mesa está mudando de API (3.5 → 4.0).

### Cited Findings
- Mesa 3.5.4 foi publicado em 2026-11-26, com `requires_python >=3.12` e licença Apache 2.0 — [PyPI mesa](https://pypi.org/project/mesa/)
- A branch main do Mesa declara `__version__ = "4.0.0a2.dev"` (commit de 05/12/2026) e já não tem `mesa/space.py`, o espaço legado — [GitHub mesa/__init__.py](https://github.com/projectmesa/mesa/blob/main/mesa/__init__.py)
- Mesa 3.5.4: `Model.__init__(..., seed=None, rng=None, ...)`. O argumento `seed` está depreciado ("use `rng` instead"). `rng` aceita int, SeedSequence ou Generator. O modelo expõe `self.rng` (numpy Generator), `self.random` (random.Random), `self.steps` e `self.time`. Passar `seed` e `rng` ao mesmo tempo gera ValueError — [GitHub mesa v3.5.4 model.py](https://github.com/projectmesa/mesa/blob/v3.5.4/mesa/model.py)
- `AgentSet` (Mesa 3.5.4) tem `select`, `agg`, `get`, `set`, `to_list`, `add`, `discard`, `remove`, `groupby`, `shuffle`, `sort`, `do`, `shuffle_do` e `map` — [GitHub mesa v3.5.4 agentset.py](https://github.com/projectmesa/mesa/blob/v3.5.4/mesa/agentset.py)
- Mesa 3.5 introduziu `model.run_for(n)`, `model.run_until(t)`, `model.schedule_event(cb, at=|after=)` e `model.schedule_recurring(func, Schedule(interval=...))`. As classes Simulator experimentais (ABMSimulator/DEVSimulator) foram depreciadas. `run_for(1)` equivale a `step()`. A versão "não introduz breaking changes", mas "Mesa 4 will clean up many deprecated components and thus will break unmodified models" — [migration_guide.md v3.5.4](https://github.com/projectmesa/mesa/blob/v3.5.4/docs/migration_guide.md)
- Indexar e fatiar `AgentSet` (`model.agents[0]`) está depreciado e sai na 4.0; o substituto é `model.agents.to_list()` — [migration_guide.md v3.5.4](https://github.com/projectmesa/mesa/blob/v3.5.4/docs/migration_guide.md)
- Mesa 3.0: `super().__init__()` passou a ser obrigatório, `unique_id` é atribuído automaticamente e os schedulers foram substituídos por AgentSet — [migration_guide.md (seção Mesa 3.0)](https://github.com/projectmesa/mesa/blob/v3.5.4/docs/migration_guide.md)
- O espaço novo `mesa.discrete_space` (Mesa 3.5.4) tem os módulos `cell.py`, `cell_agent.py`, `grid.py` (`Grid(..., torus=False, capacity=None)`, grids ortogonais Moore/VonNeumann), `network.py`, `voronoi.py` e `property_layer.py` (`PropertyLayer`, `create_property_layer`) — [GitHub mesa v3.5.4 discrete_space](https://github.com/projectmesa/mesa/tree/v3.5.4/mesa/discrete_space)
- `DataCollector` continua em `mesa/datacollection.py`, com reporters de modelo e de agente — [GitHub mesa datacollection.py](https://github.com/projectmesa/mesa/blob/v3.5.4/mesa/datacollection.py)
- numpy 2.5.5 foi publicado em 2026-11-15, com Python ≥3.12 — [PyPI numpy](https://pypi.org/project/numpy/)

### Inferences
- **Prós do Mesa:** grid com capacidade e torus prontos, `PropertyLayer` para marcar paredes e portas, AgentSet com `shuffle_do` semeado, DataCollector e visualização Solara para depurar. **Contras para este desenho:** (a) a API está em transição; um PoC escrito hoje em 3.5 vai precisar de migração para 4.0. (b) O ciclo de decisão do Genesis é "perceber → intenções → validar → resolver em lote → log". Isso não casa bem com `agent.step()` mutando o estado diretamente. Num LLM-sim, o padrão correto é coletar todas as intenções do tick e só depois resolver (resolução simultânea), e o Mesa não impõe nem facilita isso. (c) O DataCollector guarda tudo em memória. O event log SQLite já cumpre esse papel. (síntese de engenharia)
- **Recomendação:** Python puro, ~300 linhas de núcleo, com `numpy.random.Generator(PCG64(seed))` e um gerador filho por subsistema via `SeedSequence.spawn` (movimento dos zumbis, mordidas, ordem dos agentes). Assim, mudar o número de chamadas a um subsistema não altera os sorteios dos outros. Se o time preferir Mesa, fixar `mesa==3.5.4` e usar `Model(rng=seed)`, `model.agents.shuffle_do`, `OrthogonalMooreGrid` e `PropertyLayer` para paredes. Não usar indexação de AgentSet. (inferência)
- **Mapa proposto:** grid 40×30 de células com `terrain ∈ {rua, praça, parede, interior, porta}`. Cada `Building` tem `id`, `nome`, um conjunto de células interiores, `doors: list[Door]` e estoque (`food`, `water`). Cada `Door` tem `cell`, `building_id`, `locked: bool`, `barricade_hp: int` e `key_holders: set[agent_id]`. A visibilidade é bloqueada por paredes (linha de visão Bresenham), com raio de visão 6 nas ruas e restrita à sala no interior. Gritos são ouvidos num raio de 12, atravessando paredes com atenuação. Ritmo: tick = 10 min simulados e dia = 144 ticks. Zumbis andam 1 célula a cada 2 ticks e humanos 1 por tick (correndo, 2 por tick com custo de energia). Esses números são parâmetros de cenário, não fatos. (síntese de engenharia)

### Gaps
- Não consegui abrir mesa.readthedocs.io (DNS bloqueado no sandbox). A API foi lida direto no código-fonte da tag v3.5.4. Não verifiquei a data prevista do Mesa 4.0 estável.

## 2. Integração com LLM (fim de 2026): litellm, clientes compatíveis com OpenAI, saídas estruturadas, modelos pequenos, cérebro mock e Claude

### Takeaway
Use uma interface própria `Brain.decide(obs) -> Intent` com três implementações: `MockBrain` (regras + RNG, sem rede, padrão dos testes), `OllamaBrain` (SDK `ollama` com `format=Model.model_json_schema()`) e `ClaudeBrain` (SDK `anthropic` com `client.messages.parse(output_format=...)`). O litellm entra só como adaptador opcional para trocar de provedor, por ser uma dependência pesada. O instructor é dispensável, porque Ollama e Claude já fazem decodificação com esquema nativamente.

### Cited Findings
- Versões no PyPI (data do upload da versão atual): litellm 1.112.2 (2026-12-04, Python ≥3.10 e <3.16); openai 3.65.0 (2026-12-05); ollama 0.6.5 (2026-12-03); pydantic 2.14.4 (2026-11-19); instructor 1.18.0 (2026-11-26, MIT); anthropic 2.17.0 (2026-12-03, Apache-2.0) — [PyPI litellm](https://pypi.org/project/litellm/); [PyPI openai](https://pypi.org/project/openai/); [PyPI ollama](https://pypi.org/project/ollama/); [PyPI pydantic](https://pypi.org/project/pydantic/); [PyPI instructor](https://pypi.org/project/instructor/); [PyPI anthropic](https://pypi.org/project/anthropic/)
- Ollama: o campo `format` aceita `"json"` ou um JSON Schema. Em Python: `chat(model=..., messages=..., format=Country.model_json_schema())` seguido de `Country.model_validate_json(response.message.content)`. A doc recomenda "also pass the JSON schema as a string in the prompt to ground the model's response" e avisa que "Ollama's cloud currently does not support structured outputs" — [GitHub ollama docs/capabilities/structured-outputs.mdx](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx)
- Ollama: "For reproducible outputs, set `seed` to a number" em `options` (por exemplo `"seed": 123`, `"temperature": 0`) — [GitHub ollama docs/api.md](https://github.com/ollama/ollama/blob/main/docs/api.md)
- O endpoint compatível com OpenAI do Ollama lista `response_format` como suportado — [GitHub ollama docs/api/openai-compatibility.mdx](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx)
- litellm 1.112.2: no provedor `ollama_chat`, quando `response_format` é `{"type":"json_schema","json_schema":{"schema":...}}`, o código converte o esquema em `optional_params["format"]`, o parâmetro nativo do Ollama (linhas 251–253 de `litellm/llms/ollama/chat/transformation.py`, conferidas no wheel) — [GitHub BerriAI/litellm](https://github.com/BerriAI/litellm/blob/main/litellm/llms/ollama/chat/transformation.py)
- A doc do litellm recomenda o prefixo `ollama_chat/` (rota `/api/chat`) e oferece `get_supported_openai_params` e `supports_response_schema` para checar suporte a `response_format` com esquema/pydantic — [docs.litellm.ai Ollama](https://docs.litellm.ai/docs/providers/ollama); [docs.litellm.ai JSON mode](https://docs.litellm.ai/docs/completion/json_mode) (conteúdo visto só por snippet de busca; o host não abriu no sandbox)
- instructor 1.18.0 tem os modos `TOOLS`, `TOOLS_STRICT`, `JSON`, `MD_JSON`, `JSON_SCHEMA`, `ANTHROPIC_TOOLS`, `ANTHROPIC_JSON` etc. e a fábrica `instructor.from_provider("provider/model")` (em `instructor/v2/auto_client.py`) — [GitHub instructor mode.py](https://github.com/567-labs/instructor/blob/main/instructor/v2/core/mode.py)
- Claude: as saídas estruturadas são **estáveis** (sem header beta), via `output_config.format = {"type":"json_schema","schema":{...}}`. Também há tool use estrito (`"strict": true` na tool). No SDK Python: `client.messages.parse(model=..., max_tokens=..., messages=[...], output_format=PydanticModel)` e depois `response.parsed_output`. Modelos suportados incluem claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5 e claude-haiku-4-5-20251001, entre outros. Os exemplos cURL usam `anthropic-version: 2026-10-21` — [Claude docs, Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- Limitações do esquema no Claude: não aceita esquemas recursivos, `oneOf` (usar `anyOf`), `not`, nem `anyOf` no mesmo objeto que `type`/`properties`. `minItems` só pode ser 0 ou 1. O SDK remove restrições como `minimum`/`maxLength` (move para a descrição), adiciona `additionalProperties:false` e valida contra o esquema original. A gramática compilada fica em cache por 24 h; mudar a estrutura do esquema invalida o cache — [Claude docs, Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- O SDK anthropic 2.17.0 reescreve `oneOf` para `anyOf` ao transformar o esquema (`lib/_parse/_transform.py`, linhas 183 e 199–200). Na prática, uniões discriminadas do pydantic, que geram `oneOf`, funcionam via `messages.parse` — [GitHub anthropic-sdk-python _transform.py](https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/lib/_parse/_transform.py)
- Concordia define a interface mínima de LLM `LanguageModel` com `sample_text(prompt, *, max_tokens, terminators, temperature, top_p, top_k, timeout, seed)` e `sample_choice(prompt, responses, *, seed)`. Traz também `no_language_model.py`, `testing/mock_model.py`, `retry_wrapper.py` e `call_limit_wrapper.py`, que são o mesmo padrão de "cérebro mock" e limitador recomendado aqui — [GitHub concordia language_model.py](https://github.com/google-deepmind/concordia/blob/main/concordia/language_model/language_model.py)
- Estudo de maio de 2026 com modelos abaixo de 3B: forçar o esquema pode reduzir a correção mesmo com 100% de saídas válidas. Numa tarefa de calendário, JSON só por prompt acertou 91,5% e o esquema rígido de tool-call acertou 48,0% — [arXiv 2605.26128 via alphaXiv](https://www.alphaxiv.org/abs/2605.26128.md)
- IFParse v2.0 (tarefas log→JSON): Qwen 1,5B gerou JSON válido em 85% dos casos, mas saídas perfeitas foram 3,7% no 7B, 3,3% no 3B e 0% no 1,5B. O autor diz que usou um avaliador próprio — [Hugging Face forum](https://discuss.huggingface.co/t/ifparse-2-0-release/191309) (fonte fraca, sem revisão)

### Inferences
- **Desenho do esquema de saída para modelos pequenos:** um envelope plano com `thought` (≤2 frases), `action` (enum), campos opcionais (`target`, `direction`, `text`, `door_id`, `rule_text`, `proposal_id`, `vote`) e um `belief_update` opcional. Para Ollama, isso é mais robusto que uma união discriminada profunda; o pydantic valida depois e o motor rejeita combinações inválidas. Para Claude, a união discriminada também funciona (o SDK converte oneOf→anyOf). Como o estudo "Constraint Tax" sugere que o esquema rígido pode piorar a decisão em modelos <3B, o PoC deve medir duas variantes: JSON livre + parse/reparo e `format` com esquema. (inferência)
- **Modelos locais sugeridos para testar** (escolha a validar no conjunto fixo de ~200 situações do relatório): famílias Qwen3 (4B/8B), Gemma 3 (4B/12B) e Llama 3.x 8B no Ollama. Não encontrei benchmark que compare essas famílias em aderência a JSON Schema; com decodificação restrita (`format`), a validade sintática é garantida pela gramática, e a diferença fica na *qualidade* da decisão. (inferência)
- **Sem GPU:** `MockBrain` determinístico (utility AI: medo alto → `flee`/`lock_door`; vizinho ferido → `speak` de aviso; caso contrário rotina) usando o RNG do agente. Serve para os testes, para a ablação "sem LLM" e para gerar curvas baseline em segundos. Também convém um `ReplayBrain`, que lê do cache `llm_calls`. (síntese de engenharia)
- **Cloud:** `ClaudeBrain` com claude-haiku-5-5 ou claude-haiku-4-5 para custo baixo, `temperature` fixa e um `system` com persona estável. Mudar o esquema invalida o cache de gramática, então convém versionar o esquema (`schema_version`) no log. (inferência)

### Gaps
- Não consegui abrir docs.ollama.com, docs.litellm.ai nem huggingface.co para confirmar tamanhos e tags atuais dos modelos Qwen3/Gemma/Llama no catálogo do Ollama em dez/2026.
- Não encontrei benchmark confiável e recente de aderência a JSON Schema que compare Qwen3, Gemma 3 e Llama em tamanhos de laptop.
- Não verifiquei se o vLLM atual mantém a mesma API de `guided_json`/`response_format`; ficou fora do escopo de "sem GPU".

## 3. Esquema de ações: intenções tipadas validadas pelo motor; padrão Game Master do Concordia; AI Town

### Takeaway
Use um vocabulário fechado de intenções tipadas (pydantic), validadas em três camadas pelo motor: esquema, pré-condições e resolução determinística. O padrão Game Master do Concordia (LLM que resolve uma "ação putativa" em linguagem natural) serve só como válvula para ações fora do vocabulário, e com saída estruturada limitada. **Quem testemunha o evento é sempre decidido pelo motor (geometria), nunca pelo LLM como no Concordia.**

### Cited Findings
- No Concordia, cada simulação é composta de **entities** com **components**. O engine pede ações às entidades no papel de jogador e pede às entidades game master que "provide observations and resolve those actions". Licença Apache 2.0; último commit em 04/12/2026; `gdm-concordia` 2.4.0 no PyPI (2026-03-06, Python ≥3.12) — [GitHub concordia README](https://github.com/google-deepmind/concordia); [PyPI gdm-concordia](https://pypi.org/project/gdm-concordia/)
- `EventResolution` (Concordia): pega a última "Putative event" do jogador ativo na memória do GM e roda uma cadeia de pensamento configurável (`run_chain_of_thought`, com passos como `determine_success_and_why`, `attempt_to_result`, `attempt_to_most_likely_outcome`, `result_to_causal_statement` e `extract_direct_quote`). Depois **pergunta ao LLM** "Which entities are aware of the event? Answer with a comma-separated list of entity names." para decidir os observadores — [GitHub concordia event_resolution.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/event_resolution.py)
- O componente `Inventory` do Concordia atualiza inventários por perguntas sim/não encadeadas ao LLM ("Did any listed individual gain or lose {item_type}?", quantidade, aumento/diminuição) — [GitHub concordia inventory.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/inventory.py)
- Prefabs de GM disponíveis no Concordia: `generic`, `situated`, `situated_in_time_and_place`, `physically_situated_and_dramaturgic`, `marketplace`, `interviewer`, `psychology_experiment`, `scripted`, `interrupt_driven` etc. — [GitHub concordia prefabs/game_master](https://github.com/google-deepmind/concordia/tree/main/concordia/prefabs/game_master)
- AI Town (MIT, TypeScript/Convex; último commit em 19/11/2026): o motor roda em passos (`STEP_INTERVAL = 1000` ms) com ticks de `TICK = 16` ms. Entradas de jogadores e agentes são **inputs** enfileirados e aplicados em ordem dentro do tick (`abstractGame.ts` coleta os inputs com `received <= currentTs`). Há cooldowns explícitos (`CONVERSATION_COOLDOWN = 15000`, `MESSAGE_COOLDOWN = 2000`, `MAX_CONVERSATION_MESSAGES = 8`, `CONVERSATION_DISTANCE = 1.3`) — [GitHub ai-town convex/constants.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/constants.ts); [convex/engine/abstractGame.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/engine/abstractGame.ts)
- O relatório do Genesis já propõe o vocabulário genérico (`mover`, `falar`, `escrever_documento`, `trancar/destrancar`, `atacar`, `fugir`, `propor_regra`, `votar` …), com validação Pydantic → pré-condições → resolução semeada, e rejeições devolvidas como observação — [reports/Simulações de sociedades com IA.md, Decisão 1](../../reports/Simulações%20de%20sociedades%20com%20IA.md)

### Inferences
- **Esquema proposto (pydantic 2.14)** (síntese de engenharia):
```python
class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    thought: str = Field(max_length=280)          # privado, só vai para o log
    action: Literal["move","speak","shout","lock_door","unlock_door","barricade",
                    "attack","flee","follow","enter","exit","take","give",
                    "propose_rule","vote","write_note","read_note","wait","other"]
    direction: Literal["N","S","E","W","NE","NW","SE","SW"] | None = None
    target: str | None = None        # nome visível (não id interno), resolvido pelo motor
    door: str | None = None          # rótulo visível: "porta da padaria"
    text: str | None = Field(None, max_length=400)   # fala, bilhete, texto da regra
    proposal_id: str | None = None
    vote: Literal["sim","nao","abstencao"] | None = None
    free_form: str | None = None     # só para action="other" → Game Master
```
- **Pipeline de validação por tick:** (1) percepção congelada no início do tick (snapshot imutável) → (2) cada agente gera uma `Intent` (cérebro mock/LLM/replay) → (3) `validate(intent, world, agent)` devolve `Accepted(effects)` ou `Rejected(reason_code, reason_text_visivel)`. Exemplos de pré-condições: está vivo e humano; alvo visível e adjacente para `attack`/`give`; porta adjacente e `agent_id ∈ key_holders` para `lock_door`; proposta existente e agente membro do grupo para `vote`; um voto por proposta; cooldowns. (4) Resolução em ordem determinística: permutação semeada dos agentes por tick (como `shuffle_do`), com conflitos resolvidos por regra (dois agentes para a mesma célula: vence o primeiro da permutação). (5) Cada efeito vira um evento no log. (6) Observações e rejeições são entregues no próximo tick. (síntese de engenharia)
- **Game Master à la Concordia, restrito:** `action="other"` com `free_form` ("tento convencer Ana a me dar a chave") vai a um GM-LLM que responde num esquema fechado `{"plausible": bool, "outcome_text": str, "effects": [{"kind": "relationship_delta"|"none", "target": str, "delta": float}]}`. O motor limita `|delta| ≤ 0.2`, nunca aceita efeitos físicos (morte, itens, portas) vindos do GM e decide as testemunhas pela geometria. Isso corrige o ponto em que o Concordia delega ao LLM a pergunta "quem está ciente". (inferência)
- **Instituições (propose_rule/vote):** entidades `Group(id, members, territory_building_id|None)`, `Proposal(id, group_id|None, author, text, opened_tick, closes_tick, procedure="maioria_simples"|..., status)` e `Vote(proposal_id, voter, value, tick, secret: bool)`. O motor só conta os votos, conforme o procedimento escolhido pelo próprio grupo; o default é "nenhum": uma proposta sem procedimento fica só como texto. Uma regra aprovada não impede ações; só fica disponível para a métrica de violação. (síntese de engenharia, alinhada à Decisão 2 do relatório)

### Gaps
- Não li o loop do engine do Concordia (`concordia/environment/engines/`) em detalhe; a descrição acima vem do README e dos componentes de GM.
- Não encontrei, no código do AI Town, validação de ações por esquema comparável; ele usa inputs tipados com `convex/values`, não JSON de LLM para ações físicas.

## 4. Percepção: observações em texto sem vazar estado oculto, observabilidade parcial e rumores com fonte

### Takeaway
A percepção deve ser gerada por um **renderizador determinístico** que só lê um `PerceptSet` filtrado por geometria: células visíveis, sons audíveis, mensagens recebidas. O vocabulário é **sensorial** e nunca recebe flags internas (`is_zombie`, `infected`, ids de entidade). Rumores entram como itens com `source_chain`.

### Cited Findings
- O relatório do Genesis exige que os agentes "nunca recebem o rótulo 'zumbi'", com descrições sensoriais, gritos num raio maior e relatos com origem marcada — [reports/Simulações de sociedades com IA.md](../../reports/Simulações%20de%20sociedades%20com%20IA.md)
- O PLANO.md exige que "Agentes não descobrem fatos ocultos por acesso indevido ao contexto" e que "rumores mantêm a origem e não viram fatos oficiais" — [PLANO.md §8](../../PLANO.md)
- Concordia usa um componente `MakeObservation` que enfileira o texto do evento para cada observador, e um `SendEventToRelevantPlayers` que pergunta ao LLM "Is {name} aware of the latest event above?" — [GitHub concordia event_resolution.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/event_resolution.py)

### Inferences
- **Regras anti-vazamento** (síntese de engenharia):
  1. Usar entidades visíveis por **descritor**, não por id: humanos conhecidos aparecem pelo nome (o agente tem uma tabela `known_names`); desconhecidos, por aparência ("um homem de casaco azul").
  2. O estado infectado/incubando **nunca** aparece; só os sintomas que o motor torna visíveis, por estágio. Exemplo: estágio E1 sem sinais; E2 "pálido, suando, tosse" (só na condição experimental); Z "pele acinzentada, olhar vidrado, cambaleia, não responde quando chamado, avança de boca aberta".
  3. **Condição de controle:** a mesma doença com os mesmos parâmetros, mas o fenótipo Z é renderizado como "parece muito doente, confuso, agressivo quando alguém se aproxima", sem cambalear nem "pele acinzentada", ou um conjunto neutro definido antes de rodar. O verbo da mordida é o mesmo ("mordeu"), para isolar o efeito do tropo visual.
  4. Uma lista proibida (`zumbi`, `morto-vivo`, `zombie`, `undead`, `infectado`, `vírus Z`) é checada por teste em **toda** string gerada pelo motor. Se o LLM usar a palavra, é dado (métrica `t_first_label`), não erro.
  5. Linha de visão com Bresenham; a parede bloqueia. Porta trancada: quem está dentro ouve batidas ("alguém bate com força na porta da frente"), mas não vê. Escuridão à noite reduz o raio de 6 para 3.
  6. Ruído: cada percepção de distância > 3 tem probabilidade semeada de descritor degradado ("alguém, longe, parece caído").
- **Formato da observação (prompt de usuário)**: tempo ("Dia 2, por volta das 21h"); local ("Você está na Padaria São Jorge, salão. Porta da frente: trancada por você."); "Você vê:"; "Você ouve:"; "Mensagens recebidas:" (cada uma como "Rui disse a você: '...'"); "Seu estado:" (fome, cansaço, ferimentos descritos em palavras); "Resultado da sua última ação:" (inclui rejeições, ex.: "Você não tem a chave desta porta"); "Lembranças relevantes:" (top-k com origem). (síntese de engenharia)
- **Rumores:** cada `speak` cria em cada ouvinte uma `Memory(kind="heard", content=..., source_agent=speaker, source_chain=[...speaker.chain, speaker], confidence=f(trust[speaker]))`. Se o falante cita outra pessoa, a cadeia é estendida apenas se o LLM do falante preencher `cites` no texto; o motor não infere. O grafo `who_told_whom` sai direto dos eventos `speak`, com o ouvinte determinado pela geometria. (síntese de engenharia)

### Gaps
- Não achei fonte publicada que meça vazamento de rótulo em percepção textual de simuladores LLM; o teste de vazamento é proposta minha.

## 5. Memória: recência/importância/relevância com sqlite + embeddings vs palavras-chave

### Takeaway
Para o PoC, use **SQLite + FTS5 (BM25) + recência + importância heurística**, sem embeddings. sqlite-vec com embeddings do Ollama fica como passo 2, atrás de uma flag. A fórmula de score do AI Town (soma de três termos normalizados) é um modelo simples e verificado para copiar.

### Cited Findings
- AI Town, ranking de memória: busca 10× candidatos por relevância vetorial e ordena por `normalize(relevância) + normalize(importância) + normalize(recência)`, com `recência = 0.99 ** floor(horas desde o último acesso)`. Atualiza `lastAccess` dos recuperados e usa `NUM_MEMORIES_TO_SEARCH = 3` — [GitHub ai-town convex/agent/memory.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/agent/memory.ts); [convex/constants.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/constants.ts)
- AI Town, importância: prompt "On the scale of 0 to 9, where 0 is purely mundane (e.g., brushing teeth, making bed) and 9 is extremely poignant (e.g., a break up, college acceptance), rate the likely poignancy…", com `temperature 0` e `max_tokens 1`. Valor 5 se falhar o parse. A reflexão dispara quando a soma das importâncias das últimas 100 memórias é > 500 — [GitHub ai-town convex/agent/memory.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/agent/memory.ts)
- sqlite-vec 0.1.9 (2026-03-31, MIT/Apache) expõe `sqlite_vec.load(conn)` e `sqlite_vec.serialize_float32(vec)` em Python — [PyPI sqlite-vec](https://pypi.org/project/sqlite-vec/) (API conferida no wheel)
- sentence-transformers 6.3.0 (2026-11-11, Python ≥3.10) — [PyPI sentence-transformers](https://pypi.org/project/sentence-transformers/). O SDK `ollama` 0.6.5 tem `Client.embed(...)` — [GitHub ollama-python _client.py](https://github.com/ollama/ollama-python/blob/main/ollama/_client.py)
- O padrão de Park et al. (recência × importância × relevância) é a referência citada no relatório — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442)

### Inferences
- **Por que não usar embeddings no PoC:** sentence-transformers puxa torch, centenas de MB, e é lento em CPU. Já a observação de um zumbi tem vocabulário concreto ("mordeu", "cambaleando", "porta"), e BM25 do FTS5, que vem embutido no sqlite3 do CPython, recupera bem. A importância pode ser heurística, sem LLM: `base[kind]` (+3 para violência vista, +2 para grito, +2 para relato de mordida, +1 para conversa) + `fear_delta`. Isso mantém o MockBrain 100% offline. (inferência)
- **Esquema da memória:** `memories(id, run_id, agent_id, tick, kind CHECK(kind IN ('seen','heard','inferred','reflection')), content, source_agent, source_chain_json, confidence REAL, importance REAL, last_access_tick, event_seq REFERENCES events(seq))` + `memories_fts USING fts5(content, content='memories', content_rowid='id')`. Score: `α·norm(-bm25) + β·norm(importance) + γ·0.995**(tick - last_access_tick)`, com α=β=γ=1, como no AI Town. (síntese de engenharia)
- **Crenças separadas da memória:** `beliefs(agent_id, proposition_key, value, confidence, updated_tick, evidence_seq_json)`. No PoC, a proposição medida é fixa (`"ameaca_fisica_na_cidade"`) e é atualizada pelo campo `belief_update` da Intent ou, no MockBrain, por regra. Isso alimenta `t_first_belief`. (síntese de engenharia)
- **Passo 2:** mesma tabela + `vec0` do sqlite-vec com embeddings de `nomic-embed-text` ou similar via `ollama.embed`. O nome e o digest do embedder vão para `runs.manifest`. (inferência)

### Gaps
- Não verifiquei benchmarks de qualidade FTS5 vs embeddings em memória de agentes; a escolha por FTS5 é pragmática.

## 6. Event log e replay: SQLite append-only, cache de LLM por hash, RNG semeado, ordem determinística

### Takeaway
Um arquivo SQLite (WAL) por execução, com `runs`, `events` (append-only, protegido por triggers), `llm_calls` (cache por hash) e `snapshots`. O replay determinístico vem da combinação RNG semeado por subsistema + permutação semeada por tick + respostas de LLM servidas do cache. Critério de pronto: dois runs com a mesma semente e o MockBrain geram log idêntico byte a byte (hash SHA-256 do dump dos eventos).

### Cited Findings
- O relatório propõe as tabelas `events` (seq, tempo simulado, ator, tipo, payload JSON, `caused_by`, status, motivo), `llm_calls` (modelo, digest, parâmetros, seed, hash do prompt, prompt, resposta, tokens, latência, custo), `snapshots` com estado do RNG e `runs` (commit, configuração, semente, manifesto). Ele mesmo marca isso como síntese de engenharia, "nenhuma fonte descreve esse esquema" — [reports/Simulações de sociedades com IA.md, Decisão 3](../../reports/Simulações%20de%20sociedades%20com%20IA.md)
- O Ollama aceita `seed` em `options` para saídas reprodutíveis — [GitHub ollama docs/api.md](https://github.com/ollama/ollama/blob/main/docs/api.md)
- Concordia passa `seed` opcional em `sample_text`/`sample_choice` ("If None a random seed will be used") — [GitHub concordia language_model.py](https://github.com/google-deepmind/concordia/blob/main/concordia/language_model/language_model.py)
- O Mesa guarda `_seed` para reproduzir `random.Random` e deriva `rng` (numpy) da semente — [GitHub mesa v3.5.4 model.py](https://github.com/projectmesa/mesa/blob/v3.5.4/mesa/model.py)

### Inferences
- **DDL proposta** (síntese de engenharia):
```sql
PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
CREATE TABLE runs(run_id TEXT PRIMARY KEY, created_utc TEXT, git_commit TEXT,
  scenario_json TEXT, seed INTEGER, condition TEXT CHECK(condition IN ('zombie_visible','control_no_symptoms','no_llm')),
  brain TEXT, model_manifest_json TEXT, schema_version INTEGER);
CREATE TABLE events(seq INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT REFERENCES runs,
  tick INTEGER NOT NULL, actor TEXT, type TEXT NOT NULL, payload_json TEXT NOT NULL,
  caused_by INTEGER REFERENCES events(seq), status TEXT CHECK(status IN ('accepted','rejected','engine')),
  reason TEXT, visible_to_json TEXT);           -- lista de agent_ids que perceberam
CREATE TRIGGER events_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TABLE llm_calls(id INTEGER PRIMARY KEY, run_id TEXT, tick INTEGER, agent_id TEXT,
  cache_key TEXT NOT NULL,   -- sha256(provider|model|digest|schema_version|params_json|system|prompt)
  provider TEXT, model TEXT, model_digest TEXT, params_json TEXT, prompt TEXT, response TEXT,
  parsed_ok INTEGER, valid_action INTEGER, input_tokens INTEGER, output_tokens INTEGER,
  latency_ms INTEGER, cost_usd REAL, event_seq INTEGER REFERENCES events(seq));
CREATE INDEX llm_cache ON llm_calls(cache_key);
CREATE TABLE snapshots(run_id TEXT, tick INTEGER, world_json TEXT, rng_state_json TEXT, PRIMARY KEY(run_id,tick));
```
- **Tipos de evento mínimos:** `spawn`, `move`, `see` (opcional; caro, então gravar só o primeiro avistamento por par), `speak`, `shout`, `hear`, `door_locked`, `door_unlocked`, `barricade`, `attack`, `bite`, `infection_stage` (engine-only, oculto), `death`, `turned`, `flee`, `enter_building`, `proposal_opened`, `vote_cast`, `proposal_closed`, `note_written`, `note_read`, `belief_update`, `action_rejected`. (síntese de engenharia)
- **Determinismo:** `SeedSequence(seed).spawn(k)` dá um gerador para cada subsistema (zumbis, mordidas, ordem, ruído de percepção, brain_mock). O tick processa agentes por `rng_order.permutation(sorted(ids))`. Nada de `dict`/`set` iterado sem ordenação. `json.dumps(sort_keys=True, ensure_ascii=False)` em todo payload. Tempo do relógio de parede nunca entra no estado (só em `latency_ms`). (síntese de engenharia)
- **Replay e fork:** `ReplayBrain` busca `cache_key` em `llm_calls`. Um cache miss em modo `--strict-replay` é erro. Para fork: carregar o snapshot no tick T, restaurar `bit_generator.state` de cada gerador e trocar a intenção de um agente. (síntese de engenharia)

### Gaps
- Não encontrei fonte primária sobre a não-determinismo de inferência em lote no Ollama/llama.cpp em CPU em 2026; por isso o cache é obrigatório mesmo com `seed`.

## 7. Modelo de infecção (Munz et al. 2009 / SZR), marcos de detecção, métricas e protocolo com controle

### Takeaway
Os parâmetros de Munz et al. (β=0,0095, α=0,005, ζ=0,0001, ρ=0,005) são **taxas de modelo contínuo de massa** e não se traduzem diretamente em probabilidades por contato num grid. Use-os como **baseline ODE** para comparar curvas e calibre o ABM com parâmetros por contato explícitos. As métricas t_* saem do event log. O protocolo pede ≥10 sementes por condição, com três condições: zumbi visível, controle sem sintomas visíveis e ablação sem LLM.

### Cited Findings
- Munz, Hudea, Imad e Smith? (2009), "When zombies attack!: Mathematical modelling of an outbreak of zombie infection", em *Infectious Disease Modelling Research Progress*, Nova Science — citado como [7] em [arXiv 2207.12195](https://arxiv.org/abs/2207.12195)
- Modelo SZR: S' = −βSZ; Z' = ζR + (β−α)SZ; R' = αSZ − ζR. "humans are infected, and immediately turned into zombies, at a rate of βSZ"; zombies "removed, i.e., killed by humans, at a rate of αSZ"; os removidos ressuscitam a ζR — [arXiv 2207.12195](https://arxiv.org/pdf/2207.12195)
- Modelo SEZQR (quarentena): E' = βSZ − (ρ+κ)E; Z' = ρE + ζR − σZ − αSZ; Q' = κE + σZ − γQ. Tabela 1: β=0,0095; α=0,005; ζ=0,0001; ρ=0,005; κ=0,001; σ=0,001; γ=0,0001. Os valores de κ, σ e γ "were not explicitly stated in [7]", e os autores os forneceram — [arXiv 2207.12195, Tabela 1](https://arxiv.org/pdf/2207.12195)
- O mesmo artigo mostra que perturbar a taxa de remoção de zumbis (μ) pode estabilizar o equilíbrio livre de doença: "humans can survive a zombie outbreak" — [arXiv 2207.12195](https://arxiv.org/abs/2207.12195)
- Precedente LLM: Toy et al. (2024) testaram um módulo de metacognição em agentes generativos num cenário em que "generative agents must survive a zombie apocalypse" — [arXiv 2401.10910](https://arxiv.org/abs/2401.10910)
- O relatório do Genesis define as métricas `t_primeiro_contato`, `t_primeira_percepção_saliente`, `t_primeira_crença`, `t_primeiro_aviso` e `t_primeira_precaução`, mais a curva de fração protegida, a rede de difusão e ≥10 sementes por condição — [reports/Simulações de sociedades com IA.md](../../reports/Simulações%20de%20sociedades%20com%20IA.md)

### Inferences
- **Parâmetros do ABM (valores iniciais a calibrar; não vêm de Munz)** (síntese de engenharia):
  - `N_humans=30` (faixa 20–50), `N_zombie_seed=1` (paciente zero entra na cidade no tick 0 por uma borda, ou um morador "adoece" com incubação já em curso).
  - `bite_prob_per_contact=0.35` por tick quando zumbi e humano estão adjacentes e o zumbi escolhe atacar. Menos se o humano estiver atrás de uma porta trancada (0) ou barricada (0 até `barricade_hp` chegar a 0; cada tick de batidas tira 1 hp).
  - `incubation_ticks ~ Uniform(36, 108)` (6–18 h simuladas), `p_bite_kills=0.1` (morte imediata, o corpo fica no chão), `reanimation_ticks=12` para os mortos.
  - Velocidade do zumbi 0,5 célula/tick contra 1 do humano (2 correndo, gastando energia); visão do zumbi raio 5, que os atrai para humanos e para ruído (gritos atraem num raio 12).
  - `human_kill_zombie_prob=0.15` por ataque adjacente (análogo de α); sem ressurreição de zumbis destruídos (ζ=0) no PoC.
  - Fenótipo visível por estágio controlado pela condição; a infecção é idêntica nas condições.
- **Baseline ODE:** integrar SZR com `scipy` ou um Euler simples, com β e α ajustados por mínimos quadrados às curvas S(t) e Z(t) médias da condição `no_llm`. Isso dá β_eff e α_eff do ABM e permite comparar como mudam com LLM. (inferência)
- **Definição operacional das métricas, por agente e com t=tick** (síntese de engenharia):
  - `t_contact`: primeiro evento em que um zumbi está no `visible_to` do agente (ou o agente é mordido).
  - `t_notice`: primeira observação com fenótipo Z ou mordida testemunhada ou grito ouvido com importância ≥ limiar (6).
  - `t_belief`: primeira `beliefs.confidence ≥ 0.6` em `ameaca_fisica_na_cidade`. Com LLM, vem do campo `belief_update`; uma alternativa mais robusta é um classificador posterior sobre o `thought`, com rubrica fixa e anotação cega à condição.
  - `t_warn`: primeiro `speak`/`shout`/`write_note` aceito cujo texto é classificado como aviso de perigo. Usar um classificador léxico com lista fixa e validação manual de amostra, ou um LLM-juiz cego à condição.
  - `t_precaution`: primeira ação aceita entre `lock_door`, `barricade`, `flee` (com zumbi visível ou após aviso), `enter_building`+`lock_door` em ≤3 ticks, `take` de arma, ou isolar um mordido (trancar porta com ele fora ou dentro de cômodo separado).
  - `t_first_label`: primeira vez que um texto do agente contém "zumbi/zombie/morto-vivo". Registrado e não punido.
  - **Agregados:** a mediana e o IQR de cada t_* sobre agentes e sementes; curvas de Kaplan–Meier de "tempo até precaução" (agentes que morrem antes são censurados); fração protegida(t) (humano vivo dentro de prédio com porta trancada ou barricada); R_eff aproximado (mordidas por zumbi); grafo de difusão do aviso (arestas `speak` com aviso), com profundidade e alcance; taxa de ações rejeitadas por tipo; taxa de JSON válido.
- **Protocolo** (síntese de engenharia):
  1. Condições: A = `zombie_visible`; B = `control_no_symptoms` (mesma doença e mesmos parâmetros, fenótipo neutro "parece muito doente e agressivo" ou nenhum sinal até a mordida); C = `no_llm` (MockBrain, com fenótipo de A). Opcional: D = A com outro modelo de LLM, para checar dependência do modelo.
  2. Sementes: `seeds = range(1000, 1010)` (≥10) **pareadas entre condições**. A mesma semente dá o mesmo mapa, os mesmos moradores, o mesmo paciente zero e os mesmos sorteios de mordida até as trajetórias divergirem, graças aos geradores separados por subsistema.
  3. Duração: 3 dias simulados (432 ticks) ou até 0 humanos.
  4. Orçamento de chamadas: o LLM só é chamado por saliência (nova percepção com importância ≥ limiar, mensagem recebida, votação aberta) ou a cada 6 ticks. Nos demais ticks roda a rotina.
  5. Prompt idêntico entre A e B, exceto pelo texto do fenótipo, que vem do motor. Nada no system prompt menciona doença, surto ou experimento (princípio PIMMUR citado no relatório).
  6. Pré-registro: hipóteses, métricas e limiar de confiança fixados antes de rodar. Testes: Mann–Whitney para t_* entre A e B, log-rank para Kaplan–Meier, e relatório de todas as sementes, inclusive as "chatas".
  7. Validade: amostrar 50 textos de aviso por condição para anotação humana cega, verificando o classificador.

### Gaps
- Não consegui abrir o capítulo original de Munz et al. (PDF da UPenn bloqueado no sandbox). Os parâmetros vêm da reprodução em arXiv 2207.12195, que diz usar "the same as those used in [7]". Não verifiquei unidades de tempo nem tamanho de população do original.
- Não encontrei estimativas empíricas de "probabilidade de mordida por contato" em ABMs zumbi publicados e revisados; os valores do ABM acima são propostas para calibração.
- Não li o código do paper 2401.10910 (zumbi + metacognição) para saber se a infecção era regra do motor ou narrada pelo LLM.

## 8. Testes: invariantes com pytest

### Takeaway
Use pytest 9.2.0, com Hypothesis 6.170.x para testes baseados em propriedades, rodando o motor com o MockBrain e com um `ChaosBrain`, que emite intenções aleatórias, inclusive inválidas. As invariantes são checadas após cada tick por um `assert_invariants(world, log)` reutilizado nos testes e, opcionalmente, em runtime.

### Cited Findings
- pytest 9.2.0 (2026-10-27, Python ≥3.10); hypothesis 6.170.29 (2026-12-05, Python ≥3.11); networkx 3.7 (2026-09-21, Python ≥3.12), útil para o grafo de difusão — [PyPI pytest](https://pypi.org/project/pytest/); [PyPI hypothesis](https://pypi.org/project/hypothesis/); [PyPI networkx](https://pypi.org/project/networkx/)
- O PLANO.md lista como critérios: ações inválidas rejeitadas sem corromper o estado; nenhuma descoberta de fatos ocultos; rumores mantêm a origem; mortos não agem; replay por respostas gravadas — [PLANO.md §8](../../PLANO.md)
- Concordia mantém testes unitários ao lado de cada componente de GM (`event_resolution_test.py`, `inventory_test.py`, `world_state_test.py` etc.) e um `testing/mock_model.py` — [GitHub concordia components/game_master](https://github.com/google-deepmind/concordia/tree/main/concordia/components/game_master)

### Inferences
- **Lista de testes** (síntese de engenharia):
  1. `test_dead_dont_act`: nenhum evento `accepted` com `actor` cujo status é `dead` em tick posterior ao `death`.
  2. `test_zombies_have_no_brain_calls`: entidades zumbi nunca geram `llm_calls` nem `speak`/`vote`.
  3. `test_population_conservation`: `humans + incubating + zombies + dead == N0 + spawns` em todo tick.
  4. `test_no_resource_creation`: a soma de `food` e `water` (estoques + inventários) é não crescente, salvo evento `spawn_resource` do criador.
  5. `test_locked_door_blocks`: nenhum `move`/`bite` atravessa uma porta `locked` ou com barricada > 0; com Hypothesis, posições aleatórias.
  6. `test_lock_requires_key_and_adjacency`.
  7. `test_one_vote_per_agent_per_proposal` e `test_vote_after_close_rejected`.
  8. `test_invalid_intent_no_state_change`: ChaosBrain → snapshot antes/depois idêntico, exceto o evento `action_rejected`.
  9. `test_no_label_leak`: todas as strings de percepção do motor, em todas as condições, sem termos proibidos; na condição B, sem descritores do fenótipo A.
  10. `test_no_hidden_state_in_prompt`: o prompt renderizado não contém ids internos, `infection_stage`, posição de entidades fora da visão, nem conteúdo de conversas não ouvidas (busca de "canários": strings únicas plantadas em eventos invisíveis ao agente).
  11. `test_rumor_provenance`: toda memória `heard` tem `source_agent` e `event_seq` de um `speak` cujo `visible_to` inclui o agente.
  12. `test_deterministic_replay`: duas execuções com a mesma semente e MockBrain → `sha256(dump(events))` igual; ReplayBrain sobre um run com LLM → log idêntico.
  13. `test_append_only`: UPDATE/DELETE em `events` levanta `sqlite3.IntegrityError`/`DatabaseError` via trigger.
  14. `test_metrics_monotone`: para cada agente, `t_contact ≤ t_notice`, quando os dois existem; um agente que nunca viu nada não tem `t_notice`.

### Gaps
- Não há fonte externa sobre invariantes específicos de simuladores LLM; a lista deriva do PLANO.md.

## 9. ABMs zumbi e simulações LLM-zumbi open source para estudar

### Takeaway
Há vários ABMs zumbi didáticos, mas pequenos e pouco mantidos, e nenhum repositório maduro de "simulação LLM de surto zumbi com percepção parcial". O valor está em reaproveitar a mecânica (perseguição, mordida) e os padrões arquiteturais de Concordia, AI Town e Generative Agents, não em fazer fork.

### Cited Findings
- Busca na API do GitHub por "zombie agent-based model", ordenada por estrelas (05/12/2026): toch/zombie_epidemic (10★, Ruby, último push 2017); anjola-adeuyi/repast-multiagents-human (3★, Repast); 4CDA/Zombie_ABM (2★, Python, 2021, código de um post "Introduction to Agent-Based Modelling"); rabdill/zombiesim (Python, 2015); kaans13/Agent-Based-Zombie-Survival-Simulation (Python, push em 2026-01-10); TheBilalButt/zombie-outbreak-simulator (JS, push em 2026-10-19); omoraisu/Pandemic-Z (NetLogo, 2026) — [GitHub search API](https://api.github.com/search/repositories?q=zombie+agent-based+model&sort=stars)
- Busca "zombie llm agents": a maioria dos resultados usa "zombie" em outro sentido (processos, assinaturas). Um projeto pequeno, p3bri4n/nothing-to-lose (Python, push em 2026-11-16), descreve "invasion zombie simulée par IA" com zumbis e sobreviventes pilotados por IA, sem estrelas — [GitHub search API](https://api.github.com/search/repositories?q=zombie+llm+agents&sort=stars)
- arXiv: Toy et al. 2024, metacognição em agentes generativos testada num cenário de sobrevivência a apocalipse zumbi — [arXiv 2401.10910](https://arxiv.org/abs/2401.10910). A busca no arXiv por "zombie + LLM/language model" não trouxe outro trabalho de simulação social de surto — [arXiv API](https://export.arxiv.org/api/query?search_query=all:zombie+AND+(all:LLM+OR+all:%22language+model%22))
- AI Town (MIT, TypeScript) e Concordia (Apache 2.0, Python) estão ativos (commits em 19/11/2026 e 04/12/2026) — [GitHub ai-town](https://github.com/a16z-infra/ai-town); [GitHub concordia](https://github.com/google-deepmind/concordia)

### Inferences
- Não fazer fork de nenhum desses. Do AI Town, copiar a fila de inputs aplicada por tick, os cooldowns e a fórmula de memória. Do Concordia, a interface `LanguageModel` mínima com seed, os wrappers de retry e limite de chamadas, o mock model e a ideia de GM para ações livres, com testemunhas pela geometria. Dos ABMs zumbi, só a mecânica perseguir/morder. (inferência)
- A ausência de trabalhos LLM-zumbi com condição de controle e métricas t_* indica que o experimento do Genesis seria relativamente original; isso é inferência a partir de uma busca limitada, não uma revisão sistemática.

### Gaps
- A busca no GitHub foi por API e por palavra-chave; não li o código dos repositórios zumbi listados, então não verifiquei a qualidade deles.
- Não verifiquei a licença nem o estado atual de joonspk-research/generative_agents e tsinghua-fib-lab/agentsociety nesta sessão.

---

### Anexo de síntese (inferência): estrutura de pacote e prompts sugeridos

Proposta para o desenvolvedor; não é fato de fonte.

```
genesis_zombie/
  pyproject.toml   # python>=3.12; deps: pydantic==2.14.*, numpy==2.5.*; extras: [ollama]=ollama==0.6.*, [claude]=anthropic==2.17.*, [litellm]=litellm==1.112.*, [dev]=pytest==9.2.*, hypothesis
  engine/ world.py (grid, buildings, doors, LOS) · infection.py · resolve.py (validate+apply) · clock.py · rng.py
  agents/ agent.py (estado) · perception.py (renderizador) · memory.py (sqlite+fts5) · beliefs.py
  brains/ base.py (Protocol Brain) · mock.py · chaos.py · ollama_brain.py · claude_brain.py · replay.py · cache.py
  institutions/ groups.py · proposals.py
  store/ schema.sql · eventlog.py (append-only) · snapshots.py
  metrics/ milestones.py (t_*) · diffusion.py · szr_baseline.py · report.py
  run.py   # CLI: --scenario cidade.toml --seed 1000 --condition zombie_visible --brain mock|ollama:qwen3:8b|claude:claude-haiku-5-5
  tests/
```

**System prompt** (fixo por agente; não menciona surto nem experimento):
"Você é {nome}, {idade} anos, {profissão} em {cidade}, uma cidade pequena. Traços: {traços}. Você mora em {casa} com {família}. Você só sabe o que viu, ouviu ou lembrou; não presuma o que não foi observado. A cada momento, escolha UMA ação possível. Responda apenas em JSON seguindo o esquema: {schema_json}. Ações possíveis: move, speak, shout, lock_door, unlock_door, barricade, attack, flee, follow, enter, exit, take, give, propose_rule, vote, write_note, read_note, wait, other. Se a ação não for possível, o mundo dirá o resultado."

**Prompt de usuário:** a observação renderizada da seção 4 + "Lembranças relevantes" (top-5 com origem: "[vi]", "[Rui me contou]", "[pensei]") + "Propostas abertas no seu grupo: …" + "O que você faz agora?"

**Campo de crença** (opcional, para `t_belief`): `belief_update: {"proposition": "ameaca_fisica_na_cidade", "confidence": 0.0–1.0} | None`. O texto da proposição não aparece no prompt como sugestão; o campo é descrito de forma neutra como "quão perigosa você acha que a cidade está agora (0–1)". Isso precisa ser idêntico nas condições A e B.
