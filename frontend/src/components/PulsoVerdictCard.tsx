import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import type { Veredicto } from '../types';
import { formatMoney } from '../utils/format';
import { PulsoActionControls } from './PulsoActionControls';

interface Props {
  veredicto: Veredicto;
  busy: boolean;
  statusMsg: string;
  errorMsg: string;
  backoffSchedule: number[];
  onApprove: (opts: { mirrorConfirmed: boolean; cosignCode: string; simulateTimeout: boolean }) => void;
  onReconcile: (outcome: 'confirmed' | 'not_found') => void;
}

const STYLE = {
  VERDE: {
    ring: 'border-emerald-500/40',
    headerBg: 'bg-emerald-500/12 border-emerald-500/25',
    badge: 'bg-emerald-600 text-white',
    label: 'VERDE · PAGO VERIFICADO',
    iconColor: 'text-emerald-600 dark:text-emerald-400',
    icon: CheckCircle2,
  },
  AMBAR: {
    ring: 'border-amber-500/45',
    headerBg: 'bg-amber-500/12 border-amber-500/25',
    badge: 'bg-amber-500 text-slate-950',
    label: 'ÁMBAR · CONFIRMAR TITULAR',
    iconColor: 'text-amber-600 dark:text-amber-400',
    icon: AlertTriangle,
  },
  ROJO: {
    ring: 'border-rose-500/50',
    headerBg: 'bg-rose-500/12 border-rose-500/25',
    badge: 'bg-rose-600 text-white',
    label: 'ROJO · BÓVEDA DE SEGURIDAD',
    iconColor: 'text-rose-600 dark:text-rose-400',
    icon: ShieldAlert,
  },
};

export function PulsoVerdictCard({
  veredicto,
  busy,
  statusMsg,
  errorMsg,
  backoffSchedule,
  onApprove,
  onReconcile,
}: Props) {
  const theme = STYLE[veredicto.friction];
  const Icon = theme.icon;

  return (
    <div className={`fintech-card overflow-hidden border-2 ${theme.ring}`}>
      <div className={`border-b p-4 sm:p-5 ${theme.headerBg}`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${theme.badge}`}>
            <Icon className="h-3.5 w-3.5" />
            {theme.label}
          </span>
          <div className="flex items-center gap-1.5 font-mono text-[11px]">
            <span className="rounded-md border border-line bg-surface px-2 py-0.5 font-semibold text-ink">
              {veredicto.tier1_ms} ms
            </span>
            <span className="rounded-md border border-line bg-surface px-2 py-0.5 text-ink2">
              {veredicto.tx_state}
            </span>
          </div>
        </div>
        <h3 className="mt-3 font-display text-base font-extrabold leading-snug text-ink">
          {veredicto.headline_es}
        </h3>
        <p className="mt-1 text-xs leading-relaxed text-ink2">{veredicto.explanation_es}</p>
      </div>

      <div className="p-4 sm:p-5">
        <div className="space-y-2 rounded-2xl border border-line bg-subtle p-3.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-muted">Equivalente estimado</span>
            <span className="font-mono text-sm font-bold text-ink tabular-nums">
              ${formatMoney(veredicto.amount_usd)} USD
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-muted">Comisión red belo</span>
            <span className="font-mono font-semibold text-emerald-700 dark:text-emerald-300">$0.00 USD</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-muted">Ahorro vs banca / tarjeta</span>
            <span className="font-mono font-semibold text-emerald-700 dark:text-emerald-300 tabular-nums">
              +${formatMoney(veredicto.traditional_fee_saved_usd)} USD
            </span>
          </div>
        </div>

        {veredicto.parsed_qr && (
          <div className="mt-3 space-y-2 rounded-2xl border border-line bg-subtle p-3.5 text-xs">
            <p className="text-[11px] font-bold uppercase tracking-wider text-muted">
              Inspección criptográfica QR EMVCo
            </p>
            <div className="flex items-start justify-between gap-3">
              <span className="text-muted">Titular decodificado</span>
              <span className="text-right font-semibold text-ink">
                {veredicto.parsed_qr.merchant_name || 'Formato inválido'}{' '}
                <span className="text-muted">({veredicto.parsed_qr.merchant_city || 'N/A'})</span>
              </span>
            </div>
            <div className="flex items-start justify-between gap-3">
              <span className="shrink-0 text-muted">Llave / CPF-CNPJ</span>
              <span className="break-all text-right font-mono font-medium text-ink">
                {veredicto.parsed_qr.pix_key || 'Sin llave'}
              </span>
            </div>
            <div className="flex items-start justify-between gap-3">
              <span className="shrink-0 text-muted">Checksum CRC16</span>
              <span
                className={`break-all text-right font-mono font-bold ${
                  veredicto.parsed_qr.crc_valid
                    ? 'text-emerald-700 dark:text-emerald-300'
                    : 'text-rose-700 dark:text-rose-300'
                }`}
              >
                {veredicto.parsed_qr.crc_valid
                  ? `VÁLIDO (${veredicto.parsed_qr.crc_found})`
                  : `ADULTERADO (${veredicto.parsed_qr.crc_found} ≠ ${veredicto.parsed_qr.crc_expected})`}
              </span>
            </div>
          </div>
        )}

        {veredicto.shadow && veredicto.shadow.alerts.length > 0 && (
          <div className="mt-3 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-900 dark:text-rose-200">
            <strong className="font-bold">Auditoría Shadow: </strong>
            {veredicto.shadow.audit_note_es}
          </div>
        )}

        <PulsoActionControls
          key={veredicto.tx_id}
          veredicto={veredicto}
          busy={busy}
          backoffSchedule={backoffSchedule}
          onApprove={onApprove}
          onReconcile={onReconcile}
        />

        {statusMsg && (
          <p className="mt-3 rounded-xl bg-emerald-500/10 px-3 py-2 text-xs font-semibold text-emerald-800 dark:text-emerald-200">
            {statusMsg}
          </p>
        )}
        {errorMsg && (
          <p className="mt-3 rounded-xl bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-700 dark:text-rose-300">
            {errorMsg}
          </p>
        )}
      </div>
    </div>
  );
}
