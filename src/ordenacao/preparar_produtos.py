"""Consolida o catalogo de produtos com preco medio para o Modulo 4.

Cruza produtos.csv, traducao_categorias_produto.csv e itens_pedido.csv sem
alterar os arquivos originais em data/input/, gravando a tabela pronta em
data/processado/produtos_ordenacao.csv.
"""

import csv
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data" / "input"
SAIDA = RAIZ / "data" / "processado" / "produtos_ordenacao.csv"

COLUNAS = [
    "id_produto",
    "id_categoria",
    "categoria",
    "preco_medio",
    "frete_medio",
    "quantidade_vendida",
]


def _carregar_csv(caminho):
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def _mapa_categorias():
    categorias = {}
    for linha in _carregar_csv(ENTRADA / "traducao_categorias_produto.csv"):
        categorias[linha["id_categoria"].strip()] = linha[
            "nome_categoria_produto"
        ].strip()
    return categorias


def _metricas_por_produto():
    acumulado = defaultdict(lambda: {"preco": 0.0, "frete": 0.0, "qtd": 0})
    for item in _carregar_csv(ENTRADA / "itens_pedido.csv"):
        id_produto = item["id_produto"].strip()
        grupo = acumulado[id_produto]
        grupo["preco"] += float(item["preco"])
        grupo["frete"] += float(item["valor_frete"])
        grupo["qtd"] += 1
    return acumulado


def preparar():
    categorias = _mapa_categorias()
    metricas = _metricas_por_produto()
    produtos = _carregar_csv(ENTRADA / "produtos.csv")

    linhas = []
    for produto in produtos:
        id_produto = produto["id_produto"].strip()
        id_categoria = produto["id_categoria"].strip()
        resumo = metricas.get(id_produto)
        if resumo is None or resumo["qtd"] == 0:
            continue
        quantidade = resumo["qtd"]
        linhas.append(
            {
                "id_produto": id_produto,
                "id_categoria": id_categoria,
                "categoria": categorias.get(id_categoria, "sem_categoria"),
                "preco_medio": f"{resumo['preco'] / quantidade:.2f}",
                "frete_medio": f"{resumo['frete'] / quantidade:.2f}",
                "quantidade_vendida": str(quantidade),
            }
        )

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{coluna}"' for coluna in COLUNAS) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        escritor.writerows(linhas)
    return linhas


def carregar_produtos(caminho=SAIDA):
    if not caminho.exists():
        preparar()
    registros = []
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            registros.append(
                {
                    "id_produto": linha["id_produto"],
                    "id_categoria": linha["id_categoria"],
                    "categoria": linha["categoria"],
                    "preco_medio": float(linha["preco_medio"]),
                    "frete_medio": float(linha["frete_medio"]),
                    "quantidade_vendida": int(linha["quantidade_vendida"]),
                }
            )
    return registros


def main():
    linhas = preparar()
    print(f"Arquivo consolidado gerado em {SAIDA.relative_to(RAIZ)}")
    print(f"Total de produtos com preco medio: {len(linhas)}")


if __name__ == "__main__":
    main()
