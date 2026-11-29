import { useState } from 'react';
import { CheckCircle2, Sparkles, Users } from 'lucide-react';
import { api, makeIdemKey } from '../api';
import type { Pocket, SplitResponse } from '../types';
import { COUNTRY_META, formatMoney, initialsFromName } from '../utils/format';
import { CorridorCard } from './CorridorCard';
import { PocketCards } from './PocketCards';

interface Props {
  pockets: Pocket[];
  userTag: string;
  onRefresh: () => void;
}

const DEFAULT_GROUP = [
  { name: 'Santi (Brasil)', belotag: '$santi.latam', country: 'BR', currency: 'BRL' },
  { name: 'Laura (Colombia)', belotag: '$laura.bogota', country: 'CO', currency: 'COP' },
  { name: 'Mateo (Argentina)', belotag: '$mateo.ba', country: 'AR', currency: 'ARS' },
  { name: 'Valeria (México)', belotag: '$vale.cdmx', country: 'MX', currency: 'MXN' },
  { name: 'Alex (EE. UU.)', belotag: '$alex.miami', country: 'US', currency: 'USD' },
];

export function MesaTab({ pockets, userTag, onRefresh }: Props) {
  const [title, setTitle] = useState('Cena Equipo LATAM · Floripa');
  const [totalAmount, setTotalAmount] = useState('575.00');
  const [billCurrency, setBillCurrency] = useState('BRL');
  const [retainPct, setRetainPct] = useState(25);
  const [result, setResult] = useState<SplitResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const runSplit = async () => {
    setBusy(true);
    setMsg('');
    setErrorMsg('');
    try {
      const res = await api.createSplit(
        {
          title, total_amount: totalAmount, bill_currency: billCurrency,
          participants: DEFAULT_GROUP.map((p) => ({ ...p, weight: '1' })),
          auto_retain_pct: String(retainPct),
          pocket_name: 'Viaje LATAM · USDT 10% APY',
          idempotency_key: makeIdemKey('mesa'),
        },
        userTag
      );
      setResult(res);
      const moved = res.actual_transferred_usdt ?? res.split.anti_pasamanos.retained_usdt;
      const calc = res.split.anti_pasamanos.retained_usdt;
      setMsg(
        moved === calc
          ? `Split exacto al centavo y $${moved} USDT guardados al 10% APY.`
          : `Split exacto. Movidos $${moved} USDT disponibles de $${calc} calculados.`
      );
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Error al calcular split');
    } finally {
      setBusy(false);
    }
  };

  const movePocket = async (pocketId: string, dir: 'deposit' | 'withdraw') => {
    setBusy(true);
    setMsg('');
    setErrorMsg('');
    try {
      await api.transferPocket(pocketId, '50.00', dir, userTag);
      setMsg(dir === 'deposit' ? '+$50.00 USDT transferidos a bolsillo 10% APY.' : '-$50.00 USDT devueltos a billetera principal.');
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'No se pudo mover saldo');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="space-y-5">
      <div className="grid gap-5 lg:grid-cols-12 lg:items-start">
        <form
          onSubmit={(e) => { e.preventDefault(); void runSplit(); }}
          className="fintech-card space-y-4 p-5 sm:p-6 lg:col-span-7"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="font-display text-base font-extrabold text-ink">Belo Mesa · Split Multimoneda 0% Fee</h2>
              <p className="text-xs text-muted">Divide cuentas entre 5 países con redondeo exacto Decimal ($0.00 error).</p>
            </div>
            <Users className="h-5 w-5 shrink-0 text-belo" />
          </div>

          <div className="grid gap-3 sm:grid-cols-12">
            <div className="sm:col-span-6">
              <label className="mb-1 block text-xs font-semibold text-ink2">Concepto compartido</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} className="fintech-input" />
            </div>
            <div className="sm:col-span-4">
              <label className="mb-1 block text-xs font-semibold text-ink2">Total ticket</label>
              <input inputMode="decimal" value={totalAmount} onChange={(e) => setTotalAmount(e.target.value)} className="fintech-input font-mono font-bold tabular-nums" />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-ink2">Moneda</label>
              <select value={billCurrency} onChange={(e) => setBillCurrency(e.target.value)} className="fintech-input px-2 font-mono font-bold">
                {['BRL', 'USD', 'COP', 'ARS', 'MXN', 'PEN'].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div>
            <p className="mb-2 text-xs font-semibold text-ink2">Participantes conectados (Twin Finance 0% · Cash App)</p>
            <div className="flex flex-wrap gap-1.5">
              {DEFAULT_GROUP.map((p) => (
                <span key={p.belotag} className="inline-flex items-center gap-1.5 rounded-full border border-line bg-subtle py-1 pl-1 pr-2.5 text-xs">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-belo/15 font-mono text-[10px] font-bold text-belo dark:text-[#B4A5FF]">
                    {initialsFromName(p.name)}
                  </span>
                  <span className="font-medium text-ink">{p.belotag}</span>
                  <span className={`rounded px-1 py-0.5 font-mono text-[10px] font-bold ${COUNTRY_META[p.country]?.tone ?? ''}`}>{p.currency}</span>
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-belo/25 bg-belo/[0.05] p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="inline-flex items-center gap-1.5 font-bold text-belo dark:text-[#B4A5FF]">
                <Sparkles className="h-3.5 w-3.5" /> Regla Anti-Pasamanos (Bolsillo USDT 10% APY)
              </span>
              <span className="rounded-md bg-belo px-2 py-0.5 font-mono text-[11px] font-bold text-white">{retainPct}%</span>
            </div>
            <input type="range" min={0} max={50} step={5} value={retainPct} onChange={(e) => setRetainPct(Number(e.target.value))} className="mt-2.5 w-full accent-belo" />
            <p className="mt-1 text-[11px] text-muted">Retiene automáticamente el porcentaje elegido rindiendo 10% anual en USDT.</p>
          </div>

          <button type="submit" disabled={busy} className="w-full rounded-xl bg-belo py-3.5 text-sm font-bold text-white shadow-md shadow-belo/25 transition hover:bg-belo-hover disabled:opacity-50">
            {busy ? 'Calculando liquidación...' : 'Dividir cuenta en 0% comisión'}
          </button>
        </form>

        <div className="fintech-card p-5 sm:p-6 lg:col-span-5">
          {result ? (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-display text-sm font-extrabold text-ink">Liquidación por integrante</h3>
                <span className="rounded-full bg-emerald-500/12 px-2.5 py-0.5 font-mono text-[11px] font-bold text-emerald-700 dark:text-emerald-300">
                  Error: ${result.split.rounding_error_usd} · Ahorro +${formatMoney(result.split.traditional_fee_saved_usd)}
                </span>
              </div>
              <div className="space-y-2">
                {result.split.shares.map((s) => (
                  <div key={s.belotag} className="flex items-center justify-between gap-2 rounded-xl border border-line bg-subtle px-3 py-2.5 text-xs">
                    <div className="min-w-0">
                      <p className="truncate font-bold text-ink">{s.name} <span className="font-mono font-normal text-muted">{s.belotag}</span></p>
                      <p className="truncate text-[11px] text-muted">{s.rail}</p>
                    </div>
                    <div className="shrink-0 text-right font-mono tabular-nums">
                      <p className="font-bold text-ink">{s.currency} {formatMoney(s.share_local)}</p>
                      <p className="text-[11px] text-muted">${formatMoney(s.share_usd)} USD</p>
                    </div>
                  </div>
                ))}
              </div>
              <p className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs font-medium text-emerald-900 dark:text-emerald-200">
                {result.split.anti_pasamanos.strategy_note_es}
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              <h3 className="font-display text-base font-extrabold text-ink">Liquidación sin pérdida cambiaria</h3>
              <p className="text-xs leading-relaxed text-muted">
                Cada integrante recibe el cobro en su moneda local vía <strong>$belotag</strong> o <strong>Cash App</strong> usando aritmética <em>Largest Remainder</em> al centavo exacto.
              </p>
              <div className="rounded-xl border border-line bg-subtle p-3.5 text-xs text-ink2 space-y-1.5">
                <p className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> 0% comisión entre 5 monedas regionales.</p>
                <p className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-500" /> Ahorro inmediato frente al 5.64%–6.80% bancario.</p>
              </div>
              <button type="button" onClick={() => void runSplit()} className="w-full rounded-xl border border-belo/40 bg-belo/10 py-2.5 text-xs font-bold text-belo transition hover:bg-belo hover:text-white dark:text-[#B4A5FF]">
                Simular split de {billCurrency} {totalAmount}
              </button>
            </div>
          )}
        </div>
      </div>

      <CorridorCard />
      <PocketCards pockets={pockets} busy={busy} msg={msg} errorMsg={errorMsg} onMove={movePocket} />
    </section>
  );
}
