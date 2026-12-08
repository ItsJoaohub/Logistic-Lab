"""Executa BFS, DFS e Dijkstra no grafo de um vendedor e compara os caminhos.

BFS e DFS exploram a estrutura. Dijkstra calcula caminho de menor custo.
Os tres partem do mesmo vertice, o vendedor, e sao comparados no mesmo cliente.
"""

import csv
from collections import defaultdict
from pathlib import Path

from bfs import buscar_em_largura, caminho_bfs
from dfs import buscar_em_profundidade, caminho_dfs
from dijkstra import caminho_dijkstra, dijkstra
from lista_adjacencia import custo_do_caminho
from montar_grafo import VENDEDOR_PADRAO, carregar_grafo, montar

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "resultados" / "grafos"
CASO = RAIZ / "testes" / "grafos" / "caso_rota.csv"


def _formatar_caminho(grafo, caminho):
    return " -> ".join(grafo.rotulo(vertice) for vertice in caminho)


def _total(operacoes):
    return sum(operacoes.values())


def _escolher_destino(grafo, busca_largura, busca_profundidade, menor_custo):
    """Cliente baixa em que BFS, DFS e Dijkstra acham caminhos diferentes."""
    for id_vertice, dados in grafo.vertices.items():
        if dados["tipo"] != "cliente" or dados["prioridade"] != "baixa":
            continue
        caminho_largura = caminho_bfs(busca_largura, id_vertice)
        caminho_profundidade = caminho_dfs(busca_profundidade, id_vertice)
        caminho_custo = caminho_dijkstra(menor_custo, id_vertice)
        if (
            caminho_largura != caminho_custo
            and caminho_profundidade != caminho_largura
            and caminho_profundidade != caminho_custo
        ):
            return id_vertice
    for id_vertice, dados in grafo.vertices.items():
        if dados["tipo"] == "cliente":
            return id_vertice
    return None


def _linhas_caminho(grafo, titulo, caminho):
    return [
        titulo,
        f"  paradas: {len(caminho) - 1}",
        f"  custo de prioridade: {custo_do_caminho(grafo, caminho)}",
        f"  percurso: {_formatar_caminho(grafo, caminho)}",
        "",
    ]


def _texto(grafo, origem, destino, busca_largura, busca_profundidade, menor_custo):
    niveis = defaultdict(list)
    for vertice, nivel in busca_largura["nivel"].items():
        niveis[nivel].append(vertice)

    linhas = [
        "Grafo de distribuicao de um vendedor",
        f"Vendedor: {VENDEDOR_PADRAO}",
        f"Origem: {grafo.rotulo(origem)}",
        f"Vertices: {len(grafo.vertices)} (1 vendedor + {len(grafo.vertices) - 1} clientes)",
        f"Arestas nao direcionadas: {sum(len(v) for v in grafo.adjacencia.values()) // 2}",
        "",
        "Peso",
        "  Unico custo da aresta: prioridade.",
        "  alta = 1, media = 5, baixa = 12.",
        "  Do vendedor ate o cliente, o custo e o valor desse cliente.",
        "  Entre dois clientes, o custo e o menor dos dois valores.",
        "  Custo menor significa entrega mais urgente.",
        "",
        "Busca em largura (fila, sem olhar peso)",
        f"  Operacoes: {_total(busca_largura['operacoes'])} {busca_largura['operacoes']}",
    ]
    for nivel in sorted(niveis):
        linhas.append(f"  Nivel {nivel}: {len(niveis[nivel])} vertice(s)")
    linhas.extend(
        [
            "",
            "Busca em profundidade (recursao, sem olhar peso)",
            f"  Operacoes: {_total(busca_profundidade['operacoes'])} {busca_profundidade['operacoes']}",
            "  Ordem de visitacao:",
        ]
    )
    for indice, vertice in enumerate(busca_profundidade["ordem"], start=1):
        linhas.append(f"    {indice}. {grafo.rotulo(vertice)}")
    linhas.extend(
        [
            "",
            "Dijkstra (menor custo de prioridade)",
            f"  Operacoes: {_total(menor_custo['operacoes'])} {menor_custo['operacoes']}",
            "",
            f"Cliente usado na comparacao: {grafo.rotulo(destino)}",
            "",
        ]
    )
    linhas.extend(
        _linhas_caminho(grafo, "Caminho da BFS (menos arestas)", caminho_bfs(busca_largura, destino))
    )
    linhas.extend(
        _linhas_caminho(
            grafo,
            "Caminho da DFS (ramo percorrido primeiro)",
            caminho_dfs(busca_profundidade, destino),
        )
    )
    linhas.extend(
        _linhas_caminho(
            grafo,
            "Caminho do Dijkstra (menor prioridade)",
            caminho_dijkstra(menor_custo, destino),
        )
    )
    linhas.append(f"  Custo acumulado: {int(menor_custo['custo'][destino])}")
    linhas.extend(
        [
            "",
            "Leitura",
            "  BFS e DFS nao usam o peso. A BFS segue a aresta direta.",
            "  A DFS desce o primeiro ramo, e o caminho fica longo.",
            "  O Dijkstra soma a prioridade e desvia por uma entrega alta",
            "  quando isso custa menos do que ir direto a uma entrega baixa.",
        ]
    )
    return "\n".join(linhas) + "\n"


def main():
    montar(VENDEDOR_PADRAO)
    grafo = carregar_grafo()
    origem = f"vendedor:{VENDEDOR_PADRAO}"
    busca_largura = buscar_em_largura(grafo, origem)
    busca_profundidade = buscar_em_profundidade(grafo, origem)
    menor_custo = dijkstra(grafo, origem)
    destino = _escolher_destino(grafo, busca_largura, busca_profundidade, menor_custo)
    texto = _texto(
        grafo,
        origem,
        destino,
        busca_largura,
        busca_profundidade,
        menor_custo,
    )
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    (RESULTADOS / "comparacao.txt").write_text(texto, encoding="utf-8")
    CASO.parent.mkdir(parents=True, exist_ok=True)
    with CASO.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write('"id_vendedor","origem","destino"\n')
        escritor = csv.writer(arquivo, lineterminator="\n")
        escritor.writerow([VENDEDOR_PADRAO, origem, destino])
    print(texto)


if __name__ == "__main__":
    main()
