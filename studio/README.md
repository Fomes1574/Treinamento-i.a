# Genesis Studio v0.2 — protótipo visual

Interface revisada com direção de arte de simulador de universos: iluminação conceitual, maquete isométrica procedural, navegação persistente, painel de inspeção, controles de tempo e oito telas funcionais de demonstração.

## Executar localmente

Abra `studio/index.html` no navegador. Não exige Node, CDN, servidor, credencial, API paga ou instalação. Também pode usar `python -m http.server 8000` na raiz do repositório e abrir http://localhost:8000/studio/. As configurações são guardadas no navegador quando o armazenamento está disponível; exportação JSON funciona independentemente dele.

### Blender: autoria visual

`studio/blender/cidade.py` é um script de autoria para Blender 4.x: gera 12 edifícios, estradas, vegetação, habitantes conceituais, câmera ortográfica, materiais, iluminação e render. Execute no computador com Blender instalado:

```powershell
blender --background --python studio/blender/cidade.py
```

Se Blender não estiver no PATH, use o executável instalado. O script salva `studio/assets/cidade.blend` e `studio/assets/cidade.png`. No Observatório, selecione "Arte Blender" para ver o PNG depois de gerado. O mapa interativo usa uma maquete procedural Canvas independente (não é render do Blender). Blender não é requisito de runtime. O script não foi executado aqui, pois Blender não está instalado e o download não estava acessível; requer validação local. Não há arquivo .blend pré-gerado neste commit.

## Funcionalidades do protótipo

Visão geral, configuração dos seis cenários, observatório com seleção e zoom, relógio com pausa e timeline, inspeção de seis fichas fictícias, catálogo local de modelos, configuração de treinamento, exportação de rascunhos JSON, comparação de resultados mock relatados pelo Claude e arquitetura.

Nenhum treino real, inferência, ataque, contágio, lei ou movimento do motor está conectado. As posições e fichas são exemplos visuais; não inferir autonomia a partir deles. O mapa é conceitual, não uma reprodução fiel da geometria do motor Claude. A aba de resultados diferencia dados relatados de dados inexistentes. A interface não chama API externa nem tenta instalar software.

## Contrato para Claude

Preservar o motor em sua branch original `ccr-79d9a420-n1tpqo`. Integrar conscientemente só após revisar as divergências de main e testes; não substituir o motor pelo frontend. Usar `docs/HARDWARE_REFERENCIA.md` e `reports/PESQUISA_IA_LOCAL_CUSTO_ZERO.md` como referência. Ver `studio/ARQUITETURA.md` para o contrato de integração.

A escolha de HTML/CSS/JS é para prototipagem e avaliação visual; não fixa o framework desktop definitivo. Pode migrar para WebView local, PySide6 ou outro frontend, desde que preserve as fronteiras do motor e o custo zero. Godot poderá consumir as mesmas snapshots. Blender é ferramenta de autoria, não motor de simulação.