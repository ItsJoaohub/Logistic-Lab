"""Monta o grafo de rotas de um vendedor.

Vertices: o vendedor (origem) e cada cliente que recebeu pedido dele.
Arestas: trechos que o vendedor pode percorrer entre a origem e uma entrega
ou de uma entrega para a seguinte.

O unico peso e a prioridade, em numero nao negativo. Quanto menor, mais urgente.
"""

import csv
from collections import defaultdict
from pathlib import Path

from lista_adjacencia import Grafo

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data" / "input"
VERTICES = RAIZ / "data" / "processado" / "grafo" / "vertices.csv"
ARESTAS = RAIZ / "data" / "processado" / "grafo" / "arestas.csv"

VENDEDOR_PADRAO = "6e386f64c84e482f0b9abf960797ee1b"

PESO_PRIORIDADE = {"alta": 1, "media": 5, "baixa": 12}


def _carregar(caminho):
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def _pedidos_classificados():
    pedidos = {}
    for caminho in (
        RAIZ / "data" / "processado" / "pedidos_treino.csv",
        RAIZ / "testes" / "registros" / "pedidos_teste.csv",
    ):
        for linha in _carregar(caminho):
            if linha.get("classificacao_prioridade"):
                pedidos[linha["id_pedido"]] = linha
    return pedidos


def _prioridade_mais_urgente(prioridades):
    ordem = {"alta": 0, "media": 1, "baixa": 2}
    return sorted(prioridades, key=lambda prioridade: ordem[prioridade])[0]


def coletar_clientes(id_vendedor):
    pedidos = _pedidos_classificados()
    clientes = {
        linha["id_cliente"]: linha for linha in _carregar(ENTRADA / "clientes.csv")
    }
    vendedor = {
        linha["id_vendedor"]: linha for linha in _carregar(ENTRADA / "vendedores.csv")
    }[id_vendedor]

    acumulado = defaultdict(lambda: {"prioridades": set(), "locais": []})
    for item in _carregar(ENTRADA / "itens_pedido.csv"):
        if item["id_vendedor"] != id_vendedor:
            continue
        pedido = pedidos.get(item["id_pedido"])
        if pedido is None:
            continue
        cliente = clientes[pedido["id_cliente"]]
        chave = cliente["id_unico_cliente"]
        grupo = acumulado[chave]
        grupo["prioridades"].add(pedido["classificacao_prioridade"])
        grupo["locais"].append(
            (
                cliente["cidade_cliente"].strip().lower(),
                cliente["estado_cliente"].strip(),
            )
        )

    registros = []
    for id_unico, grupo in acumulado.items():
        cidade, estado = grupo["locais"][0]
        registros.append(
            {
                "id_vertice": f"cliente:{id_unico}",
                "tipo": "cliente",
                "id_referencia": id_unico,
                "cidade": cidade,
                "estado": estado,
                "prioridade": _prioridade_mais_urgente(grupo["prioridades"]),
            }
        )
    registros.sort(key=lambda registro: registro["id_vertice"])
    return vendedor, registros


def custo_da_aresta(origem, destino):
    if origem["tipo"] == "vendedor":
        return PESO_PRIORIDADE[destino["prioridade"]]
    if destino["tipo"] == "vendedor":
        return PESO_PRIORIDADE[origem["prioridade"]]
    return min(
        PESO_PRIORIDADE[origem["prioridade"]],
        PESO_PRIORIDADE[destino["prioridade"]],
    )


def montar(id_vendedor=VENDEDOR_PADRAO):
    vendedor, clientes = coletar_clientes(id_vendedor)
    origem = {
        "id_vertice": f"vendedor:{id_vendedor}",
        "tipo": "vendedor",
        "id_referencia": id_vendedor,
        "cidade": vendedor["cidade_vendedor"].strip().lower(),
        "estado": vendedor["estado_vendedor"].strip(),
        "prioridade": "",
    }
    vertices = [origem, *clientes]
    arestas = []
    for indice, primeiro in enumerate(vertices):
        for segundo in vertices[indice + 1 :]:
            arestas.append(
                {
                    "origem": primeiro["id_vertice"],
                    "destino": segundo["id_vertice"],
                    "custo": custo_da_aresta(primeiro, segundo),
                }
            )
    _gravar(vertices, arestas)
    return origem["id_vertice"], vertices, arestas


def _gravar(vertices, arestas):
    VERTICES.parent.mkdir(parents=True, exist_ok=True)
    campos_vertices = [
        "id_vertice",
        "tipo",
        "id_referencia",
        "cidade",
        "estado",
        "prioridade",
    ]
    with VERTICES.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{campo}"' for campo in campos_vertices) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos_vertices,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        escritor.writerows(vertices)

    campos_arestas = ["origem", "destino", "custo"]
    with ARESTAS.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{campo}"' for campo in campos_arestas) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos_arestas,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        for aresta in arestas:
            escritor.writerow(
                {
                    "origem": aresta["origem"],
                    "destino": aresta["destino"],
                    "custo": aresta["custo"],
                }
            )


def carregar_grafo():
    grafo = Grafo()
    with VERTICES.open(newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            grafo.adicionar_vertice(
                linha["id_vertice"],
                tipo=linha["tipo"],
                id_referencia=linha["id_referencia"],
                cidade=linha["cidade"],
                estado=linha["estado"],
                prioridade=linha["prioridade"],
            )
    with ARESTAS.open(newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            grafo.adicionar_aresta(
                linha["origem"],
                linha["destino"],
                int(linha["custo"]),
            )
    grafo.ordenar_adjacencia()
    return grafo
