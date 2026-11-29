import { useState } from 'react';
import { CheckCircle2, Clock, Lock, RefreshCw, WifiOff } from 'lucide-react';
import type { Veredicto } from '../types';

interface Props {
  veredicto: Veredicto;
  busy: boolean;
  backoffSchedule: number[];
  onApprove: (opts: { mirrorConfirmed: boolean; cosignCode: string; simulateTimeout: boolean }) => void;
  onReconcile: (outcome: 'confirmed' | 'not_found') => void;
}

export function PulsoActionControls({ veredicto, busy, backoffSchedule, onApprove, onReconcile }: Props) {
  const [mirrorOk, setMirrorOk] = useState(false);
  const [cosignCode, setCosignCode] = useState('');
  const isSettled = veredicto.tx_state === 'confirmada' || veredicto.tx_state === 'fallida';
  const isUnknown = veredicto.tx_state === 'desconocida';

  if (isSettled) {
    return (
      <div className="mt-4 flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-xs font-semibold text-emerald-800 dark:text-emerald-200">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
        Operación finalizada en estado «{veredicto.tx_state}» con registro inmutable.
      </div>
    );
  }

  if (isUnknown) {
    return (
      <div className="mt-4 space-y-3 rounded-2xl border border-amber-500/45 bg-amber-500/10 p-4 text-xs">
        <p className="font-semibold leading-relaxed text-amber-950 dark:text-amber-100">
          ¿Señal lenta en caja o playa? <strong>NO vuelvas a escanear el QR.</strong> Tu pago quedó en pausa segura (
          <span className="font-mono underline">desconocida</span>) con llave única para evitar doble cobro.
        </p>
        {backoffSchedule.length > 0 && (
          <p className="font-mono text-[11px] text-amber-800 dark:text-amber-200">
            Sondeo automático de red: {backoffSchedule.join('s → ')}s
          </p>
        )}
        <div className="grid gap-2 sm:grid-cols-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => onReconcile('confirmed')}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2.5 font-bold text-white shadow-sm hover:bg-emerald-500 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Confirmar llegada (1 débito)
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onReconcile('not_found')}
            className="rounded-xl border border-line-strong bg-surface px-3.5 py-2.5 font-semibold text-ink hover:bg-subtle disabled:opacity-50"
          >
            Cancelar sin débito
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="mt-4 space-y-3 border-t border-line pt-4">
      {veredicto.friction === 'AMBAR' && (
        <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-xs font-medium text-amber-950 dark:text-amber-100">
          <input
            type="checkbox"
            checked={mirrorOk}
            onChange={(e) => setMirrorOk(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded accent-amber-500"
          />
          <span>Verifiqué en pantalla del comercio que el titular real y el CPF/CNPJ coinciden exactamente.</span>
        </label>
      )}

      {veredicto.friction === 'ROJO' ? (
        <div className="space-y-2.5 rounded-2xl border border-rose-500/35 bg-rose-500/[0.08] p-3.5 text-xs">
          <div className="flex items-start gap-2 font-bold text-rose-800 dark:text-rose-200">
            <Clock className="mt-0.5 h-4 w-4 shrink-0" />
            <span>
              Bóveda de enfriamiento ({veredicto.cooling_minutes} min) · Co-firma: {veredicto.trusted_cosigner}
            </span>
          </div>
          <input
            value={cosignCode}
            onChange={(e) => setCosignCode(e.target.value)}
            placeholder="Código de co-firma (demo: 30X-SAFE)"
            className="fintech-input w-full font-mono text-xs"
          />
          <button
            type="button"
            disabled={busy}
            onClick={() => onApprove({ mirrorConfirmed: true, cosignCode, simulateTimeout: false })}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-rose-500 disabled:opacity-50"
          >
            <Lock className="h-3.5 w-3.5" /> Autorizar con co-firma
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          <button
            type="button"
            disabled={busy || (veredicto.friction === 'AMBAR' && !mirrorOk)}
            onClick={() => onApprove({ mirrorConfirmed: mirrorOk, cosignCode: '', simulateTimeout: false })}
            className="w-full rounded-xl bg-emerald-600 px-4 py-3 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-500 disabled:opacity-40"
          >
            {veredicto.friction === 'VERDE' ? 'Confirmar y firmar pago en 1 toque' : 'Confirmar identidad y pagar'}
          </button>
          <button
            type="button"
            disabled={busy || (veredicto.friction === 'AMBAR' && !mirrorOk)}
            onClick={() => onApprove({ mirrorConfirmed: mirrorOk, cosignCode: '', simulateTimeout: true })}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-line bg-subtle px-3.5 py-2 text-xs font-semibold text-ink2 transition hover:border-amber-500/50 hover:text-ink disabled:opacity-40"
          >
            <WifiOff className="h-3.5 w-3.5 text-amber-600 dark:text-amber-400" />
            Simular QR lento en caja Pix (estado desconocida)
          </button>
        </div>
      )}
    </div>
  );
}
