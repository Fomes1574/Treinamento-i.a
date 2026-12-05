# Treinamento I.A. — Projeto Genesis

Laboratório de universos simulados com agentes de IA autônomos. **Todo o trabalho fica na branch `main`.**

- [`PLANO.md`](PLANO.md): visão e plano do projeto.
- [`docs/GUIA_COLABORACAO_GPT.md`](docs/GUIA_COLABORACAO_GPT.md): **leia antes de mexer**. Explica como trabalhar na `main`, rodar, testar e quais contratos não se quebram.
- [`PROXIMO_PASSO.md`](PROXIMO_PASSO.md): próximo passo (rodar o experimento com IA local na RTX 5060).
- [`reports/`](reports/) e [`research_notes/`](research_notes/): pesquisas, com fontes.
- [`genesis_zumbi/`](genesis_zumbi/): motor em Python. Um forasteiro que morde numa cidade de 30 habitantes, com registro de quem fez cada lei.
- [`studio/`](studio/README.md): Genesis Studio. Interface com a cidade renderizada no Blender a partir do mapa do motor, Observatório com replays reais e modo ao vivo.
- [`resultados/`](resultados/): saídas de experimentos (10 sementes × 2 condições) e uma execução de exemplo.
- [`tests/`](tests/): 49 testes. Cobrem invariantes, contrato, servidor, estresse até 300 habitantes e interface (Playwright).

## Começo rápido

```bash
pip install pydantic pytest
python -m pytest -q
python -m genesis_zumbi.serve      # abra http://127.0.0.1:8765/
```

Sem servidor, basta abrir `studio/index.html`: o Observatório reproduz as execuções gravadas.
