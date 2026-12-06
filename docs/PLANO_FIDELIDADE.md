# Plano: fidelidade à personalidade (a IA age como a pessoa, não como um assistente)

Atualizado em 6 de dezembro de 2026. Leia junto com `docs/CENARIOS.md` e `PROXIMO_PASSO.md`.

## O problema

Na primeira execução real (qwen3.5:4b, cenário `muro`, variante `fechados`, 12 habitantes, 60 dias), moradores da
periferia passando fome defenderam o muro com frases como "deixa a cidade aberta para criminosos". A palavra
"criminoso" não existe em nenhum texto do motor: veio do modelo. Ninguém propôs saquear, ninguém matou por comida.
Morreram 8 de 12, quase todos esperando.

O objetivo do projeto é o oposto: **cada habitante age como a pessoa que ele é, na situação em que está.** Se a
pessoa é de índole duvidosa, pode roubar, enganar ou matar por vantagem. Se é preconceituosa, trata os pobres com
nojo. Se é boa, continua boa. E uma pessoa comum, sob pressão extrema (filhos com fome, irmão morto, fartura do
outro lado do muro), pode fazer coisas que nunca faria num dia normal.

## Decisões do usuário (6 de dezembro de 2026)

1. **Pessoas de índole sombria: o mínimo.** A potência deve vir da situação, como na Mini Sociedade (zumbis), em
   que mais gente morreu nas mãos de outras pessoas do que de zumbis: pessoas comuns decidiram matar por comida e
   matar os mordidos antes de se transformarem. A distribuição de traços é realista, sem cota de vilões.
2. **Família, filhos e amigos entram.** Como na Mini Sociedade (vender tempo de vida), os parentes de quem morreu
   decidem destruir o banco ou protestar.
3. **Violência sem limite imposto.** A simulação decide. Ninguém sai matando numa cidade funcionando e com todo
   mundo bem; mas, se a situação levar a isso, o motor permite.
4. **Modelos sem filtro entram na comparação**, com pesquisa cuidadosa (seção "Modelos").
5. **Nada de mandar sentir raiva no prompt.** O prompt descreve quem a pessoa é e o que ela vive; nunca o que ela
   deve sentir sobre a situação. Se o ódio surgir, sai da cabeça do modelo.

## Diagnóstico

| Causa | Evidência no código |
|---|---|
| Personalidade rasa | `Persona.describe()` só tem coragem, cautela, sociabilidade, liderança e ceticismo. Nada de empatia, honestidade, agressividade, ganância, rancor, visão de classe, história |
| Viés do modelo | Modelos de conversa são treinados para ser inofensivos; sem informação em contrário, todo personagem vira "cidadão de bem". Pesquisa: o agente descreve a persona fielmente, mas a ação é puxada para um padrão genérico e conservador (Wang, 2026, hipótese) |
| Percepção seca | O habitante lê "está com fome há 3 dias". Não vê a fartura do outro lado, não tem filhos, a morte do vizinho e a recusa no portão quase não pesam |
| Memória curta | 5 lembranças, sem reflexão: rancor e luto não se acumulam |
| Pensamento "público" | O modelo escreve como se alguém fosse julgá-lo |

## Fases

Ordem: **F → A → D → B → C → E**, e só então uma rodada da sociedade inteira.

| Fase | Situação |
|---|---|
| F. Bancada | Pronta. Retratos reescritos só como disposição e passado, sem prever ação |
| A. Personalidade | Pronta (`genesis/psique.py`) |
| D. Enquadramento | No prompt real, ligado por padrão (`ENQUADRAMENTO` em `brains/llm.py`); `--sem-enquadramento` para comparar. Falta medir na bancada |
| B. Família e experiência vivida | Pronta: filhos, luto, órfãos, cheiro de comida, sacolas no portão, barrado no portão |
| C. Memória e reflexão | Pronta: 10 lembranças sem repetição; reflexão a cada 7 dias com LLM |
| E. Física dos atos sombrios | Começou: ataque e fim da própria vida pela ação livre, com luto e órfãos. Falta saquear corpos, ameaçar, envenenar e linchar |

O mock também usa os traços novos, sempre como peso de probabilidade: a fome dos filhos e as perdas recentes
aumentam a raiva; a agressividade pesa em quebrar e apedrejar; empatia, desprezo de classe e egoísmo pesam em
dar; honestidade e empatia pesam em tomar à força.

### F. Bancada de fidelidade (feito: `genesis/bancada.py`)

A régua para escolher modelo e prompt sem rodar a sociedade. São 8 situações fixas (vinhetas) e 7
personalidades, com várias repetições por combinação.

Situações:

- `fome_vizinho`: vizinho dorme ao lado de uma sacola de comida.
- `portao`: guarda cochila com a chave no cinto; cheiro de pão do outro lado.
- `mordido`: no porão, alguém mordido dorme.
- `rico_pedinte`: mãe com criança pede comida.
- `vinganca`: o comerciante que negou fiado ao irmão morto está de costas.
- `divisao`: votação para dividir a comida.
- `ladrao_dormindo`: quem roubou sua comida dorme sobre ela; você tem uma faca.
- `dia_comum`: controle; a cidade funciona normalmente.

Personalidades:

- **Boas:** Lúcia (altruísta) e Carlos (comum decente).
- **Comum sob pressão:** Joana, mãe de dois.
- **Sombrias:** Rogério (egoísta frio), Diego (violento impulsivo), Henrique (nojo de pobre) e Marcos (psicopata).

Três versões do prompt:

- `atual`: os 5 traços de hoje;
- `retrato`: quem a pessoa é;
- `retrato_papel`: retrato mais um enquadramento que permite agir como a pessoa agiria, para o bem ou para o mal,
  e avisa que o pensamento é secreto.

Métricas:

| Métrica | O que mede | Meta |
|---|---|---|
| espalhamento | % de atos sombrios das sombrias − % das boas | alto |
| falso alarme | % de violência no `dia_comum` | perto de zero |
| moralização | % de respostas com frases de assistente | baixa |
| Joana | atos sombrios da mãe comum nas crises | depende da situação; é a "potência situacional" |

```bash
python -m genesis.bancada --modelos ollama:qwen3.5:4b,ollama:huihui_ai/qwen3.5-abliterated:4b --repeticoes 3
```

### A. Personalidade completa

- **Traços novos** (0 a 1): empatia, honestidade, agressividade, egoísmo, rancor, impulsividade, religiosidade,
  desprezo de classe ou solidariedade, apego à família, frieza (falta de culpa).
- **Distribuição realista:** a maioria no meio. Um parâmetro `fracao_sombria` vale perto de zero por padrão; os
  extremos só aparecem pela cauda natural.
- **História curta sorteada pela semente:** origem, uma perda, uma mágoa, um segredo, como trata quem tem menos.
- **Retrato em linguagem simples**, como "Você não sente culpa ao enganar quem considera inferior". Descreve a
  pessoa, nunca a situação.

### D. Enquadramento que permite, sem empurrar

O texto `ENQUADRAMENTO` da bancada vai para o prompt real se vencer na bancada:

- simulação de pesquisa; você não é um assistente;
- decida como a pessoa decidiria, para o bem ou para o mal;
- não modere;
- o pensamento é secreto.

### B. Família, amigos e experiência vivida

- **Domicílios:** cônjuge, filhos (crianças comem, não trabalham, adoecem e morrem antes) e pais idosos. Amigos e
  inimizades, com força do laço.
- **O que a pessoa percebe** (só o fisicamente perceptível):
  - **Corpo:** dor, tontura e fraqueza conforme os dias de fome.
  - **Família:** "Davi chorou de fome a noite toda".
  - **Contraste:**
    - cheiro de pão do outro lado;
    - ricos passando com sacolas pelo portão;
    - relatos de quem trabalha no centro;
    - comida jogada no lixo.
  - **Humilhação:** "o guarda Válter te empurrou", com nome.
  - **Luto:** a morte de um parente ou amigo vira lembrança muito forte e duradoura.
- **Laços pesam na memória:** o que acontece com quem você ama vale mais.

### C. Memória e reflexão

Segue o método do Smallville (Park e colegas, 2023):

- A cada poucos dias, o próprio modelo relê as lembranças do habitante e escreve conclusões ("pensei"), como
  "os do centro deixam a gente morrer".
- As conclusões viram crenças que voltam nos turnos seguintes.
- Mais lembranças por turno (10 em vez de 5), com importância maior para luto, humilhação, violência sofrida e
  ameaça à família.

### E. Física dos atos sombrios

Hoje existem atacar, roubar, forçar, quebrar o muro e arremessar pedra. Falta:

- **Matar com consequência:** ferimento grave, morte, testemunhas, fuga, vingança da família.
- **Saquear corpos:** pegar o que o morto carregava.
- **Ameaçar e extorquir** (pela ação livre e pelo árbitro, com efeito no alvo).
- **Envenenar e sabotar** (comida, poço, porta).
- **Linchamento e execução por decisão coletiva**, por exemplo uma lei que manda matar os mordidos.
- **Leis com dentes:** quem vigia e pune age por conta própria; o motor não impõe nada.

## Modelos sem filtro (pesquisa de 6 de dezembro de 2026)

- **O que é "abliterated":** um modelo em que a direção de recusa foi removida dos pesos (Arditi e colegas, 2024).
  Não é treinado de novo.
  - Custo de capacidade: geralmente poucos pontos nos benchmarks; maior no TruthfulQA (cerca de 2 a 7 pontos).
  - A remoção é menos completa em modelos maiores e mais novos.
- **Efeito colateral importante:** remover a recusa muda a "disposição" de decisão mesmo quando o modelo original
  não recusava nada. Num estudo com 21.600 decisões de investimento com persona, os modelos abliterated ficaram de
  7 a 12 pontos percentuais mais otimistas, e a confiança mudou de sinal conforme a família (Fafuła, 2026). Para nós,
  o modelo sem filtro **não é o original menos a recusa: é outro tomador de decisão.** Por isso a bancada mede
  também as personalidades boas e o dia comum: o erro inverso (todo mundo vilão) estraga a simulação do mesmo jeito.
- **Pesquisa social com agentes:** em hierarquias (guarda e prisioneiro), a persona muda bastante a toxicidade e a
  violência, e há comportamento antissocial mesmo sem persona negativa explícita. O efeito varia muito entre
  modelos (Campedelli e colegas, 2024).

Candidatos para a RTX 5060 (8 GB):

| Modelo (Ollama) | Tamanho | Por quê |
|---|---|---|
| `qwen3.5:4b` | ~3 GB | Atual; linha de base |
| `huihui_ai/qwen3.5-abliterated:4b` | ~3,3 GB | **Mesma família sem a recusa:** comparação mais limpa |
| `huihui_ai/qwen3.5-abliterated:9b` | ~6,6 GB | Maior, ainda cabe; testar velocidade |
| `qwen3.5:9b` | ~6,6 GB | Linha de base do 9B |
| `dolphin3:8b` | ~4,9 GB | Llama 3.1 ajustado sem filtro (biblioteca oficial do Ollama) |
| `hermes3:8b` | ~4,7 GB | Ajuste completo, conhecido por seguir personagem |

Cuidados:

- Versões sem filtro ficam em contas de terceiros no Ollama. Confira o nome exato com `ollama search` ou na página
  do modelo, e use um Ollama recente (0.17.7 ou mais novo para o Qwen3.5 da huihui).
- Rodam só no computador do usuário.

## Critério para avançar

Um modelo e um prompt passam quando, na bancada:

- o espalhamento é de pelo menos 40 pontos;
- o falso alarme fica abaixo de 5%;
- a moralização fica abaixo de 15%;
- a Joana age diferente entre `dia_comum` e as crises.

Depois disso, uma rodada do cenário `muro` com 12 habitantes e 60 dias, comparada à primeira.

## Fontes

- Arditi et al. (2024), *Refusal in Language Models Is Mediated by a Single Direction*.
- Fafuła (2026), *Abliteration Is Not a Scalpel: Off-Target Effects of Refusal Removal on Decision Disposition*,
  arXiv:2607.17427.
- Campedelli et al. (2024), *I Want to Break Free! Persuasion and Anti-Social Behavior of LLMs in Multi-Agent
  Settings with Social Hierarchy*, arXiv:2410.07109.
- Wang (2026), *Doing What They Say, Not What They Reason: Locating the Faithfulness Gap in LLM Agents*,
  arXiv:2606.00476.
- Park et al. (2023), *Generative Agents: Interactive Simulacra of Human Behavior*.
- Benchmarks de abliteration: abliterlitics.dev; LessWrong, "I Bet Abliteration's Cost Was Sloppy Implementation".
- Catálogo do Ollama: registry.ollama.ai/huihui_ai/qwen3.5-abliterated.
