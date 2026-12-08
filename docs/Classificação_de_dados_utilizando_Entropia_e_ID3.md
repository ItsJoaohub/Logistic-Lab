# Classificação de dados utilizando Entropia e ID3

Este documento descreve o treinamento da árvore de decisão que classifica a prioridade de uma entrega. A implementação está em Python, usa apenas a biblioteca padrão e não depende de biblioteca pronta de aprendizado de máquina.

A pergunta que o sistema responde nesta etapa é: **qual a prioridade desta entrega?**

## Variável classificada e atributos

| Papel | Coluna | Valores |
|---|---|---|
| Classe | `classificacao_prioridade` | `alta`, `media`, `baixa` |
| Atributo | `faixa_prazo` | `curto`, `medio`, `longo` |
| Atributo | `faixa_distancia` | `mesma_cidade`, `mesmo_estado`, `outro_estado` |

A prioridade não existia no dataset. A coluna foi criada vazia e preenchida por uma política de logística antes do treino. O ID3 é supervisionado: sem esse rótulo não há entropia da classe nem ganho de informação.

O prazo em dias e a distância em quilômetros não entram na árvore. O ID3 clássico só divide atributos categóricos, então os dois foram convertidos em faixas antes do treinamento.

## De onde vêm as faixas

O prazo é a diferença, em dias de calendário, entre `data_estimada_entrega` e `data_hora_compra`.

| Faixa | Regra |
|---|---|
| `curto` | até 15 dias |
| `medio` | de 16 a 25 dias |
| `longo` | acima de 25 dias |

A distância não está em quilômetros nos CSVs. Ela é aproximada pela cidade e pela UF do cliente e do vendedor, ligando `pedidos`, `itens_pedido`, `vendedores` e `clientes`. Quando o pedido tem mais de um vendedor, vale o mais próximo.

| Faixa | Regra |
|---|---|
| `mesma_cidade` | algum vendedor está na mesma cidade e na mesma UF do cliente |
| `mesmo_estado` | nenhum está na mesma cidade, mas algum está na mesma UF |
| `outro_estado` | todos os vendedores estão em outra UF |

## Política que gera o rótulo de treino

A árvore aprende esta política. Ela combina as duas faixas:

| Prioridade | Condição |
|---|---|
| `alta` | prazo `curto` e a distância não é `mesma_cidade` |
| `media` | prazo `curto` e distância `mesma_cidade`, ou prazo `medio` e distância `outro_estado` |
| `baixa` | os demais casos |

Prazo `longo` cai sempre em `baixa`, qualquer que seja a distância. Prazo `medio` na mesma cidade ou no mesmo estado também cai em `baixa`.

O código dessa regra está em `src/preparacao/politica.py`.

## Preparação dos dados

```text
data/input
    pedidos, clientes, itens_pedido, vendedores
        |
        | 10% estratificado por prazo e distância (semente 42)
        v
pedidos_treino.csv          pedidos_teste.csv
88.364 pedidos              9.835 pedidos
        |
        | faixas + política de prioridade
        v
treino_classificacao.csv    teste_classificacao.csv
```

A separação é estratificada para cada combinação de prazo e distância aparecer no treino e no teste. A semente aleatória é 42.

Ficaram de fora do treino e do teste:

- 775 pedidos sem vendedor, porque não há origem para a distância.
- Pedidos cancelados e indisponíveis, porque não há entrega para priorizar.

O teste não participa da construção da árvore. O rótulo dele existe só para conferir a classificação depois.

Cada linha da tabela de treino tem `id_pedido`, `prazo_dias`, `faixa_prazo`, `faixa_distancia` e `classificacao_prioridade`. O algoritmo usa apenas as duas faixas e a prioridade. `prazo_dias` fica registrado para documentar a discretização.

No treino, as classes ficaram assim:

| Prioridade | Pedidos |
|---|---|
| `baixa` | 53.004 |
| `media` | 25.319 |
| `alta` | 10.041 |
| **Total** | **88.364** |

## Fluxo do treinamento

O treinamento está em `src/id3/id3.py` e é disparado por `src/id3/construir_arvore.py`.

1. Ler `data/processado/treino_classificacao.csv`.
2. Calcular a entropia do conjunto, olhando só a coluna `classificacao_prioridade`.
3. Para cada atributo (`faixa_prazo` e `faixa_distancia`), separar o conjunto pelos valores desse atributo, calcular a entropia de cada parte e o ganho de informação.
4. Escolher o atributo de maior ganho. Esse atributo vira o nó da árvore.
5. Repartir os pedidos pelos valores do atributo escolhido.
6. Repetir os passos 2 a 5 em cada parte, sem o atributo já usado.
7. Parar quando todos os pedidos da parte têm a mesma prioridade, ou quando não há mais atributo. O nó vira uma folha com essa prioridade.

Se uma parte ainda tivesse prioridades misturadas e nenhum atributo restante, a folha receberia a classe majoritária. Neste treino isso não ocorreu: as folhas ficaram puras.

## Entropia do conjunto

A entropia mede a mistura das classes. Vale 0 quando todos os pedidos têm a mesma prioridade. O máximo para três classes é \(\log_2 3 \approx 1{,}585\).

\[
H(S) = - \sum_{i} p_i \log_2 p_i
\]

\(p_i\) é a proporção da classe \(i\) no conjunto \(S\).

| Classe | Quantidade | Proporção \(p\) | \(-p \log_2 p\) |
|---|---|---|---|
| `alta` | 10.041 | 0,113632 | 0,356528 |
| `baixa` | 53.004 | 0,599837 | 0,442294 |
| `media` | 25.319 | 0,286531 | 0,516683 |

\[
H(S) = 0{,}356528 + 0{,}442294 + 0{,}516683 = 1{,}315505
\]

Há as três prioridades no treino, com maioria de `baixa`. A incerteza não é máxima, e também não é zero.

## Ganho de informação

O ganho mede o quanto um atributo reduz a entropia. O atributo de maior ganho é o mais relevante e sobe na árvore.

\[
Ganho(S, A) = H(S) - \sum_{v} \frac{|S_v|}{|S|} H(S_v)
\]

\(S_v\) é o subconjunto em que o atributo \(A\) vale \(v\).

### Atributo `faixa_prazo`

| Valor | Pedidos | Peso \(\|S_v\|/\|S\|\) | Classes nesse grupo | Entropia \(H(S_v)\) | Peso × entropia |
|---|---|---|---|---|---|
| `curto` | 12.794 | 0,144787 | alta 10.041, media 2.753 | 0,751266 | 0,108774 |
| `medio` | 39.308 | 0,444842 | baixa 16.742, media 22.566 | 0,984106 | 0,437772 |
| `longo` | 36.262 | 0,410371 | baixa 36.262 | 0,000000 | 0,000000 |

Entropia restante = 0,108774 + 0,437772 + 0 = **0,546546**

\[
Ganho(S, \text{faixa\_prazo}) = 1{,}315505 - 0{,}546546 = 0{,}768959
\]

O prazo longo já é uma folha: os 36.262 pedidos são `baixa`, então a entropia desse ramo é zero.

### Atributo `faixa_distancia`

| Valor | Pedidos | Peso | Classes nesse grupo | Entropia | Peso × entropia |
|---|---|---|---|---|---|
| `mesma_cidade` | 4.535 | 0,051322 | baixa 1.782, media 2.753 | 0,966673 | 0,049612 |
| `mesmo_estado` | 27.279 | 0,308712 | baixa 18.668, alta 8.611 | 0,899604 | 0,277658 |
| `outro_estado` | 56.550 | 0,639967 | baixa 32.554, media 22.566, alta 1.430 | 1,121675 | 0,717894 |

Entropia restante = **1,045164**

\[
Ganho(S, \text{faixa\_distancia}) = 1{,}315505 - 1{,}045164 = 0{,}270341
\]

### Atributo mais relevante

| Atributo | Ganho |
|---|---|
| `faixa_prazo` | **0,768959** |
| `faixa_distancia` | 0,270341 |

A raiz da árvore é `faixa_prazo`.

## Segunda divisão

Depois da raiz, o prazo sai da lista de atributos. Resta `faixa_distancia`.

No ramo `longo` o algoritmo para na hora. A entropia é 0 e a folha é `baixa`.

No ramo `curto` ainda há mistura (10.041 `alta` e 2.753 `media`). A entropia desse ramo é 0,751266. Separar pela distância zera a entropia, então o ganho nesse nó é o próprio 0,751266.

| Distância dentro de `curto` | Pedidos | Prioridade |
|---|---|---|
| `mesma_cidade` | 2.753 | `media` |
| `mesmo_estado` | 8.611 | `alta` |
| `outro_estado` | 1.430 | `alta` |

No ramo `medio` a entropia é 0,984106 (16.742 `baixa` e 22.566 `media`). A distância também zera essa entropia, com ganho 0,984106.

| Distância dentro de `medio` | Pedidos | Prioridade |
|---|---|---|
| `mesma_cidade` | 1.474 | `baixa` |
| `mesmo_estado` | 15.268 | `baixa` |
| `outro_estado` | 22.566 | `media` |

## Árvore resultante

```text
faixa_prazo (ganho 0,768959)
  curto:
    faixa_distancia (ganho 0,751266)
      mesma_cidade:  media
      mesmo_estado:  alta
      outro_estado:  alta
  longo:
    baixa
  medio:
    faixa_distancia (ganho 0,984106)
      mesma_cidade:  baixa
      mesmo_estado:  baixa
      outro_estado:  media
```

A mesma árvore está em `resultados/arvore.txt` e, em JSON, em `resultados/arvore.json`. As contas deste documento estão em `resultados/calculos.txt`.

## Regras extraídas

1. Se `faixa_prazo = curto` e `faixa_distancia = mesma_cidade`, então prioridade = `media`.
2. Se `faixa_prazo = curto` e `faixa_distancia = mesmo_estado`, então prioridade = `alta`.
3. Se `faixa_prazo = curto` e `faixa_distancia = outro_estado`, então prioridade = `alta`.
4. Se `faixa_prazo = longo`, então prioridade = `baixa`.
5. Se `faixa_prazo = medio` e `faixa_distancia = mesma_cidade`, então prioridade = `baixa`.
6. Se `faixa_prazo = medio` e `faixa_distancia = mesmo_estado`, então prioridade = `baixa`.
7. Se `faixa_prazo = medio` e `faixa_distancia = outro_estado`, então prioridade = `media`.

## Como um pedido é classificado

A classificação desce a árvore a partir da raiz. Um pedido de teste real, `53cdb2fc8bc7dce0b6741e2150273451`, tem prazo `medio` e distância `outro_estado`:

1. A raiz lê `faixa_prazo` e segue o ramo `medio`.
2. Esse ramo lê `faixa_distancia` e segue `outro_estado`.
3. A folha responde `media`.

O pedido não precisa trazer a prioridade. Bastam as duas faixas. Se aparecer uma combinação que a árvore não viu, a resposta é a classe majoritária do nó em que a descida parou. No teste isso não aconteceu.

## Conferência com o conjunto de teste

`src/classificacao/classificar_teste.py` aplica a árvore aos 9.835 pedidos de `testes/registros/teste_classificacao.csv`. Esses pedidos não entraram no cálculo de entropia nem de ganho.

| Resultado | Quantidade |
|---|---|
| Testados | 9.835 |
| Acertos | 9.835 |
| Erros | 0 |

O acerto completo é o comportamento esperado desta árvore. O rótulo de teste foi gerado pela mesma política, e os dois atributos usados na política estão na árvore. O teste verifica que registros novos, ausentes do treinamento, recebem a prioridade da regra aprendida. As respostas estão em `resultados/predicoes_teste.csv`.

## Onde cada parte fica

| Caminho | Função |
|---|---|
| `src/preparacao/politica.py` | Faixas de prazo e distância e a política de prioridade |
| `src/preparacao/preparar_classificacao.py` | Monta as tabelas de treino e de teste |
| `src/id3/id3.py` | Entropia, ganho de informação, construção do ID3 e classificação de um registro |
| `src/id3/construir_arvore.py` | Treina com o CSV de treino e grava cálculos, árvore e regras |
| `src/classificacao/classificar_teste.py` | Classifica o CSV de teste |
| `data/processado/treino_classificacao.csv` | Base usada no treinamento |
| `testes/registros/teste_classificacao.csv` | Base usada só na conferência |
| `resultados/` | Entropia, ganhos, árvore, regras e predições |

## Como repetir o treinamento

Na raiz do projeto:

```text
python src/preparacao/preparar_classificacao.py
python src/id3/construir_arvore.py
python src/classificacao/classificar_teste.py
```

O primeiro comando recria as tabelas e o rótulo. O segundo recalcula entropia e ganho e regrava a árvore. O terceiro classifica o teste.
