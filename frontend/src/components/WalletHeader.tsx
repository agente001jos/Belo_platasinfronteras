import { useState } from 'react';
import { ArrowLeftRight, Eye, EyeOff, MapPin, ShieldCheck, TrendingUp } from 'lucide-react';
import type { OverviewData } from '../types';
import { formatMoney } from '../utils/format';
import type { AppTab } from './TopNav';

interface Props {
  overview: OverviewData | null;
  onSelectTab: (tab: AppTab) => void;
}

export function WalletHeader({ overview, onSelectTab }: Props) {
  const [hidden, setHidden] = useState(false);

  const totalRaw = Number(overview?.total_balance_usdt ?? 0);
  const yieldRaw = Number(overview?.yielding_balance_usdt ?? 0);
  const productiveRatio = totalRaw > 0 ? Math.min(100, Math.round((yieldRaw / totalRaw) * 100)) : 58;

  return (
    <section className="grid gap-4 lg:grid-cols-12">
      <div className="belo-hero-surface relative overflow-hidden rounded-3xl border border-white/10 p-5 text-white shadow-elevated sm:p-6 lg:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-white/10 px-2.5 py-1 font-mono text-xs font-semibold text-white/95 ring-1 ring-white/15">
              {overview?.user_tag ?? '$santi.latam'}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full bg-white/[0.07] px-2.5 py-1 text-[11px] font-medium text-slate-300">
              <MapPin className="h-3 w-3 text-emerald-400" />
              {overview?.profile.current_city ?? 'Florianópolis, BR'}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setHidden((v) => !v)}
            aria-label={hidden ? 'Mostrar saldos' : 'Ocultar saldos'}
            className="inline-flex items-center gap-1.5 rounded-lg bg-white/[0.08] px-2.5 py-1 text-[11px] font-medium text-slate-300 transition hover:bg-white/15 hover:text-white"
          >
            {hidden ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
            {hidden ? 'Mostrar' : 'Privacidad'}
          </button>
        </div>

        <div className="mt-5">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            Patrimonio global disponible
          </p>
          <div className="mt-1 flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-extrabold tracking-tight tabular-nums sm:text-4xl">
              {hidden ? '$••••••' : `$${formatMoney(overview?.total_balance_usdt ?? '4543.11')}`}
            </span>
            <span className="rounded-md bg-emerald-500/20 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-300">
              USDT
            </span>
          </div>
          <p className="mt-1.5 text-xs text-slate-300">
            Liquidez inmediata en 7 países LATAM · <span className="font-semibold text-emerald-300">0% comisión interna</span>
          </p>
        </div>

        <div className="mt-5 grid grid-cols-3 gap-2 pt-1">
          <button
            type="button"
            onClick={() => onSelectTab('pulso')}
            className="flex flex-col justify-between gap-1 rounded-2xl border border-white/12 bg-white/[0.07] p-2.5 sm:p-3 text-left transition hover:border-white/25 hover:bg-white/[0.13]"
          >
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <div>
              <span className="block text-xs font-bold text-white">Proteger</span>
              <span className="block text-[11px] text-slate-300">&lt;30 ms</span>
            </div>
          </button>
          <button
            type="button"
            onClick={() => onSelectTab('mesa')}
            className="flex flex-col justify-between gap-1 rounded-2xl border border-white/12 bg-white/[0.07] p-2.5 sm:p-3 text-left transition hover:border-white/25 hover:bg-white/[0.13]"
          >
            <ArrowLeftRight className="h-4 w-4 text-[#A594FF]" />
            <div>
              <span className="block text-xs font-bold text-white">Mover 0%</span>
              <span className="block text-[11px] text-slate-300">En &lt;10 s</span>
            </div>
          </button>
          <button
            type="button"
            onClick={() => onSelectTab('mesa')}
            className="flex flex-col justify-between gap-1 rounded-2xl border border-white/12 bg-white/[0.07] p-2.5 sm:p-3 text-left transition hover:border-white/25 hover:bg-white/[0.13]"
          >
            <TrendingUp className="h-4 w-4 text-cyan-300" />
            <div>
              <span className="block text-xs font-bold text-white">Guardar</span>
              <span className="block text-[11px] text-slate-300">10% APY</span>
            </div>
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:col-span-5 lg:grid-cols-1">
        <div className="fintech-card flex flex-col justify-between p-5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="text-xs font-semibold text-muted">Bolsillos productivos activos</p>
              <p className="mt-1 font-display text-2xl font-extrabold tracking-tight text-ink tabular-nums">
                {hidden ? '$••••••' : `$${formatMoney(overview?.yielding_balance_usdt ?? '2650.00')}`}{' '}
                <span className="text-xs font-semibold text-muted">USDT</span>
              </p>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/12 px-2.5 py-1 text-xs font-bold text-emerald-700 dark:text-emerald-300">
              <TrendingUp className="h-3.5 w-3.5" /> 10% APY
            </span>
          </div>
          <div className="mt-3">
            <div className="flex items-center justify-between text-[11px] text-muted">
              <span>Ratio anti-pasamanos ({productiveRatio}% rindiendo)</span>
              <span className="font-mono font-semibold text-emerald-700 dark:text-emerald-300">
                {hidden ? '+$••••' : `+$${formatMoney(overview?.projected_annual_yield_usdt ?? '265.00')}/año`}
              </span>
            </div>
            <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-inset">
              <div
                className="h-full rounded-full bg-gradient-to-r from-belo to-emerald-500 transition-all duration-500"
                style={{ width: `${productiveRatio}%` }}
              />
            </div>
          </div>
        </div>

        <div className="fintech-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs font-semibold text-muted">Cobertura pre-firma activa</p>
            <span className="rounded-md border border-belo/25 bg-belo/10 px-2 py-0.5 text-[11px] font-semibold text-belo dark:text-[#B4A5FF]">
              100% LGPD
            </span>
          </div>
          <p className="mt-1.5 text-sm font-bold text-ink">
            Pix EMVCo CRC16 · QR · $belotag · Cash App
          </p>
          <div className="mt-2 flex items-center justify-between border-t border-line pt-2.5 text-xs text-muted">
            <span>Co-firmante de bóveda (15 min)</span>
            <span className="font-mono font-semibold text-ink">
              {overview?.profile.trusted_cosigner.belotag ?? '$laura.bogota'}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
