const INTEGRANTES = [
  'Douglas Almeida dos Santos',
  'João Victor Souza Costa',
  'Eduardo Lima França',
]

const APLICACOES = [
  {
    modulo: 'Ordenação',
    algoritmos: 'Heap Sort, Quick Sort e Merge Sort',
    aplicacao: 'Ranking de preços no catálogo',
    tela: 'Marketplace',
    corDot: 'bg-[#38BDF8]',
  },
  {
    modulo: 'Classificação',
    algoritmos: 'Entropia, Ganho de Informação e ID3',
    aplicacao: 'Prioridade de risco nas entregas',
    tela: 'Vendedor & Rotas',
    corDot: 'bg-[#A78BFA]',
  },
  {
    modulo: 'Busca em grafos',
    algoritmos: 'BFS, DFS e Dijkstra',
    aplicacao: 'Exploração e rota de menor custo',
    tela: 'Vendedor & Rotas',
    corDot: 'bg-[#34D399]',
  },
  {
    modulo: 'Complexidade',
    algoritmos: 'Análise empírica e Notação Big O',
    aplicacao: 'Tempo, operações e consumo de memória',
    tela: 'Laboratório Big O',
    corDot: 'bg-[#FBBF24]',
  },
]

interface HubNode {
  id: string
  uf: string
  nome?: string
  x: number
  y: number
  tipo: 'origem' | 'alta' | 'media' | 'baixa'
}

const HUBS: HubNode[] = [
  { id: 'sp', uf: 'SP', nome: 'CD São Paulo', x: 245, y: 268, tipo: 'origem' },
  { id: 'pr', uf: 'PR', x: 186, y: 298, tipo: 'media' },
  { id: 'rj', uf: 'RJ', x: 312, y: 274, tipo: 'alta' },
  { id: 'mg', uf: 'MG', x: 288, y: 214, tipo: 'alta' },
  { id: 'go', uf: 'GO', x: 212, y: 196, tipo: 'media' },
  { id: 'ba', uf: 'BA', x: 356, y: 158, tipo: 'media' },
  { id: 'ce', uf: 'CE', x: 394, y: 92, tipo: 'baixa' },
  { id: 'pa', uf: 'PA', nome: 'Belém', x: 256, y: 66, tipo: 'baixa' },
]

const ARESTAS_BASE: [string, string][] = [
  ['sp', 'pr'],
  ['sp', 'rj'],
  ['sp', 'go'],
  ['pr', 'go'],
  ['rj', 'mg'],
  ['rj', 'ba'],
  ['go', 'mg'],
  ['go', 'pa'],
  ['mg', 'ba'],
  ['ba', 'ce'],
  ['ce', 'pa'],
  ['sp', 'mg'],
  ['mg', 'pa'],
]

const COR_NO: Record<HubNode['tipo'], string> = {
  origem: '#38BDF8',
  alta: '#FB7185',
  media: '#FBBF24',
  baixa: '#34D399',
}

function LogisticsNetworkGraphic() {
  const mapaHubs = Object.fromEntries(HUBS.map((h) => [h.id, h])) as Record<string, HubNode>
  const origem = mapaHubs.sp

  // Caminho otimizado em destaque: SP -> MG -> PA (representacao visual da rota ponderada)
  const rotaOtimaD = `M ${mapaHubs.sp.x} ${mapaHubs.sp.y} L ${mapaHubs.mg.x} ${mapaHubs.mg.y} L ${mapaHubs.pa.x} ${mapaHubs.pa.y}`
  const rotaSecundariaD = `M ${mapaHubs.sp.x} ${mapaHubs.sp.y} L ${mapaHubs.rj.x} ${mapaHubs.rj.y} L ${mapaHubs.ba.x} ${mapaHubs.ba.y} L ${mapaHubs.ce.x} ${mapaHubs.ce.y}`

  return (
    <div
      aria-hidden="true"
      className="relative flex h-full w-full items-center justify-center select-none"
    >
      <svg
        viewBox="0 0 460 350"
        fill="none"
        className="h-auto w-full max-w-[440px] overflow-visible"
      >
        <defs>
          <linearGradient id="cover-opt-path" x1="245" y1="268" x2="256" y2="66" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#38BDF8" />
            <stop offset="55%" stopColor="#A78BFA" />
            <stop offset="100%" stopColor="#34D399" />
          </linearGradient>
          <radialGradient id="cover-origin-glow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.28" />
            <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Aneis geodeticos sutis em torno do CD */}
        <circle
          cx={origem.x}
          cy={origem.y}
          r={88}
          stroke="rgba(255,255,255,0.045)"
          strokeDasharray="2 6"
        />
        <circle
          cx={origem.x}
          cy={origem.y}
          r={162}
          stroke="rgba(255,255,255,0.035)"
          strokeDasharray="2 8"
        />

        {/* Halos sutis no no de origem */}
        <circle cx={origem.x} cy={origem.y} r={46} fill="url(#cover-origin-glow)" />

        {/* Arestas da malha do grafo */}
        {ARESTAS_BASE.map(([de, para]) => {
          const a = mapaHubs[de]
          const b = mapaHubs[para]
          return (
            <line
              key={`${de}-${para}`}
              x1={a.x}
              y1={a.y}
              x2={b.x}
              y2={b.y}
              stroke="rgba(255,255,255,0.09)"
              strokeWidth={1}
            />
          )
        })}

        {/* Rota secundaria sutil */}
        <path
          d={rotaSecundariaD}
          stroke="rgba(56,189,248,0.18)"
          strokeWidth={1.25}
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Rota de menor custo (trilha fixa + pulso luminoso suave) */}
        <path
          d={rotaOtimaD}
          stroke="url(#cover-opt-path)"
          strokeOpacity={0.42}
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d={rotaOtimaD}
          stroke="url(#cover-opt-path)"
          strokeWidth={2.5}
          strokeLinecap="round"
          strokeLinejoin="round"
          className="cover-route-pulse"
        />

        {/* Pesos discretos em arestas-chave */}
        <text
          x={276}
          y={246}
          fill="#6E6E73"
          fontSize="9.5"
          fontFamily="var(--font-mono)"
        >
          w=1
        </text>
        <text
          x={280}
          y={138}
          fill="#6E6E73"
          fontSize="9.5"
          fontFamily="var(--font-mono)"
        >
          w=1
        </text>
        <text
          x={216}
          y={136}
          fill="#52525B"
          fontSize="9.5"
          fontFamily="var(--font-mono)"
        >
          w=12
        </text>

        {/* Anel pulsante apenas na origem (CD Sao Paulo) */}
        <circle
          cx={origem.x}
          cy={origem.y}
          r={10}
          stroke="#38BDF8"
          strokeWidth={1.25}
          className="cover-node-ring"
        />

        {/* Nos do grafo */}
        {HUBS.map((hub) => {
          const isOrigem = hub.tipo === 'origem'
          const isDestino = hub.id === 'pa'
          return (
            <g key={hub.id}>
              <circle
                cx={hub.x}
                cy={hub.y}
                r={isOrigem ? 10 : isDestino ? 7.5 : 5.5}
                fill="#15161A"
                stroke={COR_NO[hub.tipo]}
                strokeOpacity={isOrigem || isDestino ? 0.9 : 0.55}
                strokeWidth={isOrigem ? 2 : 1.5}
              />
              <circle
                cx={hub.x}
                cy={hub.y}
                r={isOrigem ? 3.5 : 2.2}
                fill={COR_NO[hub.tipo]}
              />

              {hub.nome ? (
                <text
                  x={hub.x + (isOrigem ? 16 : 14)}
                  y={hub.y + 4}
                  fill="#E5E5EA"
                  fontSize="11.5"
                  fontWeight={500}
                  fontFamily="var(--font-sans)"
                >
                  {hub.nome}
                </text>
              ) : (
                <text
                  x={hub.x + 11}
                  y={hub.y + 3.5}
                  fill="#8E8E93"
                  fontSize="10"
                  fontFamily="var(--font-mono)"
                >
                  {hub.uf}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

export function CapaView() {
  return (
    <section
      aria-label="Capa de apresentação do projeto LogisticLab"
      className="relative flex min-h-[calc(100dvh-116px)] flex-col justify-between overflow-hidden rounded-3xl border border-white/[0.08] bg-[#15161A] px-7 py-7 sm:px-11 sm:py-9 lg:px-14 lg:py-10"
    >
      {/* Textura arquitetonica de pontos com mascara suave */}
      <div
        aria-hidden="true"
        className="cover-dot-surface pointer-events-none absolute inset-0"
        style={{
          maskImage:
            'radial-gradient(ellipse 78% 72% at 68% 44%, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.18) 65%, transparent 100%)',
          WebkitMaskImage:
            'radial-gradient(ellipse 78% 72% at 68% 44%, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.18) 65%, transparent 100%)',
        }}
      />

      {/* Luminosidade ambiente discreta e calma sobre a malha */}
      <div
        aria-hidden="true"
        className="cover-ambient-sheen pointer-events-none absolute inset-0"
        style={{
          background:
            'radial-gradient(circle 460px at 74% 42%, rgba(56, 189, 248, 0.085), rgba(167, 139, 250, 0.04) 48%, transparent 74%)',
        }}
      />

      {/* Faixa superior: Instituicao e Disciplina */}
      <header className="relative z-10 flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] pb-5 text-[13px] text-[#98989F]">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="font-medium text-[#E5E5EA]">Faculdade UNIALFA</span>
          <span className="text-white/20" aria-hidden="true">
            /
          </span>
          <span>Engenharia de Software (6P)</span>
        </div>

        <div className="text-[#98989F]">Complexidade de Algoritmos</div>
      </header>

      {/* Area central: Titulo editorial + Malha logistica viva */}
      <div className="relative z-10 my-auto grid grid-cols-1 items-center gap-8 py-8 lg:grid-cols-12 lg:gap-6 lg:py-6">
        <div className="flex flex-col gap-5 lg:col-span-7">
          <div className="inline-flex w-fit items-center gap-2.5 text-[14px] font-medium text-[#98989F]">
            <span className="size-2 rounded-full bg-[#38BDF8]" />
            <span className="text-[#D1D1D6]">LogisticLab</span>
          </div>

          <h1 className="max-w-[16ch] text-[36px] leading-[1.06] font-semibold tracking-[-0.035em] text-[#F5F5F7] sm:text-[48px] lg:text-[54px]">
            Sistema Inteligente de Logística e Entregas
          </h1>

          <p className="max-w-[46ch] text-[15px] leading-relaxed text-[#98989F] sm:text-[16px]">
            Classificação de prioridades, roteirização em grafos ponderados e ordenação de catálogo
            sobre uma base real de e-commerce brasileiro.
          </p>

          {/* Escala da base de dados (sem cards pesados, apenas linha tipografica limpa) */}
          <div className="mt-1 flex flex-wrap items-baseline gap-x-8 gap-y-3 pt-2">
            <div>
              <div className="text-[22px] font-semibold tracking-[-0.02em] text-[#F5F5F7] tabular-nums">
                32.951
              </div>
              <div className="text-[12px] text-[#8E8E93]">produtos no catálogo</div>
            </div>
            <div className="h-7 w-px bg-white/[0.08]" aria-hidden="true" />
            <div>
              <div className="text-[22px] font-semibold tracking-[-0.02em] text-[#F5F5F7] tabular-nums">
                88.364
              </div>
              <div className="text-[12px] text-[#8E8E93]">pedidos no treino ID3</div>
            </div>
            <div className="h-7 w-px bg-white/[0.08]" aria-hidden="true" />
            <div>
              <div className="text-[22px] font-semibold tracking-[-0.02em] text-[#F5F5F7] tabular-nums">
                3.095
              </div>
              <div className="text-[12px] text-[#8E8E93]">vendedores na malha</div>
            </div>
          </div>
        </div>

        <div className="hidden lg:col-span-5 lg:block">
          <LogisticsNetworkGraphic />
        </div>
      </div>

      {/* Mapa enxuto de onde cada algoritmo foi aplicado no sistema */}
      <div className="relative z-10 border-t border-white/[0.08] pt-6">
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 lg:gap-0 lg:divide-x lg:divide-white/[0.07]">
          {APLICACOES.map((item, idx) => (
            <div
              key={item.modulo}
              className={idx === 0 ? 'lg:pr-6' : idx === APLICACOES.length - 1 ? 'lg:pl-6' : 'lg:px-6'}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className={`size-1.5 rounded-full ${item.corDot}`} />
                  <span className="text-[14px] font-semibold text-[#F5F5F7]">{item.modulo}</span>
                </div>
                <span className="text-[11px] text-[#6E6E73]">{item.tela}</span>
              </div>
              <div className="mt-1.5 font-mono text-[12px] text-[#D1D1D6]">{item.algoritmos}</div>
              <div className="mt-1 text-[12px] text-[#8E8E93]">{item.aplicacao}</div>
            </div>
          ))}
        </div>

        {/* Rodape de creditos: Integrantes e Professor */}
        <footer className="mt-6 flex flex-col justify-between gap-4 border-t border-white/[0.07] pt-5 sm:flex-row sm:items-end">
          <div>
            <div className="text-[11px] text-[#6E6E73]">Integrantes</div>
            <div className="mt-1 flex flex-wrap items-center gap-x-5 gap-y-1 text-[13.5px] font-medium text-[#E5E5EA]">
              {INTEGRANTES.map((nome) => (
                <span key={nome}>{nome}</span>
              ))}
            </div>
          </div>

          <div className="sm:text-right">
            <div className="text-[11px] text-[#6E6E73]">Professor orientador</div>
            <div className="mt-1 text-[13.5px] font-medium text-[#E5E5EA]">
              Prof. Ricardo Andre Naka
            </div>
          </div>
        </footer>
      </div>
    </section>
  )
}
