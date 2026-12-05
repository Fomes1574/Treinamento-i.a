# Guia de colaboração: como trabalhar no Projeto Genesis

> Para o ChatGPT, outro Claude ou qualquer pessoa que for mexer neste repositório.
> Leia isto inteiro antes do primeiro commit. Atualizado em 5 de dezembro de 2026.

## 1. Regra número 1: tudo fica na `main`

- **Trabalhe sempre na branch `main`.** Não crie branches paralelas de longa duração. Elas já causaram divergência
  entre o motor e a interface, e a unificação deu trabalho.
- Antes de começar: `git checkout main && git pull origin main`.
- Faça commits pequenos e frequentes e envie com `git push origin main`.
- Se o push for recusado porque a `main` andou, rode `git pull --no-rebase origin main`, resolva os conflitos, rode
  os testes e envie de novo. **Nunca** use `git push --force` na `main`.
- Se precisar de um experimento descartável, use uma branch local curta e faça o merge na `main` no mesmo dia.
  Não deixe trabalho importante fora da `main`.
- A branch antiga `ccr-79d9a420-n1tpqo` foi integrada e é só histórico. Não desenvolva nela.

## 2. Antes de cada commit

```bash
pip install pydantic pytest          # uma vez
python -m pytest -q                  # tem que passar tudo (hoje: 49 testes)
node tests/visual/teste_visual.js    # se mexeu em studio/ (precisa de Node + Playwright)
```

Os testes de estresse levam cerca de 1 minuto. O teste visual roda sozinho dentro do `pytest` quando há Node e
Playwright; sem eles, é pulado.

Mensagem de commit em português, no formato `tipo(área): o que mudou`. Exemplos:

- `fix(motor): portas arrombadas não aceitam barricada`
- `feat(studio): filtro de eventos por prédio`
- `docs: resultado do teste com qwen3.5:4b`

## 3. Mapa do repositório

| Caminho | O que é | Quem manda |
|---|---|---|
| `PLANO.md` | Visão do projeto | Usuário |
| `PROXIMO_PASSO.md` | Próxima tarefa concreta (teste com LLM local) | Atualize ao concluir |
| `docs/` | Hardware, este guia | — |
| `reports/`, `research_notes/` | Pesquisas, sempre em Markdown | — |
| `genesis_zumbi/` | **Motor** em Python: a autoridade sobre os fatos | Testes em `tests/` |
| `genesis_zumbi/export.py` | Contrato motor → interface `genesis-replay` v1 | Mudou? Suba a versão |
| `genesis_zumbi/serve.py` | Servidor local (somente 127.0.0.1) que liga o Studio ao motor | — |
| `studio/index.html` | Studio: páginas, navegação, configuração | — |
| `studio/observatorio.js` | Observatório, Agentes e Resultados reais (lê o contrato) | — |
| `studio/blender/cidade_motor.py` | Gera a arte da cidade **a partir do mapa do motor** | — |
| `studio/assets/` | Renders (webp) e calibração (`cidade_motor.json/.js`) | Gerados |
| `studio/data/` | Replays reais embutidos (gerados por `export.py`) | Gerados |
| `resultados/` | Relatórios `.md` de execuções (os `.sqlite` ficam fora do git) | Gerados |
| `tests/` | Invariantes, correções, contrato/servidor, estresse, visual | — |

## 4. Como rodar

```bash
# Motor pela linha de comando
python -m genesis_zumbi.run --seed 1002 --report saida/exemplo.md
python -m genesis_zumbi.experimento --seeds 10 --out resultados/experimento_mock_10sementes.md

# Studio sem servidor: abra studio/index.html (mostra replays gravados)
# Studio ligado ao motor (simulações novas, ao vivo):
python -m genesis_zumbi.serve          # abre http://127.0.0.1:8765/

# Regenerar replays embutidos depois de mudar o motor
python -m genesis_zumbi.export --seed 1002 --condition zombie_visible      --out studio/data/demo_zumbi_visivel.js
python -m genesis_zumbi.export --seed 1002 --condition control_no_symptoms --out studio/data/demo_controle.js

# Regenerar a arte (Blender 4.2+ instalado, ou o módulo bpy)
blender --background --python studio/blender/cidade_motor.py
# Variáveis opcionais: GENESIS_RES=1920x1200, GENESIS_SAMPLES=40
```

## 5. Regras que não se quebram

1. **O motor é a autoridade.** Brains (mock ou LLM) só devolvem uma `Intent`. Quem decide se ela acontece é
   `Simulation.apply()`.
2. **Ninguém é onisciente.** Um habitante só recebe o que percebeu (`perception.py`). O modo observador do Studio
   vê tudo, mas isso nunca vai para um prompt.
3. **O motor não escreve "zumbi".** Se um agente usar a palavra por conta própria, isso é um dado medido
   (`t_first_label`).
4. **A interface não inventa.** Tudo o que o Studio mostra vem do contrato `genesis-replay`. Dados de exemplo
   precisam estar rotulados como exemplo.
5. **Mudou o mapa do motor (`world.py`)?** Rode `studio/blender/cidade_motor.py` de novo. Ele lê o mapa do motor e
   recalibra a projeção. Não edite `cidade_motor.json` à mão.
6. **Mudou o formato de `export.py`?** Suba `CONTRACT_VERSION`, ajuste `observatorio.js` e
   `tests/test_contrato_servidor.py`.
7. **Determinismo.** Mesma semente gera o mesmo registro (`log.digest()`). Otimizações não podem mudar resultados
   sem avisar. Se mudarem, regenere `resultados/` e explique no commit.
8. **Sem segredos.** Chaves só em variáveis de ambiente. O servidor só escuta em `127.0.0.1`.
9. **Honestidade.** Separe o que foi medido do que é interpretação. Uma semente é um caso, não uma conclusão.

## 6. Contrato `genesis-replay` v1 (resumo)

```text
{contrato, versao, meta{run_id, semente, condicao, cerebro, hora_inicial, minutos_por_turno, turnos, cenario},
 mapa{largura, altura, predios[{id, nome, tipo, x0, y0, w, h, porta[x,y]}]},
 pessoas[{id, nome, idade, profissao, casa, trabalho, tracos{...}, aparencia, forasteiro}],
 frames[{t, relogio, p[[x, y, status, ferido, perigo, acao, pensamento, ok, resultado]...],
         portas[[trancada, barricadas, arrombada]...], censo{...}}],
 eventos[{seq, t, tipo, ator, texto, testemunhas}], leis[...], marcos{...}, resumo{...}, lembrancas{pid:[...]}}
status: 0 humano · 1 infectado · 2 atacante · 3 morto · 4 destruído
```

Calibração da arte: `pixel = origem + x·ex + y·ey + z·ez`, com x e y em células do motor (centro da célula = +0,5)
e z em metros. Os valores estão em `studio/assets/cidade_motor.json`.

## 7. Divisão de trabalho sugerida

- **Precisa do PC do usuário (RTX 5060):** teste com LLM local (Ollama + qwen3.5:4b) descrito em
  `PROXIMO_PASSO.md`. O resultado vai para `resultados/` na `main`.
- **Pode ser feito em qualquer lugar:** motor, testes, Studio, arte e documentação.
- Ao terminar uma etapa, atualize `PROXIMO_PASSO.md` com o que mudou e com o próximo passo.
