# Fontes primárias desmontam a vitrine e orientam o Genesis

**Resposta curta, agora verificada:** as simulações de sociedades com IA que publicam método são **híbridas**. Um motor guarda os fatos. Regras ou modelagem baseada em agentes (ABM) cuidam da rotina. Modelos de linguagem (LLMs) entram nas decisões sociais. Um log grava quem fez o quê. E a "emergência" quase sempre acontece **dentro de um palco preparado** pelos pesquisadores. A leitura dos artigos completos e do código confirmou isso e corrigiu vários números do relatório anterior. O Project Sid tirou seus resultados de cultura de **uma única simulação de 500 agentes**, porque as execuções com mais de 1.000 agentes deixaram agentes "esporadicamente sem resposta". Os experimentos do AgentSociety usaram **100 a 1.000 agentes**, não 10 mil. O Emergence World aprova propostas com um **limiar fixo de 70%**. No código do Smallville, os pesos de memória não são os do artigo. Sobre o canal **Mini Sociedade**, coletamos a lista completa de vídeos (**28 vídeos longos e 27 Shorts**, incluindo "I released 1 zombie into a city of 5,000 people…") e transcrevemos dois vídeos. Elas mostram um **roteiro de molde fixo**, números exatos sem nenhum log ou gráfico e uma moeda que troca de "pesos" para "reais" no meio do vídeo. O veredito, com confiança média (cerca de 60–70%), é **"storytelling assistido por LLM com moldura de simulação"**. Uma ABM real narrada fielmente fica em cerca de 15–20%. **Os vídeos do zumbi e das leis não puderam ser transcritos**, porque o YouTube bloqueou o acesso automatizado. Esses detalhes continuam **sem verificação**, e o usuário pode assisti-los e nos passar o que viu. Para o Genesis, a conclusão é a mesma do relatório anterior, agora com base mais sólida: **liberdade máxima vem de primitivas genéricas validadas por um motor que é a única autoridade sobre os fatos**. A Seção 6 traz um plano concreto para a prova de conceito (PoC) do zumbi em Python: núcleo próprio, Pydantic 2.14, SQLite append-only, MockBrain/Ollama/Claude, três condições experimentais e 14 testes de invariantes.

> **Como ler este relatório.** As notas desta rodada foram feitas em 5/12/2026. Desta vez **arxiv.org e github.com (via `git clone`) estavam acessíveis**: os PDFs foram lidos em texto completo com `pdftotext` e o código foi lido nos repositórios. Ficaram bloqueados youtube.com (depois de um primeiro acesso parcial), PubMed, deepmind.google, math.upenn.edu e as páginas de documentação de Ollama, LiteLLM e Mesa. Marcações usadas: **[confirmado]** = lido na fonte primária (artigo completo, código ou dado bruto); **[inferência]** = conclusão nossa que nenhuma fonte afirma; **[não verificado]** = continua sem confirmação primária. Propostas de engenharia para o Genesis são sempre **[inferência]**, mesmo quando não marcadas.

## Mini Sociedade: 55 vídeos catalogados, dois transcritos, zumbi ainda às escuras

### O que está confirmado sobre o canal

No começo da sessão o YouTube respondeu, e o `yt-dlp` trouxe as abas /videos e /shorts completas. **[confirmado]** Em 5/12/2026, o canal @MiniSociedade tinha **5.680 inscritos, 28 vídeos longos e 27 Shorts** ([YouTube](https://www.youtube.com/@MiniSociedade/videos)). Todos os vídeos longos têm entre **11:42 e 13:37** de duração. O de maior sucesso, de longe, é o do tsunami, com cerca de **1,2 milhão de views**. Os outros ficam entre 1,4 mil e 238 mil. A descrição do canal diz, literalmente: "coloco centenas de pessoas virtuais lá dentro e mudo uma regra do mundo… Nada é roteirizado. Cada pessoa tem personalidade, habilidades, fome, medo e ambição… Depois rodo 10 simulações e mostro a média, sem esconder as que deram diferente". Ela **não traz nenhum link** (Patreon, Discord, GitHub, redes sociais) e **não cita nenhuma ferramenta** ([YouTube](https://www.youtube.com/@MiniSociedade)). Duas buscas na web não acharam cobertura externa, entrevista nem repositório.

Os vídeos que interessam ao pedido existem e foram identificados ([YouTube /videos](https://www.youtube.com/@MiniSociedade/videos); [/shorts](https://www.youtube.com/@MiniSociedade/shorts)):

| Tema | ID | Título (como o YouTube devolveu) | Duração | Views |
|---|---|---|---|---|
| Zumbi | EoSgkw8ztMk | I released 1 zombie into a city of 5,000 people to see what happens | 12:03 | ~98 mil |
| Zumbi (Short) | _uS0uZT0RDQ | Soltei um infectado em uma cidade de 5000 pessoas | — | — |
| Tsunami (citado no PLANO.md) | 79-zWaThCFg | I Warned 1,000 People: The Tsunami Arrives in 50 Years | 12:28 | ~1,2 mi |
| Espaço fechado | AVLwqDy4PgI | I Trapped 1,000 People in a Mall for 10 Years | 12:25 | ~29 mil |
| Prédio fechado | no_8g7DU-ak | I gave everything to 8 people in a closed building: Universe 25 with humans | 12:24 | ~20 mil |
| Sem leis | TwZK6e_fdB8 | Coloquei 100 pessoas em uma ilha sem leis e foi isso o que aconteceu | 13:37 | ~75 mil |
| Água (transcrito) | 4B_Py4L0mYQ | I warned 1,000 people: The city's water is going to run out | 12:05 | ~41 mil |
| Moeda (transcrito) | CnbkF8r9Upo | I created a city where money MELTS every week | 12:49 | ~8,7 mil |

Os outros temas mostram a amplitude do catálogo: segregação, meteoro, "uma IA governou uma cidade por 100 anos", pirâmide financeira, salários públicos, venda de anos de vida, apostas, cidade sem celular (238 mil views), CLT contra PJ, salário mínimo de R$10.000, seita, homens contra mulheres numa ilha e GTA 6 ([YouTube /videos](https://www.youtube.com/@MiniSociedade/videos)). Os títulos mais antigos voltaram só em português e os mais novos em inglês. **[inferência]** Isso sugere títulos multilíngues e talvez dublagem automática a partir de certo ponto. As faixas de áudio não foram verificadas.

### O que as duas transcrições revelam

**[confirmado]** As legendas "pt" dos vídeos da água e da moeda que derrete **não citam nenhuma ferramenta, motor, linguagem ou LLM**. O método aparece só em frases genéricas que se repetem. No vídeo da água: "Eu não agendei quem crê, quem salva, ou por quem Cada um vota. Cada pessoa decide de acordo com Sua personalidade. E eu executei isso 10 vezes" ([YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)). O erro "agendei" no lugar de "programei" é da legenda. A estrutura é sempre a mesma. Há uma cidade avisada e uma **"cidade gêmea"** de controle. Aparecem personagens com nome e idade ("Teresa, de 36 anos. engenheiro…", "Lívia, de 9 anos… mora em um barraco") e uma linha do tempo com anos exatos (cano rompe em 2036, seca em 2040). O resultado vem agregado: a cidade não avisada "secou… em oito" de dez execuções, com "quase nove mortos em média", e no décimo caso "23 morreram". A crença no aviso "começou em 70% e chegou a média de 1%" ([YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)). O vídeo da moeda segue o mesmo molde: 1.000 pessoas, o dinheiro "perde 5% semana", 10 execuções e uma cidade gêmea. Os números são exatos ("936.000 pesos estão desaparecendo", "juros… 188%", "Apenas 162.000 foram desviados"). E há uma **inconsistência interna**: a moeda é "pesos" na primeira metade e "reais" no final ("pão a quase 14 reais") ([YouTube CnbkF8r9Upo](https://www.youtube.com/watch?v=CnbkF8r9Upo)).

### Veredito com grau de confiança

**[inferência, confiança média]** O conjunto aponta para **narrativa produzida com molde fixo e provavelmente escrita com ajuda de LLM, apoiada em premissas de simulação**. A favor de existir algum modelo por trás: os resultados vêm com variação entre execuções ("o décimo foi o mais trágico", um teste extra com cinco cidades por perfil de prefeito). Isso é coerente com um processo estocástico, mas também é fácil de inventar. Contra uma simulação emergente genuína, pesam vários pontos. O molde do roteiro é idêntico entre vídeos: gancho → "Funciona assim" → "Eu não programei…" → caso real → três personagens com idade → números exatos → "e as outras nove cidades" → média → "a próxima simulação vai ser ainda mais louca". As durações são quase iguais. Os arcos de personagem são literariamente redondos. Nenhum gráfico, log, CSV ou código é mostrado. A moeda troca de nome. E o volume de temas complexos em pouco tempo é alto. O custo reforça a dúvida. Se cada um dos 1.000 habitantes fosse um agente LLM, ao preço do rerun barato do Smallville (cerca de US$0,74 por agente por dia simulado com gpt-3.5-turbo; [GitHub drudilorenzo](https://github.com/drudilorenzo/generative_agents)), **uma única execução de 10 anos custaria na casa de US$2,7 milhões, e dez execuções por vídeo, dezenas de milhões**. É uma conta de ordem de grandeza **[inferência]**, mas ela descarta "1.000 agentes 100% LLM por décadas" para um canal desse porte. As probabilidades que propomos são: **storytelling assistido por LLM com moldura de simulação, cerca de 60–70%**; **ABM real com narração fiel, cerca de 15–20%**; o restante cobre híbridos, como um modelo numérico simples gerando alguns números que um LLM depois roteiriza.

Há uma nuance importante para o pedido original. A descrição fala em "centenas" de pessoas. Os títulos falam em 1.000 a 5.000 pessoas, e uma "IA governou uma cidade" ou "rastreei uma IA até ela descobrir que vive numa simulação". **[inferência]** O "o criador sabe quem fez cada lei" pode ser simplesmente o roteirista escrevendo a cena. Nada nas transcrições indica um log de autoria consultável.

### O que continua sem verificação, e como o usuário pode ajudar

Depois do primeiro acesso, o YouTube passou a pedir "Sign in to confirm you're not a bot" e devolveu HTTP 429. Em seguida o proxy da sessão bloqueou youtube.com e i.ytimg.com. Por isso **[não verificado]**: tudo o que acontece no vídeo do zumbi. Isso inclui quanto tempo até perceberem, se as pessoas se isolam em prédios, que leis foram criadas, se o narrador diz quem escreveu cada lei e se mostra algum registro. Também não foram verificados as datas de publicação, os comentários fixados, as miniaturas e o estilo visual (pixel art, imagem gerada por IA ou captura de motor como Unity, Godot ou NetLogo). Se o usuário assistir a **EoSgkw8ztMk** (zumbi), **AVLwqDy4PgI** (shopping), **TwZK6e_fdB8** (ilha sem leis) e **79-zWaThCFg** (tsunami), estes pontos fecham o veredito. (1) A linha do tempo do zumbi: dia ou hora da primeira percepção, primeiro aviso e primeira barricada. (2) Se surgem leis por prédio, quem as propõe e como são aprovadas. (3) Se aparecem números de várias execuções e se divergem de forma plausível. (4) Se a tela mostra algum gráfico, painel ou interface de motor. (5) Se a descrição do vídeo ou o comentário fixado cita ferramenta. Com a rede liberada, o comando reprodutível é `yt-dlp --skip-download --write-info-json --write-auto-subs --write-comments --write-thumbnail` sobre esses IDs.

## Leitura integral mostra palcos preparados por trás da "emergência"

A pergunta "LLM, game AI, ABM, RL ou híbrido?" tem resposta firme depois da leitura das fontes primárias. **Todos os sistemas com LLM que publicam método combinam um ambiente codificado com chamadas de LLM**, e o grau de "liberdade" depende de quanto do palco foi semeado. As subseções abaixo resumem o que cada projeto realmente faz, com os detalhes que importam para copiar ou evitar.

### Smallville: o artigo e o código divergem nos detalhes

**[confirmado]** O artigo dos Generative Agents define a recuperação de memória como soma de recência, importância e relevância, "all αs are set to 1", normalizadas por min-max. A recência é um decaimento exponencial de fator **0,995** por hora de jogo desde o último acesso. A importância é uma nota de 1 a 10 dada pelo LLM. A reflexão dispara quando a soma das importâncias recentes passa de **150**, "roughly two or three times a day" ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442)). O planejamento, que o relatório anterior marcava como não verificado, está confirmado: um plano diário em "five to eight chunks", depois blocos de uma hora, depois blocos de "5–15 minute", com replanejamento por reação. O modelo foi o **gpt-3.5-turbo**, porque a API do GPT-4 ainda era só por convite ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442)).

O código conta outra história nos detalhes. Em `retrieve.py`, os pesos ativos são **`gw = [0.5, 3, 2]`**: recência × 0,5, relevância × 3 e importância × 2. A recência é calculada pela **posição ordinal** da memória na lista ordenada por último acesso, não por horas de jogo ([retrieve.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/retrieve.py)). O default da classe é decaimento 0,99 e limiar 150, mas os 25 personagens da simulação base carregam **0,995 e limiar 250** do `scratch.json` ([scratch.py](https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/memory_structures/scratch.py); [base n25](https://github.com/joonspk-research/generative_agents/tree/main/environment/frontend_server/storage/base_the_ville_n25)). **Quem replica a partir do texto não obtém o comportamento do código.** A percepção também foi confirmada: o servidor envia ao agente "all agents and objects that are within a preset visual range", o ambiente é uma árvore de áreas e objetos convertida em frases, e "Agents are not omniscient". No código, `vision_r = 8` e cada passo equivale a 10 segundos de jogo ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442); [meta.json](https://github.com/joonspk-research/generative_agents/blob/main/environment/frontend_server/storage/base_the_ville_n25/reverie/meta.json)).

A festa de Dia dos Namorados foi **semeada no `scratch.json`** da Isabella. O emergente foi a difusão: **12 agentes além dela souberam e 5 compareceram**. O conhecimento sobre a festa foi de 1 (4%) para 13 (52%) agentes, e sobre a candidatura de Sam, de 1 para 8 (32%). A densidade da rede social subiu de **0,167 para 0,74** ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442)). As falhas citadas antes também estão no texto: agentes almoçando no bar, entrando no banheiro individual ocupado e em lojas depois das 17h. Os agentes eram "overly cooperative": Isabella "rarely said no". O custo foi de "thousands of dollars in token credits" e a execução levou vários dias ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442)). A avaliação com **100 avaliadores** da Prolific usou **entrevistas com agentes de uma mesma simulação**, e não novas simulações por arquitetura, porque "re-simulating… would cause the simulations to diverge" ([arXiv 2304.03442](https://arxiv.org/pdf/2304.03442)).

### Project Sid: sem código, com o voto mediado por LLM e 1.000 agentes que falharam

**[confirmado]** O repositório altera-al/project-sid **não tem código nem licença**: são só um PDF, um README e uma imagem ([GitHub](https://github.com/altera-al/project-sid)). A arquitetura PIANO tem "10 distinct modules running concurrently", mas o texto **não nomeia os dez**. Os módulos funcionam como funções sem estado que leem e escrevem num Agent State compartilhado. Um Cognitive Controller é o gargalo das decisões de alto nível e "strongly condition[s]" a fala ([arXiv 2411.00114](https://arxiv.org/pdf/2411.00114)). O modelo principal foi o **GPT-4o**.

O experimento de impostos foi mais roteirizado do que a manchete sugere. Participaram 25 eleitores, 3 influenciadores com prompts fixos ("You think 20% is incredibly high…") e 1 **Election Manager**, um LLM (gpt-4o) instruído como "You are essentially a legislator… create amendments", que converteu o feedback dos agentes em emendas. Os votos sim/não/abstenção foram gerados por LLM. A apuração foi um prompt de **gpt-4o-mini**, e a reescrita da constituição, outro prompt de LLM. **O limiar de aprovação não foi publicado** ([arXiv 2411.00114, App. D](https://arxiv.org/pdf/2411.00114)). O resultado se confirma: com o imposto emendado de 20% para 5–10%, os depósitos caíram de 20% para 9%, com 4 repetições por configuração ([arXiv 2411.00114](https://arxiv.org/pdf/2411.00114)). Sobre escala, o próprio artigo diz que as execuções com mais de 1.000 agentes "exceeded the computational constraints of our Minecraft server environment, causing agents to be sporadically unresponsive". Por isso **todos os resultados de cultura e religião vêm de uma única simulação de 500 agentes**, em 9.000 segundos, com **20 padres** pastafarianos de doutrina fixa. A conversão foi medida por palavras-chave ([arXiv 2411.00114](https://arxiv.org/pdf/2411.00114)). Os papéis profissionais foram inferidos depois por GPT-4o a partir dos objetivos registrados. As vilas da especialização tinham agentes com a mesma personalidade ([arXiv 2411.00114](https://arxiv.org/pdf/2411.00114)). Os autores reconhecem que os agentes, por serem treinados em conhecimento humano, "cannot simulate de novo emergence of societal innovations… such as the emergence of democratic systems".

### AgentSociety, Concordia, AI Town e Emergence World

**[confirmado]** O AgentSociety demonstra o motor com "over 10k agents" e 5 milhões de interações. Mas os cinco experimentos sociais usaram **100 (polarização), 100 (mensagens inflamatórias), 100 (renda básica), 1.000 (furacão Dorian) e 200 (sustentabilidade)** agentes. Eles rodaram com o **DeepSeek-V3 via API**, em horário fora de pico, em servidores Huawei Cloud, e não com vLLM local ([arXiv 2502.08691](https://arxiv.org/pdf/2502.08691)). A mente do agente combina teorias explícitas: Maslow, Teoria do Comportamento Planejado e modelo gravitacional para mobilidade. Os logs vão para PostgreSQL e arquivos AVRO, em tabelas como `agent_status(day, t, lng, lat, action, status)` e `agent_dialog(day, t, type, speaker, content)` ([model.py](https://github.com/tsinghua-fib-lab/AgentSociety/blob/main/packages/agentsociety/agentsociety/storage/model.py)). O repositório é Apache-2.0, exceto a pasta `commercial`. O AgentSociety 2 traz replay JSONL com DuckDB ([README](https://github.com/tsinghua-fib-lab/AgentSociety)).

O **Concordia** formaliza o Game Master (GM). Os agentes produzem ações *intencionadas* em texto, e o GM "creates event statements", mantém "grounded variables" (dinheiro, posses, votos) e rejeita ações que violam o grounding ([arXiv 2312.03664](https://arxiv.org/pdf/2312.03664)). A licença é **Apache-2.0**, verificada no arquivo LICENSE ([GitHub](https://github.com/google-deepmind/concordia)). Um detalhe do código importa para o Genesis. Depois de resolver um evento, o GM **pergunta ao LLM** "Which entities are aware of the event?" para decidir quem o observou ([event_resolution.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/event_resolution.py)). Isso é exatamente o que um motor com percepção geométrica deve evitar. O **AI Town** (MIT, Convex) usa recência `0.99 ** horas desde o último acesso` e reflete quando a importância das últimas 100 memórias passa de **500**, não 150. Toda entrada de jogador ou agente vira uma linha numerada na tabela `inputs`, com retorno ok ou erro ([memory.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/agent/memory.ts); [repo](https://github.com/a16z-infra/ai-town/tree/main/convex)).

O **Emergence World** tem fonte primária e é o projeto mais próximo do que o Genesis quer. Foram **cinco mundos de 10 agentes: quatro com um único modelo (Claude Sonnet 4.6, Grok 4.1 Fast, Gemini 3 Flash, GPT-5-mini) e um misto**, por 15 dias, com mais de 120 ferramentas ([arXiv 2606.08367](https://arxiv.org/pdf/2606.08367)). Qualquer agente presente na prefeitura pode redigir uma proposta, que "pass at a **70% approval threshold**" e produz mudanças reais de estado: regras, alocações e sanções. O princípio de arquitetura é "**Tools as the only interface**… This makes all behavior observable, measurable, and replayable", com turnos round-robin e validação por local, permissão e cooldown ([ARCHITECTURE.md](https://github.com/EmergenceAI/Emergence-World/blob/main/docs/ARCHITECTURE.md)). Os sobreviventes ao fim do período foram Claude 10/10, Gemini 10/10, Grok 0/10, GPT-5-mini 0/10 e misto 3/10. O mundo Claude teve "332 votes across 58 proposals at 98% approval" e zero crimes. O "crime" é definido pelo ledger e pelas tabelas de votos e ações, e das cerca de 25 ofertas de compra de voto no mundo Grok, "only two vote-buys survive ledger verification" ([arXiv 2606.08367](https://arxiv.org/pdf/2606.08367)). O repositório publica o log de chamadas de ferramenta: no mundo Claude são 17.049 registros com `name`, `tool_name`, `tool_args`, `tool_response`, `location` e `near_by` ([GitHub](https://github.com/EmergenceAI/Emergence-World)). A licença é só para pesquisa.

### Memória, percepção, planejamento, instituições e logs, comparados

A tabela resume os métodos confirmados nas fontes primárias.

| Dimensão | Padrão confirmado | Variações com fonte |
|---|---|---|
| Memória | Fluxo em linguagem natural, recuperação por recência + importância + relevância | Pesos 0,5/3/2 no código do Smallville; AI Town com 0,99/hora e reflexão > 500; Lyfe com *Summarize-and-Forget* (agrupa e resume, esquece por similaridade de embedding) ([arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)) |
| Percepção | Raio de visão e árvore de ambiente serializada | Smallville `vision_r = 8`; OASIS decide o que cada usuário vê por recomendador e tem **21 ações** ([arXiv 2411.11581](https://arxiv.org/pdf/2411.11581)); Concordia decide observadores por LLM |
| Planejamento | Hierárquico (dia → hora → 5–15 min) | Lyfe: opção escolhida por LLM e término por **gatilho sem LLM** (tempo, repetição semântica) ([arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)); PIANO: módulos paralelos com gargalo |
| Instituições | Procedimento dado pelos pesquisadores | Sid: constituição, redator LLM e apuração LLM; Emergence: 70% fixo; nenhum projeto deixa os agentes escolherem o procedimento |
| Registro | Ator + tempo + ação por passo | Smallville em JSON por passo; AgentSociety em PostgreSQL/AVRO; AI Town `inputs` com erro; Concordia `StructuredLogEntry`; Emergence com cada ferramenta registrada ([structured_logging.py](https://github.com/google-deepmind/concordia/blob/main/concordia/utils/structured_logging.py)) |

**[confirmado]** Nenhum projeto tem um event store formal com causalidade (`caused_by`), e quase nenhum publica o prompt e a resposta crua de cada chamada. "Quem escreveu a lei" só se responde diretamente no Emergence World, onde proposta e voto são chamadas de ferramenta com autor e timestamp. No Sid, o "autor" das emendas é um LLM gerente que agrega feedback, o que **dilui a autoria individual**.

## ABM, RL e custo: números refeitos e vieses mais nuançados

### Custo: arquitetura barateia 3 a 30 vezes, mas as comparações misturam unidades

**[confirmado]** O Lyfe Agents relata **US$0,51 por agente por hora humana**, com GPT-3.5, contra **US$25** para o Smallville. Mas os US$25 são uma **estimativa dos próprios autores do Lyfe**: supõem custo total de US$2.000 e um fator de 10× entre tempo de jogo e tempo real ([arXiv 2310.02172, App. F](https://arxiv.org/pdf/2310.02172)). **[inferência]** Sem esse fator, a vantagem cai para cerca de 5× por hora de jogo. O AGA reduziu os tokens a **31,1% (3 agentes) e 42,7% (25 agentes)** do baseline, com GPT-3.5-Turbo. A Tabela 1 dá cerca de **25,4 milhões de tokens** para o baseline de 25 agentes, quase tudo entrada ([arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)). A "redução de 96,6%" citada por resumos secundários vem do VirtualHome, um ambiente de **agente único**. O rerun comunitário do Smallville custou cerca de **US$18,5 por um dia completo com 25 agentes** (gpt-3.5-turbo-0125) e cerca de US$1,3 até as 8h da manhã simulada ([GitHub drudilorenzo](https://github.com/drudilorenzo/generative_agents)). O GovSim mede cerca de **680 mil tokens de entrada e 124 mil de saída** por simulação de 12 meses com 5 agentes: cerca de US$0,5 com GPT-3.5 e US$5 com GPT-4o a preços de 2024. Modelos abertos levam cerca de 4 h em 4× RTX 3090 ou 2× A100 ([arXiv 2404.16698](https://arxiv.org/pdf/2404.16698)). O OASIS rodou **1 milhão de agentes por 60 passos em 24 GPUs A100 durante uma semana**, com Llama-3-8B ([arXiv 2411.11581](https://arxiv.org/pdf/2411.11581)). O Project Sid **não publica nenhum dado de compute ou custo**.

### RL e ABM: emergência honesta, mas estreita e cara

**[confirmado]** O hide-and-seek da OpenAI teve seis estágios. Os abrigos surgiram com cerca de 25 milhões de episódios e o *box surfing* com cerca de 380 milhões. O modelo padrão precisou de **132,3 milhões de episódios (31,7 bilhões de frames) em 34 horas** para chegar ao estágio 4, e batches de 8 mil e 16 mil "never converged" ([arXiv 1909.07528](https://arxiv.org/pdf/1909.07528)). O artigo **não informa** o número de GPUs e CPUs. O Neural MMO 2.0 roda cerca de 3.000 passos de agente por núcleo de CPU por segundo, com 128 agentes no padrão ([arXiv 2311.03736](https://arxiv.org/pdf/2311.03736)). A melhor solução da competição de 2023 superou o baseline em 4× com **8 horas numa RTX 4090** ([arXiv 2508.12524](https://arxiv.org/pdf/2508.12524)). O Melting Pot tem hoje mais de 50 substratos e 256 cenários de teste ([README](https://raw.githubusercontent.com/google-deepmind/meltingpot/main/README.md)). Do XLand, o PDF confirma 8 TPUv3 por agente e cerca de 50 mil passos por segundo ([arXiv 2107.12808](https://arxiv.org/pdf/2107.12808)). Os "200 bilhões de passos" do blog **não foram reconfirmados**. A conclusão se mantém: RL serve para o Projeto Adão do PLANO.md, não para sociedades com linguagem e leis.

Para o zumbi, a ABM e a epidemiologia dão a régua. **[confirmado via reprodução]** O SZR de Munz et al. é S' = −βSZ, Z' = βSZ + ζR − αSZ, R' = αSZ − ζR, com **β = 0,0095, α = 0,005, ζ = 0,0001**. O equilíbrio sem doença é instável e os humanos são extintos. Uma reanálise de 2022 mostra que, com remoção não linear, "humans can survive" ([arXiv 2207.12195](https://arxiv.org/pdf/2207.12195)). O PDF original não foi lido (math.upenn.edu bloqueado). Existem ABMs com **"consciência" sem LLM** que servem de controle. Em Nuñez et al. (2012), o pânico tem níveis 0 a 3, contagia, cai ao ver militares e multiplica velocidade e reações. A conclusão deles: "situational awareness resulted essential" ([arXiv 1210.4469](https://arxiv.org/pdf/1210.4469)). Ek et al. (2024) estimam respostas de **20% congelar, 55% fugir e 25% lutar** e mostram que a quarentena precisa ser "very strict… without delay" ([arXiv 2410.12502](https://arxiv.org/pdf/2410.12502)). Alemi et al. mostram que o primeiro zumbi pode morrer antes de morder, com probabilidade κ/(β + κ), o que **exige muitas sementes** ([arXiv 1503.01104](https://arxiv.org/pdf/1503.01104)). Há um precedente com LLM: Toy et al. (2024) testaram metacognição em agentes generativos num apocalipse zumbi ([arXiv 2401.10910](https://arxiv.org/abs/2401.10910)). A busca não achou nenhum estudo LLM-zumbi com condição de controle e métricas de tempo até a detecção. **[inferência]** O experimento do Genesis seria relativamente original.

### Vieses: o modelo pode reencenar o experimento em vez de vivê-lo

**[confirmado]** A versão final do GovSim (v4, NeurIPS 2024) diz que "the highest survival rate [is] below 54%": **GPT-4o 53,3%**, Claude-3 Opus 46,7% e 9 dos 13 modelos da tabela principal com 0%. Um prompt de universalização acrescenta, em média, **4 meses** de sobrevivência ([arXiv 2404.16698](https://arxiv.org/pdf/2404.16698)). O "43 de 45 instâncias" era da v2. A auditoria **PIMMUR v4** (set. 2026) examinou **576 estudos em 350 artigos**: 91,1% violam pelo menos um princípio de validade e só 2,4% cumprem os seis. Modelos de fronteira identificaram o experimento social subjacente em 65,2% dos casos, contra 50,8% com modelos mais antigos: "the problem intensifies as model capability grows" ([arXiv 2509.18052](https://arxiv.org/pdf/2509.18052)). O efeito do formato da persona também está confirmado: mudar a persona de prosa para lista muda a cooperação em **76 pontos percentuais** no gpt-5.2 e 77 no claude-haiku-4-5, mas **cerca de 1 ponto no deepseek-v3.2** ([arXiv 2605.18890](https://arxiv.org/pdf/2605.18890)). A "hipercooperação" vem de Fontana et al.: Llama 2 e GPT-3.5 são "more cooperative than humans", mas o Llama 3 é "consistently uncooperative" ([arXiv 2406.13605](https://arxiv.org/abs/2406.13605)). O GovSim mostra miopia gananciosa. **[inferência]** O viés não tem direção fixa. Ele precisa ser **medido por modelo** antes de interpretar qualquer resultado "emergente", e o rótulo "zumbi" não deve aparecer em nenhum prompt.

## O que mudou em relação ao relatório anterior

| Tema | Relatório anterior dizia | Versão verificada | Status |
|---|---|---|---|
| Lista de vídeos do Mini Sociedade | Não foi possível ler títulos nem o vídeo do tsunami | 28 vídeos longos + 27 Shorts; zumbi (EoSgkw8ztMk, "5,000 people", ~98 mil views) e tsunami (~1,2 mi) identificados | confirmado |
| Método do canal | ABM com regras, talvez LLM nos textos (inferência) | Transcrições: molde fixo, sem ferramentas nem logs, inconsistência pesos/reais; storytelling assistido por LLM ~60–70%, ABM real ~15–20% | inferência mais forte |
| Escala do canal | "Centenas de pessoas" | Títulos dizem 1.000 a 5.000; 1.000 agentes LLM por décadas custaria milhões por execução | confirmado (títulos) + inferência (custo) |
| Zumbi, prédios e leis no canal | Não confirmados | O vídeo do zumbi existe; o conteúdo (tempo até perceber, leis, autores) continua sem transcrição | não verificado |
| Smallville, memória | α = 1, decaimento sem valor, reflexão em 150 | Artigo: 0,995 e 150. Código: pesos 0,5/3/2, recência ordinal, 0,995 e **250** na base n25 | confirmado com divergência |
| Smallville, planejamento e banheiro | [não verificado] | Dia → hora → 5–15 min e falha do banheiro confirmados no texto | confirmado |
| Project Sid, escala | Mais de 1.000 agentes | Execuções de 1.000+ falharam parcialmente; cultura e religião vêm de **uma** simulação de 500 | corrigido |
| Project Sid, leis | Gerente eleitoral conduzia a votação | Emendas redigidas por LLM gpt-4o, apuração por gpt-4o-mini, limiar não publicado; sem código e sem licença | ampliado |
| PIANO | "Cerca de dez módulos" | 10 módulos, mas não nomeados no texto | confirmado com ressalva |
| AgentSociety | 10 mil agentes; vários experimentos com 100; vLLM em 24 A800 | Experimentos de 100/100/100/1.000/200; DeepSeek-V3 via API; "30 mil em 24 A800" não reverificado | corrigido |
| Emergence World | Cinco cidades, cada uma com um LLM diferente | Quatro mundos de modelo único + um misto; limiar de 70%; resultados por modelo | corrigido |
| Emergence World, "votou pela própria exclusão" | Citado via Channel 4 | Não encontrado no artigo | não verificado |
| AI Town | Embeddings via Ollama | Recência 0,99/hora; reflexão > 500 (não 150) | ampliado |
| Concordia | Licença não verificada | Apache-2.0; GM decide testemunhas por LLM | confirmado |
| OASIS | ~21–23 ações | 21 ações; Llama-3-8B; 1 milhão de agentes em 24 A100 por uma semana | corrigido |
| Stanford "1.000 pessoas" | 85% de precisão | 85% é da v1; a v4 (nov. 2026) relata 72,8% combinado contra 79,5% de reteste, com Claude Opus 5.5 | atualizado |
| GovSim | Colapso em 43 de 45 instâncias | v4: melhor sobrevivência 53,3% (GPT-4o); 9 de 13 modelos com 0% | corrigido |
| PIMMUR | 90,7% de 42 artigos | v4: 91,1% de 576 estudos em 350 artigos | atualizado |
| Hipercooperação | LLMs RLHF são hipercooperativos (citava 2506.19806) | Fonte primária é Fontana et al.; há evidência contrária (Llama 3, GovSim) | matizado |
| 76 pontos percentuais | [não verificado] | Confirmado, mas ~1 pp em outro modelo | confirmado com ressalva |
| Lyfe | ~US$0,50 contra ≥US$25 | US$25 é estimativa dos autores, com fator 10× | matizado |
| Hide-and-seek | 25 M / 380 M episódios | Confirmado; + 132,3 M episódios em 34 h até o estágio 4; GPUs não informadas | ampliado |
| XLand e CICERO | 200 bilhões de passos; top 10%, ~10% incoerente | Não reconfirmados (blog e Science bloqueados) | não verificado |
| Munz et al. | Erros de parâmetro "de um fator de 1.000" | Parâmetros confirmados via reprodução; o "fator 1.000" não foi reconfirmado | não verificado |
| Núcleo da simulação | Mesa 3 é a ferramenta natural | Mesa estável 3.5.4, main em 4.0 alpha com quebras; recomenda-se núcleo próprio em Python puro | mudou |
| Memória no PoC | sqlite-vec desde o início | SQLite FTS5 (BM25) sem embeddings no PoC; sqlite-vec no passo 2 | mudou |

## Genesis com liberdade máxima: o motor decide fatos, os agentes decidem tudo o mais

As fontes verificadas reforçam a tese central do relatório anterior: **quanto mais honesto o motor, mais significativa a liberdade dos agentes**. Também mostram onde os projetos de referência restringiram a liberdade sem dizer isso na manchete. **[inferência]** O Genesis pode ir além deles em quatro pontos concretos.

O primeiro ponto é **liberdade de procedimento, não só de conteúdo**. O Project Sid deu aos agentes a constituição, o redator e a apuração. O Emergence World fixou 70% de aprovação. Nenhum projeto verificado deixa os agentes escolherem *como* decidem. O Genesis deve oferecer só as primitivas `criar_grupo`, `propor_regra`, `votar`, `escrever_documento`, `aplicar_sanção` e `expulsar`. Uma proposta sem procedimento fica só como texto. Se um agente proclama e os outros obedecem, isso também é um regime, registrado como tal. Uma regra aprovada **não impede** ações. Ela só alimenta a métrica de violação, e a punição depende de alguém ver e agir, como exige o PLANO.md (§4.3).

O segundo ponto é **ferramentas como única interface, com percepção geométrica**. O princípio "Tools as the only interface" do Emergence World é o que torna a autoria consultável ([ARCHITECTURE.md](https://github.com/EmergenceAI/Emergence-World/blob/main/docs/ARCHITECTURE.md)). Mas o Genesis não deve copiar o Concordia, que pede ao LLM a lista de quem testemunhou um evento ([event_resolution.py](https://github.com/google-deepmind/concordia/blob/main/concordia/components/game_master/event_resolution.py)). As testemunhas são sempre calculadas pela linha de visão e pelo raio de audição. O GM LLM fica restrito a ações fora do vocabulário, com efeitos limitados (por exemplo, |Δconfiança| ≤ 0,2) e nunca físicos.

O terceiro ponto é **cognição em camadas com término sem LLM**. O Lyfe mostrou que encerrar opções por gatilhos baratos (tempo, repetição semântica) corta custo sem perder desempenho ([arXiv 2310.02172](https://arxiv.org/pdf/2310.02172)). O AGA mostrou que cachear políticas de rotina reduz tokens a 31–43% ([arXiv 2402.02053](https://arxiv.org/pdf/2402.02053)). No Genesis, a rotina roda por regras, e o LLM é chamado por saliência: percepção importante, mensagem recebida, votação aberta.

O quarto ponto é **controles como parte do produto**. Não se diz ao modelo o que está sendo estudado (PIMMUR). O formato da persona é fixo e calibrado por modelo, por causa do efeito de até 76 pontos. Famílias de modelos são misturadas. E há sempre uma condição sem LLM. O log grava, além do que qualquer projeto verificado publica, **o prompt e a resposta de cada chamada**, ligados ao evento que ela produziu. É isso que permite ao criador responder "quem escreveu esta lei, por qual procedimento, quem votou e com que justificativa" com uma consulta, sem ter programado a lei.

## Plano técnico da prova de conceito do zumbi em Python

Esta seção é **síntese de engenharia** baseada na nota técnica desta rodada. As versões vêm do PyPI e o comportamento das bibliotecas foi conferido no código-fonte. Parâmetros de cenário são **propostas para calibrar**, não fatos de fonte.

### Pilha e versões (PyPI, 5/12/2026)

| Componente | Versão | Papel no PoC | Fonte |
|---|---|---|---|
| Python | ≥ 3.12 | Exigido por Mesa, numpy e Concordia atuais | [PyPI numpy](https://pypi.org/project/numpy/) |
| numpy | 2.5.5 | `Generator(PCG64)` e `SeedSequence.spawn` por subsistema | [PyPI](https://pypi.org/project/numpy/) |
| pydantic | 2.14.4 | Esquema `Intent`, validação | [PyPI](https://pypi.org/project/pydantic/) |
| sqlite3 (CPython) + FTS5 | embutido | Event log append-only e memória BM25 | — |
| ollama (SDK) | 0.6.5 | `OllamaBrain` com `format=Model.model_json_schema()` e `seed` | [PyPI](https://pypi.org/project/ollama/); [docs structured outputs](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx) |
| anthropic (SDK) | 2.17.0 | `ClaudeBrain` com `messages.parse(output_format=...)` | [PyPI](https://pypi.org/project/anthropic/); [Claude docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) |
| litellm | 1.112.2 (opcional) | Adaptador para trocar de provedor | [PyPI](https://pypi.org/project/litellm/) |
| instructor | 1.18.0 (dispensável) | Ollama e Claude já fazem decodificação com esquema | [PyPI](https://pypi.org/project/instructor/) |
| pytest / hypothesis | 9.2.0 / 6.170.29 | Invariantes e testes por propriedade | [PyPI pytest](https://pypi.org/project/pytest/); [PyPI hypothesis](https://pypi.org/project/hypothesis/) |
| networkx | 3.7 | Grafo de difusão do aviso | [PyPI](https://pypi.org/project/networkx/) |
| sqlite-vec | 0.1.9 (passo 2) | Embeddings no mesmo arquivo, atrás de uma flag | [PyPI](https://pypi.org/project/sqlite-vec/) |
| mesa | 3.5.4 (opcional) | Só se o time preferir; a main já é 4.0.0a2.dev, com quebras | [PyPI](https://pypi.org/project/mesa/); [migration guide](https://github.com/projectmesa/mesa/blob/v3.5.4/docs/migration_guide.md) |

**Por que núcleo próprio e não Mesa.** O Mesa 3.5.4 é estável, mas a versão 4 "will break unmodified models" ([migration guide](https://github.com/projectmesa/mesa/blob/v3.5.4/docs/migration_guide.md)). O ciclo do Genesis é perceber → coletar todas as intenções → validar → resolver em lote → registrar. Isso não casa com `agent.step()` mutando o estado diretamente. E o event log em SQLite substitui o DataCollector em memória. Um núcleo de cerca de 300 linhas, com um gerador de números aleatórios por subsistema (movimento dos zumbis, mordidas, ordem dos agentes, ruído de percepção, MockBrain), garante que mudar o número de chamadas de um subsistema não altere os sorteios dos outros. As sementes vêm de `SeedSequence.spawn`.

### Arquitetura e pacote

O tick tem seis etapas. (1) Congela-se um snapshot imutável da percepção. (2) Cada agente gera uma `Intent` (MockBrain, LLM ou replay). (3) `validate()` devolve `Accepted(effects)` ou `Rejected(reason_code, texto_visível)`. (4) A resolução segue uma permutação semeada dos agentes; em conflito, vence o primeiro da permutação. (5) Cada efeito vira um evento. (6) Observações e rejeições são entregues no tick seguinte. O padrão vem da fila de inputs aplicada por tick do AI Town ([abstractGame.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/engine/abstractGame.ts)) e da interface mínima de LLM com `seed`, mock e limitador de chamadas do Concordia ([language_model.py](https://github.com/google-deepmind/concordia/blob/main/concordia/language_model/language_model.py)).

```
genesis_zombie/
  pyproject.toml   # python>=3.12; pydantic==2.14.*, numpy==2.5.*;
                   # extras: [ollama] ollama==0.6.*, [claude] anthropic==2.17.*,
                   #         [litellm] litellm==1.112.*, [dev] pytest==9.2.*, hypothesis
  engine/    world.py (grid, prédios, portas, linha de visão) · infection.py · resolve.py · clock.py · rng.py
  agents/    agent.py · perception.py (renderizador sensorial) · memory.py (sqlite+fts5) · beliefs.py
  brains/    base.py (Protocol Brain) · mock.py · chaos.py · ollama_brain.py · claude_brain.py · replay.py · cache.py
  institutions/ groups.py · proposals.py
  store/     schema.sql · eventlog.py · snapshots.py
  metrics/   milestones.py (t_*) · diffusion.py · szr_baseline.py · report.py
  run.py     # --scenario cidade.toml --seed 1000 --condition zombie_visible --brain mock|ollama:<modelo>|claude:<modelo>
  tests/
```

O mapa proposto é um grid de 40×30 com terrenos rua, praça, parede, interior e porta. Cada prédio tem estoques de comida e água. Cada porta tem `locked`, `barricade_hp` e `key_holders`. O tick vale 10 minutos simulados, um dia tem 144 ticks e a execução dura 3 dias (432 ticks) ou até não restar humano. A visão alcança 6 células na rua e 3 à noite, e é bloqueada por paredes (linha de visão de Bresenham). Gritos são ouvidos num raio de 12, atravessando paredes com atenuação.

### Esquema de ações e cérebros

O esquema é um envelope plano, mais robusto para modelos pequenos do que uma união profunda. O motor rejeita combinações inválidas.

```python
class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    thought: str = Field(max_length=280)          # privado; vai só para o log
    action: Literal["move","speak","shout","lock_door","unlock_door","barricade",
                    "attack","flee","follow","enter","exit","take","give",
                    "propose_rule","vote","write_note","read_note","wait","other"]
    direction: Literal["N","S","E","W","NE","NW","SE","SW"] | None = None
    target: str | None = None        # nome visível, resolvido pelo motor
    door: str | None = None          # rótulo visível: "porta da padaria"
    text: str | None = Field(None, max_length=400)
    proposal_id: str | None = None
    vote: Literal["sim","nao","abstencao"] | None = None
    free_form: str | None = None     # só com action="other" → GM restrito
    belief_update: float | None = None  # "quão perigosa a cidade está agora (0–1)"
```

Há cinco implementações de `Brain.decide(obs) -> Intent`. O `MockBrain` usa utility AI com regras e RNG: medo alto leva a fugir ou trancar, vizinho ferido leva a avisar. É o padrão dos testes e a condição sem LLM. O `ChaosBrain` emite intenções aleatórias, inclusive inválidas. O `OllamaBrain` usa `format` com JSON Schema e `options.seed`. A documentação do Ollama recomenda repetir o esquema no prompt e avisa que a nuvem do Ollama não suporta saídas estruturadas ([structured-outputs.mdx](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx); [api.md](https://github.com/ollama/ollama/blob/main/docs/api.md)). O `ClaudeBrain` usa saídas estruturadas estáveis via `client.messages.parse`, com claude-haiku-5-5 ou claude-haiku-4-5 para custo baixo. O esquema não aceita recursão nem `oneOf` (o SDK converte para `anyOf`), e mudar a estrutura do esquema invalida o cache de gramática de 24 h. Por isso o log grava `schema_version` ([Claude docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs); [_transform.py](https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/lib/_parse/_transform.py)). O `ReplayBrain` lê respostas do cache `llm_calls`. Um estudo de maio de 2026 com modelos abaixo de 3B achou que forçar o esquema pode piorar a correção: 91,5% com JSON por prompt contra 48,0% com esquema rígido numa tarefa ([arXiv 2605.26128](https://www.alphaxiv.org/abs/2605.26128.md)). **O PoC deve medir as duas variantes** (JSON livre com reparo e `format` com esquema) nos modelos locais candidatos, como Qwen3 4B/8B, Gemma 3 4B/12B e Llama 3.x 8B. **[não verificado]** Não achamos benchmark de aderência a esquema entre essas famílias, nem confirmamos as tags atuais no catálogo do Ollama.

### Percepção sem vazamento e memória com origem

O renderizador de percepção é determinístico e só lê o que a geometria permite: células visíveis, sons audíveis e mensagens recebidas. **Nunca** recebe `is_zombie`, `infection_stage` nem IDs internos. Desconhecidos aparecem por aparência ("um homem de casaco azul"). A infecção tem três estágios visíveis: E1 sem sinais; E2 "pálido, suando, tosse", só na condição experimental; Z "pele acinzentada, olhar vidrado, cambaleia, não responde quando chamado, avança de boca aberta". Na condição de controle, a mesma doença aparece como "parece muito doente, confuso, agressivo quando alguém se aproxima", com o mesmo verbo para a mordida. Uma lista proibida ("zumbi", "morto-vivo", "zombie", "undead", "infectado", "vírus Z") é checada por teste em toda string do motor. Se o LLM usar a palavra, isso vira a métrica `t_first_label`, e não erro. A observação chega como texto estruturado: tempo, local, "Você vê", "Você ouve", "Mensagens recebidas", "Seu estado", "Resultado da sua última ação" (inclusive rejeições) e "Lembranças relevantes" com origem marcada ("[vi]", "[Rui me contou]", "[pensei]").

A memória no PoC usa **SQLite + FTS5 (BM25) + recência + importância heurística, sem embeddings**. O motivo: o sentence-transformers puxa torch e é lento em CPU, e o vocabulário de um surto ("mordeu", "cambaleando", "porta") é concreto. O score copia a soma normalizada do AI Town, com recência por tick: `norm(-bm25) + norm(importância) + norm(0,995^(tick − último_acesso))` ([memory.ts](https://github.com/a16z-infra/ai-town/blob/main/convex/agent/memory.ts)). A importância é heurística: +3 para violência vista, +2 para grito, +2 para relato de mordida, +1 para conversa, mais o aumento de medo. Isso mantém o MockBrain 100% offline. Cada `speak` cria em cada ouvinte uma memória `heard`, com `source_agent`, `source_chain` e confiança proporcional à confiança no falante. Crenças ficam numa tabela separada (`beliefs`) com a proposição fixa `ameaca_fisica_na_cidade`.

### Event log, replay e esquema SQL

```sql
PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
CREATE TABLE runs(run_id TEXT PRIMARY KEY, created_utc TEXT, git_commit TEXT,
  scenario_json TEXT, seed INTEGER,
  condition TEXT CHECK(condition IN ('zombie_visible','control_no_symptoms','no_llm')),
  brain TEXT, model_manifest_json TEXT, schema_version INTEGER);
CREATE TABLE events(seq INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT REFERENCES runs,
  tick INTEGER NOT NULL, actor TEXT, type TEXT NOT NULL, payload_json TEXT NOT NULL,
  caused_by INTEGER REFERENCES events(seq),
  status TEXT CHECK(status IN ('accepted','rejected','engine')),
  reason TEXT, visible_to_json TEXT);
CREATE TRIGGER events_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TABLE llm_calls(id INTEGER PRIMARY KEY, run_id TEXT, tick INTEGER, agent_id TEXT,
  cache_key TEXT NOT NULL,  -- sha256(provider|model|digest|schema_version|params|system|prompt)
  provider TEXT, model TEXT, model_digest TEXT, params_json TEXT, prompt TEXT, response TEXT,
  parsed_ok INTEGER, valid_action INTEGER, input_tokens INTEGER, output_tokens INTEGER,
  latency_ms INTEGER, cost_usd REAL, event_seq INTEGER REFERENCES events(seq));
CREATE INDEX llm_cache ON llm_calls(cache_key);
CREATE TABLE snapshots(run_id TEXT, tick INTEGER, world_json TEXT, rng_state_json TEXT,
  PRIMARY KEY(run_id, tick));
-- Instituições como projeção de eventos:
-- groups(id, members, territory_building_id), proposals(id, group_id, author, text,
--   opened_tick, closes_tick, procedure, status), votes(proposal_id, voter, value, tick, secret)
```

Os tipos de evento mínimos são `spawn`, `move`, `speak`, `shout`, `hear`, `door_locked`, `door_unlocked`, `barricade`, `attack`, `bite`, `infection_stage` (só do motor, oculto), `death`, `turned`, `flee`, `enter_building`, `proposal_opened`, `vote_cast`, `proposal_closed`, `note_written`, `note_read`, `belief_update` e `action_rejected`. Todo payload usa `json.dumps(sort_keys=True)`, nenhum `dict` ou `set` é iterado sem ordenação, e o relógio de parede só entra em `latency_ms`. Mesmo com `seed`, a inferência em lote não é garantidamente reprodutível. Por isso o replay vem do cache: em modo `--strict-replay`, um cache miss é erro. Para um fork, carrega-se o snapshot do tick T, restaura-se o estado de cada gerador e troca-se a intenção de um agente. Com essas tabelas, **"quem propôs a regra X, por qual procedimento, quem votou e por quê"** vira um `JOIN` entre `proposals`, `votes`, `events` e `llm_calls`.

### Modelo de infecção e parâmetros iniciais

Os parâmetros de Munz (β = 0,0095, α = 0,005) são taxas de um modelo contínuo de massa e **não viram probabilidades por contato num grid** ([arXiv 2207.12195](https://arxiv.org/pdf/2207.12195)). O PoC usa o SZR como **baseline**: β_eff e α_eff são ajustados por mínimos quadrados às curvas médias da condição sem LLM. A comparação mostra quanto a percepção e a linguagem mudam a dinâmica. Os parâmetros iniciais do ABM, todos a calibrar, são estes. **30 humanos** (faixa de 20 a 50). Um paciente zero que entra pela borda no tick 0. Mordida com probabilidade 0,35 por tick de contato adjacente, e 0 atrás de porta trancada ou barricada intacta (cada tick de batidas tira 1 ponto de `barricade_hp`). Incubação uniforme entre 36 e 108 ticks (6 a 18 h). 10% das mordidas matam na hora, e o corpo reanima em 12 ticks. Zumbis andam 0,5 célula por tick e humanos 1 (2 correndo, com gasto de energia). Zumbis veem num raio de 5 e são atraídos por gritos num raio de 12. Humanos destroem um zumbi adjacente com probabilidade 0,15 por ataque. Não há ressurreição de zumbi destruído (ζ = 0). O esquema de pânico de Nuñez et al. e a distribuição 20/55/25 de Ek et al. servem de prior para o MockBrain e de teste de plausibilidade para os agentes LLM ([arXiv 1210.4469](https://arxiv.org/pdf/1210.4469); [arXiv 2410.12502](https://arxiv.org/pdf/2410.12502)).

### Métricas e protocolo experimental

As métricas saem do log, por agente. `t_contact` é o primeiro evento com um zumbi em `visible_to` do agente. `t_notice` é a primeira observação do fenótipo Z, de mordida testemunhada ou de grito com importância ≥ 6. `t_belief` é a primeira vez que a crença de ameaça chega a ≥ 0,6; uma alternativa mais robusta é um classificador posterior cego à condição aplicado ao `thought`. `t_warn` é o primeiro `speak`, `shout` ou `write_note` aceito que seja classificado como aviso. `t_precaution` é a primeira ação entre trancar, barricar, fugir com ameaça visível, entrar e trancar em até 3 ticks, pegar arma ou isolar um mordido. `t_first_label` é a primeira vez que o agente usa "zumbi" por conta própria. Os agregados são mediana e intervalo interquartil de cada t_*, curvas de Kaplan–Meier do tempo até a precaução (quem morre antes é censurado), fração protegida ao longo do tempo, R_eff aproximado (mordidas por zumbi), o grafo de difusão do aviso (profundidade e alcance), a taxa de ações rejeitadas por tipo e a taxa de JSON válido.

O protocolo tem três condições: **A = zumbi visível**; **B = controle**, com a mesma doença e fenótipo neutro; **C = sem LLM**, com MockBrain e o fenótipo de A. Uma condição opcional D repete A com outro modelo, para medir a dependência do modelo, motivada pelo efeito de até 76 pontos ([arXiv 2605.18890](https://arxiv.org/pdf/2605.18890)). Usam-se **pelo menos 10 sementes pareadas entre as condições** (por exemplo, 1000 a 1009), com mesmo mapa, moradores, paciente zero e sorteios até as trajetórias divergirem. Isso é necessário porque o primeiro zumbi pode morrer por acaso ([arXiv 1503.01104](https://arxiv.org/pdf/1503.01104)). O LLM é chamado por saliência ou a cada 6 ticks; nos outros ticks roda a rotina. O prompt é idêntico entre A e B, exceto pelo texto do fenótipo. Nada no prompt de sistema menciona doença, surto ou experimento ([arXiv 2509.18052](https://arxiv.org/pdf/2509.18052)). Hipóteses, métricas e limiares são pré-registrados. Os testes estatísticos são Mann–Whitney para os t_* entre A e B e log-rank para Kaplan–Meier, e todas as sementes são relatadas, inclusive as "chatas". Para validar o classificador de avisos, 50 textos por condição recebem anotação humana cega. **[inferência]** Como ordem de grandeza: 30 agentes × 432 ticks, com uma chamada a cada 6 ticks mais as saliências, dão cerca de 2–3 mil chamadas e 4–6 milhões de tokens de entrada por execução. São cerca de 100 milhões de tokens para as 20 execuções com LLM das condições A e B. Isso é viável com um modelo local de 8B em horas de GPU ou com um modelo barato via API. A condição C roda em segundos.

### Testes de invariantes

| # | Teste | O que garante |
|---|---|---|
| 1 | `test_dead_dont_act` | Nenhum evento aceito de ator morto depois do `death` |
| 2 | `test_zombies_have_no_brain_calls` | Zumbis não geram `llm_calls`, falas nem votos |
| 3 | `test_population_conservation` | humanos + incubando + zumbis + mortos = N0 + spawns em todo tick |
| 4 | `test_no_resource_creation` | Comida e água totais não crescem sem evento do criador |
| 5 | `test_locked_door_blocks` | Nenhum `move` ou `bite` atravessa porta trancada ou barricada (Hypothesis) |
| 6 | `test_lock_requires_key_and_adjacency` | Trancar exige chave e adjacência |
| 7 | `test_one_vote_per_agent_per_proposal` e `test_vote_after_close_rejected` | Integridade institucional |
| 8 | `test_invalid_intent_no_state_change` | Com o ChaosBrain, o estado não muda, salvo o evento `action_rejected` |
| 9 | `test_no_label_leak` | Nenhum termo proibido nas percepções; em B, nenhum descritor do fenótipo A |
| 10 | `test_no_hidden_state_in_prompt` | "Canários" plantados em eventos invisíveis nunca aparecem no prompt |
| 11 | `test_rumor_provenance` | Toda memória `heard` aponta para um `speak` que o agente de fato ouviu |
| 12 | `test_deterministic_replay` | Mesma semente + MockBrain dão o mesmo SHA-256 do log; ReplayBrain reproduz execuções com LLM |
| 13 | `test_append_only` | UPDATE e DELETE em `events` falham pelo trigger |
| 14 | `test_metrics_monotone` | `t_contact ≤ t_notice`; quem nunca viu nada não tem `t_notice` |

A sequência de entregas recomendada é a seguinte. (1) Contratos, esquema SQL e os testes 3, 4, 8 e 13. (2) Núcleo, infecção e MockBrain, até o teste 12 passar byte a byte e as 10 sementes da condição C gerarem curvas comparadas ao SZR. (3) Renderizador de percepção e memória FTS5, com os testes 9 a 11. (4) OllamaBrain e ClaudeBrain, com cache e replay, e a taxa de JSON válido e de ações válidas medida num conjunto fixo de cerca de 200 situações. (5) Condições A e B com 10 sementes cada e relatório automático. Só depois entram o experimento das leis por prédio (instituições sem procedimento pré-carregado) e o visualizador Godot.

## Conclusão

A verificação mudou menos a arquitetura recomendada do que a régua para julgar demonstrações. Os projetos mais citados mostraram, no texto completo, palcos mais preparados do que suas manchetes: constituições e redatores dados, limiares fixos, uma única execução de 500 agentes, pesos de memória diferentes no código e no artigo. Isso não os invalida. Mostra que a pergunta certa sobre qualquer sociedade simulada, inclusive os vídeos do Mini Sociedade, é sempre **"mostre o log e diga o que foi semeado"**. Pela régua de hoje, o canal não passa no teste. Isso não prova encenação, mas desloca o ônus da prova. O próximo dado decisivo é barato: alguém assistir ao vídeo do zumbi e anotar a linha do tempo, as leis e se algum registro aparece na tela.

Para o Genesis, a oportunidade ficou mais nítida. Nenhum sistema verificado deixa os agentes escolherem o próprio procedimento de decisão, decide testemunhas só pela geometria ou grava o prompt e a resposta de cada chamada ligados ao evento produzido. Um PoC de 30 agentes que faça essas três coisas, com controle sem fenótipo de zumbi e condição sem LLM, já mede algo que a literatura ainda não mediu: **quanto do "perceberam o zumbi" é percepção e quanto é o roteiro cultural que o modelo traz pronto**.
