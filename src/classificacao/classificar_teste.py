"""Classifica os pedidos de teste com a arvore gravada em resultados/arvore.json.

Esses pedidos nao entram na construcao da arvore. O rotulo do arquivo de teste
serve apenas para comparar a resposta da arvore com a prioridade esperada.
"""

import csv
import json
import sys
from pathlib import Path

PASTA_ID3 = Path(__file__).resolve().parents[1] / "id3"
if str(PASTA_ID3) not in sys.path:
    sys.path.insert(0, str(PASTA_ID3))

from id3 import classificar, no_de_dict

RAIZ = Path(__file__).resolve().parents[2]
TESTE = RAIZ / "testes" / "registros" / "teste_classificacao.csv"
ARVORE = RAIZ / "resultados" / "arvore.json"
SAIDA = RAIZ / "resultados" / "predicoes_teste.csv"
ATRIBUTOS = ["faixa_prazo", "faixa_distancia"]


def main():
    arvore = no_de_dict(json.loads(ARVORE.read_text(encoding="utf-8")))
    with TESTE.open(newline="", encoding="utf-8") as arquivo:
        registros = list(csv.DictReader(arquivo))

    acertos = 0
    with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
        campos = ["id_pedido", *ATRIBUTOS, "prioridade_esperada", "prioridade_prevista"]
        arquivo.write(",".join(f'"{campo}"' for campo in campos) + "\n")
        escritor = csv.DictWriter(arquivo, fieldnames=campos, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        for registro in registros:
            prevista = classificar(arvore, registro)
            esperada = registro["classificacao_prioridade"]
            if prevista == esperada:
                acertos += 1
            escritor.writerow(
                {
                    "id_pedido": registro["id_pedido"],
                    "faixa_prazo": registro["faixa_prazo"],
                    "faixa_distancia": registro["faixa_distancia"],
                    "prioridade_esperada": esperada,
                    "prioridade_prevista": prevista,
                }
            )

    print(f"testes: {len(registros)}")
    print(f"acertos: {acertos}")
    print(f"erros: {len(registros) - acertos}")
    print("exemplos:")
    for registro in registros[:5]:
        print(
            registro["id_pedido"],
            registro["faixa_prazo"],
            registro["faixa_distancia"],
            classificar(arvore, registro),
        )


if __name__ == "__main__":
    main()
