# Próximo passo do Projeto Genesis: rodar o experimento do zumbi com IA de linguagem de verdade

> Documento de passagem de bastão, escrito para ser lido por outra IA (ChatGPT, Claude, etc.) ou por uma pessoa
> que vai continuar o trabalho. Data: 6 de dezembro de 2026. Branch: **`main`** (sempre; veja [`docs/GUIA_COLABORACAO_GPT.md`](docs/GUIA_COLABORACAO_GPT.md)).

## 1. Contexto em 30 segundos

- O objetivo do projeto está em [`PLANO.md`](PLANO.md): criar universos simulados em que habitantes de IA decidem
  sozinhos e criam histórias que ninguém escreveu, como leis, abrigos e reações a um zumbi.
- A pesquisa está em [`reports/Simulações de sociedades com IA verificadas.md`](reports/Simulações%20de%20sociedades%20com%20IA%20verificadas.md).
  As anotações com fontes estão em [`research_notes/`](research_notes/).
- A prova de conceito está em [`genesis/`](genesis/README.md): 30 habitantes, 12 prédios e 1 forasteiro que morde.
  - O motor em Python decide os fatos: mordida, incubação, portas, visão e audição.
  - Os habitantes recebem só o que percebem e devolvem uma intenção em JSON, que o motor valida.
  - Tudo fica num registro SQLite que só aceita inclusões, e é desse registro que se sabe quem propôs cada lei e quem votou.

## 2. Onde paramos

| Item | Situação |
|---|---|
| Motor, percepção sem vazamento, registro de eventos, métricas e relatório | Pronto |
| Cérebro por regras (`mock`) e experimento com 10 sementes × 2 condições | Pronto. Resultado em [`resultados/experimento_mock_10sementes.md`](resultados/experimento_mock_10sementes.md) |
| 119 testes (`python -m pytest -q`): invariantes, cenários, correções, contrato/servidor, estresse até 300 habitantes e visual | Passando |
| Studio: Observatório real sobre a arte do Blender, fichas, leis, resultados e modo ao vivo (`python -m genesis.serve`) | Pronto |
| Correções do motor apontadas na pesquisa de IA local (run_id, cache, saliência, movimentos) | Prontas |
| **Cenários plugáveis** (`genesis/cenarios/`): surto, sociedade, escassez, meteoro, inflação, muro, mais cenários em JSON (`cenarios/`). Executor em lote (`genesis.lote`). Studio escolhe cenário, variante e parâmetros | Pronto. Veja [`docs/CENARIOS.md`](docs/CENARIOS.md) |
| **Física genérica** (`genesis/cenarios/fisica.py`): muro com resistência, altura e buracos; arremessar por cima; chão; esconderijos; vigias. **Árbitro** (`genesis/arbitro.py`): ação livre em texto vira peça física (regras ou LLM). **Livre-arbítrio do mock** (`genesis/brains/livre_arbitrio.py`): traços + situação + emoções com contágio + sorteio com semente | Pronto. Veja "Física genérica" e "Livre-arbítrio" em `docs/CENARIOS.md` |
| Cérebro com IA de linguagem (`brains/llm.py`: Ollama, servidor compatível com OpenAI, Claude, replay) | Código pronto, **testado só com um cliente falso**. Nunca rodou com um modelo real. |

**Limitação principal hoje:** com o cérebro `mock`, as leis saem de uma lista fixa de modelos de frase. Para que os
habitantes escrevam leis, avisos e falas próprios, é preciso o cérebro com LLM. Esse é o próximo passo.

> **Prioridade atual (6/12/2026): fidelidade à personalidade.** A primeira execução real mostrou a IA
> defendendo a ordem mesmo passando fome. Antes de novas rodadas da sociedade, siga
> [`docs/PLANO_FIDELIDADE.md`](docs/PLANO_FIDELIDADE.md) e comece pela bancada (`python -m genesis.bancada`).

## 3. O próximo passo

### Passo 3.1: preparar o ambiente (no computador do usuário)

```bash
git clone <repositório> && cd Treinamento-i.a && git checkout main && git pull
pip install pydantic pytest
python -m pytest -q                      # deve mostrar 103 passed (o visual é pulado sem Node)
```

Opção A (grátis e local): instalar o Ollama (https://ollama.com) e baixar um modelo pequeno.

```bash
ollama pull qwen3.5:4b     # primeira opção para a RTX 5060 8 GB; depois qwen3:8b para comparar
```

Opção B (nuvem): `pip install anthropic` e definir `ANTHROPIC_API_KEY` **só como variável de ambiente**.
Nunca coloque a chave no repositório nem no chat.

### Passo 3.2: primeira execução curta (smoke test)

```bash
python -m genesis.run --brain ollama:qwen3.5:4b --humans 8 --ticks 36 \
  --db saida/teste_llm.sqlite --report saida/teste_llm.md
# cenário de sociedade com LLM e árbitro LLM (ação livre vira física):
python -m genesis.run --cenario muro --variante fechados --brain ollama:qwen3.5:4b --arbitro llm \
  --humans 12 --ticks 120 --db saida/muro_llm.sqlite --report saida/muro_llm.md
```

O que verificar:

1. A execução termina sem erro e `saida/teste_llm.md` mostra os marcos e as falas.
2. Taxa de JSON válido:
   ```bash
   sqlite3 saida/teste_llm.sqlite "SELECT parsed_ok, COUNT(*) FROM llm_calls GROUP BY parsed_ok"
   ```
   **A meta é 95% ou mais de `parsed_ok=1`.** Se ficar abaixo, veja a seção 5.
3. Tempo por chamada:
   ```bash
   sqlite3 saida/teste_llm.sqlite "SELECT AVG(latency_ms) FROM llm_calls"
   ```
   Use esse número para estimar quanto vai durar a execução completa.
4. Leia 10 prompts e respostas e confirme que o prompt **não contém** a palavra "zumbi", ids internos nem nada que
   o habitante não poderia saber:
   ```bash
   sqlite3 saida/teste_llm.sqlite "SELECT prompt, response FROM llm_calls LIMIT 10"
   ```

### Passo 3.3: execução completa nas duas condições

```bash
for c in zombie_visible control_no_symptoms; do
  python -m genesis.run --brain ollama:qwen3.5:4b --humans 12 --ticks 144 --seed 1000 \
    --condition $c --db saida/llm_s1000_$c.sqlite --report resultados/llm_s1000_$c.md
done
```

São 12 habitantes por 1 dia simulado. Depois, se o tempo permitir, rode o protocolo completo com 10 sementes:

```bash
python -m genesis.experimento --brain ollama:qwen3.5:4b --seeds 10 --humans 12 --ticks 144 \
  --dbdir saida/llm --out resultados/experimento_llm_10sementes.md
```

### Passo 3.4: analisar e registrar no GitHub

Compare com o resultado do `mock` e responda por escrito em `resultados/analise_llm.md`:

- Quanto tempo até perceber, acreditar, avisar e se proteger, com LLM e com `mock`, nas duas condições?
- Algum habitante usou espontaneamente a palavra "zumbi" (`t_first_label`)? Em qual condição? Isso indica que o
  modelo reconhece o clichê do cinema, um viés conhecido que deve ser relatado e não escondido.
- Que leis os habitantes escreveram? Liste o texto, o autor, o prédio, o procedimento e os votos. A seção
  "Leis criadas pelos habitantes" do relatório já traz isso.
- Os agentes concordam demais? Calcule a porcentagem de votos "sim" e de propostas aprovadas. A pesquisa mostra
  que LLMs tendem a cooperar e concordar em excesso.
- Houve ações rejeitadas pelo motor? Quais? Isso mostra onde o modelo tentou "inventar" o mundo.

Faça commit dos arquivos `.md` de resultados. Os `.sqlite` ficam fora (estão no `.gitignore`).

### Passo 3.5: assistir no Studio

```bash
python -m genesis.serve      # http://127.0.0.1:8765/ → Observatório → Motor local → cérebro "Ollama"
```

Para gravar uma execução com LLM como replay embutido, adapte `genesis/export.py` para usar o
`LLMBrain` (hoje ele usa o mock) ou rode pelo servidor e salve a resposta.

## 4. Critérios de pronto

- [ ] Os 103 testes continuam passando.
- [ ] Pelo menos 1 execução completa com LLM real nas duas condições, com relatório em `resultados/`.
- [ ] JSON válido em 95% ou mais das chamadas.
- [ ] Nenhum vazamento de "zumbi" ou de estado oculto nos prompts, conferido em amostra.
- [ ] `resultados/analise_llm.md` com as respostas da seção 3.4 e as limitações.

## 5. Problemas prováveis e o que fazer

| Problema | Solução |
|---|---|
| Muitas respostas fora do JSON | Usar um modelo maior, baixar `temperature` em `OllamaClient` (`brains/llm.py`) ou simplificar o esquema. Um estudo de 2026 indica que esquema rígido pode piorar a qualidade das decisões em modelos abaixo de 3B. |
| Muito lento | Menos habitantes (`--humans 8`), menos turnos ou `llm_every` maior em `config.py`. O LLM só é chamado quando algo saliente acontece ou a cada N turnos. |
| Todos concordam e ninguém discorda | Não "consertar" forçando conflito. Registrar como resultado, testar outro modelo (condição D) e variar a forma de descrever as personas. Persona em lista contra persona em prosa já mudou a cooperação em até 76 pontos percentuais num estudo de 2026. |
| O modelo inventa nomes ou lugares | O motor rejeita a ação e devolve o motivo na próxima percepção. Medir a taxa de rejeição; não é bug. |

## 6. Regras do projeto (não quebre)

1. **O motor é a autoridade.** O LLM só propõe intenções e nunca altera o estado diretamente.
2. **Ninguém é onisciente.** Nada de colocar no prompt informação que o habitante não percebeu.
3. **Não escrever "zumbi"** em nenhum texto gerado pelo motor. Se o agente usar a palavra por conta própria, isso é dado.
4. **Nada de roteiro.** Não force desfechos, conflitos nem leis. Relate também as execuções "chatas".
5. **Reprodutibilidade.** Toda chamada fica em `llm_calls`, e repetir com o mesmo `--db` reaproveita o cache.
6. **Sem segredos no repositório.** Chaves só em variáveis de ambiente.
7. **Honestidade.** Separe o que foi medido do que é interpretação. A simulação não prevê comportamento humano real.

## 7. Depois deste passo (roteiro curto)

1. Comida, sono e família, para criar dilemas reais dentro dos abrigos.
2. ~~Ação livre resolvida por um árbitro~~ (feito: `--arbitro llm`). Próximo: medir com que frequência o LLM
   escolhe ações livres e quantas viram peça física; acrescentar peças novas (túnel, fogo, barricada de rua) se
   os agentes pedirem muito algo que hoje não tem física.
3. Fazer as leis valerem só por meio de agentes que vigiam e punem, nunca por mágica do motor.
4. Visualização 2D (Godot) lendo o registro de eventos para assistir e gravar vídeos.
5. Escalar de 12 para 50 e depois 100+ habitantes, com cognição em camadas.
