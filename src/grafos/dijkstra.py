"""Dijkstra para custos nao negativos.

Escolhe, a cada passo, o vertice ainda nao assentado com menor custo
acumulado e relaxa as arestas que saem dele. O custo e a prioridade.
"""

from lista_adjacencia import caminho_ate


def dijkstra(grafo, origem):
    infinito = float("inf")
    custo = {vertice: infinito for vertice in grafo.vertices}
    custo[origem] = 0.0
    pai = {origem: None}
    assentados = set()
    operacoes = {
        "selecoes_de_minimo": 0,
        "comparacoes_de_minimo": 0,
        "relaxamentos": 0,
    }

    while len(assentados) < len(grafo.vertices):
        atual = None
        menor = infinito
        for vertice, acumulado in custo.items():
            operacoes["comparacoes_de_minimo"] += 1
            if vertice in assentados or acumulado >= menor:
                continue
            menor = acumulado
            atual = vertice
        if atual is None:
            break
        operacoes["selecoes_de_minimo"] += 1
        assentados.add(atual)
        for aresta in grafo.adjacencia[atual]:
            operacoes["relaxamentos"] += 1
            proposto = custo[atual] + aresta.custo
            if proposto < custo[aresta.destino]:
                custo[aresta.destino] = proposto
                pai[aresta.destino] = atual

    return {
        "custo": custo,
        "pai": pai,
        "operacoes": operacoes,
    }


def caminho_dijkstra(resultado, destino):
    return caminho_ate(resultado["pai"], destino)
