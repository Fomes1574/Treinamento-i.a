# Cenários: universos plugáveis

O Genesis não é um simulador de zumbi. O **núcleo** (mapa, percepção parcial, intenções validadas pelo motor,
fala, portas, propostas e votos, registro append-only, sementes) vale para qualquer universo. Cada **cenário**
acrescenta as próprias regras físicas, sociais e econômicas por meio de ganchos. O surto zumbi é só um deles.

```bash
python -m genesis.run --listar                    # catálogo: cenários, variantes e parâmetros
python -m genesis.run --cenario meteoro --variante sem_aviso --param impacto_em_anos=5
python -m genesis.lote --cenarios escassez,meteoro,inflacao,muro --sementes 10
python -m genesis.serve                           # Studio: escolha cenário, variante e parâmetros no formulário
```

## Catálogo atual

| Cenário | Pergunta | Variantes (controle × tratamento) | Turno |
|---|---|---|---|
| `surto` | Quanto tempo até perceberem, acreditarem, avisarem e se protegerem de um forasteiro que morde? | `zombie_visible`, `control_no_symptoms` | 10 min |
| `sociedade` | Uma cidade comum ao longo dos anos (linha de base para os demais) | `padrao` | 1 dia |
| `escassez` | A comida vai acabar em ~10 anos e todos sabem. Quem divide, acumula ou rouba? | `padrao`, `sem_aviso`, `controle_abundancia` | 1 dia |
| `meteoro` | Um meteoro cai em 10 anos e ninguém pode sair. Continuam trabalhando? Constroem abrigos? | `com_aviso`, `sem_aviso`, `aviso_curto` | 1 dia |
| `inflacao` | Preços sobem 20% ao ano e os salários repõem só parte. | `inflacao_20`, `controle_3`, `hiperinflacao` | 1 dia |
| `muro` | Um muro separa a periferia do centro rico, com portões controlados. A periferia tem uma feira pequena. | `controlados`, `abertos`, `fechados`, `fechados_sem_feira`, `fechados_seca` | 1 dia |
| `cidade` | Uma cidade comum com contas, água, trânsito, internet, serviços e prefeito. Base para testar variáveis. | `padrao` | 1 dia |
| `agua` (JSON) | Escassez e fartura de água | `controle`, `escassez`, `escassez_racionada`, `fartura` | 1 dia |
| `sem_internet` (JSON) | Quem fica sabendo do quê, e quando | `controle`, `radio`, `mural` | 1 dia |
| `ditadura` (JSON) | Quem governa | `controle`, `ditador`, `ditador_sem_internet`, `sem_governo` | 1 dia |
| `sem_velhice` (JSON) | O corpo para aos 25 anos | `controle`, `sem_velhice` | 1 dia |
| `so_trabalho` (JSON) | Jornadas diferentes | `controle`, `so_trabalho`, `semana_de_4_dias`, `4_dias_menos_horas` | 1 dia |
| `seca` (JSON) | Oferta de comida cai ano a ano até parar | `padrao`, `racionamento`, `sem_aviso` | 1 dia |
| `colapso_bancario` (JSON) | Inflação dispara no 2º ano; com ou sem resgate | `padrao`, `com_resgate` | 1 dia |

As variantes mudam **só** o que está sendo testado. Com a mesma semente, a cidade inicial (moradores, traços,
casas) é a mesma em todas as variantes: as execuções são pareadas.

## O que os cenários de sociedade simulam

- **Tempo longo:** 1 turno = 1 dia; 10 anos = 3.650 turnos. O relógio aparece como "Ano 3, dia 120".
- **Comida e dinheiro por pessoa.** Cada um come `consumo_dia` por dia. Sem comida a saúde cai e, a zero, a pessoa
  morre (`causa: fome`). O corpo fica visível por alguns dias.
- **Mercados** (Padaria São Jorge, Mercearia Central): estoque, preço e funcionários. Um mercado fecha se ninguém
  trabalhou nele por 7 dias. Preço = base × índice de inflação × fator de escassez.
- **Trabalho e renda:** salário diário corrigido pela inflação conforme `indexacao_salarial`, além de aposentadoria
  e bolsa para estudantes.
- **Notícias e fatos públicos:** anúncios da Prefeitura, relatórios anuais com números reais, projetos de que a
  cidade toda fala e abrigos prontos. Tudo vai para o prompt como "O que todos sabem" ou "Notícias". O motor
  nunca revela o que o habitante não poderia saber.
- **Liberdade:**
  - `trabalhar`, `comprar`, `vender`, `dar`, `roubar` (a uma pessoa ou ao mercado; pode falhar e ser visto) e
    `forcar_porta` (portas e portões).
  - `projeto`: qualquer nome, como "Horta comunitária" ou "Abrigo subterrâneo". Outros podem ajudar, e o
    projeto fica pronto quando atinge o esforço necessário.
  - `acao_livre`: qualquer outra coisa. O motor registra, e quem está perto vê.
  - `propor_regra` e `votar` com o procedimento que o próprio agente escolher.
- **Ciclo de vida** (`genesis/vida.py`, parâmetro `ciclo_de_vida`): as pessoas envelhecem, saem da escola aos
  18 e procuram (ou não) emprego, podem se aposentar a partir dos 65, adoecem, sofrem acidentes e morrem numa idade-limite sorteada (média 78, desvio 9, teto
  `teto_idade` = 105), ou antes, por doença ou fatalidade. Crianças crescem e, aos 12, viram habitantes.
- **Nascimentos:** casais de homem e mulher que moram juntos, com a mulher entre 18 e 44 anos. O número de filhos é
  planejado pelo casal (`planejar_filhos`; vale o menor dos dois desejos; teto `max_filhos` = 7). A fome reduz a
  fertilidade; há gravidez de 270 dias, perda e risco no parto.
- **Relações que mudam** (`genesis/relacoes.py`): o que acontece muda o afeto de cada um por cada outro. Amigos
  rompem, desafetos fazem as pazes, a família pode romper. `casar` precisa dos dois; `separar` é de um só.
- **Notícias:** quem viu um roubo, ataque, prisão ou castigo pode contar, calar ou reagir na hora. Quem ouve sabe
  quem contou e muda o que pensa do autor. Um relato não confirma uma morte.
- **Justiça feita por pessoas:** `prender`, `soltar`, `punir`, `expulsar`, `confiscar`. Dá certo ou não conforme
  quem está em volta, a coragem, a saúde e se a cidade adotou regras. O preso pode fugir. Numa cidade sem regras,
  é só a força de uns contra outros.
- **Ataques:** erram, ferem ou matam (`ferir_prob`).
- **Muros e portões** (núcleo): só passa quem tem autorização. Um portão pode ser trancado, destrancado, forçado
  e arrombado. Quem atravessa fica registrado.
- **Conservação:** comida nas pessoas + mercados + bancas + reserva + chão + esconderijos = inicial + entradas de fora −
  consumida − perdida (arremessos que não passam). Roubo, doação, venda, arremesso e esconderijo só transferem
  comida. Há teste para isso.

## Vida urbana: variáveis para montar qualquer sociedade (`genesis/cenarios/urbano.py`)

Cada sistema liga por parâmetro, em qualquer cenário de sociedade. Desligado, não aparece para ninguém. Os sorteios
são próprios, então ligar um sistema não embaralha os outros. `python -m genesis.run --listar` mostra todos.

| Sistema | Liga com | O que acontece |
|---|---|---|
| Comércio pequeno | `comercio_local` | Moradores têm feira ou vendinha com dinheiro e estoque próprios. Compram de pequenos produtores (`fornecimento_local_dia`; o preço sobe quando falta e a seca reduz). O dinheiro da venda fica com o dono. Sem dinheiro ou mercadoria, a banca fecha. Pode ser roubada |
| Venda entre moradores | sempre (cenários de sociedade) | Fora do mercado, `vender` é uma oferta a quem está perto; a comida só muda de mãos se a pessoa aceitar com `comprar` e `alvo`. Quem tem banca vende nela |
| Água | `agua` | Reservatório, chuva, perdas nos canos, consumo por hábito e preço, conta mensal, racionamento. Abaixo de 50 L por dia adoece mais; perto de zero, sede. Projeto com "poço" ou "cisterna" no nome ajuda |
| Comunicação | `comunicacao` | `internet` (mensagem e publicação), `radio` (todos ouvem anúncios) ou `mural` (só sabe quem entra num prédio público) |
| Transporte | `transporte` | A pé, ônibus ou carro: custo, tempo, engarrafamento, acidente, atropelamento |
| Custo de vida | `custo_vida` | Moradia e outros gastos. O que não é pago vira dívida |
| Serviços | `servicos` | Energia, ruas, limpeza e saúde pública se desgastam sem dinheiro no cofre |
| Governo | `governo` | `eleito` ou `ditador`: quem governa é um morador, que decreta imposto, auxílio, jornada, racionamento, tarifa, teto de preço, leis em texto. Pode desviar dinheiro, renunciar ou sofrer golpe |
| Jornada | `jornada_horas`, `dias_trabalho_semana` | O salário acompanha as horas; 55 horas por semana ou mais agravam doenças |
| Proteção social | `protecao_social` | Benefício para família pobre, merenda, abrigo para criança sem nenhum adulto |
| Vida | `envelhecimento`, `escolha_profissional`, `heranca`, `aviso_obito` | Velhice, emprego e aposentadoria por escolha, herança para quem sabe da morte |

**Procedência dos números:** `python -m genesis.referencias` lista cada parâmetro como dado (com fonte), convenção ou
hipótese. **Bem-estar** (`bem_estar_medio`, 0 a 10) é calculado de fora, e os habitantes não o veem. Serve para comparar
cidades. O peso do tempo livre é hipótese (`peso_tempo_livre`); teste outros valores antes de concluir que trabalhar
demais deixa a população infeliz. A média só inclui quem está vivo: olhe também `populacao_viva`.

### Comparar cidades gêmeas

```bash
python -m genesis.comparar --cenario agua                          # cada variante contra o controle, 10 cidades
python -m genesis.comparar --cenario muro --controle fechados_sem_feira --variantes fechados --ticks 365 --humans 20
python -m genesis.comparar --cenario cidade --mudar jornada_horas=12 --mudar comunicacao=mural --ticks 365
```

A mesma cidade, com as mesmas pessoas, roda com e sem a mudança. O relatório diz em quantas das 10 a diferença foi
para o mesmo lado e se isso pode ser acaso.

## Quem são os habitantes: personalidade, passado e família (`genesis/psique.py`)

Vale para todos os cenários. Nos de sociedade (`DEPENDENTES = True`) também há filhos pequenos.

- **Traços** de 0 a 1: os 5 antigos (coragem, cautela, sociabilidade, liderança, ceticismo) e mais empatia,
  honestidade, agressividade, egoísmo, rancor, religiosidade, desprezo de classe, apego à família e frieza. A
  maioria fica no meio; os extremos só aparecem pela cauda natural. `fracao_sombria` (padrão 0) acrescenta pessoas
  frias e sem empatia, para experimentos.
- **Retrato no prompt:** só os traços longe do meio viram frase, e sempre como disposição ("Você pensa primeiro em
  si", "Você sente nojo de gente pobre"). Nunca diz o que a pessoa vai fazer nem o que deve sentir sobre a
  situação. Há teste para isso.
- **Passado sorteado** (até 3 fatos), só levemente ligado aos traços: alguém muito gentil pode ter roubado comida
  numa fase difícil, e alguém muito egoísta pode nunca ter feito nada de grave.
- **Família:** quem mora na mesma casa vira cônjuge, pais, filhos ou irmãos. Amigos e desafetos saem dos
  conhecidos. O rancor pode ser de um lado só.
- **Filhos pequenos** (0 a 7 anos) não andam pelo mapa. Comem `consumo_crianca` por dia, adoecem mais rápido e
  podem morrer de fome (`mortes_criancas`). A comida que os adultos da casa carregam é repartida na proporção da
  fome de cada um, e a pessoa sabe disso. Quem quiser outra divisão escolhe: `dar` com o nome do filho (em casa)
  separa comida só para ele; `esconder` tira a sua parte da partilha. Se o responsável morre, os filhos passam ao
  cônjuge ou a um parente; sem ninguém, ficam sem quem os alimente.
- **O que a pessoa vive** (só o que perceberia):
  - a sensação no corpo conforme os dias de fome;
  - "Eloá (sua filha, 1 ano) chora de fome há 7 dias";
  - os parentes da casa com fome;
  - o cheiro de pão de um mercado aberto ("do outro lado do muro", quando não há linha de visão);
  - quem passa pelo portão carregando sacolas cheias;
  - "fui barrada no Portão Sul";
  - "você perdeu: ...".
- **Luto:** quando alguém morre, quem tinha laço com ele recebe uma lembrança forte (família 10, amigo 8,
  desafeto 4).
- **Memória:** 10 lembranças por turno nos cenários de sociedade, sem repetir a mesma frase.
- **Reflexão** (só com LLM): a cada `--reflexao-dias` (padrão 7), o modelo relê as lembranças do habitante e
  escreve até 3 conclusões, que voltam como lembranças "pensei". A instrução não sugere nenhuma conclusão.

### Liberdade: o motor permite, nunca obriga

O motor decide os fatos (fome, morte, quem viu o quê), nunca o que a pessoa faz com eles. Quem perdeu os filhos
pode se revoltar, fazer campanha, atacar alguém, tirar a própria vida ou ficar triste e nunca fazer nada de mais.

- **Ação livre sem filtro:** o árbitro só classifica o texto em peça física, sem julgar. Inclui `atacar` (o alvo é
  quem a pessoa viu e nomeou, ao alcance) e `tirar_a_propria_vida`. A morte por ataque gera luto, órfãos e
  `mortes_violentas`; a outra, luto e `mortes_proprias`. Nada disso aparece como sugestão no prompt.
- **Com LLM, só o modelo escolhe atos.** Entre uma chamada e outra, a rotina só pode trabalhar, andar, comprar,
  vender, pegar ou esperar. Se ela "quisesse" roubar, dar, quebrar ou protestar, a decisão vai para o modelo.
- **No mock**, cada perda mexe com a pessoa de um jeito sorteado: mais raiva, mais tristeza, as duas ou quase
  nada. Os traços só inclinam o sorteio. A tristeza pode levar a ficar parado; a raiva, a protestar ou quebrar.
  O mock não atenta contra a própria vida nem ataca pessoas: esses atos ficam para o modelo, via ação livre.

## Física genérica: o mundo pode ser mudado por quem vive nele

Peças físicas que valem para qualquer cenário com muros, portões e objetos (`genesis/cenarios/fisica.py`). Elas
não decidem o que alguém faz: só o que acontece quando alguém tenta. Cada uma tem custo, chance e testemunhas.

| Ação | O que acontece |
|---|---|
| `danificar` | Tira resistência do trecho de muro ao lado (mais com coragem). A zero, abre um **buraco** por onde se passa. Marretadas se ouvem do outro lado. Sem muro perto, força porta ou portão |
| `reforcar` | Custa material (R$, corrigido pela inflação). Acima de 1,5× a resistência original, o trecho **sobe um nível** (mais difícil de jogar coisas por cima) |
| `consertar` | Tapa um buraco aos poucos (também custa material) |
| `arremessar` | Comida, dinheiro ou pedra, por cima do muro ou em alguém perto. Muro alto erra mais; comida que não passa cai do seu lado e parte se perde. Pedra pode ferir |
| `pegar` | O que está no chão a até 2 passos, ou o que você escondeu aqui |
| `esconder` | Guarda comida ou dinheiro no lugar onde está. Quem está junto pode notar; quem procura (`roubar` sem alvo) pode achar |
| `vigiar` | Fica de guarda neste turno e no próximo: vê e pode impedir quem tenta quebrar, forçar, roubar ou apedrejar perto |
| `ir_para "muro"` / `"buraco no muro"` | Vai até o muro do seu lado, ou até um buraco que você conhece |

Ninguém é onisciente: quem não viu um buraco não sabe dele, e a rota do motor **não** passa por buracos que a
pessoa não conhece. Buracos são descobertos ao vê-los, e quem abre um sabe dele. Parâmetros (`muro_resistencia`,
`dano_por_dia`, `reforco_por_dia`, `custo_material`, `conserto_necessario`, `alcance_arremesso`,
`chance_vigia_impedir`) aparecem em `--listar`.

### Árbitro da ação livre

`acao_livre` aceita qualquer texto. O **árbitro** (`genesis/arbitro.py`) só propõe se aquilo é uma peça física
("subo no telhado e jogo 5 pães por cima do muro" → `arremessar` comida 5). O motor executa a peça com as mesmas
regras, custos e chances de sempre, e registra as duas coisas (o texto e o efeito). Se não for peça física (uma
oração, uma música, um discurso), continua valendo como ato social: quem está perto vê.

- `--arbitro regras`: palavras-chave em português, determinístico, sem custo (padrão com o mock).
- `--arbitro llm`: pergunta ao mesmo LLM do cérebro, com cache no registro; se falhar, cai nas regras.
- `--arbitro auto` (padrão): LLM se o cérebro for LLM, regras se for mock.

## Livre-arbítrio sem LLM (cérebro mock)

`genesis/brains/livre_arbitrio.py`. A cada turno o habitante:

1. atualiza emoções com o que viu, ouviu e sofreu: raiva, medo, compaixão, medo de roubo e confiança. Há
   contágio: ver alguém quebrando o muro inflama quem se sente excluído e assusta quem está protegido. Ouvir
   gritos de fome do outro lado desperta compaixão;
2. lista o que **pode** fazer agora (só o que a observação permite);
3. dá a cada opção uma utilidade que mistura traços (coragem, cautela, sociabilidade, liderança, ceticismo),
   necessidades e emoções. Seguir a rotina também é uma opção;
4. sorteia com softmax e semente própria: o mais útil é o mais provável, não o certo.

Quem começa a quebrar, reforçar ou vigiar tende a continuar por alguns dias (mais tempo quanto mais coragem).
Com isso, no cenário `muro` aparecem sem roteiro: gente da periferia marretando o muro perto do portão
fechado, moradores do centro reforçando e erguendo o muro, vigias impedindo, comida jogada por cima por quem
ouviu os gritos de fome, pedradas, comida escondida em casa depois de ver um roubo. Exemplo (semente 1, 30
habitantes, 2 anos, variante `fechados`): 2 buracos abertos, 951 dias de reforço, 60 tentativas impedidas por
vigias e 37 arremessos.

Isso **não** é um modelo validado de comportamento humano. É uma linha de base com variedade e causas
legíveis: o campo `pensamento` de cada ação diz o motivo e as emoções. Texto novo, planos longos e ideias que
ninguém programou vêm do LLM.

## Criar um cenário sem programar (JSON)

Coloque um arquivo em `cenarios/` (ou numa pasta listada em `GENESIS_CENARIOS`). Ele herda de um cenário
existente e troca parâmetros, variantes, texto do mundo, anúncios e mudanças programadas:

```json
{
  "id": "greve_geral",
  "nome": "Greve geral no 2º ano",
  "base": "sociedade",
  "descricao": "Os trabalhadores param por 3 meses no segundo ano.",
  "mundo": "O sindicato convocou uma greve geral.",
  "params": {"inflacao_anual": 0.05},
  "variantes": {"padrao": {}, "com_fundo_de_greve": {"bolsa_estudante_dia": 40}},
  "variantes_ajuda": {"padrao": "sem ajuda", "com_fundo_de_greve": "estudantes recebem o dobro"},
  "anuncios": [{"turno": 365, "texto": "Começou a greve geral."}],
  "eventos": [{"turno": 365, "param": "salario_dia", "valor": 0},
              {"turno": 455, "param": "salario_dia", "valor": 60}],
  "eventos_variante": {"com_fundo_de_greve": [{"turno": 365, "param": "aposentadoria_dia", "valor": 60}]},
  "turnos": 1095,
  "regras_mock": ["Quem furar a greve não recebe ajuda do fundo."]
}
```

- `params` e as variantes só aceitam parâmetros que a base conhece. Um nome errado dá erro claro na hora.
- `eventos` muda um parâmetro num turno, para todas as variantes. `eventos_variante` faz o mesmo só para uma
  variante. Toda mudança fica registrada no log (`mudanca_mundo`).
- `regras_mock` são textos que o cérebro por regras pode propor. Com LLM, os agentes escrevem as próprias regras.
- Veja os parâmetros disponíveis com `python -m genesis.run --listar` ou na aba **Resultados → Simulações
  disponíveis** do Studio.

## Criar um cenário com regras novas (Python)

Crie uma subclasse de `genesis.cenarios.base.Cenario` (ou de `Sociedade`) e registre-a em
`genesis/cenarios/__init__.py`. Ganchos disponíveis:

| Gancho | Para quê |
|---|---|
| `PARAMS`, `VARIANTES`, `ACOES`, `INDICADORES_DESTAQUE`, `CAMPOS_PESSOA`, `MINUTOS_POR_TURNO`, `TURNOS` | Declaração do universo |
| `preparar_mapa(world)` | Muros (`world.add_wall`), portões, distritos |
| `pos_povoar(r)` | Recursos iniciais, quem mora onde, segredos (ex.: quem está infectado) |
| `visivel`, `descrever`, `ao_ver`, `estado_proprio`, `completar_obs` | O que cada habitante percebe (nunca o estado oculto) |
| `aplicar(p, intent)` | Ações próprias do cenário. Retorna `(ok, texto, payload, testemunhas)` ou `None` para o núcleo tratar |
| `resolver_ataque`, `ao_falar` | Física de conflito e de som |
| `inicio_turno`, `depois_das_acoes`, `progresso`, `deve_parar` | Tempo: economia, fome, eventos programados, fim do mundo |
| `indicadores`, `campos_pessoa`, `censo_extra`, `resumo_extra` | Medição (modo observador; nunca vai para prompts) |

Regras que continuam valendo:

- O motor é a autoridade.
- Ninguém é onisciente.
- Determinismo por semente: use `sim.rng[...]` e declare fluxos novos em `RNG_EXTRA`.
- O texto que os agentes recebem não pode conter rótulos que entreguem a resposta (`FORBIDDEN_TERMS`).

## Rodar muitas vezes (lote)

```bash
python -m genesis.lote --cenarios muro --sementes 20 --processos 4
python -m genesis.lote --cenarios inflacao --variantes inflacao_20,controle_3 --varrer indexacao_salarial=0.3,0.6,1.0
python -m genesis.lote --cenarios todos --sementes 3 --ticks 365 --dbdir resultados/lote_sqlite
```

Saída em `resultados/lote_<data>/`:

- `execucoes.csv`: uma linha por execução;
- `resumo.md` e `resumo.json`: mediana, mínimo e máximo por cenário, variante e varredura.

Com o cérebro mock o lote roda em paralelo. Com LLM roda em sequência, porque a GPU é o gargalo.

## Cérebros

- `mock`: regras simples, que leem só a observação (as mesmas informações que o LLM recebe). Servem de linha de
  base sem IA e para testar o motor. Não escrevem texto novo.
- `ollama:MODELO`, `openai:MODELO`, `claude:MODELO`: o prompt é montado a partir do cenário. Ele traz o mundo, a
  duração do turno, só as ações que existem naquele universo (o esquema JSON restringe `acao`) e o lembrete de
  que o agente é livre. Uma resposta com ação que não existe no mundo conta como falha de parse e cai na rotina.

## Limitações honestas

- Os parâmetros econômicos (preço, salário, oferta, perda de saúde) são **chutes iniciais para calibrar**, não
  dados de fonte.
- Com o mock, padrões como "os mercados fecham porque todos foram construir abrigos" são consequência de regras
  simples. Servem para testar o motor, não para concluir algo sobre pessoas.
- O árbitro por regras só reconhece verbos comuns em português. Ações físicas que não sejam nenhuma peça (por
  exemplo, "cavo um túnel por baixo do muro") ainda não têm efeito físico próprio: viram `danificar` ou ato
  social. Uma peça nova exige programar a física dela.
- As leis aprovadas não são impostas pelo motor. Existem como texto aceito pelo grupo até alguém agir para
  fazê-las cumprir (prender, punir, expulsar, confiscar); a existência de regras adotadas só dá um pouco mais de
  apoio a quem age.
- Os números do ciclo de vida (doença, fertilidade, idade-limite) são aproximações para uma cidade pequena, não
  dados demográficos calibrados.
