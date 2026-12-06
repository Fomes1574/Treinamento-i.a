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
| `muro` | Um muro separa a periferia do centro rico, com portões controlados. | `controlados`, `abertos`, `fechados` | 1 dia |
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
- **Muros e portões** (núcleo): só passa quem tem autorização. Um portão pode ser trancado, destrancado, forçado
  e arrombado. Quem atravessa fica registrado.
- **Conservação:** comida nas pessoas + mercados + reserva = inicial + entradas de fora − consumida. Roubo,
  doação e venda só transferem comida. Há teste para isso.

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
- As leis aprovadas não são impostas pelo motor. Existem como texto aceito pelo grupo até alguém agir para
  fazê-las cumprir.
