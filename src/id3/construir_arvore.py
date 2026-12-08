"""Calcula entropia e ganho de informacao e grava a arvore ID3 do treino."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

PASTA = Path(__file__).resolve().parent
if str(PASTA) not in sys.path:
    sys.path.insert(0, str(PASTA))

from id3 import (
    construir_id3,
    detalhar_ganho,
    entropia,
    no_para_dict,
    regras_da_arvore,
    texto_da_arvore,
)

RAIZ = PASTA.parents[1]
TREINO = RAIZ / "data" / "processado" / "treino_classificacao.csv"
RESULTADOS = RAIZ / "resultados"
ATRIBUTOS = ["faixa_prazo", "faixa_distancia"]
ALVO = "classificacao_prioridade"


def carregar(caminho):
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def formatar_numero(valor):
    return f"{valor:.6f}"


def texto_dos_calculos(registros):
    rotulos = [registro[ALVO] for registro in registros]
    contagem = Counter(rotulos)
    linhas = [
        f"Registros de treino: {len(registros)}",
        "Classes: " + ", ".join(f"{classe} = {contagem[classe]}" for classe in sorted(contagem)),
        f"Entropia do conjunto H(S) = {formatar_numero(entropia(rotulos))}",
        "",
        "Ganho(S, A) = H(S) - soma (|Sv| / |S|) * H(Sv)",
        "",
    ]
    for atributo in ATRIBUTOS:
        detalhe = detalhar_ganho(registros, atributo, ALVO)
        linhas.append(f"Atributo {atributo}")
        linhas.append(f"  H(S) = {formatar_numero(detalhe['entropia_conjunto'])}")
        for parte in detalhe["partes"]:
            linhas.append(
                "  "
                f"{parte['valor']}: n = {parte['quantidade']}, "
                f"peso = {formatar_numero(parte['peso'])}, "
                f"H = {formatar_numero(parte['entropia'])}"
            )
        linhas.append(f"  Entropia restante = {formatar_numero(detalhe['entropia_restante'])}")
        linhas.append(f"  Ganho de informacao = {formatar_numero(detalhe['ganho'])}")
        linhas.append("")
    melhor = max(
        ATRIBUTOS,
        key=lambda atributo: detalhar_ganho(registros, atributo, ALVO)["ganho"],
    )
    linhas.append(f"Atributo mais relevante: {melhor}")
    return "\n".join(linhas) + "\n"


def main():
    registros = carregar(TREINO)
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    calculos = texto_dos_calculos(registros)
    (RESULTADOS / "calculos.txt").write_text(calculos, encoding="utf-8")
    arvore = construir_id3(registros, ATRIBUTOS, ALVO)
    (RESULTADOS / "arvore.json").write_text(
        json.dumps(no_para_dict(arvore), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (RESULTADOS / "arvore.txt").write_text(texto_da_arvore(arvore) + "\n", encoding="utf-8")
    (RESULTADOS / "regras.txt").write_text(
        "\n".join(regras_da_arvore(arvore)) + "\n",
        encoding="utf-8",
    )
    print(calculos)
    print(texto_da_arvore(arvore))


if __name__ == "__main__":
    main()
