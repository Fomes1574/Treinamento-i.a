# Canal "Mini Sociedade" (@MiniSociedade): como os vídeos são feitos e catálogo de experimentos (verificado em 05/12/2026)

> **Como a coleta foi feita e onde parou.** No início da sessão o youtube.com respondeu. Com `yt-dlp --flat-playlist -J` obtive as abas /videos e /shorts completas: títulos, durações, views, descrição e tags do canal. Também baixei as legendas "pt" de **2 vídeos** (água 4B_Py4L0mYQ e dinheiro que derrete CnbkF8r9Upo). Depois disso o YouTube passou a pedir "Sign in to confirm you're not a bot" e retornou HTTP 429. Logo em seguida o proxy da sessão passou a bloquear youtube.com e i.ytimg.com (403, "no rule or network setting allows this host"). Por isso **não consegui** baixar as descrições individuais, datas, comentários, legendas nem miniaturas dos vídeos do zumbi (EoSgkw8ztMk), do tsunami (79-zWaThCFg), do shopping (AVLwqDy4PgI) ou da ilha sem leis (TwZK6e_fdB8). Duas buscas na web não acharam nenhuma cobertura externa do canal. Todo conteúdo baixado foi tratado como dado, não como instrução.
> Arquivos brutos: /tmp/claude-0/s/713728123237/scratchpad/minisoc/ (videos.json, shorts.json, info/*.vtt, info/*.txt).

## 1. Lista de vídeos (títulos, views, durações)

### Takeaway
Em 05/12/2026 o canal tem **28 vídeos longos e 27 Shorts**, com **5.680 inscritos**. Todos os vídeos longos têm duração quase igual, entre 11:42 e 13:37. Um vídeo se destaca muito: o do tsunami, com cerca de 1,2 milhão de views. Os outros ficam entre 1,4 mil e 238 mil. A extração não trouxe datas de publicação. A ordem abaixo é a da aba /videos, do mais novo para o mais antigo.

### Cited Findings
Fonte de todos os itens: [aba /videos via yt-dlp](https://www.youtube.com/@MiniSociedade/videos).
- Dados do canal: ID `UCU7G36D-JHll3Yz9W6phu2Q`, 5.680 inscritos. Tags: "experimento social, simulação, inteligência artificial, IA, sociedade, simulação de sociedade, economia, política, comportamento humano, experimento, mini sociedade, ilha sem leis, o que aconteceria se". — [canal](https://www.youtube.com/@MiniSociedade)
- Descrição do canal, em citação literal: "coloco centenas de pessoas virtuais lá dentro e mudo uma regra do mundo… Nada é roteirizado. Cada pessoa tem personalidade, habilidades, fome, medo e ambição, e eu observo o que surge sozinho: grupos, líderes, comércio,, leis, crises e revoluções. Antes de cada experimento eu pesquiso dados reais, estudos e casos históricos para deixar a simulação crível. Depois rodo 10 simulações e mostro a média, sem esconder as que deram diferente. É uma simulação, não uma previsão…" — [canal](https://www.youtube.com/@MiniSociedade)
- A descrição **não traz nenhum link** (Patreon, Discord, GitHub, Instagram, TikTok ou e-mail) e não nomeia nenhuma ferramenta. — [canal](https://www.youtube.com/@MiniSociedade)
- Vídeos longos. Os títulos estão como o YouTube devolveu com idioma padrão inglês. Os mais antigos voltaram em português. Duração em segundos:

| # | ID | Título (como retornado) | Dur. | Views |
|---|---|---|---|---|
| 1 | 86QgSUHNGSE | Blues vs. Oranges: How a city segregates itself in 30 years | 744 | 2,9 mil |
| 2 | ObQuXJCh8jQ | I warned 1,000 people that a meteor will fall on the city in 10 years | 787 | 47 mil |
| 3 | no_8g7DU-ak | I gave everything to 8 people in a closed building: Universe 25 with humans | 744 | 20 mil |
| 4 | 4B_Py4L0mYQ | I warned 1,000 people: The city's water is going to run out | 725 | 41 mil |
| 5 | ZKuf2S6h8sU | I tracked an AI until it discovered it lives in a simulation | 737 | 37 mil |
| 6 | xffjG6QWszA | An AI ruled a city for 100 years | 747 | 83 mil |
| 7 | CnbkF8r9Upo | I created a city where money MELTS every week | 769 | 8,7 mil |
| 8 | X4rskvJZkz8 | I Simulated a Ponzi Scheme in a Town of 5,000 People | 728 | 12 mil |
| 9 | AVLwqDy4PgI | I Trapped 1,000 People in a Mall for 10 Years | 745 | 29 mil |
| 10 | vD7NnTBOmRk | The Woman With the Most Kids Wins R$1 Million | 729 | 15 mil |
| 11 | 5HzsM_kDqoA | Everyone's salary is PUBLIC in this city | 751 | 17 mil |
| 12 | pinaSFDkMHY | In this city, you can SELL years of your life | 751 | 23 mil |
| 13 | uhU4juGKDhs | Every year the poorest person is expelled from this island | 725 | 73 mil |
| 14 | yVX1UemJ76k | I legalized betting in a town of 1,000 people for 10 years | 724 | 7 mil |
| 15 | hZckbnJSXxA | I Simulated a Cell Phone-Free City for 10 Years | 728 | 238 mil |
| 16 | eJ-GJu1jtLI | CLT vs. PJ: A simulation of 1000 people over 40 years | 729 | 5,6 mil |
| 17 | CoqbapMlG80 | What if the minimum wage was R$10,000? | 722 | 6,2 mil |
| 18 | V8-LVuC-pQs | I gave R$1 million to someone in a poor village… | 729 | 11 mil |
| 19 | **79-zWaThCFg** | **I Warned 1,000 People: The Tsunami Arrives in 50 Years** | 748 | **1,2 mi** |
| 20 | fMU0dmuXgpM | AI Stole Half the Jobs. What Now? | 737 | 4,9 mil |
| 21 | **EoSgkw8ztMk** | **I released 1 zombie into a city of 5,000 people to see what happens** | 723 | 98 mil |
| 22 | RS_5zlogxVY | Can a Single Cult Leader Attract 1,000 Followers? | 742 | 2,5 mil |
| 23 | MTN-X9aayiE | Men vs. Women on an island, who does better? | 725 | 10 mil |
| 24 | 0wksYI7-9_E | What if EVERYONE stopped to play GTA 6? I simulated 2 million people | 718 | 2 mil |
| 25 | yyylku5-HL0 | I gave 10 strangers $7,000, but EVERYONE must agree to spend it | 703 | 1,9 mil |
| 26 | qDsurAJMxbA | Poor Geniuses vs. Dumb Rich People: Who Survives on an Island? | 735 | 9,2 mil |
| 27 | JtpvsTFrdmI | Dei 2 mil reais pros moradores de uma cidade pra ver o que acontece | 702 | 1,4 mil |
| 28 | TwZK6e_fdB8 | Coloquei 100 pessoas em uma ilha sem leis e foi isso o que aconteceu | 817 | 75 mil |

- Os 27 Shorts são cortes dos vídeos longos (zumbi: "Soltei um infectado em uma cidade de 5000 pessoas"; seita: "A simulação de uma seita por 30 anos"; e outros). Alguns Shorts parecem ser só de Short: "I Opened an Honor-System Store", "I dropped 100 wallets on the ground in a city", "I spread a fake rumor in a simulated town", "I started a rumor the bank would collapse", "Who breaks the coffee chain?" e "The city government gives money to the biggest snitch". — [aba /shorts](https://www.youtube.com/@MiniSociedade/shorts)

### Inferences
- Os títulos mais antigos (#27 e #28, e alguns Shorts) voltaram só em português. Os mais novos voltaram em inglês. Isso sugere que a partir de certo ponto o criador passou a cadastrar títulos em vários idiomas, ou seja, a mirar público internacional e possivelmente usar dublagem automática. É inferência: não verifiquei as faixas de áudio.
- Pela ordem da lista, o vídeo do zumbi (#21) e o do tsunami (#19) são da fase inicial do canal. O sucesso do tsunami (1,2 mi, contra 98 mil do zumbi) parece ter gerado a série "Avisei 1.000 pessoas…": água, meteoro e o próprio tsunami.
- O canal tem 28 vídeos de cerca de 12 minutos e uma lista de temas muito diversa (zumbi, Ponzi, CLT×PJ, GTA 6, Universo 25). Manter esse ritmo seria difícil se cada vídeo exigisse um modelo novo de simulação programado à mão, com 10 execuções e análise.

### Gaps
- Datas de publicação: a extração "flat" não as inclui, e a extração completa foi bloqueada.
- Não há /about, /community, nem links de outras redes. Para e-mail ou links do About é preciso abrir a página no navegador.

## 2. O que as transcrições revelam sobre o método (ferramentas, nº de agentes, nº de execuções, LLM ou regras)

### Takeaway
Nenhuma das duas transcrições obtidas cita ferramenta, motor, linguagem ou LLM. O método é descrito só em frases genéricas e repetidas: "eu não programei… cada pessoa decide de acordo com sua personalidade", "executei 10 vezes" e "cidade gêmea" como controle. A narração tem formato fixo, centrado em personagens com nome e idade e números muito precisos. Não aparece nenhum log, gráfico ou dado bruto descrito como tal.

### Cited Findings
- Vídeo da água (4B_Py4L0mYQ), legenda "pt", citação literal com os erros originais: "Funciona assim. Uma cidade brasileira normal, fechado. Ninguém entra, ninguém sai… Eu não agendei quem crê, quem salva, ou por quem Cada um vota. Cada pessoa decide de acordo com Sua personalidade. E eu executei isso 10 vezes." — [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)
- O mesmo vídeo apresenta personagens nomeados: "Esta é Teresa, de 36 anos. engenheiro que fez o cálculo… Gustavo, de 74 anos, é o proprietário do fábrica de refrigerantes… E Lívia, de 9 anos… mora em um barraco". Também traz eventos datados (cano principal rompe em 2036, seca em 2040, "Em 2046, Aline compra o terreno para o poço…"). O resultado agregado vem assim: "Eu executei o simulação 10 vezes… A cidade que havia sido avisada não ficou sem água em nenhum momento… Aquela que não foi avisada secou… em oito. Ali, quase nove mortos em média… O décimo foi o mais trágico… 23 morreram". A crença no aviso "Começou em 70% e chegou a média de 1%". O vídeo fecha com "Comente abaixo e Inscreva-se, porque a próxima simulação Vai ser ainda mais louco." — [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)
- Dados reais embutidos no roteiro do vídeo da água: Dia Zero da Cidade do Cabo (2018), e "a média de água perdida nos canos ultrapassa 38%" no Brasil. — [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)
- Vídeo do dinheiro que derrete (CnbkF8r9Upo): "Criei uma cidade de 1000 pessoas onde O dinheiro evapora… perde 5% semana… Executei este procedimento 10 vezes… Uma cidade normal… e um cidade gêmea com as mesmas pessoas, somente com dinheiro comum. Eu não agendei Quem está fugindo do dinheiro, qual prefeito? roubos. Cada pessoa decide com base em sua personalidade". Referências reais: Wörgl (1932), proibição pelo banco central em 1933, Keynes, inflação brasileira de 1990. — [YouTube CnbkF8r9Upo](https://www.youtube.com/watch?v=CnbkF8r9Upo)
- Valores exatos narrados como se viessem de dados: "936.000 pesos estão desaparecendo das contas" na 1ª semana; "No dia 77… 8 milhões contra 7 milhões e 100 mil"; "juros… 188%"; "Apenas 162.000 foram desviados, o menor desvio já registrado". Há também um teste extra: "Cinco cidades onde cada prefeito tinha o mesmo perfil. Só pessoas honestas, as cinco melhores. Apenas corrupto, quatro melhor… populistas, apenas dois em cada cinco". — [YouTube CnbkF8r9Upo](https://www.youtube.com/watch?v=CnbkF8r9Upo)
- **Inconsistência interna:** no mesmo vídeo a moeda aparece como "pesos" na primeira metade ("80.000 pesos", "537 mil pesos", "2.116 pesos") e como "reais" no final ("pão a quase 14 reais", "9,30 contra 4,56"). — [YouTube CnbkF8r9Upo](https://www.youtube.com/watch?v=CnbkF8r9Upo)
- A legenda "pt" tem cara de tradução automática: maiúsculas no meio da frase ("E Visitei", "O O engenheiro"), "Eu não agendei" no lugar de "eu não programei", concordância errada ("Teresa… engenheiro"). — [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)

### Inferences
- **Não há evidência de LLM por agente.** "Personalidade" decidindo comportamento cabe tanto em um modelo baseado em agentes com regras e parâmetros (o mais provável para 1.000 a 5.000 agentes e 10 execuções de 30 a 50 anos) quanto em narrativa gerada por LLM. Rodar 1.000 ou mais agentes com LLM por décadas, 10 vezes por vídeo, seria caro e lento para um canal pequeno. Inferência de confiança média.
- **O roteiro segue um molde fixo**: gancho com o resultado → "Funciona assim" → "Eu não programei…" → "isto não é ficção" + caso real → "Dia zero" → 3 personagens com idade ("lembre-se desse nome") → linha do tempo com números exatos → "e as outras nove cidades" → média → pergunta + "a próxima simulação vai ser ainda mais louca". Com durações quase iguais, isso indica produção padronizada e provavelmente escrita com ajuda de LLM. Fazer só "observar o que surge" não costuma produzir arcos tão redondos, com ironia de personagem (o pessimista que morre aos 98, o profeta falso reeleito).
- A troca pesos→reais e a legenda com cara de tradução sugerem que o roteiro foi escrito ou traduzido de outro idioma, ou de um template genérico. Em um pipeline de simulação real, a moeda seria um parâmetro fixo. O mais provável é texto gerado ou localizado por LLM. Inferência.
- Não aparece log, CSV, gráfico de séries temporais, código ou nome de motor. As "provas" de dados são números narrados.

### Gaps
- Transcrições dos vídeos do zumbi, do tsunami, do shopping, da ilha sem leis, de "uma IA governou uma cidade" e do celular proibido: bloqueadas (bot check → 429 → proxy 403).
- Comentários fixados e comentários de espectadores perguntando "como é feito", e se o criador responde: não obtidos.
- Não sei se a faixa "pt" é legenda enviada pelo criador ou tradução automática do YouTube a partir de outro idioma.

## 3. Experimentos específicos: zumbi, pessoas isoladas em prédio criando leis, tsunami

### Takeaway
Os três vídeos existem e foram identificados com IDs e métricas. O conteúdo deles (cronologia, leis escritas, quem as escreveu) **não pôde ser verificado**, porque as transcrições foram bloqueadas. Os candidatos para "pessoas se isolando em prédios e criando leis" são o vídeo do zumbi, o do shopping (1.000 pessoas presas por 10 anos), o "Universo 25 com humanos" (8 pessoas num prédio fechado) e a ilha sem leis (100 pessoas).

### Cited Findings
- Zumbi: "I released 1 zombie into a city of 5,000 people to see what happens" (EoSgkw8ztMk), 723 s, cerca de 98 mil views. O Short correspondente se chama "Soltei um infectado em uma cidade de 5000 pessoas" (_uS0uZT0RDQ). — [/videos](https://www.youtube.com/@MiniSociedade/videos); [/shorts](https://www.youtube.com/@MiniSociedade/shorts)
- Tsunami: "I Warned 1,000 People: The Tsunami Arrives in 50 Years" (79-zWaThCFg), 748 s, cerca de 1,2 milhão de views, de longe o maior sucesso do canal. — [/videos](https://www.youtube.com/@MiniSociedade/videos)
- Prédio ou espaço fechado: "I Trapped 1,000 People in a Mall for 10 Years" (AVLwqDy4PgI, 29 mil); "I gave everything to 8 people in a closed building: Universe 25 with humans" (no_8g7DU-ak, 20 mil); "Coloquei 100 pessoas em uma ilha sem leis…" (TwZK6e_fdB8, 75 mil, 817 s, o mais longo e o mais antigo). — [/videos](https://www.youtube.com/@MiniSociedade/videos)
- O vídeo da água, que tem o mesmo formato "Avisei 1.000 pessoas…" do tsunami, usa a estrutura de duas cidades (avisada × sem aviso), 10 execuções e crença medida em %. — [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ)

### Inferences
- O vídeo do tsunami provavelmente segue o mesmo molde do vídeo da água, que é da mesma série: cidade avisada × cidade-controle, crença no aviso caindo ao longo das décadas, personagens nomeados, média de 10 execuções. É inferência por analogia e precisa ser confirmada pela transcrição.
- Se no vídeo do zumbi as pessoas se isolam em prédios e criam leis, como o usuário lembra, isso combina com o molde "grupos, líderes, leis" da descrição do canal. Mas não foi verificado.

### Gaps
- Linha do tempo do zumbi (quanto tempo até a infecção ser notada, número de infectados, refúgios), as leis escritas e quem as escreveu: tudo sem verificação.
- Não sei se a narração desses vídeos fala de logs.

## 4. Estilo visual, links externos e veredito

### Takeaway
Não consegui ver frames nem miniaturas, porque i.ytimg.com também foi bloqueado. O canal não tem links externos nem presença indexada fora do YouTube. Veredito com o que há: **narrativa produzida com molde fixo e provavelmente assistida por LLM, apoiada em premissas de simulação. Pode existir algum modelo numérico simples por baixo, mas não há nenhuma prova de simulação emergente real.** Confiança: média, por falta de imagens e das transcrições principais.

### Cited Findings
- A descrição do canal não tem links e não cita ferramentas. — [canal](https://www.youtube.com/@MiniSociedade)
- Buscas na web por "Mini Sociedade" + simulação e + zumbi não retornaram cobertura externa, perfil em outra rede, repositório ou entrevista. Só aparece a própria página do canal. — [busca: canal YouTube](https://www.youtube.com/@MiniSociedade)
- Afirmações de método do próprio canal: "Nada é roteirizado", "rodo 10 simulações e mostro a média". As transcrições repetem "Eu não programei… cada pessoa decide de acordo com sua personalidade" e "executei 10 vezes". — [canal](https://www.youtube.com/@MiniSociedade); [YouTube 4B_Py4L0mYQ](https://www.youtube.com/watch?v=4B_Py4L0mYQ); [YouTube CnbkF8r9Upo](https://www.youtube.com/watch?v=CnbkF8r9Upo)

### Inferences
- **A favor de haver algum modelo:** os resultados agregados vêm com variação entre execuções ("o décimo foi o mais trágico", "nove em cada dez melhores, nenhuma pior e uma empatada", teste extra com 5 cidades por perfil de prefeito). Isso é coerente com algum processo estocástico, mas também é fácil de inventar.
- **Contra simulação emergente genuína:** molde de roteiro idêntico; durações quase iguais; arcos de personagem literariamente redondos; números exatos sem nenhum gráfico ou log citado; inconsistência pesos/reais; nenhuma ferramenta, código ou bastidor divulgado; muitos temas de alto apelo em pouco tempo.
- Classificação proposta: **"storytelling assistido por LLM com moldura de simulação"**. Confiança média, cerca de 60–70%. Simulação baseada em agentes real com narração fiel: confiança baixa, cerca de 15–20%. Um modelo simples existir por trás de pelo menos parte dos números é possível, mas não verificável.
- Estilo visual: sem verificação. Pelo formato (personagens com rosto e idade, cidades com padaria, prefeitura etc.), o palpite é ilustração gerada por IA ou animação de banco de imagens, não footage de motor de simulação. É palpite e precisa ser confirmado pelas miniaturas.

### Gaps
- Miniaturas ou frames para julgar se é pixel art, imagem gerada por IA ou captura de um motor (Unity, Godot, NetLogo).
- Comentários com "como é feito?" e respostas do criador. Próximo passo sugerido: liberar youtube.com e i.ytimg.com na rede da sessão e rodar de novo `yt-dlp --skip-download --write-info-json --write-auto-subs --write-comments --write-thumbnail` para EoSgkw8ztMk, 79-zWaThCFg, AVLwqDy4PgI, TwZK6e_fdB8, xffjG6QWszA e hZckbnJSXxA. Ou abrir esses vídeos manualmente no navegador.
