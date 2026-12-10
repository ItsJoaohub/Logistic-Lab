import {
  Add01Icon,
  CheckmarkCircle02Icon,
  ContainerTruck01Icon,
  GitBranchIcon,
  HierarchyCircle01Icon,
  Location01Icon,
  MapsCircle01Icon,
  Route01Icon,
  SparklesIcon,
} from '@hugeicons/core-free-icons'
import { HugeiconsIcon } from '@hugeicons/react'
import { useCallback, useEffect, useMemo, useState } from 'react'

import {
  GlassActionButton,
  GlassButton,
  GlassTabs,
} from '@/components/liquid-glass'
import {
  GlassDialog,
  GlassDialogClose,
  GlassDialogContent,
  GlassDialogDescription,
  GlassDialogFooter,
  GlassDialogTitle,
} from '@/components/liquid-glass/glass-dialog'
import { GlassInput } from '@/components/liquid-glass/glass-input'
import { GlassSelect } from '@/components/liquid-glass/glass-select'
import { toast } from '@/components/liquid-glass/glass-toast'
import {
  api,
  formatarCidade,
  formatarMoeda,
  formatarNumero,
  type ClassificacaoItem,
  type PedidoVendedor,
  type RotaBuscasResponse,
  type Vendedor,
} from '@/lib/api'
import { GrafoVisual } from './GrafoVisual'
import { RotaMapa, type ModoVisualizacaoRota } from './RotaMapa'

const BADGE_PRIORIDADE: Record<string, string> = {
  alta: 'border-rose-400/40 bg-rose-500/20 text-rose-200',
  media: 'border-amber-400/40 bg-amber-500/20 text-amber-200',
  baixa: 'border-emerald-400/40 bg-emerald-500/20 text-emerald-200',
  origem: 'border-sky-400/40 bg-sky-500/20 text-sky-200',
}

const MODO_TABS = [
  { value: 'sequencial' as const, label: 'Rota (1 → N)' },
  { value: 'dijkstra' as const, label: 'Dijkstra' },
  { value: 'bfs' as const, label: 'BFS (Largura)' },
  { value: 'dfs' as const, label: 'DFS (Profundidade)' },
]

export function VendedorView() {
  const [vendedores, setVendedores] = useState<Vendedor[]>([])
  const [vendedorId, setVendedorId] = useState<string>('')
  const [vendedorAtual, setVendedorAtual] = useState<Vendedor | null>(null)
  const [pedidos, setPedidos] = useState<PedidoVendedor[]>([])
  const [ufs, setUfs] = useState<string[]>([])
  const [carregandoPedidos, setCarregandoPedidos] = useState(false)

  // Selecao e classificacao ID3
  const [selecionados, setSelecionados] = useState<Set<string>>(new Set())
  const [classificacoes, setClassificacoes] = useState<Record<string, ClassificacaoItem>>({})
  const [tempoClassificacao, setTempoClassificacao] = useState<number | null>(null)
  const [classificando, setClassificando] = useState(false)

  // Grafo, Mapa e Buscas
  const [rotaDados, setRotaDados] = useState<RotaBuscasResponse | null>(null)
  const [modoRota, setModoRota] = useState<ModoVisualizacaoRota>('sequencial')
  const [verticeSelecionado, setVerticeSelecionado] = useState<string | null>(null)
  const [rotaResetKey, setRotaResetKey] = useState(0)

  // Modal de cadastro de novo pedido (Modulo 1 CRUD + Teste ID3 ao vivo)
  const [dialogPedido, setDialogPedido] = useState(false)
  const [novaCidade, setNovaCidade] = useState('rio de janeiro')
  const [novaUf, setNovaUf] = useState('RJ')
  const [novoPrazo, setNovoPrazo] = useState('8')
  const [novoValor, setNovoValor] = useState('289.90')
  const [salvandoPedido, setSalvandoPedido] = useState(false)

  // Carrega lista de vendedores na inicializacao
  useEffect(() => {
    api
      .listarVendedores('', 30)
      .then((res) => {
        setVendedores(res.vendedores)
        if (res.vendedores.length > 0) {
          setVendedorId(res.vendedores[0].id_vendedor)
        }
      })
      .catch((e) => {
        toast.error(e instanceof Error ? e.message : 'Erro ao carregar vendedores')
      })
  }, [])

  // Carrega pedidos do vendedor selecionado
  const carregarPedidos = useCallback(async (id: string) => {
    if (!id) return
    setCarregandoPedidos(true)
    try {
      const res = await api.pedidosVendedor(id)
      setVendedorAtual(res.vendedor)
      setPedidos(res.pedidos)
      setUfs(res.ufs_disponiveis)
      // Pre-seleciona os 8 primeiros pedidos para agilizar o teste
      setSelecionados(new Set(res.pedidos.slice(0, 8).map((p) => p.id_pedido)))
      setClassificacoes({})
      setTempoClassificacao(null)
      setRotaDados(null)
      setVerticeSelecionado(null)
      setRotaResetKey((k) => k + 1)
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Erro ao carregar pedidos do vendedor')
    } finally {
      setCarregandoPedidos(false)
    }
  }, [])

  useEffect(() => {
    if (vendedorId) {
      void carregarPedidos(vendedorId)
    }
  }, [vendedorId, carregarPedidos])

  const alternarPedido = (idPedido: string) => {
    setSelecionados((prev) => {
      const next = new Set(prev)
      if (next.has(idPedido)) next.delete(idPedido)
      else next.add(idPedido)
      return next
    })
  }

  const selecionarLote = (qtd: number | 'todos' | 'limpar') => {
    if (qtd === 'limpar') {
      setSelecionados(new Set())
      return
    }
    if (qtd === 'todos') {
      setSelecionados(new Set(pedidos.map((p) => p.id_pedido)))
      return
    }
    setSelecionados(new Set(pedidos.slice(0, qtd).map((p) => p.id_pedido)))
  }

  // Classificar pedidos selecionados com ID3 real (src/id3/id3.py)
  const handleClassificar = async () => {
    const ids = Array.from(selecionados)
    if (ids.length === 0) {
      toast.error('Selecione ao menos um pedido para classificar.')
      return
    }
    setClassificando(true)
    try {
      const res = await api.classificarPedidos(vendedorId, ids)
      const mapa: Record<string, ClassificacaoItem> = { ...classificacoes }
      res.classificacoes.forEach((c) => {
        mapa[c.id_pedido] = c
      })
      setClassificacoes(mapa)
      setTempoClassificacao(res.tempo_ms)
      toast.success(`${res.total_classificados} pedidos classificados via ID3`, {
        description: `Alta: ${res.resumo.alta} · Média: ${res.resumo.media} · Baixa: ${res.resumo.baixa} (${res.tempo_ms.toFixed(3)} ms)`,
      })
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Erro na classificação ID3')
    } finally {
      setClassificando(false)
    }
  }

  // Gerar rota de distribuicao + BFS / DFS / Dijkstra (src/grafos/)
  const handleGerarRota = async (destinoForcado?: string) => {
    const ids = Array.from(selecionados)
    if (ids.length === 0) {
      toast.error('Selecione ao menos um pedido para gerar a rota.')
      throw new Error('Nenhum pedido selecionado')
    }

    // Se algum pedido selecionado ainda nao foi classificado, classifica via ID3 antes
    let mapaAtual = { ...classificacoes }
    const pendentes = ids.filter((id) => !mapaAtual[id])
    if (pendentes.length > 0) {
      const clsRes = await api.classificarPedidos(vendedorId, pendentes)
      clsRes.classificacoes.forEach((c) => {
        mapaAtual[c.id_pedido] = c
      })
      setClassificacoes(mapaAtual)
      setTempoClassificacao(clsRes.tempo_ms)
    }

    const payloadPedidos = ids.map((id) => ({
      id_pedido: id,
      prioridade: mapaAtual[id]?.prioridade,
    }))

    const rota = await api.gerarRota(vendedorId, payloadPedidos, destinoForcado)
    setRotaDados(rota)
    setVerticeSelecionado(rota.destino_comparacao)
    if (!destinoForcado) {
      toast.success('Grafo e rota de distribuição gerados', {
        description: `${rota.resumo_grafo.total_clientes} entregas · ${formatarNumero(rota.resumo_grafo.distancia_total_rota_km)} km estimados`,
      })
    }
  }

  const handleTrocarDestinoComparacao = async (idVertice: string) => {
    setVerticeSelecionado(idVertice)
    if (!idVertice.startsWith('pedido:') || !rotaDados) return
    try {
      await handleGerarRota(idVertice)
    } catch {
      // erro ja tratado
    }
  }

  const handleCadastrarPedido = async () => {
    const prazo = Number(novoPrazo)
    const valor = Number(novoValor.replace(',', '.'))
    if (!novaCidade.trim() || !Number.isFinite(prazo) || prazo <= 0) {
      toast.error('Informe cidade e prazo em dias válido.')
      return
    }
    setSalvandoPedido(true)
    try {
      const { pedido } = await api.cadastrarPedidoVendedor(vendedorId, {
        cidade_cliente: novaCidade.trim(),
        estado_cliente: novaUf,
        prazo_dias: prazo,
        valor_total: Number.isFinite(valor) ? valor : 199.9,
        frete_total: 24.5,
      })
      setPedidos((prev) => [pedido, ...prev])
      setSelecionados((prev) => new Set([pedido.id_pedido, ...prev]))
      setDialogPedido(false)
      toast.success('Novo pedido simulado adicionado', {
        description: `${formatarCidade(pedido.cidade_cliente, pedido.estado_cliente)} · prazo ${pedido.prazo_dias}d (${pedido.faixa_prazo})`,
      })
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Erro ao criar pedido')
    } finally {
      setSalvandoPedido(false)
    }
  }

  const vendedoresOpts = useMemo(
    () =>
      vendedores.map((v) => ({
        value: v.id_vendedor,
        label: `${v.destaque ? '★ ' : ''}${formatarCidade(v.cidade, v.estado)} · ${v.total_pedidos} pedidos (#${v.codigo_curto.slice(0, 6)})`,
      })),
    [vendedores],
  )

  const destinosOpts = useMemo(() => {
    if (!rotaDados) return []
    return rotaDados.vertices
      .filter((v) => v.tipo === 'cliente')
      .sort((a, b) => a.ordem_rota - b.ordem_rota)
      .map((v) => ({
        value: v.id_vertice,
        label: `#${v.ordem_rota} ${formatarCidade(v.cidade, v.estado)} (${v.prioridade})`,
      }))
  }, [rotaDados])

  const ufsOpts = useMemo(() => ufs.map((u) => ({ value: u, label: u })), [ufs])

  const resumoClassificados = useMemo(() => {
    let alta = 0
    let media = 0
    let baixa = 0
    selecionados.forEach((id) => {
      const c = classificacoes[id]
      if (!c) return
      if (c.prioridade === 'alta') alta++
      else if (c.prioridade === 'media') media++
      else baixa++
    })
    return { alta, media, baixa, total: alta + media + baixa }
  }, [selecionados, classificacoes])

  return (
    <div className="flex flex-col gap-5 pb-10">
      {/* Cabecalho + Seletor de Vendedor e Acoes Principais */}
      <section className="glass-panel glass-grain rounded-3xl p-5">
        <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-xs font-medium tracking-wider text-violet-300/90 uppercase">
              <HugeiconsIcon icon={ContainerTruck01Icon} size={15} />
              <span>Módulos 1, 2 &amp; 3 · Painel do Vendedor — ID3, Grafo e Mapa de Rotas</span>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Classificação de Pedidos e Roteirização Logística
            </h1>
            <p className="max-w-3xl text-sm text-zinc-400">
              Selecione um vendedor, escolha os pedidos (ou cadastre um novo pedido de teste),
              classifique a prioridade de risco com a Árvore ID3 e gere a rota no grafo e no mapa.
            </p>
          </div>
        </div>

        {/* Linha 48px: Select de vendedor + botoes lg */}
        <div className="flex flex-col gap-3 xl:flex-row xl:items-end xl:justify-between">
          <div className="w-full xl:max-w-md">
            <GlassSelect
              label="Vendedor (Centro de Distribuição / Origem)"
              value={vendedorId || null}
              onValueChange={(val) => {
                if (val) setVendedorId(val)
              }}
              options={vendedoresOpts}
              placeholder="Selecione um vendedor..."
              className="w-full"
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <GlassButton
              size="lg"
              material="clear"
              icon={<HugeiconsIcon icon={Add01Icon} />}
              iconPosition="start"
              disabled={!vendedorId}
              onClick={() => setDialogPedido(true)}
            >
              Novo pedido
            </GlassButton>

            <GlassButton
              size="lg"
              material="tinted"
              className="bg-violet-600/85 text-white"
              icon={<HugeiconsIcon icon={SparklesIcon} />}
              iconPosition="start"
              disabled={selecionados.size === 0 || classificando}
              onClick={handleClassificar}
            >
              {classificando
                ? 'Classificando...'
                : `Classificar ID3 (${selecionados.size})`}
            </GlassButton>

            <GlassActionButton
              size="lg"
              material="tinted"
              className="bg-sky-500/85 text-white"
              disabled={selecionados.size === 0}
              pendingLabel="Calculando"
              successLabel="Rota pronta"
              resetKey={rotaResetKey}
              resetAfter={1800}
              onAction={() => handleGerarRota()}
            >
              Gerar Rota &amp; Grafo
            </GlassActionButton>
          </div>
        </div>

        {/* Metadados do vendedor + resumo da classificacao ID3 */}
        {vendedorAtual && (
          <div className="mt-4 flex flex-wrap items-center gap-2.5 border-t border-white/10 pt-4 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-sky-200">
              <HugeiconsIcon icon={Location01Icon} size={14} />
              Origem: <strong>{formatarCidade(vendedorAtual.cidade, vendedorAtual.estado)}</strong>
            </span>
            <span className="rounded-full border border-white/12 bg-white/[0.04] px-3 py-1 text-zinc-300 tabular-nums">
              {vendedorAtual.total_pedidos} pedidos · {vendedorAtual.total_cidades} cidades ·{' '}
              {vendedorAtual.total_estados} UFs
            </span>

            {resumoClassificados.total > 0 && (
              <>
                <span className="rounded-full border border-rose-400/35 bg-rose-500/15 px-3 py-1 font-medium text-rose-200 tabular-nums">
                  Alta: {resumoClassificados.alta}
                </span>
                <span className="rounded-full border border-amber-400/35 bg-amber-500/15 px-3 py-1 font-medium text-amber-200 tabular-nums">
                  Média: {resumoClassificados.media}
                </span>
                <span className="rounded-full border border-emerald-400/35 bg-emerald-500/15 px-3 py-1 font-medium text-emerald-200 tabular-nums">
                  Baixa: {resumoClassificados.baixa}
                </span>
                {tempoClassificacao !== null && (
                  <span className="font-mono text-zinc-400 tabular-nums">
                    ID3: {tempoClassificacao.toFixed(3)} ms
                  </span>
                )}
              </>
            )}
          </div>
        )}
      </section>

      {/* Grid Principal: Pedidos (Esquerda) + Grafo/Mapa/Buscas (Direita) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Coluna Esquerda: Lista de Pedidos do Vendedor */}
        <section className="glass-panel flex flex-col rounded-3xl p-4 xl:col-span-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-white">
                Pedidos do Vendedor ({pedidos.length})
              </h2>
              <p className="text-xs text-zinc-400">
                {selecionados.size} selecionado(s) para classificação e rota
              </p>
            </div>
            <div className="flex items-center gap-2">
              <GlassButton size="sm" material="clear" onClick={() => selecionarLote(8)}>
                Top 8
              </GlassButton>
              <GlassButton size="sm" material="clear" onClick={() => selecionarLote('todos')}>
                Todos
              </GlassButton>
              <GlassButton size="sm" material="clear" onClick={() => selecionarLote('limpar')}>
                Limpar
              </GlassButton>
            </div>
          </div>

          <div className="flex max-h-[820px] flex-col gap-2.5 overflow-y-auto pr-1">
            {carregandoPedidos ? (
              Array.from({ length: 6 }).map((_, i) => (
                <div
                  key={i}
                  className="h-24 animate-pulse rounded-2xl border border-white/10 bg-white/[0.04]"
                />
              ))
            ) : (
              pedidos.map((pedido) => {
                const marcado = selecionados.has(pedido.id_pedido)
                const cls = classificacoes[pedido.id_pedido]
                return (
                  <div
                    key={pedido.id_pedido}
                    onClick={() => alternarPedido(pedido.id_pedido)}
                    className={`cursor-pointer rounded-2xl border p-3.5 transition-all ${
                      marcado
                        ? 'border-sky-400/45 bg-sky-500/[0.11] shadow-[inset_0_1px_0_rgba(255,255,255,0.2)]'
                        : 'border-white/10 bg-white/[0.03] hover:border-white/20 hover:bg-white/[0.06]'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-start gap-3">
                        <div
                          className={`mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-md border text-xs font-bold transition-colors ${
                            marcado
                              ? 'border-sky-400 bg-sky-400 text-slate-950'
                              : 'border-white/25 bg-white/5 text-transparent'
                          }`}
                        >
                          ✓
                        </div>
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-sm font-semibold text-white">
                              {formatarCidade(pedido.cidade_cliente, pedido.estado_cliente)}
                            </span>
                            {pedido.simulado && (
                              <span className="rounded-full bg-violet-500/25 px-2 py-0.5 text-[10px] font-semibold text-violet-200">
                                SIMULADO
                              </span>
                            )}
                          </div>
                          <div className="mt-0.5 font-mono text-[11px] text-zinc-400">
                            Pedido #{pedido.id_pedido.slice(0, 10)} · {formatarMoeda(pedido.valor_total)}
                          </div>
                        </div>
                      </div>

                      {cls ? (
                        <span
                          className={`shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${BADGE_PRIORIDADE[cls.prioridade]}`}
                        >
                          {cls.prioridade} (w={cls.peso_prioridade})
                        </span>
                      ) : (
                        <span className="shrink-0 rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-[11px] text-zinc-400">
                          Sem classe
                        </span>
                      )}
                    </div>

                    {/* Atributos categoricos usados pelo ID3 */}
                    <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] text-zinc-300">
                      <span className="rounded-lg border border-white/10 bg-black/25 px-2 py-0.5">
                        Prazo: <strong>{pedido.prazo_dias}d</strong> ({pedido.faixa_prazo})
                      </span>
                      <span className="rounded-lg border border-white/10 bg-black/25 px-2 py-0.5">
                        Distância: <strong>{pedido.faixa_distancia.replace('_', ' ')}</strong>
                      </span>
                    </div>

                    {cls && (
                      <div className="mt-2 rounded-xl border border-white/8 bg-black/30 px-2.5 py-1.5 font-mono text-[10.5px] text-sky-200/90">
                        {cls.regra_aplicada}
                      </div>
                    )}
                  </div>
                )
              })
            )}
          </div>
        </section>

        {/* Coluna Direita: Grafo + Mapa + Rota Sequencial + Comparacao BFS/DFS/Dijkstra */}
        <section className="flex flex-col gap-5 xl:col-span-7">
          {!rotaDados ? (
            <div className="glass-panel flex min-h-[540px] flex-col items-center justify-center rounded-3xl p-8 text-center">
              <div className="mb-4 flex size-16 items-center justify-center rounded-3xl border border-sky-400/25 bg-sky-500/15 text-sky-300">
                <HugeiconsIcon icon={Route01Icon} size={32} />
              </div>
              <h3 className="text-lg font-semibold text-white">
                Pronto para gerar o Grafo e o Mapa de Distribuição
              </h3>
              <p className="mt-2 max-w-md text-sm text-zinc-400">
                Selecione os pedidos desejados à esquerda, clique em{' '}
                <strong className="text-violet-300">Classificar ID3</strong> para atribuir os pesos
                de prioridade e depois em{' '}
                <strong className="text-sky-300">Gerar Rota &amp; Grafo</strong>.
              </p>
            </div>
          ) : (
            <>
              {/* Controle do Modo de Visualizacao (Rota 1->N, Dijkstra, BFS, DFS) */}
              <div className="glass-panel rounded-3xl p-4">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <GlassTabs
                    aria-label="Modo de visualização do grafo e mapa"
                    size="md"
                    options={MODO_TABS}
                    value={modoRota}
                    onValueChange={setModoRota}
                  />

                  <div className="flex items-center gap-3 text-xs text-zinc-300 tabular-nums">
                    <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">
                      Distância rota:{' '}
                      <strong className="text-white">
                        {formatarNumero(rotaDados.resumo_grafo.distancia_total_rota_km)} km
                      </strong>
                    </span>
                    <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">
                      Custo prioridade:{' '}
                      <strong className="text-sky-300">
                        {rotaDados.resumo_grafo.custo_total_rota}
                      </strong>
                    </span>
                  </div>
                </div>

                {/* Grafo + Mapa lado a lado em telas largas, empilhados em telas menores */}
                <div className="grid grid-cols-1 gap-4 2xl:grid-cols-2">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between px-1 text-xs font-medium text-zinc-300">
                      <span className="flex items-center gap-1.5">
                        <HugeiconsIcon icon={HierarchyCircle01Icon} size={15} className="text-violet-300" />
                        Grafo Ponderado (Lista de Adjacência)
                      </span>
                      <span className="text-[11px] text-zinc-400">Clique num vértice</span>
                    </div>
                    <GrafoVisual
                      dados={rotaDados}
                      modo={modoRota}
                      verticeSelecionado={verticeSelecionado}
                      onSelecionarVertice={handleTrocarDestinoComparacao}
                    />
                  </div>

                  <div className="space-y-2">
                    <div className="flex items-center justify-between px-1 text-xs font-medium text-zinc-300">
                      <span className="flex items-center gap-1.5">
                        <HugeiconsIcon icon={MapsCircle01Icon} size={15} className="text-sky-300" />
                        Mapa Geográfico (Pontos 1 → {rotaDados.resumo_grafo.total_clientes})
                      </span>
                      <span className="text-[11px] text-zinc-400">Brasil · Leaflet</span>
                    </div>
                    <RotaMapa
                      dados={rotaDados}
                      modo={modoRota}
                      verticeSelecionado={verticeSelecionado}
                      onSelecionarVertice={handleTrocarDestinoComparacao}
                    />
                  </div>
                </div>
              </div>

              {/* Comparacao Oficial BFS vs DFS vs Dijkstra (Modulo 3) */}
              <div className="glass-panel rounded-3xl p-5">
                <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-300 uppercase">
                      <HugeiconsIcon icon={GitBranchIcon} size={14} />
                      <span>Módulo 3 · Comparação de Buscas (Origem → Destino)</span>
                    </div>
                    <h3 className="mt-0.5 text-base font-semibold text-white">
                      BFS vs. DFS vs. Dijkstra no Mesmo Grafo
                    </h3>
                    <p className="text-xs text-zinc-400">
                      BFS e DFS exploram o grafo sem olhar pesos; Dijkstra encontra o caminho de
                      menor custo acumulado de prioridade.
                    </p>
                  </div>

                  <div className="w-full sm:w-72">
                    <GlassSelect
                      label="Cliente destino da comparação"
                      value={rotaDados.comparacao_buscas.destino}
                      onValueChange={(val) => {
                        if (val) void handleTrocarDestinoComparacao(val)
                      }}
                      options={destinosOpts}
                      className="w-full"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  {(
                    [
                      {
                        id: 'bfs' as const,
                        titulo: 'BFS (Largura)',
                        sub: 'Fila · Menos arestas',
                        cor: 'border-emerald-400/35 bg-emerald-500/10',
                        badge: 'text-emerald-300',
                      },
                      {
                        id: 'dfs' as const,
                        titulo: 'DFS (Profundidade)',
                        sub: 'Recursão · Primeiro ramo',
                        cor: 'border-amber-400/35 bg-amber-500/10',
                        badge: 'text-amber-300',
                      },
                      {
                        id: 'dijkstra' as const,
                        titulo: 'Dijkstra (Menor Custo)',
                        sub: 'Ponderado · Prioridade',
                        cor: 'border-violet-400/40 bg-violet-500/12',
                        badge: 'text-violet-300',
                      },
                    ] as const
                  ).map((alg) => {
                    const info = rotaDados.comparacao_buscas[alg.id]
                    const ativo = modoRota === alg.id
                    return (
                      <button
                        type="button"
                        key={alg.id}
                        onClick={() => setModoRota(alg.id)}
                        className={`flex cursor-pointer flex-col justify-between rounded-2xl border p-4 text-left transition-all ${
                          ativo
                            ? `${alg.cor} ring-2 ring-white/30`
                            : 'border-white/10 bg-white/[0.03] hover:border-white/25'
                        }`}
                      >
                        <div>
                          <div className="flex items-center justify-between">
                            <span className="text-sm font-semibold text-white">{alg.titulo}</span>
                            <span className={`font-mono text-xs font-semibold ${alg.badge}`}>
                              custo {info.custo_prioridade}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-zinc-400">{alg.sub}</p>

                          <div className="mt-3 grid grid-cols-2 gap-2 text-xs tabular-nums">
                            <div className="rounded-xl bg-black/25 px-2.5 py-1.5">
                              <div className="text-[10px] text-zinc-400">Paradas</div>
                              <div className="font-mono font-semibold text-white">
                                {info.paradas}
                              </div>
                            </div>
                            <div className="rounded-xl bg-black/25 px-2.5 py-1.5">
                              <div className="text-[10px] text-zinc-400">Operações</div>
                              <div className="font-mono font-semibold text-white">
                                {formatarNumero(info.total_operacoes)}
                              </div>
                            </div>
                          </div>
                        </div>

                        <div className="mt-3 border-t border-white/10 pt-2.5 text-[11px] text-zinc-300">
                          <div className="line-clamp-2 font-mono text-[10.5px] text-zinc-300">
                            {info.rotulos.join(' → ')}
                          </div>
                          <div className="mt-1 text-[10px] text-zinc-400 tabular-nums">
                            Tempo: {info.tempo_ms.toFixed(4)} ms · {formatarNumero(info.distancia_km)} km
                          </div>
                        </div>
                      </button>
                    )
                  })}
                </div>
              </div>

              {/* Roteiro Numerado da Rota Sequencial (Origem -> 1 -> 2 -> ... -> N) */}
              <div className="glass-panel rounded-3xl p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-base font-semibold text-white">
                    Sequência da Rota de Distribuição (CD → 1 → {rotaDados.resumo_grafo.total_clientes})
                  </h3>
                  <span className="text-xs text-zinc-400">
                    Prioridade ID3 + menor distância geográfica
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {rotaDados.rota_sequencial.map((parada) => (
                    <div
                      key={parada.id_vertice}
                      onClick={() => setVerticeSelecionado(parada.id_vertice)}
                      className="flex cursor-pointer items-center justify-between gap-3 rounded-2xl border border-white/10 bg-white/[0.03] px-3.5 py-2.5 transition-colors hover:border-white/25"
                    >
                      <div className="flex items-center gap-3">
                        <span
                          className={`flex size-7 shrink-0 items-center justify-center rounded-full font-mono text-xs font-bold ${
                            parada.ordem === 0
                              ? 'bg-sky-400 text-slate-950'
                              : parada.prioridade === 'alta'
                                ? 'bg-rose-400 text-slate-950'
                                : parada.prioridade === 'media'
                                  ? 'bg-amber-400 text-slate-950'
                                  : 'bg-emerald-400 text-slate-950'
                          }`}
                        >
                          {parada.ordem === 0 ? 'CD' : parada.ordem}
                        </span>
                        <div>
                          <div className="text-xs font-semibold text-white">
                            {formatarCidade(parada.cidade, parada.estado)}
                          </div>
                          <div className="text-[11px] text-zinc-400 tabular-nums">
                            {parada.ordem === 0
                              ? 'Ponto de partida (Vendedor)'
                              : `+${formatarNumero(parada.distancia_trecho_km)} km · acum. ${formatarNumero(parada.distancia_acumulada_km)} km`}
                          </div>
                        </div>
                      </div>

                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${BADGE_PRIORIDADE[parada.prioridade]}`}
                      >
                        {parada.prioridade}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </section>
      </div>

      {/* Dialog de Cadastro de Novo Pedido (Modulo 1 CRUD + Teste ID3) */}
      <GlassDialog open={dialogPedido} onOpenChange={setDialogPedido}>
        <GlassDialogContent className="w-full max-w-md">
          <GlassDialogTitle>Cadastrar pedido de teste</GlassDialogTitle>
          <GlassDialogDescription>
            Simule um pedido inédito para este vendedor. A árvore ID3 irá classificar a prioridade
            ao vivo com base no prazo e na distância em relação a{' '}
            {vendedorAtual ? formatarCidade(vendedorAtual.cidade, vendedorAtual.estado) : ''}.
          </GlassDialogDescription>

          <div className="mt-4 flex flex-col gap-3">
            <label className="flex flex-col gap-1.5 text-xs font-medium text-zinc-300">
              Cidade de entrega
              <GlassInput
                size="md"
                placeholder="Ex.: curitiba, salvador, campinas..."
                value={novaCidade}
                onValueChange={setNovaCidade}
                clearLabel="Limpar cidade"
              />
            </label>

            <GlassSelect
              label="Estado (UF)"
              value={novaUf}
              onValueChange={(v) => {
                if (v) setNovaUf(v)
              }}
              options={ufsOpts}
              className="w-full"
            />

            <div className="grid grid-cols-2 gap-3">
              <label className="flex flex-col gap-1.5 text-xs font-medium text-zinc-300">
                Prazo estimado (dias)
                <GlassInput
                  size="md"
                  type="number"
                  min={1}
                  max={90}
                  value={novoPrazo}
                  onValueChange={setNovoPrazo}
                  clearable={false}
                />
              </label>

              <label className="flex flex-col gap-1.5 text-xs font-medium text-zinc-300">
                Valor do pedido (R$)
                <GlassInput
                  size="md"
                  type="number"
                  step="0.01"
                  value={novoValor}
                  onValueChange={setNovoValor}
                  clearable={false}
                />
              </label>
            </div>

            <div className="flex items-center gap-2 rounded-xl border border-sky-400/20 bg-sky-500/10 px-3 py-2 text-[11px] text-sky-200">
              <HugeiconsIcon icon={CheckmarkCircle02Icon} size={15} className="shrink-0" />
              <span>
                Faixas ID3: prazo ≤ 15d = <strong>curto</strong> · 16–25d = <strong>médio</strong>{' '}
                · &gt; 25d = <strong>longo</strong>
              </span>
            </div>
          </div>

          <GlassDialogFooter className="mt-5">
            <GlassDialogClose variant="quiet">Cancelar</GlassDialogClose>
            <GlassButton
              size="md"
              material="tinted"
              className="bg-sky-500 text-white"
              disabled={salvandoPedido}
              onClick={handleCadastrarPedido}
            >
              {salvandoPedido ? 'Criando...' : 'Criar pedido'}
            </GlassButton>
          </GlassDialogFooter>
        </GlassDialogContent>
      </GlassDialog>
    </div>
  )
}
