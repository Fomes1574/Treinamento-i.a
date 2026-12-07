# Genesis — Laboratório de Universos

> Nome provisório. Plano conceitual inicial, versão 0.1, de 5 de dezembro de 2026.
> Status: planejamento; nenhum motor de simulação ou treinamento foi implementado até aqui.

## 1. Visão do projeto

Construir uma plataforma modular para experimentos com inteligência artificial, capaz de simular sociedades autônomas, permitir interações naturais com seus habitantes e treinar agentes para aprender habilidades por tentativa e erro.

A proposta não é produzir histórias roteirizadas com aparência de simulação. O mundo deve possuir estado próprio, regras verificáveis e consequências persistentes. Os agentes devem poder surpreender inclusive o criador.

Referências conceituais: Mini Sociedade (experimentos sociais com populações numerosas, catástrofes e regras econômicas extraordinárias), vídeos de entrevistas por voz com NPCs que questionam sua existência e experimentos de treinamento de IA em ambientes virtuais. Não foi confirmado o código, a arquitetura interna ou o grau de autonomia do canal Mini Sociedade.

## 2. Princípios inegociáveis

- Nenhum habitante é onisciente; ele conhece apenas o que percebeu, aprendeu ou ouviu.
- O criador controla as condições do universo, não as opiniões dos habitantes.
- Uma mensagem do criador é uma informação do mundo, não uma ordem privilegiada ao modelo.
- Agentes podem acreditar, duvidar, investigar, mentir, recusar, desobedecer e mudar de opinião.
- Não há protagonistas protegidos, desfechos obrigatórios ou eventos sociais sorteados para fabricar uma história.
- Agentes podem formar famílias, amizades, rivalidades, instituições, governos e crenças.
- Crimes, agressões e mortes de personagens fictícios são ações possíveis, sujeitas às regras do mundo; sucesso não é garantido.
- Personalidades, relações, objetivos e crenças evoluem com experiências.
- A morte é permanente, exceto quando uma regra explícita do cenário permite ressurreição.
- O motor, não o modelo de linguagem, é a autoridade sobre fatos, recursos, ações executadas e resultados.
- A sociedade deve continuar funcionando sem intervenção do usuário.
- Não confundir comportamento convincente com consciência real, nem resultados da simulação com previsões confiáveis de sociedades humanas.
- Liberdade emergente não significa ações infinitas: novas combinações surgem de capacidades implementadas, e ações impossíveis são recusadas.

## 3. Seis famílias de experimentos

### 3.1. Sociedade e civilização

Indivíduos com necessidades, profissões, propriedade, renda, relações, crenças, memória e objetivos. Instituições podem surgir, desaparecer e ser reconstruídas.

| Experimento | Regra ou condição inicial |
| --- | --- |
| Banco da vida | Anos de vida podem ser comprados e vendidos. |
| Imortalidade dos ricos | Recursos permitem evitar a morte natural. |
| Dinheiro com validade | Moeda expira após determinado período. |
| Sociedade sem leis | Não há governo nem autoridade inicial. |
| Sociedade sem propriedade | Recursos começam coletivos. |
| Herança de memórias | Descendentes recebem memórias de parentes falecidos. |
| Ressurreição comercial | Ressuscitar alguém exige pagamento. |
| Mercado de talentos | Habilidades podem ser negociadas. |
| Sociedade sem mentiras | Uma regra sobrenatural impede mentiras. |
| Preço da felicidade | Emoções podem ser negociadas. |
| Imortalidade universal | Ninguém envelhece até morrer, mas recursos são finitos. |
| Profecia do fim | Todos recebem um aviso sem provas sobre uma catástrofe futura. |

### 3.2. Interação psicológica e entrevistas

O usuário entra no mundo como personagem ou se comunica por uma intervenção especial. Habitantes ouvem, interpretam, respondem com voz e podem realizar ações físicas, encerrar conversas, afastar-se, procurar testemunhas ou transmitir rumores. Conversas têm efeitos persistentes.

Experimentos: revelar que a realidade é uma simulação; retornar à cidade a cada 50 anos sem envelhecer; fornecer previsões; fazer promessas falsas; investigar um crime emergente; entrar como desconhecido sem recursos; entrevistar o último sobrevivente.

Fluxo: microfone -> reconhecimento de fala -> percepção do agente -> decisão e resposta -> validação pelo motor -> síntese de voz e animação -> memória. Transcrição, latência, interrupções, distância e turnos de fala devem ser considerados. A fala não pode conceder acesso ao sistema real nem alterar diretamente o estado do mundo.

### 3.3. Treinamento e evolução

Aprendizado por reforço, algoritmos evolutivos ou outras técnicas adequadas ao experimento. O agente aprende pela interação com um ambiente, observações, ações e recompensas, em vez de receber uma sequência de movimentos pronta.

Experimentos: aprender a andar, atravessar obstáculos, futebol de criaturas, gladiadores virtuais, corrida evolutiva, esconde-esconde, labirintos, locomoção sem pernas, colônias de formigas, equipes de MOBA, corridas com controles instáveis, luta de criaturas deformáveis e cooperação de robôs.

Cada ambiente deverá definir observações, espaço de ações, recompensas, condições de término, sementes, orçamento de treinamento e avaliação independente. Registrar curvas de aprendizado, desempenho em cenários inéditos, replays e exploração indevida de recompensas. Não afirmar aprendizado apenas porque um agente recebeu respostas de um LLM.

### 3.4. Sobrevivência e catástrofes

Apocalipse zumbi, inverno eterno, escassez de água, desaparecimento do sol, monstros noturnos, cidade isolada, amnésia coletiva, falta de alimentos, arca com vagas limitadas, inundação progressiva, doença do sono e colapso tecnológico.

As catástrofes são regras e eventos físicos do ambiente. A reação social não é predeterminada: grupos podem cooperar, fugir, disputar recursos, criar leis e mudar de liderança. A simulação registra tanto sobrevivência quanto consequências econômicas e sociais.

### 3.5. Fantasia e regras sobrenaturais

Nascimento da magia, imortais, níveis e evolução de poder, maldições hereditárias, torre infinita, contratos divinos, reino dos mortos, transferência de habilidades, competição entre divindades, profecias incertas, monstros inteligentes, múltiplas espécies, magia proibida e masmorras vivas.

Poderes devem possuir efeitos concretos implementados no motor, custos e limites coerentes. Crenças sobre magia não são necessariamente fatos. Reinos, igrejas, universidades e movimentos sociais podem emergir sem serem impostos pelo roteiro.

### 3.6. Competição de inteligências

Detetives e mistérios fictícios, jogo da máfia, empresas concorrentes, diplomacia, competição científica em universos artificiais, tribunais, estratégia militar virtual, reality show, inventores e disputas de sucessão.

Permitir comparação entre políticas de decisão, modelos e personalidades sob condições equivalentes, com avaliações repetidas. Desempenho depende de cooperação, recursos, planejamento e adaptação, não apenas da capacidade de linguagem.

## 4. Arquitetura proposta

Arquitetura híbrida: regras e algoritmos para operações frequentes; modelos generativos para decisões complexas; treinamento especializado para habilidades que devem ser aprendidas.

```mermaid
flowchart TD
    W[Mundo e estado oficial] --> P[Percepcao individual]
    P --> M[Memorias, crencas e necessidades]
    M --> D[Decisao: regras, LLM ou politica treinada]
    D --> V[Validador de acoes]
    V --> E[Execucao e consequencias]
    E --> W
    E --> H[Historico e eventos]
    H --> P
    U[Intervencao do criador] --> W
    U --> P
```

### 4.1. Motor do mundo

- Relógio simulado com ticks, pausa e aceleração.
- Mapa, posições, trajetos, terrenos, edificações e recursos.
- Necessidades, saúde, envelhecimento, nascimento e morte.
- Inventários, produção, consumo, transporte e propriedade.
- Resolução de ações e conflitos com pré-condições, custos, duração e resultados.
- Estado persistente, snapshots, sementes e registro de eventos.

### 4.2. Agentes

Cada agente possui identidade estável, idade, saúde, necessidades, atributos e tendências comportamentais, habilidades, profissão, patrimônio, objetivos, relacionamentos, conhecimentos, crenças e memórias.

As memórias devem distinguir experiência direta, relato de terceiros e inferência, incluindo origem, data e confiança. A recuperação de memória utiliza relevância, recência e importância; fatos oficiais e crenças individuais permanecem separados.

O modelo recebe somente o contexto que o agente poderia conhecer. Ele produz intenção estruturada, não modifica o banco de dados diretamente. O motor valida identidade, localização, disponibilidade de recursos, permissões físicas e outros requisitos.

Exemplo: um habitante decide agredir outro. O motor resolve o conflito, a reação da vítima, possíveis testemunhas e consequências. O modelo não pode declarar unilateralmente que alguém morreu. Eventos sociais decorrentes devem ser percebidos e interpretados pelos agentes envolvidos.

### 4.3. Economia e instituições

- Contabilidade de dinheiro, estoques, bens, salários, dívidas, crédito e transações.
- Preços formados por regras de mercado, oferta, demanda, escassez e decisões de negociação.
- Inflação mensurada por cesta de preços, sem alteração arbitrária para satisfazer uma narrativa.
- Empresas, bancos, famílias, associações, grupos políticos e governos representados como entidades persistentes.
- Leis propostas, discutidas, aprovadas, aplicadas, contestadas ou revogadas pelos mecanismos de cada instituição.
- A legislação não impede magicamente uma infração; a fiscalização e as consequências dependem de capacidades existentes.
- Protestos, mudanças de confiança, fechamento de instituições e reconstrução devem resultar de ações reais sobre o estado simulado.

### 4.4. Caso de referência: Banco da vida

Criar um cenário em que cada pessoa possui expectativa de vida restante e existe uma operação de transferência de anos, com preço negociável.

O sistema precisa registrar anos transferidos, pagamentos, consentimento conforme as regras do cenário, taxas, propriedade do banco, patrimônio, reservas, mortalidade e parentesco. Transferências devem respeitar as restrições definidas e não criar anos ou dinheiro sem uma fonte autorizada.

Possível trajetória emergente: famílias perdem parentes após negociações; pessoas passam a contestar a prática; movimentos de oposição crescem; leis são propostas; o banco pode ser fechado ou destruído por ações fictícias; uma nova instituição pode surgir anos depois. Nenhuma etapa é obrigatória ou pré-escrita. O resultado poderá ser completamente diferente.

### 4.5. Criador de cenários

Configurar população, mapa, época, recursos iniciais, regras econômicas, eventos naturais e sobrenaturais, tecnologias, tipos de agentes, modelos de IA, frequência de decisões e sistemas habilitados.

Separar:
- Leis físicas do universo, que o motor executa.
- Leis sociais, que os habitantes podem desobedecer.
- Declarações do criador, que podem ser falsas ou contestadas.

Oferecer intervenções explícitas: comunicar mensagens, conversar por voz, introduzir recursos e eventos, alterar regras de cenário e observar o efeito. Registrar intervenções para reproduzir e comparar experimentos.

## 5. Interface e observabilidade

- Visual inicial 2D em pixel art, preferencialmente isométrico, com câmera, zoom e seleção de personagens.
- Mapa com população, edifícios, trajetos e acontecimentos reais da simulação.
- Painel de tempo, velocidade, pausa, população, mortalidade, economia, recursos e indicadores sociais.
- Ficha individual com relações, patrimônio, crenças, eventos conhecidos e decisões registradas.
- Histórico pesquisável de transações, leis, protestos, instituições e acontecimentos.
- Modo observador e modo participante com interação textual e, posteriormente, voz.
- Visualização de treinamento: recompensas, curvas de aprendizado, tentativas e replays.
- Salvamento, carregamento, exportação de resultados e comparação entre sementes.
- Narração, caso adicionada, deve ser derivada de eventos registrados, não criar fatos novos.

A interface deve comunicar claramente a diferença entre fatos oficiais, opiniões de habitantes e interpretações do observador.

## 6. Tecnologia e escala

Opções iniciais (a validar com protótipos, sem compromisso definitivo):
- Godot para visualização 2D, interação e eventual física de experimentos.
- Python para simulação, integração de modelos e treinamento.
- SQLite para persistência inicial, com migração se benchmarks justificarem.
- Ollama ou outro runtime local para modelos compactos; adaptadores opcionais para APIs.
- Gymnasium e ferramentas como Stable-Baselines3 para ambientes de reforço, após teste de compatibilidade.
- Reconhecimento de fala e síntese de voz desacoplados e substituíveis.
- Comunicação entre motor e interface por contrato de dados versionado.

Meta inicial: 20–50 agentes com comportamento profundo. Evoluir para 100, 1.000 e, se medições permitirem, 5.000–10.000 habitantes com inteligência híbrida. Não exigir uma chamada generativa para cada agente a cada tick.

Otimizações: decisões por eventos, prioridades, filas, limites de chamadas, contexto seletivo, operações em lote quando aplicável e simulação de rotinas por regras. Manter identidade individual e possibilidade de revisão de crenças mesmo em escala.

Exemplo de custo: mil habitantes com uma chamada diária durante 50 anos de 365 dias geram 18.250.000 chamadas. Isso justifica o escalonamento seletivo. As metas de escala são hipóteses, não benchmarks nem garantias.

Nenhuma credencial deve ser versionada. Usar configuração local e variáveis de ambiente para integrações. Ações de agentes ficam limitadas ao ambiente virtual; não conceder ferramentas de execução arbitrária, rede ou acesso ao sistema do usuário.

## 7. Plano de desenvolvimento

| Fase | Entrega | Critério de avanço |
| --- | --- | --- |
| 0 | Definir contratos de estado, ações, eventos e cenários | Documentação e testes de regras definidos |
| 1 | Núcleo headless com mapa, tempo, necessidades, recursos e agentes simples | Simulação reproduzível e salvamento consistente |
| 2 | Agentes generativos, memória, crenças e relações | Reações diversas, conhecimento limitado e ações validadas |
| 3 | Economia, propriedade, instituições, leis e conflitos | Balanços consistentes e consequências persistentes |
| 4 | Banco da vida como primeiro experimento social completo | Múltiplas execuções sem desfecho obrigatório |
| 5 | Interface 2D, painel, fichas e histórico | Observação e controle de velocidade, inspeção e replay |
| 6 | Interação textual e por voz com personagens | Conversas afetam memória e ações no mundo |
| 7 | Laboratório de treinamento separado, com ambiente simples | Política avaliada em testes inéditos e métricas registradas |
| 8 | Integração opcional entre agentes generativos e habilidades treinadas | Ações aprendidas utilizáveis pelo motor com limites claros |
| 9 | Otimização, novos cenários e escala | Benchmarks de CPU, RAM, GPU, latência e custo por agente |

**Situação em 6 de dezembro de 2026** (detalhes em [`PROXIMO_PASSO.md`](PROXIMO_PASSO.md)):

| Fase | Situação |
| --- | --- |
| 0 | Feita: contratos de intenção, eventos, cenários e replay, com testes |
| 1 | Feita: núcleo reproduzível com mapa, tempo, comida, dinheiro, saúde e população |
| 2 | Em andamento: personalidade, passado, família, memória e reflexão prontos; primeira rodada com LLM real feita; falta validar a fidelidade na bancada |
| 3 | Em andamento: economia, mercados, roubo, doação, regras votadas, muros e portões prontos; faltam leis com consequência e parte dos atos sombrios |
| 4 | Não começada (banco da vida) |
| 5 | Em andamento: Studio com Observatório, fichas, histórico, replay e modo ao vivo; falta mostrar execuções com LLM |
| 6 a 9 | Não começadas |

A sequência é uma proposta inicial. O laboratório de treinamento pode ser desenvolvido em paralelo como módulo independente; não é necessário treinar um modelo de linguagem do zero.

## 8. Testes e critérios de qualidade

- Invariantes de dinheiro, recursos, inventário, população e expectativa de vida.
- Ações inválidas, impossíveis ou duplicadas são rejeitadas sem corromper o estado.
- Agentes não descobrem fatos ocultos por acesso indevido ao contexto.
- Agentes podem discordar entre si e do criador; a mesma mensagem não obriga respostas iguais.
- Memórias persistem após salvar e carregar; rumores mantêm a origem e não viram fatos oficiais.
- Instituições, leis e protestos possuem efeitos verificáveis; não são apenas texto.
- Agentes mortos não continuam agindo, salvo regra sobrenatural explícita.
- Comparar várias sementes e registrar intervenções; para decisões não determinísticas de LLM, registrar respostas ou eventos para replay.
- Avaliar variedade de comportamento sem forçar diversidade artificial ou resultados dramáticos.
- Medir desempenho em populações crescentes, tempo por tick, chamadas de IA, tokens, uso de memória e latência.
- Avaliar treinamento com cenários e sementes separados dos utilizados no treino.
- Não utilizar o simulador como evidência científica sobre comportamento humano sem calibração e validação próprias.

## 9. Cinco experimentos prioritários

1. **O preço da existência:** comércio de anos de vida, memórias, emoções, talentos e juventude. Começar apenas com o banco de anos de vida.
2. **Deus entre mortais:** comunicação por voz, milagres, promessas, mentiras e retornos após longos períodos.
3. **Genesis: o primeiro milênio:** cem pessoas em um mundo sem dinheiro, governo ou instituições iniciais.
4. **A era dos despertados:** introduzir poderes sobrenaturais em uma sociedade estabelecida e observar sua reorganização.
5. **Projeto Adão:** criaturas aprendem a locomover-se, competir e cooperar; futuramente combinar habilidades aprendidas, linguagem e memória.

## 10. Referências para investigação técnica

- Mini Sociedade, experimento do tsunami: https://www.youtube.com/watch?v=79-zWaThCFg
- Generative Agents (Stanford/Google): https://github.com/joonspk-research/generative_agents
- Project Sid: https://arxiv.org/abs/2411.00114
- AgentSociety: https://github.com/tsinghua-fib-lab/agentsociety
- OpenAI, aprendizado emergente em esconde-esconde: https://openai.com/index/emergent-tool-use/
- Godot: https://godotengine.org/
- Gymnasium: https://gymnasium.farama.org/

Referências de pesquisa e inspiração, não dependências aprovadas. Avaliar licenças, manutenção e compatibilidade antes de reutilizar código ou recursos visuais. Os exemplos de vídeos relatados pelo idealizador são referências conceituais, não comprovação independente da implementação.

## 11. Próximo passo

Implementar uma prova de conceito pequena, inicialmente sem exigir interface final, para comprovar que o motor mantém fatos e consequências separados das intenções dos agentes. Só aumentar a população depois de validar memória, economia, autonomia e consistência.

**Objetivo central: construir universos que possuam regras próprias e habitantes capazes de criar histórias que o desenvolvedor não escreveu.**
