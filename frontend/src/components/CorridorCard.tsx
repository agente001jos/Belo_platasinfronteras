import { useEffect, useState } from 'react';
import { ArrowRight, Clock, TrendingUp, Zap } from 'lucide-react';
import { api, type CorridorQuote, type CorridorSpec } from '../api';
import { formatMoney } from '../utils/format';

export function CorridorCard() {
  const [corridors, setCorridors] = useState<CorridorSpec[]>([]);
  const [selectedId, setSelectedId] = useState('US_CO_CASHAPP');
  const [amountUsd, setAmountUsd] = useState('200.00');
  const [saveInApy, setSaveInApy] = useState(true);
  const [quote, setQuote] = useState<CorridorQuote | null>(null);
  const [err, setErr] = useState('');

  useEffect(() => {
    api.corridors().then((r) => setCorridors(r.corridors)).catch(() => {});
  }, []);

  useEffect(() => {
    const clean = amountUsd.trim();
    const n = Number(clean);
    if (!clean || !Number.isFinite(n) || n <= 0) {
      setErr(clean ? 'Ingresa un monto válido mayor a 0 USD.' : '');
      return;
    }
    if (n > 1000000) {
      setErr('El monto máximo por operación en el simulador es USD 1,000,000.');
      return;
    }
    let alive = true;
    setErr('');
    api
      .quoteCorridor(selectedId, clean, saveInApy)
      .then((q) => {
        if (alive) setQuote(q);
      })
      .catch((e) => {
        if (alive) setErr(e instanceof Error ? e.message : 'Monto inválido');
      });
    return () => {
      alive = false;
    };
  }, [selectedId, amountUsd, saveInApy]);

  return (
    <div className="fintech-card p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-base font-extrabold text-ink">
            Comparador de corredores 1-a-1 en tiempo real
          </h2>
          <p className="text-xs text-muted">
            Contrasta rieles instantáneos de belo (0% fee) frente al costo promedio del Banco Mundial (RPW).
          </p>
        </div>
        <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-bold text-emerald-700 dark:text-emerald-300">
          Benchmark Banco Mundial
        </span>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {corridors.map((c) => {
          const active = selectedId === c.corridor_id;
          return (
            <button
              key={c.corridor_id}
              type="button"
              onClick={() => setSelectedId(c.corridor_id)}
              className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                active
                  ? 'border-belo bg-belo text-white shadow-sm'
                  : 'border-line bg-subtle text-ink2 hover:border-line-strong hover:text-ink'
              }`}
            >
              {c.label}
            </button>
          );
        })}
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-12">
        <div className="rounded-2xl border border-line bg-subtle px-4 py-3 sm:col-span-7">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-muted">
            Monto a enviar (USD)
          </label>
          <div className="mt-1 flex items-center justify-between gap-2">
            <input
              inputMode="decimal"
              aria-label="Monto a enviar (USD)"
              value={amountUsd}
              onChange={(e) => setAmountUsd(e.target.value)}
              className="w-full bg-transparent font-display text-2xl font-extrabold text-ink tabular-nums focus:outline-none"
            />
            <span className="rounded-lg border border-line bg-surface px-2.5 py-1 font-mono text-xs font-bold text-ink">
              USD
            </span>
          </div>
        </div>

        <button
          type="button"
          role="switch"
          aria-checked={saveInApy}
          onClick={() => setSaveInApy((v) => !v)}
          className="flex items-center justify-between gap-3 rounded-2xl border border-line bg-subtle px-4 py-3 text-left transition hover:border-line-strong sm:col-span-5"
        >
          <div>
            <p className="text-xs font-bold text-ink">Rendir en USDT 10% APY</p>
            <p className="text-[11px] text-muted">Proyectar ahorro retenido</p>
          </div>
          <span
            className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition ${
              saveInApy ? 'bg-belo' : 'bg-slate-300 dark:bg-slate-700'
            }`}
          >
            <span
              className={`inline-block h-4 w-4 rounded-full bg-white shadow transition-transform ${
                saveInApy ? 'translate-x-6' : 'translate-x-1'
              }`}
            />
          </span>
        </button>
      </div>

      {err && <p className="mt-3 text-xs font-semibold text-rose-600 dark:text-rose-400">{err}</p>}

      {quote && (
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-2xl border-2 border-emerald-500/45 bg-emerald-500/[0.06] p-4">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="inline-flex items-center gap-1.5 font-bold text-emerald-800 dark:text-emerald-300">
                <Zap className="h-3.5 w-3.5" /> Con belo ({quote.belo_speed})
              </span>
              <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 font-mono text-[10px] font-extrabold text-white">
                0% FEE
              </span>
            </div>
            <p className="mt-2 font-display text-2xl font-extrabold tracking-tight text-ink tabular-nums">
              {quote.dst_currency} {formatMoney(quote.belo_local_amount)}
            </p>
            <p className="mt-0.5 text-xs font-medium text-ink2">{quote.belo_rail}</p>
            {saveInApy && (
              <p className="mt-2 inline-flex items-center gap-1 rounded-lg bg-belo/10 px-2.5 py-1 text-[11px] font-bold text-belo dark:text-[#B4A5FF]">
                <TrendingUp className="h-3.5 w-3.5" /> +${formatMoney(quote.annual_yield_if_saved_usdt)} USDT/año al 10% APY
              </p>
            )}
          </div>

          <div className="rounded-2xl border border-line bg-subtle p-4">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-muted">Banco / Remesadora tradicional</span>
              <span className="inline-flex items-center gap-1 text-[11px] font-medium text-amber-700 dark:text-amber-300">
                <Clock className="h-3.5 w-3.5" /> {quote.traditional_speed}
              </span>
            </div>
            <p className="mt-2 font-display text-2xl font-bold tracking-tight text-muted line-through decoration-rose-500/60 tabular-nums">
              {quote.dst_currency} {formatMoney(quote.traditional_local_amount)}
            </p>
            <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-rose-700 dark:text-rose-300">
              Pierdes ${formatMoney(quote.traditional_loss_usd)} USD ({quote.traditional_fee_label})
              <ArrowRight className="h-3 w-3" />
              <span className="text-emerald-700 dark:text-emerald-300">Ahorras +${formatMoney(quote.net_saved_usd)}</span>
            </p>
            <p className="mt-1 text-[11px] text-muted">{quote.source_note}</p>
          </div>
        </div>
      )}
    </div>
  );
}
