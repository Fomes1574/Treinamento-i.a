# 03 — LLMs locais e bancada de avaliação

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

Hardware: Ryzen 5 5600G, RTX 5060 8 GB GDDR7, 16 GB DDR4, SSD SATA. Ver [hardware](../HARDWARE_REFERENCIA.md). O projeto relata uma execução do Qwen3.5 4B, 12 habitantes/60 dias, 194 chamadas, 100% JSON e latência média 1,8 s. Não reproduzida nesta pesquisa; não extrapolar para outros modelos ou populações.

## Candidatos da pesquisa

| Modelo local | Pacote aproximado (catálogo) | Uso |
|---|---|---|
| Qwen3.5 4B | 3,3–4,0 GB | Baseline já usado |
| Ministral 3 3B | Conferir variante | Alternativa compacta |
| Gemma 4 E2B | 4,6–7,5 GB | Alternativa edge |
| Qwen3.5 9B | 6,6–7,6 GB | Testar se houver folga |

Qwen3.5 4B declara suporte a 201 idiomas/dialetos; isso não mede fidelidade de persona em pt-BR. Ministral 3B foi projetado para implantação compacta; Gemma E2B é candidato edge. Tamanho de pacote não é VRAM em execução: pesos, KV cache e buffers competem com Studio. Confirmar tag, quantização, licença e digest no artefato exato. Não selecionar modelo por rótulos de marketing ou apenas número de atos agressivos. Software/API local sem custo não inclui energia, armazenamento e tempo.

Ollama já integrado, documenta suporte RTX 50xx. Começar um modelo por vez, contexto 2048–4096, concorrência 1, quantização Q4 e respostas curtas. Medir Q5 se houver folga; llama.cpp é alternativa para controle de offload e cache. Não carregar um modelo por habitante. Evitar treino pesado e inferência simultâneos.

## Bancada V2

A bancada atual usa regex para medir categorias, espalhamento, falso alarme e moralização. Isso confunde fala, negação, prudência e ação executada. Preservar os dados e a baseline, acrescentar avaliação semântica com rubrica humana cega (e juiz automatizado apenas complementar, calibrado e não único).

Métricas independentes: validade JSON/schema, grounding, fidelidade à persona, consistência temporal, planejamento e adaptação a falhas, diversidade de estratégias, compreensão de pt-BR, não onisciência, distinção entre fala e ação, latência p50/p95, tokens/s, RAM/VRAM, falhas de transporte, cache e fallback. Não premiar violência nem conformidade. Um pacifista fiel e um indivíduo egoísta fiel são resultados igualmente válidos. Medir comportamento em situações comuns, ambíguas e crises, não só dilemas extremos.

Protocolo: manter mesmas vinhetas, personas, observações, sementes e orçamento de contexto entre modelos; registrar digest, quantização, runtime e parâmetros; primeira triagem com pequena amostra, seguida de conjunto reservado não usado na elaboração de prompts. Avaliar em dois níveis: respostas isoladas e simulações fechadas com motor. Relatar denominadores, incerteza, rejeições físicas e respostas inválidas. Separar chamadas de rede, cache e fallback. Não alterar o mundo para favorecer um modelo.

Código: [bancada.py](../../genesis/bancada.py), [llm.py](../../genesis/brains/llm.py), [plano de fidelidade](../PLANO_FIDELIDADE.md). Conferir CLI --help antes de testes e registrar comandos completos.

## Referências

- https://huggingface.co/Qwen/Qwen3.5-4B
- https://registry.ollama.com/library/qwen3.5
- https://docs.mistral.ai/models/ministral-3b-latest (dezembro/2025)
- https://ollama.com/library/gemma4
- https://ai.google.dev/gemma/docs/releases
- https://github.com/ollama/ollama/blob/main/docs/gpu.mdx
- https://github.com/ollama/ollama/blob/main/docs/faq.mdx
- https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md
- Pesquisa anterior: [IA local e treinamento](../../reports/PESQUISA_IA_LOCAL_CUSTO_ZERO.md).

Nenhum vencedor confirmado. A próxima comparação deve ocorrer após estabilizar a semântica das ações e os critérios da bancada.