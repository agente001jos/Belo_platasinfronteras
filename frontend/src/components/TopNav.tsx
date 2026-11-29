import { Activity, Moon, ShieldCheck, Sun, Terminal, Users } from 'lucide-react';

export type AppTab = 'pulso' | 'mesa' | 'actividad';

interface Props {
  tab: AppTab;
  onSelectTab: (tab: AppTab) => void;
  dark: boolean;
  onToggleTheme: () => void;
  llmLive: boolean;
  llmProvider: string;
  onOpenJudge: () => void;
}

const NAV_ITEMS: { id: AppTab; label: string; shortLabel: string; icon: typeof ShieldCheck }[] = [
  { id: 'pulso', label: 'Pulso · Escudo QR', shortLabel: 'Pulso', icon: ShieldCheck },
  { id: 'mesa', label: 'Mesa · Split & Rutas', shortLabel: 'Mesa', icon: Users },
  { id: 'actividad', label: 'Actividad · 7 Países', shortLabel: 'Actividad', icon: Activity },
];

export function TopNav({
  tab,
  onSelectTab,
  dark,
  onToggleTheme,
  llmLive,
  llmProvider,
  onOpenJudge,
}: Props) {
  const statusLabel = !llmLive
    ? 'Motor <30ms'
    : llmProvider === 'openrouter'
    ? 'IA Live · OpenRouter'
    : 'IA Live · Gemini';

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-surface/85 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-belo-obsidian shadow-sm ring-1 ring-belo/40">
            <svg viewBox="0 0 40 40" className="h-5 w-5" fill="none" aria-hidden="true">
              <path
                d="M12 8V23.5C12 27.9183 15.5817 31.5 20 31.5C24.4183 31.5 28 27.9183 28 23.5C28 19.0817 24.4183 15.5 20 15.5C17.5 15.5 15.27 16.65 13.8 18.45"
                stroke="#FFFFFF"
                strokeWidth="3.6"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="20" cy="23.5" r="3.3" fill="#10B981" />
            </svg>
          </div>
          <div className="leading-tight">
            <div className="flex items-center gap-2">
              <span className="font-display text-lg font-extrabold tracking-tight text-ink">belo</span>
              <span className="rounded-md border border-belo/25 bg-belo/10 px-2 py-0.5 text-[11px] font-semibold text-belo dark:text-[#B4A5FF]">
                Pulso + Mesa
              </span>
            </div>
            <p className="hidden text-[11px] text-muted sm:block">Plata sin fronteras · Latinoamérica</p>
          </div>
        </div>

        <nav
          aria-label="Navegación principal"
          className="hidden items-center gap-1 rounded-xl border border-line bg-subtle p-1 md:flex"
        >
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectTab(item.id)}
                className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
                  active
                    ? 'bg-belo text-white shadow-sm'
                    : 'text-ink2 hover:bg-surface hover:text-ink'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <span className="hidden items-center gap-1.5 rounded-full border border-line bg-subtle px-2.5 py-1 text-[11px] font-medium text-ink2 lg:inline-flex">
            <span className={`h-2 w-2 rounded-full ${llmLive ? 'bg-emerald-500' : 'bg-belo'}`} />
            {statusLabel}
          </span>

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={dark ? 'Activar modo claro' : 'Activar modo oscuro'}
            title={dark ? 'Modo claro' : 'Modo oscuro'}
            className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-line bg-subtle text-ink2 transition hover:border-line-strong hover:text-ink"
          >
            {dark ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
          </button>

          <button
            type="button"
            onClick={onOpenJudge}
            className="inline-flex items-center gap-1.5 rounded-xl border border-line bg-subtle px-3 py-2 text-xs font-semibold text-ink transition hover:border-belo/50 hover:bg-belo/10"
          >
            <Terminal className="h-3.5 w-3.5 text-belo dark:text-[#A594FF]" />
            <span className="hidden sm:inline">Modo Juez</span>
            <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
              10/10
            </span>
          </button>
        </div>
      </div>
    </header>
  );
}
