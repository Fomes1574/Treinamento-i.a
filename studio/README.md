# Genesis Studio v0.3

Interface local do Projeto Genesis. Os dados vêm do motor (`genesis`) e a arte vem do Blender, gerada a partir
do mesmo mapa. Não usa CDN, credenciais nem API externa.

## Executar

- **Só assistir:** abra `studio/index.html`. O Observatório carrega replays reais embutidos: surto zumbi
  (`data/demo_zumbi_visivel.js`, `data/demo_controle.js`), meteoro (aviso curto), escassez, inflação e muro
  (`data/demo_*.js`), além do catálogo de cenários (`data/catalogo.js`).
- **Com o motor ao vivo:** na raiz, rode `python -m genesis.serve` e abra http://127.0.0.1:8765/. No
  Observatório, em "Motor local", escolha **cenário, variante e parâmetros do mundo**, semente, população
  (até 300), turnos e cérebro (mock ou Ollama) e clique em "Nova simulação no motor". O servidor só escuta em
  127.0.0.1.

Nos cenários de sociedade, o Observatório mostra:

- os indicadores do cenário (estatísticas e gráfico);
- o que todos sabem;
- comida, dinheiro e saúde de cada habitante (a cor indica a saúde);
- muros e portões (abertos, fechados ou arrombados) e notícias.

Em Resultados há a comparação entre cenários e a aba **Simulações disponíveis**.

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

`blender/cidade_motor.py` importa `genesis.world` e constrói os 12 prédios, ruas e portas nas posições do
motor. Renderiza dia e noite (WEBP com fundo transparente) e grava `assets/cidade_motor.json/.js` com a projeção
grade → pixel. Se o mapa do motor mudar, rode o script de novo:

```bash
blender --background --python studio/blender/cidade_motor.py      # Blender 4.2+ (ou o módulo bpy)
```

O script antigo `blender/cidade.py` (maquete conceitual) ficou como referência e não é usado pelo Observatório.

## Testes

`node tests/visual/teste_visual.js` abre todas as páginas no Chromium e testa controles, seleção, filtros, troca de
execução, layout de celular e o modo servidor. São 44 verificações, com capturas em `tests/visual/saida/`.
