"""Busca em profundidade.

Desce um caminho ate nao haver vizinho novo e so entao volta. A recursao
faz o papel da pilha. O caminho encontrado nao e o mais curto nem o de
menor custo: e o ramo que a busca atravessou primeiro.
"""

from lista_adjacencia import caminho_ate


def buscar_em_profundidade(grafo, origem):
    visitados = set()
    pai = {origem: None}
    ordem = []
    operacoes = {
        "chamadas_recursivas": 0,
        "arestas_inspecionadas": 0,
    }

    def visitar(atual):
        operacoes["chamadas_recursivas"] += 1
        visitados.add(atual)
        ordem.append(atual)
        for aresta in grafo.adjacencia[atual]:
            operacoes["arestas_inspecionadas"] += 1
            if aresta.destino in visitados:
                continue
            pai[aresta.destino] = atual
            visitar(aresta.destino)

    visitar(origem)
    return {
        "ordem": ordem,
        "pai": pai,
        "operacoes": operacoes,
    }


def caminho_dfs(resultado, destino):
    return caminho_ate(resultado["pai"], destino)
