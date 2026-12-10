import {
  Analytics01Icon,
  ContainerTruck01Icon,
  Presentation01Icon,
  ShoppingBag01Icon,
} from '@hugeicons/core-free-icons'
import { HugeiconsIcon } from '@hugeicons/react'
import { useEffect, useState } from 'react'

import { GlassTabs, setGlassTempo } from '@/components/liquid-glass'
import { GlassToaster } from '@/components/liquid-glass/glass-toast'
import { CapaView } from '@/features/capa/CapaView'
import { LaboratorioView } from '@/features/laboratorio/LaboratorioView'
import { MarketplaceView } from '@/features/marketplace/MarketplaceView'
import { VendedorView } from '@/features/vendedor/VendedorView'
import { api, formatarNumero } from '@/lib/api'

setGlassTempo('quick')

type AbaAtiva = 'capa' | 'marketplace' | 'vendedor' | 'laboratorio'

const NAVEGACAO_TABS = [
  {
    value: 'capa' as const,
    label: (
      <>
        <span className="sm:hidden">Capa</span>
        <span className="hidden sm:inline">Apresentação</span>
      </>
    ),
    icon: <HugeiconsIcon icon={Presentation01Icon} />,
  },
  {
    value: 'marketplace' as const,
    label: 'Marketplace',
    icon: <HugeiconsIcon icon={ShoppingBag01Icon} />,
  },
  {
    value: 'vendedor' as const,
    label: (
      <>
        <span className="sm:hidden">Rotas</span>
        <span className="hidden sm:inline">Vendedor &amp; Rotas</span>
      </>
    ),
    icon: <HugeiconsIcon icon={ContainerTruck01Icon} />,
  },
  {
    value: 'laboratorio' as const,
    label: (
      <>
        <span className="sm:hidden">Big O</span>
        <span className="hidden sm:inline">Laboratório Big O</span>
      </>
    ),
    icon: <HugeiconsIcon icon={Analytics01Icon} />,
  },
]

export function App() {
  const [aba, setAba] = useState<AbaAtiva>('capa')
  const [statusApi, setStatusApi] = useState<{
    ok: boolean
    produtos: number
    vendedores: number
  } | null>(null)

  useEffect(() => {
    api
      .health()
      .then((res) => {
        setStatusApi({
          ok: res.status === 'ok',
          produtos: res.total_produtos,
          vendedores: res.total_vendedores,
        })
      })
      .catch(() => {
        setStatusApi({ ok: false, produtos: 0, vendedores: 0 })
      })
  }, [])

  return (
    <div className="ambient-backdrop relative min-h-dvh w-full overflow-x-clip text-[#F5F5F7]">
      <GlassToaster
        title="Notificações"
        labels={{ less: 'Recolher', clear: 'Limpar' }}
      />

      {/* Barra superior estilo toolbar macOS */}
      <header className="sticky top-0 z-40 border-b border-white/[0.08] bg-[#16171A]/85 backdrop-blur-md">
        <div className="mx-auto grid max-w-[1360px] grid-cols-[1fr_auto] items-center gap-y-2.5 px-4 py-2.5 sm:px-6 lg:grid-cols-[1fr_auto_1fr] lg:gap-4">
          {/* Marca */}
          <div className="flex items-center gap-2.5">
            <div className="flex size-8 shrink-0 items-center justify-center rounded-lg border border-white/[0.1] bg-[#222429] text-[#F5F5F7]">
              <HugeiconsIcon icon={ContainerTruck01Icon} size={17} />
            </div>
            <div className="leading-tight">
              <div className="text-[14px] font-semibold tracking-[-0.015em] text-[#F5F5F7]">
                LogisticLab
              </div>
              <div className="hidden text-[11px] text-[#8E8E93] sm:block">
                Marketplace e Logística
              </div>
            </div>
          </div>

          {/* Status compacto no mobile (canto direito da linha 1) e desktop (coluna 3) */}
          <div className="flex items-center justify-end gap-2 text-[12px] text-[#98989F] lg:order-3">
            <span
              className={`size-1.5 shrink-0 rounded-full ${
                statusApi === null
                  ? 'animate-pulse bg-[#FF9F0A]'
                  : statusApi.ok
                    ? 'bg-[#30D158]'
                    : 'bg-[#FF453A]'
              }`}
            />
            <span className="tabular-nums">
              {statusApi === null
                ? 'Conectando...'
                : statusApi.ok
                  ? `${formatarNumero(statusApi.produtos)} produtos`
                  : 'API offline'}
            </span>
          </div>

          {/* Segmented Control centralizado (navegacao principal) */}
          <div className="col-span-2 flex justify-center lg:order-2 lg:col-span-1">
            <GlassTabs
              aria-label="Navegação principal do sistema"
              size="sm"
              className="max-w-full bg-white/[0.06] ring-1 ring-white/[0.07]"
              highlightClassName="bg-[#2C2E33] shadow-[0_1px_2px_rgba(0,0,0,0.35)]"
              options={NAVEGACAO_TABS}
              value={aba}
              onValueChange={setAba}
            />
          </div>
        </div>
      </header>

      {/* Conteudo Principal */}
      <main className="relative z-10 mx-auto max-w-[1360px] px-4 pt-6 pb-12 sm:px-6">
        {aba === 'capa' && <CapaView />}
        {aba === 'marketplace' && <MarketplaceView />}
        {aba === 'vendedor' && <VendedorView />}
        {aba === 'laboratorio' && <LaboratorioView />}
      </main>
    </div>
  )
}

export default App
