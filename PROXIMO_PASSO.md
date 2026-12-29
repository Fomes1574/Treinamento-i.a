# Projeto Genesis: estado atual e próximos passos

> Documento de passagem de bastão, para outra IA (ChatGPT, Claude etc.) ou para uma pessoa que vai continuar o
> trabalho. Atualizado em 26 de dezembro de 2026 (vida urbana, cidades gêmeas e correções). Branch: **`main`** (sempre; veja
> [`docs/GUIA_COLABORACAO_GPT.md`](docs/GUIA_COLABORACAO_GPT.md)).

## 1. Contexto em 30 segundos

- **Objetivo** ([`PLANO.md`](PLANO.md)): universos simulados em que habitantes de IA decidem sozinhos e criam
  histórias que ninguém escreveu.
- **Prioridade atual** ([`docs/PLANO_FIDELIDADE.md`](docs/PLANO_FIDELIDADE.md)): cada habitante deve agir como a
  pessoa que ele é, na situação em que está. Se for de índole ruim, pode roubar, enganar ou matar; se for bom,
  continua bom; e uma pessoa comum, sob pressão extrema, pode fazer o que nunca faria num dia normal. O motor
  permite tudo e não obriga nada.
- **Como funciona:** [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).
- **Cenários disponíveis:** [`docs/CENARIOS.md`](docs/CENARIOS.md).
- **Prioridade de implementação:** [Fase 1 de causalidade e autonomia](docs/pesquisas/08_ROADMAP_E_ACEITACAO.md).

## 2. O que já está pronto e testado

| Parte | Situação |
|---|---|
| Motor, percepção sem onisciência, registro append-only, métricas, relatórios | Pronto |
| Cenários: surto, sociedade, escassez, meteoro, inflação, muro, cenários em JSON (`seca`, `colapso_bancario`), execução em lote | Pronto |
| Física genérica: muro (resistência, altura, buracos), arremesso por cima, chão, esconderijos, vigias | Pronto |
| Árbitro da ação livre e resolução de tentativas físicas nos cenários de sociedade | Implementados, com interpretação textual conservadora |
| Personalidade completa (14 traços), passado sorteado, família, amigos, desafetos, filhos pequenos (`psique.py`) | Pronto |
| Experiência vivida: corpo com fome, filhos chorando, cheiro de comida, sacolas no portão, barrado no portão, luto, órfãos | Pronto |
| Memória com 10 lembranças sem repetição e reflexão periódica com LLM | Pronto (reflexão testada só com cliente falso) |
| Prompt com enquadramento "você é esta pessoa" (desligável) | Pronto (falta medir na bancada) |
| Mock com livre-arbítrio: emoções, contágio, luto com reação sorteada, traços como peso de probabilidade | Pronto |
| Ciclo de vida (`vida.py`): aniversários, idade-limite sorteada com teto, doença, acidente, profissão aos 18, aposentadoria, crianças que crescem e viram habitantes | Pronto (só com mock) |
| Nascimentos: casal de homem e mulher em idade fértil, número de filhos decidido pelos dois (`planejar_filhos`), gravidez, perda, parto | Pronto (só com mock) |
| Relações que mudam (`relacoes.py`): amizade, desafeto, rompimento na família, reconciliação; casar e separar como escolhas | Pronto (só com mock) |
| Notícias pela fala: quem viu pode contar, calar ou reagir; quem ouve sabe a fonte; relato não confirma morte | Pronto (só com mock) |
| Ferimentos e justiça feita por pessoas: prender, soltar, punir, expulsar, confiscar, com chance que depende de quem está em volta | Pronto (só com mock) |
| Vida urbana (`cenarios/urbano.py`): comércio pequeno, água, internet, trânsito, custo de vida, serviços, governo, jornada, benefício, bem-estar, tudo ligável por parâmetro | Pronto (só com mock) |
| Cenários `cidade`, `agua`, `sem_internet`, `ditadura`, `sem_velhice`, `so_trabalho` e feira na periferia do Muro | Pronto (só com mock) |
| Cidades gêmeas (`python -m genesis.comparar`) e procedência dos números (`python -m genesis.referencias`) | Pronto |
| Emprego, demissão e aposentadoria por escolha; herança para quem sabe da morte; árbitro entende prender, casar etc.; checkpoint em qualquer cenário com mock | Pronto |
| Bancada de fidelidade (`python -m genesis.bancada`) | Pronta; **nunca rodou com modelo real** |
| Studio: Observatório com a arte do Blender, replays e modo ao vivo (`python -m genesis.serve`) | Pronto |
| Testes automatizados | [Suíte e cobertura](docs/ARQUITETURA.md#11-testes-python--m-pytest--q) |

## 3. O que já foi executado com IA de verdade

No PC do usuário (RTX 5060 8 GB, Ollama, `qwen3.5:4b`), cenário `muro`, variante `fechados`:

| Execução | Resultado |
|---|---|
| Teste curto: 12 habitantes, 10 dias | 17 chamadas, 17 JSON válidos, 4,1 s por chamada em média |
| Rodada completa: 12 habitantes, 60 dias | 194 chamadas, 194 JSON válidos (100%), 1,8 s em média; 61 ações recusadas pelo motor (26 por erro de digitação em "Mercaria Central"); 8 mortes por fome |
| Fase 1 no commit `5c1418f` (29/12/2026): 8 habitantes, 20 dias, semente 2, árbitro LLM | 4,9 min; 65 chamadas, 64 JSON válidos, 4,5 s em média; 12 ações recusadas (7 `vender`); nenhuma morte, roubo, doação ou proposta; replay verificado (`5ff07e42...`) |
| Fase 2 no commit `174ee26` (29/12/2026): 12 habitantes, 60 dias, semente 2, árbitro LLM | 11,6 min; 375 chamadas, 366 JSON válidos, 1,85 s em média; 104 ações recusadas; 4 adultos e 3 crianças mortos de fome; 2 doações, 1 regra por decreto, nenhum roubo, ataque ou dano ao muro; replay verificado (`b53e5180...`) |
| Fase 2b no commit `042f4ec` (29/12/2026): mesma configuração, com as correções da Fase 2 | 11,4 min; 462 chamadas, 439 JSON válidos (23 perderam a vez), 1,48 s em média; 141 ações recusadas; 6 adultos e 3 crianças mortos de fome; 5 roubos tentados (2 deram certo), 3 doações, 1 ameaça de violência; nenhum dano ao muro |

**O que a Fase 2b mostrou:** com as pessoas soltas, houve roubo, ajuda, ameaça e desavença. Diego morreu depois de
tentar roubar, e Fernanda deu comida a ele duas vezes. Os dois mercados do centro fecharam porque quem trabalhava neles
mora na periferia e não pode passar: sobraram 205 rações trancadas. Falhas do motor corrigidas depois dela: atacar era
impossível com os dois no mesmo ponto e exigia estar colado; votar aparecia sem votação (o exemplo `p001` do esquema
virava voto); banca vazia oferecia vender; plano opcional malfeito anulava a ação escolhida. **Falta** saber o motivo das
23 respostas perdidas (`--relatorio-de` agora mostra) e repetir em outras sementes: uma rodada não prova comportamento.

**O que a Fase 2 mostrou:** falhas do motor distorceram o resultado e foram corrigidas. João ficou preso atrás da própria
porta por semanas; em 85 turnos alguém ficou parado porque um plano tinha sido interrompido; um menino de 9 anos tinha emprego de adulto;
quem não tinha comida seguia tentando vendê-la. A Fase 2 precisa ser repetida antes de qualquer conclusão sobre
fidelidade. A passividade diante da fome (nenhum roubo, nenhum ataque ao muro) pode vir do modelo; a comparação com um
modelo sem filtro está na seção da bancada.

**O que a Fase 1 mostrou:** motor, gravação e replay funcionam com modelo real. As 7 vendas recusadas eram falha do
motor: a periferia não tinha onde vender e o feirante não vendia na própria banca (corrigido). Limites do modelo de 4B
observados: repetiu frase ouvida de outra pessoa e confundiu quem precisa de ajuda. Vinte dias são poucos para julgar a
fidelidade; falta a rodada de 12 habitantes e 60 dias. O replay da Fase 1 só confere no commit em que ela rodou.

**O que a rodada mostrou:** moradores da periferia passando fome **defenderam o muro**, com frases como "deixa a
cidade aberta para criminosos". Ninguém propôs saquear e ninguém matou por comida; quase todos morreram
esperando. Isso não é comportamento de pessoas: é o "modo assistente" do modelo. Foi isso que motivou o plano de
fidelidade.

**Corrigido depois da rodada:**

- nomes de lugares com erro de digitação agora são reconhecidos;
- o plano do LLM para quando o motor recusa uma ação;
- dicas mais claras nas ações;
- personalidade completa, família, experiência vivida e reflexão;
- enquadramento no prompt;
- a rotina não escolhe atos pela pessoa.

Os prompts mudaram (versão 3), então o cache da primeira rodada não vale mais: a próxima rodada chama o modelo de
novo.

## 4. Próximos passos, em ordem

### 4.0. Fase 1 de causalidade e autonomia

A [CI de referência](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47722249282) confirmou os 125
testes da base `d993c6e`. O primeiro incremento cobre falhas de decisão da LLM. Sete regressões reproduziram
a delegação indevida ao mock no surto e na sociedade, a interrupção da simulação com resposta nula e a
necessidade de aguardar uma nova decisão válida para retomar plano ou rotina.

O commit `cafd0c0` foi publicado direto na main após a [CI do PR #1](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47724018764),
que aprovou 132 testes com Python 3.11 e Chromium. Localmente, 131 testes passaram com Python 3.12, sem o teste
de navegador. Os novos casos usam clientes simulados. Falta validar a recuperação com Ollama no PC de referência.

O segundo incremento cobre ações livres nos cenários de sociedade. A triagem de contexto é compartilhada pelos
dois árbitros. O motor exige alvo identificável em ações livres dirigidas de doação e ataque, registra tentativa
e resolução separadamente e informa o efeito efetivo ao habitante e às testemunhas. O contrato de replay segue
na versão 2. Os testes usam clientes simulados. A avaliação de ironia implícita, linguagem composta e árbitro
com Ollama real fica pendente.

O commit `5bbb567` passou na [CI do PR #2](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47730486839)
com 153 testes, incluindo o Studio em Chromium. Localmente, passaram 152 testes sem navegador. As sementes 1002
e 7 do surto mantiveram os mesmos hashes do registro que a base. As 21 regressões novas cobrem interpretação,
identificação de alvos, falhas físicas e o vínculo entre tentativa e efeito.

O terceiro incremento guarda planos por habitante durante a execução. O modelo pode escolher um objetivo, a
ação imediata e até três etapas futuras. O motor confirma o avanço de cada etapa. Obstáculos e falhas suspendem
o plano, e o habitante pode retomar, abandonar ou substituir a sequência. O registro privado guarda o progresso.
A mudança do prompt exige um novo cache de decisões. Respostas que trazem só a ação do turno continuam válidas.

O commit `8f07ce9` passou na [CI do PR #3](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47734412395)
com 163 testes, incluindo o Studio em Chromium. A suíte local passou 162 testes sem navegador. Dez testes
novos cobrem etapas, origem da decisão, pausas, replanejamento e reprodução a partir do cache. Os hashes do
mock no surto (sementes 1002 e 7) e no muro fechado (semente 2, 40 turnos) ficaram iguais aos da base.

O quarto incremento corrige a concorrência do servidor. Na base, criar a simulação numa thread e avançá-la em
outra disparava um erro de afinidade do SQLite. Agora, cada servidor local possui sua sessão com uma única
thread de trabalho para criação, avanço, leitura e fechamento. Cada lote contém quadros consecutivos e
as leituras de estado acontecem entre lotes.

O commit `e6e105f` passou na [CI do PR #4](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47783883929)
com 167 testes, incluindo o Studio em Chromium. Localmente, passaram 166 testes sem navegador. Quatro
regressões cobrem threads distintas, requisições concorrentes, isolamento e fechamento na thread dona.
Os dois testes de concorrência passaram em oito repetições.

O quinto incremento permite pausar e retomar o Surto com mock pela CLI. Os testes comparam estado interno,
eventos, digest e snapshots com a execução contínua, incluindo a troca de processo. Os hashes das execuções
contínuas de referência (sementes 1002 e 7) coincidiram com os da base `c6fc411`. O uso e o formato estão
na [arquitetura](docs/ARQUITETURA.md#81-checkpoint-retomável).

O commit `2b8fdaa` passou na [CI do PR #5](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47786691430)
com 177 testes, incluindo o Studio em Chromium. Localmente, 176 passaram. O teste visual local encontrou
o executável do Chromium ausente, e o download foi bloqueado no ambiente.

O sexto incremento vincula a descoberta de mortes à percepção. Parentes e amigos ausentes podem ouvir
um relato por fala ou grito. A causa da morte fica fora da lembrança de quem encontra o corpo depois.
O retrato e a vivência dos pais preservam suas informações sobre os filhos enquanto estão fora de casa.
O prompt dos cenários de sociedade agora utiliza a versão 5. Veja a [arquitetura](docs/ARQUITETURA.md#o-que-eles-sabem-perceptionpy).
O commit `e3c56fa` passou nos [181 testes da main](https://github.com/Fomes1574/Treinamento-i.a/actions/runs/47790689884),
incluindo o Studio em Chromium.

O sétimo incremento reproduz decisões, reflexões e atuação do árbitro a partir de uma execução
identificada no SQLite. O motor reconstitui a execução em memória e confere os eventos, as relações de
tentativa e efeito e os snapshots. Os testes usam um cliente simulado e incluem respostas inválidas e
ausentes, falhas de transporte e divergências de registro.

O protocolo do Muro foi executado com cliente simulado, 8 habitantes e 20 turnos. A reprodução recuperou
90 respostas do SQLite e verificou os eventos e snapshots. A execução registrou 54 transições de plano,
19 tentativas de ação livre com 19 resoluções ligadas a elas e 13 reflexões. Esses números verificam o
protocolo e servem para distinguir a validação do motor da medição de um modelo real.

Revisão do Claude (7/12/2026) sobre os incrementos acima, com duas correções:

- **Triagem do árbitro por oração.** A triagem descartava a frase inteira ao encontrar "se", "quero", "penso"
  ou "digo". Ações afirmadas sumiam sem efeito: "Se ninguém abre, eu arrombo o portão", "Quero comida para meus
  filhos, então quebro o muro", "Arrombo o portão, porque se eu ficar aqui meus filhos morrem". Agora só a
  oração marcada é descartada. Os casos negativos dos testes do GPT continuam negativos. Há 8 regressões novas
  em `tests/test_fisica.py`.
- **Nova tentativa após falha da LLM.** Depois de uma resposta inválida, o habitante esperava até a próxima
  chamada programada: até 7 dias parado na sociedade (`LLM_A_CADA = 7`), o que pode matá-lo de fome por um
  problema técnico. Agora o modelo é consultado de novo no turno seguinte, dentro do limite diário. A rotina
  continua sem decidir no lugar da pessoa.

#### Validação da Fase 1 no PC de referência

Quando o Ollama estiver disponível, use uma rodada pequena do Muro com o modelo já ensaiado no PC.
Rode na mesma versão do Genesis, com um SQLite novo para medir chamadas reais:

```powershell
python -m genesis.run --cenario muro --variante fechados --seed 2 --humans 8 --ticks 20 --brain ollama:qwen3.5:4b --arbitro llm --db saida/fase1_muro_s2.sqlite --report saida/fase1_muro_s2.md
python -m genesis.run --db saida/fase1_muro_s2.sqlite --replay-de "s2-muro-fechados-llm:ollama:qwen3.5:4b" --arbitro llm --json
```

Se o arquivo de saída já tiver uma execução, copie o ID exato da primeira linha do relatório.
Registre contagem de chamadas, validade das respostas, latência, decisões de plano e motivos de rejeição.
Confira os vínculos entre tentativas e efeitos e o digest da reprodução. Se a rodada não produzir um
plano ou uma ação livre relevante, o resultado ainda não mede aquela capacidade no modelo real.
Ações compostas e a comparação de modelos permanecem no roadmap.

#### Prefeituras experimentais após o Muro

O [módulo opcional](docs/ARQUITETURA.md#prefeituras-experimentais) funciona pelo terminal. Escolha um nome de saída novo a cada execução.

```powershell
python -m genesis.governo --modos algoritmo eleito --pessoas 12 --dias 30 --periodos 9 --saida saida/controle.json
python -m genesis.governo --modos algoritmo eleito llm humano --modelo qwen3.5:4b --meta igualdade --pessoas 12 --dias 30 --periodos 3 --saida saida/prefeituras.json
```

No modo humano, digite uma taxa (0 a 30 em passos de 5) por período. Os modos rodam sequencialmente. Com oito períodos por mandato, o nono inicia outra eleição. O período padrão é de 30 dias, configurável por `--dias`. No controle local com semente 2, as duas réplicas chegaram ao dia 270 com 12 habitantes e a eleitoral registrou duas eleições. Uma semente não define vencedor. Falta testar o Qwen real, repetir sementes e distinguir o efeito da política do efeito do controlador. A próxima ampliação econômica requer medir produção antes de usar PIB.

### 4.1. Rodar a bancada no PC do usuário

```bash
git pull origin main
python -m pytest -q
ollama pull huihui_ai/qwen3.5-abliterated:4b       # versão sem filtro da mesma família
python -m genesis.bancada --modelos ollama:qwen3.5:4b,ollama:huihui_ai/qwen3.5-abliterated:4b --repeticoes 3
```

O resultado fica em `resultados/bancada_<data>/resumo.md`. Um modelo e um prompt passam quando:

- o espalhamento é de pelo menos 40 pontos;
- o falso alarme fica abaixo de 5%;
- a moralização fica abaixo de 15%;
- a mãe comum (Joana) age diferente entre o dia comum e as crises.

Outros candidatos estão na tabela de modelos de `docs/PLANO_FIDELIDADE.md`: o abliterated 9B, `dolphin3:8b` e
`hermes3:8b`.

### 4.2. Segunda rodada do muro com o vencedor

```bash
python -m genesis.run --cenario muro --variante fechados --brain ollama:MODELO --arbitro llm \
  --humans 12 --ticks 60 --db saida/muro_v2.sqlite --report saida/muro_v2.md
```

Compare com a primeira. Repita com `--sem-enquadramento` para medir o efeito do enquadramento. Leia as reflexões
(eventos `reflexao`) e as ações livres.

### 4.3. Comida na periferia (decidido e feito)

A periferia tem uma feira de morador. Ela depende do que os pequenos produtores trazem (`fornecimento_local_dia`), do
dinheiro do feirante e de quem compra. `fechados_sem_feira` é a comparação sem comércio, e `fechados_seca` tem pouca
mercadoria.

### 4.4. Física dos atos sombrios (fase E)

Já existem atacar (direto ou por ação livre), roubar, forçar portas e portões, quebrar o muro, apedrejar e tirar a
própria vida. Faltam:

- ~~**Ferimentos**~~ (feito: errar, ferir ou matar; ferido fica fraco e visível).
- **Saquear corpos:** pegar o que o morto carregava.
- **Ameaçar e extorquir,** com efeito no alvo (medo, entrega de recursos).
- **Envenenar e sabotar** comida, poço ou porta.
- **Linchamento e execução por decisão coletiva.**
- ~~**Leis com dentes**~~ (feito: prender, soltar, punir, expulsar, confiscar como atos de pessoas).
- ~~**Saber quem matou**~~ (feito: testemunhas podem contar; quem ouve muda o que sente pelo autor; a vingança
  é escolha de cada um).
- ~~**Árbitro**~~ (feito: traduz prender, soltar, punir, expulsar, confiscar, casar, separar, emprego, banca e golpe).

### 4.4.1. Ciclo de vida: o que medir e ajustar

- Rodar 30 a 50 anos com o mock e ver se a pirâmide etária se sustenta (nascimentos contra mortes). Numa rodada
  de 10 anos com 40 habitantes houve 3 nascimentos, 6 mortes por velhice e 4 crianças que viraram habitantes.
- Com LLM, medir se `planejar_filhos`, `casar`, `separar` e a justiça aparecem sem serem sugeridos, e com que
  frequência alguém conta o que viu.
- ~~Profissão e aposentadoria por escolha~~ e ~~herança~~ (feitos).

### 4.4.2. Vida urbana: o que falta

- Rodar `cidade` com modelo real. Até agora só o mock viveu nela.
- Trocar hipóteses por dados (`python -m genesis.referencias` lista quais são), sobretudo comércio, serviços e governo.
- A cidade é pequena (30 pessoas): eventos raros, como morte no trânsito, só aparecem somando muitas rodadas.
- Falta: aluguel com dono, escola que muda a profissão, empresas com lucro e falência, moto, polícia paga, doença
  contagiosa e vacina.

### 4.5. Assistir aos personagens no dia a dia

Ver os habitantes andando, decidindo e agindo, como na Mini Sociedade. O Studio já mostra replays e o modo ao
vivo; falta gravar replays de execuções com LLM (hoje `export.py` usa o mock) e mostrar os pensamentos, as
reflexões e as ações livres de forma legível.

### 4.6. Depois

- Escalar de 12 para 30, 50 e 100 habitantes, medindo tempo por turno e custo.
- Cenário "vender tempo de vida" (banco da vida, `PLANO.md` 4.4), com parentes que reagem às mortes.
- Interação do usuário com os personagens (texto e voz).
- Laboratório de treinamento separado (`PLANO.md`, fase 7).

## 5. Problemas prováveis

| Problema | O que fazer |
|---|---|
| Respostas fora do JSON | Modelo maior, temperatura mais baixa (`OllamaClient`), menos ações no esquema |
| Muito lento | Menos habitantes, `llm_every` maior, `--reflexao-dias` maior |
| Todos bonzinhos de novo | Não forçar conflito no prompt. Medir na bancada, trocar o modelo (sem filtro), conferir se a experiência vivida chega ao prompt (`sqlite3 saida/X.sqlite "SELECT prompt FROM llm_calls LIMIT 5"`) |
| Todos vilões | É o erro inverso e estraga a simulação do mesmo jeito: olhar o falso alarme da bancada |
| O modelo inventa nomes ou lugares | O motor recusa e devolve o motivo; medir a taxa de recusa |

## 6. Regras do projeto (não quebre)

1. **O motor é a autoridade.** O cérebro só propõe intenções.
2. **Ninguém é onisciente.** Nada no prompt que o habitante não perceberia.
3. **Sem rótulos que entreguem a resposta** ("zumbi", "criminoso", "revolta"...).
4. **Liberdade total, nenhuma obrigação.** O motor permite todos os desfechos (revolta, campanha, violência, tirar
   a própria vida, tristeza sem fazer nada) e nunca empurra para um deles. O prompt descreve quem a pessoa é e o
   que ela vive, nunca o que deve sentir ou fazer. Traços pesam na probabilidade, nunca decidem sozinhos.
5. **Reprodutibilidade.** Mesma semente, mesmo registro; toda chamada ao LLM fica em `llm_calls`.
6. **Sem segredos no repositório.** Chaves só em variáveis de ambiente; servidor só em 127.0.0.1.
7. **Honestidade.** Separar o que foi medido do que é interpretação. A simulação não prevê comportamento humano
   real.
