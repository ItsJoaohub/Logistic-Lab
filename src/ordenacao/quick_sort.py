"""Ordenacao por Quick Sort.

Utiliza particionamento de Lomuto com pivo fixo no ultimo elemento e pilha
explicita para evitar estouro de recursao nos casos degenerados (dados ja
ordenados ou em ordem inversa).
Complexidade temporal media O(n log n) e pior caso O(n^2).
"""


def _particionar(dados, inicio, fim, chave, reverso):
    valor_pivo = dados[fim][chave]
    indice_menor = inicio - 1
    comparacoes = 0
    trocas = 0

    if not reverso:
        for atual in range(inicio, fim):
            comparacoes += 1
            if dados[atual][chave] <= valor_pivo:
                indice_menor += 1
                if indice_menor != atual:
                    dados[indice_menor], dados[atual] = (
                        dados[atual],
                        dados[indice_menor],
                    )
                    trocas += 1
    else:
        for atual in range(inicio, fim):
            comparacoes += 1
            if dados[atual][chave] >= valor_pivo:
                indice_menor += 1
                if indice_menor != atual:
                    dados[indice_menor], dados[atual] = (
                        dados[atual],
                        dados[indice_menor],
                    )
                    trocas += 1

    posicao_pivo = indice_menor + 1
    if posicao_pivo != fim:
        dados[posicao_pivo], dados[fim] = dados[fim], dados[posicao_pivo]
        trocas += 1

    return posicao_pivo, comparacoes, trocas


def quick_sort(registros, chave="preco_medio", reverso=False):
    dados = list(registros)
    tamanho = len(dados)
    comparacoes = 0
    trocas = 0

    if tamanho > 1:
        pilha = [(0, tamanho - 1)]
        while pilha:
            inicio, fim = pilha.pop()
            if inicio >= fim:
                continue

            pivo, comp, troc = _particionar(dados, inicio, fim, chave, reverso)
            comparacoes += comp
            trocas += troc

            tam_esquerda = pivo - 1 - inicio
            tam_direita = fim - (pivo + 1)

            # Empilha o maior subvetor primeiro para limitar a pilha a O(log n).
            if tam_esquerda > tam_direita:
                if inicio < pivo - 1:
                    pilha.append((inicio, pivo - 1))
                if pivo + 1 < fim:
                    pilha.append((pivo + 1, fim))
            else:
                if pivo + 1 < fim:
                    pilha.append((pivo + 1, fim))
                if inicio < pivo - 1:
                    pilha.append((inicio, pivo - 1))

    return {
        "dados": dados,
        "operacoes": {
            "comparacoes": comparacoes,
            "trocas": trocas,
        },
    }
