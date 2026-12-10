"""Rota otimizada exata com Dijkstra em grafo de estados (bitmask) e calibracao automatica.

Politica do modelo:
- Origem fixa no vendedor (posicao 0); todos os ``n`` pedidos selecionados devem
  ser atendidos exatamente uma vez.
- Ultima parada sempre automatica (destino aberto): qualquer estado valido com
  todos os pedidos atendidos encerra a busca, sem retorno obrigatorio ao vendedor.
- Urgencias fixas por prioridade ID3: alta = 3, media = 2, baixa = 1.
- Custo de transicao no grafo de estados:
      custo(i -> j) = distancia_estimada_km(i, j) * (1 + lambda * soma_urgencia_pendentes)
  onde ``soma_urgencia_pendentes`` conta os pedidos pendentes ANTES de percorrer
  o trecho ``i -> j`` (o destino ``j`` deixa de contribuir apenas apos atendido).
- Calibracao automatica do peso de urgencia (sem entrada manual na interface):
  - Politica de desvio maximo: ate ``+10%`` de distancia estimada em relacao a
    rota de referencia de menor distancia (``alpha = 0``, ``lambda = 0``).
  - Grade normalizada pelo tamanho do lote: ``lambda = alpha / soma_urgencias_iniciais``
    com ``alpha in (0.0, 0.25, 0.5, 1.0, 2.0)``.
  - Todas as candidatas sao comparadas pela mesma metrica comum de
    ``espera_ponderada = soma(urgencia_p * distancia_acumulada_ate_p)``, nunca
    comparando custos ponderados calculados com ``lambda`` diferentes entre si.
"""

from __future__ import annotations

import heapq
from typing import Any, Sequence

URGENCIA_PRIORIDADE: dict[str, int] = {
    "alta": 3,
    "media": 2,
    "baixa": 1,
}

LIMITE_PEDIDOS_EXATO: int = 12

# Politica documentada de calibracao automatica de urgencia:
# aceita no maximo +10% de desvio na distancia estimada em relacao a referencia (lambda = 0).
LIMITE_DESVIO_DISTANCIA_PCT: float = 0.10
GRADE_ALFA_CALIBRACAO: tuple[float, ...] = (0.0, 0.25, 0.5, 1.0, 2.0)


def urgencia_da_prioridade(prioridade: str) -> int:
    chave = str(prioridade).strip().lower()
    if chave not in URGENCIA_PRIORIDADE:
        raise ValueError(
            f"Prioridade invalida para o modelo de urgencia: {prioridade!r}."
        )
    return URGENCIA_PRIORIDADE[chave]


def custo_aresta_estado(
    distancia_estimada_km: float,
    soma_urgencia_pendentes: int,
    fator_lambda: float,
) -> float:
    return float(distancia_estimada_km) * (
        1.0 + float(fator_lambda) * int(soma_urgencia_pendentes)
    )


def avaliar_sequencia_rota(
    matriz_distancias: Sequence[Sequence[float]],
    urgencias: Sequence[int],
    sequencia_indices: Sequence[int],
    fator_lambda: float = 0.0,
) -> dict[str, Any]:
    """Avalia uma sequencia completa de pedidos (indices 0..n-1).

    Calcula sempre:
    - ``distancia_total_km``: soma das distancias estimadas de todos os trechos.
    - ``espera_ponderada``: soma de ``urgencia_p * distancia_acumulada_ate_p``
      (metrica comum independente de lambda para comparar candidatas).
    - ``custo_objetivo``: ``distancia_total_km + fator_lambda * espera_ponderada``,
      identico a soma dos custos das arestas no grafo de estados para esse lambda.
    """
    n = len(urgencias)
    if len(sequencia_indices) != n or len(set(sequencia_indices)) != n:
        raise ValueError("A sequencia deve conter cada pedido exatamente uma vez.")
    if fator_lambda < 0:
        raise ValueError("O fator lambda deve ser maior ou igual a zero.")

    soma_pendentes = sum(int(u) for u in urgencias)
    pos_atual = 0
    dist_acum = 0.0
    espera_ponderada = 0.0
    custo_acum = 0.0
    trechos: list[dict[str, Any]] = []

    for ordem, idx_pedido in enumerate(sequencia_indices, start=1):
        if not (0 <= idx_pedido < n):
            raise ValueError(f"Indice de pedido fora do intervalo: {idx_pedido}.")
        pos_prox = idx_pedido + 1
        dist_km = float(matriz_distancias[pos_atual][pos_prox])
        if dist_km < 0:
            raise ValueError("As distancias nao podem ser negativas.")

        urgencia_dest = int(urgencias[idx_pedido])
        multiplicador = 1.0 + float(fator_lambda) * soma_pendentes
        custo_trecho = dist_km * multiplicador

        dist_acum += dist_km
        custo_acum += custo_trecho
        espera_pedido = urgencia_dest * dist_acum
        espera_ponderada += espera_pedido

        trechos.append(
            {
                "ordem": ordem,
                "origem_pos": pos_atual,
                "destino_pos": pos_prox,
                "pedido_idx": idx_pedido,
                "urgencia_destino": urgencia_dest,
                "soma_urgencia_pendentes": soma_pendentes,
                "fator_multiplicador": round(multiplicador, 4),
                "distancia_trecho_km": round(dist_km, 2),
                "distancia_acumulada_km": round(dist_acum, 2),
                "espera_ponderada_pedido": round(espera_pedido, 2),
                "espera_ponderada_acumulada": round(espera_ponderada, 2),
                "custo_trecho": round(custo_trecho, 4),
                "custo_acumulado": round(custo_acum, 4),
            }
        )

        # Pedido deixa de contribuir na soma pendente somente apos ser atendido
        soma_pendentes -= urgencia_dest
        pos_atual = pos_prox

    return {
        "ordem_indices": list(sequencia_indices),
        "distancia_total_km": round(dist_acum, 2),
        "distancia_total_km_bruta": dist_acum,
        "espera_ponderada": round(espera_ponderada, 2),
        "espera_ponderada_bruta": espera_ponderada,
        "custo_objetivo": round(custo_acum, 4),
        "trechos": trechos,
    }


def dijkstra_rota_otimizada(
    matriz_distancias: Sequence[Sequence[float]],
    urgencias: Sequence[int],
    fator_lambda: float = 0.0,
    limite_pedidos: int = LIMITE_PEDIDOS_EXATO,
) -> dict[str, Any]:
    """Busca exata com Dijkstra sobre estados (pos, mask) e destino final aberto.

    Parte do vendedor ``(pos=0, mask=0)`` e encerra ao retirar da fila de
    prioridade o primeiro estado valido em que todos os ``n`` pedidos foram
    atendidos (``mask == (1 << n) - 1``). A ultima entrega dessa sequencia e a
    ultima parada escolhida automaticamente, sem retorno obrigatorio ao vendedor.
    """
    n = len(urgencias)
    if n < 1:
        raise ValueError("Selecione ao menos 1 pedido para calcular a rota otimizada.")
    if n > limite_pedidos:
        raise ValueError(
            f"A busca exata e limitada a {limite_pedidos} pedidos selecionados "
            f"(recebidos: {n}), pois o grafo de estados cresce em O(n * 2^n). "
            f"Reduza a selecao para ate {limite_pedidos} pedidos."
        )
    if fator_lambda < 0:
        raise ValueError("O fator lambda deve ser maior ou igual a zero.")
    if len(matriz_distancias) != n + 1 or any(
        len(linha) != n + 1 for linha in matriz_distancias
    ):
        raise ValueError("Matriz de distancias deve ter dimensao (n + 1) x (n + 1).")

    urgencias_int = [int(u) for u in urgencias]
    if any(u <= 0 for u in urgencias_int):
        raise ValueError("Todas as urgencias devem ser inteiros positivos.")

    matriz_float = [[float(d) for d in linha] for linha in matriz_distancias]
    for linha in matriz_float:
        for dist in linha:
            if dist < 0:
                raise ValueError("As distancias da matriz nao podem ser negativas.")

    # Pre-calcula soma das urgencias pendentes para cada mascara em O(2^n)
    total_mascaras = 1 << n
    soma_pendentes = [0] * total_mascaras
    soma_pendentes[0] = sum(urgencias_int)
    for mask in range(1, total_mascaras):
        lsb = mask & -mask
        bit = lsb.bit_length() - 1
        soma_pendentes[mask] = soma_pendentes[mask ^ lsb] - urgencias_int[bit]

    full_mask = total_mascaras - 1
    # Empacotamento compacto de estado: (mask << shift) | pos (pos em 0..n)
    shift = (n + 1).bit_length()
    pos_mask = (1 << shift) - 1
    total_slots = total_mascaras << shift

    infinito = float("inf")
    melhor_custo = [infinito] * total_slots
    predecessor = [-1] * total_slots

    estado_inicial = 0  # mask=0, pos=0
    melhor_custo[estado_inicial] = 0.0
    fila: list[tuple[float, int]] = [(0.0, estado_inicial)]

    estados_retirados = 0
    estados_gerados = 1
    transicoes_avaliadas = 0
    relaxamentos_aceitos = 0
    estado_final = -1

    heappop = heapq.heappop
    heappush = heapq.heappush
    lam = float(fator_lambda)

    while fila:
        custo_atual, estado = heappop(fila)
        if custo_atual > melhor_custo[estado]:
            continue
        estados_retirados += 1

        mask = estado >> shift
        if mask == full_mask:
            estado_final = estado
            break

        pos = estado & pos_mask
        multiplicador = 1.0 + lam * soma_pendentes[mask]
        linha_dist = matriz_float[pos]

        bits = full_mask & ~mask
        while bits:
            lsb = bits & -bits
            j = lsb.bit_length() - 1
            bits ^= lsb

            transicoes_avaliadas += 1
            prox_pos = j + 1
            prox_estado = ((mask | lsb) << shift) | prox_pos
            novo_custo = custo_atual + linha_dist[prox_pos] * multiplicador

            anterior = melhor_custo[prox_estado]
            if novo_custo < anterior:
                if anterior == infinito:
                    estados_gerados += 1
                melhor_custo[prox_estado] = novo_custo
                predecessor[prox_estado] = estado
                relaxamentos_aceitos += 1
                heappush(fila, (novo_custo, prox_estado))

    if estado_final < 0:
        raise RuntimeError("Nao foi possivel encontrar uma rota valida para os pedidos.")

    # Reconstrucao da sequencia pelos predecessores
    caminho_estados: list[int] = []
    cursor = estado_final
    while cursor >= 0:
        caminho_estados.append(cursor)
        cursor = predecessor[cursor]
    caminho_estados.reverse()

    ordem_indices = [(st & pos_mask) - 1 for st in caminho_estados[1:]]
    avaliacao = avaliar_sequencia_rota(
        matriz_distancias=matriz_float,
        urgencias=urgencias_int,
        sequencia_indices=ordem_indices,
        fator_lambda=lam,
    )

    return {
        "ordem_indices": ordem_indices,
        "ultima_parada_idx": ordem_indices[-1],
        "distancia_total_km": avaliacao["distancia_total_km"],
        "distancia_total_km_bruta": avaliacao["distancia_total_km_bruta"],
        "espera_ponderada": avaliacao["espera_ponderada"],
        "espera_ponderada_bruta": avaliacao["espera_ponderada_bruta"],
        "custo_objetivo": avaliacao["custo_objetivo"],
        "trechos": avaliacao["trechos"],
        "fator_lambda": lam,
        "operacoes": {
            "estados_retirados": estados_retirados,
            "estados_gerados": estados_gerados,
            "transicoes_avaliadas": transicoes_avaliadas,
            "relaxamentos_aceitos": relaxamentos_aceitos,
        },
    }


def calibrar_rota_otimizada(
    matriz_distancias: Sequence[Sequence[float]],
    urgencias: Sequence[int],
    limite_desvio_pct: float = LIMITE_DESVIO_DISTANCIA_PCT,
    grade_alfa: Sequence[float] = GRADE_ALFA_CALIBRACAO,
    limite_pedidos: int = LIMITE_PEDIDOS_EXATO,
) -> dict[str, Any]:
    """Seleciona automaticamente a melhor candidata na grade de pesos normalizados.

    Passos:
    1. Executa a referencia exata com ``alpha = 0`` (``lambda = 0``) e destino aberto.
    2. Gera candidatas para cada ``alpha`` da grade usando
       ``lambda = alpha / soma_urgencias_iniciais``.
    3. Compara todas as candidatas pela mesma metrica comum de ``espera_ponderada``
       (nunca comparando custos ponderados de ``lambda`` distintos entre si).
    4. Entre as candidatas que respeitam o limite de desvio de distancia
       (``<= +10%`` sobre a referencia), escolhe a de menor ``espera_ponderada``;
       em empate, menor distancia estimada e desempate deterministico. Se nenhuma
       candidata melhorar a espera da referencia, mantem a referencia.
    """
    n = len(urgencias)
    if n < 1:
        raise ValueError("Selecione ao menos 1 pedido para calcular a rota otimizada.")
    if n > limite_pedidos:
        raise ValueError(
            f"A busca exata e limitada a {limite_pedidos} pedidos selecionados "
            f"(recebidos: {n}), pois o grafo de estados cresce em O(n * 2^n). "
            f"Reduza a selecao para ate {limite_pedidos} pedidos."
        )
    if limite_desvio_pct < 0:
        raise ValueError("O limite de desvio percentual deve ser >= 0.")

    soma_urgencias_iniciais = sum(int(u) for u in urgencias)
    if soma_urgencias_iniciais <= 0:
        raise ValueError("A soma de urgencias iniciais deve ser positiva.")

    # Garante que 0.0 (referencia pura de menor distancia) esteja sempre na grade
    alfas_ordenados = sorted({0.0, *(float(a) for a in grade_alfa if float(a) >= 0.0)})

    # 1. Referencia exata (alpha = 0, lambda = 0)
    referencia = dijkstra_rota_otimizada(
        matriz_distancias=matriz_distancias,
        urgencias=urgencias,
        fator_lambda=0.0,
        limite_pedidos=limite_pedidos,
    )
    dist_ref = referencia["distancia_total_km_bruta"]
    espera_ref = referencia["espera_ponderada_bruta"]
    dist_max_permitida = dist_ref * (1.0 + float(limite_desvio_pct))

    # 2. Gera candidatas para a grade normalizada
    candidatas_completas: list[tuple[float, dict[str, Any], bool, float]] = []
    totais_ops = {
        "execucoes_dijkstra": 0,
        "estados_retirados": 0,
        "estados_gerados": 0,
        "transicoes_avaliadas": 0,
        "relaxamentos_aceitos": 0,
    }

    for alfa in alfas_ordenados:
        if alfa == 0.0:
            res = referencia
        else:
            lam = alfa / soma_urgencias_iniciais
            res = dijkstra_rota_otimizada(
                matriz_distancias=matriz_distancias,
                urgencias=urgencias,
                fator_lambda=lam,
                limite_pedidos=limite_pedidos,
            )

        totais_ops["execucoes_dijkstra"] += 1
        for chave in (
            "estados_retirados",
            "estados_gerados",
            "transicoes_avaliadas",
            "relaxamentos_aceitos",
        ):
            totais_ops[chave] += res["operacoes"][chave]

        dist_cand = res["distancia_total_km_bruta"]
        if dist_ref > 0.0:
            desvio_pct = ((dist_cand - dist_ref) / dist_ref) * 100.0
            respeita_limite = dist_cand <= dist_max_permitida + 1e-9
        else:
            desvio_pct = 0.0
            respeita_limite = dist_cand <= 1e-9

        candidatas_completas.append((alfa, res, respeita_limite, desvio_pct))

    # 3. Selecao entre candidatas admissiveis pela metrica comum de espera ponderada
    admissiveis = [item for item in candidatas_completas if item[2]]
    melhoram_espera = [
        item for item in admissiveis if item[1]["espera_ponderada_bruta"] < espera_ref - 1e-9
    ]

    if not melhoram_espera:
        # Nenhuma candidata admissivel melhorou a espera: mantem a referencia (alpha = 0)
        alfa_escolhido, escolhida, _, desvio_escolhido_pct = candidatas_completas[0]
    else:
        alfa_escolhido, escolhida, _, desvio_escolhido_pct = min(
            melhoram_espera,
            key=lambda item: (
                round(item[1]["espera_ponderada_bruta"], 6),
                round(item[1]["distancia_total_km_bruta"], 6),
                item[0],
                tuple(item[1]["ordem_indices"]),
            ),
        )

    reducao_espera_pct = (
        ((espera_ref - escolhida["espera_ponderada_bruta"]) / espera_ref) * 100.0
        if espera_ref > 0.0
        else 0.0
    )

    resumo_candidatas = [
        {
            "alfa": alfa,
            "fator_lambda": round(res["fator_lambda"], 6),
            "distancia_total_km": res["distancia_total_km"],
            "desvio_distancia_pct": round(desvio_pct, 2),
            "espera_ponderada": res["espera_ponderada"],
            "respeita_limite": respeita,
            "selecionada": alfa == alfa_escolhido,
            "ultima_parada_idx": res["ultima_parada_idx"],
        }
        for alfa, res, respeita, desvio_pct in candidatas_completas
    ]

    return {
        "ordem_indices": escolhida["ordem_indices"],
        "ultima_parada_idx": escolhida["ultima_parada_idx"],
        "distancia_total_km": escolhida["distancia_total_km"],
        "espera_ponderada": escolhida["espera_ponderada"],
        "trechos": escolhida["trechos"],
        "alfa_selecionado": alfa_escolhido,
        "fator_lambda_selecionado": round(escolhida["fator_lambda"], 6),
        "soma_urgencias_iniciais": soma_urgencias_iniciais,
        "politica_desvio_max_pct": round(float(limite_desvio_pct) * 100.0, 2),
        "desvio_distancia_pct": round(desvio_escolhido_pct, 2),
        "reducao_espera_pct": round(reducao_espera_pct, 2),
        "referencia": {
            "distancia_total_km": referencia["distancia_total_km"],
            "espera_ponderada": referencia["espera_ponderada"],
            "ultima_parada_idx": referencia["ultima_parada_idx"],
        },
        "candidatas": resumo_candidatas,
        "operacoes": totais_ops,
    }
