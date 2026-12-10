"""Executa a ordenacao dos produtos e os experimentos do Modulo 4.

Ordena o catalogo consolidado (mais baratos -> mais caros e mais caros -> mais
baratos) usando Heap Sort, Quick Sort e Merge Sort implementados do zero e
executa a bateria obrigatoria de experimentos (100, 500, 1.000, 5.000 e 10.000
registros nos cenarios aleatorio, ordenado e inverso).
"""

import csv
import random
import sys
import time
import tracemalloc
from pathlib import Path

DIR_ATUAL = Path(__file__).resolve().parent
if str(DIR_ATUAL) not in sys.path:
    sys.path.insert(0, str(DIR_ATUAL))

from heap_sort import heap_sort
from merge_sort import merge_sort
from preparar_produtos import COLUNAS as COLUNAS_PRODUTOS
from preparar_produtos import carregar_produtos, preparar
from quick_sort import quick_sort

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "resultados" / "ordenacao"

CHAVE_PADRAO = "preco_medio"
TAMANHOS_EXPERIMENTO = (100, 500, 1000, 5000, 10000)
SEMENTE = 42

ALGORITMOS = (
    ("Heap Sort", heap_sort, "trocas"),
    ("Quick Sort", quick_sort, "trocas"),
    ("Merge Sort", merge_sort, "movimentacoes"),
)

COLUNAS_EXPERIMENTOS = [
    "tamanho",
    "cenario",
    "algoritmo",
    "tempo_ms",
    "comparacoes",
    "tipo_movimentacao",
    "trocas_ou_movimentacoes",
    "memoria_pico_kb",
    "ordenado_corretamente",
]


def _esta_ordenado(dados, chave=CHAVE_PADRAO, reverso=False):
    for indice in range(len(dados) - 1):
        atual = dados[indice][chave]
        proximo = dados[indice + 1][chave]
        if reverso:
            if atual < proximo:
                return False
        else:
            if atual > proximo:
                return False
    return True


def _medir_execucao(funcao, dados, chave=CHAVE_PADRAO, reverso=False):
    inicio = time.perf_counter()
    resultado = funcao(dados, chave=chave, reverso=reverso)
    tempo_ms = (time.perf_counter() - inicio) * 1000.0

    tracemalloc.start()
    funcao(dados, chave=chave, reverso=reverso)
    _, pico_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return resultado, tempo_ms, pico_bytes / 1024.0


def _gravar_produtos_ordenados(caminho, registros):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{coluna}"' for coluna in COLUNAS_PRODUTOS) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS_PRODUTOS,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        for registro in registros:
            escritor.writerow(
                {
                    "id_produto": registro["id_produto"],
                    "id_categoria": registro["id_categoria"],
                    "categoria": registro["categoria"],
                    "preco_medio": f"{registro['preco_medio']:.2f}",
                    "frete_medio": f"{registro['frete_medio']:.2f}",
                    "quantidade_vendida": str(registro["quantidade_vendida"]),
                }
            )


def _gravar_experimentos(caminho, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(
            ",".join(f'"{coluna}"' for coluna in COLUNAS_EXPERIMENTOS) + "\n"
        )
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS_EXPERIMENTOS,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        escritor.writerows(linhas)


def ordenar_catalogo_completo(produtos):
    resumo = {"crescente": [], "decrescente": []}
    saidas_referencia = {}

    for sentido, reverso in (("crescente", False), ("decrescente", True)):
        sequencia_referencia = None
        for nome, funcao, tipo_mov in ALGORITMOS:
            inicio = time.perf_counter()
            resultado = funcao(produtos, chave=CHAVE_PADRAO, reverso=reverso)
            tempo_ms = (time.perf_counter() - inicio) * 1000.0
            dados_ordenados = resultado["dados"]
            valido = _esta_ordenado(
                dados_ordenados, chave=CHAVE_PADRAO, reverso=reverso
            )
            if not valido:
                raise AssertionError(
                    f"{nome} falhou na validacao de ordenacao ({sentido})."
                )

            precos = [item[CHAVE_PADRAO] for item in dados_ordenados]
            if sequencia_referencia is None:
                sequencia_referencia = precos
                saidas_referencia[sentido] = dados_ordenados
            elif precos != sequencia_referencia:
                raise AssertionError(
                    f"{nome} produziu sequencia de precos diferente ({sentido})."
                )

            operacoes = resultado["operacoes"]
            resumo[sentido].append(
                {
                    "algoritmo": nome,
                    "tempo_ms": tempo_ms,
                    "comparacoes": operacoes["comparacoes"],
                    "tipo_movimentacao": tipo_mov,
                    "movimentacoes": operacoes[tipo_mov],
                }
            )

    _gravar_produtos_ordenados(
        RESULTADOS / "produtos_mais_baratos.csv",
        saidas_referencia["crescente"],
    )
    _gravar_produtos_ordenados(
        RESULTADOS / "produtos_mais_caros.csv",
        saidas_referencia["decrescente"],
    )
    return resumo, saidas_referencia


def executar_experimentos(produtos):
    gerador = random.Random(SEMENTE)
    linhas = []

    for tamanho in TAMANHOS_EXPERIMENTO:
        amostra_aleatoria = gerador.sample(produtos, tamanho)
        amostra_ordenada = merge_sort(
            amostra_aleatoria, chave=CHAVE_PADRAO, reverso=False
        )["dados"]
        amostra_inversa = merge_sort(
            amostra_aleatoria, chave=CHAVE_PADRAO, reverso=True
        )["dados"]

        cenarios = (
            ("aleatorio", amostra_aleatoria),
            ("ordenado", amostra_ordenada),
            ("inverso", amostra_inversa),
        )

        for nome_cenario, dados_entrada in cenarios:
            for nome_algoritmo, funcao, tipo_mov in ALGORITMOS:
                resultado, tempo_ms, memoria_pico_kb = _medir_execucao(
                    funcao, dados_entrada, chave=CHAVE_PADRAO, reverso=False
                )
                valido = _esta_ordenado(
                    resultado["dados"], chave=CHAVE_PADRAO, reverso=False
                )
                if not valido:
                    raise AssertionError(
                        f"{nome_algoritmo} falhou no cenario {nome_cenario} (n={tamanho})."
                    )

                operacoes = resultado["operacoes"]
                linhas.append(
                    {
                        "tamanho": tamanho,
                        "cenario": nome_cenario,
                        "algoritmo": nome_algoritmo,
                        "tempo_ms": f"{tempo_ms:.3f}",
                        "comparacoes": operacoes["comparacoes"],
                        "tipo_movimentacao": tipo_mov,
                        "trocas_ou_movimentacoes": operacoes[tipo_mov],
                        "memoria_pico_kb": f"{memoria_pico_kb:.2f}",
                        "ordenado_corretamente": "sim" if valido else "nao",
                    }
                )

    _gravar_experimentos(RESULTADOS / "experimentos.csv", linhas)
    return linhas


def _formatar_top(titulo, registros, limite=10):
    linhas = [titulo]
    for posicao, item in enumerate(registros[:limite], start=1):
        linhas.append(
            f"  {posicao:>2}. R$ {item['preco_medio']:>8.2f} | "
            f"{item['categoria']:<32} | qtd={item['quantidade_vendida']:<4} | "
            f"id={item['id_produto']}"
        )
    linhas.append("")
    return linhas


def _montar_texto(produtos, resumo_catalogo, saidas_catalogo, linhas_experimentos):
    mais_baratos = saidas_catalogo["crescente"]
    mais_caros = saidas_catalogo["decrescente"]

    linhas = [
        "Modulo 4 - Ordenacao de Produtos por Preco Medio",
        "Base consolidada: data/processado/produtos_ordenacao.csv",
        f"Total de produtos disponiveis: {len(produtos)}",
        f"Menor preco medio: R$ {mais_baratos[0]['preco_medio']:.2f}",
        f"Maior preco medio: R$ {mais_caros[0]['preco_medio']:.2f}",
        "",
        "Ordenacao do catalogo completo (32.951 produtos)",
        "Validacao: Heap Sort, Quick Sort e Merge Sort produziram sequencias",
        "de precos identicas nos dois sentidos (crescente e decrescente).",
        "",
    ]

    for titulo, chave_sentido in (
        ("Mais baratos -> Mais caros (crescente)", "crescente"),
        ("Mais caros -> Mais baratos (decrescente)", "decrescente"),
    ):
        linhas.append(titulo)
        for item in resumo_catalogo[chave_sentido]:
            linhas.append(
                f"  {item['algoritmo']:<11} | tempo: {item['tempo_ms']:>8.2f} ms | "
                f"comparacoes: {item['comparacoes']:>9} | "
                f"{item['tipo_movimentacao']}: {item['movimentacoes']:>9}"
            )
        linhas.append("")

    linhas.extend(_formatar_top("Top 10 produtos mais baratos", mais_baratos))
    linhas.extend(_formatar_top("Top 10 produtos mais caros", mais_caros))

    linhas.extend(
        [
            "Experimentos comparativos (chave: preco_medio, ordem crescente)",
            f"Semente de amostragem: {SEMENTE}",
            "Nota: Quick Sort usa pivo fixo no ultimo elemento (Lomuto iterativo),",
            "evidenciando a degradacao O(n^2) em entradas ja ordenadas ou inversas.",
            "",
        ]
    )

    titulos_cenarios = (
        ("aleatorio", "Cenario 1: Dados aleatorios"),
        ("ordenado", "Cenario 2: Dados previamente ordenados (crescente)"),
        ("inverso", "Cenario 3: Dados em ordem inversa (decrescente)"),
    )
    for codigo_cenario, titulo_cenario in titulos_cenarios:
        linhas.append(titulo_cenario)
        linhas.append(
            f"  {'N':>6} | {'Algoritmo':<11} | {'Tempo (ms)':>11} | "
            f"{'Comparacoes':>12} | {'Trocas/Mov.':>12} | {'Mem. pico (KB)':>14}"
        )
        linhas.append("  " + "-" * 80)
        for linha in linhas_experimentos:
            if linha["cenario"] != codigo_cenario:
                continue
            linhas.append(
                f"  {linha['tamanho']:>6} | {linha['algoritmo']:<11} | "
                f"{float(linha['tempo_ms']):>11.3f} | "
                f"{linha['comparacoes']:>12} | "
                f"{linha['trocas_ou_movimentacoes']:>12} | "
                f"{float(linha['memoria_pico_kb']):>14.2f}"
            )
        linhas.append("")

    return "\n".join(linhas)


def main():
    preparar()
    produtos = carregar_produtos()
    resumo_catalogo, saidas_catalogo = ordenar_catalogo_completo(produtos)
    linhas_experimentos = executar_experimentos(produtos)

    RESULTADOS.mkdir(parents=True, exist_ok=True)
    texto = _montar_texto(
        produtos, resumo_catalogo, saidas_catalogo, linhas_experimentos
    )
    (RESULTADOS / "comparacao.txt").write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
