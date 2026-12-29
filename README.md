# Treinamento I.A. — Projeto Genesis

Laboratório de universos simulados com agentes de IA autônomos. **Todo o trabalho fica na branch `main`.**

- **[Central de documentação e pesquisas](docs/README.md)**: índice único de arquitetura, informativos, pesquisas e roadmap.
- [`PLANO.md`](PLANO.md): visão e plano do projeto.
- [`PROXIMO_PASSO.md`](PROXIMO_PASSO.md): **estado atual**: o que está pronto, o que já rodou com IA de verdade e o que falta.
- [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md): como o sistema funciona, módulo por módulo.
- [`docs/PLANO_FIDELIDADE.md`](docs/PLANO_FIDELIDADE.md): prioridade atual. Cada habitante age como a pessoa que é, sem obrigação nenhuma; inclui a pesquisa de modelos sem filtro.
- [`docs/GUIA_COLABORACAO_GPT.md`](docs/GUIA_COLABORACAO_GPT.md): **leia antes de mexer**. Explica como trabalhar na `main`, rodar, testar e quais contratos não se quebram.
- [`reports/`](reports/) e [`research_notes/`](research_notes/): pesquisas, com fontes.
- [`genesis/`](genesis/): motor em Python com **cenários plugáveis**: surto zumbi, escassez de comida em 10 anos, meteoro sem saída, inflação de 20% ao ano, muro entre periferia e centro, e qualquer cenário novo em JSON. Habitantes com personalidade, passado, família e filhos, memória e reflexão. Registro de quem fez cada lei.
- [`docs/CENARIOS.md`](docs/CENARIOS.md): catálogo, como criar cenários (JSON ou Python) e como rodar lotes de simulações.
- [`cenarios/`](cenarios/): cenários do usuário em JSON (`agua`, `sem_internet`, `ditadura`, `sem_velhice`, `so_trabalho`, `seca`, `colapso_bancario`).
- [`studio/`](studio/README.md): Genesis Studio. Interface com a cidade renderizada no Blender a partir do mapa do motor, Observatório com replays reais e modo ao vivo.
- [`resultados/`](resultados/): saídas de experimentos (10 sementes × 2 condições) e uma execução de exemplo.
- [`tests/`](tests/): cobrem invariantes, todos os cenários (determinismo, conservação da comida, portões, meteoro, JSON), física do muro, árbitro e livre-arbítrio, personalidade, família, luto e liberdade de escolha, bancada, contrato, servidor, estresse até 300 habitantes e interface (Playwright).

## Começo rápido

```bash
pip install pydantic pytest
python -m pytest -q
python -m genesis.serve      # abra http://127.0.0.1:8765/
python -m genesis.run --listar                                   # cenários disponíveis
python -m genesis.run --cenario meteoro --variante sem_aviso      # uma execução
python -m genesis.lote --cenarios escassez,muro --sementes 10    # muitas execuções
python -m genesis.comparar --cenario agua                        # cidades gêmeas: 10 com e 10 sem a mudança
python -m genesis.run --db saida/X.sqlite --relatorio-de ID       # refaz o relatório de uma execução gravada
python -m genesis.referencias                                    # de onde vem cada número
python -m genesis.run --cenario muro --variante fechados --brain ollama:qwen3.5:4b --humans 12 --ticks 60   # com IA local
python -m genesis.bancada --modelos ollama:qwen3.5:4b --repeticoes 3                                       # fidelidade
```

Sem servidor, basta abrir `studio/index.html`: o Observatório reproduz as execuções gravadas.
