import { useState } from 'react';
import { Globe2, Search, ShieldAlert } from 'lucide-react';
import type { LedgerTx, SyntheticTx } from '../types';
import { COUNTRY_META, formatMoney } from '../utils/format';

interface Props {
  ledgerTxs: LedgerTx[];
  syntheticTxs: SyntheticTx[];
}

const COUNTRIES = ['TODOS', 'BR', 'CO', 'AR', 'US', 'MX', 'PE', 'VE'];

export function ActivityTab({ ledgerTxs, syntheticTxs }: Props) {
  const [country, setCountry] = useState('TODOS');
  const [query, setQuery] = useState('');

  const q = query.trim().toLowerCase();
  const filtered = syntheticTxs.filter((t) => {
    if (country !== 'TODOS' && t.country !== country) return false;
    if (!q) return true;
    return (
      t.counterparty.toLowerCase().includes(q) ||
      t.rail.toLowerCase().includes(q) ||
      t.note.toLowerCase().includes(q) ||
      t.currency.toLowerCase().includes(q)
    );
  });

  return (
    <section className="space-y-5">
      {ledgerTxs.length > 0 && (
        <div className="fintech-card p-5 sm:p-6">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-display text-base font-extrabold text-ink">
              Operaciones firmadas en esta sesión ({ledgerTxs.length})
            </h2>
            <span className="rounded-full bg-belo/10 px-2.5 py-0.5 font-mono text-[11px] font-bold text-belo dark:text-[#B4A5FF]">
              SQLite WAL Live
            </span>
          </div>
          <div className="mt-3 divide-y divide-line rounded-2xl border border-line bg-subtle">
            {ledgerTxs.map((t) => (
              <div
                key={t.tx_id}
                className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-xs"
              >
                <div>
                  <p className="font-bold text-ink">{t.recipient}</p>
                  <p className="text-[11px] text-muted">
                    {t.kind.replace('_', ' ')} · Riesgo {t.friction}
                  </p>
                </div>
                <div className="flex items-center gap-2.5">
                  <span className="font-mono font-bold text-ink tabular-nums">
                    {t.currency} {formatMoney(t.amount_local)}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold ${
                      t.state === 'confirmada'
                        ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                        : t.state === 'desconocida'
                        ? 'bg-amber-500/15 text-amber-800 dark:text-amber-300'
                        : 'bg-belo/15 text-belo dark:text-[#B4A5FF]'
                    }`}
                  >
                    {t.state}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="fintech-card p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="font-display text-base font-extrabold text-ink">
              Libro multimoneda regional ({filtered.length} de {syntheticTxs.length})
            </h2>
            <p className="text-xs text-muted">
              Trazabilidad en 7 países, incluyendo la preautorización hotelera #B protegida contra doble cobro.
            </p>
          </div>
          <Globe2 className="h-5 w-5 shrink-0 text-belo" />
        </div>

        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {COUNTRIES.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCountry(c)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  country === c
                    ? 'bg-belo text-white shadow-sm'
                    : 'border border-line bg-subtle text-ink2 hover:text-ink'
                }`}
              >
                {c}
              </button>
            ))}
          </div>

          <div className="relative sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar comercio o riel..."
              className="fintech-input pl-9 py-1.5 text-xs"
            />
          </div>
        </div>

        <div className="mt-4 space-y-2">
          {filtered.map((t) => {
            const isPreauth = t.status === 'preauth_released';
            return (
              <div
                key={t.id}
                className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-xs transition ${
                  isPreauth
                    ? 'border-amber-500/45 bg-amber-500/[0.08]'
                    : 'border-line bg-subtle hover:bg-surface'
                }`}
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-mono text-xs font-extrabold ${
                      COUNTRY_META[t.country]?.tone ?? 'bg-belo/10 text-belo'
                    }`}
                  >
                    {t.country}
                  </span>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-ink">{t.counterparty}</span>
                      {t.tag && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-500 px-2 py-0.5 font-mono text-[10px] font-extrabold text-slate-950">
                          <ShieldAlert className="h-3 w-3" /> Preautorización {t.tag} liberada
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 truncate text-[11px] text-muted">
                      {t.date} · {t.rail} · {t.note}
                    </p>
                  </div>
                </div>

                <div className="shrink-0 text-right font-mono tabular-nums">
                  <p className="font-bold text-ink">
                    {t.currency} {formatMoney(t.amount_local)}
                  </p>
                  <p className="text-[11px] text-muted">${formatMoney(t.amount_usd)} USD</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
