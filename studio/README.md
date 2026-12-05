# Genesis Studio v0.3

Interface local do Projeto Genesis. Os dados vêm do motor (`genesis_zumbi`) e a arte vem do Blender, gerada a partir
do mesmo mapa. Não usa CDN, credenciais nem API externa.

## Executar

- **Só assistir:** abra `studio/index.html`. O Observatório carrega dois replays reais embutidos
  (`data/demo_zumbi_visivel.js` e `data/demo_controle.js`, semente 1002).
- **Com o motor ao vivo:** na raiz, rode `python -m genesis_zumbi.serve` e abra http://127.0.0.1:8765/. No
  Observatório, em "Motor local", escolha semente, população (até 300), condição e cérebro (mock ou Ollama) e
  clique em "Nova simulação no motor". O servidor só escuta em 127.0.0.1.

## Páginas

| Página | Fonte dos dados |
|---|---|
| Visão geral, Simulações, Treinamento, Modelos, Arquitetura | Configuração local (rascunhos exportáveis em JSON) |
| **Observatório** | Replay ou motor ao vivo: cidade do Blender com camada calibrada (habitantes na rua, ocupantes por prédio, estado das portas, falas, rastro do selecionado), censo no tempo, linha do tempo filtrável e inspetor de habitante ou prédio |
| **Agentes** | Ficha real: traços, local, perigo percebido, última ação e pensamento, marcos, leis, lembranças e ações |
| **Resultados** | Comparação entre execuções, estudo de 10 sementes, tabela de leis com autor, votos e resultado, e espaço do benchmark LLM |

Controles: reproduzir/pausar (espaço), ←/→ um turno (Shift = 3 horas), linha do tempo, velocidades de 1× a 12×,
roda do mouse para zoom, arrastar para mover, luz automática/dia/noite e clique nos eventos para ir ao momento.

## Arte (Blender)

`blender/cidade_motor.py` importa `genesis_zumbi.world` e constrói os 12 prédios, ruas e portas nas posições do
motor. Renderiza dia e noite (WEBP com fundo transparente) e grava `assets/cidade_motor.json/.js` com a projeção
grade → pixel. Se o mapa do motor mudar, rode o script de novo:

```bash
blender --background --python studio/blender/cidade_motor.py      # Blender 4.2+ (ou o módulo bpy)
```

O script antigo `blender/cidade.py` (maquete conceitual) ficou como referência e não é usado pelo Observatório.

## Testes

`node tests/visual/teste_visual.js` abre todas as páginas no Chromium e testa controles, seleção, filtros, troca de
execução, layout de celular e o modo servidor. São 44 verificações, com capturas em `tests/visual/saida/`.
