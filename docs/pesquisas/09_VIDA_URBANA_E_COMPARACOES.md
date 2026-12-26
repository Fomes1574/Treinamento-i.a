# Vida urbana e comparações entre cidades

Pesquisa usada em `genesis/cenarios/urbano.py` e `genesis/comparar.py`. A lista completa, parâmetro por parâmetro, sai de
`python -m genesis.referencias`, que separa dado, convenção e hipótese.

## Projetos parecidos

- [Mini Sociedade](https://www.youtube.com/@MiniSociedade): repete a rodada 10 vezes e muda uma regra por vez.
- [mini-cidade](https://github.com/juniorrondini/mini-cidade): compara com uma cidade gêmea.
- [Limites de LLM em simulação social](https://arxiv.org/html/2506.19806v2) e
  [protocolo ODD](https://jasss.soc.surrey.ac.uk/23/2/7.html), para documentar modelos de agentes.

O que adotamos: mesma cidade com e sem a mudança, 10 sementes por padrão e a procedência de cada número à vista.

## Limites

- Os dados são médias do Brasil; aplicá-los a uma cidade de 30 pessoas é uma aproximação.
- Comércio pequeno, desgaste dos serviços, governo e pesos do bem-estar são em grande parte hipóteses.
- A fórmula de congestionamento (BPR) é tratada como convenção; não confirmamos a fonte original.
