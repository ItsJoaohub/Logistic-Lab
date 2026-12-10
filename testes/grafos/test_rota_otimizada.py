"""Suite de validacao da Rota Otimizada (destino livre + calibracao automatica).

Execucao:
    python3 -m unittest testes/grafos/test_rota_otimizada.py -v
"""

from __future__ import annotations

import itertools
import math
import random
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
for caminho in (RAIZ / "src" / "grafos", RAIZ / "app" / "backend"):
    if str(caminho) not in sys.path:
        sys.path.insert(0, str(caminho))

from montar_grafo import PESO_PRIORIDADE, VENDEDOR_PADRAO  # noqa: E402
from rota_otimizada import (  # noqa: E402
    GRADE_ALFA_CALIBRACAO,
    LIMITE_DESVIO_DISTANCIA_PCT,
    LIMITE_PEDIDOS_EXATO,
    URGENCIA_PRIORIDADE,
    avaliar_sequencia_rota,
    calibrar_rota_otimizada,
    dijkstra_rota_otimizada,
)
from services import LogisticLabStore  # noqa: E402


def forca_bruta_destino_livre(
    matriz_distancias: list[list[float]],
    urgencias: list[int],
    fator_lambda: float,
) -> dict:
    """Resolve exatamente por forca bruta todas as permutacoes com destino livre."""
    n = len(urgencias)
    melhor = None
    for perm in itertools.permutations(range(n)):
        av = avaliar_sequencia_rota(matriz_distancias, urgencias, perm, fator_lambda)
        if melhor is None or av["custo_objetivo"] < melhor["custo_objetivo"] - 1e-12:
            melhor = av
    assert melhor is not None
    return melhor


def matriz_euclidiana(pontos: list[tuple[float, float]]) -> list[list[float]]:
    m = len(pontos)
    mat = [[0.0] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            d = round(
                math.hypot(pontos[i][0] - pontos[j][0], pontos[i][1] - pontos[j][1]), 4
            )
            mat[i][j] = d
            mat[j][i] = d
    return mat


class TestRotaOtimizadaDestinoLivreECalibracao(unittest.TestCase):
    def test_equivalencia_destino_livre_contra_forca_bruta(self) -> None:
        rng = random.Random(2026)
        for n in (3, 4, 5, 6):
            for _ in range(6):
                pontos = [
                    (rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(n + 1)
                ]
                matriz = matriz_euclidiana(pontos)
                urgencias = [rng.choice([1, 2, 3]) for _ in range(n)]
                soma_u = sum(urgencias)

                for alfa in GRADE_ALFA_CALIBRACAO:
                    lam = alfa / soma_u
                    otimo = dijkstra_rota_otimizada(matriz, urgencias, fator_lambda=lam)
                    bruto = forca_bruta_destino_livre(matriz, urgencias, fator_lambda=lam)

                    # Cada pedido aparece exatamente uma vez, partindo do vendedor
                    self.assertEqual(len(otimo["ordem_indices"]), n)
                    self.assertEqual(set(otimo["ordem_indices"]), set(range(n)))
                    self.assertEqual(otimo["trechos"][0]["origem_pos"], 0)
                    self.assertEqual(otimo["ultima_parada_idx"], otimo["ordem_indices"][-1])

                    # Identidade exata: custo_objetivo == distancia + lambda * espera_ponderada
                    esperado_obj = (
                        otimo["distancia_total_km_bruta"]
                        + lam * otimo["espera_ponderada_bruta"]
                    )
                    self.assertTrue(
                        math.isclose(
                            otimo["custo_objetivo"], esperado_obj, rel_tol=1e-6, abs_tol=1e-3
                        )
                    )

                    # Custo exatamente igual ao otimo global de forca bruta
                    self.assertTrue(
                        math.isclose(
                            otimo["custo_objetivo"],
                            bruto["custo_objetivo"],
                            rel_tol=1e-7,
                            abs_tol=1e-3,
                        ),
                        f"Divergencia para n={n}, alfa={alfa}",
                    )

    def test_calibracao_antecipa_entrega_urgente_dentro_do_limite_10_pct(self) -> None:
        # Matriz metrica valida (desigualdade triangular satisfeita):
        #   0=Vendedor, 1=P0(baixa=1), 2=P1(alta=3), 3=P2(baixa=1)
        #   Ref [0, 1, 2] (0->P0->P1->P2): dist = 10 + 20 + 80 = 110 km
        #     espera = 1*10 + 3*30 + 1*110 = 210
        #   Urg [1, 0, 2] (0->P1->P0->P2): dist = 13 + 20 + 80 = 113 km (+2.73% <= 10%!)
        #     espera = 3*13 + 1*33 + 1*113 = 185 (< 210, reducao de 11.9%)
        matriz = [
            [0.0, 10.0, 13.0, 90.0],
            [10.0, 0.0, 20.0, 80.0],
            [13.0, 20.0, 0.0, 80.0],
            [90.0, 80.0, 80.0, 0.0],
        ]
        urgencias = [
            URGENCIA_PRIORIDADE["baixa"],  # P0
            URGENCIA_PRIORIDADE["alta"],   # P1
            URGENCIA_PRIORIDADE["baixa"],  # P2
        ]

        res = calibrar_rota_otimizada(matriz, urgencias)

        # Referencia pura (lambda=0) visita P0 (baixa) antes de P1 (alta)
        self.assertAlmostEqual(res["referencia"]["distancia_total_km"], 110.0, places=4)
        self.assertAlmostEqual(res["referencia"]["espera_ponderada"], 210.0, places=4)

        # Calibracao automatica antecipa P1 (alta) dentro do limite de +10% (+2.73%)
        self.assertEqual(res["ordem_indices"], [1, 0, 2])
        self.assertGreater(res["alfa_selecionado"], 0.0)
        self.assertAlmostEqual(res["distancia_total_km"], 113.0, places=4)
        self.assertLessEqual(res["desvio_distancia_pct"], LIMITE_DESVIO_DISTANCIA_PCT * 100.0)
        self.assertAlmostEqual(res["espera_ponderada"], 185.0, places=4)
        self.assertLess(res["espera_ponderada"], res["referencia"]["espera_ponderada"])

    def test_respeita_limite_desvio_rejeitando_candidata_acima_de_10_pct(self) -> None:
        # Geometria euclidiana 1D onde antecipar os 3 pedidos ALTA derruba a espera
        # quase pela metade (251 -> 131), mas exige +14.29% de distancia (> 10%):
        #   Vendedor (0, 0)
        #   P0 (BAIXA, u=1) em (-8, 0)
        #   P1 (ALTA,  u=3) em (10, 0)
        #   P2 (ALTA,  u=3) em (11, 0)
        #   P3 (ALTA,  u=3) em (12, 0)
        #
        #   Ref [0, 1, 2, 3]: 0->-8->10->11->12 => dist = 28.0 km, espera = 251.0
        #   Urg [1, 2, 3, 0]: 0->10->11->12->-8 => dist = 32.0 km (+14.29% > 10%!), espera = 131.0
        pontos = [
            (0.0, 0.0),   # vendedor
            (-8.0, 0.0),  # P0: baixa
            (10.0, 0.0),  # P1: alta
            (11.0, 0.0),  # P2: alta
            (12.0, 0.0),  # P3: alta
        ]
        matriz = matriz_euclidiana(pontos)
        urgencias = [
            URGENCIA_PRIORIDADE["baixa"],
            URGENCIA_PRIORIDADE["alta"],
            URGENCIA_PRIORIDADE["alta"],
            URGENCIA_PRIORIDADE["alta"],
        ]

        res = calibrar_rota_otimizada(matriz, urgencias)

        # Confirma que a grade realmente gerou candidatas acima de +10%
        rejeitadas = [c for c in res["candidatas"] if not c["respeita_limite"]]
        self.assertTrue(len(rejeitadas) >= 1)

        # E que a calibracao rejeitou o desvio excessivo e manteve a referencia [0, 1, 2, 3]
        self.assertEqual(res["ordem_indices"], [0, 1, 2, 3])
        self.assertEqual(res["alfa_selecionado"], 0.0)
        self.assertLessEqual(res["desvio_distancia_pct"], LIMITE_DESVIO_DISTANCIA_PCT * 100.0)

    def test_limite_exato_12_pedidos(self) -> None:
        n = LIMITE_PEDIDOS_EXATO + 1
        matriz = [[1.0 if i != j else 0.0 for j in range(n + 1)] for i in range(n + 1)]
        urgencias = [1] * n
        with self.assertRaises(ValueError) as ctx:
            calibrar_rota_otimizada(matriz, urgencias)
        self.assertIn("12", str(ctx.exception))


class TestIntegracaoBackendUnicaRota(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = LogisticLabStore()

    def test_rota_antiga_removida_e_comparativo_didatico_preservado(self) -> None:
        pedidos_vendedor = self.store.pedidos_por_vendedor[VENDEDOR_PADRAO]
        amostra_8 = [{"id_pedido": p["id_pedido"]} for p in pedidos_vendedor[:8]]

        res_grafo_a = self.store.gerar_rota_e_buscas(
            VENDEDOR_PADRAO,
            amostra_8,
            destino_comparacao=f"pedido:{amostra_8[0]['id_pedido']}",
        )
        res_grafo_b = self.store.gerar_rota_e_buscas(
            VENDEDOR_PADRAO,
            amostra_8,
            destino_comparacao=f"pedido:{amostra_8[-1]['id_pedido']}",
        )

        # 1. Rota antiga removida de verdade
        self.assertNotIn("rota_sequencial", res_grafo_a)
        self.assertNotIn("distancia_total_rota_km", res_grafo_a["resumo_grafo"])
        self.assertNotIn("custo_total_rota", res_grafo_a["resumo_grafo"])
        for v in res_grafo_a["vertices"]:
            self.assertNotIn("ordem_rota", v)

        # 2. Comparativo didatico BFS/DFS/Dijkstra preservado com pesos 1/5/12
        self.assertEqual(PESO_PRIORIDADE, {"alta": 1, "media": 5, "baixa": 12})
        self.assertEqual(
            res_grafo_a["comparacao_buscas"]["destino"],
            f"pedido:{amostra_8[0]['id_pedido']}",
        )
        self.assertEqual(
            res_grafo_b["comparacao_buscas"]["destino"],
            f"pedido:{amostra_8[-1]['id_pedido']}",
        )
        for alg in ("bfs", "dfs", "dijkstra"):
            self.assertIn(alg, res_grafo_a["comparacao_buscas"])
            self.assertIn(alg, res_grafo_b["comparacao_buscas"])

        # 3. Otimizacao independe totalmente do destino do comparativo e nunca fixa destino entre execucoes
        opt_1 = self.store.calcular_rota_otimizada(VENDEDOR_PADRAO, amostra_8)
        opt_2 = self.store.calcular_rota_otimizada(VENDEDOR_PADRAO, amostra_8)
        self.assertEqual(opt_1["caminho"], opt_2["caminho"])
        self.assertEqual(opt_1["ultima_parada"], opt_2["ultima_parada"])
        self.assertEqual(opt_1["caminho"][0], f"vendedor:{VENDEDOR_PADRAO}")
        self.assertEqual(len(opt_1["caminho"]) - 1, 8)
        self.assertEqual(len(set(opt_1["caminho"][1:])), 8)
        self.assertNotIn("comparacao_sequencial", opt_1)
        self.assertLessEqual(opt_1["calibracao"]["desvio_distancia_pct"], 10.0)

        # Removendo a ultima parada anterior e reexecutando, escolhe uma nova ultima parada livremente
        sem_ultima = [
            p
            for p in amostra_8
            if f"pedido:{p['id_pedido']}" != opt_1["ultima_parada"]
        ]
        opt_sem_ultima = self.store.calcular_rota_otimizada(VENDEDOR_PADRAO, sem_ultima)
        self.assertEqual(len(opt_sem_ultima["caminho"]) - 1, 7)
        self.assertNotEqual(opt_sem_ultima["ultima_parada"], opt_1["ultima_parada"])

    def test_vendedor_real_antecipa_urgente_e_latencia_12_pedidos(self) -> None:
        # Vendedor real de Guarulhos/SP onde a calibracao automatica antecipa urgentes
        # reduzindo a espera ponderada em ~29% com desvio < 10%
        vid_guarulhos = "c60b801f2f0047a73080886259881b25"
        if vid_guarulhos in self.store.pedidos_por_vendedor:
            amostra = [
                {"id_pedido": p["id_pedido"]}
                for p in self.store.pedidos_por_vendedor[vid_guarulhos][:8]
            ]
            res_g = self.store.calcular_rota_otimizada(vid_guarulhos, amostra)
            self.assertGreater(res_g["calibracao"]["alfa_selecionado"], 0.0)
            self.assertLessEqual(res_g["calibracao"]["desvio_distancia_pct"], 10.0)
            self.assertGreater(res_g["calibracao"]["reducao_espera_pct"], 0.0)

        # Medicao com 12 pedidos (limite maximo) + rejeicao com 13 pedidos
        pedidos_padrao = self.store.pedidos_por_vendedor[VENDEDOR_PADRAO]
        amostra_12 = [{"id_pedido": p["id_pedido"]} for p in pedidos_padrao[:12]]
        res_12 = self.store.calcular_rota_otimizada(VENDEDOR_PADRAO, amostra_12)
        self.assertEqual(len(res_12["caminho"]) - 1, 12)
        self.assertEqual(len(set(res_12["caminho"][1:])), 12)
        self.assertEqual(res_12["operacoes"]["execucoes_dijkstra"], len(GRADE_ALFA_CALIBRACAO))
        self.assertLess(res_12["tempo_ms"], 2000.0)

        amostra_13 = [{"id_pedido": p["id_pedido"]} for p in pedidos_padrao[:13]]
        with self.assertRaises(ValueError) as ctx:
            self.store.calcular_rota_otimizada(VENDEDOR_PADRAO, amostra_13)
        self.assertIn("12", str(ctx.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
