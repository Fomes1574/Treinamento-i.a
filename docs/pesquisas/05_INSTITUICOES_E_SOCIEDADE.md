# 05 — Instituições, leis e sociedades

> Pesquisa aprofundada de 06/12/2026, reorganizada por dependências para consulta técnica. Base de auditoria: [main f8eda93](https://github.com/Fomes1574/Treinamento-i.a/commit/f8eda930f7c84c6b817697cf62d24e62e5d4eae0). Propostas, não implementação. Não foram executados novos benchmarks locais ou testes nesta pesquisa.

O motor tem propostas, votos, quórum e regras. Um decreto ainda pode marcar uma proposta como adotada imediatamente; isso não equivale a autoridade reconhecida. Famílias, amizades e luto já existem, mas o crescimento de sociedades requer relações dinâmicas, instituições persistentes e transmissão social de informação.

Código: [engine.py](../../genesis/engine.py), [psique.py](../../genesis/psique.py), [sociedade.py](../../genesis/cenarios/sociedade.py).

## Proposta

Organização: id, nome livre, fundadores, membros, cargos, regras, patrimônio, objetivos, território, reputação e história. Mesma infraestrutura para empresa, cooperativa, banco, igreja, governo, sindicato ou outros agrupamentos ficcionais. Ações composicionais: criar, aderir/sair, recrutar, deliberar, votar, assumir/deixar cargo, administrar recursos, alterar estatuto, dissolver. Autoridade é relacional, territorial e revogável; declarações não criam automaticamente obediência.

Leis têm etapas distintas: proposta, aprovação institucional, publicidade, conhecimento individual, cumprimento ou descumprimento, fiscalização e consequências. A lei social não é regra física: alguém pode desobedecer e enfrentar consequências internas. Reconhecimento de liderança, oposição, mudanças religiosas, protestos, migração e conflitos devem nascer das motivações e condições, nunca de roteiros obrigatórios. Ações de criador são eventos rastreáveis, não comandos mentais de sistema.

Gerações: projetar nascimento, envelhecimento, dependência, morte, herança e transmissão cultural; não presumir que descendentes herdam lembranças privadas. Memória de instituição difere da memória de seus membros.

## Avaliação

- Dois grupos podem criar normas diferentes sob as mesmas condições.
- Declaração sem autoridade não adquire eficácia automática.
- Lei promulgada pode ser desconhecida ou descumprida.
- Organização continua existindo após substituição de membros, enquanto possuir condições de existência.
- Comunicação do criador pode ser acreditada, rejeitada ou interpretada de formas diferentes.
- Nenhuma métrica de sucesso exige que surja um governo, uma religião ou uma revolta em toda execução.

## Referências

- Concordia (2023): https://github.com/google-deepmind/concordia
- The Role of Social Learning and Collective Norm Formation in Fostering Cooperation (preprint, 2025): https://arxiv.org/abs/2510.14401
- Law in Silico (Findings ACL 2026): https://aclanthology.org/2026.findings-acl.396/
- PoliticalSim (preprint, 2026): https://arxiv.org/abs/2611.39340

Estudos de normas e cooperação em ambientes controlados não garantem comportamento humano real; validar no Genesis.

## Comparação de governos em 26/12/2026

O [episódio do Mini Sociedade](https://www.youtube.com/watch?v=xffjG6QWszA) contrapõe um otimizador permanente do PIB a prefeitos eleitos a cada quatro anos. A descrição relata dez rodadas, maior PIB e desigualdade do lado algorítmico nas dez e felicidade superior em três. Descrição e quadros da apresentação permitem identificar eleições e candidaturas, sem estabelecer o algoritmo dos prefeitos, o uso de LLM ou a presença de um jogador humano. Não houve acesso ao código, à narração completa ou reprodução independente.

Objetivo, prazo, possibilidade de destituição e migração são fatores distintos. Uma melhora após uma lei pode ter outras causas. Comparar primeiro réplicas sem trânsito, com as mesmas sementes e competências. Variar um fator por vez, medir distribuição e resultados por pessoa, repetir antes de concluir. O [experimento local](../ARQUITETURA.md#prefeituras-experimentais) começa por uma única política fiscal. PIB requer contabilidade de produção e não pode ser inferido da soma de salários.
