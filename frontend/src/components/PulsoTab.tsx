import { useRef, useState } from 'react';
import { QrCode } from 'lucide-react';
import { api, makeIdemKey } from '../api';
import type { PulsoPreset, Veredicto } from '../types';
import { PulsoForm, type PulsoFormState } from './PulsoForm';
import { PulsoScenarioBar, PulsoStandbyCard } from './PulsoScenarios';
import { PulsoVerdictCard } from './PulsoVerdictCard';

interface Props {
  presets: PulsoPreset[];
  userTag: string;
  onVeredicto: (v: Veredicto) => void;
  onRefresh: () => void;
}

export function PulsoTab({ presets, userTag, onVeredicto, onRefresh }: Props) {
  const [form, setForm] = useState<PulsoFormState>({
    qrPayload: '',
    recipientLabel: 'Café Cultura Floripa',
    recipientKey: '12345678000195',
    amount: '42.50',
    currency: 'BRL',
    sourcePocket: 'wallet_main',
    activeCall: false,
    chatContext: '',
    merchantRef: '',
  });
  const [selectedPresetId, setSelectedPresetId] = useState('');
  const [presetKey, setPresetKey] = useState('12345678000195');
  const [veredicto, setVeredicto] = useState<Veredicto | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [backoff, setBackoff] = useState<number[]>([]);
  const evalSeq = useRef(0);

  const runEvaluatePayload = async (payloadForm: PulsoFormState) => {
    const seq = ++evalSeq.current;
    setBusy(true);
    setErrorMsg('');
    setStatusMsg('');
    setBackoff([]);
    try {
      const res = await api.evaluatePulso(
        {
          qr_payload: payloadForm.qrPayload,
          recipient_label: payloadForm.recipientLabel,
          recipient_key: payloadForm.recipientKey,
          declared_amount: payloadForm.amount,
          currency: payloadForm.currency,
          source_pocket: payloadForm.sourcePocket,
          active_unknown_call: payloadForm.activeCall,
          chat_context: payloadForm.chatContext,
          merchant_ref: payloadForm.merchantRef,
          idempotency_key: makeIdemKey('pulso'),
        },
        userTag
      );
      if (seq !== evalSeq.current) return;
      setVeredicto(res);
      onVeredicto(res);
      onRefresh();
    } catch (err) {
      if (seq !== evalSeq.current) return;
      setErrorMsg(err instanceof Error ? err.message : 'Error al evaluar pago');
    } finally {
      if (seq === evalSeq.current) setBusy(false);
    }
  };

  const applyPreset = (p: PulsoPreset) => {
    const nextForm: PulsoFormState = {
      qrPayload: p.qr_payload, recipientLabel: p.recipient_label, recipientKey: p.recipient_key,
      amount: p.declared_amount, currency: p.currency, sourcePocket: p.source_pocket,
      activeCall: p.active_unknown_call, chatContext: p.chat_context, merchantRef: p.merchant_ref,
    };
    setSelectedPresetId(p.id);
    setForm(nextForm);
    setPresetKey(p.recipient_key);
    void runEvaluatePayload(nextForm);
  };

  const handleFormChange = (patch: Partial<PulsoFormState>) => {
    evalSeq.current += 1;
    setBusy(false);
    setSelectedPresetId('');
    setVeredicto(null);
    setStatusMsg('');
    setErrorMsg('');
    setBackoff([]);
    setForm((prev) => {
      const next = { ...prev, ...patch };
      if (patch.recipientLabel !== undefined || patch.qrPayload !== undefined || patch.recipientKey !== undefined) {
        next.merchantRef = '';
      }
      const touchedTarget = patch.recipientLabel !== undefined || patch.qrPayload !== undefined;
      if (touchedTarget && patch.recipientKey === undefined && prev.recipientKey === presetKey) {
        next.recipientKey = '';
      }
      return next;
    });
  };

  const handleApprove = async (opts: { mirrorConfirmed: boolean; cosignCode: string; simulateTimeout: boolean }) => {
    if (!veredicto) return;
    setBusy(true);
    setErrorMsg('');
    setStatusMsg('');
    try {
      const res = await api.approveTx(
        {
          tx_id: veredicto.tx_id, idempotency_key: veredicto.idempotency_key,
          confirmed_identity_mirror: opts.mirrorConfirmed, trusted_cosign_code: opts.cosignCode,
          simulate_network_timeout: opts.simulateTimeout,
        },
        userTag
      );
      setVeredicto({ ...veredicto, tx_state: res.tx.state });
      setBackoff(res.backoff_schedule_s || []);
      setStatusMsg(res.message_es);
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Operación bloqueada');
    } finally {
      setBusy(false);
    }
  };

  const handleReconcile = async (outcome: 'confirmed' | 'not_found') => {
    if (!veredicto) return;
    setBusy(true);
    setErrorMsg('');
    try {
      const res = await api.reconcileTx(veredicto.tx_id, outcome, userTag);
      setVeredicto({ ...veredicto, tx_state: res.tx.state });
      setStatusMsg(res.message_es);
      onRefresh();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Error en conciliación');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="space-y-4">
      <PulsoScenarioBar presets={presets} selectedId={selectedPresetId} onSelect={applyPreset} />
      <div className="grid gap-5 lg:grid-cols-12 lg:items-start">
        <div className="fintech-card p-5 sm:p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-base font-extrabold text-ink">Orden de pago pre-firma</h2>
              <p className="text-xs text-muted">Validación determinista de integridad QR, titularidad y contexto.</p>
            </div>
            <QrCode className="h-5 w-5 text-belo" />
          </div>
          <PulsoForm
            form={form} busy={busy} onChange={handleFormChange}
            onSubmit={(e) => { e.preventDefault(); void runEvaluatePayload(form); }}
          />
          {!veredicto && errorMsg && (
            <p className="mt-3 text-xs font-semibold text-rose-600 dark:text-rose-400">{errorMsg}</p>
          )}
        </div>

        <div className="lg:col-span-5 lg:sticky lg:top-20">
          {veredicto ? (
            <PulsoVerdictCard
              veredicto={veredicto} busy={busy} statusMsg={statusMsg} errorMsg={errorMsg}
              backoffSchedule={backoff} onApprove={handleApprove} onReconcile={handleReconcile}
            />
          ) : (
            <PulsoStandbyCard
              currency={form.currency} amount={form.amount} busy={busy}
              onEvaluate={() => void runEvaluatePayload(form)}
            />
          )}
        </div>
      </div>
    </section>
  );
}
