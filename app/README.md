# LogisticLab — Aplicação Web (Camada Visual + API)

Esta pasta contém toda a interface web e a API HTTP de integração, completamente separadas dos algoritmos originais em `src/`, dos dados em `data/` e dos relatórios em `resultados/`.

## Estrutura

```
app/
├── backend/
│   ├── server.py     # Servidor HTTP Python (stdlib, sem dependências extras)
│   ├── services.py   # Integração direta com src/ordenacao, src/id3, src/grafos e src/preparacao
│   └── geo_br.py     # Coordenadas de cidades brasileiras para o mapa Leaflet
└── frontend/         # React 19 + TypeScript + Tailwind CSS v4 + LiquidGlass UI (WebGL2) + Leaflet + Recharts
```

## Como executar

1. **Subir a API Python** (na raiz do repositório):
   ```bash
   python3 app/backend/server.py
   ```
   A API ficará ativa em `http://127.0.0.1:8000` (e também serve automaticamente o build de produção de `app/frontend/dist`, caso exista).

2. **Subir o frontend em modo desenvolvimento** (em outro terminal):
   ```bash
   npm --prefix app/frontend run dev
   ```
   Acesse `http://localhost:5173`.
