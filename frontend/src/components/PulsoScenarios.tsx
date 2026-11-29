import { CheckCircle2, Lock, ShieldCheck, WifiOff } from 'lucide-react';
import type { PulsoPreset } from '../types';

const BADGE_TONE = {
  VERDE: { dot: 'bg-emerald-500', tag: 'Habitual' },
  AMBAR: { dot: 'bg-amber-500', tag: 'Verificar titular' },
  ROJO: { dot: 'bg-rose-500', tag: 'Alto riesgo' },
};

export function PulsoScenarioBar({
  presets,
  selectedId,
  onSelect,
}: {
  presets: PulsoPreset[];
  selectedId: string;
  onSelect: (p: PulsoPreset) => void;
}) {
  return (
    <div className="fintech-card p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-sm font-bold text-ink">Escenarios reales verificables en 1 clic</h2>
          <p className="text-xs text-muted">
            Selecciona un caso real de pagos en LATAM para inspeccionar el veredicto instantáneo.
          </p>
        </div>
        <span className="rounded-full border border-line bg-subtle px-2.5 py-1 font-mono text-[11px] font-medium text-muted">
          {presets.length || 6} escenarios reales
        </span>
      </div>
      <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
        {presets.map((p) => {
          const active = selectedId === p.id;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => onSelect(p)}
              className={`flex flex-col justify-between rounded-xl border p-3 text-left transition ${
                active
                  ? 'border-belo bg-belo/[0.07] ring-1 ring-belo'
                  : 'border-line bg-subtle hover:border-line-strong hover:bg-surface'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-muted">
                  <span className={`h-2 w-2 rounded-full ${BADGE_TONE[p.badge].dot}`} />
                  {BADGE_TONE[p.badge].tag}
                </span>
                <span className="font-mono text-[11px] font-bold text-ink tabular-nums">
                  {p.currency} {p.declared_amount}
                </span>
              </div>
              <p className="mt-1.5 line-clamp-2 text-xs font-semibold text-ink">{p.title}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function PulsoStandbyCard({
  currency,
  amount,
  busy,
  onEvaluate,
}: {
  currency: string;
  amount: string;
  busy: boolean;
  onEvaluate: () => void;
}) {
  return (
    <div className="fintech-card p-5 sm:p-6">
      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-belo/10 text-belo">
        <ShieldCheck className="h-5 w-5" />
      </div>
      <h3 className="mt-3 font-display text-base font-extrabold text-ink">Recibo de seguridad pre-firma</h3>
      <p className="mt-1 text-xs leading-relaxed text-muted">
        Antes de debitar fondos irremediables en Pix o transferencias instantáneas, belo audita tres capas en menos de 30 ms:
      </p>
      <ul className="mt-4 space-y-2.5 text-xs text-ink2">
        <li className="flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
          Checksum criptográfico EMVCo CRC16-CCITT y moneda real.
        </li>
        <li className="flex items-center gap-2">
          <Lock className="h-4 w-4 shrink-0 text-belo" />
          Bóveda de 15 min ante coerción, drenaje de ahorro o preautorización #B.
        </li>
        <li className="flex items-center gap-2">
          <WifiOff className="h-4 w-4 shrink-0 text-amber-500" />
          Estado seguro «desconocida» ante internet inestable en caja.
        </li>
      </ul>
      <button
        type="button"
        disabled={busy}
        onClick={onEvaluate}
        className="mt-5 w-full rounded-xl border border-belo/40 bg-belo/10 py-2.5 text-xs font-bold text-belo transition hover:bg-belo hover:text-white dark:text-[#B4A5FF]"
      >
        {busy ? 'Evaluando...' : `Evaluar ${currency} ${amount} ahora`}
      </button>
    </div>
  );
}
