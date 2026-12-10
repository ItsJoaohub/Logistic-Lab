"""Servicos de integracao da aplicacao web com os algoritmos em src/.

Este modulo importa diretamente as implementacoes proprias de:
- src/ordenacao/ (Heap Sort, Quick Sort, Merge Sort)
- src/id3/ (Entropia, Ganho de Informacao, ID3)
- src/preparacao/ (Politica de faixas de prazo e distancia)
- src/grafos/ (Lista de Adjacencia, BFS, DFS, Dijkstra)

Nenhum arquivo em src/, data/ ou resultados/ e modificado.
"""

from __future__ import annotations

import csv
import json
import math
import random
import sys
import threading
import time
import tracemalloc
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
for subpasta in ("ordenacao", "id3", "preparacao", "grafos"):
    caminho = str(RAIZ / "src" / subpasta)
    if caminho not in sys.path:
        sys.path.insert(0, caminho)

from bfs import buscar_em_largura, caminho_bfs  # noqa: E402
from dfs import buscar_em_profundidade, caminho_dfs  # noqa: E402
from dijkstra import caminho_dijkstra, dijkstra  # noqa: E402
from heap_sort import heap_sort  # noqa: E402
from id3 import (  # noqa: E402
    classificar,
    detalhar_ganho,
    entropia,
    no_de_dict,
    regras_da_arvore,
)
from lista_adjacencia import Grafo, custo_do_caminho  # noqa: E402
from merge_sort import merge_sort  # noqa: E402
from montar_grafo import (  # noqa: E402
    PESO_PRIORIDADE,
    VENDEDOR_PADRAO,
    custo_da_aresta,
)
from politica import (  # noqa: E402
    faixa_da_distancia,
    faixa_do_prazo,
    prazo_em_dias,
)
from preparar_produtos import carregar_produtos  # noqa: E402
from quick_sort import quick_sort  # noqa: E402
from rota_otimizada import (  # noqa: E402
    GRADE_ALFA_CALIBRACAO,
    LIMITE_DESVIO_DISTANCIA_PCT,
    LIMITE_PEDIDOS_EXATO,
    URGENCIA_PRIORIDADE,
    calibrar_rota_otimizada,
    urgencia_da_prioridade,
)

from geo_br import CAPITAIS_UF, coordenadas_local, distancia_km  # noqa: E402

ENTRADA = RAIZ / "data" / "input"
PROCESSADO = RAIZ / "data" / "processado"
RESULTADOS = RAIZ / "resultados"

ALGORITMOS_ORDENACAO = {
    "heap": ("Heap Sort", heap_sort, "trocas", "O(n log n)", "O(1)"),
    "quick": ("Quick Sort", quick_sort, "trocas", "O(n log n) / pior O(n^2)", "O(log n)"),
    "merge": ("Merge Sort", merge_sort, "movimentacoes", "O(n log n)", "O(n)"),
}

SEMENTE_AMOSTRA = 42


def _formatar_categoria(slug: str) -> str:
    if not slug or slug == "sem_categoria":
        return "Sem categoria"
    return slug.replace("_", " ").capitalize()


def _formatar_nome_produto(produto: dict[str, Any]) -> str:
    if produto.get("nome_exibicao"):
        return produto["nome_exibicao"]
    cat = _formatar_categoria(produto["categoria"])
    sufixo = produto["id_produto"][:6].upper()
    return f"{cat} #{sufixo}"


def _esta_ordenado(dados: list[dict[str, Any]], chave: str, reverso: bool) -> bool:
    for i in range(len(dados) - 1):
        atual = dados[i][chave]
        proximo = dados[i + 1][chave]
        if reverso:
            if atual < proximo:
                return False
        else:
            if atual > proximo:
                return False
    return True


def _ler_csv(caminho: Path) -> list[dict[str, str]]:
    with caminho.open(newline="", encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def _rastrear_classificacao(no: Any, registro: dict[str, str]) -> tuple[str, list[dict[str, Any]], str]:
    """Percorre a arvore ID3 registrando os nos visitados e a regra aplicada."""
    passos: list[dict[str, Any]] = []
    condicoes: list[str] = []
    atual = no
    while atual.atributo is not None:
        valor = registro.get(atual.atributo, "")
        passos.append(
            {
                "atributo": atual.atributo,
                "valor": valor,
                "ganho": round(float(atual.ganho or 0.0), 6),
            }
        )
        condicoes.append(f"{atual.atributo} = {valor}")
        proximo = atual.ramos.get(valor)
        if proximo is None:
            break
        atual = proximo

    classe = atual.classe
    regra = f"SE {' E '.join(condicoes)} ENTAO prioridade = {classe}" if condicoes else f"prioridade = {classe}"
    return classe, passos, regra


class LogisticLabStore:
    """Mantem a base carregada em memoria para respostas instantaneas da API."""

    def __init__(self) -> None:
        inicio = time.perf_counter()
        self.produtos: list[dict[str, Any]] = []
        self.categorias: list[str] = []
        self.vendedores: dict[str, dict[str, Any]] = {}
        self.vendedores_lista: list[dict[str, Any]] = []
        self.pedidos_por_vendedor: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.arvore_dict: dict[str, Any] = {}
        self.arvore_no: Any = None
        self.resumo_laboratorio_cache: dict[str, Any] | None = None
        self._lock_memoria = threading.Lock()

        self._carregar_catalogo()
        self._carregar_arvore()
        self._carregar_vendedores_e_pedidos()
        self.tempo_carga_ms = round((time.perf_counter() - inicio) * 1000.0, 1)

    def _carregar_catalogo(self) -> None:
        base = carregar_produtos()
        self.produtos = []
        cats = set()
        for item in base:
            registro = dict(item)
            registro["categoria_label"] = _formatar_categoria(item["categoria"])
            registro["nome_exibicao"] = _formatar_nome_produto(item)
            registro["custom"] = False
            self.produtos.append(registro)
            cats.add(item["categoria"])
        self.categorias = sorted(cats)

    def _carregar_arvore(self) -> None:
        caminho_arvore = RESULTADOS / "arvore.json"
        self.arvore_dict = json.loads(caminho_arvore.read_text(encoding="utf-8"))
        self.arvore_no = no_de_dict(self.arvore_dict)

    def _carregar_vendedores_e_pedidos(self) -> None:
        clientes = {
            linha["id_cliente"]: linha for linha in _ler_csv(ENTRADA / "clientes.csv")
        }
        vendedores_raw = {
            linha["id_vendedor"]: linha for linha in _ler_csv(ENTRADA / "vendedores.csv")
        }
        pedidos_raw = {
            linha["id_pedido"]: linha for linha in _ler_csv(ENTRADA / "pedidos.csv")
        }

        # Agrupa itens por (id_vendedor, id_pedido)
        agrupado: dict[tuple[str, str], dict[str, Any]] = {}
        for item in _ler_csv(ENTRADA / "itens_pedido.csv"):
            id_vendedor = item["id_vendedor"].strip()
            id_pedido = item["id_pedido"].strip()
            if id_vendedor not in vendedores_raw or id_pedido not in pedidos_raw:
                continue
            chave = (id_vendedor, id_pedido)
            grupo = agrupado.get(chave)
            if grupo is None:
                grupo = {"valor_total": 0.0, "frete_total": 0.0, "itens_count": 0}
                agrupado[chave] = grupo
            grupo["valor_total"] += float(item["preco"])
            grupo["frete_total"] += float(item["valor_frete"])
            grupo["itens_count"] += 1

        # Monta pedidos por vendedor com atributos prontos para ID3 e mapa
        cidades_por_vendedor: dict[str, set[str]] = defaultdict(set)
        estados_por_vendedor: dict[str, set[str]] = defaultdict(set)
        faixas_por_vendedor: dict[str, set[str]] = defaultdict(set)

        for (id_vendedor, id_pedido), resumo_itens in agrupado.items():
            pedido = pedidos_raw[id_pedido]
            cliente = clientes.get(pedido["id_cliente"])
            vendedor = vendedores_raw[id_vendedor]
            if cliente is None:
                continue

            try:
                dias = prazo_em_dias(
                    pedido["data_hora_compra"], pedido["data_estimada_entrega"]
                )
            except Exception:
                continue
            if dias <= 0:
                continue

            cidade_cli = cliente["cidade_cliente"].strip().lower()
            estado_cli = cliente["estado_cliente"].strip().upper()
            cidade_vend = vendedor["cidade_vendedor"].strip().lower()
            estado_vend = vendedor["estado_vendedor"].strip().upper()

            f_prazo = faixa_do_prazo(dias)
            f_dist = faixa_da_distancia(
                estado_cli, cidade_cli, [(estado_vend, cidade_vend)]
            )
            lat, lon, coord_exata = coordenadas_local(
                cidade_cli, estado_cli, chave_dispersao=id_pedido
            )

            self.pedidos_por_vendedor[id_vendedor].append(
                {
                    "id_pedido": id_pedido,
                    "id_cliente": pedido["id_cliente"],
                    "id_unico_cliente": cliente["id_unico_cliente"],
                    "status_pedido": pedido["status_pedido"],
                    "data_hora_compra": pedido["data_hora_compra"],
                    "data_estimada_entrega": pedido["data_estimada_entrega"],
                    "cidade_cliente": cidade_cli,
                    "estado_cliente": estado_cli,
                    "prefixo_cep": cliente["prefixo_cep_cliente"],
                    "prazo_dias": dias,
                    "faixa_prazo": f_prazo,
                    "faixa_distancia": f_dist,
                    "valor_total": round(resumo_itens["valor_total"], 2),
                    "frete_total": round(resumo_itens["frete_total"], 2),
                    "itens_count": resumo_itens["itens_count"],
                    "lat": lat,
                    "lon": lon,
                    "coord_exata": coord_exata,
                    "simulado": False,
                }
            )
            cidades_por_vendedor[id_vendedor].add(f"{cidade_cli}/{estado_cli}")
            estados_por_vendedor[id_vendedor].add(estado_cli)
            faixas_por_vendedor[id_vendedor].add(f_prazo)

        # Constroi metadados de cada vendedor
        for id_vendedor, vend in vendedores_raw.items():
            pedidos = self.pedidos_por_vendedor.get(id_vendedor, [])
            if not pedidos:
                continue
            # Ordena pedidos por data mais recente primeiro para exibicao estavel
            pedidos.sort(key=lambda p: p["data_hora_compra"], reverse=True)
            cidade_v = vend["cidade_vendedor"].strip().lower()
            estado_v = vend["estado_vendedor"].strip().upper()
            lat_v, lon_v, _ = coordenadas_local(cidade_v, estado_v)
            info = {
                "id_vendedor": id_vendedor,
                "codigo_curto": id_vendedor[:8].upper(),
                "cidade": cidade_v,
                "estado": estado_v,
                "prefixo_cep": vend["prefixo_cep_vendedor"],
                "lat": lat_v,
                "lon": lon_v,
                "total_pedidos": len(pedidos),
                "total_cidades": len(cidades_por_vendedor[id_vendedor]),
                "total_estados": len(estados_por_vendedor[id_vendedor]),
                "variedade_prazos": len(faixas_por_vendedor[id_vendedor]),
                "destaque": id_vendedor == VENDEDOR_PADRAO,
            }
            self.vendedores[id_vendedor] = info

        # Ordena lista de vendedores colocando o vendedor padrao primeiro e depois
        # vendedores com faixa ideal para demonstracao (8..45 pedidos e variedade de estados/prazos)
        def _score_vendedor(v: dict[str, Any]) -> tuple[int, int, int, int]:
            if v["id_vendedor"] == VENDEDOR_PADRAO:
                return (0, 0, 0, 0)
            faixa_ideal = 1 if 8 <= v["total_pedidos"] <= 45 else 2
            return (
                faixa_ideal,
                -v["variedade_prazos"],
                -v["total_estados"],
                -v["total_pedidos"],
            )

        self.vendedores_lista = sorted(self.vendedores.values(), key=_score_vendedor)

    # ------------------------------------------------------------------
    # TELA 1 — MARKETPLACE (ORDENACAO + CADASTRO DE PRODUTO)
    # ------------------------------------------------------------------

    def _preparar_amostra(
        self,
        quantidade: str,
        cenario: str,
        categoria: str | None = None,
        busca: str | None = None,
    ) -> list[dict[str, Any]]:
        base = self.produtos
        if categoria and categoria != "todas":
            base = [p for p in base if p["categoria"] == categoria]
        if busca:
            termo = busca.strip().lower()
            base = [
                p
                for p in base
                if termo in p["nome_exibicao"].lower()
                or termo in p["categoria_label"].lower()
                or termo in p["id_produto"].lower()
            ]

        total_disponivel = len(base)
        if quantidade != "todos":
            try:
                limite = max(1, min(int(quantidade), total_disponivel))
            except ValueError:
                limite = min(1000, total_disponivel)
            if limite < total_disponivel:
                gerador = random.Random(SEMENTE_AMOSTRA)
                # Garante que produtos cadastrados pelo usuario sempre entrem na amostra
                customs = [p for p in base if p.get("custom")]
                reais = [p for p in base if not p.get("custom")]
                restante = max(0, limite - len(customs))
                amostra = customs + gerador.sample(reais, min(restante, len(reais)))
            else:
                amostra = list(base)
        else:
            amostra = list(base)

        if cenario == "ordenado":
            amostra = merge_sort(amostra, chave="preco_medio", reverso=False)["dados"]
        elif cenario == "inverso":
            amostra = merge_sort(amostra, chave="preco_medio", reverso=True)["dados"]
        elif cenario == "aleatorio":
            gerador = random.Random(SEMENTE_AMOSTRA)
            amostra = list(amostra)
            gerador.shuffle(amostra)

        return amostra

    def listar_produtos(
        self,
        algoritmo: str = "merge",
        ordem: str = "desc",
        quantidade: str = "1000",
        cenario: str = "aleatorio",
        categoria: str | None = None,
        busca: str | None = None,
        pagina: int = 1,
        por_pagina: int = 24,
    ) -> dict[str, Any]:
        if algoritmo not in ALGORITMOS_ORDENACAO:
            algoritmo = "merge"
        reverso = ordem != "asc"
        nome_alg, funcao, tipo_mov, big_o_tempo, big_o_espaco = ALGORITMOS_ORDENACAO[
            algoritmo
        ]

        amostra = self._preparar_amostra(quantidade, cenario, categoria, busca)

        inicio = time.perf_counter()
        resultado = funcao(amostra, chave="preco_medio", reverso=reverso)
        tempo_ms = (time.perf_counter() - inicio) * 1000.0

        dados_ordenados = resultado["dados"]
        valido = _esta_ordenado(dados_ordenados, chave="preco_medio", reverso=reverso)
        operacoes = resultado["operacoes"]

        total = len(dados_ordenados)
        por_pagina = max(6, min(por_pagina, 96))
        total_paginas = max(1, math.ceil(total / por_pagina))
        pagina = max(1, min(pagina, total_paginas))
        inicio_idx = (pagina - 1) * por_pagina
        itens_pagina = dados_ordenados[inicio_idx : inicio_idx + por_pagina]

        menor_preco = (
            dados_ordenados[-1]["preco_medio"]
            if reverso and total > 0
            else (dados_ordenados[0]["preco_medio"] if total > 0 else 0.0)
        )
        maior_preco = (
            dados_ordenados[0]["preco_medio"]
            if reverso and total > 0
            else (dados_ordenados[-1]["preco_medio"] if total > 0 else 0.0)
        )

        return {
            "itens": itens_pagina,
            "paginacao": {
                "pagina": pagina,
                "por_pagina": por_pagina,
                "total_itens": total,
                "total_paginas": total_paginas,
                "total_catalogo": len(self.produtos),
            },
            "execucao": {
                "algoritmo_id": algoritmo,
                "algoritmo_nome": nome_alg,
                "ordem": "desc" if reverso else "asc",
                "cenario": cenario,
                "quantidade_processada": total,
                "tempo_ms": round(tempo_ms, 3),
                "comparacoes": operacoes["comparacoes"],
                "tipo_movimentacao": tipo_mov,
                "movimentacoes": operacoes[tipo_mov],
                "ordenado_corretamente": valido,
                "complexidade_tempo": big_o_tempo,
                "complexidade_espaco": big_o_espaco,
                "menor_preco": menor_preco,
                "maior_preco": maior_preco,
            },
            "categorias": [
                {"id": c, "label": _formatar_categoria(c)} for c in self.categorias
            ],
        }

    def comparar_algoritmos_ordenacao(
        self,
        quantidade: str = "1000",
        cenario: str = "aleatorio",
        ordem: str = "desc",
        categoria: str | None = None,
    ) -> dict[str, Any]:
        reverso = ordem != "asc"
        amostra = self._preparar_amostra(quantidade, cenario, categoria)
        comparacoes = []

        for alg_id in ("heap", "quick", "merge"):
            nome_alg, funcao, tipo_mov, big_o_tempo, big_o_espaco = (
                ALGORITMOS_ORDENACAO[alg_id]
            )
            inicio = time.perf_counter()
            res = funcao(amostra, chave="preco_medio", reverso=reverso)
            tempo_ms = (time.perf_counter() - inicio) * 1000.0
            valido = _esta_ordenado(res["dados"], chave="preco_medio", reverso=reverso)
            ops = res["operacoes"]
            comparacoes.append(
                {
                    "algoritmo_id": alg_id,
                    "algoritmo_nome": nome_alg,
                    "tempo_ms": round(tempo_ms, 3),
                    "comparacoes": ops["comparacoes"],
                    "tipo_movimentacao": tipo_mov,
                    "movimentacoes": ops[tipo_mov],
                    "ordenado_corretamente": valido,
                    "complexidade_tempo": big_o_tempo,
                    "complexidade_espaco": big_o_espaco,
                }
            )

        melhor = min(comparacoes, key=lambda x: x["tempo_ms"]) if comparacoes else None
        return {
            "quantidade_processada": len(amostra),
            "cenario": cenario,
            "ordem": "desc" if reverso else "asc",
            "mais_rapido": melhor["algoritmo_nome"] if melhor else None,
            "resultados": comparacoes,
        }

    def cadastrar_produto(self, payload: dict[str, Any]) -> dict[str, Any]:
        nome = str(payload.get("nome_exibicao", "")).strip()
        categoria = str(payload.get("categoria", "eletronicos")).strip().lower() or "eletronicos"
        preco = float(payload.get("preco_medio", 0))
        frete = float(payload.get("frete_medio", 19.90))
        qtd = int(payload.get("quantidade_vendida", 1))
        if preco <= 0:
            raise ValueError("O preco do produto deve ser maior que zero.")

        novo_id = uuid.uuid4().hex
        registro = {
            "id_produto": novo_id,
            "id_categoria": "custom",
            "categoria": categoria,
            "categoria_label": _formatar_categoria(categoria),
            "nome_exibicao": nome or f"{_formatar_categoria(categoria)} #{novo_id[:6].upper()}",
            "preco_medio": round(preco, 2),
            "frete_medio": round(max(0.0, frete), 2),
            "quantidade_vendida": max(1, qtd),
            "custom": True,
        }
        self.produtos.insert(0, registro)
        if categoria not in self.categorias:
            self.categorias.append(categoria)
            self.categorias.sort()
        return registro

    # ------------------------------------------------------------------
    # TELA 2 — VENDEDOR, CLASSIFICACAO ID3, GRAFO E MAPA
    # ------------------------------------------------------------------

    def listar_vendedores(self, busca: str = "", limite: int = 40) -> list[dict[str, Any]]:
        termo = busca.strip().lower()
        if not termo:
            return self.vendedores_lista[:limite]
        filtrados = [
            v
            for v in self.vendedores_lista
            if termo in v["id_vendedor"].lower()
            or termo in v["cidade"].lower()
            or termo in v["estado"].lower()
            or termo in v["codigo_curto"].lower()
        ]
        return filtrados[:limite]

    def obter_pedidos_vendedor(self, id_vendedor: str) -> dict[str, Any]:
        vendedor = self.vendedores.get(id_vendedor)
        if vendedor is None:
            raise KeyError(f"Vendedor {id_vendedor} nao encontrado.")
        pedidos = self.pedidos_por_vendedor.get(id_vendedor, [])
        return {
            "vendedor": vendedor,
            "pedidos": pedidos,
            "ufs_disponiveis": sorted(CAPITAIS_UF.keys()),
        }

    def cadastrar_pedido_vendedor(
        self, id_vendedor: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        vendedor = self.vendedores.get(id_vendedor)
        if vendedor is None:
            raise KeyError(f"Vendedor {id_vendedor} nao encontrado.")

        cidade_cli = str(payload.get("cidade_cliente", "")).strip().lower()
        estado_cli = str(payload.get("estado_cliente", "")).strip().upper()
        prazo_dias = int(payload.get("prazo_dias", 10))
        valor_total = float(payload.get("valor_total", 149.90))
        frete_total = float(payload.get("frete_total", 22.50))

        if not cidade_cli or estado_cli not in CAPITAIS_UF:
            raise ValueError("Informe uma cidade e uma UF brasileira valida.")
        if prazo_dias <= 0:
            raise ValueError("O prazo estimado em dias deve ser maior que zero.")

        agora = datetime.now()
        estimada = agora + timedelta(days=prazo_dias)
        id_pedido = f"sim-{uuid.uuid4().hex[:12]}"
        f_prazo = faixa_do_prazo(prazo_dias)
        f_dist = faixa_da_distancia(
            estado_cli, cidade_cli, [(vendedor["estado"], vendedor["cidade"])]
        )
        lat, lon, coord_exata = coordenadas_local(
            cidade_cli, estado_cli, chave_dispersao=id_pedido
        )

        novo_pedido = {
            "id_pedido": id_pedido,
            "id_cliente": f"cli-{id_pedido}",
            "id_unico_cliente": f"unico-{id_pedido}",
            "status_pedido": "processing",
            "data_hora_compra": agora.strftime("%Y-%m-%d %H:%M:%S"),
            "data_estimada_entrega": estimada.strftime("%Y-%m-%d %H:%M:%S"),
            "cidade_cliente": cidade_cli,
            "estado_cliente": estado_cli,
            "prefixo_cep": "00000",
            "prazo_dias": prazo_dias,
            "faixa_prazo": f_prazo,
            "faixa_distancia": f_dist,
            "valor_total": round(max(1.0, valor_total), 2),
            "frete_total": round(max(0.0, frete_total), 2),
            "itens_count": 1,
            "lat": lat,
            "lon": lon,
            "coord_exata": coord_exata,
            "simulado": True,
        }
        self.pedidos_por_vendedor[id_vendedor].insert(0, novo_pedido)
        vendedor["total_pedidos"] = len(self.pedidos_por_vendedor[id_vendedor])
        return novo_pedido

    def classificar_pedidos_id3(
        self, id_vendedor: str, ids_pedidos: list[str]
    ) -> dict[str, Any]:
        if id_vendedor not in self.vendedores:
            raise KeyError(f"Vendedor {id_vendedor} nao encontrado.")
        mapa_pedidos = {
            p["id_pedido"]: p for p in self.pedidos_por_vendedor.get(id_vendedor, [])
        }
        selecionados = [mapa_pedidos[pid] for pid in ids_pedidos if pid in mapa_pedidos]
        if not selecionados:
            raise ValueError("Selecione ao menos um pedido valido para classificar.")

        inicio = time.perf_counter()
        resultados = []
        contagem = Counter()

        for pedido in selecionados:
            registro = {
                "faixa_prazo": pedido["faixa_prazo"],
                "faixa_distancia": pedido["faixa_distancia"],
            }
            # Chama diretamente a funcao classificar() de src/id3/id3.py
            prioridade = classificar(self.arvore_no, registro)
            _, passos, regra = _rastrear_classificacao(self.arvore_no, registro)
            contagem[prioridade] += 1
            resultados.append(
                {
                    "id_pedido": pedido["id_pedido"],
                    "faixa_prazo": pedido["faixa_prazo"],
                    "faixa_distancia": pedido["faixa_distancia"],
                    "prioridade": prioridade,
                    "peso_prioridade": PESO_PRIORIDADE[prioridade],
                    "passos": passos,
                    "regra_aplicada": regra,
                }
            )

        tempo_ms = (time.perf_counter() - inicio) * 1000.0
        return {
            "total_classificados": len(resultados),
            "tempo_ms": round(tempo_ms, 4),
            "resumo": {
                "alta": contagem.get("alta", 0),
                "media": contagem.get("media", 0),
                "baixa": contagem.get("baixa", 0),
            },
            "classificacoes": resultados,
        }

    def gerar_rota_e_buscas(
        self,
        id_vendedor: str,
        pedidos_entrada: list[dict[str, Any]],
        destino_comparacao: str | None = None,
    ) -> dict[str, Any]:
        vendedor = self.vendedores.get(id_vendedor)
        if vendedor is None:
            raise KeyError(f"Vendedor {id_vendedor} nao encontrado.")

        mapa_pedidos = {
            p["id_pedido"]: p for p in self.pedidos_por_vendedor.get(id_vendedor, [])
        }

        # Monta o grafo real usando src/grafos/lista_adjacencia.py e montar_grafo.custo_da_aresta
        grafo = Grafo()
        id_origem = f"vendedor:{id_vendedor}"
        vertice_origem = {
            "id_vertice": id_origem,
            "tipo": "vendedor",
            "id_referencia": id_vendedor,
            "id_pedido": None,
            "cidade": vendedor["cidade"],
            "estado": vendedor["estado"],
            "prioridade": "origem",
            "peso_prioridade": 0,
            "lat": vendedor["lat"],
            "lon": vendedor["lon"],
        }
        grafo.adicionar_vertice(
            id_origem,
            tipo="vendedor",
            id_referencia=id_vendedor,
            cidade=vendedor["cidade"],
            estado=vendedor["estado"],
            prioridade="",
        )

        vertices_lista = [vertice_origem]
        vistos = set()

        for item in pedidos_entrada:
            pid = item.get("id_pedido")
            if not pid or pid in vistos or pid not in mapa_pedidos:
                continue
            vistos.add(pid)
            pedido = mapa_pedidos[pid]
            prioridade = item.get("prioridade")
            if prioridade not in PESO_PRIORIDADE:
                prioridade = classificar(
                    self.arvore_no,
                    {
                        "faixa_prazo": pedido["faixa_prazo"],
                        "faixa_distancia": pedido["faixa_distancia"],
                    },
                )
            vid = f"pedido:{pid}"
            v_info = {
                "id_vertice": vid,
                "tipo": "cliente",
                "id_referencia": pedido["id_unico_cliente"],
                "id_pedido": pid,
                "cidade": pedido["cidade_cliente"],
                "estado": pedido["estado_cliente"],
                "prioridade": prioridade,
                "peso_prioridade": PESO_PRIORIDADE[prioridade],
                "prazo_dias": pedido["prazo_dias"],
                "valor_total": pedido["valor_total"],
                "lat": pedido["lat"],
                "lon": pedido["lon"],
            }
            vertices_lista.append(v_info)
            grafo.adicionar_vertice(
                vid,
                tipo="cliente",
                id_referencia=pedido["id_unico_cliente"],
                cidade=pedido["cidade_cliente"],
                estado=pedido["estado_cliente"],
                prioridade=prioridade,
            )

        if len(vertices_lista) < 2:
            raise ValueError("Selecione ao menos 1 pedido para gerar o grafo e a rota.")

        # Cria arestas ponderadas usando custo_da_aresta de src/grafos/montar_grafo.py
        arestas_lista = []
        for i, v1 in enumerate(vertices_lista):
            for v2 in vertices_lista[i + 1 :]:
                custo = custo_da_aresta(v1, v2)
                grafo.adicionar_aresta(v1["id_vertice"], v2["id_vertice"], custo)
                arestas_lista.append(
                    {
                        "origem": v1["id_vertice"],
                        "destino": v2["id_vertice"],
                        "custo": custo,
                        "distancia_km": distancia_km(
                            v1["lat"], v1["lon"], v2["lat"], v2["lon"]
                        ),
                    }
                )
        grafo.ordenar_adjacencia()

        # Executa BFS, DFS e Dijkstra reais de src/grafos/
        t0 = time.perf_counter()
        res_bfs = buscar_em_largura(grafo, id_origem)
        t_bfs = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        res_dfs = buscar_em_profundidade(grafo, id_origem)
        t_dfs = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        res_dijkstra = dijkstra(grafo, id_origem)
        t_dijkstra = (time.perf_counter() - t0) * 1000.0

        # Escolhe destino de comparacao (prioriza cliente 'baixa' onde os 3 divergem)
        clientes_ids = [v["id_vertice"] for v in vertices_lista if v["tipo"] == "cliente"]
        destino = destino_comparacao if destino_comparacao in clientes_ids else None
        if destino is None:
            for vid in clientes_ids:
                if grafo.vertices[vid]["prioridade"] != "baixa":
                    continue
                c_b = caminho_bfs(res_bfs, vid)
                c_d = caminho_dfs(res_dfs, vid)
                c_j = caminho_dijkstra(res_dijkstra, vid)
                if c_b != c_j and c_d != c_b and c_d != c_j:
                    destino = vid
                    break
        if destino is None:
            # Tenta qualquer cliente com prioridade baixa ou media, senao o ultimo
            for p_alvo in ("baixa", "media", "alta"):
                for vid in clientes_ids:
                    if grafo.vertices[vid]["prioridade"] == p_alvo:
                        destino = vid
                        break
                if destino:
                    break
        if destino is None:
            destino = clientes_ids[-1]

        cam_bfs = caminho_bfs(res_bfs, destino)
        cam_dfs = caminho_dfs(res_dfs, destino)
        cam_dijk = caminho_dijkstra(res_dijkstra, destino)

        mapa_v = {v["id_vertice"]: v for v in vertices_lista}

        def _detalhar_caminho(caminho: list[str]) -> dict[str, Any]:
            km = 0.0
            for a, b in zip(caminho, caminho[1:]):
                va, vb = mapa_v[a], mapa_v[b]
                km += distancia_km(va["lat"], va["lon"], vb["lat"], vb["lon"])
            return {
                "caminho": caminho,
                "rotulos": [grafo.rotulo(v) for v in caminho],
                "paradas": max(0, len(caminho) - 1),
                "custo_prioridade": custo_do_caminho(grafo, caminho),
                "distancia_km": round(km, 1),
            }

        niveis_bfs: dict[str, int] = defaultdict(int)
        for nivel in res_bfs["nivel"].values():
            niveis_bfs[str(nivel)] += 1

        return {
            "vendedor": vendedor,
            "origem": id_origem,
            "destino_comparacao": destino,
            "resumo_grafo": {
                "total_vertices": len(vertices_lista),
                "total_clientes": len(clientes_ids),
                "total_arestas": len(arestas_lista),
            },
            "vertices": vertices_lista,
            "arestas": arestas_lista,
            "comparacao_buscas": {
                "destino": destino,
                "destino_rotulo": grafo.rotulo(destino),
                "bfs": {
                    **_detalhar_caminho(cam_bfs),
                    "tempo_ms": round(t_bfs, 4),
                    "operacoes": res_bfs["operacoes"],
                    "total_operacoes": sum(res_bfs["operacoes"].values()),
                    "niveis": dict(niveis_bfs),
                    "ordem_visitacao": res_bfs["ordem"],
                },
                "dfs": {
                    **_detalhar_caminho(cam_dfs),
                    "tempo_ms": round(t_dfs, 4),
                    "operacoes": res_dfs["operacoes"],
                    "total_operacoes": sum(res_dfs["operacoes"].values()),
                    "ordem_visitacao": res_dfs["ordem"],
                },
                "dijkstra": {
                    **_detalhar_caminho(cam_dijk),
                    "tempo_ms": round(t_dijkstra, 4),
                    "operacoes": res_dijkstra["operacoes"],
                    "total_operacoes": sum(res_dijkstra["operacoes"].values()),
                    "custos_minimos": {
                        k: (int(v) if v != float("inf") else None)
                        for k, v in res_dijkstra["custo"].items()
                    },
                },
            },
        }

    def calcular_rota_otimizada(
        self,
        id_vendedor: str,
        pedidos_entrada: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Calcula a unica rota de entrega: Dijkstra em estados (destino livre) + calibracao automatica."""
        vendedor = self.vendedores.get(id_vendedor)
        if vendedor is None:
            raise KeyError(f"Vendedor {id_vendedor} nao encontrado.")

        mapa_pedidos = {
            p["id_pedido"]: p for p in self.pedidos_por_vendedor.get(id_vendedor, [])
        }
        id_origem = f"vendedor:{id_vendedor}"
        vertice_origem = {
            "id_vertice": id_origem,
            "tipo": "vendedor",
            "id_referencia": id_vendedor,
            "id_pedido": None,
            "cidade": vendedor["cidade"],
            "estado": vendedor["estado"],
            "prioridade": "origem",
            "urgencia": 0,
            "lat": vendedor["lat"],
            "lon": vendedor["lon"],
        }

        clientes: list[dict[str, Any]] = []
        vistos: set[str] = set()
        for item in pedidos_entrada:
            pid = item.get("id_pedido")
            if not pid or pid in vistos or pid not in mapa_pedidos:
                continue
            vistos.add(pid)
            pedido = mapa_pedidos[pid]
            prioridade = item.get("prioridade")
            if prioridade not in URGENCIA_PRIORIDADE:
                prioridade = classificar(
                    self.arvore_no,
                    {
                        "faixa_prazo": pedido["faixa_prazo"],
                        "faixa_distancia": pedido["faixa_distancia"],
                    },
                )
            clientes.append(
                {
                    "id_vertice": f"pedido:{pid}",
                    "tipo": "cliente",
                    "id_referencia": pedido["id_unico_cliente"],
                    "id_pedido": pid,
                    "cidade": pedido["cidade_cliente"],
                    "estado": pedido["estado_cliente"],
                    "prioridade": prioridade,
                    "urgencia": urgencia_da_prioridade(prioridade),
                    "prazo_dias": pedido["prazo_dias"],
                    "valor_total": pedido["valor_total"],
                    "lat": pedido["lat"],
                    "lon": pedido["lon"],
                }
            )

        n = len(clientes)
        if n < 1:
            raise ValueError(
                "Selecione ao menos 1 pedido para calcular a rota otimizada."
            )
        if n > LIMITE_PEDIDOS_EXATO:
            raise ValueError(
                f"A busca exata e limitada a {LIMITE_PEDIDOS_EXATO} pedidos selecionados "
                f"(voce selecionou {n}), pois o numero de estados cresce em O(n * 2^n). "
                f"Reduza a selecao para ate {LIMITE_PEDIDOS_EXATO} pedidos para calcular a Rota Otimizada."
            )

        # Matriz (n + 1) x (n + 1) reutilizando distancia_km de app/backend/geo_br.py
        pontos = [vertice_origem, *clientes]
        total_pontos = len(pontos)
        matriz_dist: list[list[float]] = [
            [0.0] * total_pontos for _ in range(total_pontos)
        ]
        for i in range(total_pontos):
            pi = pontos[i]
            for j in range(i + 1, total_pontos):
                pj = pontos[j]
                d = distancia_km(pi["lat"], pi["lon"], pj["lat"], pj["lon"])
                matriz_dist[i][j] = d
                matriz_dist[j][i] = d

        urgencias = [cli["urgencia"] for cli in clientes]

        t0 = time.perf_counter()
        res_cal = calibrar_rota_otimizada(
            matriz_distancias=matriz_dist,
            urgencias=urgencias,
            limite_desvio_pct=LIMITE_DESVIO_DISTANCIA_PCT,
            grade_alfa=GRADE_ALFA_CALIBRACAO,
            limite_pedidos=LIMITE_PEDIDOS_EXATO,
        )
        tempo_ms = (time.perf_counter() - t0) * 1000.0

        # Monta parada 0 (vendedor) + paradas 1..n da rota otimizada selecionada
        rota_otimizada: list[dict[str, Any]] = [
            {
                "ordem": 0,
                "id_vertice": id_origem,
                "tipo": "vendedor",
                "cidade": vendedor["cidade"],
                "estado": vendedor["estado"],
                "prioridade": "origem",
                "urgencia": 0,
                "soma_urgencia_pendentes": res_cal["soma_urgencias_iniciais"],
                "distancia_trecho_km": 0.0,
                "distancia_acumulada_km": 0.0,
                "espera_ponderada_pedido": 0.0,
                "espera_ponderada_acumulada": 0.0,
                "lat": vendedor["lat"],
                "lon": vendedor["lon"],
                "id_pedido": None,
            }
        ]
        for trecho in res_cal["trechos"]:
            cli = clientes[trecho["pedido_idx"]]
            rota_otimizada.append(
                {
                    "ordem": trecho["ordem"],
                    "id_vertice": cli["id_vertice"],
                    "tipo": "cliente",
                    "cidade": cli["cidade"],
                    "estado": cli["estado"],
                    "prioridade": cli["prioridade"],
                    "urgencia": cli["urgencia"],
                    "soma_urgencia_pendentes": trecho["soma_urgencia_pendentes"],
                    "distancia_trecho_km": trecho["distancia_trecho_km"],
                    "distancia_acumulada_km": trecho["distancia_acumulada_km"],
                    "espera_ponderada_pedido": trecho["espera_ponderada_pedido"],
                    "espera_ponderada_acumulada": trecho["espera_ponderada_acumulada"],
                    "lat": cli["lat"],
                    "lon": cli["lon"],
                    "id_pedido": cli["id_pedido"],
                }
            )

        caminho = [p["id_vertice"] for p in rota_otimizada]
        ultima_parada = rota_otimizada[-1]
        ultima_parada_rotulo = (
            f"{ultima_parada['cidade']}/{ultima_parada['estado']} "
            f"({ultima_parada['prioridade']})"
        )

        ref_idx = res_cal["referencia"]["ultima_parada_idx"]
        ref_cli = clientes[ref_idx]
        ref_rotulo = f"{ref_cli['cidade']}/{ref_cli['estado']} ({ref_cli['prioridade']})"

        candidatas_formatadas = []
        for cand in res_cal["candidatas"]:
            c_cli = clientes[cand["ultima_parada_idx"]]
            candidatas_formatadas.append(
                {
                    "alfa": cand["alfa"],
                    "fator_lambda": cand["fator_lambda"],
                    "distancia_total_km": cand["distancia_total_km"],
                    "desvio_distancia_pct": cand["desvio_distancia_pct"],
                    "espera_ponderada": cand["espera_ponderada"],
                    "respeita_limite": cand["respeita_limite"],
                    "selecionada": cand["selecionada"],
                    "ultima_parada": c_cli["id_vertice"],
                    "ultima_parada_rotulo": f"{c_cli['cidade']}/{c_cli['estado']} ({c_cli['prioridade']})",
                }
            )

        return {
            "vendedor": vendedor,
            "origem": id_origem,
            "ultima_parada": ultima_parada["id_vertice"],
            "ultima_parada_rotulo": ultima_parada_rotulo,
            "urgencias_modelo": dict(URGENCIA_PRIORIDADE),
            "limite_pedidos": LIMITE_PEDIDOS_EXATO,
            "total_pedidos": n,
            "distancia_total_km": res_cal["distancia_total_km"],
            "espera_ponderada": res_cal["espera_ponderada"],
            "calibracao": {
                "politica_desvio_max_pct": res_cal["politica_desvio_max_pct"],
                "grade_alfa": list(GRADE_ALFA_CALIBRACAO),
                "soma_urgencias_iniciais": res_cal["soma_urgencias_iniciais"],
                "alfa_selecionado": res_cal["alfa_selecionado"],
                "fator_lambda_selecionado": res_cal["fator_lambda_selecionado"],
                "desvio_distancia_pct": res_cal["desvio_distancia_pct"],
                "reducao_espera_pct": res_cal["reducao_espera_pct"],
                "referencia": {
                    "distancia_total_km": res_cal["referencia"]["distancia_total_km"],
                    "espera_ponderada": res_cal["referencia"]["espera_ponderada"],
                    "ultima_parada": ref_cli["id_vertice"],
                    "ultima_parada_rotulo": ref_rotulo,
                },
                "candidatas": candidatas_formatadas,
            },
            "aviso_modelo": (
                "Cada execução do Dijkstra é ótima para o peso λ utilizado; a calibração "
                "escolhe a melhor candidata dentro da grade testada respeitando o limite "
                "de +10% de distância estimada (não prova o melhor compromisso global "
                "entre todas as rotas possíveis nem representa melhor rota por estrada)."
            ),
            "tempo_ms": round(tempo_ms, 3),
            "operacoes": res_cal["operacoes"],
            "caminho": caminho,
            "rota_otimizada": rota_otimizada,
        }

    # ------------------------------------------------------------------
    # TELA 3 — LABORATORIO / ANALISE DE COMPLEXIDADE (MODULO 5)
    # ------------------------------------------------------------------

    def obter_resumo_laboratorio(self) -> dict[str, Any]:
        if self.resumo_laboratorio_cache is not None:
            return self.resumo_laboratorio_cache

        # 1. ID3 — Entropia, Ganho de Informacao, Regras e Validacao de Teste
        treino = _ler_csv(PROCESSADO / "treino_classificacao.csv")
        rotulos_treino = [r["classificacao_prioridade"] for r in treino]
        contagem_classes = dict(sorted(Counter(rotulos_treino).items()))
        h_s = entropia(rotulos_treino)
        ganhos = [
            detalhar_ganho(treino, atributo, "classificacao_prioridade")
            for atributo in ("faixa_prazo", "faixa_distancia")
        ]
        regras = regras_da_arvore(self.arvore_no)

        predicoes_path = RESULTADOS / "predicoes_teste.csv"
        total_teste = 0
        acertos_teste = 0
        if predicoes_path.exists():
            for row in _ler_csv(predicoes_path):
                total_teste += 1
                if row["prioridade_esperada"] == row["prioridade_prevista"]:
                    acertos_teste += 1

        # 2. Ordenacao — Experimentos gravados em resultados/ordenacao/experimentos.csv
        experimentos = []
        exp_path = RESULTADOS / "ordenacao" / "experimentos.csv"
        if exp_path.exists():
            for row in _ler_csv(exp_path):
                experimentos.append(
                    {
                        "tamanho": int(row["tamanho"]),
                        "cenario": row["cenario"],
                        "algoritmo": row["algoritmo"],
                        "tempo_ms": float(row["tempo_ms"]),
                        "comparacoes": int(row["comparacoes"]),
                        "tipo_movimentacao": row["tipo_movimentacao"],
                        "trocas_ou_movimentacoes": int(row["trocas_ou_movimentacoes"]),
                        "memoria_pico_kb": float(row["memoria_pico_kb"]),
                        "ordenado_corretamente": row["ordenado_corretamente"] == "sim",
                    }
                )

        # 3. Grafos — Benchmark em grafo maior (vendedor com maior volume de pedidos)
        grafo_benchmark = self.executar_benchmark_grafo(200)

        # 4. Tabela Big O (Modulo 5)
        tabela_big_o = [
            {
                "modulo": "Modulo 2",
                "algoritmo": "ID3 (Entropia + Ganho)",
                "melhor": "O(n * a)",
                "medio": "O(n * a * d)",
                "pior": "O(n * a^2)",
                "espaco": "O(nos)",
                "observacao": "n = registros, a = atributos (2), d = profundidade da arvore.",
            },
            {
                "modulo": "Modulo 3",
                "algoritmo": "BFS (Busca em Largura)",
                "melhor": "O(V + E)",
                "medio": "O(V + E)",
                "pior": "O(V + E)",
                "espaco": "O(V)",
                "observacao": "Usa fila; encontra menor numero de arestas sem considerar pesos.",
            },
            {
                "modulo": "Modulo 3",
                "algoritmo": "DFS (Busca em Profundidade)",
                "melhor": "O(V + E)",
                "medio": "O(V + E)",
                "pior": "O(V + E)",
                "espaco": "O(V)",
                "observacao": "Usa recursao/pilha; explora ramos ate o limite sem otimizar custo.",
            },
            {
                "modulo": "Modulo 3",
                "algoritmo": "Dijkstra (Selecao linear)",
                "melhor": "O(V^2 + E)",
                "medio": "O(V^2 + E)",
                "pior": "O(V^2)",
                "espaco": "O(V)",
                "observacao": "Garante caminho de menor custo de prioridade com pesos nao negativos.",
            },
            {
                "modulo": "Modulo 4",
                "algoritmo": "Heap Sort",
                "melhor": "O(n log n)",
                "medio": "O(n log n)",
                "pior": "O(n log n)",
                "espaco": "O(1)",
                "observacao": "Consistente em todos os cenarios e menor uso de memoria auxiliar.",
            },
            {
                "modulo": "Modulo 4",
                "algoritmo": "Quick Sort (Lomuto fixo)",
                "melhor": "O(n log n)",
                "medio": "O(n log n)",
                "pior": "O(n^2)",
                "espaco": "O(log n)",
                "observacao": "Mais rapido em dados aleatorios; degrada para O(n^2) em entradas ordenadas/inversas.",
            },
            {
                "modulo": "Modulo 4",
                "algoritmo": "Merge Sort",
                "melhor": "O(n log n)",
                "medio": "O(n log n)",
                "pior": "O(n log n)",
                "espaco": "O(n)",
                "observacao": "Estavel e com menor numero de comparacoes; maior pico de memoria auxiliar.",
            },
        ]

        resumo = {
            "id3": {
                "registros_treino": len(treino),
                "distribuicao_classes": contagem_classes,
                "entropia_conjunto": round(h_s, 6),
                "ganhos": ganhos,
                "atributo_mais_relevante": max(ganhos, key=lambda g: g["ganho"])["atributo"],
                "arvore": self.arvore_dict,
                "regras": regras,
                "teste": {
                    "total": total_teste,
                    "acertos": acertos_teste,
                    "acuracia_pct": round((acertos_teste / total_teste) * 100.0, 2)
                    if total_teste
                    else 0.0,
                },
            },
            "ordenacao": {
                "total_catalogo": len(self.produtos),
                "experimentos": experimentos,
            },
            "grafos": grafo_benchmark,
            "complexidade_big_o": tabela_big_o,
        }
        self.resumo_laboratorio_cache = resumo
        return resumo

    def _vendedor_benchmark_grafo(self) -> str:
        if not self.vendedores:
            return VENDEDOR_PADRAO
        maior = max(self.vendedores.values(), key=lambda v: v["total_pedidos"])
        return maior["id_vendedor"]

    def executar_benchmark_grafo(
        self, quantidade_pedidos: int = 200
    ) -> dict[str, Any]:
        """Executa BFS, DFS e Dijkstra em um grafo real maior (ate 450 entregas)."""
        id_vendedor = self._vendedor_benchmark_grafo()
        pedidos = self.pedidos_por_vendedor.get(id_vendedor, [])
        if not pedidos:
            return {
                "vendedor_padrao": id_vendedor,
                "quantidade_pedidos": 0,
                "resumo_grafo": None,
                "comparacao_buscas": None,
            }

        limite = max(10, min(int(quantidade_pedidos), 450, len(pedidos)))
        amostra = [{"id_pedido": p["id_pedido"]} for p in pedidos[:limite]]
        resultado = self.gerar_rota_e_buscas(id_vendedor, amostra)
        return {
            "vendedor_padrao": id_vendedor,
            "quantidade_pedidos": limite,
            "resumo_grafo": resultado["resumo_grafo"],
            "comparacao_buscas": resultado["comparacao_buscas"],
        }

    def recalcular_experimentos_ordenacao(
        self, cenario: str = "aleatorio"
    ) -> dict[str, Any]:
        """Executa ao vivo os 3 algoritmos de ordenacao em 100..10.000 itens com nova semente."""
        if cenario not in ("aleatorio", "ordenado", "inverso"):
            cenario = "aleatorio"

        tamanhos = (100, 500, 1000, 5000, 10000)
        semente = random.SystemRandom().randint(100_000, 999_999)
        gerador = random.Random(semente)
        inicio_total = time.perf_counter()

        experimentos: list[dict[str, Any]] = []
        base = self.produtos
        ordem_algoritmos = ("heap", "quick", "merge")

        for tamanho in tamanhos:
            n = min(tamanho, len(base))
            amostra = gerador.sample(base, n)
            if cenario == "ordenado":
                dados_entrada = merge_sort(amostra, chave="preco_medio", reverso=False)[
                    "dados"
                ]
            elif cenario == "inverso":
                dados_entrada = merge_sort(amostra, chave="preco_medio", reverso=True)[
                    "dados"
                ]
            else:
                dados_entrada = amostra

            for chave_alg in ordem_algoritmos:
                nome_alg, funcao, tipo_mov, _, _ = ALGORITMOS_ORDENACAO[chave_alg]

                inicio = time.perf_counter()
                resultado = funcao(dados_entrada, chave="preco_medio", reverso=False)
                tempo_ms = (time.perf_counter() - inicio) * 1000.0

                valido = _esta_ordenado(
                    resultado["dados"], chave="preco_medio", reverso=False
                )

                # Medicao real de pico de memoria via tracemalloc (evita desaceleracao 4x
                # apenas no pior caso O(n^2) do Quick Sort com n >= 5.000)
                if chave_alg == "quick" and cenario != "aleatorio" and n >= 5000:
                    memoria_pico_kb = sys.getsizeof(resultado["dados"]) / 1024.0
                else:
                    with self._lock_memoria:
                        tracemalloc.start()
                        funcao(dados_entrada, chave="preco_medio", reverso=False)
                        _, pico_bytes = tracemalloc.get_traced_memory()
                        tracemalloc.stop()
                    memoria_pico_kb = pico_bytes / 1024.0

                operacoes = resultado["operacoes"]
                experimentos.append(
                    {
                        "tamanho": n,
                        "cenario": cenario,
                        "algoritmo": nome_alg,
                        "tempo_ms": round(tempo_ms, 3),
                        "comparacoes": int(operacoes["comparacoes"]),
                        "tipo_movimentacao": tipo_mov,
                        "trocas_ou_movimentacoes": int(operacoes[tipo_mov]),
                        "memoria_pico_kb": round(memoria_pico_kb, 2),
                        "ordenado_corretamente": valido,
                    }
                )

        tempo_total_ms = round((time.perf_counter() - inicio_total) * 1000.0, 1)
        return {
            "cenario": cenario,
            "semente": semente,
            "tempo_total_ms": tempo_total_ms,
            "executado_em": datetime.now().strftime("%H:%M:%S"),
            "experimentos": experimentos,
        }
