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

## Comparação dos experimentos do Mini Sociedade em 21/12/2026

Na [sala de aula](https://youtu.be/wL8YLOiLSrE), o autor descreve dez rodadas com personalidades diferentes para Lia. Sorteia autoconfiança, timidez e vontade de agradar. Oito colegas respondem antes dela. Resposta privada e presença de um colega dissidente mudam a pressão social. Distinguir a crença privada da resposta pública permite medir conformidade sem presumir que concordância significa convicção.

No [episódio do caderno](https://youtu.be/C7qMSnxAVO8?t=295), o autor descreve ficha, biografia anterior, grupos e histórico diário, além de indicadores coletivos. O perfil sorteado para quem encontra o objeto é específico desse experimento. No [abastecimento](https://youtu.be/4B_Py4L0mYQ), o criador relata pares com moradores, chuvas e eventos externos equivalentes, variando o aviso inicial. Segundo seu relato, a represa secou em 8 de 10 controles e em nenhuma das dez cidades avisadas. Mesmo com a perda posterior de crédito do aviso, a infraestrutura construída permanece. Os resultados são do simulador do canal. As fontes públicas consultadas não permitem reconstruir o código, os pesos das variáveis ou quantas chamadas a modelos ocorrem por habitante.

**Aplicação proposta.** Manter estados do mundo e compromissos em andamento quando muda o tema do experimento. Representar separadamente interesse próprio, confiança de A em B, crença de A em determinada afirmação, resposta pública e ação material. Uma compra pode atender ao próprio morador ou a um dependente. Registrar a motivação declarada como relato e o resultado físico pelo motor. Testar pares com a mesma população e a mesma sequência externa, registrar por quem o aviso chegou e avaliar decisões e recursos ao longo do tempo, inclusive quando não houver divergência. Sem nova execução de Ollama nesta pesquisa.
