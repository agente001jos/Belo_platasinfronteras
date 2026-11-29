import { useEffect, useState } from 'react';
import { CheckCircle2, Play, Terminal, X, XCircle } from 'lucide-react';
import { api } from '../api';
import type { EvalSuiteReport, OutboxAudit, Veredicto } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
  userTag: string;
  lastVeredicto: Veredicto | null;
}

export function JudgeDrawer({ open, onClose, userTag, lastVeredicto }: Props) {
  const [evalReport, setEvalReport] = useState<EvalSuiteReport | null>(null);
  const [audit, setAudit] = useState<OutboxAudit | null>(null);
  const [running, setRunning] = useState(false);
  const [evalError, setEvalError] = useState('');

  const loadAudit = async () => {
    try {
      setAudit(await api.auditOutbox());
    } catch {
      /* ignore transient */
    }
  };

  useEffect(() => {
    if (open) loadAudit();
  }, [open, lastVeredicto]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const handleRunEvals = async () => {
    setRunning(true);
    setEvalError('');
    try {
      const rep = await api.runEvals(userTag);
      setEvalReport(rep);
      await loadAudit();
    } catch (err) {
      setEvalError(err instanceof Error ? err.message : 'Error al ejecutar Golden Dataset.');
    } finally {
      setRunning(false);
    }
  };

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Modo Juez Técnico"
      onClick={onClose}
      className="fixed inset-0 z-50 flex justify-end bg-slate-950/60 backdrop-blur-sm"
    >
      <aside
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-xl flex-col overflow-y-auto border-l border-line bg-surface p-5 shadow-elevated"
      >
        <div className="flex items-center justify-between gap-2 border-b border-line pb-4">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-belo/10 text-belo">
              <Terminal className="h-4 w-4" />
            </div>
            <div className="min-w-0">
              <h2 className="font-display text-sm font-extrabold leading-tight text-ink">
                Modo Juez Técnico
              </h2>
              <p className="text-[11px] text-muted">
                EPAM · EXOPHOS · SQLite WAL · 10/10 Evals
              </p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Cerrar panel"
            onClick={onClose}
            className="shrink-0 rounded-xl border border-line bg-subtle p-2 text-ink2 hover:text-ink"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4">
          <div className="rounded-2xl border border-belo/25 bg-belo/[0.05] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="min-w-0 flex-1">
                <h3 className="text-xs font-extrabold text-ink">
                  Golden Dataset en Vivo (10 Casos · 3 Adversariales)
                </h3>
                <p className="mt-0.5 text-[11px] text-muted">
                  Audita CRC16, coerción, preautorización #B, Prompt Injection, Decimal, timeout EPAM e idempotencia.
                </p>
              </div>
              <button
                type="button"
                disabled={running}
                onClick={handleRunEvals}
                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-belo px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-belo-hover disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" />
                {running ? 'Ejecutando...' : 'Ejecutar 10 Evals'}
              </button>
            </div>

            {evalError && <p className="mt-2 text-xs font-semibold text-rose-600 dark:text-rose-400">{evalError}</p>}

            {evalReport && (
              <div className="mt-3 space-y-2">
                <div className="flex items-center justify-between rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 font-mono text-xs">
                  <span className="font-bold text-emerald-800 dark:text-emerald-300">
                    SCORE: {evalReport.passed}/{evalReport.total} PASS ({evalReport.pass_rate_pct}%)
                  </span>
                  <span className="text-[11px] text-muted">Determinista + Shadow</span>
                </div>
                <div className="max-h-60 space-y-1.5 overflow-y-auto pr-1">
                  {evalReport.results.map((r) => (
                    <div
                      key={r.id}
                      className="flex items-start justify-between gap-2 rounded-xl border border-line bg-surface p-2.5 text-[11px]"
                    >
                      <div className="flex min-w-0 items-start gap-2">
                        {r.passed ? (
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                        ) : (
                          <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-500" />
                        )}
                        <div className="min-w-0">
                          <p className="font-semibold text-ink">
                            <span className="font-mono text-belo dark:text-[#B4A5FF]">{r.id}</span> · {r.name}
                          </p>
                          <p className="break-all font-mono text-[10px] text-muted">{r.detail}</p>
                        </div>
                      </div>
                      <span className="shrink-0 rounded border border-line bg-subtle px-1.5 py-0.5 font-mono text-[10px] text-ink2">
                        {r.category}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-line bg-subtle p-4">
            <h3 className="text-xs font-extrabold text-ink">Último Contrato EXOPHOS (In-Process · 0 A2A)</h3>
            {lastVeredicto ? (
              <pre className="mt-2 max-h-52 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-[#0D1117] p-3 font-mono text-[10px] text-emerald-300">
                {JSON.stringify(
                  {
                    trace_id: lastVeredicto.trace_id,
                    agents_invoked: lastVeredicto.agents_invoked,
                    rules_triggered: lastVeredicto.rules_triggered,
                    evidencias: lastVeredicto.evidencias,
                    shadow: lastVeredicto.shadow,
                  },
                  null,
                  2
                )}
              </pre>
            ) : (
              <p className="mt-1 text-xs text-muted">Evalúa un pago en Pulso para inspeccionar su TRACE ID.</p>
            )}
          </div>

          <div className="rounded-2xl border border-line bg-subtle p-4">
            <h3 className="text-xs font-extrabold text-ink">Tabla Outbox Inmutable (SQLite WAL)</h3>
            <div className="mt-2 max-h-48 space-y-1.5 overflow-y-auto pr-1">
              {(audit?.outbox_events ?? []).slice(0, 12).map((ev) => (
                <div key={ev.event_id} className="rounded-xl border border-line bg-surface px-3 py-2 font-mono text-[10px]">
                  <div className="flex justify-between gap-2 text-belo dark:text-[#B4A5FF]">
                    <span className="truncate font-bold">#{ev.event_id} · {ev.event_type}</span>
                    <span className="shrink-0">{ev.trace_id}</span>
                  </div>
                  <p className="mt-0.5 truncate text-muted">{ev.payload_json}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
