"""Ordenacao por Heap Sort.

Constroi um heap binario (max-heap para ordem crescente e min-heap para ordem
decrescente) e extrai repetidamente a raiz para o final do vetor.
Complexidade temporal O(n log n) em todos os casos e espaco auxiliar O(1).
"""


def _ajustar_heap(dados, tamanho, raiz, chave, reverso):
    comparacoes = 0
    trocas = 0
    atual = raiz

    while True:
        esquerda = 2 * atual + 1
        direita = esquerda + 1
        escolhido = atual

        if esquerda < tamanho:
            comparacoes += 1
            valor_esq = dados[esquerda][chave]
            valor_esc = dados[escolhido][chave]
            if (valor_esq < valor_esc) if reverso else (valor_esq > valor_esc):
                escolhido = esquerda

        if direita < tamanho:
            comparacoes += 1
            valor_dir = dados[direita][chave]
            valor_esc = dados[escolhido][chave]
            if (valor_dir < valor_esc) if reverso else (valor_dir > valor_esc):
                escolhido = direita

        if escolhido == atual:
            break

        dados[atual], dados[escolhido] = dados[escolhido], dados[atual]
        trocas += 1
        atual = escolhido

    return comparacoes, trocas


def heap_sort(registros, chave="preco_medio", reverso=False):
    dados = list(registros)
    tamanho = len(dados)
    comparacoes = 0
    trocas = 0

    for indice in range(tamanho // 2 - 1, -1, -1):
        comp, troc = _ajustar_heap(dados, tamanho, indice, chave, reverso)
        comparacoes += comp
        trocas += troc

    for fim in range(tamanho - 1, 0, -1):
        dados[0], dados[fim] = dados[fim], dados[0]
        trocas += 1
        comp, troc = _ajustar_heap(dados, fim, 0, chave, reverso)
        comparacoes += comp
        trocas += troc

    return {
        "dados": dados,
        "operacoes": {
            "comparacoes": comparacoes,
            "trocas": trocas,
        },
    }
