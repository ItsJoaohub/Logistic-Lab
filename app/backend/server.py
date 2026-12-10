"""Servidor HTTP da camada web do Logistic-Lab.

Executa exclusivamente a partir de app/backend/, importando os algoritmos de
src/ via services.py. Nao requer dependencias externas alem da biblioteca
padrao do Python.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

DIR_ATUAL = Path(__file__).resolve().parent
if str(DIR_ATUAL) not in sys.path:
    sys.path.insert(0, str(DIR_ATUAL))

from services import LogisticLabStore  # noqa: E402

FRONTEND_DIST = DIR_ATUAL.parent / "frontend" / "dist"


def criar_handler(store: LogisticLabStore):
    class ApiHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            sys.stdout.write(f"[api] {self.address_string()} - {format % args}\n")

        def _enviar_cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _enviar_json(self, status: int, dados: Any) -> None:
            corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._enviar_cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def _ler_json(self) -> dict[str, Any]:
            tamanho = int(self.headers.get("Content-Length", "0") or "0")
            if tamanho <= 0:
                return {}
            bruto = self.rfile.read(tamanho).decode("utf-8")
            return json.loads(bruto) if bruto.strip() else {}

        def _servir_estatico(self, caminho_url: str) -> bool:
            if not FRONTEND_DIST.exists():
                return False
            rel = caminho_url.lstrip("/") or "index.html"
            alvo = (FRONTEND_DIST / rel).resolve()
            if not str(alvo).startswith(str(FRONTEND_DIST.resolve())):
                return False
            if not alvo.exists() or alvo.is_dir():
                alvo = FRONTEND_DIST / "index.html"
            if not alvo.exists():
                return False
            dados = alvo.read_bytes()
            tipo, _ = mimetypes.guess_type(str(alvo))
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", tipo or "application/octet-stream")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)
            return True

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(HTTPStatus.NO_CONTENT)
            self._enviar_cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            rota = unquote(parsed.path).rstrip("/") or "/"
            qs = parse_qs(parsed.query)

            def param(nome: str, padrao: str = "") -> str:
                valores = qs.get(nome)
                return valores[0] if valores else padrao

            try:
                if rota == "/api/health":
                    self._enviar_json(
                        HTTPStatus.OK,
                        {
                            "status": "ok",
                            "tempo_carga_ms": store.tempo_carga_ms,
                            "total_produtos": len(store.produtos),
                            "total_vendedores": len(store.vendedores),
                            "total_categorias": len(store.categorias),
                        },
                    )
                    return

                if rota == "/api/marketplace/produtos":
                    resultado = store.listar_produtos(
                        algoritmo=param("algoritmo", "merge"),
                        ordem=param("ordem", "desc"),
                        quantidade=param("quantidade", "1000"),
                        cenario=param("cenario", "aleatorio"),
                        categoria=param("categoria", "todas"),
                        busca=param("busca", ""),
                        pagina=int(param("pagina", "1") or "1"),
                        por_pagina=int(param("por_pagina", "24") or "24"),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/marketplace/comparar":
                    resultado = store.comparar_algoritmos_ordenacao(
                        quantidade=param("quantidade", "1000"),
                        cenario=param("cenario", "aleatorio"),
                        ordem=param("ordem", "desc"),
                        categoria=param("categoria", "todas"),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/vendedores":
                    vendedores = store.listar_vendedores(
                        busca=param("busca", ""),
                        limite=int(param("limite", "40") or "40"),
                    )
                    self._enviar_json(
                        HTTPStatus.OK,
                        {
                            "total_vendedores": len(store.vendedores),
                            "vendedores": vendedores,
                        },
                    )
                    return

                if rota.startswith("/api/vendedores/") and rota.endswith("/pedidos"):
                    partes = rota.split("/")
                    if len(partes) == 5:
                        id_vendedor = partes[3]
                        dados = store.obter_pedidos_vendedor(id_vendedor)
                        self._enviar_json(HTTPStatus.OK, dados)
                        return

                if rota == "/api/laboratorio/resumo":
                    self._enviar_json(HTTPStatus.OK, store.obter_resumo_laboratorio())
                    return

                if not rota.startswith("/api/") and self._servir_estatico(parsed.path):
                    return

                self._enviar_json(
                    HTTPStatus.NOT_FOUND, {"erro": f"Rota nao encontrada: {rota}"}
                )
            except KeyError as exc:
                self._enviar_json(HTTPStatus.NOT_FOUND, {"erro": str(exc)})
            except ValueError as exc:
                self._enviar_json(HTTPStatus.BAD_REQUEST, {"erro": str(exc)})
            except Exception as exc:
                self._enviar_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"erro": f"Erro interno: {exc}"},
                )

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            rota = unquote(parsed.path).rstrip("/")
            try:
                body = self._ler_json()

                if rota == "/api/marketplace/produtos":
                    criado = store.cadastrar_produto(body)
                    self._enviar_json(HTTPStatus.CREATED, {"produto": criado})
                    return

                if rota.startswith("/api/vendedores/") and rota.endswith("/pedidos"):
                    partes = rota.split("/")
                    if len(partes) == 5:
                        id_vendedor = partes[3]
                        criado = store.cadastrar_pedido_vendedor(id_vendedor, body)
                        self._enviar_json(HTTPStatus.CREATED, {"pedido": criado})
                        return

                if rota == "/api/classificacao/executar":
                    resultado = store.classificar_pedidos_id3(
                        id_vendedor=str(body.get("id_vendedor", "")),
                        ids_pedidos=list(body.get("ids_pedidos", [])),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/grafos/rota":
                    resultado = store.gerar_rota_e_buscas(
                        id_vendedor=str(body.get("id_vendedor", "")),
                        pedidos_entrada=list(body.get("pedidos", [])),
                        destino_comparacao=body.get("destino_comparacao"),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/grafos/rota-otimizada":
                    resultado = store.calcular_rota_otimizada(
                        id_vendedor=str(body.get("id_vendedor", "")),
                        pedidos_entrada=list(body.get("pedidos", [])),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/laboratorio/recalcular-ordenacao":
                    resultado = store.recalcular_experimentos_ordenacao(
                        cenario=str(body.get("cenario", "aleatorio")),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                if rota == "/api/laboratorio/benchmark-grafo":
                    resultado = store.executar_benchmark_grafo(
                        quantidade_pedidos=int(body.get("quantidade_pedidos", 200)),
                    )
                    self._enviar_json(HTTPStatus.OK, resultado)
                    return

                self._enviar_json(
                    HTTPStatus.NOT_FOUND, {"erro": f"Rota nao encontrada: {rota}"}
                )
            except KeyError as exc:
                self._enviar_json(HTTPStatus.NOT_FOUND, {"erro": str(exc)})
            except ValueError as exc:
                self._enviar_json(HTTPStatus.BAD_REQUEST, {"erro": str(exc)})
            except Exception as exc:
                self._enviar_json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"erro": f"Erro interno: {exc}"},
                )

    return ApiHandler


def main() -> None:
    host = os.environ.get("LOGISTIC_LAB_HOST", "127.0.0.1")
    port = int(os.environ.get("LOGISTIC_LAB_PORT", "8000"))
    print("Carregando base de dados e algoritmos em memoria...")
    store = LogisticLabStore()
    print(
        f"Base carregada em {store.tempo_carga_ms} ms "
        f"({len(store.produtos)} produtos, {len(store.vendedores)} vendedores)."
    )
    servidor = ThreadingHTTPServer((host, port), criar_handler(store))
    print(f"API Logistic-Lab ativa em http://{host}:{port}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
