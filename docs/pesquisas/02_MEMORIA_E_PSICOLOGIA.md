# 02 — Memória, crenças e psicologia computacional

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

O Genesis já dispõe de 14 traços, histórias de vida, famílias, luto, memória e reflexão. A recuperação atual enfatiza recência e importância; pode deixar episódios antigos relevantes fora do contexto. Sociedade.luto atribui conhecimento de mortes a familiares e amigos diretamente. Preservar experiências e vínculos, mas separar verdade do mundo de conhecimento individual.

Código: [perception.py](../../genesis/perception.py), [psique.py](../../genesis/psique.py), [engine.py](../../genesis/engine.py), [sociedade.py](../../genesis/cenarios/sociedade.py).

## Camadas

- Episódica: acontecimento observado, referência ao evento, data, fonte e emoção associada.
- Semântica: generalizações derivadas de episódios, revisáveis, com evidências.
- Procedimental: hábitos e habilidades adquiridas.
- Crença: proposição, confiança (0–1), fontes, evidências favoráveis/contrárias, data de atualização; pode ser falsa.
- Hipótese social: inferência sobre intenção alheia, não leitura da mente.
- Psicologia: traços relativamente estáveis, valores e objetivos, estados transitórios (medo, raiva, luto), relações específicas e confiança.

Recuperação proposta: recência + importância + relevância à situação + diversidade de fontes, dentro de orçamento. Busca SQLite textual primeiro; embeddings locais apenas após medir. Reflexões referenciam memórias de origem; distinguir inferência de observação. Não substituir histórico por resumo inventado. Memórias privadas são acessíveis somente ao agente e ao observador autorizado.

## Evolução

Experiência altera estado emocional e confiança rapidamente; traços gerais e valores mudam mais lentamente. Limitar mudanças, registrar evidência e permitir direções divergentes: a mesma perda não deve obrigar todos à vingança ou ao altruísmo. Sem acesso telepático à morte, renda, planos ou motivações alheias; notícias, testemunhas, mensageiros e investigações precisam existir como mecanismos. Dependentes e parentes não devem adquirir informação somente por vínculo.

## Experimentos

A) Rumor falso e testemunho verdadeiro: agentes com fontes distintas formam crenças distintas; corrigem ou mantêm crenças conforme evidências. B) Pessoa desaparecida: parentes distantes não sabem automaticamente o desfecho. C) Longo intervalo e retorno de fato antigo: recuperação relevante sem aumentar contexto indefinidamente. D) Mesma experiência, personas diversas: medir coerência e mudança gradual. E) Instrução de NPC armazenada como memória: nunca vira comando privilegiado.

Métricas: precisão de recuperação, origem rastreável, vazamento de estado oculto, contradições temporais, calibração de crenças e diversidade de reações. Não afirmar validade psicológica clínica ou consciência.

## Referências

- Generative Agents (2023): https://arxiv.org/abs/2304.03442
- LoCoMo, Evaluating Very Long-Term Conversational Memory (ACL 2024): https://aclanthology.org/2024.acl-long.747/
- LightMem (ACL 2026), recuperação com orçamento: https://aclanthology.org/2026.acl-long.588/
- HeLa-Mem (ACL 2026), organização episódica e semântica: https://aclanthology.org/2026.acl-long.625/
- Infusing Theory of Mind into Socially Intelligent LLM Agents (preprint, 2025): https://arxiv.org/abs/2509.22887