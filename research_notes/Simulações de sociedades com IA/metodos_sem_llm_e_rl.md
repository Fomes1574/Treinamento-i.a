# Métodos sem LLM para sociedades de agentes autônomos e comportamento emergente: game AI clássica, modelagem baseada em agentes (ABM) e aprendizado por reforço/evolutivo

> Notas de pesquisa, dezembro de 2026. Limite de método: o WebFetch para openai.com e arxiv.org foi bloqueado pela rede da sessão (ENOTFOUND). Por isso, os números de artigos hospedados nesses domínios vêm de trechos de busca e de fontes secundárias, e não do texto completo. Quando um item vem de conhecimento prévio e não tem fonte verificada nesta sessão, ele está marcado como tal em "Inferências" ou "Lacunas".

## 1. Game AI clássica: utility AI (The Sims), GOAP (F.E.A.R.), behavior trees, HTN, Dwarf Fortress, RimWorld, Crusader Kings, Nemesis

### Takeaway
A game AI clássica produz "sociedades" críveis com regras baratas e determinísticas. Os quatro padrões dominantes são: utility AI (pontuar necessidades e ações), planejamento GOAP/HTN, behavior trees e "objetos inteligentes" que anunciam o que oferecem. Aqui a emergência vem menos da inteligência de cada agente e mais da densidade da simulação, de um diretor/storyteller que injeta eventos e de um registro persistente de quem fez o quê: o Legends mode do Dwarf Fortress e as memórias do sistema Nemesis. Esse registro é exatamente a peça que falta à maioria das simulações com LLM.

### Cited Findings
**Utility AI / The Sims (necessidades e motivos)**
- The Sims usa utility AI baseada em necessidades. Cada personagem calcula pontuações ponderadas para as interações com base em medidores internos de motivos que vão de -100 a 100. No jogo original, os motivos eram fome, conforto, higiene, bexiga, energia, diversão, social e ambiente (room) — [GMTK, "The Genius AI Behind The Sims" (transcrição)](https://amara.org/subtitles/cVoJS4OdmVql/en/1/download/The%20Genius%20AI%20Behind%20The%20Sims.en.txt); [Game Industry Library](https://gameindustrylibrary.com/documents/gmtk-the-genius-ai-behind-the-sims)
- "Smart objects": todo objeto carrega dados de "advertising", importados de planilhas Excel, que anunciam quanto satisfazem cada necessidade. Segundo relatos da equipe de Will Wright, eles fizeram "as pessoas muito burras e o ambiente e os objetos muito inteligentes". Efeito colateral conhecido: uma pia de banheiro com anúncio alto acaba sendo usada para lavar louça — [Northwestern, "The Sims Under the Hood" (palestra, 2002)](https://users.cs.northwestern.edu/~forbus/c95-gd/lectures/The_Sims_Under_the_Hood_files/outline.htm); [GMTK](https://amara.org/subtitles/cVoJS4OdmVql/en/1/download/The%20Genius%20AI%20Behind%20The%20Sims.en.txt)
- Will Wright disse que a IA original era "boa demais": "quase tudo que o jogador fazia era pior do que os Sims no piloto automático" — [PC Gamer](https://www.pcgamer.com/games/the-sims/will-wright-says-the-original-sims-ai-was-actually-too-good-almost-anything-the-player-did-was-worse-than-the-sims-running-on-autopilot)
- No The Sims 3, o próprio ambiente tem "motivos" de nível populacional, como manter equilíbrio de gênero 50/50 ou 80% de emprego, e um mapa de objetos por "commodity" (necessidade) acelera as buscas. Fonte menos confiável: GMTK e um suposto ex-programador de IA nos fóruns da EA — [GMTK](https://amara.org/subtitles/cVoJS4OdmVql/en/1/download/The%20Genius%20AI%20Behind%20The%20Sims.en.txt); [Fórum EA](https://forums.ea.com/discussions/the-sims-4-general-discussion-en/qa-with-alleged-lead-ai-programmer-for-sims-4/292168)

**GOAP / F.E.A.R.**
- Jeff Orkin (Monolith / MIT Media Lab), GDC 2006, "Three States and a Plan: The AI of F.E.A.R.": a máquina de estados tem apenas três estados (Goto, Animate, UseSmartObject). O A* planeja tanto caminhos quanto sequências de ações, num planejador derivado do STRIPS — [GDC Vault](https://gdcvault.com/play/1013394/Three-States-and-a-Plan); [PDF do artigo](https://pages.cs.wisc.edu/~dyer/cs540/handouts/gdc2006_orkin_jeff_fear.pdf)
- Artigo anterior de Orkin sobre a arquitetura de agente/GOAP (2005) — [PDF](https://www.cs.uky.edu/~sgware/reading/papers/orkin2005agent.pdf)

**Behavior trees (Halo 2)**
- Damian Isla, GDC 2005, "Handling Complexity in the Halo 2 AI": a IA é um "behavior DAG" com cerca de 50 comportamentos. A seleção dos filhos é por prioridade, e "impulsos" criam ligações dinâmicas. É a origem canônica das behavior trees em jogos — [Game Developer (Gamasutra)](https://gamedeveloper.com/programming/gdc-2005-proceeding-handling-complexity-in-the-i-halo-2-i-ai)
- Behavior trees se inspiram em FSMs hierárquicas e em planejamento, mas não são planejadores. FSMs foram substituídas em boa parte por BTs e GOAP — [UT Austin CS354R](https://www.cs.utexas.edu/~theshark/courses/cs354r/lectures/cs354r-18.pdf); [Wikipedia: Behavior tree](https://Www.wikipedia.org/wiki/Behavior_tree_(artificial_intelligence,_robotics_and_control))

**RimWorld: "storyteller"**
- Tynan Sylvester, GDC 2017, "RimWorld: Contrarian, Ridiculous, and Impossible Design Methods": a equipe definiu RimWorld "não como um jogo, mas como um gerador de histórias". O storyteller é um "algoritmo que gera eventos a partir de um banco de dados categorizado, com base em algumas estatísticas sobre o que está acontecendo no jogo" — [GDC Vault](https://gdcvault.com/play/1024686/-RimWorld-Contrarian-Ridiculous-and); [Game Developer](https://gamedeveloper.com/design/video-how-i-rimworld-i-found-success-through-ridiculous-contrarian-design)
- Os storytellers do jogo: Cassandra Classic (tensão que sobe e desce em curva clássica), Phoebe Chillax (mais tranquila) e Randy Random (sem estrutura narrativa). Não está confirmado que a palestra de 2017 cite cada um pelo nome — [Wikipedia: RimWorld](https://Www.wikipedia.org/wiki/RimWorld); [Game Developer: RimWorld, Dwarf Fortress e narrativa procedural](https://gamedeveloper.com/design/rimworld-dwarf-fortress-and-procedurally-generated-story-telling)

**Dwarf Fortress: profundidade de simulação e Legends mode**
- Tarn Adams (GDC 2017): o Legends mode "permite ler as histórias" e, quando se fala de geração de mundo, as pessoas voltam a lê-las. O número de versão representava cerca de 42% de um plano de aproximadamente 2.600 features — [PC Gamer, "42% towards simulating existence"](https://pcgamer.com/dwarf-fortress-creator-on-how-hes-42-towards-simulating-existence)
- O Legends mode mostra mapas, histórias de cada civilização e de qualquer figura que viveu ou morreu no mundo gerado. A história roda pelo número de anos escolhido nos parâmetros de geração — [DF Wiki: Legends](https://dwarffortresswiki.org/index.php/Legend)
- Exportação estruturada: no Legends mode, a tecla "x" gera um XML com a história do mundo. Esse XML pode passar de 1 GB em mundos longos com muitas figuras históricas. O `exportlegends` do DFHack produz um `legends_plus.xml` mais detalhado para ferramentas externas, como o Legends Browser. Há visualizadores de terceiros (Legends Viewer, para 0.47 e anteriores; Legendary Gopher) — [DF Wiki: XML dump](https://dwarffortresswiki.org/index.php/XML_dump); [DFHack exportlegends](https://dfhack.readthedocs.io/en/latest/docs/tools/exportlegends.html); [DF Wiki: Legends viewer](https://dwarffortresswiki.org/Utility:Legends_viewer)
- Tarn Adams sobre as emoções dos anões: eles podem "ter emoções maiores, cometer erros maiores" — [PC Gamer](https://www.pcgamer.com/games/sim/dwarf-fortress-dwarves-are-more-human-than-human-creator-says-theyre-allowed-to-embody-bigger-emotions-theyre-allowed-to-make-bigger-mistakes-theyre-allowed-to-do-anything); entrevistas técnicas: [Game Developer, "The making of Dwarf Fortress"](https://gamedeveloper.com/design/interview-the-making-of-dwarf-fortress)

**Crusader Kings III: IA de personagem**
- Dev diary da Paradox: a personalidade deve afetar como a IA gasta o ouro e em quê. Olhando os traços de um personagem de IA, deve ser possível "dizer, grosso modo, o que ele está tramando". Há atributos de IA derivados dos traços, como Boldness (quanto o Dread afeta o personagem). Traços de personalidade alteram o ganho de stress e dirigem o comportamento — [CK3 Dev Diary #104 "AI AI AI"](https://forum.paradoxplaza.com/forum/threads/ck3-dev-diary-104-ai-ai-ai.1539411/); [CK3 Dev Diary #58 (stress/traits)](https://forum.paradoxplaza.com/forum/threads/ck3-dev-diary-58-stre-ss-tching-the-traits.1472092); [SegmentNext](https://segmentnext.com/crusader-kings-3-characters-and-personalities/)
- Limitação relatada por jogadores: em alguns casos a IA age de forma igual, independentemente da personalidade. Um exemplo é um personagem tímido e compassivo que chantageia — [Steam discussions](https://steamcommunity.com/app/1158310/discussions/0/2966141980969364055)

**Shadow of Mordor / Shadow of War: sistema Nemesis**
- Chris Hoge (Monolith), GDC 2018, sobre o design do Nemesis: o objetivo era criar uma relação antagônica entre o jogador e inimigos que lembram encontros anteriores e mudam por causa deles — [Game Developer](https://gamedeveloper.com/design/video-how-the-nemesis-system-in-i-shadow-of-war-i-was-designed)
- Patente US20160279522A1 ("Nemesis characters, nemesis forts, social vendettas, and followers in computer games"): pedida em 2015, concedida pelo USPTO em fevereiro de 2021 e válida até cerca de 2035, segundo a imprensa. Implicação prática: replicar um sistema de nêmesis tem risco jurídico nos EUA — [GameSpot](https://gamespot.com/articles/warner-bros-now-has-a-patent-for-shadow-of-mordors-nemesis-system/1100-6487210/); [VGC](https://videogameschronicle.com/news/warner-bros-receives-criticism-for-patenting-shadow-of-mordors-nemesis-system)

### Inferences
- Como a emergência surge na game AI: (a) regras locais simples aplicadas a muitos agentes e objetos (The Sims, Dwarf Fortress); (b) um diretor/storyteller que mede o estado global e injeta perturbações (RimWorld); (c) memória persistente de relações e eventos que muda o comportamento futuro (Nemesis, Legends); (d) o próprio jogador, que interpreta e narra o caos ("apofenia"). A maior parte das "histórias" do Dwarf Fortress surge da leitura humana de logs estruturados, e não de agentes com intenções narrativas.
- O Legends mode é um ótimo modelo de dados para registrar "quem fez o quê": uma tabela de figuras históricas (IDs estáveis), uma tabela de eventos tipados (tipo, ano, participantes, local, artefato) e uma de entidades/sítios, exportáveis em XML. Para um sistema com LLM, isso sugere um event log append-only e tipado como fonte da verdade, com o LLM usado só para narrar ou resumir. O LLM não deveria ser o depósito de memória.
- Comparação (conhecimento prévio da indústria, não verificado nesta sessão): utility AI escala bem e é fácil de ajustar, mas tende a ser míope. GOAP gera planos novos, mas é caro com muitos agentes e difícil de depurar. Behavior trees são previsíveis e fáceis de autorar, mas pouco emergentes. HTN dá controle de alto nível com decomposição de tarefas (usado em Killzone 2/3 e Horizon Zero Dawn, segundo GDC/Game AI Pro; ver Lacunas).
- Uso típico em projetos LLM: o LLM define objetivos, prioridades ou pesos de necessidade; utility/BT/GOAP executa a ação quadro a quadro de forma barata e determinística.

### Gaps
- Não obtive fonte primária verificada para o uso de HTN em Killzone 2 (Guerrilla, GDC 2009 / "Killzone 2 multiplayer bots") nem em Horizon Zero Dawn. Ficou como conhecimento prévio não confirmado.
- Não encontrei documentação oficial da estrutura `ai_will_do` / `ai_personalities` do CK3. Ela existe nos arquivos de script do jogo e na wiki de modding, que não foram verificados.
- Não encontrei uma entrevista de Tarn Adams dedicada especificamente à geração de história (o detalhe do algoritmo de worldgen). As entrevistas encontradas são gerais.
- O texto completo da patente do Nemesis e a palestra de Hoge não foram lidos diretamente.

## 2. Modelagem baseada em agentes (ABM): NetLogo, Mesa, Sugarscape, violência civil de Epstein, epidemias/zumbis, Schelling, normas e instituições (Ostrom)

### Takeaway
A ABM é a tradição científica de "fazer crescer" fenômenos sociais a partir de regras locais, a "ciência social generativa" de Epstein: "se você não consegue fazê-lo crescer, não o explicou". Modelos minúsculos geram desigualdade (Sugarscape), segregação (Schelling), revoltas súbitas (violência civil) e normas e instituições (Axelrod, modelos inspirados em Ostrom). As ferramentas são maduras e baratas: NetLogo e Mesa rodam milhares de agentes num laptop. Os limites principais são a reprodutibilidade, a sensibilidade a parâmetros e o fato de os agentes serem simples demais para comportamento linguístico ou cultural rico.

### Cited Findings
**Ferramentas**
- Mesa 3 (Python): artigo no JOSS, "Mesa 3: Agent-based modeling with Python in 2025" (ter Hoeven, Kwakkel, Hess, Pike, Wang, rht, Kazil), publicado em 28/03/2025, DOI 10.21105/joss.07668. Primeiro lançamento em 2014. Tem a ambição de ser "a alternativa em Python a NetLogo, Repast ou MASON". O Mesa 3.0 trocou os schedulers por `AgentSet`. O PyPI/GitHub mostram versões 3.5.x e um Mesa 4 em pré-lançamento — [JOSS](https://joss.theoj.org/papers/10.21105/joss.07668); [GitHub mesa](https://github.com/projectmesa/mesa); [Zenodo Mesa 3.0.0](https://zenodo.org/records/14059185); [PyPI](https://pypi.org/project/Mesa)
- O NetLogo (Northwestern CCL) tem na biblioteca de modelos implementações prontas de Sugarscape e Rebellion (violência civil) — [NetLogo Sugarscape 3](https://ccl.northwestern.edu/netlogo/models/Sugarscape3WealthDistribution); [NetLogo Rebellion](https://ccl.northwestern.edu/netlogo/models/Rebellion)

**Sugarscape (economia emergente e desigualdade)**
- Epstein e Axtell, *Growing Artificial Societies* (Brookings, 1996). Agentes num grid colhem açúcar. Ao adicionar um segundo recurso (especiaria) e troca, emerge um mercado — [Brookings](https://www.brookings.edu/books/growing-artificial-societies)
- Até a versão mais simples gera uma distribuição de riqueza fortemente assimétrica, com poucos agentes concentrando a maior parte. O NetLogo mede isso com curva de Lorenz e coeficiente de Gini. Nenhuma regra direciona à desigualdade: ela emerge das interações — [NetLogo Sugarscape 3](https://ccl.northwestern.edu/netlogo/models/Sugarscape3WealthDistribution); [Science News (arquivo UC Davis)](https://www.math.ucdavis.edu/~saito/data/science-news/original%20CD/software/SNData/10520)
- Ressalva: é difícil replicar exatamente as regras originais, e os resultados do livro nem sempre são reproduzíveis — [Wikipedia: Sugarscape](https://en.wikipedia.org/wiki/Sugarscape)

**Violência civil (Epstein, 2002)**
- "Modeling civil violence: An agent-based computational approach", PNAS 99 supl. 3 (2002), pp. 7243–7250. Tem duas variantes: uma autoridade central que suprime rebelião descentralizada, e uma autoridade que tenta conter violência entre dois grupos étnicos — [PMC128592](https://pmc.ncbi.nlm.nih.gov/articles/PMC128592); [Brookings](https://www.brookings.edu/articles/modeling-civil-violence-an-agent-based-computational-approach/)
- Queixa (grievance) G = H(1−L), com H = privação (hardship) e L = legitimidade percebida. A rebelião depende também do risco percebido (polícia por perto) e da aversão a risco individual. A autoridade pode impor estabilidade superficial apesar da hostilidade disseminada, mas há "tipping points" que produzem surtos endógenos de violência — [Working paper Brookings (PDF)](https://www.brookings.edu/wp-content/uploads/2016/06/cviolence.pdf)
- Crítica: Thron e Jackson (2015) argumentam que não há tipping points verdadeiros (o comportamento muda suavemente com os parâmetros) e que o modelo é mais fenomenológico do que explicativo — [arXiv 1501.05838](https://arxiv.org/pdf/1501.05838)

**Epidemias / zumbis (SIR)**
- Munz, Hudea, Imad e Smith (2009), "When Zombies Attack!": um modelo tipo SIR (SZR) com duas transmissões por ação de massas (zumbis infectam; humanos destroem zumbis; mortos "reciclam" em zumbis). Conclusão: a coexistência é impossível, e no cenário básico os suscetíveis são erradicados rapidamente. Há variantes com latência e quarentena parcial — [PDF (UPenn)](https://www.math.upenn.edu/~ted/210S20/CourseNotes/Zombies.pdf); [Living on Earth (PDF)](https://www.loe.org/images/content/091023/Zombie%20Publication.pdf)
- Críticas: Blais e Witkowski (2013) apontam erros de programação, com parâmetros errados por um fator de 1.000. O termo de "reciclagem" não tem análogo em doenças reais. Allen, Jens e Wendt (2022) reanalisam e concluem que os humanos podem sobreviver — [Blais & Witkowski (UMD)](https://terpconnect.umd.edu/~jzsimon/hlsc374/ref/Blais+Witkowski-handout-2013.pdf); [arXiv 2207.12195](https://arxiv.org/pdf/2207.12195)

**Normas e instituições**
- Axelrod (1986), "An Evolutionary Approach to Norms", APSR 80(4):1095–1111. Um "jogo de normas" com 20 agentes definidos por boldness (ousadia de violar) e vengefulness (disposição de punir), evoluídos por algoritmo genético. Normas só se estabilizam com metanormas, isto é, punir quem não pune — [PDF (U. Michigan)](https://public.websites.umich.edu/~axe/Axelrod%20Norms%20APSR%201986%20(2).pdf); [JASSS: modelos de metanormas](https://jasss.soc.surrey.ac.uk/12/1/6/appendixB/Axelrod1986.html)
- Replicação: Galán e Izquierdo (2005) mostraram que os resultados de Axelrod são menos robustos do que o desejado (dependem de parâmetros e do tempo de simulação) — [JASSS 8(3)/2](https://jasss.soc.surrey.ac.uk/8/3/2.html)
- ABM com os princípios de design de Ostrom (hortas comunitárias, JASSS 2021): nem todos os princípios aumentam a participação, que depende de combinações específicas. Sanções nem sempre ajudam e podem ser contraproducentes — [JASSS 24(3)/3](https://jasss.soc.surrey.ac.uk/24/3/3.html)
- Emergência institucional em recursos comuns: uma replicação com a gramática ADICO de instituições (TU Delft), e Vallino (2013), que compara instituições endógenas e exógenas no manejo florestal e conclui que a fiscalização é necessária — [TU Delft](https://research.tudelft.nl/files/120464512/7.pdf); [Vallino 2013, Ecology and Society](https://iris.unito.it/retrieve/1026ecf1-108a-45ae-9361-00423d1a85bc/Vallino%202013%20Ecology%20and%20Society.pdf)

### Inferences
- Como a emergência surge na ABM: regras locais com feedback (acúmulo de riqueza → mais visão e mobilidade → mais riqueza; vizinhos insatisfeitos → mudança → nova insatisfação) produzem padrões macro (Gini alto, segregação, cascatas de revolta) que nenhum agente "quer". Isso contrasta com simulações com LLM, em que os agentes têm intenções ricas mas poucas interações quantitativas.
- Pergunta "em quanto tempo uma epidemia seria detectada": a ABM/SIR responde com a curva de crescimento inicial (R0, tempo de duplicação) mais um limiar de detecção (por exemplo, N casos visíveis ou certa fração da população). Em um projeto híbrido, um SIR/SEIR barato roda no "nível mundo", e os agentes LLM só percebem sintomas e rumores, o que permite medir a defasagem entre o início da infecção e a "descoberta" social.
- Schelling: o modelo clássico (1971) mostra segregação forte a partir de preferências fracas (por exemplo, querer pelo menos cerca de 30% de vizinhos iguais). É conhecimento consolidado, mas não foi verificado com fonte nesta sessão (ver Lacunas). Está disponível na biblioteca do NetLogo e nos exemplos do Mesa.
- A ABM fornece "física social" calibrável e barata (economia, epidemias, instituições), sobre a qual agentes LLM podem tomar decisões de alto nível. Também serve como baseline de validação: se o sistema LLM não reproduz fatos estilizados conhecidos (Gini, segregação), há algo errado.

### Gaps
- Não busquei especificamente a fonte primária do Schelling (1971, *Journal of Mathematical Sociology*) nem números exatos de limiar.
- O livro *Generative Social Science* (Epstein, 2006, Princeton) e a frase "If you didn't grow it, you didn't explain it" não foram verificados com URL nesta sessão.
- Não encontrei estudos ABM específicos de "tempo até detecção" de um surto de zumbis. O modelo Munz et al. é contínuo (EDOs), não baseado em agentes.

## 3. Aprendizado por reforço multiagente e métodos evolutivos: hide-and-seek, Neural MMO, Melting Pot, XLand, comunicação emergente, neuroevolução

### Takeaway
No RL multiagente, a emergência surge de autocurrículos: cada estratégia nova de um lado cria pressão para o outro, como no hide-and-seek da OpenAI, com 6 fases, incluindo construção de fortes e "box surfing". Também surge de distribuições enormes de tarefas (XLand) e de benchmarks de dilemas sociais (Melting Pot). Os resultados impressionam, mas custam caro: centenas de milhões a centenas de bilhões de passos de ambiente. Os comportamentos são estreitos, não linguísticos e difíceis de interpretar. Neuroevolução (Karl Sims, 1994) e canais como AI Warehouse (Unity ML-Agents) mostram locomoção e "trapaças" emergentes por otimização de fitness.

### Cited Findings
**OpenAI hide-and-seek (Baker et al., ICLR 2020)**
- "Emergent Tool Use From Multi-Agent Autocurricula": a partir de um jogo de esconde-esconde em equipes, surgiram seis estratégias e contra-estratégias distintas, "algumas das quais não sabíamos que o ambiente suportava". As fases: perseguir/fugir → escondedores constroem fortes com caixas → buscadores usam rampas → escondedores travam as rampas → "box surfing" → escondedores travam tudo — [OpenAI blog](https://openai.com/index/emergent-tool-use); [arXiv 1909.07528](https://arxiv.org/pdf/1909.07528); [ICLR 2020](https://iclr.cc/virtual/2020/poster/1450)
- Escala: segundo a MIT Technology Review, os fortes apareceram após cerca de 25 milhões de partidas e o box surfing após cerca de 380 milhões. O blog afirma que a escala grande foi crítica: batch sizes de 8k e 16k nunca chegaram à fase 4 no número de episódios disponível. Outras fontes secundárias dão números divergentes para as fases intermediárias — [MIT Technology Review](https://www.technologyreview.com/2019/09/17/75427/open-ai-algorithms-learned-tool-use-and-cooperation-after-hide-and-seek-games/); [OpenAI blog](https://openai.com/index/emergent-tool-use)

**Neural MMO (Suarez et al.)**
- Neural MMO 2.0 (NeurIPS 2023 Datasets & Benchmarks): uma reescrita completa, cerca de 3x mais rápida. O motor faz cerca de 3.000 passos de agente por núcleo de CPU por segundo (contra cerca de 800–1.000 na versão anterior), medidos com ações aleatórias. Mapas padrão têm 128 agentes, com suporte de 1 a 1.024. A versão é "massivamente multitarefa" (tarefas definidas por uma linguagem de tarefas) — [arXiv 2311.03736](https://arxiv.org/pdf/2311.03736); [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2023/hash/9ca22870ae0ba55ee50ce3e2d269e5de-Abstract.html)
- Competição NeurIPS 2023: a solução vencedora teve pontuação 4x maior que o baseline com 8 horas de treino em uma única GPU RTX 4090. É um dado útil de compute "acessível" — [arXiv 2508.12524](https://arxiv.org/pdf/2508.12524)

**DeepMind Melting Pot (dilemas sociais)**
- O Melting Pot original (2021) tem 21 "substrates" (jogos multiagente) e mais de 85 cenários de teste. Cada cenário combina um substrate com uma "população de fundo" de co-jogadores, e o protocolo mede a generalização para parceiros sociais novos. A maioria tem incentivos mistos, nem puramente cooperativos nem competitivos, e vários cenários se inspiram em dilemas de recursos naturais e bens públicos da economia institucional (Ostrom) — [DeepMind blog](https://deepmind.google/discover/blog/melting-pot-an-evaluation-suite-for-multi-agent-reinforcement-learning/); [Melting Pot 2.0, arXiv 2211.13746](https://arxiv.org/pdf/2211.13746)
- O Melting Pot 2.0 adiciona papéis assimétricos. O código é aberto: `pip install dm-meltingpot` e github.com/google-deepmind/meltingpot — [GitHub README](https://github.com/google-deepmind/meltingpot/blob/main/README.md); [PyPI](https://pypi.org/project/dm-meltingpot/)

**DeepMind XLand / AdA**
- XLand (2021), "Open-Ended Learning Leads to Generally Capable Agents": um ambiente 3D com bilhões de tarefas e treino populacional geracional. Após 5 gerações, os agentes acumularam 200 bilhões de passos de treino em 3,4 milhões de tarefas únicas — [DeepMind blog](https://deepmind.google/discover/blog/generally-capable-agents-emerge-from-open-ended-play/); [paper (PDF)](https://anuj-mahajan.github.io/files/OEL_Paper_2021.pdf)
- AdA / XLand 2.0 (ICML 2023), "Human-Timescale Adaptation in an Open-Ended Task Space": mais de 10^40 tarefas possíveis via "production rules". O agente se adapta em minutos a tarefas esparsas não vistas, com observação em pixels em primeira pessoa — [PMLR](https://proceedings.mlr.press/v202/bauer23a/bauer23a.pdf); [arXiv 2301.07608](https://arxiv.org/pdf/2301.07608)

**Neuroevolução / criaturas que aprendem a andar**
- Karl Sims, "Evolving Virtual Creatures", SIGGRAPH '94, pp. 15–22: morfologia e redes neurais de controle evoluídas por algoritmo genético, com fitness para nadar, andar, pular e seguir. Rodou numa Connection Machine CM-5. Os outtakes mostram "métodos inesperados de trapaça" descobertos pela evolução — [PDF do paper](https://course.ccs.neu.edu/cs5100f12/resources/reading/sims_creatures.pdf); [karlsims.com](https://karlsims.com/evolved-virtual-creatures.html); [SIGGRAPH History](https://history.siggraph.org/?p=119674)
- AI Warehouse (YouTube, @aiwarehouse): treina o agente "Albert" (e "Kai") com Unity ML-Agents. No vídeo de Tag, os "cérebros" são redes neurais de 4 camadas. Rastreadores de terceiros estimam cerca de 800–830 mil inscritos e cerca de 90 milhões de visualizações (julho de 2026; números variam por rastreador) — [Hackaday](https://hackaday.com/2023/07/21/ai-learns-to-walk-in-3d-training-grounds); [80.lv](https://80.lv/articles/ai-teaches-itself-to-walk-using-deep-reinforcement-learning/); [SponsorRadar](https://sponsorradar.com/channels/aiwarehouse)

### Inferences
- Como a emergência surge no RL: (1) autocurrículo competitivo (hide-and-seek, self-play); (2) distribuição aberta de tarefas (XLand); (3) incentivos mistos e escassez de recursos (Melting Pot, Neural MMO), que produzem especialização, territorialidade e cooperação condicional; (4) "reward hacking", com trapaças e exploração de bugs de física (Karl Sims, AI Warehouse). Isso é emergência real, no sentido de comportamento não programado, mas restrita ao que a recompensa e a física permitem.
- Limitações para "sociedades": as políticas não generalizam bem para parceiros novos (motivo de existência do Melting Pot), não produzem linguagem natural nem cultura explícita e exigem enorme volume de amostras. A comunicação emergente (canais discretos aprendidos) costuma ser não composicional e difícil de interpretar. É conhecimento da literatura (Lazaridou, Foerster et al.), sem fonte verificada nesta sessão.
- Ordem de grandeza de compute (síntese das fontes acima): projetos hobby/YouTube com ML-Agents treinam em horas a dias numa única GPU de consumo. Neural MMO dá resultados competitivos em cerca de 8 horas numa RTX 4090. O hide-and-seek exigiu centenas de milhões de episódios e batches grandes. O XLand chegou a 200 bilhões de passos em escala de datacenter.

### Gaps
- O compute total exato do hide-and-seek (GPUs, horas) não foi confirmado: a busca não retornou números e o fetch do blog/arXiv foi bloqueado. Conhecimento prévio sugere treino distribuído em larga escala (dezenas de GPUs e milhares de CPUs), mas não está verificado.
- O compute exato do XLand (TPUs, dias) não foi encontrado.
- Comunicação emergente (por exemplo, Foerster et al. 2016; Lazaridou et al.; Mordatch & Abbeel 2017) não foi pesquisada com fontes nesta sessão.

## 4. Ferramentas: PettingZoo, Gymnasium, Stable-Baselines3, Unity ML-Agents

### Takeaway
O ecossistema padrão em 2026 é: Gymnasium (agente único) e PettingZoo (multiagente), ambos da Farama Foundation; Stable-Baselines3 (algoritmos PPO/SAC/DQN em PyTorch); Unity ML-Agents (ambientes 3D com física, muito usado em vídeos de "IA aprende a..."); e ambientes de pesquisa específicos (Melting Pot, Neural MMO). Tudo é open-source e roda em hardware de consumo para problemas pequenos.

### Cited Findings
- PettingZoo, "Gym for Multi-Agent Reinforcement Learning" (NeurIPS 2021): introduz o modelo Agent Environment Cycle (AEC), em que os agentes agem em sequência, cada um chamando `step` e recebendo observação, recompensa, done e info. Instalação: `pip install pettingzoo`. Mantido pela Farama Foundation — [NeurIPS 2021](https://proceedings.neurips.cc/paper/2021/hash/7ed2d3454c5eea71148b11d0c25104ff-Abstract.html); [arXiv 2009.14471](https://arxiv.org/pdf/2009.14471); [GitHub](https://github.com/Farama-Foundation/PettingZoo)
- Unity ML-Agents fornece o "cérebro" do Albert no AI Warehouse — [Hackaday](https://hackaday.com/2023/07/21/ai-learns-to-walk-in-3d-training-grounds); palestra oficial da Unity: [ML-Agents Explained (Unite LA)](https://classcentral.com/course/youtube-democratize-machine-learning-ml-agents-explained-unite-la-135609)
- Melting Pot (`dm-meltingpot`) e Neural MMO são instaláveis via pip — [PyPI dm-meltingpot](https://pypi.org/project/dm-meltingpot/); [Neural MMO 2.0](https://arxiv.org/pdf/2311.03736)

### Inferences
- Pilha prática para um protótipo híbrido: Mesa ou PettingZoo como "mundo"; SB3 (para um agente) ou RLlib/CleanRL (multiagente) para treinar habilidades; e uma camada LLM que só decide em pontos de decisão de alto nível.

### Gaps
- Não confirmei a citação JMLR do Stable-Baselines3 (Raffin et al., 2021, JMLR 22(268)) nem a versão atual de Gymnasium e ML-Agents. Vêm de conhecimento prévio e não foram verificadas.

## 5. Sistemas híbridos: LLM + game AI clássica, ABM e RL (CICERO, SayCan, Voyager e padrões de arquitetura)

### Takeaway
O exemplo híbrido mais bem validado é o CICERO (Meta, Science 2022). Ele combina um modelo de linguagem de 2,7B parâmetros com planejamento estratégico (modelagem de intenções dos outros jogadores e busca), joga Diplomacy em nível humano e ficou no top 10%. Em robótica e jogos, o padrão "LLM planeja, habilidades aprendidas por RL executam" (SayCan, Voyager, SCALAR 2026) é dominante. Para sociedades simuladas, a arquitetura recomendada é: LLM para decisões raras e de alto nível, linguagem e narração; utility AI, BT ou GOAP para a rotina; ABM/SIR para a "física social"; e um event log estilo Legends como memória canônica.

### Cited Findings
- CICERO (Meta FAIR, Science, dez. 2022), "Human-level play in the game of Diplomacy by combining language models with strategic reasoning": em 40 partidas numa liga online anônima, fez mais que o dobro da pontuação média humana e ficou no top 10% dos jogadores com 2 ou mais partidas. A arquitetura modela as ações prováveis dos outros a partir do estado e das conversas, planeja e depois gera mensagens condicionadas a "intenções" planejadas. O modelo de diálogo partiu de um LM de 2,7B parâmetros (tipo BART), ajustado em mais de 40 mil partidas humanas do webDiplomacy.net — [PubMed (Science)](https://pubmed.ncbi.nlm.nih.gov/36413172/); [Meta AI blog](https://ai.meta.com/blog/cicero-ai-negotiates-persuades-and-cooperates-with-people/); [paper (PDF)](https://noambrown.github.io/papers/22-Science-Diplomacy.pdf)
- Limitações do CICERO: especialistas avaliaram cerca de 10% das mensagens como inconsistentes com o plano ou com o estado do jogo, e há debate sobre quanto do sucesso vem do diálogo e quanto do planejamento — [InfoQ](https://www.infoq.com/news/2022/12/meta-diplomacy-cicero/); [USC ICT](https://ict.usc.edu/news/ai-learns-the-art-of-diplomacy/)
- SayCan (2022): o LLM propõe passos, e funções de valor de habilidades pré-treinadas (RL/BC) avaliam se cada habilidade é viável no estado atual ("grounding" por affordances) — [arXiv 2204.01691](https://arxiv.org/pdf/2204.01691.pdf)
- Voyager (Minecraft): constrói iterativamente uma biblioteca de habilidades em código a partir da interação. O grounding é só textual, ao contrário do SayCan — [ICLR 2024 (comparação)](https://proceedings.iclr.cc/paper_files/paper/2024/file/2e9f9cde1b709281a06dd14f679e4c51-Paper-Conference.pdf)
- SCALAR (arXiv 2603.09036, mar. 2026): acopla planejamento por LLM a RL via biblioteca de habilidades aprendida. O RL treina políticas por habilidade e devolve resultados de execução para refinar as especificações do planejador, o que resolve a falta de feedback das abordagens "one-shot". Foi avaliado em Craftax — [arXiv 2603.09036](https://arxiv.org/html/2603.09036v1)
- Planejamento simbólico híbrido (arXiv 2603.11351): o LLM gera planos para um planejador simbólico e escreve funções de recompensa para o agente de RL — [arXiv 2603.11351](https://arxiv.org/pdf/2603.11351)
- Taxonomia: o RL pode ser "guia externo" de um processo de planejamento estruturado ou "motor interno" do planejamento do LLM — [Survey arXiv 2509.02547](https://arxiv.org/pdf/2509.02547)
- CoALA (Cognitive Architectures for Language Agents): um quadro conceitual de memória, ação e decisão para agentes LLM, útil para encaixar componentes clássicos — [arXiv 2309.02427](https://arxiv.org/pdf/2309.02427)

### Inferences
Padrões de combinação com exemplos concretos (propostas de arquitetura derivadas das fontes acima):
- **LLM como "diretor de alto nível" + utility AI ou BT para a rotina:** a cada N ticks ou num evento saliente, o LLM atualiza os objetivos e os pesos das necessidades de um agente (por exemplo, "vingar o irmão" aumenta o peso de "hostilidade a X"). A utility AI estilo The Sims escolhe ações a cada tick sem chamar o LLM. Isso corta o custo em ordens de grandeza e mantém a consistência física.
- **LLM como storyteller estilo RimWorld:** um diretor lê estatísticas globais (tensão, riqueza, população) e escolhe ou parametriza eventos de um banco categorizado. O LLM só redige a descrição do evento. A seleção pode continuar algorítmica, com curva de tensão como a da Cassandra.
- **Event log estilo Legends como memória canônica:** toda ação vira um evento tipado (ator, alvo, verbo, local, tempo). O LLM recupera os eventos relevantes para lembrar, fofocar ou guardar rancor (efeito Nemesis) e gera crônicas. Isso evita "alucinação de memória" e permite auditoria.
- **RL para habilidades motoras ou táticas, invocadas por LLM (SayCan/SCALAR):** por exemplo, políticas de combate ou coleta treinadas em PettingZoo/ML-Agents, chamadas por um planejador LLM com checagem de viabilidade.
- **ABM ou SIR como camada de "física social":** epidemias, preços (estilo Sugarscape) e legitimidade (Epstein, G = H(1−L)) rodam como equações e regras baratas. Os agentes LLM percebem os resultados locais e decidem as respostas: protestar, migrar, denunciar.
- **CICERO como modelo de "plano → linguagem":** o LLM fala condicionado a intenções calculadas por um planejador. A fala é controlada pela estratégia, e não o contrário. Isso reduz as incoerências (que ainda chegaram a cerca de 10% no CICERO).
- **Validação cruzada:** usar fatos estilizados de ABM (Gini do Sugarscape, segregação de Schelling, cooperação condicional do Melting Pot) como testes de regressão para sociedades LLM.

Pontos fortes e limites (síntese):
- Game AI clássica: barata, controlável e determinística; mas autoria manual, emergência limitada e sem linguagem.
- ABM: científica, calibrável, escala para milhões de agentes; mas agentes simplistas, problemas de replicação (Sugarscape, Axelrod) e sensibilidade a parâmetros (Epstein, segundo a crítica de Thron & Jackson).
- RL/evolutivo: descobre estratégias genuinamente novas; mas exige muito compute e amostras, generaliza mal para parceiros novos, faz reward hacking e é pouco interpretável.
- LLM: linguagem, normas explícitas e raciocínio social; mas custo por decisão alto, inconsistência e falta de grounding. Os métodos acima compensam exatamente esses pontos.

### Gaps
- Não encontrei exemplos comerciais publicados (postmortems) de jogos lançados que usem LLM + behavior tree/utility AI em NPCs, com números de custo e latência. A busca não retornou nada específico para BT + LLM em jogos.
- Não verifiquei artigos acadêmicos específicos de "LLM + behavior tree" para NPCs. Existem vários na literatura de 2023–2026, mas não foram confirmados nesta sessão.
- Generative Agents (Park et al., 2023) e o Project Sid/Altera ficam fora do escopo "sem LLM" e presumivelmente são cobertos por outro pesquisador.
