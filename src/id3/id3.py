"""ID3 com entropia e ganho de informacao.

Nao usa biblioteca de aprendizado de maquina. Os atributos precisam chegar
discretos. A classe prevista esta na coluna classificacao_prioridade.
"""

import math
from collections import Counter


class No:
    def __init__(self, atributo=None, ganho=None, classe=None, ramos=None):
        self.atributo = atributo
        self.ganho = ganho
        self.classe = classe
        self.ramos = ramos or {}


def entropia(rotulos):
    total = len(rotulos)
    if total == 0:
        return 0.0
    valor = 0.0
    for quantidade in Counter(rotulos).values():
        proporcao = quantidade / total
        valor -= proporcao * math.log2(proporcao)
    return valor


def classe_majoritaria(rotulos):
    contagem = Counter(rotulos)
    return sorted(contagem, key=lambda classe: (-contagem[classe], classe))[0]


def ganho_de_informacao(registros, atributo, alvo):
    rotulos = [registro[alvo] for registro in registros]
    entropia_conjunto = entropia(rotulos)
    total = len(registros)
    grupos = {}
    for registro in registros:
        grupos.setdefault(registro[atributo], []).append(registro[alvo])
    entropia_restante = 0.0
    for rotulos_do_grupo in grupos.values():
        peso = len(rotulos_do_grupo) / total
        entropia_restante += peso * entropia(rotulos_do_grupo)
    return entropia_conjunto - entropia_restante


def detalhar_ganho(registros, atributo, alvo):
    rotulos = [registro[alvo] for registro in registros]
    entropia_conjunto = entropia(rotulos)
    total = len(registros)
    grupos = {}
    for registro in registros:
        grupos.setdefault(registro[atributo], []).append(registro[alvo])
    partes = []
    entropia_restante = 0.0
    for valor in sorted(grupos):
        rotulos_do_grupo = grupos[valor]
        entropia_grupo = entropia(rotulos_do_grupo)
        peso = len(rotulos_do_grupo) / total
        entropia_restante += peso * entropia_grupo
        partes.append(
            {
                "valor": valor,
                "quantidade": len(rotulos_do_grupo),
                "entropia": entropia_grupo,
                "peso": peso,
            }
        )
    return {
        "atributo": atributo,
        "entropia_conjunto": entropia_conjunto,
        "entropia_restante": entropia_restante,
        "ganho": entropia_conjunto - entropia_restante,
        "partes": partes,
    }


def construir_id3(registros, atributos, alvo):
    rotulos = [registro[alvo] for registro in registros]
    majoritaria = classe_majoritaria(rotulos)
    if len(set(rotulos)) == 1 or not atributos:
        return No(classe=majoritaria)
    ganhos = {
        atributo: ganho_de_informacao(registros, atributo, alvo)
        for atributo in atributos
    }
    melhor = sorted(atributos, key=lambda atributo: (-ganhos[atributo], atributo))[0]
    restantes = [atributo for atributo in atributos if atributo != melhor]
    ramos = {}
    for valor in sorted({registro[melhor] for registro in registros}):
        subconjunto = [registro for registro in registros if registro[melhor] == valor]
        ramos[valor] = construir_id3(subconjunto, restantes, alvo)
    return No(atributo=melhor, ganho=ganhos[melhor], classe=majoritaria, ramos=ramos)


def classificar(no, registro):
    if no.atributo is None:
        return no.classe
    filho = no.ramos.get(registro[no.atributo])
    if filho is None:
        return no.classe
    return classificar(filho, registro)


def no_para_dict(no):
    if no.atributo is None:
        return {"classe": no.classe}
    return {
        "atributo": no.atributo,
        "ganho": no.ganho,
        "classe": no.classe,
        "ramos": {valor: no_para_dict(filho) for valor, filho in no.ramos.items()},
    }


def no_de_dict(dados):
    if "atributo" not in dados:
        return No(classe=dados["classe"])
    return No(
        atributo=dados["atributo"],
        ganho=dados["ganho"],
        classe=dados["classe"],
        ramos={valor: no_de_dict(filho) for valor, filho in dados["ramos"].items()},
    )


def texto_da_arvore(no, nivel=0):
    recuo = "  " * nivel
    if no.atributo is None:
        return f"{recuo}prioridade = {no.classe}"
    linhas = [f"{recuo}{no.atributo} (ganho {no.ganho:.6f})"]
    for valor in sorted(no.ramos):
        linhas.append(f"{recuo}  {valor}:")
        linhas.append(texto_da_arvore(no.ramos[valor], nivel + 2))
    return "\n".join(linhas)


def regras_da_arvore(no, caminho=None):
    caminho = list(caminho or [])
    if no.atributo is None:
        if caminho:
            condicoes = " E ".join(f"{atributo} = {valor}" for atributo, valor in caminho)
        else:
            condicoes = "qualquer registro"
        return [f"SE {condicoes} ENTAO prioridade = {no.classe}"]
    regras = []
    for valor in sorted(no.ramos):
        regras.extend(regras_da_arvore(no.ramos[valor], caminho + [(no.atributo, valor)]))
    return regras
