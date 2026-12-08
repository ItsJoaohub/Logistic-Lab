"""Politica de prioridade das entregas.

O prazo e a distancia sao continuos no dataset. O ID3 classico so separa
atributos categoricos, entao os dois entram na arvore ja em faixas.

A prioridade e o rotulo do treino. Ela nao vem pronta nos pedidos: a politica
abaixo define o conceito que a arvore deve aprender.
"""

from datetime import datetime

PRAZO_CURTO_ATE = 15
PRAZO_MEDIO_ATE = 25

FORMATO_DATA = "%Y-%m-%d %H:%M:%S"


def prazo_em_dias(data_compra, data_estimada):
    compra = datetime.strptime(data_compra.strip(), FORMATO_DATA)
    estimada = datetime.strptime(data_estimada.strip(), FORMATO_DATA)
    return (estimada.date() - compra.date()).days


def faixa_do_prazo(dias):
    if dias <= PRAZO_CURTO_ATE:
        return "curto"
    if dias <= PRAZO_MEDIO_ATE:
        return "medio"
    return "longo"


def faixa_da_distancia(estado_cliente, cidade_cliente, locais_vendedores):
    """Usa o vendedor mais proximo quando o pedido tem mais de um."""
    uf_cliente = estado_cliente.strip()
    cidade = cidade_cliente.strip().lower()
    if any(uf == uf_cliente and local.strip().lower() == cidade for uf, local in locais_vendedores):
        return "mesma_cidade"
    if any(uf == uf_cliente for uf, _ in locais_vendedores):
        return "mesmo_estado"
    return "outro_estado"


def classificar_prioridade(faixa_prazo, faixa_distancia):
    prazo_curto_fora_da_cidade = (
        faixa_prazo == "curto" and faixa_distancia != "mesma_cidade"
    )
    if prazo_curto_fora_da_cidade:
        return "alta"
    prazo_curto_na_cidade = faixa_prazo == "curto"
    prazo_medio_interestadual = (
        faixa_prazo == "medio" and faixa_distancia == "outro_estado"
    )
    if prazo_curto_na_cidade or prazo_medio_interestadual:
        return "media"
    return "baixa"
