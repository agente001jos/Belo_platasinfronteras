import { useCallback, useEffect, useState } from 'react';
import { Activity, AlertCircle, RefreshCw, ShieldCheck, Terminal, Users } from 'lucide-react';
import { api } from './api';
import { ActivityTab } from './components/ActivityTab';
import { JudgeDrawer } from './components/JudgeDrawer';
import { MesaTab } from './components/MesaTab';
import { PulsoTab } from './components/PulsoTab';
import { TopNav, type AppTab } from './components/TopNav';
import { WalletHeader } from './components/WalletHeader';
import type { OverviewData, PulsoPreset, Veredicto } from './types';

export default function App() {
  const [tab, setTab] = useState<AppTab>('pulso');
  const [dark, setDark] = useState<boolean>(() => {
    try {
      return localStorage.getItem('belo_theme') === 'dark';
    } catch {
      return false;
    }
  });
  const [userTag] = useState('$santi.latam');
  const [overview, setOverview] = useState<OverviewData | null>(null);
  const [presets, setPresets] = useState<PulsoPreset[]>([]);
  const [llmLive, setLlmLive] = useState(false);
  const [llmProvider, setLlmProvider] = useState('deterministic');
  const [lastVeredicto, setLastVeredicto] = useState<Veredicto | null>(null);
  const [judgeOpen, setJudgeOpen] = useState(false);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    try {
      localStorage.setItem('belo_theme', dark ? 'dark' : 'light');
    } catch {
      /* ignore storage errors */
    }
  }, [dark]);

  const loadData = useCallback(async () => {
    try {
      setLoadError('');
      const [ov, pr, hl] = await Promise.all([
        api.overview(userTag),
        api.presets(),
        api.health(),
      ]);
      setOverview(ov);
      setPresets(pr.presets);
      setLlmLive(Boolean(hl.llm_live_configured ?? hl.gemini_live_configured));
      setLlmProvider(hl.llm_provider ?? (hl.gemini_live_configured ? 'gemini' : 'deterministic'));
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'No pudimos conectar con el servidor.');
    }
  }, [userTag]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <TopNav
        tab={tab}
        onSelectTab={setTab}
        dark={dark}
        onToggleTheme={() => setDark((d) => !d)}
        llmLive={llmLive}
        llmProvider={llmProvider}
        onOpenJudge={() => setJudgeOpen(true)}
      />

      <div className="mx-auto max-w-6xl space-y-5 px-4 pb-24 pt-5 sm:px-6 md:pb-12">
        <WalletHeader overview={overview} onSelectTab={setTab} />

        {loadError && (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-800 dark:text-rose-200">
            <span className="inline-flex items-center gap-2 font-medium">
              <AlertCircle className="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" />
              {loadError}
            </span>
            <button
              type="button"
              onClick={loadData}
              className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3 py-1.5 font-semibold text-white hover:bg-rose-500"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Reintentar
            </button>
          </div>
        )}

        <main>
          {tab === 'pulso' && (
            <PulsoTab
              presets={presets}
              userTag={userTag}
              onVeredicto={(v) => setLastVeredicto(v)}
              onRefresh={loadData}
            />
          )}
          {tab === 'mesa' && (
            <MesaTab
              pockets={overview?.pockets ?? []}
              userTag={userTag}
              onRefresh={loadData}
            />
          )}
          {tab === 'actividad' && (
            <ActivityTab
              ledgerTxs={overview?.recent_ledger_txs ?? []}
              syntheticTxs={overview?.recent_synthetic_txs ?? []}
            />
          )}
        </main>

        <footer className="hidden items-center justify-between border-t border-line pt-5 text-xs text-muted md:flex">
          <span>belo · Pulso + Mesa — Plata sin fronteras para Latinoamérica</span>
          <span className="font-mono text-[11px]">EMVCo CRC16 · Decimal Exact · EPAM · EXOPHOS</span>
        </footer>
      </div>

      <nav
        aria-label="Navegación móvil"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-4 border-t border-line bg-surface/95 px-2 py-1.5 backdrop-blur-xl md:hidden"
      >
        {[
          { id: 'pulso' as const, label: 'Pulso', icon: ShieldCheck },
          { id: 'mesa' as const, label: 'Mesa', icon: Users },
          { id: 'actividad' as const, label: 'Actividad', icon: Activity },
        ].map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`flex flex-col items-center justify-center gap-0.5 rounded-xl py-1.5 text-[11px] font-semibold transition ${
                active ? 'text-belo dark:text-[#B4A5FF]' : 'text-muted'
              }`}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => setJudgeOpen(true)}
          className="flex flex-col items-center justify-center gap-0.5 rounded-xl py-1.5 text-[11px] font-semibold text-muted"
        >
          <Terminal className="h-4 w-4" />
          Juez
        </button>
      </nav>

      <JudgeDrawer
        open={judgeOpen}
        onClose={() => setJudgeOpen(false)}
        userTag={userTag}
        lastVeredicto={lastVeredicto}
      />
    </div>
  );
}
