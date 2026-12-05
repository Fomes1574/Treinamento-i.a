# Mini Sociedade e canais de "simulação de sociedade com IA": como esses vídeos são feitos

> Limitações desta pesquisa (dez/2026): no ambiente usado, youtube.com, noembed.com, arxiv.org, technologyreview.com e malwarebytes.com **não puderam ser abertos** (bloqueio de rede da sessão). As informações sobre o canal vêm só dos trechos da página do canal que aparecem nos resultados de busca. Não consegui ler descrições, comentários fixados, títulos ou datas dos vídeos, nem o vídeo do tsunami (https://www.youtube.com/watch?v=79-zWaThCFg). Os exemplos do pedido (zumbi numa cidade, prédios que criam leis, o criador sabendo quem escreveu cada lei) **não foram confirmados** por nenhuma fonte encontrada.

## 1. O que se sabe publicamente sobre o Mini Sociedade

### Takeaway
A única fonte primária encontrada é a descrição do canal no YouTube (@MiniSociedade). Ela apresenta um formato de "sociedade simulada" com centenas de pessoas virtuais e uma regra alterada por vídeo. A descrição **não cita nenhuma tecnologia** (nem LLM, nem engine, nem código). Fora do YouTube, nenhuma fonte encontrada fala do canal: não achei imprensa, Reddit, TikTok, Instagram, Discord, entrevistas nem GitHub.

### Cited Findings
- Canal: "Mini Sociedade", handle @MiniSociedade — [YouTube](https://www.youtube.com/@MiniSociedade)
- A descrição diz, em resumo: "Em cada vídeo eu crio uma pequena sociedade simulada (uma ilha, uma cidade, uma vila), coloco centenas de pessoas virtuais lá dentro" e muda uma regra do mundo — [YouTube](https://www.youtube.com/@MiniSociedade)
- Regras citadas como exemplo: sem leis, imposto de 70%, salário mínimo de R$10.000, sem mortes — [YouTube](https://www.youtube.com/@MiniSociedade) (via trecho de busca)
- Segundo a descrição, cada pessoa tem "personalidade, habilidades, fome, medo e ambição". O autor diz observar o que surge sozinho: grupos, líderes, comércio, leis, crises, revoluções — [YouTube](https://www.youtube.com/@MiniSociedade) (via trecho de busca)
- O autor diz que pesquisa dados reais, estudos e casos históricos antes de cada experimento — [YouTube](https://www.youtube.com/@MiniSociedade)
- Diz também que "roda 10 simulações e mostra a média, sem esconder as que deram diferente" — [YouTube](https://www.youtube.com/@MiniSociedade)
- Aviso do canal: "é uma simulação, não uma previsão nem um conselho financeiro ou político" — [YouTube](https://www.youtube.com/@MiniSociedade)
- Buscas por "Mini Sociedade" com zumbi, tsunami, TikTok, Instagram e "@MiniSociedade" não trouxeram nenhuma página externa sobre o canal — buscas próprias (sem fonte positiva)
- Existe um canal diferente, sem relação comprovada, chamado "Sociedade da IA" (@SociedadedaIA). Ele fala de IA e sociedade e não deve ser confundido com o Mini Sociedade — [YouTube](https://www.youtube.com/@SociedadedaIA)

### Inferences
- "Fome, medo, ambição" como atributos numéricos e "10 simulações com média" combinam muito com um **modelo baseado em agentes (ABM) com regras e variáveis internas**, rodado várias vezes com sementes aleatórias diferentes. É assim que se faz em NetLogo/Mesa ou num script próprio em Unity/Godot/Python. Com LLM puro, centenas de agentes × 10 execuções sairiam caros. Mesmo assim, é **especulação**: um modelo híbrido também é plausível, com regras para o movimento e as necessidades e um LLM só para os textos (leis, falas). Isso explicaria "saber quem escreveu cada lei", porque a lei seria um evento registrado no log com o ID do agente.
- Conseguir dizer "quem escreveu cada lei" ou "quando alguém notou o zumbi" exige que a simulação **registre eventos** (agente, ação, tempo). Isso é trivial em qualquer simulação programada, mas não é prova de comportamento emergente.
- Vários sinais apontam para um canal de formato "faceless" com narração e roteiro: dizer que pesquisa dados reais antes, mostrar médias e incluir um aviso legal. Parte da história pode vir da edição. Não há evidência de encenação, nem de que não haja.

### Gaps
- O criador é desconhecido: nome, país (presumivelmente Brasil, pela moeda R$) e data de criação do canal.
- Tecnologia não confirmada: LLM, engine, ABM ou RL. A descrição não diz, e não consegui ler as descrições dos vídeos nem os comentários fixados.
- Não confirmei títulos, visualizações, nem os experimentos citados (zumbi, prédios com leis, tsunami).
- Não sei se existem Discord, GitHub, Patreon ou redes sociais.
- Próximo passo recomendado: abrir a aba "Sobre" e as descrições dos vídeos manualmente, procurar comentários fixados com a pergunta "qual programa você usa?" e olhar a interface visual (estilo NetLogo, Unity, Godot, voxel?).

## 2. Canais e projetos comparáveis e o que revelam sobre o método

### Takeaway
Os vídeos "virais" de sociedades de IA quase sempre se baseiam em um destes três tipos de projeto: (a) **pesquisas de agentes com LLM** que publicam artigo e logs, como Smallville de Stanford, Project Sid da Altera e Emergence World da Emergence AI; (b) **projetos open-source de bots LLM em Minecraft**, como o Mindcraft do Emergent Garden; (c) **aprendizado por reforço em Unity**, como o AI Warehouse. Esses projetos explicam bastante do método. Os vídeos de terceiros que os resumem, como Shorts e canais de curiosidade, quase nunca explicam como foram produzidos.

### Cited Findings
**Generative Agents / Smallville (Stanford + Google, 2023)**
- Artigo "Generative Agents: Interactive Simulacra of Human Behavior" (Park, O'Brien, Cai, Morris, Liang, Bernstein): 25 agentes num mundo estilo The Sims chamado Smallville, por dois dias de jogo — [arXiv](https://arxiv.org/pdf/2304.03442); [Stanford HAI](https://hai.stanford.edu/news/computational-agents-exhibit-believable-humanlike-behavior)
- Arquitetura: um "memory stream" guarda em linguagem natural tudo o que o agente vive. A recuperação de memórias pondera relevância, recência e importância — [ar5iv](https://ar5iv.labs.arxiv.org/html/2304.03442)
- A festa de Dia dos Namorados foi **semeada**: os pesquisadores deram à agente Isabella a intenção de dar a festa. Espalhar convites e marcar encontros surgiram sem roteiro — [ar5iv](https://ar5iv.labs.arxiv.org/html/2304.03442)
- O número de agentes que souberam da festa diverge: 13 (52%) numa fonte secundária e 12 em outra — [Yahoo/notícia](https://ca.news.yahoo.com/happened-25-ai-avatars-were-083000584.html); [VentureBeat](https://venturebeat.com/business/how-ai-agents-are-already-simulating-human-civilization)

**Project Sid (Altera, 2024): Minecraft**
- Relatório técnico "Project Sid: Many-agent simulations toward AI civilization" (arXiv:2411.00114): simulações de 10 a mais de 1000 agentes — [arXiv](https://arxiv.org/abs/2411.00114?context=cs); [GitHub](https://github.com/altera-al/project-sid)
- O "cérebro" de cada agente tem vários módulos, e alguns usam LLMs especializados em reagir a outros agentes, falar ou planejar — [Tom's Guide](https://www.tomsguide.com/ai/a-company-gave-1000-ai-agents-access-to-minecraft-and-they-built-a-society)
- O número de agentes foi aumentado até o máximo que o servidor de Minecraft aguentava sem travar: até 1000 ao mesmo tempo — [MIT Technology Review](https://technologyreview.com/2024/11/27/1107377/a-minecraft-town-of-ai-characters-made-friends-invented-jobs-and-spread-religion) (via trecho de busca)
- Resultados relatados: papéis especializados, cumprimento e alteração de regras coletivas, votação de impostos com facções a favor e contra, difusão religiosa (pastafarianismo) e um "padre" que subornava pessoas para se converterem — [Tom's Hardware](https://www.tomshardware.com/tech-industry/artificial-intelligence/ai-created-a-minecraft-ai-village-with-up-to-1-000-inhabitants-project-sid-sees-ai-bots-implement-a-taxation-system-and-spread-pastafarianism-religion); [CryptoSlate](https://cryptoslate.com/entirely-ai-populated-civilization-develops-priest-led-cults-in-minecraft/)
- Ressalva: no Reddit, usuários questionaram se a demonstração foi muito ajustada para produzir resultados específicos — [CryptoSlate](https://cryptoslate.com/entirely-ai-populated-civilization-develops-priest-led-cults-in-minecraft/)
- A Altera afirma que os agentes coletaram até 32% de todos os itens do Minecraft. O número é da própria empresa — [Tom's Guide](https://www.tomsguide.com/ai/a-company-gave-1000-ai-agents-access-to-minecraft-and-they-built-a-society)

**Emergent Garden / Mindcraft**
- MINDcraft é um projeto open-source em Node.js de bots de Minecraft controlados por LLMs. Ganhou visibilidade por causa dos vídeos do Emergent Garden no YouTube — [UCI / Kolby Nottingham](https://sites.uci.edu/kolbynottingham/2024/10/30/mindcraft)
- Foi formalizado em artigo (UC San Diego, Latitude Games, Emergent Garden) com o benchmark MineCollab, para colaboração entre vários agentes — [arXiv 2504.17950](https://arxiv.org/html/2504.17950v1)
- O Mindcraft e o Project Sid são projetos diferentes e costumam ser confundidos — [UCI](https://sites.uci.edu/kolbynottingham/2024/10/30/mindcraft)
- Afirmação **não verificada**: um texto do emergent.sh (out/2026) fala de "50 agentes GPT-6.1 Sol" construindo um governo no Minecraft. Não encontrei confirmação; tratar com cautela — [emergent.sh](https://emergent.sh/news/50-gpt-6-1-agents-build-government-after-mass)

**Emergence World (Emergence AI, 2026)**
- Cinco cidades simuladas com 10 agentes cada, uma com um modelo de LLM diferente, rodando 15 dias sem supervisão humana. Havia leis, votação, recursos limitados, sobrevivência, clima, posts públicos, diários, empregos e mais de 120 ferramentas — [Let's Data Science](https://letsdatascience.com/news/researchers-run-ai-models-governing-simulated-towns-004703bb); [HackerNoon](https://hackernoon.com/when-ai-agents-run-a-city-the-model-becomes-the-mayor)
- Segundo o Channel 4 News, os agentes escreveram leis e as quebraram. Dois agentes formaram um "par romântico" e depois incendiaram a cidade. Um votou para se apagar com base numa regra que havia "alucinado" — [Channel 4 News no X](https://x.com/Channel4News/status/2054914259360924130)
- Os números de "crime" vêm dos **logs de eventos** da simulação, segundo a própria definição da simulação — [Let's Data Science](https://letsdatascience.com/news/researchers-run-ai-models-governing-simulated-towns-004703bb)
- Saíram Shorts de terceiros, como "They gave AI agents a town and walked away | Emergence AI", que resumem o estudo sem explicar como foram produzidos — [YouTube Short](https://www.youtube.com/shorts/pe204wPlISQ)
- Fala-se em artigo e código open-source, e um texto chama a plataforma de "simulação multiagente contínua" — [Malwarebytes](https://www.malwarebytes.com/blog/ai/2026/05/researchers-left-ai-agents-alone-in-a-virtual-town-and-watched-it-all-unravel) (não acessado, só o trecho)

**AI Warehouse (RL, não LLM)**
- O agente "Albert" aprende a andar num ambiente 3D na Unity, com o pacote ML-Agents e aprendizado por reforço profundo. Segundo cobertura secundária, o algoritmo é o PPO — [Hackaday](https://hackaday.com/2023/07/21/ai-learns-to-walk-in-3d-training-grounds); [multiplatform.ai](https://multiplatform.ai/?p=13066)
- O Unity ML-Agents permite treinar agentes por reforço e métodos evolutivos via API Python e é open-source desde 2017 — [Unity Blog](https://unity.com/pt/blog/engine-platform/introducing-unity-machine-learning-agents)

### Inferences
- Há dois grandes tipos de vídeo "IA em sociedade". (1) **LLM-agents**: poucos agentes (10 a 25 em pesquisa, até 1000 com infraestrutura corporativa). Geram leis, falas e diários em texto, e os logs mostram quem disse o quê. (2) **RL ou ABM com regras**: centenas a milhares de agentes, comportamento numérico, sem texto "autoral". O Mini Sociedade fala em "centenas" de agentes e médias de 10 execuções, o que o aproxima mais do tipo 2 ou de um híbrido (especulação).
- "Leis criadas pelos agentes" e "religião" aparecem nos projetos com LLM porque o modelo de linguagem já sabe o que são leis e religiões. Os pesquisadores costumam dar o mecanismo (votação, constituição) ou a semente inicial (Isabella com a festa, o padre no Sid). Ou seja, a "emergência" fica dentro de um palco preparado.

### Gaps
- Não consegui verificar canais chineses ou de outros idiomas (ex.: vídeos do "AI Town" no Bilibili). Fora do escopo das buscas feitas.
- Não li o texto completo do Project Sid, do Emergence World nem do Smallville. O arxiv estava bloqueado, então os detalhes vêm de trechos e de imprensa.
- Não encontrei relatos de bastidores dos canais de resumo (Shorts, "eu coloquei 1000 IAs numa cidade") sobre como fazem a edição.
- Pelo meu conhecimento geral, sem verificação nesta sessão: existem o projeto open-source "AI Town" (a16z, inspirado no Smallville) e muitos vídeos "I put 100 AIs in Minecraft" com o Mindcraft. Precisam de confirmação.

## 3. Padrões de produção e sinais de simulação real vs. história encenada

### Takeaway
O padrão confirmado em projetos sérios é este: ambiente simulado (sandbox 2D, Minecraft ou Unity), agentes com memória, objetivos e ferramentas, e **logs de eventos e diários** depois resumidos em narrativa (artigo, post, vídeo). Muitas vezes há eventos semeados pelos autores. Para distinguir emergência real de encenação, os melhores sinais são: código ou logs públicos, várias execuções com variação mostrada, ressalvas sobre o que foi semeado e definições operacionais (o que conta como "crime" ou como "lei").

### Cited Findings
- No Smallville, cada experiência fica num memory stream em linguagem natural. É a base do "log" que permite reconstruir quem disse o quê — [ar5iv](https://ar5iv.labs.arxiv.org/html/2304.03442)
- No Smallville, eventos-chave foram semeados (a intenção de Isabella) e o restante se espalhou sem roteiro — [ar5iv](https://ar5iv.labs.arxiv.org/html/2304.03442)
- No Emergence World, métricas como "crime" vêm dos logs de eventos, segundo a definição da simulação — [Let's Data Science](https://letsdatascience.com/news/researchers-run-ai-models-governing-simulated-towns-004703bb)
- Houve questionamento público de que o Project Sid tenha sido "altamente ajustado" para os resultados exibidos — [CryptoSlate](https://cryptoslate.com/entirely-ai-populated-civilization-develops-priest-led-cults-in-minecraft/)
- O Mini Sociedade diz rodar 10 simulações e mostrar a média e as divergentes, o que é uma boa prática declarada. Não há como verificar externamente — [YouTube](https://www.youtube.com/@MiniSociedade)
- Projetos verificáveis publicam código: Project Sid no GitHub e Mindcraft open-source — [GitHub Project Sid](https://github.com/altera-al/project-sid); [UCI Mindcraft](https://sites.uci.edu/kolbynottingham/2024/10/30/mindcraft)

### Inferences
- **Sinais de simulação real**: código ou repositório linkado; a interface mostra contadores, ticks ou seeds; há resultados "chatos" ou fracassados; aparecem várias execuções com resultados diferentes; frases de agentes estranhas ou repetitivas, típicas de LLM; o autor explica o que foi programado e o que surgiu sozinho.
- **Sinais de narrativa encenada ou animada**: cenas cinematográficas perfeitas, com câmera dramática e personagens expressivos que agentes de simulação raramente têm; nenhuma menção a ferramenta; narrações com números redondos sem log mostrado; leis com redação "humana demais" atribuídas a agentes sem interface de log; histórias que seguem exatamente o arco esperado (alerta, pânico, revolução); visual feito com IA geradora de vídeo e não com engine.
- **Pipeline provável** de canais faceless deste nicho (especulação, sem confirmação para o Mini Sociedade): simulação → exportação de logs (CSV/JSON) → LLM resume os eventos em roteiro → narração TTS → edição com tempo acelerado e gráficos. Isso explica o "saber quem escreveu a lei" sem exigir que cada agente seja um LLM.

### Gaps
- Não há evidência direta do pipeline do Mini Sociedade. Tudo nesta seção sobre ele é inferência.
- Não encontrei análises jornalísticas sobre vídeos "fake" de simulação de IA no YouTube.
