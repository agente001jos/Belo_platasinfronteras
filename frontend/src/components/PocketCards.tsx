import { ArrowDownLeft, ArrowUpRight, Landmark, Vault } from 'lucide-react';
import type { Pocket } from '../types';
import { formatMoney } from '../utils/format';

interface Props {
  pockets: Pocket[];
  busy: boolean;
  msg: string;
  errorMsg: string;
  onMove: (pocketId: string, dir: 'deposit' | 'withdraw') => void;
}

export function PocketCards({ pockets, busy, msg, errorMsg, onMove }: Props) {
  return (
    <div className="fintech-card p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="font-display text-base font-extrabold text-ink">
            Bóvedas y bolsillos productivos · 10% APY
          </h3>
          <p className="text-xs text-muted">
            Mueve excedentes sin comisión para neutralizar la inflación y el síndrome pasamanos.
          </p>
        </div>
        <Vault className="h-5 w-5 text-belo" />
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {pockets.map((p) => {
          const isMain = p.pocket_id === 'wallet_main';
          return (
            <div
              key={p.pocket_id}
              className={`flex flex-col justify-between rounded-2xl border p-4 ${
                isMain
                  ? 'border-line bg-subtle'
                  : 'border-belo/25 bg-belo/[0.04]'
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-surface border border-line text-belo">
                    <Landmark className="h-3.5 w-3.5" />
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-bold ${
                      isMain
                        ? 'border border-line bg-surface text-muted'
                        : 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                    }`}
                  >
                    {isMain ? 'Liquidez 24/7' : `${p.apy_pct}% APY`}
                  </span>
                </div>
                <p className="mt-3 text-xs font-semibold text-ink2">{p.name}</p>
                <p className="mt-0.5 font-display text-xl font-extrabold tracking-tight text-ink tabular-nums">
                  ${formatMoney(p.balance)}{' '}
                  <span className="text-xs font-semibold text-muted">USDT</span>
                </p>
              </div>

              {!isMain && (
                <div className="mt-4 grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => onMove(p.pocket_id, 'deposit')}
                    className="inline-flex items-center justify-center gap-1 rounded-xl bg-belo px-2.5 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-belo-hover disabled:opacity-50"
                  >
                    <ArrowDownLeft className="h-3.5 w-3.5" /> +$50
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => onMove(p.pocket_id, 'withdraw')}
                    className="inline-flex items-center justify-center gap-1 rounded-xl border border-line-strong bg-surface px-2.5 py-2 text-xs font-semibold text-ink transition hover:bg-subtle disabled:opacity-50"
                  >
                    <ArrowUpRight className="h-3.5 w-3.5" /> -$50
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {msg && (
        <p className="mt-3 rounded-xl bg-emerald-500/10 px-3.5 py-2 text-xs font-semibold text-emerald-800 dark:text-emerald-200">
          {msg}
        </p>
      )}
      {errorMsg && (
        <p className="mt-3 rounded-xl bg-rose-500/10 px-3.5 py-2 text-xs font-semibold text-rose-700 dark:text-rose-300">
          {errorMsg}
        </p>
      )}
    </div>
  );
}
