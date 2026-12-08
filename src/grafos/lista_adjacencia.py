"""Lista de adjacencia do grafo de entregas.

Cada vertice guarda os vizinhos e o custo da aresta, que e a prioridade.
Os dois sentidos sao gravados porque o percurso pode ser lido nos dois caminhos.
"""


class Aresta:
    def __init__(self, destino, custo):
        self.destino = destino
        self.custo = custo


class Grafo:
    def __init__(self):
        self.vertices = {}
        self.adjacencia = {}

    def adicionar_vertice(self, id_vertice, **dados):
        self.vertices[id_vertice] = dados
        self.adjacencia.setdefault(id_vertice, [])

    def adicionar_aresta(self, origem, destino, custo):
        self.adjacencia[origem].append(Aresta(destino, custo))
        self.adjacencia[destino].append(Aresta(origem, custo))

    def ordenar_adjacencia(self):
        for vizinhos in self.adjacencia.values():
            vizinhos.sort(key=lambda aresta: aresta.destino)

    def rotulo(self, id_vertice):
        dados = self.vertices[id_vertice]
        if dados["tipo"] == "vendedor":
            return f"{dados['cidade']}/{dados['estado']} (vendedor)"
        return (
            f"{dados['cidade']}/{dados['estado']} "
            f"({dados['prioridade']})"
        )


def caminho_ate(pai, destino):
    if destino not in pai:
        return []
    trecho = []
    atual = destino
    while atual is not None:
        trecho.append(atual)
        atual = pai[atual]
    trecho.reverse()
    return trecho


def custo_do_caminho(grafo, caminho):
    total = 0
    for origem, destino in zip(caminho, caminho[1:]):
        for aresta in grafo.adjacencia[origem]:
            if aresta.destino == destino:
                total += aresta.custo
                break
    return total
