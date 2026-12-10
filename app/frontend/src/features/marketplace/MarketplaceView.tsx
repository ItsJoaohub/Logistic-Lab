import {
  Add01Icon,
  AiSearch02Icon,
  ArrowLeft01Icon,
  ArrowRight01Icon,
  Cancel01Icon,
  CheckmarkCircle02Icon,
  FlashIcon,
} from '@hugeicons/core-free-icons'
import { HugeiconsIcon } from '@hugeicons/react'
import { useCallback, useEffect, useState } from 'react'

import { GlassButton } from '@/components/liquid-glass'
import {
  GlassDialog,
  GlassDialogClose,
  GlassDialogContent,
  GlassDialogDescription,
  GlassDialogFooter,
  GlassDialogTitle,
} from '@/components/liquid-glass/glass-dialog'
import { GlassInput } from '@/components/liquid-glass/glass-input'
import { toast } from '@/components/liquid-glass/glass-toast'
import {
  api,
  formatarMoeda,
  formatarNumero,
  type ComparacaoOrdenacaoResponse,
  type MarketplaceResponse,
  type Produto,
} from '@/lib/api'

const ALGORITMOS_OPTS = [
  { value: 'merge', label: 'Merge Sort — O(n log n)' },
  { value: 'quick', label: 'Quick Sort — Pivô fixo' },
  { value: 'heap', label: 'Heap Sort — In-place' },
]

const ORDEM_OPTS = [
  { value: 'desc', label: 'Maior para menor' },
  { value: 'asc', label: 'Menor para maior' },
]

const QUANTIDADE_OPTS = [
  { value: '100', label: '100 produtos' },
  { value: '500', label: '500 produtos' },
  { value: '1000', label: '1.000 produtos' },
  { value: '5000', label: '5.000 produtos' },
  { value: '10000', label: '10.000 produtos' },
  { value: 'todos', label: 'Todos (32.951)' },
]

const CENARIO_OPTS = [
  { value: 'aleatorio', label: 'Amostra aleatória' },
  { value: 'ordenado', label: 'Já ordenado (crescente)' },
  { value: 'inverso', label: 'Ordem inversa' },
]

function formatarRotuloMovimentacao(valor: string): string {
  const normalizado = valor.trim().toLowerCase()
  if (normalizado === 'movimentacoes') return 'Movimentações'
  if (normalizado === 'trocas') return 'Trocas'
  return valor
}

function formatarNomeCenario(cenario: string): string {
  if (cenario === 'aleatorio') return 'amostra aleatória'
  if (cenario === 'ordenado') return 'já ordenado'
  if (cenario === 'inverso') return 'ordem inversa'
  return cenario
}

type SelectFieldProps = {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  options: { value: string; label: string }[]
}

function SelectField({
  id,
  label,
  value,
  onChange,
  options,
  className = '',
}: SelectFieldProps & { className?: string }) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      <label htmlFor={id} className="text-[12px] font-medium text-[#98989F]">
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="h-9 w-full cursor-pointer appearance-none rounded-lg border border-white/[0.1] bg-[#222429] pr-8 pl-3 text-[13px] font-medium text-[#F5F5F7] transition-colors outline-none hover:border-white/[0.18] hover:bg-[#26282E] focus-visible:border-[#0A84FF] focus-visible:ring-2 focus-visible:ring-[#0A84FF]/30"
        >
          {options.map((opt) => (
            <option key={opt.value} value={opt.value} className="bg-[#1C1E22] text-[#F5F5F7]">
              {opt.label}
            </option>
          ))}
        </select>
        <svg
          aria-hidden
          viewBox="0 0 16 16"
          fill="none"
          className="pointer-events-none absolute top-1/2 right-2.5 size-3.5 -translate-y-1/2 text-[#8E8E93]"
        >
          <path
            d="M4.5 6.25 8 9.75l3.5-3.5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </div>
  )
}

export function MarketplaceView() {
  const [algoritmo, setAlgoritmo] = useState<'heap' | 'quick' | 'merge'>('merge')
  const [ordem, setOrdem] = useState<'desc' | 'asc'>('desc')
  const [quantidade, setQuantidade] = useState<string>('1000')
  const [cenario, setCenario] = useState<'aleatorio' | 'ordenado' | 'inverso'>('aleatorio')
  const [categoria, setCategoria] = useState<string>('todas')
  const [busca, setBusca] = useState<string>('')
  const [pagina, setPagina] = useState<number>(1)

  const [dados, setDados] = useState<MarketplaceResponse | null>(null)
  const [carregando, setCarregando] = useState<boolean>(true)
  const [erro, setErro] = useState<string | null>(null)

  const [comparacao, setComparacao] = useState<ComparacaoOrdenacaoResponse | null>(null)
  const [comparando, setComparando] = useState<boolean>(false)

  // Modal de cadastro de novo produto (Modulo 1 CRUD)
  const [dialogAberto, setDialogAberto] = useState(false)
  const [novoNome, setNovoNome] = useState('')
  const [novaCategoria, setNovaCategoria] = useState('eletronicos')
  const [novoPreco, setNovoPreco] = useState('4990.00')
  const [novoFrete, setNovoFrete] = useState('34.90')
  const [salvandoProduto, setSalvandoProduto] = useState(false)

  const carregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)
    try {
      const res = await api.marketplaceProdutos({
        algoritmo,
        ordem,
        quantidade,
        cenario,
        categoria,
        busca: busca.trim() || undefined,
        pagina,
        por_pagina: 24,
      })
      setDados(res)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao ordenar produtos')
    } finally {
      setCarregando(false)
    }
  }, [algoritmo, ordem, quantidade, cenario, categoria, busca, pagina])

  useEffect(() => {
    const timer = setTimeout(() => {
      void carregar()
    }, busca ? 220 : 0)
    return () => clearTimeout(timer)
  }, [carregar, busca])

  // Reseta comparacao quando parametros mudam
  useEffect(() => {
    setComparacao(null)
  }, [quantidade, cenario, ordem, categoria])

  const executarComparacao = async () => {
    if (comparando) return
    setComparando(true)
    try {
      const res = await api.compararOrdenacao({
        quantidade,
        cenario,
        ordem,
        categoria,
      })
      setComparacao(res)
      toast.success(`Comparação concluída (${formatarNumero(res.quantidade_processada)} itens)`, {
        description: res.mais_rapido ? `Mais rápido: ${res.mais_rapido}` : undefined,
      })
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Erro ao comparar algoritmos')
    } finally {
      setComparando(false)
    }
  }

  const handleCadastrarProduto = async () => {
    const preco = Number(novoPreco.replace(',', '.'))
    const frete = Number(novoFrete.replace(',', '.'))
    if (!Number.isFinite(preco) || preco <= 0) {
      toast.error('Informe um preço válido maior que zero.')
      return
    }
    setSalvandoProduto(true)
    try {
      const { produto } = await api.cadastrarProduto({
        nome_exibicao: novoNome.trim() || 'Produto Premium Logística',
        categoria: novaCategoria,
        preco_medio: preco,
        frete_medio: Number.isFinite(frete) ? frete : 19.9,
        quantidade_vendida: 1,
      })
      toast.success('Produto adicionado ao catálogo', {
        description: `${produto.nome_exibicao} (${formatarMoeda(produto.preco_medio)})`,
      })
      setDialogAberto(false)
      setNovoNome('')
      setPagina(1)
      await carregar()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : 'Erro ao cadastrar produto')
    } finally {
      setSalvandoProduto(false)
    }
  }

  const handleComprar = (produto: Produto) => {
    toast.success('Produto adicionado à simulação', {
      description: `${produto.nome_exibicao} — ${formatarMoeda(produto.preco_medio)} (+ ${formatarMoeda(produto.frete_medio)} frete)`,
    })
  }

  const categoriasOpts = [
    { value: 'todas', label: 'Todas as categorias' },
    ...(dados?.categorias.slice(0, 35).map((c) => ({ value: c.id, label: c.label })) ?? []),
  ]

  const exec = dados?.execucao
  const pag = dados?.paginacao
  const maxTempoComp = comparacao
    ? Math.max(...comparacao.resultados.map((r) => r.tempo_ms), 0.001)
    : 1

  return (
    <div className="flex flex-col gap-5">
      {/* Cabecalho limpo da tela */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-[22px] font-semibold tracking-[-0.025em] text-[#F5F5F7] sm:text-[26px]">
            Catálogo de produtos
          </h1>
          <p className="mt-1 max-w-2xl text-[13px] leading-relaxed text-[#98989F]">
            Ordene itens reais em Python com Merge, Quick ou Heap Sort e acompanhe o desempenho da
            execução.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setDialogAberto(true)}
            className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-white/[0.1] bg-[#222429] px-3.5 text-[13px] font-medium text-[#F5F5F7] transition-colors hover:border-white/[0.18] hover:bg-[#2A2C32] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0A84FF]"
          >
            <HugeiconsIcon icon={Add01Icon} size={15} />
            <span>Novo produto</span>
          </button>

          <button
            type="button"
            disabled={comparando}
            onClick={() => void executarComparacao()}
            className="inline-flex h-9 cursor-pointer items-center gap-2 rounded-lg bg-[#0A84FF] px-3.5 text-[13px] font-medium text-white transition-colors hover:bg-[#1E8FFF] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0A84FF] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {comparando && (
              <span
                aria-hidden
                className="size-3.5 animate-spin rounded-full border-2 border-white/30 border-t-white"
              />
            )}
            <span>{comparando ? 'Comparando...' : 'Comparar os 3'}</span>
          </button>
        </div>
      </div>

      {/* Painel de filtros e telemetria */}
      <section className="overflow-hidden rounded-xl border border-white/[0.08] bg-[#18191C]">
        <div className="grid grid-cols-2 gap-2.5 p-3.5 sm:gap-3 sm:p-4 md:grid-cols-3 lg:grid-cols-5">
          <SelectField
            id="filtro-algoritmo"
            label="Algoritmo"
            value={algoritmo}
            onChange={(v) => {
              setAlgoritmo(v as 'heap' | 'quick' | 'merge')
              setPagina(1)
            }}
            options={ALGORITMOS_OPTS}
            className="col-span-2 md:col-span-1"
          />

          <SelectField
            id="filtro-ordem"
            label="Ordenação por preço"
            value={ordem}
            onChange={(v) => {
              setOrdem(v as 'desc' | 'asc')
              setPagina(1)
            }}
            options={ORDEM_OPTS}
          />

          <SelectField
            id="filtro-quantidade"
            label="Volume (N)"
            value={quantidade}
            onChange={(v) => {
              setQuantidade(v)
              setPagina(1)
            }}
            options={QUANTIDADE_OPTS}
          />

          <SelectField
            id="filtro-cenario"
            label="Cenário de entrada"
            value={cenario}
            onChange={(v) => {
              setCenario(v as 'aleatorio' | 'ordenado' | 'inverso')
              setPagina(1)
            }}
            options={CENARIO_OPTS}
          />

          <SelectField
            id="filtro-categoria"
            label="Categoria"
            value={categoria}
            onChange={(v) => {
              setCategoria(v)
              setPagina(1)
            }}
            options={categoriasOpts}
          />
        </div>

        {/* Faixa de telemetria integrada ao painel */}
        {exec && (
          <div className="grid grid-cols-2 border-t border-white/[0.07] bg-[#141518] sm:grid-cols-4">
            <div className="border-r border-b border-white/[0.07] px-3.5 py-2.5 sm:border-b-0 sm:px-4 sm:py-3">
              <div className="text-[11px] text-[#8E8E93]">Tempo ({exec.algoritmo_nome})</div>
              <div className="mt-0.5 text-[16px] font-semibold tracking-[-0.015em] text-[#409CFF] tabular-nums">
                {exec.tempo_ms.toFixed(3)} ms
              </div>
            </div>

            <div className="border-b border-white/[0.07] px-3.5 py-2.5 sm:border-r sm:border-b-0 sm:px-4 sm:py-3">
              <div className="text-[11px] text-[#8E8E93]">Comparações</div>
              <div className="mt-0.5 text-[15px] font-semibold text-[#F5F5F7] tabular-nums">
                {formatarNumero(exec.comparacoes)}
              </div>
            </div>

            <div className="border-r border-white/[0.07] px-3.5 py-2.5 sm:px-4 sm:py-3">
              <div className="text-[11px] text-[#8E8E93]">
                {formatarRotuloMovimentacao(exec.tipo_movimentacao)}
              </div>
              <div className="mt-0.5 text-[15px] font-semibold text-[#F5F5F7] tabular-nums">
                {formatarNumero(exec.movimentacoes)}
              </div>
            </div>

            <div className="px-3.5 py-2.5 sm:px-4 sm:py-3">
              <div className="flex items-center gap-1.5 text-[11px] text-[#8E8E93]">
                <span className="tabular-nums">{formatarNumero(exec.quantidade_processada)} itens</span>
                <span className="font-mono text-[10px] text-[#6E6E73]">
                  {exec.complexidade_tempo}
                </span>
              </div>
              <div className="mt-0.5 flex items-center gap-1.5 text-[13px] font-medium">
                <HugeiconsIcon
                  icon={CheckmarkCircle02Icon}
                  size={14}
                  className={exec.ordenado_corretamente ? 'text-[#30D158]' : 'text-[#FF453A]'}
                />
                <span className={exec.ordenado_corretamente ? 'text-[#E5E5EA]' : 'text-[#FF453A]'}>
                  {exec.ordenado_corretamente ? 'Ordenação validada' : 'Falha na validação'}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Alerta didatico quando Quick Sort em cenario ordenado/inverso */}
        {exec && exec.algoritmo_id === 'quick' && exec.cenario !== 'aleatorio' && (
          <div className="flex items-start gap-2.5 border-t border-[#FF9F0A]/25 bg-[#FF9F0A]/[0.08] px-4 py-2.5 text-[12px] leading-relaxed text-[#FFD180]">
            <HugeiconsIcon icon={FlashIcon} size={15} className="mt-0.5 shrink-0 text-[#FF9F0A]" />
            <span>
              <strong className="font-semibold text-[#FFE0A3]">Pior caso O(n²) em ação:</strong> o
              Quick Sort usa pivô fixo (Lomuto), gerando partições desbalanceadas em entradas já
              ordenadas ou inversas. Use <strong>Comparar os 3</strong> para contrastar com Heap
              Sort e Merge Sort.
            </span>
          </div>
        )}
      </section>

      {/* Painel de Comparacao Lado a Lado (quando disparado) */}
      {comparacao && (
        <section className="rounded-xl border border-white/[0.08] bg-[#18191C] p-4">
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-[15px] font-semibold tracking-[-0.01em] text-[#F5F5F7]">
                Comparação ao vivo ({formatarNumero(comparacao.quantidade_processada)} itens,{' '}
                {formatarNomeCenario(comparacao.cenario)})
              </h2>
              <p className="mt-0.5 text-[12px] text-[#8E8E93]">
                Os três algoritmos receberam exatamente o mesmo conjunto de entrada.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {comparacao.mais_rapido && (
                <span className="rounded-md border border-[#30D158]/30 bg-[#30D158]/10 px-2.5 py-1 text-[12px] font-medium text-[#30D158]">
                  Mais rápido: {comparacao.mais_rapido}
                </span>
              )}
              <button
                type="button"
                aria-label="Fechar comparação"
                onClick={() => setComparacao(null)}
                className="inline-flex size-7 cursor-pointer items-center justify-center rounded-md text-[#8E8E93] transition-colors hover:bg-white/[0.08] hover:text-[#F5F5F7]"
              >
                <HugeiconsIcon icon={Cancel01Icon} size={14} />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {comparacao.resultados.map((item) => {
              const pct = Math.max(4, Math.round((item.tempo_ms / maxTempoComp) * 100))
              const vencedor = item.algoritmo_nome === comparacao.mais_rapido
              return (
                <div
                  key={item.algoritmo_id}
                  className={`rounded-lg border p-3.5 ${
                    vencedor
                      ? 'border-[#30D158]/35 bg-[#30D158]/[0.06]'
                      : 'border-white/[0.08] bg-[#1D1F23]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[13px] font-semibold text-[#F5F5F7]">
                      {item.algoritmo_nome}
                    </span>
                    <span className="font-mono text-[11px] text-[#8E8E93]">
                      {item.complexidade_tempo}
                    </span>
                  </div>
                  <div className="mt-2 flex items-baseline justify-between gap-2">
                    <span className="text-[20px] font-semibold tracking-[-0.02em] text-[#F5F5F7] tabular-nums">
                      {item.tempo_ms.toFixed(3)} ms
                    </span>
                    <span className="text-[11px] text-[#8E8E93]">
                      Espaço {item.complexidade_espaco}
                    </span>
                  </div>
                  <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-white/[0.08]">
                    <div
                      className={`h-full rounded-full transition-all duration-300 ${
                        vencedor ? 'bg-[#30D158]' : 'bg-[#0A84FF]/75'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="mt-3 flex items-center justify-between text-[12px] text-[#98989F] tabular-nums">
                    <span>Comparações: {formatarNumero(item.comparacoes)}</span>
                    <span>
                      {formatarRotuloMovimentacao(item.tipo_movimentacao)}:{' '}
                      {formatarNumero(item.movimentacoes)}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </section>
      )}

      {/* Erro */}
      {erro && (
        <div className="rounded-lg border border-[#FF453A]/30 bg-[#FF453A]/10 px-4 py-3 text-[13px] text-[#FF9B94]">
          {erro}
        </div>
      )}

      {/* Barra de busca, resumo e paginacao */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-col gap-2.5 sm:flex-row sm:items-center">
          <div className="relative w-full sm:max-w-xs">
            <HugeiconsIcon
              icon={AiSearch02Icon}
              size={15}
              className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-[#8E8E93]"
            />
            <input
              type="text"
              value={busca}
              onChange={(e) => {
                setBusca(e.target.value)
                setPagina(1)
              }}
              placeholder="Buscar categoria ou ID do produto..."
              aria-label="Buscar categoria ou ID do produto"
              className="h-9 w-full rounded-lg border border-white/[0.1] bg-[#18191C] pr-8 pl-9 text-[13px] text-[#F5F5F7] placeholder:text-[#6E6E73] transition-colors outline-none hover:border-white/[0.16] focus-visible:border-[#0A84FF] focus-visible:ring-2 focus-visible:ring-[#0A84FF]/30"
            />
            {busca && (
              <button
                type="button"
                aria-label="Limpar busca"
                onClick={() => {
                  setBusca('')
                  setPagina(1)
                }}
                className="absolute top-1/2 right-2 flex size-5 -translate-y-1/2 cursor-pointer items-center justify-center rounded text-[#8E8E93] hover:bg-white/[0.08] hover:text-[#F5F5F7]"
              >
                <HugeiconsIcon icon={Cancel01Icon} size={13} />
              </button>
            )}
          </div>

          {pag && exec && (
            <p className="text-[12px] text-[#8E8E93] tabular-nums">
              {pag.total_itens > 0 ? (
                <>
                  Exibindo{' '}
                  <strong className="font-medium text-[#D1D1D6]">
                    {(pag.pagina - 1) * pag.por_pagina + 1}–
                    {Math.min(pag.pagina * pag.por_pagina, pag.total_itens)}
                  </strong>{' '}
                  de{' '}
                  <strong className="font-medium text-[#D1D1D6]">
                    {formatarNumero(pag.total_itens)}
                  </strong>{' '}
                  <span className="hidden xl:inline">
                    (faixa de {formatarMoeda(exec.menor_preco)} a {formatarMoeda(exec.maior_preco)})
                  </span>
                </>
              ) : (
                'Nenhum produto encontrado para o filtro atual.'
              )}
            </p>
          )}
        </div>

        {pag && (
          <div
            role="group"
            aria-label="Paginação do catálogo"
            className="inline-flex h-8 w-fit items-center overflow-hidden rounded-lg border border-white/[0.1] bg-[#18191C] text-[12px]"
          >
            <button
              type="button"
              aria-label="Página anterior"
              disabled={pag.pagina <= 1 || carregando}
              onClick={() => setPagina((p) => Math.max(1, p - 1))}
              className="inline-flex h-full cursor-pointer items-center justify-center px-2.5 text-[#D1D1D6] transition-colors hover:bg-white/[0.06] disabled:cursor-not-allowed disabled:opacity-35"
            >
              <HugeiconsIcon icon={ArrowLeft01Icon} size={14} />
            </button>
            <span className="border-x border-white/[0.08] px-3 font-medium text-[#98989F] tabular-nums">
              {pag.pagina} / {pag.total_paginas}
            </span>
            <button
              type="button"
              aria-label="Próxima página"
              disabled={pag.pagina >= pag.total_paginas || carregando}
              onClick={() => setPagina((p) => Math.min(pag.total_paginas, p + 1))}
              className="inline-flex h-full cursor-pointer items-center justify-center px-2.5 text-[#D1D1D6] transition-colors hover:bg-white/[0.06] disabled:cursor-not-allowed disabled:opacity-35"
            >
              <HugeiconsIcon icon={ArrowRight01Icon} size={14} />
            </button>
          </div>
        )}
      </div>

      {/* Grade de Produtos limpa e escaneavel */}
      {carregando && !dados ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div
              key={i}
              className="h-40 animate-pulse rounded-xl border border-white/[0.07] bg-[#18191C]"
            />
          ))}
        </div>
      ) : dados && dados.itens.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-white/[0.08] bg-[#18191C] px-6 py-14 text-center">
          <p className="text-[14px] font-medium text-[#F5F5F7]">
            Nenhum produto corresponde à busca
          </p>
          <p className="text-[12px] text-[#8E8E93]">
            Limpe o campo de busca ou troque a categoria selecionada para ver os itens ordenados.
          </p>
          {busca && (
            <button
              type="button"
              onClick={() => {
                setBusca('')
                setPagina(1)
              }}
              className="mt-2 h-8 cursor-pointer rounded-lg border border-white/[0.1] bg-[#222429] px-3 text-[12px] font-medium text-[#F5F5F7] hover:bg-[#2A2C32]"
            >
              Limpar busca
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {dados?.itens.map((produto, idx) => {
            const rank = ((pag?.pagina ?? 1) - 1) * (pag?.por_pagina ?? 24) + idx + 1
            return (
              <article
                key={produto.id_produto}
                className="flex flex-col justify-between gap-3.5 rounded-xl border border-white/[0.08] bg-[#1A1C20] p-4 transition-colors duration-150 hover:border-white/[0.15] hover:bg-[#1F2126]"
              >
                <div>
                  {/* Posicao no ranking + categoria */}
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2">
                      <span className="shrink-0 rounded-md bg-white/[0.06] px-1.5 py-0.5 text-[11px] font-medium text-[#AEAEB2] tabular-nums">
                        #{rank}
                      </span>
                      <span className="truncate text-[12px] text-[#8E8E93]">
                        {produto.categoria_label}
                      </span>
                    </div>

                    {produto.custom && (
                      <span className="shrink-0 rounded-md bg-[#30D158]/15 px-1.5 py-0.5 text-[11px] font-medium text-[#30D158]">
                        Novo
                      </span>
                    )}
                  </div>

                  {/* Nome e identificador */}
                  <h3 className="mt-2.5 line-clamp-1 text-[14px] font-semibold tracking-[-0.01em] text-[#F5F5F7]">
                    {produto.nome_exibicao}
                  </h3>
                  <p className="mt-0.5 font-mono text-[11px] text-[#6E6E73]">
                    {produto.id_produto.slice(0, 12)}
                  </p>

                  {/* Preco e volume de vendas */}
                  <div className="mt-3.5 flex items-baseline justify-between gap-2">
                    <span className="text-[20px] font-semibold tracking-[-0.02em] text-[#F5F5F7] tabular-nums">
                      {formatarMoeda(produto.preco_medio)}
                    </span>
                    <span className="text-[12px] text-[#8E8E93] tabular-nums">
                      {produto.quantidade_vendida}{' '}
                      {produto.quantidade_vendida === 1 ? 'venda' : 'vendas'}
                    </span>
                  </div>
                </div>

                {/* Frete + acao */}
                <div className="flex items-center justify-between gap-2 border-t border-white/[0.07] pt-3">
                  <span className="text-[12px] text-[#8E8E93] tabular-nums">
                    Frete{' '}
                    <span className="font-medium text-[#D1D1D6]">
                      {formatarMoeda(produto.frete_medio)}
                    </span>
                  </span>
                  <button
                    type="button"
                    onClick={() => handleComprar(produto)}
                    className="h-7 cursor-pointer rounded-md border border-white/[0.1] bg-white/[0.05] px-2.5 text-[12px] font-medium text-[#E5E5EA] transition-colors hover:border-white/[0.18] hover:bg-white/[0.1] hover:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0A84FF]"
                  >
                    Simular
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}

      {/* Dialog de Cadastro de Produto (Modulo 1 CRUD) */}
      <GlassDialog open={dialogAberto} onOpenChange={setDialogAberto}>
        <GlassDialogContent className="w-full max-w-md">
          <GlassDialogTitle>Cadastrar produto no catálogo</GlassDialogTitle>
          <GlassDialogDescription>
            Adicione um produto de teste em memória para validar a ordenação ao vivo com Heap, Quick
            e Merge Sort.
          </GlassDialogDescription>

          <div className="mt-4 flex flex-col gap-3">
            <label className="flex flex-col gap-1.5 text-xs font-medium text-[#D1D1D6]">
              Nome do produto
              <GlassInput
                size="md"
                placeholder="Ex.: Notebook Gamer Ultra"
                value={novoNome}
                onValueChange={setNovoNome}
                clearLabel="Limpar nome"
                className="w-full"
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="flex flex-col gap-1.5 text-xs font-medium text-[#D1D1D6]">
                Preço (R$)
                <GlassInput
                  size="md"
                  type="number"
                  step="0.01"
                  value={novoPreco}
                  onValueChange={setNovoPreco}
                  clearable={false}
                  className="w-full"
                />
              </label>

              <label className="flex flex-col gap-1.5 text-xs font-medium text-[#D1D1D6]">
                Frete médio (R$)
                <GlassInput
                  size="md"
                  type="number"
                  step="0.01"
                  value={novoFrete}
                  onValueChange={setNovoFrete}
                  clearable={false}
                  className="w-full"
                />
              </label>
            </div>

            <label className="flex flex-col gap-1.5 text-xs font-medium text-[#D1D1D6]">
              Categoria (slug)
              <GlassInput
                size="md"
                placeholder="eletronicos, pcs, beleza_saude..."
                value={novaCategoria}
                onValueChange={setNovaCategoria}
                clearable={false}
                className="w-full"
              />
            </label>
          </div>

          <GlassDialogFooter className="mt-5">
            <GlassDialogClose variant="quiet">Cancelar</GlassDialogClose>
            <GlassButton
              size="md"
              material="tinted"
              className="bg-[#0A84FF] text-white"
              disabled={salvandoProduto}
              onClick={handleCadastrarProduto}
            >
              {salvandoProduto ? 'Salvando...' : 'Adicionar'}
            </GlassButton>
          </GlassDialogFooter>
        </GlassDialogContent>
      </GlassDialog>
    </div>
  )
}
