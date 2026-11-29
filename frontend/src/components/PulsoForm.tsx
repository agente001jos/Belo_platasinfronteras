import { useEffect, useState } from 'react';
import { ChevronDown, PhoneCall, Shield, Wallet } from 'lucide-react';

export interface PulsoFormState {
  qrPayload: string;
  recipientLabel: string;
  recipientKey: string;
  amount: string;
  currency: string;
  sourcePocket: 'wallet_main' | 'usdt_yield_10';
  activeCall: boolean;
  chatContext: string;
  merchantRef: string;
}

interface Props {
  form: PulsoFormState;
  busy: boolean;
  onChange: (patch: Partial<PulsoFormState>) => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function PulsoForm({ form, busy, onChange, onSubmit }: Props) {
  const hasTechnicalData = Boolean(form.qrPayload.trim() || form.chatContext.trim());
  const [showTech, setShowTech] = useState(hasTechnicalData);

  useEffect(() => {
    if (hasTechnicalData) setShowTech(true);
  }, [hasTechnicalData]);

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="rounded-2xl border border-line bg-subtle p-4 transition focus-within:border-belo focus-within:bg-surface">
        <div className="flex items-center justify-between text-xs font-medium text-muted">
          <span>Monto declarado del pago</span>
          <span>liquidación instantánea</span>
        </div>
        <div className="mt-2 flex items-center justify-between gap-3">
          <input
            inputMode="decimal"
            aria-label="Monto declarado"
            value={form.amount}
            onChange={(e) => onChange({ amount: e.target.value })}
            placeholder="0.00"
            className="w-full bg-transparent font-display text-3xl font-extrabold tracking-tight text-ink tabular-nums focus:outline-none"
          />
          <select
            aria-label="Moneda"
            value={form.currency}
            onChange={(e) => onChange({ currency: e.target.value })}
            className="rounded-xl border border-line bg-surface px-3 py-2 font-mono text-sm font-bold text-ink shadow-sm focus:border-belo focus:outline-none"
          >
            {['BRL', 'USD', 'USDT', 'COP', 'ARS', 'MXN', 'PEN', 'CLP'].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-ink2">Comercio o destinatario</label>
          <input
            value={form.recipientLabel}
            onChange={(e) => onChange({ recipientLabel: e.target.value })}
            placeholder="Ej: Café Cultura Floripa"
            className="fintech-input"
          />
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-ink2">Llave Pix / CPF / $belotag</label>
          <input
            value={form.recipientKey}
            onChange={(e) => onChange({ recipientKey: e.target.value })}
            placeholder="Ej: $laura.bogota o CNPJ"
            className="fintech-input font-mono"
          />
        </div>
      </div>

      <div>
        <span className="mb-1.5 block text-xs font-semibold text-ink2">Origen de fondos</span>
        <div className="grid grid-cols-2 gap-2 rounded-xl border border-line bg-subtle p-1">
          {[
            { id: 'wallet_main', label: 'Billetera Principal', sub: 'Liquidez diaria' },
            { id: 'usdt_yield_10', label: 'Ahorro USDT 10%', sub: 'Bolsillo protegido' },
          ].map((opt) => {
            const selected = form.sourcePocket === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => onChange({ sourcePocket: opt.id as 'wallet_main' | 'usdt_yield_10' })}
                className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-left transition ${
                  selected
                    ? 'border border-belo/30 bg-surface text-ink shadow-sm'
                    : 'text-muted hover:text-ink2'
                }`}
              >
                <Wallet className={`h-4 w-4 shrink-0 ${selected ? 'text-belo' : 'text-muted'}`} />
                <div className="min-w-0">
                  <p className="truncate text-xs font-bold">{opt.label}</p>
                  <p className="truncate text-[10px] text-muted">{opt.sub}</p>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <button
        type="button"
        role="switch"
        aria-checked={form.activeCall}
        onClick={() => onChange({ activeCall: !form.activeCall })}
        className={`flex w-full items-center justify-between gap-3 rounded-xl border px-3.5 py-3 text-left transition ${
          form.activeCall
            ? 'border-rose-500/45 bg-rose-500/10'
            : 'border-line bg-subtle hover:border-line-strong'
        }`}
      >
        <span className="flex items-center gap-2.5">
          <PhoneCall className={`h-4 w-4 shrink-0 ${form.activeCall ? 'text-rose-600 dark:text-rose-400' : 'text-muted'}`} />
          <span>
            <span className="block text-xs font-semibold text-ink">Llamada desconocida en curso</span>
            <span className="block text-[11px] text-muted">Señal anti-coerción local (sin grabar audio · LGPD)</span>
          </span>
        </span>
        <span
          className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition ${
            form.activeCall ? 'bg-rose-600' : 'bg-slate-300 dark:bg-slate-700'
          }`}
        >
          <span
            className={`inline-block h-4 w-4 rounded-full bg-white shadow transition-transform ${
              form.activeCall ? 'translate-x-6' : 'translate-x-1'
            }`}
          />
        </span>
      </button>

      <div className="rounded-xl border border-line bg-subtle/60">
        <button
          type="button"
          onClick={() => setShowTech((v) => !v)}
          className="flex w-full items-center justify-between px-3.5 py-2.5 text-xs font-semibold text-ink2 hover:text-ink"
        >
          <span>Datos avanzados del cobro (Payload QR EMVCo y contexto de mensaje)</span>
          <ChevronDown className={`h-4 w-4 transition-transform ${showTech ? 'rotate-180' : ''}`} />
        </button>
        {showTech && (
          <div className="space-y-3 border-t border-line px-3.5 py-3">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-muted">Payload QR Pix (CRC16-CCITT)</label>
              <input
                value={form.qrPayload}
                onChange={(e) => onChange({ qrPayload: e.target.value })}
                placeholder="00020126...6304XXXX"
                className="fintech-input font-mono text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-muted">Mensaje de WhatsApp o nota adjunta</label>
              <textarea
                rows={2}
                value={form.chatContext}
                onChange={(e) => onChange({ chatContext: e.target.value })}
                placeholder="Pega aquí un mensaje sospechoso o referencia de cobro..."
                className="fintech-input text-xs"
              />
            </div>
          </div>
        )}
      </div>

      <button
        type="submit"
        disabled={busy}
        className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-belo px-5 py-3.5 text-sm font-bold text-white shadow-md shadow-belo/25 transition hover:bg-belo-hover disabled:opacity-50"
      >
        <Shield className="h-4 w-4" />
        {busy ? 'Analizando seguridad del pago...' : 'Verificar seguridad antes de firmar'}
      </button>
    </form>
  );
}
