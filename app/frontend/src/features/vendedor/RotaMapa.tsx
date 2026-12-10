import L from 'leaflet'
import { useEffect, useRef } from 'react'

import {
  formatarCidade,
  formatarNumero,
  type RotaBuscasResponse,
  type RotaOtimizadaResponse,
  type VerticeGrafo,
} from '@/lib/api'

export type ModoVisualizacaoRota = 'otimizada' | 'dijkstra' | 'bfs' | 'dfs'

interface RotaMapaProps {
  dados: RotaBuscasResponse
  rotaOtimizada?: RotaOtimizadaResponse | null
  modo: ModoVisualizacaoRota
  verticeSelecionado: string | null
  onSelecionarVertice?: (idVertice: string) => void
}

const COR_PRIORIDADE: Record<string, string> = {
  origem: '#38bdf8',
  alta: '#fb7185',
  media: '#fbbf24',
  baixa: '#34d399',
}

const COR_LINHA_MODO: Record<ModoVisualizacaoRota, string> = {
  otimizada: '#e879f9',
  dijkstra: '#a78bfa',
  bfs: '#34d399',
  dfs: '#fbbf24',
}

function criarIconeVertice(
  vertice: VerticeGrafo,
  numero: number | string,
  destacado: boolean,
  ativoNoCaminho: boolean,
): L.DivIcon {
  const cor = COR_PRIORIDADE[vertice.prioridade] ?? '#38bdf8'
  const isOrigem = vertice.tipo === 'vendedor'
  const tamanho = isOrigem ? 34 : destacado ? 32 : 28
  const opacidade = ativoNoCaminho ? 1 : 0.42

  const html = `
    <div style="
      width: ${tamanho}px;
      height: ${tamanho}px;
      border-radius: 999px;
      background: ${isOrigem ? 'linear-gradient(135deg,#0284c7,#38bdf8)' : cor};
      color: #050811;
      font-weight: 800;
      font-size: ${isOrigem ? '11px' : '12px'};
      font-family: 'JetBrains Mono', monospace;
      display: flex;
      align-items: center;
      justify-content: center;
      border: 2.5px solid ${destacado ? '#ffffff' : 'rgba(255,255,255,0.85)'};
      box-shadow: 0 0 ${destacado ? '20px' : '12px'} ${cor}aa, 0 4px 12px rgba(0,0,0,0.55);
      opacity: ${opacidade};
      transition: transform 0.2s ease;
    ">${numero}</div>
  `
  return L.divIcon({
    html,
    className: '',
    iconSize: [tamanho, tamanho],
    iconAnchor: [tamanho / 2, tamanho / 2],
    popupAnchor: [0, -tamanho / 2],
  })
}

export function RotaMapa({
  dados,
  rotaOtimizada,
  modo,
  verticeSelecionado,
  onSelecionarVertice,
}: RotaMapaProps) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const mapRef = useRef<L.Map | null>(null)
  const layerRef = useRef<L.LayerGroup | null>(null)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current, {
      center: [-15.79, -47.88],
      zoom: 4,
      zoomControl: true,
      scrollWheelZoom: true,
    })

    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map)

    layerRef.current = L.layerGroup().addTo(map)
    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
      layerRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const group = layerRef.current
    if (!map || !group) return

    group.clearLayers()

    const mapaVertices = new Map<string, VerticeGrafo>(
      dados.vertices.map((v) => [v.id_vertice, v]),
    )

    const caminhoAtivo: string[] =
      modo === 'otimizada'
        ? rotaOtimizada
          ? rotaOtimizada.caminho
          : []
        : dados.comparacao_buscas[modo].caminho

    const paradaOtimizadaPorVertice = new Map(
      (rotaOtimizada?.rota_otimizada ?? []).map((p) => [p.id_vertice, p]),
    )

    const ordemNoCaminho = new Map<string, number>()
    caminhoAtivo.forEach((vid, idx) => {
      ordemNoCaminho.set(vid, idx)
    })

    // Desenha arestas secundarias sutis (estrutura do grafo) quando houver poucos nos
    if (dados.vertices.length <= 16) {
      dados.arestas.forEach((aresta) => {
        const a = mapaVertices.get(aresta.origem)
        const b = mapaVertices.get(aresta.destino)
        if (!a || !b) return
        L.polyline(
          [
            [a.lat, a.lon],
            [b.lat, b.lon],
          ],
          {
            color: 'rgba(148, 163, 184, 0.14)',
            weight: 1,
            interactive: false,
          },
        ).addTo(group)
      })
    }

    // Desenha o caminho destacado (Rota Otimizada ou pre-visualizacao didatica BFS/DFS/Dijkstra)
    const pontosLinha: [number, number][] = caminhoAtivo
      .map((vid) => mapaVertices.get(vid))
      .filter((v): v is VerticeGrafo => Boolean(v))
      .map((v) => [v.lat, v.lon])

    const corLinha = COR_LINHA_MODO[modo]
    if (pontosLinha.length >= 2) {
      L.polyline(pontosLinha, {
        color: corLinha,
        weight: 7,
        opacity: 0.24,
        interactive: false,
      }).addTo(group)

      L.polyline(pontosLinha, {
        color: corLinha,
        weight: 3,
        opacity: 0.95,
        dashArray: modo === 'otimizada' ? undefined : '8 6',
      }).addTo(group)
    }

    const boundsPoints: [number, number][] = []
    dados.vertices.forEach((v) => {
      boundsPoints.push([v.lat, v.lon])
      const ativo =
        modo === 'otimizada' && !rotaOtimizada ? true : ordemNoCaminho.has(v.id_vertice)
      const numero =
        v.tipo === 'vendedor'
          ? 'CD'
          : ordemNoCaminho.has(v.id_vertice)
            ? ordemNoCaminho.get(v.id_vertice)!
            : '·'

      const destacado =
        v.id_vertice === verticeSelecionado ||
        (modo === 'otimizada' && rotaOtimizada?.ultima_parada === v.id_vertice) ||
        (modo !== 'otimizada' && v.id_vertice === dados.comparacao_buscas.destino)

      const marker = L.marker([v.lat, v.lon], {
        icon: criarIconeVertice(v, numero, destacado, ativo),
        zIndexOffset: v.tipo === 'vendedor' ? 1000 : ativo ? 500 : 100,
      })

      const paradaOpt = paradaOtimizadaPorVertice.get(v.id_vertice)
      const titulo =
        v.tipo === 'vendedor'
          ? `Origem (Vendedor) — ${formatarCidade(v.cidade, v.estado)}`
          : modo === 'otimizada' && paradaOpt
            ? `Parada #${paradaOpt.ordem}${paradaOpt.id_vertice === rotaOtimizada?.ultima_parada ? ' (Última parada)' : ''} — ${formatarCidade(v.cidade, v.estado)}`
            : `${formatarCidade(v.cidade, v.estado)}`

      const detalhes =
        v.tipo === 'vendedor'
          ? `ID: ${v.id_referencia.slice(0, 12)}…`
          : modo === 'otimizada' && paradaOpt
            ? `Prioridade: <strong>${v.prioridade.toUpperCase()}</strong> (urgência ${paradaOpt.urgencia})<br/>Trecho: +${formatarNumero(paradaOpt.distancia_trecho_km)} km · acum. ${formatarNumero(paradaOpt.distancia_acumulada_km)} km<br/>Espera ponderada: ${formatarNumero(paradaOpt.espera_ponderada_pedido)}<br/>Pedido: ${v.id_pedido?.slice(0, 12)}…`
            : `Prioridade: <strong>${v.prioridade.toUpperCase()}</strong> (peso didático ${v.peso_prioridade})<br/>Pedido: ${v.id_pedido?.slice(0, 12)}…`

      marker.bindPopup(
        `<div style="font-size:12px;line-height:1.5"><strong>${titulo}</strong><br/>${detalhes}</div>`,
      )
      marker.on('click', () => {
        onSelecionarVertice?.(v.id_vertice)
      })
      marker.addTo(group)
    })

    if (boundsPoints.length > 0) {
      map.fitBounds(L.latLngBounds(boundsPoints), {
        padding: [42, 42],
        maxZoom: 11,
      })
    }
  }, [dados, rotaOtimizada, modo, verticeSelecionado, onSelecionarVertice])

  return (
    <div className="relative h-[400px] w-full overflow-hidden rounded-2xl border border-white/12 bg-[#080d18]">
      <div ref={containerRef} className="h-full w-full" />

      {/* Legenda flutuante sobre o mapa */}
      <div className="pointer-events-none absolute right-3 bottom-3 z-[400] flex flex-wrap items-center gap-2 rounded-2xl border border-white/15 bg-slate-950/80 px-3 py-1.5 text-[11px] text-zinc-200 backdrop-blur-md">
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-sky-400" /> CD Origem
        </span>
        {modo === 'otimizada' ? (
          <>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-rose-400" /> Alta (u=3)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-amber-400" /> Média (u=2)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-emerald-400" /> Baixa (u=1)
            </span>
          </>
        ) : (
          <>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-rose-400" /> Alta (1)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-amber-400" /> Média (5)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full bg-emerald-400" /> Baixa (12)
            </span>
          </>
        )}
      </div>
    </div>
  )
}
