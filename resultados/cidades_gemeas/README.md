# Cidades gêmeas: primeiras comparações

Geradas por `python -m genesis.comparar --cenario X --ticks 365 --humans 30` (Muro: 20 habitantes), 10 cidades por
variante, 1 ano, **cérebro sem LLM**. Servem para conferir o motor, não para concluir algo sobre pessoas.

Como ler, com cuidado:

- **Ditadura:** a queda do bem-estar (perto de -0,38) é quase toda a penalidade de liberdade que está na própria fórmula
  (0,3 x 1,16 = 0,35, uma hipótese). A simulação não descobriu isso; ela repetiu o que foi suposto.
- **Rádio e mural** dão o mesmo resultado porque o cérebro sem LLM quase não usa os avisos que lê. A diferença só pode
  aparecer com um modelo de linguagem.
- **Só trabalho:** o saldo entre mais dinheiro e menos tempo livre depende de `peso_tempo_livre`, que é hipótese.
- **Água:** consumo, contas e pobreza mudam por mecanismos do modelo (menos água, menos produção local de comida).
- **Sem velhice:** em um ano quase ninguém morreria de velhice; é preciso rodar décadas para ver o efeito.
