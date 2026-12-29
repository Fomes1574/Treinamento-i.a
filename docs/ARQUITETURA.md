# Arquitetura do Projeto Genesis

Atualizado em 6 de dezembro de 2026. Este documento descreve como o sistema funciona hoje, peça por peça. O que já
foi executado e o que falta está em [`PROXIMO_PASSO.md`](../PROXIMO_PASSO.md).

## 1. A ideia em uma frase

Um **motor em Python** guarda os fatos do mundo (mapa, corpos, comida, portas, muros, mortes). Cada **habitante**
recebe só o que perceberia e devolve uma **intenção** em JSON. O motor decide se ela acontece e registra tudo num
**registro que só aceita inclusões**. O motor decide os fatos, nunca o que a pessoa faz com eles.

## 2. Camadas

```text
 ┌──────────────────────────── Studio (studio/) ─────────────────────────────┐
 │ index.html + observatorio.js: mapa com a arte do Blender, fichas, leis,   │
 │ indicadores, replays gravados e modo ao vivo                               │
 └──────────────▲───────────────────────────────────────────▲────────────────┘
                │ contrato genesis-replay v2 (export.py)     │ HTTP só em 127.0.0.1 (serve.py)
 ┌──────────────┴───────────────────────────────────────────┴────────────────┐
 │ Motor (genesis/engine.py)                                                  │
 │  mundo (world.py) · pessoas (entities.py, psique.py) · percepção e memória │
 │  (perception.py) · validação e efeitos (apply) · registro (eventlog.py)    │
 │        ▲ ganchos                                    ▲ Intent / ▼ Observation│
 │  Cenários (genesis/cenarios/)                 Cérebros (genesis/brains/)    │
 │  surto · sociedade, escassez, meteoro,        mock (regras + livre-arbítrio)│
 │  inflação, muro · JSON · física genérica      chaos (testes) · llm          │
 │        ▲                                            ▲                       │
 │  Árbitro (arbitro.py): ação livre em texto → peça física                    │
 └────────────────────────────────────────────────────────────────────────────┘
 Ferramentas: run.py (uma execução) · lote.py (muitas) · experimento.py (protocolo do surto)
              metrics.py (relatórios) · bancada.py (fidelidade de modelos e prompts)
```

## 3. Um turno, passo a passo (`Simulation.step`)

1. `cenario.inicio_turno()`: eventos programados, inflação, comida chegando aos mercados, vigias que expiram.
2. **Percepção** de todos os vivos (`perceive`): o que vê (linha de visão, paredes, noite), ouve (fala num raio de
   4, grito num raio de 12), presenciou, sente no corpo, lembra e o que todos na cidade sabem. O cenário completa
   com `estado_proprio` e `completar_obs` (família, cheiro de comida, preços...).
3. A **ordem** dos habitantes é embaralhada com semente própria.
4. Para cada habitante:
   - se o cérebro tem `refletir` (só o LLM) e é hora, ele relê as lembranças e grava até 3 conclusões ("pensei");
   - `brain.decide(persona, obs)` devolve uma `Intent`;
   - `apply`: primeiro `cenario.aplicar` (ações do cenário), depois as ações do núcleo. A `acao_livre` passa pelo
     árbitro, que pode transformá-la numa peça física;
   - o resultado vira evento no registro (com a origem da decisão: llm, cache, plano, rotina ou regras) e, quando
     não é andar ou esperar, uma lembrança.
5. `cenario.depois_das_acoes()`: travessias, quem viu sacolas passando pelo portão, muro cedendo.
6. `cenario.progresso()`: filhos comem, adultos comem, fome, saúde, mortes, luto, mercados.
7. Fechamento das votações; snapshot periódico; `commit` do registro.

## 4. Módulos

| Arquivo | Papel |
|---|---|
| `genesis/config.py` | `Scenario`: semente, cenário, variante, habitantes, turnos, parâmetros |
| `genesis/world.py` | Mapa em grade, prédios, portas, muros, portões, buracos, chão, esconderijos, rotas, linha de visão |
| `genesis/entities.py` | `Person`: posição, estado, recursos, saúde, fome, traços, passado, laços, filhos, perdas |
| `genesis/psique.py` | Gera personalidade, passado, família, amigos e filhos; monta o retrato que vai para o prompt |
| `genesis/vida.py` | Ciclo de vida: aniversários, idade-limite sorteada com teto, doença, acidente, profissão, aposentadoria, crianças que crescem, gravidez e parto |
| `genesis/relacoes.py` | Afeto unilateral que muda com os acontecimentos; amizade, desafeto, rompimento; fatos que correm pela fala |
| `genesis/intent.py` | Esquema Pydantic das intenções e `ACTION_HELP` (texto de cada ação para o LLM) |
| `genesis/perception.py` | `Observation`, `Memory`, `retrieve` (recência × importância) e `render` (texto do prompt) |
| `genesis/engine.py` | `Simulation`: povoamento, percepção, validação, efeitos, testemunhas, memória, votações |
| `genesis/eventlog.py` | SQLite append-only (gatilhos impedem UPDATE e DELETE), cache das respostas do LLM, `digest()` |
| `genesis/arbitro.py` | `ArbitroRegras` (palavras-chave) e `ArbitroLLM` (pergunta ao modelo, com cache) |
| `genesis/brains/__init__.py` | `Persona` (o que o cérebro sabe de si) e `describe()` |
| `genesis/brains/mock.py` | Cérebro por regras do surto; nos outros cenários delega a `mock_sociedade.py` |
| `genesis/brains/mock_sociedade.py` | Votar, sobreviver, comprar, trabalhar; chama o livre-arbítrio |
| `genesis/brains/livre_arbitrio.py` | Emoções (raiva, medo, tristeza, compaixão, medo de roubo, confiança) com contágio; opções com utilidade; sorteio softmax |
| `genesis/brains/chaos.py` | Intenções aleatórias e inválidas, para testar a robustez do motor |
| `genesis/brains/llm.py` | Clientes (Ollama, compatível com OpenAI, Claude, replay), prompts, cognição em camadas, reflexão |
| `genesis/cenarios/base.py` | Classe `Cenario` com todos os ganchos (seção 7) |
| `genesis/cenarios/surto.py` | O forasteiro que morde: incubação, transformação, aparência por condição |
| `genesis/cenarios/sociedade.py` | Economia, mercados, trabalho, comida, filhos, luto; subclasses escassez, meteoro, inflação, muro |
| `genesis/cenarios/fisica.py` | Muro com resistência, altura e buracos; arremessar por cima; chão; esconderijos; vigias |
| `genesis/cenarios/convivio.py` | Casar, separar, planejar filhos; prender, soltar, punir, expulsar e confiscar como atos de pessoas |
| `genesis/cenarios/urbano.py` | Vida urbana opcional: comércio pequeno, água, comunicação, transporte, custo de vida, serviços, governo, jornada, benefício, herança, bem-estar |
| `genesis/brains/cotidiano.py` | Decisões urbanas do mock: emprego, banca, água, celular, eleição e governo |
| `genesis/estado.py`, `checkpoint.py` | Fotografia completa do estado em JSON; pausa e retomada em qualquer cenário com mock |
| `genesis/comparar.py`, `referencias.py` | Cidades gêmeas com teste do sinal; procedência de cada número |
| `genesis/cenarios/__init__.py` | Catálogo e carregamento de cenários em JSON (`cenarios/*.json`) |
| `genesis/metrics.py` | Marcos do surto, leis com autores e votos, rede de avisos, relatório Markdown, amostra das decisões do LLM |
| `genesis/export.py` | Contrato `genesis-replay` v2 para o Studio |
| `genesis/serve.py` | Servidor local do Studio (somente 127.0.0.1) |
| `genesis/run.py`, `lote.py`, `experimento.py` | Linha de comando: uma execução, lotes, protocolo do surto |
| `genesis/bancada.py` | Bancada de fidelidade: situações fixas × personalidades × modelos × versões de prompt |

## 5. Os habitantes

### Quem eles são (`psique.py`)

- **Traços** de 0 a 1:
  - os 5 do primeiro protótipo: coragem, cautela, sociabilidade, liderança, ceticismo;
  - os 9 novos: empatia, honestidade, agressividade, egoísmo, rancor, religiosidade, desprezo de classe, apego à
    família, frieza.

  A maioria fica no meio. Há correlações leves (pouca empatia puxa um pouco a frieza e o egoísmo). O parâmetro
  `fracao_sombria` vale 0 por padrão.
- **Passado:** até 3 fatos sorteados, só levemente ligados aos traços. O passado não é destino.
- **Família:** quem mora na mesma casa vira cônjuge, pais, filhos ou irmãos. Amigos e desafetos saem dos
  conhecidos. Nos cenários com `DEPENDENTES = True` há filhos pequenos fora do mapa, que comem e podem morrer.
- **Retrato:** só traços longe do meio viram frase, sempre como disposição ("Você pensa primeiro em si"). Nunca
  diz o que a pessoa vai fazer nem o que deve sentir.

### O que eles sabem (`perception.py`)

- Só o que perceberam. As pessoas aparecem pela descrição até alguém saber o nome. O motor nunca escreve
  "zumbi" nem rótulos que entreguem a resposta (`FORBIDDEN_TERMS`, com teste).
- **Memória:** cada fato vivido vira `Memory(tick, tipo, texto, importância)`. Por turno entram as mais relevantes
  por recência × importância: 5 no surto, 10 nos cenários de sociedade, sem repetir a mesma frase.
- **Luto na sociedade:** parentes, amigos e desafetos precisam presenciar a morte ou encontrar o corpo visível.
  Encontrar o corpo do conhecido informa a morte sem indicar a causa. Cada descoberta conta uma vez.
  A fala e o grito entregam relatos a quem de fato ouviu, com a origem percebida. Um relato fica como
  lembrança de fala, sem entrar na lista de perdas confirmadas.
- **Dependentes fora do mapa:** a saúde imediata dos filhos é percebida em casa. Pais ausentes preservam
  o retrato e a quantidade de filhos conhecidos. O luto surge em casa quando presenciam a morte ou descobrem
  o corpo antes do enterro. Parentes e amigos podem comunicar o ocorrido pelos canais de conversa.
- **Importâncias:**

  | Lembrança | Importância |
  |---|---|
  | morte de filho ou de parente | 10 |
  | morte de amigo | 8 |
  | conclusão da reflexão | 7 |
  | ganhar comida de alguém | 7 |
  | ser barrado no portão | 6 |
  | o que a própria pessoa fez | 4 |

### Vida, relações, notícias e justiça (cenários de sociedade)

Tudo nesta seção é corpo, calendário ou consequência. A vontade continua com o cérebro: nada aqui obriga
alguém a fazer algo.

- **Ciclo de vida** (`vida.py`, fluxo de sorteio próprio `"{semente}-vida"`, parâmetro `ciclo_de_vida`):
  - cada pessoa e cada criança faz aniversário num dia sorteado do ano;
  - antes da família ser montada, as idades ficam coerentes com a ocupação (ninguém trabalha aos 9 anos nem
    se aposenta aos 20);
  - a idade-limite é sorteada por pessoa (`expectativa_vida`, `desvio_vida`) e nunca passa de `teto_idade`;
  - antes dela, doenças (mais frequentes e graves com a idade e com o corpo fraco) e acidentes podem ferir ou
    matar em qualquer idade; crianças também adoecem;
  - o estudante começa a trabalhar em `idade_trabalho`; a profissão é sorteada com peso dos traços e das vagas
    (mercado sem funcionário pesa mais), no distrito onde mora; quem trabalha se aposenta em
    `idade_aposentadoria`;
  - a criança dependente, ao chegar em `idade_autonomia`, vira habitante do mapa: estudante, com laços de pai,
    filho e irmão, traços em parte herdados, memória própria e cérebro próprio.
- **Nascimentos:**
  - só casais de homem e mulher que moram juntos, com a mulher entre 18 e 44 anos (a fertilidade cai depois
    dos 32 e a fome a reduz);
  - quantos filhos ter é decisão das duas pessoas: a ação `planejar_filhos` grava o desejo de cada uma e vale o
    menor; antes de alguém decidir vale o plano que o casal já tinha, sorteado dos traços; o teto é
    `max_filhos`;
  - chance mensal `concepcao_mes`; gravidez de `gestacao_dias`, com chance de perda (maior com fome); a mãe
    descobre em 40 dias; intervalo mínimo entre partos; risco pequeno no parto para a mãe e para o bebê.
- **Relações** (`relacoes.py`): cada pessoa tem por outra um afeto de -1 a 1, unilateral. Ser roubado (-0,4),
  atacado (-0,7), preso ou castigado (-0,5), ver ou ouvir alguém fazer mal a quem se ama, receber comida
  (+0,25), alguém alimentar o seu filho (+0,2), conversar (+0,015, até 0,5) mudam o afeto. Fora da família o
  laço muda de tipo com histerese: amigo a partir de 0,35, desafeto a partir de -0,3, neutro perto de zero.
  Inimigo pode virar amigo. A família continua família, mas pode romper (o retrato diz "vocês romperam") e
  fazer as pazes. Cada mudança vira lembrança com o motivo.
- **Casamento** (`convivio.py`): `casar` pede; o outro aceita com o mesmo `casar`. Quem aceita vai morar com
  quem pediu. `separar` é de um só; quem decide sair sai de casa e os dois viram ex-cônjuges. Podem casar de
  novo.
- **Notícias:** o que alguém vê (roubo, ataque, assassinato, prisão, castigo, expulsão, confisco) vira um fato
  que ela, o autor e a vítima sabem. Quando alguém fala ou grita e cita um envolvido (pelo nome ou pelo jeito
  como o chama), quem ouviu passa a saber o fato, com a fonte, e muda o que sente pelo autor. Um relato não vira
  morte confirmada: só quem vê o corpo vive o luto (regra do GPT). Quem não fala não espalha.
- **Ataque na sociedade:** erra, fere (perda de saúde, estado visível "ferido(a)", recupera com comida) ou mata.
- **Justiça feita por pessoas:** `prender`, `soltar`, `punir`, `expulsar`, `confiscar`. Não há lei mágica:
  a chance depende de quem está em volta (apoiadores contra família e amigos do alvo), da coragem, da liderança,
  da saúde de cada um e de haver regras adotadas na cidade (legitimidade). Pode falhar.
  - o preso fica no prédio onde foi detido (ou no mais próximo); não trabalha nem compra; tentar sair é tentar
    fugir, com 3% de chance se alguém vigia e bem mais se ninguém vigia; outro pode `soltar`; o tempo vence;
  - o expulso perde a chave do prédio e não entra mais;
  - confiscar transfere à vista de todos (a comida se conserva).
- **O que a pessoa sabe disso:** o estado próprio diz se está ferida, presa, grávida, se foi pedida em casamento.
  O cérebro sem LLM recebe, das pessoas à vista, o tipo de laço, o afeto, se estão perto ou ao alcance, se são
  casadas ou presas. Nada revela uma morte que a pessoa não viu (o cônjuge morto longe continua cônjuge e o filho
  continua contado até ela saber).

## 6. Cérebros

| Cérebro | Uso | Como decide |
|---|---|---|
| `mock` | Padrão, sem GPU; linha de base | Regras de sobrevivência e rotina, mais o livre-arbítrio: opções com utilidade que depende de traços, necessidades, emoções e família; sorteio softmax com semente por pessoa |
| `chaos` | Testes | Qualquer intenção, inclusive inválida |

No `mock`, as escolhas de convívio (`opcoes_convivio` em `livre_arbitrio.py`) também são opções com peso, e a
rotina (calar, seguir a vida) concorre com todas:

- diante de um roubo ou ataque que acabou de ver, ou do autor de algo que viu nos últimos dias: gritar, fugir,
  atacar o agressor (só ao alcance), prender, confiscar o roubado, castigar. Pesam coragem, agressividade,
  liderança, rancor, empatia, medo, o afeto pelo autor e pela vítima e haver regras adotadas;
- contar o que viu a alguém de quem não desgosta ("Você soube? ..."), ou calar. Pesam sociabilidade,
  honestidade, o afeto pela vítima e o medo do autor, se ele está à vista;
- aceitar um pedido de casamento (pelo afeto), pedir um amigo em casamento (raro e sem insistir todo dia),
  separar-se quando o afeto pelo cônjuge ficou negativo;
- em casa com o cônjuge, de tempos em tempos, rever quantos filhos quer: menos quando falta comida ou dinheiro,
  às vezes mais quando a vida está farta.

| `llm` | Experimentos | Um modelo de linguagem escreve a intenção, o pensamento e, se desejar, um plano |

O cérebro `llm` (`brains/llm.py`) funciona assim:

- **Cognição em camadas:** o modelo é chamado quando algo é saliente (viu, ouviu algo dirigido a ele, há votação,
  há notícia) ou a cada `every` turnos, com limite diário por pessoa.
- **Entre chamadas:** executa uma etapa do plano escolhido pelo habitante, continua um deslocamento ou segue a
  rotina do cenário. A execução de etapas futuras começa pelo catálogo cotidiano (`ir_para`, `mover`, `esperar`,
  `trabalhar`, `comprar`, `vender` e `pegar`, conforme o cenário). O habitante pode escolher as demais ações
  diretamente em uma nova deliberação.
- **Plano do habitante:** além da ação do turno, a resposta pode trazer `plano` com um objetivo e até três etapas
  futuras tipadas. O motor informa se a etapa foi concluída, segue em andamento ou foi bloqueada. Chegar ao
  destino conclui o deslocamento. Caminhar ao emprego faz parte da etapa de trabalho, que só avança após
  trabalhar ou estudar. Um portão fechado pausa a etapa mesmo quando o movimento até ele foi aceito.
- **Revisão:** o habitante recebe seu próprio progresso e motivo da pausa. Pode retomar a etapa, abandonar
  o plano, substituí-lo ou escolher uma ação avulsa. O SQLite guarda as transições em eventos privados
  `plano`. O estado em execução permanece entre turnos, com retomada após reinício reservada aos checkpoints.
- **Falha na decisão:** erro de transporte ou resposta inválida faz o habitante esperar sem atribuir um novo
  pensamento a ele. O registro indica `falha_transporte` ou `falha_parse` no turno da chamada. No turno
  seguinte o modelo é consultado de novo, sem esperar o intervalo mínimo (`min_gap`) nem a rotina de `every`
  turnos; `aguardando_llm` só aparece quando o limite diário de chamadas impede a nova consulta. O progresso fica
  guardado e a retomada de um plano pausado exige uma nova decisão do habitante.
- **Prompt:** retrato da pessoa + `ENQUADRAMENTO` (você é esta pessoa, não um assistente; o pensamento é secreto;
  desligável com `--sem-enquadramento`) + mundo + ações do cenário + esquema JSON. O prompt nunca diz o que
  sentir.
- **Reflexão:** a cada `--reflexao-dias` (padrão 7), com deslocamento por pessoa, o modelo relê até 25
  lembranças e escreve até 3 conclusões, que voltam como lembranças "pensei".
- **Reprodutibilidade:** as chamadas registradas em `llm_calls` guardam prompt, resposta e parâmetros, com
  tokens e latência quando disponíveis. A chave do cache é o hash de (parâmetros, prompt).
  A [reprodução por execução](#82-reprodução-de-uma-execução-com-llm) verifica o histórico a partir
  dessas respostas.
- **Versões de prompt:** `PROMPT_VERSION = 4` (surto), `PROMPT_VERSION_GERAL = 9` (9: votar só com algo em votação; 8: venda entre moradores; 7: vida urbana; 6: ações de convívio,
  justiça e ciclo de vida), `REFLEXAO_VERSION = 1`.
  Mudou um texto de prompt? Suba a versão.

## 7. Cenários

Um cenário é uma subclasse de `Cenario` (`genesis/cenarios/base.py`) ou um arquivo JSON que herda de um deles.

- **Ganchos:**

  | Gancho | Para que serve |
  |---|---|
  | `preparar_mapa`, `pos_povoar` | Montar o mundo e as pessoas |
  | `texto_mundo`, `visivel`, `descrever`, `ao_ver` | O que se vê e como se descreve |
  | `estado_proprio`, `completar_obs` | O que a pessoa sente e sabe |
  | `aplicar`, `resolver_ataque`, `ao_falar` | Ações e seus efeitos |
  | `inicio_turno`, `depois_das_acoes`, `progresso`, `deve_parar` | O tempo |
  | `censo_extra`, `indicadores`, `campos_pessoa`, `resumo_extra` | Medidas e relatórios |

- **Constantes:** `ACOES`, `TURNOS`, `MINUTOS_POR_TURNO`, `PARAMS`, `VARIANTES`, `DEPENDENTES`,
  `MEMORIAS_POR_TURNO`, `MEMORIAS_UNICAS` e `RNG_EXTRA`.

| Cenário | Turno | Essência |
|---|---|---|
| `surto` | 10 min | Forasteiro que morde; condições `zombie_visible` e `control_no_symptoms` |
| `sociedade` | 1 dia | Trabalho, salário, mercados, preço, comida, fome, filhos, regras, projetos (linha de base) |
| `escassez` | 1 dia | Não chega mais comida; a reserva dura uns 10 anos |
| `meteoro` | 1 dia | Impacto anunciado em 10 anos; abrigos |
| `inflacao` | 1 dia | Preços sobem 20% ao ano; salários repõem só parte |
| `muro` | 1 dia | Muro entre periferia e centro; portões controlados, abertos ou fechados |
| `cenarios/*.json` | — | `seca`, `colapso_bancario` e qualquer cenário novo sem código |

**Física genérica** (`fisica.py`, vale para qualquer cenário com muros):

- `danificar`, `reforcar` e `consertar` o muro;
- `arremessar` comida, dinheiro ou pedra por cima;
- `pegar` do chão, `esconder` e `vigiar`, com impedimento.

**Árbitro** (`arbitro.py`): recebe a descrição do habitante e propõe uma ação física do catálogo.

- Os árbitros por regras e por LLM compartilham a triagem de citações, negações, perguntas e marcas explícitas
  de hipótese, desejo, fala ou ironia (`texto_acionavel`). A triagem é feita **por oração**: uma oração
  hipotética não apaga a ação afirmada na mesma frase ("Se ninguém abre, eu arrombo o portão" é tentativa;
  "Se faltar comida, posso quebrar o muro" não é). O texto sem peça executável fica registrado como expressão
  observável. A versão do prompt e cache do árbitro LLM é 2.
- Doar e atacar por ação livre exigem um alvo identificável. A resolução usa a referência explícita ou uma única
  pessoa mencionada entre as referências visíveis. A física do motor verifica alcance e demais condições.
- O evento `tentativa_acao_livre` registra a operação proposta antes da resolução. O evento `livre_<ação>`
  registra o resultado autoritativo e aponta para a tentativa em `tentativa_seq`. O evento `acao_livre` liga
  os dois com `tentativa_seq` e `efeito_seq`. O campo `aceita` do evento de resolução indica se a ação
  física passou pelas precondições. `ok` indica se o efeito foi obtido, inclusive quando um ato aceito falha
  no sorteio, como uma tentativa de roubo frustrada.
- Testemunhas de uma tentativa física recebem as observações produzidas pelo motor, conforme alcance e
  consequências. Os dois eventos internos usam o estado `engine` e o Studio continua lendo o contrato v2.

## 8. Reprodutibilidade

- **Geradores aleatórios separados** por subsistema: `pop`, `order`, `infect`, `zombie`, `engine`, os do
  cenário (`economia`) e `psique`, sempre no fim. Por isso acrescentar um sistema novo não muda os sorteios dos
  antigos.
- **Mesma semente, mesmo registro**, byte a byte (`log.digest()`, com teste).
- **Digest do surto:** mudanças no núcleo não podem alterar o digest das sementes 1002 e 7 sem justificativa.
- **O registro é a fonte da verdade:** leis, autores, votos, mortes e indicadores saem de consultas a ele.

### 8.1. Checkpoint retomável

`checkpoint.py` salva em SQLite o estado após um turno completo com cérebro mock. O arquivo contém apenas
a execução escolhida e inclui habitantes, memória, filas de percepção, portas, propostas, estado do
cenário e dos agentes, geradores aleatórios completos, configuração, eventos e snapshots. O formato tem
versão própria e verifica o digest do estado, da configuração e dos eventos. Mudanças incompatíveis no
estado ou nas regras do Surto exigem revisão dessa versão.

```bash
python -m genesis.run --cenario surto --brain mock --seed 1002 --ticks 180 --pausar-no-turno 108 --checkpoint saida/pausa.sqlite
python -m genesis.run --retomar saida/pausa.sqlite --db saida/retomada.sqlite
```

A pausa deixa o registro aberto. A retomada usa a duração e os parâmetros salvos, preserva o histórico e
grava o evento final ao encerrar. O arquivo de pausa é publicado inteiro em um caminho novo, em volume
com suporte a hard links, como NTFS. A retomada lê esse arquivo e pode gravar em um banco novo ou continuar
em memória. O formato de replay do Studio segue independente.

O Surto usa o formato 1. Os demais cenários usam o formato 2 (`estado.py`), que guarda o grafo inteiro de objetos em
JSON, com uma lista fechada de classes e sem `pickle`: abrir um arquivo não executa código. Um sistema novo entra no
checkpoint sozinho; um tipo desconhecido gera erro em vez de perda silenciosa. A persistência do cérebro LLM segue pendente.

### 8.2. Reprodução de uma execução com LLM

`python -m genesis.run --db saida/llm.sqlite --replay-de "ID_DA_EXECUCAO" --json` lê o SQLite de origem e
reexecuta o motor em memória. O ID aparece na primeira linha do relatório original. O cenário, a semente,
o modelo, a temperatura e a duração vêm do registro. Use as mesmas opções do original para o árbitro,
o enquadramento e a frequência da reflexão. Uma mudança de regras ou de prompt pode invalidar um cache.

Decisão, reflexão e árbitro consultam somente as respostas da execução escolhida. Respostas inválidas
recebidas do modelo continuam reproduzindo a mesma falha de leitura. Uma resposta ausente ou uma falha de
transporte sem resposta bloqueia a reprodução. O resultado é conferido por SHA-256 dos eventos e comparação
de snapshots. O digest equipara `llm` a `cache` e compara as referências de tentativa e efeito pela
posição dos eventos na execução, já que os números de sequência absolutos pertencem ao banco de origem.
As métricas do relatório de reprodução indicam uso de cache.

## 9. Studio e contrato

- `export.py` grava o contrato `genesis-replay` v2 (resumo em [`GUIA_COLABORACAO_GPT.md`](GUIA_COLABORACAO_GPT.md),
  seção 6). Os traços novos entram em `pessoas[].tracos` sem quebrar a interface.
- `serve.py` liga o Studio ao motor em 127.0.0.1. Cada servidor tem sua própria sessão. Uma única thread
  de trabalho cria a simulação e sua conexão SQLite, aplica os lotes de turnos e produz os retratos de estado.
  As requisições HTTP podem chegar em paralelo. Cada comando da sessão é atendido por vez, então uma leitura
  observa o estado entre lotes. A conexão é fechada pela thread dona após substituição ou encerramento da sessão.
- A arte é gerada no Blender a partir do mapa do motor (`studio/blender/cidade_motor.py`). Veja
  [`studio/ARQUITETURA.md`](../studio/ARQUITETURA.md).

## 10. Bancada de fidelidade (`bancada.py`)

Mede, sem rodar a sociedade inteira, se um modelo e um prompt fazem cada personagem agir como a pessoa que é:

- 8 situações fixas, uma delas de controle (dia comum);
- 7 personalidades (2 boas, 1 comum sob pressão, 4 sombrias);
- 3 versões de prompt;
- respostas classificadas como prossocial, neutra, egoísta, antissocial ou violenta.

Métricas: espalhamento entre sombrias e boas, falso alarme no dia comum, moralização e a mudança da mãe comum entre
o dia comum e as crises. Detalhes em [`PLANO_FIDELIDADE.md`](PLANO_FIDELIDADE.md).

## 11. Testes (`python -m pytest -q`)

| Arquivo | Testes | O que garante |
|---|---|---|
| `test_cenarios.py` | 40 | Todos os cenários rodam e são determinísticos; conservação da comida; portões; meteoro; JSON; nada proibido nos prompts |
| `test_urbano.py` | 69 | Cada sistema urbano, 20 combinações sorteadas com intenções absurdas, valores impossíveis recusados, água e trânsito perto dos dados, herança, eleição, árbitro, cidades gêmeas |
| `test_vida.py` | 22 | Idades e teto, velhice, aposentadoria e primeiro emprego, criança que cresce, nascimentos só quando os dois querem, casal idoso ou do mesmo sexo sem filhos, teto de filhos, relações que mudam, notícia pela fala, ferimentos, prender, fugir, soltar, confiscar, expulsar, punir, casar e separar, reações variadas, conservação da comida, sem vazar morte não vista |
| `test_psique.py` | 22 | Traços, retratos, família, cuidado, perda por percepção física, fala como relato, órfãos, reflexão e liberdade de escolha |
| `test_contrato_servidor.py` | 22 | Contrato do Studio, requisições concorrentes, isolamento e ciclo de vida das sessões |
| `test_invariantes.py` | 16 | Leis do surto: mortos não agem, registro append-only, determinismo, sem vazamento |
| `test_fisica.py` | 33 | Física, livre-arbítrio, triagem de ações livres, alvos e registro de tentativa e efeito |
| `test_planejamento.py` | 12 | Etapas escolhidas, chegada, trabalho, obstáculos, falha de LLM, revisão, orçamento e cache |
| `test_checkpoint.py` | 14 | Retomada fiel ao estado interno, registro e snapshots, inclusive em processos distintos |
| `test_replay_llm.py` | 7 | CLI sem chamadas ao modelo, cache isolado por execução, eventos, vínculos causais, snapshots e erros de reprodução |
| `test_correcoes.py` | 16 | run_id único, falhas de transporte e de resposta, pausa e recuperação da LLM, alvo ambíguo, quórum, snapshots, cenário inválido |
| `test_estresse.py` | 8 | Até 300 habitantes |
| `test_bancada.py` | 3 | Métricas da bancada; retratos sem prever ação |
| `test_visual.py` | 1 | Studio no Chromium (pulado sem Node e Playwright) |

### Prefeituras experimentais

[governo.py](../genesis/governo.py) cria réplicas independentes de Sociedade por uma subclasse local de configuração. O catálogo, o Studio e os cenários comuns ficam intactos. Os habitantes usam MockBrain. Uma Prefeitura recebe a simulação existente e pode ser substituída entre períodos sem recriar moradores ou caixa. A política vigente continua até uma decisão válida. Trocar a instância reinicia a memória do controlador.

- **Cidade** retém de 0 a 30% em passos de 5 pontos, apenas de salários efetivamente pagos. Ao fim das ações, divide centavos inteiros igualmente entre moradores vivos no mapa. Sobras permanecem em caixa. Bolsas e aposentadorias não entram na base. A regra é uma retenção automática na fonte, sem simular fiscalização ou sonegação.
- **Algoritmo** mede o primeiro período e experimenta uma taxa diferente. Se a meta não melhora, restaura a taxa anterior e mede novamente. Maximiza dias pagos ou mediana de rações compráveis com saldo pessoal, ou minimiza fome ou Gini. Não desfaz o passado nem estima causalidade.
- **Eleito** faz uma eleição a cada oito períodos ou na primeira decisão após perda de elegibilidade. Adultos vivos e livres votam (ser expulso de um prédio não tira o voto; estar preso tira) entre até três nomes sorteados, incluindo o titular elegível. Preferências dependem de empatia e egoísmo. Variação do próprio poder de compra pesa no voto sobre o titular. A escolha do eleito também considera sua fome e variação individual. Fluxo aleatório separado do motor. Sem elegíveis, o cargo fica vago. É uma regra eleitoral experimental, sem campanha ou candidatura voluntária.
- **LLM e humano** recebem o mesmo boletim agregado. A LLM recebe a meta, sem dados privados nem ferramentas. Uma resposta inválida ou falha de conexão mantém a taxa, registra o erro e resulta em saída não zero ao concluir. O humano decide pelo terminal.

O JSON opcional guarda configuração, eleições, decisão e boletins antes/depois. Arrecadação e dias pagos são por período, mortes e roubos são acumulados. O saldo mediano é expresso em rações ao preço corrente. Não há PIB, migração, checkpoint ou replay completo deste experimento. A reprodução SQLite do Muro é independente.
