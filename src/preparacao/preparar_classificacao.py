"""Monta a tabela categorica usada pelo ID3.

Le os pedidos de treino e de teste, calcula prazo e distancia e grava a
prioridade definida em politica.py. O teste recebe rotulo só para conferencia.
A arvore e construida exclusivamente com o arquivo de treino.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from politica import (
    classificar_prioridade,
    faixa_da_distancia,
    faixa_do_prazo,
    prazo_em_dias,
)

ENTRADA = RAIZ / "data" / "input"
TREINO = RAIZ / "data" / "processado" / "pedidos_treino.csv"
TESTE = RAIZ / "testes" / "registros" / "pedidos_teste.csv"
TREINO_CLASSIFICACAO = RAIZ / "data" / "processado" / "treino_classificacao.csv"
TESTE_CLASSIFICACAO = RAIZ / "testes" / "registros" / "teste_classificacao.csv"

COLUNAS = [
    "id_pedido",
    "prazo_dias",
    "faixa_prazo",
    "faixa_distancia",
    "classificacao_prioridade",
]


def carregar_csv(caminho):
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def locais_dos_vendedores():
    clientes = {
        linha["id_cliente"]: linha
        for linha in carregar_csv(ENTRADA / "clientes.csv")
    }
    vendedores = {
        linha["id_vendedor"]: linha
        for linha in carregar_csv(ENTRADA / "vendedores.csv")
    }
    por_pedido = defaultdict(list)
    for item in carregar_csv(ENTRADA / "itens_pedido.csv"):
        vendedor = vendedores.get(item["id_vendedor"])
        if vendedor is None:
            continue
        por_pedido[item["id_pedido"]].append(
            (vendedor["estado_vendedor"], vendedor["cidade_vendedor"])
        )
    return clientes, por_pedido


def linha_classificada(pedido, clientes, por_pedido):
    locais = por_pedido.get(pedido["id_pedido"], [])
    cliente = clientes.get(pedido["id_cliente"])
    if cliente is None or not locais:
        return None
    dias = prazo_em_dias(pedido["data_hora_compra"], pedido["data_estimada_entrega"])
    if dias <= 0:
        return None
    prazo = faixa_do_prazo(dias)
    distancia = faixa_da_distancia(
        cliente["estado_cliente"],
        cliente["cidade_cliente"],
        locais,
    )
    return {
        "id_pedido": pedido["id_pedido"],
        "prazo_dias": str(dias),
        "faixa_prazo": prazo,
        "faixa_distancia": distancia,
        "classificacao_prioridade": classificar_prioridade(prazo, distancia),
    }


def gravar(caminho, linhas):
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{coluna}"' for coluna in COLUNAS) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        escritor.writerows(linhas)


def atualizar_prioridade(caminho, por_id):
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        campos = list(leitor.fieldnames)
        pedidos = list(leitor)
    for pedido in pedidos:
        classe = por_id.get(pedido["id_pedido"])
        if classe is not None:
            pedido["classificacao_prioridade"] = classe
    with caminho.open("w", newline="", encoding="utf-8") as arquivo:
        arquivo.write(",".join(f'"{coluna}"' for coluna in campos) + "\n")
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos,
            lineterminator="\n",
            quoting=csv.QUOTE_MINIMAL,
        )
        escritor.writerows(pedidos)


def preparar(caminho_pedidos, caminho_saida):
    clientes, por_pedido = locais_dos_vendedores()
    classificados = []
    ignorados = 0
    for pedido in carregar_csv(caminho_pedidos):
        linha = linha_classificada(pedido, clientes, por_pedido)
        if linha is None:
            ignorados += 1
            continue
        classificados.append(linha)
    gravar(caminho_saida, classificados)
    atualizar_prioridade(
        caminho_pedidos,
        {linha["id_pedido"]: linha["classificacao_prioridade"] for linha in classificados},
    )
    return classificados, ignorados


def resumir(nome, linhas, ignorados):
    print(f"{nome}: {len(linhas)} registros, {ignorados} ignorados")
    print("  prioridade", dict(Counter(linha["classificacao_prioridade"] for linha in linhas)))
    print("  prazo", dict(Counter(linha["faixa_prazo"] for linha in linhas)))
    print("  distancia", dict(Counter(linha["faixa_distancia"] for linha in linhas)))


def main():
    treino, ignorados_treino = preparar(TREINO, TREINO_CLASSIFICACAO)
    teste, ignorados_teste = preparar(TESTE, TESTE_CLASSIFICACAO)
    resumir("treino", treino, ignorados_treino)
    resumir("teste", teste, ignorados_teste)


if __name__ == "__main__":
    main()
