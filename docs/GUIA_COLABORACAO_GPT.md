# Guia de colaboração: como trabalhar no Projeto Genesis

> Para o ChatGPT, outro Claude ou qualquer pessoa que for mexer neste repositório.
> Leia isto inteiro antes do primeiro commit. Atualizado em 6 de dezembro de 2026.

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
python -m pytest -q                  # tem que passar tudo (hoje: 125 testes)
node tests/visual/teste_visual.js    # se mexeu em studio/ (precisa de Node + Playwright)
```

Os testes de estresse levam cerca de 1 minuto. O teste visual roda sozinho dentro do `pytest` quando há Node e
Playwright; sem eles, é pulado.

Mensagem de commit em português, no formato `tipo(área): o que mudou`. Exemplos:

- `fix(motor): portas arrombadas não aceitam barricada`
- `feat(studio): filtro de eventos por prédio`
- `docs: resultado do teste com qwen3.5:4b`

## Validação remota (GitHub Actions)

O workflow [Genesis CI](https://github.com/Fomes1574/Treinamento-i.a/actions/workflows/genesis-ci.yml) executa a suíte completa a cada push na main, em pull requests para main e sob disparo manual (Run workflow). Utiliza runner padrão Linux, Python 3.11, Node 22, Playwright/Chromium e as dependências declaradas em pyproject.toml. Não usa Ollama, serviços de IA pagos, segredos, runners próprios ou a GPU do proprietário. As provas de desempenho de LLM local continuam separadas.

Acompanhe o SHA exato testado e os logs em Actions; uma execução verde não valida commits posteriores. Não ignore falhas nem desabilite testes para obter verde. Antes de publicar mudanças no motor, preserve a regra de testar localmente quando possível. Se o ambiente de trabalho não tiver acesso ao checkout ou à execução local, valide em uma branch temporária de revisão com PR para main, mantenha a main intacta até o resultado verde e encerre a branch após integração; não crie linhas paralelas de desenvolvimento. A CI também verifica alterações diretas na main, mas não as bloqueia por si só. Não há proteção de branch configurada por este commit.

## 3. Mapa do repositório

| Caminho | O que é | Quem manda |
|---|---|---|
| `PLANO.md` | Visão do projeto | Usuário |
| `PROXIMO_PASSO.md` | Estado atual, o que já rodou com IA real e próximos passos | Atualize ao concluir |
| `docs/ARQUITETURA.md` | Como o sistema funciona, módulo por módulo | Atualize ao mudar a estrutura |
| `docs/PLANO_FIDELIDADE.md` | Prioridade atual: fidelidade à personalidade, modelos sem filtro | — |
| `docs/` | Também: cenários, hardware, este guia | — |
| `reports/`, `research_notes/` | Pesquisas, sempre em Markdown | — |
| `genesis/` | **Motor** em Python: a autoridade sobre os fatos | Testes em `tests/` |
| `genesis/cenarios/` | Universos plugáveis: `base.py` (ganchos), `surto.py`, `sociedade.py` (escassez, meteoro, inflação, muro) | Leia `docs/CENARIOS.md` |
| `cenarios/` | Cenários do usuário em JSON (sem código) | — |
| `genesis/cenarios/fisica.py`, `genesis/arbitro.py`, `genesis/brains/livre_arbitrio.py` | Física genérica (muro, chão, esconderijos, vigias), árbitro da ação livre e livre-arbítrio do mock | `tests/test_fisica.py` |
| `genesis/psique.py` | Personalidade, passado, família, filhos e retrato do habitante | `tests/test_psique.py` |
| `genesis/brains/llm.py` | Cérebro com LLM: prompts (`PROMPT_VERSION`), enquadramento, reflexão, rotina permitida | Mudou um prompt? Suba a versão |
| `genesis/bancada.py` | Bancada de fidelidade de modelos e prompts | `tests/test_bancada.py` |
| `genesis/lote.py` | Muitas execuções: cenários × variantes × sementes × varreduras | — |
| `genesis/export.py` | Contrato motor → interface `genesis-replay` v2 | Mudou? Suba a versão |
| `genesis/serve.py` | Servidor local (somente 127.0.0.1) que liga o Studio ao motor | — |
| `studio/index.html` | Studio: páginas, navegação, configuração | — |
| `studio/observatorio.js` | Observatório, Agentes e Resultados reais (lê o contrato) | — |
| `studio/blender/cidade_motor.py` | Gera a arte da cidade **a partir do mapa do motor** | — |
| `studio/assets/` | Renders (webp) e calibração (`cidade_motor.json/.js`) | Gerados |
| `studio/data/` | Replays reais embutidos (gerados por `export.py`) | Gerados |
| `resultados/` | Relatórios `.md` de execuções (os `.sqlite` ficam fora do git) | Gerados |
| `tests/` | Invariantes, cenários, física, psique e liberdade, bancada, correções, contrato/servidor, estresse, visual | — |

## 4. Como rodar

```bash
# Motor pela linha de comando
python -m genesis.run --seed 1002 --report saida/exemplo.md
python -m genesis.experimento --seeds 10 --out resultados/experimento_mock_10sementes.md

# Studio sem servidor: abra studio/index.html (mostra replays gravados)
# Studio ligado ao motor (simulações novas, ao vivo):
python -m genesis.serve          # abre http://127.0.0.1:8765/

# Qualquer cenário
python -m genesis.run --listar
python -m genesis.run --cenario muro --variante fechados --param fracao_rica=0.2
python -m genesis.lote --cenarios todos --sementes 5 --ticks 365

# Regenerar replays embutidos e o catálogo depois de mudar o motor
python -m genesis.export --seed 1002 --variante zombie_visible      --out studio/data/demo_zumbi_visivel.js
python -m genesis.export --seed 1002 --variante control_no_symptoms --out studio/data/demo_controle.js
python -m genesis.export --cenario meteoro --variante aviso_curto --seed 1 --passo 1 --out studio/data/demo_meteoro.js
for c in escassez inflacao muro; do python -m genesis.export --cenario $c --seed 1 --ticks 730 --passo 2 --out studio/data/demo_$c.js; done
python -m genesis.cenarios --js studio/data/catalogo.js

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
   (`t_first_label`). Vale para qualquer cenário: o texto dos agentes não traz rótulos que entreguem a resposta.
4. **O zumbi é só um cenário.** Regras de um universo ficam no cenário (`genesis/cenarios/`), nunca espalhadas no
   núcleo. Ao mexer no núcleo, os digests do surto (sementes 1002 e 7) não podem mudar sem justificativa.
5. **A interface não inventa.** Tudo o que o Studio mostra vem do contrato `genesis-replay`. Dados de exemplo
   precisam estar rotulados como exemplo.
6. **Mudou o mapa do motor (`world.py`)?** Rode `studio/blender/cidade_motor.py` de novo. Ele lê o mapa do motor e
   recalibra a projeção. Não edite `cidade_motor.json` à mão.
7. **Mudou o formato de `export.py`?** Suba `CONTRACT_VERSION`, ajuste `observatorio.js` e
   `tests/test_contrato_servidor.py`.
8. **Determinismo.** Mesma semente gera o mesmo registro (`log.digest()`). Otimizações não podem mudar resultados
   sem avisar. Se mudarem, regenere `resultados/` e explique no commit.
9. **Sem segredos.** Chaves só em variáveis de ambiente. O servidor só escuta em `127.0.0.1`.
10. **Honestidade.** Separe o que foi medido do que é interpretação. Uma semente é um caso, não uma conclusão.
11. **Liberdade, nunca obrigação.** O motor permite todos os desfechos e não empurra para nenhum. O prompt
    descreve quem a pessoa é e o que ela vive, nunca o que deve sentir ou fazer (há testes para isso). Traços
    pesam na probabilidade e nunca decidem sozinhos. Com LLM, só o modelo escolhe atos que não são rotina.

## 6. Contrato `genesis-replay` v2 (resumo)

```text
{contrato, versao, meta{run_id, semente, condicao, cerebro, hora_inicial, minutos_por_turno, turnos, cenario},
 mapa{largura, altura, predios[{id, nome, tipo, x0, y0, w, h, porta[x,y]}]},
 pessoas[{id, nome, idade, profissao, casa, trabalho, tracos{...}, aparencia, forasteiro}],
 frames[{t, relogio, p[[x, y, status, ferido, perigo, acao, pensamento, ok, resultado]...],
         portas[[trancada, barricadas, arrombada]...], censo{...}}],
 eventos[{seq, t, tipo, ator, texto, testemunhas}], leis[...], marcos{...}, resumo{...}, lembrancas{pid:[...]}}
status: 0 humano · 1 infectado · 2 atacante · 3 morto · 4 destruído
v2 acrescenta: universo{id, nome, descricao, variante, variante_ajuda, mundo[], acoes[], indicadores_destaque[],
  campos_pessoa[], params{}}, meta.passo (1 quadro a cada N turnos), mapa.muros[[x,y]], mapa.portoes[{id,nome,pos}],
  predios[].distrito, pessoas[].distrito e, por quadro, ind{indicador: valor}, x[[valores de campos_pessoa]...],
  portoes[[trancado, arrombado, resistencia]...]
```

Calibração da arte: `pixel = origem + x·ex + y·ey + z·ez`, com x e y em células do motor (centro da célula = +0,5)
e z em metros. Os valores estão em `studio/assets/cidade_motor.json`.

## 7. Divisão de trabalho sugerida

- **Precisa do PC do usuário (RTX 5060):** bancada de fidelidade e rodadas com LLM local (Ollama), descritas em
  `PROXIMO_PASSO.md`. Os resultados vão para `resultados/` na `main`.
- **Pode ser feito em qualquer lugar:** motor, testes, Studio, arte e documentação.
- Ao terminar uma etapa, atualize `PROXIMO_PASSO.md` com o que mudou e com o próximo passo.
