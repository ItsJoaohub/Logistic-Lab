export interface Produto {
  id_produto: string
  id_categoria: string
  categoria: string
  categoria_label: string
  nome_exibicao: string
  preco_medio: number
  frete_medio: number
  quantidade_vendida: number
  custom?: boolean
}

export interface ExecucaoOrdenacao {
  algoritmo_id: 'heap' | 'quick' | 'merge'
  algoritmo_nome: string
  ordem: 'desc' | 'asc'
  cenario: 'aleatorio' | 'ordenado' | 'inverso'
  quantidade_processada: number
  tempo_ms: number
  comparacoes: number
  tipo_movimentacao: string
  movimentacoes: number
  ordenado_corretamente: boolean
  complexidade_tempo: string
  complexidade_espaco: string
  menor_preco: number
  maior_preco: number
}

export interface MarketplaceResponse {
  itens: Produto[]
  paginacao: {
    pagina: number
    por_pagina: number
    total_itens: number
    total_paginas: number
    total_catalogo: number
  }
  execucao: ExecucaoOrdenacao
  categorias: { id: string; label: string }[]
}

export interface ComparacaoOrdenacaoItem {
  algoritmo_id: 'heap' | 'quick' | 'merge'
  algoritmo_nome: string
  tempo_ms: number
  comparacoes: number
  tipo_movimentacao: string
  movimentacoes: number
  ordenado_corretamente: boolean
  complexidade_tempo: string
  complexidade_espaco: string
}

export interface ComparacaoOrdenacaoResponse {
  quantidade_processada: number
  cenario: string
  ordem: string
  mais_rapido: string | null
  resultados: ComparacaoOrdenacaoItem[]
}

export interface Vendedor {
  id_vendedor: string
  codigo_curto: string
  cidade: string
  estado: string
  prefixo_cep: string
  lat: number
  lon: number
  total_pedidos: number
  total_cidades: number
  total_estados: number
  variedade_prazos: number
  destaque: boolean
}

export interface PedidoVendedor {
  id_pedido: string
  id_cliente: string
  id_unico_cliente: string
  status_pedido: string
  data_hora_compra: string
  data_estimada_entrega: string
  cidade_cliente: string
  estado_cliente: string
  prefixo_cep: string
  prazo_dias: number
  faixa_prazo: 'curto' | 'medio' | 'longo'
  faixa_distancia: 'mesma_cidade' | 'mesmo_estado' | 'outro_estado'
  valor_total: number
  frete_total: number
  itens_count: number
  lat: number
  lon: number
  coord_exata: boolean
  simulado: boolean
}

export interface ClassificacaoItem {
  id_pedido: string
  faixa_prazo: string
  faixa_distancia: string
  prioridade: 'alta' | 'media' | 'baixa'
  peso_prioridade: number
  passos: { atributo: string; valor: string; ganho: number }[]
  regra_aplicada: string
}

export interface ClassificacaoResponse {
  total_classificados: number
  tempo_ms: number
  resumo: { alta: number; media: number; baixa: number }
  classificacoes: ClassificacaoItem[]
}

export interface VerticeGrafo {
  id_vertice: string
  tipo: 'vendedor' | 'cliente'
  id_referencia: string
  id_pedido: string | null
  cidade: string
  estado: string
  prioridade: 'origem' | 'alta' | 'media' | 'baixa'
  peso_prioridade: number
  prazo_dias?: number
  valor_total?: number
  lat: number
  lon: number
}

export interface ArestaGrafo {
  origem: string
  destino: string
  custo: number
  distancia_km: number
}

export interface ResultadoBuscaAlgoritmo {
  caminho: string[]
  rotulos: string[]
  paradas: number
  custo_prioridade: number
  distancia_km: number
  tempo_ms: number
  operacoes: Record<string, number>
  total_operacoes: number
  niveis?: Record<string, number>
  ordem_visitacao?: string[]
  custos_minimos?: Record<string, number | null>
}

export interface RotaBuscasResponse {
  vendedor: Vendedor
  origem: string
  destino_comparacao: string
  resumo_grafo: {
    total_vertices: number
    total_clientes: number
    total_arestas: number
  }
  vertices: VerticeGrafo[]
  arestas: ArestaGrafo[]
  comparacao_buscas: {
    destino: string
    destino_rotulo: string
    bfs: ResultadoBuscaAlgoritmo
    dfs: ResultadoBuscaAlgoritmo
    dijkstra: ResultadoBuscaAlgoritmo
  }
}

export interface ParadaRotaOtimizada {
  ordem: number
  id_vertice: string
  tipo: 'vendedor' | 'cliente'
  cidade: string
  estado: string
  prioridade: 'origem' | 'alta' | 'media' | 'baixa'
  urgencia: number
  soma_urgencia_pendentes: number
  distancia_trecho_km: number
  distancia_acumulada_km: number
  espera_ponderada_pedido: number
  espera_ponderada_acumulada: number
  lat: number
  lon: number
  id_pedido: string | null
}

export interface CandidataCalibracao {
  alfa: number
  fator_lambda: number
  distancia_total_km: number
  desvio_distancia_pct: number
  espera_ponderada: number
  respeita_limite: boolean
  selecionada: boolean
  ultima_parada: string
  ultima_parada_rotulo: string
}

export interface RotaOtimizadaResponse {
  vendedor: Vendedor
  origem: string
  ultima_parada: string
  ultima_parada_rotulo: string
  urgencias_modelo: Record<'alta' | 'media' | 'baixa', number>
  limite_pedidos: number
  total_pedidos: number
  distancia_total_km: number
  espera_ponderada: number
  calibracao: {
    politica_desvio_max_pct: number
    grade_alfa: number[]
    soma_urgencias_iniciais: number
    alfa_selecionado: number
    fator_lambda_selecionado: number
    desvio_distancia_pct: number
    reducao_espera_pct: number
    referencia: {
      distancia_total_km: number
      espera_ponderada: number
      ultima_parada: string
      ultima_parada_rotulo: string
    }
    candidatas: CandidataCalibracao[]
  }
  aviso_modelo: string
  tempo_ms: number
  operacoes: {
    execucoes_dijkstra: number
    estados_retirados: number
    estados_gerados: number
    transicoes_avaliadas: number
    relaxamentos_aceitos: number
  }
  caminho: string[]
  rota_otimizada: ParadaRotaOtimizada[]
}

export interface NoArvoreID3 {
  atributo?: string
  ganho?: number
  classe: 'alta' | 'media' | 'baixa'
  ramos?: Record<string, NoArvoreID3>
}

export interface ExperimentoOrdenacao {
  tamanho: number
  cenario: 'aleatorio' | 'ordenado' | 'inverso'
  algoritmo: 'Heap Sort' | 'Quick Sort' | 'Merge Sort'
  tempo_ms: number
  comparacoes: number
  tipo_movimentacao: string
  trocas_ou_movimentacoes: number
  memoria_pico_kb: number
  ordenado_corretamente: boolean
}

export interface ResumoLaboratorio {
  id3: {
    registros_treino: number
    distribuicao_classes: Record<string, number>
    entropia_conjunto: number
    ganhos: {
      atributo: string
      entropia_conjunto: number
      entropia_restante: number
      ganho: number
      partes: { valor: string; quantidade: number; entropia: number; peso: number }[]
    }[]
    atributo_mais_relevante: string
    arvore: NoArvoreID3
    regras: string[]
    teste: {
      total: number
      acertos: number
      acuracia_pct: number
    }
  }
  ordenacao: {
    total_catalogo: number
    experimentos: ExperimentoOrdenacao[]
  }
  grafos: BenchmarkGrafoResponse
  complexidade_big_o: {
    modulo: string
    algoritmo: string
    melhor: string
    medio: string
    pior: string
    espaco: string
    observacao: string
  }[]
}

export interface BenchmarkGrafoResponse {
  vendedor_padrao: string
  quantidade_pedidos?: number
  resumo_grafo: RotaBuscasResponse['resumo_grafo'] | null
  comparacao_buscas: RotaBuscasResponse['comparacao_buscas'] | null
}

export interface RecalculoOrdenacaoResponse {
  cenario: 'aleatorio' | 'ordenado' | 'inverso'
  semente: number
  tempo_total_ms: number
  executado_em: string
  experimentos: ExperimentoOrdenacao[]
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.erro || `Falha na requisicao (${res.status})`)
  }
  return data as T
}

export const api = {
  health: () =>
    request<{
      status: string
      tempo_carga_ms: number
      total_produtos: number
      total_vendedores: number
      total_categorias: number
    }>('/api/health'),

  marketplaceProdutos: (params: {
    algoritmo: 'heap' | 'quick' | 'merge'
    ordem: 'desc' | 'asc'
    quantidade: string
    cenario: 'aleatorio' | 'ordenado' | 'inverso'
    categoria?: string
    busca?: string
    pagina?: number
    por_pagina?: number
  }) => {
    const q = new URLSearchParams()
    q.set('algoritmo', params.algoritmo)
    q.set('ordem', params.ordem)
    q.set('quantidade', params.quantidade)
    q.set('cenario', params.cenario)
    if (params.categoria && params.categoria !== 'todas') q.set('categoria', params.categoria)
    if (params.busca) q.set('busca', params.busca)
    if (params.pagina) q.set('pagina', String(params.pagina))
    if (params.por_pagina) q.set('por_pagina', String(params.por_pagina))
    return request<MarketplaceResponse>(`/api/marketplace/produtos?${q.toString()}`)
  },

  compararOrdenacao: (params: {
    quantidade: string
    cenario: 'aleatorio' | 'ordenado' | 'inverso'
    ordem: 'desc' | 'asc'
    categoria?: string
  }) => {
    const q = new URLSearchParams()
    q.set('quantidade', params.quantidade)
    q.set('cenario', params.cenario)
    q.set('ordem', params.ordem)
    if (params.categoria && params.categoria !== 'todas') q.set('categoria', params.categoria)
    return request<ComparacaoOrdenacaoResponse>(`/api/marketplace/comparar?${q.toString()}`)
  },

  cadastrarProduto: (payload: {
    nome_exibicao: string
    categoria: string
    preco_medio: number
    frete_medio: number
    quantidade_vendida: number
  }) =>
    request<{ produto: Produto }>('/api/marketplace/produtos', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listarVendedores: (busca = '', limite = 35) => {
    const q = new URLSearchParams({ busca, limite: String(limite) })
    return request<{ total_vendedores: number; vendedores: Vendedor[] }>(
      `/api/vendedores?${q.toString()}`,
    )
  },

  pedidosVendedor: (idVendedor: string) =>
    request<{
      vendedor: Vendedor
      pedidos: PedidoVendedor[]
      ufs_disponiveis: string[]
    }>(`/api/vendedores/${encodeURIComponent(idVendedor)}/pedidos`),

  cadastrarPedidoVendedor: (
    idVendedor: string,
    payload: {
      cidade_cliente: string
      estado_cliente: string
      prazo_dias: number
      valor_total: number
      frete_total: number
    },
  ) =>
    request<{ pedido: PedidoVendedor }>(
      `/api/vendedores/${encodeURIComponent(idVendedor)}/pedidos`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    ),

  classificarPedidos: (idVendedor: string, idsPedidos: string[]) =>
    request<ClassificacaoResponse>('/api/classificacao/executar', {
      method: 'POST',
      body: JSON.stringify({ id_vendedor: idVendedor, ids_pedidos: idsPedidos }),
    }),

  gerarRota: (
    idVendedor: string,
    pedidos: { id_pedido: string; prioridade?: string }[],
    destinoComparacao?: string,
  ) =>
    request<RotaBuscasResponse>('/api/grafos/rota', {
      method: 'POST',
      body: JSON.stringify({
        id_vendedor: idVendedor,
        pedidos,
        destino_comparacao: destinoComparacao,
      }),
    }),

  calcularRotaOtimizada: (
    idVendedor: string,
    pedidos: { id_pedido: string; prioridade?: string }[],
  ) =>
    request<RotaOtimizadaResponse>('/api/grafos/rota-otimizada', {
      method: 'POST',
      body: JSON.stringify({
        id_vendedor: idVendedor,
        pedidos,
      }),
    }),

  resumoLaboratorio: () => request<ResumoLaboratorio>('/api/laboratorio/resumo'),

  recalcularOrdenacao: (cenario: 'aleatorio' | 'ordenado' | 'inverso') =>
    request<RecalculoOrdenacaoResponse>('/api/laboratorio/recalcular-ordenacao', {
      method: 'POST',
      body: JSON.stringify({ cenario }),
    }),

  benchmarkGrafo: (quantidadePedidos: number) =>
    request<BenchmarkGrafoResponse>('/api/laboratorio/benchmark-grafo', {
      method: 'POST',
      body: JSON.stringify({ quantidade_pedidos: quantidadePedidos }),
    }),
}

export function formatarMoeda(valor: number): string {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

export function formatarNumero(valor: number): string {
  return valor.toLocaleString('pt-BR')
}

export function formatarCidade(cidade: string, uf?: string): string {
  const cap = cidade
    .split(' ')
    .map((w) => (w.length > 2 ? w[0].toUpperCase() + w.slice(1) : w))
    .join(' ')
  return uf ? `${cap} / ${uf}` : cap
}
