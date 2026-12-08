"""Busca em largura.

Explora o grafo por niveis com uma fila. Nao consulta o peso das arestas:
o caminho ate um cliente e o que tem menos trechos, nao o mais barato.
"""

from collections import deque

from lista_adjacencia import caminho_ate


def buscar_em_largura(grafo, origem):
    fila = deque([origem])
    visitados = {origem}
    pai = {origem: None}
    nivel = {origem: 0}
    ordem = []
    operacoes = {
        "enfileiramentos": 1,
        "desenfileiramentos": 0,
        "arestas_inspecionadas": 0,
    }

    while fila:
        atual = fila.popleft()
        operacoes["desenfileiramentos"] += 1
        ordem.append(atual)
        for aresta in grafo.adjacencia[atual]:
            operacoes["arestas_inspecionadas"] += 1
            if aresta.destino in visitados:
                continue
            visitados.add(aresta.destino)
            pai[aresta.destino] = atual
            nivel[aresta.destino] = nivel[atual] + 1
            fila.append(aresta.destino)
            operacoes["enfileiramentos"] += 1

    return {
        "ordem": ordem,
        "pai": pai,
        "nivel": nivel,
        "operacoes": operacoes,
    }


def caminho_bfs(resultado, destino):
    return caminho_ate(resultado["pai"], destino)
