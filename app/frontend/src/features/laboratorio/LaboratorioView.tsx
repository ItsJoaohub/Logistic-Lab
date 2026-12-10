import {
  Analytics01Icon,
  ChartBarLineIcon,
  CheckmarkCircle02Icon,
  CpuChargeIcon,
  GitBranchIcon,
  HierarchyCircle01Icon,
} from '@hugeicons/core-free-icons'
import { HugeiconsIcon } from '@hugeicons/react'
import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { GlassTabs } from '@/components/liquid-glass'
import {
  api,
  formatarNumero,
  type NoArvoreID3,
  type ResumoLaboratorio,
} from '@/lib/api'

const CENARIO_TABS = [
  { value: 'aleatorio' as const, label: 'Aleatório' },
  { value: 'ordenado' as const, label: 'Já ordenado' },
  { value: 'inverso' as const, label: 'Ordem inversa' },
]

const METRICA_TABS = [
  { value: 'tempo_ms' as const, label: 'Tempo (ms)' },
  { value: 'comparacoes' as const, label: 'Comparações' },
  { value: 'memoria_pico_kb' as const, label: 'Memória (KB)' },
]

const BADGE_CLASSE: Record<string, string> = {
  alta: 'border-rose-400/40 bg-rose-500/20 text-rose-200',
  media: 'border-amber-400/40 bg-amber-500/20 text-amber-200',
  baixa: 'border-emerald-400/40 bg-emerald-500/20 text-emerald-200',
}

function NoArvoreVisual({
  no,
  ramoLabel,
  nivel = 0,
}: {
  no: NoArvoreID3
  ramoLabel?: string
  nivel?: number
}) {
  const isFolha = !no.atributo

  return (
    <div className={nivel > 0 ? 'ml-5 border-l border-white/15 pl-4' : ''}>
      <div className="my-2 flex flex-wrap items-center gap-2">
        {ramoLabel && (
          <span className="rounded-lg border border-sky-400/25 bg-sky-500/12 px-2 py-0.5 font-mono text-[11px] font-semibold text-sky-200">
            = {ramoLabel}
          </span>
        )}

        {isFolha ? (
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold uppercase ${BADGE_CLASSE[no.classe]}`}
          >
            prioridade = {no.classe}
          </span>
        ) : (
          <div className="inline-flex items-center gap-2 rounded-2xl border border-violet-400/35 bg-violet-500/15 px-3 py-1.5 text-xs">
            <span className="font-mono font-bold text-white">{no.atributo}</span>
            {typeof no.ganho === 'number' && (
              <span className="rounded-md bg-black/35 px-1.5 py-0.5 font-mono text-[10px] text-violet-200">
                Ganho {no.ganho.toFixed(4)}
              </span>
            )}
          </div>
        )}
      </div>

      {no.ramos &&
        Object.entries(no.ramos).map(([valor, filho]) => (
          <NoArvoreVisual key={valor} no={filho} ramoLabel={valor} nivel={nivel + 1} />
        ))}
    </div>
  )
}

export function LaboratorioView() {
  const [dados, setDados] = useState<ResumoLaboratorio | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)

  const [cenario, setCenario] = useState<'aleatorio' | 'ordenado' | 'inverso'>('aleatorio')
  const [metrica, setMetrica] = useState<'tempo_ms' | 'comparacoes' | 'memoria_pico_kb'>('tempo_ms')

  useEffect(() => {
    api
      .resumoLaboratorio()
      .then(setDados)
      .catch((e) => setErro(e instanceof Error ? e.message : 'Erro ao carregar análise'))
      .finally(() => setCarregando(false))
  }, [])

  const serieGrafico = useMemo(() => {
    if (!dados) return []
    const filtrados = dados.ordenacao.experimentos.filter((e) => e.cenario === cenario)
    const porTamanho = new Map<number, Record<string, number | string>>()
    filtrados.forEach((row) => {
      const atual = porTamanho.get(row.tamanho) ?? { tamanho: formatarNumero(row.tamanho), n: row.tamanho }
      atual[row.algoritmo] = row[metrica]
      porTamanho.set(row.tamanho, atual)
    })
    return Array.from(porTamanho.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([, v]) => v)
  }, [dados, cenario, metrica])

  const dadosGrafosChart = useMemo(() => {
    const cmp = dados?.grafos.comparacao_buscas
    if (!cmp) return []
    return [
      {
        algoritmo: 'BFS',
        operacoes: cmp.bfs.total_operacoes,
        custo: cmp.bfs.custo_prioridade,
        paradas: cmp.bfs.paradas,
        cor: '#34d399',
      },
      {
        algoritmo: 'DFS',
        operacoes: cmp.dfs.total_operacoes,
        custo: cmp.dfs.custo_prioridade,
        paradas: cmp.dfs.paradas,
        cor: '#fbbf24',
      },
      {
        algoritmo: 'Dijkstra',
        operacoes: cmp.dijkstra.total_operacoes,
        custo: cmp.dijkstra.custo_prioridade,
        paradas: cmp.dijkstra.paradas,
        cor: '#a78bfa',
      },
    ]
  }, [dados])

  if (carregando) {
    return (
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="glass-panel h-72 animate-pulse rounded-3xl p-6 opacity-60" />
        ))}
      </div>
    )
  }

  if (erro || !dados) {
    return (
      <div className="rounded-2xl border border-rose-500/30 bg-rose-500/10 p-5 text-sm text-rose-200">
        {erro || 'Não foi possível carregar os dados do laboratório.'}
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-5 pb-10">
      {/* Cabecalho */}
      <section className="glass-panel glass-grain rounded-3xl p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-xs font-medium tracking-wider text-emerald-300/90 uppercase">
              <HugeiconsIcon icon={Analytics01Icon} size={15} />
              <span>Módulo 5 · Análise Experimental &amp; Complexidade Computacional</span>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Laboratório Integrado de Complexidade (Módulos 1 a 5)
            </h1>
            <p className="max-w-3xl text-sm text-zinc-400">
              Resultados experimentais consolidados de Entropia/ID3, buscas em grafos (BFS, DFS,
              Dijkstra) e ordenação (Heap, Quick e Merge Sort) com análise assintótica Big O.
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5 text-xs tabular-nums">
            <div className="rounded-2xl border border-white/12 bg-white/[0.04] px-4 py-2">
              <div className="text-[10px] text-zinc-400 uppercase">Treino ID3</div>
              <div className="font-mono text-base font-bold text-white">
                {formatarNumero(dados.id3.registros_treino)}
              </div>
            </div>
            <div className="rounded-2xl border border-emerald-400/25 bg-emerald-500/10 px-4 py-2">
              <div className="text-[10px] text-emerald-200/80 uppercase">Acurácia Teste ID3</div>
              <div className="font-mono text-base font-bold text-emerald-300">
                {dados.id3.teste.acuracia_pct}%
              </div>
            </div>
            <div className="rounded-2xl border border-sky-400/25 bg-sky-500/10 px-4 py-2">
              <div className="text-[10px] text-sky-200/80 uppercase">Catálogo Ordenado</div>
              <div className="font-mono text-base font-bold text-sky-200">
                {formatarNumero(dados.ordenacao.total_catalogo)}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Secao 1: Graficos de Ordenacao (Modulo 4 & 5) */}
      <section className="glass-panel rounded-3xl p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-1.5 text-xs font-medium text-sky-300 uppercase">
              <HugeiconsIcon icon={ChartBarLineIcon} size={14} />
              <span>Experimentos de Ordenação (100 → 10.000 registros)</span>
            </div>
            <h2 className="mt-0.5 text-lg font-semibold text-white">
              Heap Sort vs. Quick Sort vs. Merge Sort
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <GlassTabs
              aria-label="Cenário do experimento"
              size="sm"
              options={CENARIO_TABS}
              value={cenario}
              onValueChange={setCenario}
            />
            <GlassTabs
              aria-label="Métrica do gráfico"
              size="sm"
              options={METRICA_TABS}
              value={metrica}
              onValueChange={setMetrica}
            />
          </div>
        </div>

        <div className="h-[320px] w-full rounded-2xl border border-white/10 bg-black/25 p-3">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={serieGrafico} margin={{ top: 12, right: 20, left: 10, bottom: 6 }}>
              <CartesianGrid stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3" />
              <XAxis dataKey="tamanho" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(10, 15, 28, 0.94)',
                  border: '1px solid rgba(255,255,255,0.16)',
                  borderRadius: '14px',
                  fontSize: '12px',
                  color: '#f8fafc',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Line
                type="monotone"
                dataKey="Heap Sort"
                stroke="#34d399"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="Quick Sort"
                stroke="#fb7185"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="Merge Sort"
                stroke="#38bdf8"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <p className="mt-3 text-xs text-zinc-400">
          {cenario === 'aleatorio' &&
            'Em dados aleatórios, Quick Sort obtém o menor tempo médio, seguido de perto pelo Merge Sort (menor número de comparações) e Heap Sort (menor memória auxiliar).'}
          {cenario === 'ordenado' &&
            'Em entradas já ordenadas, o Quick Sort com pivô fixo degrada para O(n²) (~4.418 ms em 10.000 itens), enquanto Merge Sort (~21 ms) e Heap Sort (~43 ms) mantêm O(n log n).'}
          {cenario === 'inverso' &&
            'Em entradas inversas, o Quick Sort também degrada para O(n²), confirmando a estabilidade assintótica superior de Merge Sort e Heap Sort.'}
        </p>
      </section>

      {/* Secao 2: ID3 (Entropia, Ganho, Arvore e Regras) + Grafos Benchmark */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* ID3 */}
        <section className="glass-panel rounded-3xl p-5 xl:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <div className="flex items-center gap-1.5 text-xs font-medium text-violet-300 uppercase">
                <HugeiconsIcon icon={HierarchyCircle01Icon} size={14} />
                <span>Módulo 2 · Entropia, Ganho de Informação &amp; Árvore ID3</span>
              </div>
              <h2 className="mt-0.5 text-lg font-semibold text-white">
                Entropia do Conjunto H(S) = {dados.id3.entropia_conjunto.toFixed(6)}
              </h2>
            </div>
            <span className="rounded-full border border-violet-400/35 bg-violet-500/15 px-3 py-1 font-mono text-xs text-violet-200">
              Raiz: {dados.id3.atributo_mais_relevante}
            </span>
          </div>

          {/* Ganhos por atributo */}
          <div className="mb-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {dados.id3.ganhos.map((g) => (
              <div
                key={g.atributo}
                className="rounded-2xl border border-white/10 bg-white/[0.03] p-3.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-white">{g.atributo}</span>
                  <span className="rounded-lg bg-sky-500/20 px-2 py-0.5 font-mono text-xs font-bold text-sky-200">
                    Ganho {g.ganho.toFixed(6)}
                  </span>
                </div>
                <div className="mt-2 space-y-1 text-[11px] text-zinc-300 tabular-nums">
                  {g.partes.map((p) => (
                    <div key={p.valor} className="flex items-center justify-between">
                      <span className="font-mono text-zinc-200">{p.valor}</span>
                      <span>
                        n={formatarNumero(p.quantidade)} · H={p.entropia.toFixed(4)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Arvore Visual */}
          <div className="rounded-2xl border border-white/10 bg-black/25 p-4">
            <div className="mb-2 text-xs font-semibold text-zinc-300">
              Estrutura da Árvore de Decisão Resultante
            </div>
            <NoArvoreVisual no={dados.id3.arvore} />
          </div>

          {/* Regras */}
          <div className="mt-4 space-y-1.5">
            <div className="text-xs font-semibold text-zinc-300">
              Regras de Classificação Extraídas ({dados.id3.regras.length})
            </div>
            {dados.id3.regras.map((regra, idx) => (
              <div
                key={idx}
                className="flex items-center gap-2 rounded-xl border border-white/8 bg-white/[0.03] px-3 py-1.5 font-mono text-[11px] text-zinc-200"
              >
                <HugeiconsIcon
                  icon={CheckmarkCircle02Icon}
                  size={14}
                  className="shrink-0 text-emerald-400"
                />
                <span>{regra}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Grafos Benchmark */}
        <section className="glass-panel flex flex-col gap-4 rounded-3xl p-5 xl:col-span-5">
          <div>
            <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-300 uppercase">
              <HugeiconsIcon icon={GitBranchIcon} size={14} />
              <span>Módulo 3 · Benchmark no Grafo do Vendedor Padrão</span>
            </div>
            <h2 className="mt-0.5 text-lg font-semibold text-white">
              Custo vs. Operações (BFS, DFS e Dijkstra)
            </h2>
            {dados.grafos.resumo_grafo && (
              <p className="mt-0.5 text-xs text-zinc-400">
                {dados.grafos.resumo_grafo.total_vertices} vértices ·{' '}
                {dados.grafos.resumo_grafo.total_arestas} arestas · destino:{' '}
                <strong className="text-zinc-200">
                  {dados.grafos.comparacao_buscas?.destino_rotulo}
                </strong>
              </p>
            )}
          </div>

          {/* Grafico 1: Operacoes executadas (escala propria) */}
          <div className="rounded-2xl border border-white/10 bg-black/25 p-3.5">
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-semibold text-zinc-200">Operações executadas</span>
              <span className="font-mono text-[11px] text-zinc-400">esforço computacional</span>
            </div>
            <div className="h-[168px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={dadosGrafosChart}
                  margin={{ top: 6, right: 12, left: -8, bottom: 0 }}
                >
                  <CartesianGrid stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3" />
                  <XAxis dataKey="algoritmo" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    cursor={{ fill: 'rgba(255,255,255,0.04)' }}
                    contentStyle={{
                      backgroundColor: 'rgba(10, 15, 28, 0.94)',
                      border: '1px solid rgba(255,255,255,0.16)',
                      borderRadius: '14px',
                      fontSize: '12px',
                      color: '#f8fafc',
                    }}
                  />
                  <Bar
                    dataKey="operacoes"
                    name="Operações"
                    radius={[8, 8, 0, 0]}
                    maxBarSize={56}
                    isAnimationActive={false}
                  >
                    {dadosGrafosChart.map((item) => (
                      <Cell key={item.algoritmo} fill={item.cor} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Grafico 2: Custo de prioridade vs. Paradas (escala propria) */}
          <div className="rounded-2xl border border-white/10 bg-black/25 p-3.5">
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-semibold text-zinc-200">Custo de prioridade vs. Paradas</span>
              <span className="font-mono text-[11px] text-zinc-400">qualidade da rota</span>
            </div>
            <div className="h-[176px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={dadosGrafosChart}
                  margin={{ top: 6, right: 12, left: -12, bottom: 0 }}
                >
                  <CartesianGrid stroke="rgba(255,255,255,0.07)" strokeDasharray="3 3" />
                  <XAxis dataKey="algoritmo" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip
                    cursor={{ fill: 'rgba(255,255,255,0.04)' }}
                    contentStyle={{
                      backgroundColor: 'rgba(10, 15, 28, 0.94)',
                      border: '1px solid rgba(255,255,255,0.16)',
                      borderRadius: '14px',
                      fontSize: '12px',
                      color: '#f8fafc',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '4px' }} />
                  <Bar
                    dataKey="custo"
                    name="Custo de prioridade"
                    fill="#a78bfa"
                    radius={[8, 8, 0, 0]}
                    maxBarSize={40}
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="paradas"
                    name="Paradas"
                    fill="#38bdf8"
                    radius={[8, 8, 0, 0]}
                    maxBarSize={40}
                    isAnimationActive={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {dados.grafos.comparacao_buscas && (
            <>
              <div className="space-y-2 text-xs">
                {(
                  [
                    ['BFS', dados.grafos.comparacao_buscas.bfs, 'text-emerald-300'],
                    ['DFS', dados.grafos.comparacao_buscas.dfs, 'text-amber-300'],
                    ['Dijkstra', dados.grafos.comparacao_buscas.dijkstra, 'text-violet-300'],
                  ] as const
                ).map(([nome, info, cor]) => (
                  <div
                    key={nome}
                    className="rounded-2xl border border-white/10 bg-white/[0.03] px-3.5 py-2.5"
                  >
                    <div className="flex items-center justify-between gap-2 font-mono">
                      <span className={`font-bold ${cor}`}>{nome}</span>
                      <span className="text-zinc-200 tabular-nums">
                        {info.paradas} {info.paradas === 1 ? 'parada' : 'paradas'} · custo{' '}
                        {info.custo_prioridade} · {formatarNumero(info.total_operacoes)} ops
                      </span>
                    </div>
                    <div className="mt-1 line-clamp-2 font-mono text-[10.5px] text-zinc-400">
                      {info.rotulos.join(' → ')}
                    </div>
                  </div>
                ))}
              </div>

              <p className="mt-auto rounded-2xl border border-white/8 bg-white/[0.025] px-3.5 py-2.5 text-[11.5px] leading-relaxed text-zinc-400">
                <strong className="text-zinc-200">Trade-off:</strong> BFS minimiza saltos (
                {dados.grafos.comparacao_buscas.bfs.paradas}{' '}
                {dados.grafos.comparacao_buscas.bfs.paradas === 1 ? 'parada' : 'paradas'}), DFS
                explora em profundidade sem otimizar custo (
                {dados.grafos.comparacao_buscas.dfs.custo_prioridade}) e{' '}
                <span className="text-violet-300">Dijkstra</span> encontra o menor custo de
                prioridade ({dados.grafos.comparacao_buscas.dijkstra.custo_prioridade}) ao custo de{' '}
                {formatarNumero(dados.grafos.comparacao_buscas.dijkstra.total_operacoes)} operações.
              </p>
            </>
          )}
        </section>
      </div>

      {/* Secao 3: Tabela de Complexidade Assintotica Big O */}
      <section className="glass-panel rounded-3xl p-5">
        <div className="mb-4 flex items-center gap-2">
          <HugeiconsIcon icon={CpuChargeIcon} size={18} className="text-sky-300" />
          <h2 className="text-lg font-semibold text-white">
            Quadro Comparativo de Complexidade Temporal e Espacial (Notação Big O)
          </h2>
        </div>

        <div className="overflow-x-auto rounded-2xl border border-white/10">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-white/10 bg-white/[0.05] text-[11px] text-zinc-300 uppercase">
              <tr>
                <th className="px-4 py-3">Módulo</th>
                <th className="px-4 py-3">Algoritmo</th>
                <th className="px-4 py-3">Melhor caso</th>
                <th className="px-4 py-3">Caso médio</th>
                <th className="px-4 py-3">Pior caso</th>
                <th className="px-4 py-3">Espaço</th>
                <th className="px-4 py-3">Conclusão experimental</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/8 text-zinc-200">
              {dados.complexidade_big_o.map((linha) => (
                <tr key={linha.algoritmo} className="hover:bg-white/[0.03]">
                  <td className="px-4 py-3 whitespace-nowrap text-zinc-400">{linha.modulo}</td>
                  <td className="px-4 py-3 font-semibold whitespace-nowrap text-white">
                    {linha.algoritmo}
                  </td>
                  <td className="px-4 py-3 font-mono whitespace-nowrap text-emerald-300">
                    {linha.melhor}
                  </td>
                  <td className="px-4 py-3 font-mono whitespace-nowrap text-sky-300">
                    {linha.medio}
                  </td>
                  <td className="px-4 py-3 font-mono whitespace-nowrap text-rose-300">
                    {linha.pior}
                  </td>
                  <td className="px-4 py-3 font-mono whitespace-nowrap text-violet-300">
                    {linha.espaco}
                  </td>
                  <td className="px-4 py-3 text-zinc-300">{linha.observacao}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
