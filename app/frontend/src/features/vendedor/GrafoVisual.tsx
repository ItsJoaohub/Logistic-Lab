import { useMemo } from 'react'

import {
  formatarCidade,
  type RotaBuscasResponse,
  type VerticeGrafo,
} from '@/lib/api'
import type { ModoVisualizacaoRota } from './RotaMapa'

interface GrafoVisualProps {
  dados: RotaBuscasResponse
  modo: ModoVisualizacaoRota
  verticeSelecionado: string | null
  onSelecionarVertice?: (idVertice: string) => void
}

const COR_NO: Record<string, string> = {
  origem: '#38bdf8',
  alta: '#fb7185',
  media: '#fbbf24',
  baixa: '#34d399',
}

const COR_ARESTA_MODO: Record<ModoVisualizacaoRota, string> = {
  sequencial: '#38bdf8',
  dijkstra: '#a78bfa',
  bfs: '#34d399',
  dfs: '#fbbf24',
}

export function GrafoVisual({
  dados,
  modo,
  verticeSelecionado,
  onSelecionarVertice,
}: GrafoVisualProps) {
  const width = 620
  const height = 400
  const cx = width / 2
  const cy = height / 2

  const caminhoAtivo = useMemo(() => {
    if (modo === 'sequencial') {
      return dados.rota_sequencial.map((p) => p.id_vertice)
    }
    return dados.comparacao_buscas[modo].caminho
  }, [dados, modo])

  // Posiciona o vendedor no centro e os clientes ao redor na ordem da rota
  const posicoes = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>()
    const clientes = dados.vertices
      .filter((v) => v.tipo === 'cliente')
      .sort((a, b) => a.ordem_rota - b.ordem_rota)

    map.set(dados.origem, { x: cx, y: cy })

    const total = Math.max(clientes.length, 1)
    const rx = total > 10 ? 235 : 210
    const ry = total > 10 ? 155 : 140

    clientes.forEach((v, idx) => {
      const angulo = -Math.PI / 2 + (idx / total) * Math.PI * 2
      const anel = total > 14 && idx % 2 === 1 ? 0.72 : 1
      map.set(v.id_vertice, {
        x: cx + Math.cos(angulo) * rx * anel,
        y: cy + Math.sin(angulo) * ry * anel,
      })
    })
    return map
  }, [dados, cx, cy])

  const mapaVertices = useMemo(
    () => new Map<string, VerticeGrafo>(dados.vertices.map((v) => [v.id_vertice, v])),
    [dados.vertices],
  )

  const paresAtivos = useMemo(() => {
    const lista: { de: string; para: string; custo: number }[] = []
    const custoPorPar = new Map<string, number>()
    dados.arestas.forEach((a) => {
      custoPorPar.set(`${a.origem}|${a.destino}`, a.custo)
      custoPorPar.set(`${a.destino}|${a.origem}`, a.custo)
    })
    for (let i = 0; i < caminhoAtivo.length - 1; i++) {
      const de = caminhoAtivo[i]
      const para = caminhoAtivo[i + 1]
      lista.push({
        de,
        para,
        custo: custoPorPar.get(`${de}|${para}`) ?? 1,
      })
    }
    return lista
  }, [caminhoAtivo, dados.arestas])

  const ordemNoCaminho = useMemo(() => {
    const m = new Map<string, number>()
    caminhoAtivo.forEach((vid, i) => m.set(vid, i))
    return m
  }, [caminhoAtivo])

  const corAtiva = COR_ARESTA_MODO[modo]

  return (
    <div className="relative h-[400px] w-full overflow-hidden rounded-2xl border border-white/12 bg-[#070c17]">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-full w-full select-none">
        <defs>
          <marker
            id="seta-ativa"
            viewBox="0 0 10 10"
            refX="23"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill={corAtiva} />
          </marker>
          <radialGradient id="grafo-halo" cx="50%" cy="50%" r="55%">
            <stop offset="0%" stopColor="rgba(56,189,248,0.14)" />
            <stop offset="100%" stopColor="rgba(56,189,248,0)" />
          </radialGradient>
        </defs>

        <rect width={width} height={height} fill="url(#grafo-halo)" />

        {/* Arestas de fundo da estrutura do grafo */}
        {dados.arestas.map((aresta, idx) => {
          const p1 = posicoes.get(aresta.origem)
          const p2 = posicoes.get(aresta.destino)
          if (!p1 || !p2) return null
          return (
            <line
              key={idx}
              x1={p1.x}
              y1={p1.y}
              x2={p2.x}
              y2={p2.y}
              stroke="rgba(148, 163, 184, 0.14)"
              strokeWidth={1}
            />
          )
        })}

        {/* Arestas do caminho ativo (com peso da aresta e direcao) */}
        {paresAtivos.map((par, idx) => {
          const p1 = posicoes.get(par.de)
          const p2 = posicoes.get(par.para)
          if (!p1 || !p2) return null
          const mx = (p1.x + p2.x) / 2
          const my = (p1.y + p2.y) / 2
          return (
            <g key={`${par.de}-${par.para}-${idx}`}>
              <line
                x1={p1.x}
                y1={p1.y}
                x2={p2.x}
                y2={p2.y}
                stroke={corAtiva}
                strokeOpacity={0.22}
                strokeWidth={7}
                strokeLinecap="round"
              />
              <line
                x1={p1.x}
                y1={p1.y}
                x2={p2.x}
                y2={p2.y}
                stroke={corAtiva}
                strokeWidth={2.4}
                strokeLinecap="round"
                markerEnd="url(#seta-ativa)"
              />
              <g transform={`translate(${mx}, ${my})`}>
                <rect
                  x={-13}
                  y={-9}
                  width={26}
                  height={18}
                  rx={9}
                  fill="#0b1222"
                  stroke={corAtiva}
                  strokeOpacity={0.65}
                  strokeWidth={1}
                />
                <text
                  textAnchor="middle"
                  dy="0.35em"
                  fill="#f8fafc"
                  fontSize="9.5"
                  fontFamily="JetBrains Mono, monospace"
                  fontWeight={600}
                >
                  w={par.custo}
                </text>
              </g>
            </g>
          )
        })}

        {/* Vertices */}
        {dados.vertices.map((v) => {
          const pos = posicoes.get(v.id_vertice)
          if (!pos) return null
          const isOrigem = v.tipo === 'vendedor'
          const ativo = ordemNoCaminho.has(v.id_vertice)
          const selecionado =
            v.id_vertice === verticeSelecionado ||
            (modo !== 'sequencial' && v.id_vertice === dados.comparacao_buscas.destino)
          const cor = COR_NO[v.prioridade] ?? '#38bdf8'
          const raio = isOrigem ? 20 : selecionado ? 17 : 14
          const rotuloNumero = isOrigem
            ? 'CD'
            : modo === 'sequencial'
              ? String(v.ordem_rota)
              : ativo
                ? String(ordemNoCaminho.get(v.id_vertice))
                : '·'

          const labelY = pos.y >= cy ? pos.y + raio + 13 : pos.y - raio - 7

          return (
            <g
              key={v.id_vertice}
              className="cursor-pointer"
              opacity={ativo ? 1 : 0.45}
              onClick={() => onSelecionarVertice?.(v.id_vertice)}
            >
              {selecionado && (
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={raio + 6}
                  fill="none"
                  stroke="#ffffff"
                  strokeOpacity={0.5}
                  strokeWidth={1.5}
                  strokeDasharray="3 3"
                />
              )}
              <circle
                cx={pos.x}
                cy={pos.y}
                r={raio}
                fill={cor}
                stroke={selecionado ? '#ffffff' : 'rgba(255,255,255,0.85)'}
                strokeWidth={2}
              />
              <text
                x={pos.x}
                y={pos.y}
                textAnchor="middle"
                dy="0.35em"
                fill="#060911"
                fontSize={isOrigem ? '10.5' : '11'}
                fontFamily="JetBrains Mono, monospace"
                fontWeight={800}
              >
                {rotuloNumero}
              </text>
              <text
                x={pos.x}
                y={labelY}
                textAnchor="middle"
                fill="#e2e8f0"
                fontSize="10"
                fontWeight={ativo ? 600 : 400}
              >
                {v.cidade.length > 14 ? `${v.cidade.slice(0, 12)}…` : v.cidade}/{v.estado}
              </text>
            </g>
          )
        })}
      </svg>

      {/* Info de interacao */}
      <div className="pointer-events-none absolute top-3 left-3 rounded-xl border border-white/12 bg-slate-950/75 px-3 py-1.5 text-[11px] text-zinc-300 backdrop-blur-md">
        <span>
          {dados.resumo_grafo.total_vertices} vértices · {dados.resumo_grafo.total_arestas} arestas
          ponderadas
        </span>
      </div>

      {verticeSelecionado && mapaVertices.get(verticeSelecionado) && (
        <div className="pointer-events-none absolute bottom-3 left-3 rounded-xl border border-white/15 bg-slate-950/85 px-3 py-1.5 text-[11px] text-zinc-200 backdrop-blur-md">
          Selecionado:{' '}
          <strong>
            {formatarCidade(
              mapaVertices.get(verticeSelecionado)!.cidade,
              mapaVertices.get(verticeSelecionado)!.estado,
            )}
          </strong>{' '}
          ({mapaVertices.get(verticeSelecionado)!.prioridade})
        </div>
      )}
    </div>
  )
}
