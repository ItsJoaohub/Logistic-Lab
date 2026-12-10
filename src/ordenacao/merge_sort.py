"""Ordenacao por Merge Sort.

Aplica divisao e conquista, dividindo a lista ao meio recursivamente e
intercalando as metades ja ordenadas. E estavel, mantem complexidade temporal
O(n log n) em todos os casos e usa espaco auxiliar O(n).
"""


def _intercalar(esquerda, direita, chave, reverso):
    resultado = []
    indice_esq = 0
    indice_dir = 0
    tam_esq = len(esquerda)
    tam_dir = len(direita)
    comparacoes = 0
    movimentacoes = 0

    if not reverso:
        while indice_esq < tam_esq and indice_dir < tam_dir:
            comparacoes += 1
            if esquerda[indice_esq][chave] <= direita[indice_dir][chave]:
                resultado.append(esquerda[indice_esq])
                indice_esq += 1
            else:
                resultado.append(direita[indice_dir])
                indice_dir += 1
            movimentacoes += 1
    else:
        while indice_esq < tam_esq and indice_dir < tam_dir:
            comparacoes += 1
            if esquerda[indice_esq][chave] >= direita[indice_dir][chave]:
                resultado.append(esquerda[indice_esq])
                indice_esq += 1
            else:
                resultado.append(direita[indice_dir])
                indice_dir += 1
            movimentacoes += 1

    while indice_esq < tam_esq:
        resultado.append(esquerda[indice_esq])
        indice_esq += 1
        movimentacoes += 1

    while indice_dir < tam_dir:
        resultado.append(direita[indice_dir])
        indice_dir += 1
        movimentacoes += 1

    return resultado, comparacoes, movimentacoes


def _ordenar_recursivo(dados, chave, reverso):
    tamanho = len(dados)
    if tamanho <= 1:
        return list(dados), 0, 0

    meio = tamanho // 2
    esquerda, comp_esq, mov_esq = _ordenar_recursivo(
        dados[:meio], chave, reverso
    )
    direita, comp_dir, mov_dir = _ordenar_recursivo(
        dados[meio:], chave, reverso
    )
    intercalado, comp_merge, mov_merge = _intercalar(
        esquerda, direita, chave, reverso
    )

    return (
        intercalado,
        comp_esq + comp_dir + comp_merge,
        mov_esq + mov_dir + mov_merge,
    )


def merge_sort(registros, chave="preco_medio", reverso=False):
    ordenado, comparacoes, movimentacoes = _ordenar_recursivo(
        registros, chave, reverso
    )
    return {
        "dados": ordenado,
        "operacoes": {
            "comparacoes": comparacoes,
            "movimentacoes": movimentacoes,
        },
    }
