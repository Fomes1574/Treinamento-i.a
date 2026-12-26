# Muro: periferia e centro

10 cidades gêmeas, 20 habitantes, 365 turnos, cérebro `mock`. Controle: `fechados_sem_feira`.

## fechados

| indicador | controle | com a mudança | diferença mediana | leitura |
|---|---|---|---|---|
| bem_estar_medio | 6.43 | 6.41 | -0.015 | menor em 6 de 10 (pode ser acaso) |
| populacao_viva | 11 | 13 | +2 | maior em 8 de 10 (provável) |
| mortes_criancas | 3.5 | 3 | -0.5 | menor em 5 de 10 (pode ser acaso) |
| mortes_fome | 9 | 6.5 | -2 | menor em 8 de 10 (provável) |
| mortes_doenca | 0 | 0 | +0 | menor em 1 de 10 (pode ser acaso) |
| nascimentos | 0 | 0 | +0 | menor em 1 de 10 (pode ser acaso) |
| dinheiro_mediano | 12472.3 | 7177.91 | -7190.51 | menor em 8 de 10 (pode ser acaso) |
| gini_riqueza | 0.2835 | 0.416 | +0.136 | maior em 7 de 10 (pode ser acaso) |
| horas_semana | 36.3 | 30.1 | -7.8 | menor em 7 de 10 (pode ser acaso) |
| roubos | 2 | 1.5 | -0.5 | menor em 5 de 10 (pode ser acaso) |
| mortes_violentas | 0 | 0 | +0 | igual em todas |
| doacoes | 16 | 24 | +3 | maior em 6 de 10 (pode ser acaso) |
| amizades | 22 | 24.5 | +5 | maior em 7 de 10 (pode ser acaso) |
| desafetos | 5.5 | 5 | +1 | maior em 6 de 10 (pode ser acaso) |
| fatos_conhecidos | 23 | 32.5 | +4 | maior em 5 de 10 (pode ser acaso) |
| buracos_no_muro | 1 | 1 | +0 | menor em 3 de 10 (pode ser acaso) |

"Efeito claro" já desconta que olhamos vários indicadores de uma vez; "provável" não desconta.
`bem_estar_medio` é um índice para comparar cidades simuladas, com pesos em parte hipotéticos (genesis/referencias.py).
Os resultados valem para este modelo e este cérebro; não são previsão sobre o mundo real.
