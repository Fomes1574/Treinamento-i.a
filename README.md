# Treinamento I.A. — Projeto Genesis

Laboratório de universos simulados com agentes de IA autônomos. **Todo o trabalho fica na branch `main`.**

- [`PLANO.md`](PLANO.md): visão e plano do projeto.
- [`docs/GUIA_COLABORACAO_GPT.md`](docs/GUIA_COLABORACAO_GPT.md): **leia antes de mexer**. Explica como trabalhar na `main`, rodar, testar e quais contratos não se quebram.
- [`PROXIMO_PASSO.md`](PROXIMO_PASSO.md): próximo passo (rodar o experimento com IA local na RTX 5060).
- [`reports/`](reports/) e [`research_notes/`](research_notes/): pesquisas, com fontes.
- [`genesis/`](genesis/): motor em Python com **cenários plugáveis**: surto zumbi, escassez de comida em 10 anos, meteoro sem saída, inflação de 20% ao ano, muro entre periferia e centro, e qualquer cenário novo em JSON. Registro de quem fez cada lei.
- [`docs/CENARIOS.md`](docs/CENARIOS.md): catálogo, como criar cenários (JSON ou Python) e como rodar lotes de simulações.
- [`cenarios/`](cenarios/): cenários do usuário em JSON (exemplos: `seca`, `colapso_bancario`).
- [`studio/`](studio/README.md): Genesis Studio. Interface com a cidade renderizada no Blender a partir do mapa do motor, Observatório com replays reais e modo ao vivo.
- [`resultados/`](resultados/): saídas de experimentos (10 sementes × 2 condições) e uma execução de exemplo.
- [`tests/`](tests/): 103 testes. Cobrem invariantes, todos os cenários (determinismo, conservação da comida, portões, meteoro, JSON), física do muro, árbitro e livre-arbítrio, contrato, servidor, estresse até 300 habitantes e interface (Playwright).

## Começo rápido

```bash
pip install pydantic pytest
python -m pytest -q
python -m genesis.serve      # abra http://127.0.0.1:8765/
python -m genesis.run --listar                                   # cenários disponíveis
python -m genesis.run --cenario meteoro --variante sem_aviso      # uma execução
python -m genesis.lote --cenarios escassez,muro --sementes 10    # muitas execuções
```

Sem servidor, basta abrir `studio/index.html`: o Observatório reproduz as execuções gravadas.
