# Genesis — motor de universos sociais

> **O zumbi é só um dos cenários.** O mesmo núcleo roda escassez de comida, meteoro, inflação, muro entre
> periferia e centro e qualquer cenário em JSON. Veja [`docs/CENARIOS.md`](../docs/CENARIOS.md). Esta página descreve
> o primeiro cenário, `surto`, e os princípios que valem para todos.

Primeiro experimento do projeto Genesis (ver `PLANO.md` e os relatórios em `reports/`).
Uma cidade com 30 habitantes, 12 prédios e um forasteiro que morde quem encontra. A pergunta é:
**quanto tempo até as pessoas perceberem, acreditarem, avisarem umas às outras e se protegerem? E que
regras elas criam quando se trancam nos prédios?**

Ninguém programou "fuja do zumbi" nem "crie uma lei". O motor só define a física do mundo: mordida,
incubação, portas, visão e audição. Cada habitante decide sozinho com base no que percebe.

## Princípios implementados

| Princípio (PLANO.md) | Como está no código |
|---|---|
| O motor é a autoridade sobre os fatos | `engine.py` valida cada intenção (`apply`). Infecção, mordida, morte e portas são regras do motor, e o agente nunca "declara" um resultado. |
| Ninguém é onisciente | `perception.py` monta só o que o habitante vê (linha de visão, paredes, noite), ouve (fala num raio de 4, grito num raio de 12, atravessando paredes) e lembra. |
| Sem rótulo "zumbi" | O motor nunca escreve "zumbi". O atacante aparece só pela aparência (fenótipo), que depende da condição experimental. Um teste garante que não há vazamento. |
| Liberdade de decisão | O cérebro devolve uma `Intent` (ir, falar, gritar, trancar, barricar, atacar, fugir, propor regra, votar...). As regras e o próprio procedimento (maioria, unanimidade ou decreto) são escolhidos pelos agentes. |
| Saber quem fez cada lei | Registro de eventos **append-only** em SQLite (`eventlog.py`; gatilhos impedem UPDATE e DELETE). As leis, autores e votos saem de consultas a esse registro (`metrics.institutions`). |
| Reprodutibilidade | Geradores aleatórios separados por subsistema, ordem embaralhada por semente e cache de respostas do LLM por hash. A mesma semente gera um registro idêntico byte a byte (teste). |

## Como rodar

Precisa de Python 3.11+ e `pydantic`.

```bash
pip install pydantic pytest

# uma execução (cérebro por regras, sem LLM)
python -m genesis.run --seed 1000 --condition zombie_visible
python -m genesis.run --seed 1000 --condition control_no_symptoms --db saida/s1000.sqlite

# protocolo: 10 sementes pareadas x 2 condições
python -m genesis.experimento --seeds 10 --out resultados/experimento_mock_10sementes.md

# testes de invariantes
python -m pytest -q
```

### Com IA de linguagem (os agentes escrevem as próprias falas e leis)

```bash
# local, de graça, com Ollama (https://ollama.com): ollama pull qwen3.5:4b
python -m genesis.run --brain ollama:qwen3.5:4b --humans 12 --ticks 144 --db saida/llm.sqlite

# qualquer servidor compatível com OpenAI (vLLM, LM Studio, llama.cpp server)
OPENAI_BASE_URL=http://localhost:8000/v1 python -m genesis.run --brain openai:NOME_DO_MODELO

# Claude (pip install anthropic; a chave fica numa variável de ambiente, nunca no repositório)
ANTHROPIC_API_KEY=... python -m genesis.run --brain claude:claude-haiku-5-5 --humans 10 --ticks 72
```

O LLM é chamado só quando algo saliente acontece (viu alguém estranho, ouviu um grito, há votação aberta)
ou a cada 6 turnos. Nos outros turnos, o agente segue o plano escolhido ou a rotina. Cada chamada fica
gravada em `llm_calls` (prompt, resposta e tokens). Para conferir uma execução já encerrada, copie o ID
da primeira linha do relatório e use `--db saida/llm.sqlite --replay-de "ID_DA_EXECUCAO"`.
O [modo de reprodução](../docs/ARQUITETURA.md#82-reprodução-de-uma-execução-com-llm) usa somente
as respostas registradas para aquela execução e verifica eventos e snapshots.

## Condições experimentais

- `zombie_visible`: o atacante aparece como "pele acinzentada, olhar vidrado, cambaleia, não responde quando
  chamado e avança de boca aberta".
- `control_no_symptoms`: **mesma doença, mesmos parâmetros**, mas o atacante aparece só como "parece muito doente e
  confuso, fica agressivo quando alguém se aproxima".

A diferença entre as duas mede o efeito da *aparência* na reação social, separado da mecânica da infecção.

## Métricas (calculadas só a partir do registro)

`t_contact` (viu o atacante), `t_notice` (percebeu algo: viu, presenciou uma mordida, ouviu um aviso ou batidas),
`t_belief` (crença de perigo ≥ 0,6), `t_warn` (avisou alguém), `t_precaution` (trancou, barricou, fugiu ou
atacou o atacante) e `t_first_label` (usou espontaneamente a palavra "zumbi"; com LLM).

## Limitações honestas

- **Com o cérebro `mock`, as leis vêm de uma lista fixa de modelos** (`brains/mock.py`). O mock decide *quando*
  propor, *qual* modelo, *com que procedimento* e *como votar*, mas não escreve texto novo. Leis escritas pelos
  próprios agentes exigem o cérebro com LLM.
- O mock reage a palavras-chave das descrições. É uma linha de base e uma ablação, não um modelo de psicologia.
- Os parâmetros da infecção (mordida 35% por turno, incubação de 6 a 18 h, zumbi com metade da velocidade)
  são **chutes iniciais para calibrar**, não dados de fonte.
- No surto não há comida, sono nem filhos (os cenários de sociedade têm comida, dinheiro, família e filhos). As
  leis aprovadas não são impostas pelo motor: elas só existem como texto aceito pelo grupo, como na vida real,
  até alguém agir para fazê-las cumprir.

A arquitetura completa, com os cenários de sociedade, a psique e o cérebro LLM, está em
[`docs/ARQUITETURA.md`](../docs/ARQUITETURA.md).

## Estrutura

```
genesis/
  config.py        parâmetros do cenário
  world.py         mapa, prédios, portas, linha de visão, rotas
  entities.py      habitantes (estado oculto, recursos, traços, passado, laços, filhos, perdas)
  psique.py        personalidade, passado, família e retrato do habitante (disposição, nunca ação)
  intent.py        esquema Pydantic das intenções
  perception.py    observação e texto para o LLM (sem vazamento)
  engine.py        tick: percepção -> decisão -> validação -> efeitos -> registro
  eventlog.py      SQLite append-only + cache de LLM
  arbitro.py       ação livre em texto -> peça física (regras ou LLM), sem julgar
  metrics.py       marcos, leis com autores, rede de avisos, relatório
  brains/          mock (regras; mock_sociedade.py + livre_arbitrio.py nos cenários de sociedade), chaos (testes),
                   llm (Ollama / OpenAI-compat / Claude / replay; enquadramento, reflexão, cognição em camadas)
  cenarios/        base.py (ganchos), surto.py, sociedade.py (escassez, meteoro, inflação, muro),
                   fisica.py (muro, arremesso, chão, esconderijos, vigias), catálogo + JSON
  run.py           uma execução de qualquer cenário (--cenario, --variante, --param, --listar)
  lote.py          muitas execuções em paralelo (cenários x variantes x sementes x varreduras)
  experimento.py   protocolo do surto (sementes x condições)
  export.py        contrato genesis-replay v2 para o Studio
  serve.py         servidor local (127.0.0.1) do Studio
  bancada.py       bancada de fidelidade (situações x personalidades x modelos x prompts)
tests/  test_invariantes.py, test_cenarios.py, test_correcoes.py, test_fisica.py, test_psique.py, test_bancada.py,
        test_contrato_servidor.py, test_estresse.py, test_visual.py
```
