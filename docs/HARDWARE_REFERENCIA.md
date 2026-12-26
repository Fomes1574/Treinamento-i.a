# Hardware de referência — Genesis

Documento de continuidade para Claude, ChatGPT, Codex e demais colaboradores. Configuração informada pelo proprietário em 07/11/2026, ainda não medida diretamente. Não presumir upgrades ou drivers instalados sem confirmação.

| Componente | Configuração informada |
| --- | --- |
| Processador | AMD Ryzen 5 5600G, 6 núcleos / 12 threads, 3,9 GHz base, até 4,4 GHz boost, cache total informado de 19 MB, AM4 |
| Placa-mãe | Pichau Danuri B550M-PX, chipset B550, AM4, DDR4, micro-ATX |
| GPU dedicada | GALAX NVIDIA GeForce RTX 5060 8 GB GDDR7, barramento 128 bits, 1-Click OC, modelo 56NSN8MDDCOC |
| RAM | Team Group T-Force Vulcan DDR4, 16 GB (2 × 8 GB), 3000 MHz |
| SSD | Lexar NS100, 1 TB, SATA III, até 550 MB/s leitura e 520 MB/s gravação conforme especificação informada |
| Fonte | Mancer Thunder 700 W, 80 Plus Bronze |
| Gabinete | Gamer; modelo não confirmado |
| Sistema operacional | Windows indicado pelo uso anterior do computador; edição, build e driver NVIDIA ainda devem ser verificados |

**Verificado no uso em 6/12/2026:** Windows com PowerShell, Python 3.12, pydantic 2.14, pytest 9.2 e Ollama funcionando. Com `qwen3.5:4b` e 12 habitantes, o motor obteve 100% de JSON válido e 1,8 s por chamada em média (4,1 s numa rodada curta, com o modelo ainda carregando).

O usuário demonstrou interesse em ampliar a RAM para 32 GB ou 64 GB, mas não confirmou compra ou instalação. O perfil obrigatório de compatibilidade inicial continua sendo **16 GB RAM e 8 GB VRAM**.

## Restrições de engenharia

- Custo de software e API zero para o perfil local; eletricidade e armazenamento não estão incluídos.
- Usar um modelo local compartilhado entre agentes. Não duplicar pesos por habitante.
- Começar com Qwen3.5 4B quantizado, contexto 6144 (padrão do motor; ajuste com `GENESIS_NUM_CTX`) e uma requisição concorrente; comparar Qwen3 8B e outras alternativas após medir. Ver [pesquisa](../reports/PESQUISA_IA_LOCAL_CUSTO_ZERO.md).
- Priorizar pequenas populações para LLM real (5–10 habitantes). 30+ somente após medir.
- Não carregar simultaneamente um treino pesado e um LLM que ocupe toda a VRAM.
- A interface e a renderização devem possuir opções de qualidade e orçamento de recursos, e não comprometer a inferência. Blender é ferramenta de autoria de arte, não dependência obrigatória durante a execução.
- A RTX 5060 pertence à geração Blackwell; verificar compatibilidade do driver, runtime CUDA, PyTorch e bibliotecas antes de escolher wheels ou kernels. Não fixar uma versão CUDA sem teste.
- O SSD SATA possui limitações de I/O; não usar paginação como solução de escala.
- Não publicar números de série, nomes de usuário, caminhos privados, chaves ou saídas de diagnóstico que contenham esses dados.

## Diagnóstico inicial no Windows (PowerShell)

```powershell
nvidia-smi
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture
Get-PhysicalDisk | Select-Object FriendlyName,MediaType,Size
ollama --version
ollama list
ollama ps
```

Não executar benchmarks como se já houvesse resultados medidos. Registrar versão do modelo, quantização, contexto, RAM/VRAM de pico, tokens/s, latência p50/p95, chamadas por agente, falhas e duração total. Usar bancos distintos por execução enquanto a colisão de run_id não for corrigida.

## Perfis sugeridos (hipóteses)

- **Econômico:** modelo 2–4B Q4, contexto 4096 só em cenários simples (os prompts da cidade e do Muro, estimados em cerca de 3.000 tokens, podem ser cortados), 5 agentes.
- **Equilibrado:** 4B Q4, contexto 6144, 10 agentes, cognição por evento e cooldown.
- **Qualidade:** 8–9B quantizado, contexto curto, 5–10 agentes, validar offload/VRAM.
- **Escala:** rotinas algorítmicas + cognição seletiva; aumentar apenas com benchmarks.
- **Treinamento:** ambientes simples CPU primeiro; GPU para políticas neurais quando necessário. QLoRA apenas em teste isolado após validação de compatibilidade.

## Diretriz de continuidade

Todo o trabalho (pesquisa, motor, interface e arte) fica na `main`; veja `docs/GUIA_COLABORACAO_GPT.md`. A interface não autoriza substituir o motor ou inventar resultados: o motor é autoridade sobre os fatos. A lógica de módulos, autonomia, memória individual, ações validadas e treinamento separado segue [PLANO.md](../PLANO.md).