import type {
  EvalSuiteReport,
  OutboxAudit,
  OverviewData,
  Pocket,
  PulsoPreset,
  SplitResponse,
  Veredicto,
} from './types';

export interface CorridorSpec {
  corridor_id: string;
  label: string;
  dst_currency: string;
  belo_rail: string;
  belo_speed: string;
  traditional_speed: string;
  traditional_fee_label: string;
  source_note: string;
}

export interface CorridorQuote extends CorridorSpec {
  amount_usd: string;
  belo_fee_usd: string;
  traditional_loss_usd: string;
  net_saved_usd: string;
  belo_local_amount: string;
  traditional_local_amount: string;
  annual_yield_if_saved_usdt: string;
}

export function makeIdemKey(prefix: string): string {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

async function request<T>(path: string, init?: RequestInit, userTag = '$santi.latam'): Promise<T> {
  const resp = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      'X-Belo-Session-Tag': userTag,
      ...(init?.headers ?? {}),
    },
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d: { msg?: string }) => d?.msg || 'Dato inválido').join(' · ')
      : typeof data.detail === 'string'
        ? data.detail
        : '';
    throw new Error(detail || `Error HTTP ${resp.status}`);
  }
  return data as T;
}

export const api = {
  health: () =>
    request<{
      status: string;
      gemini_live_configured: boolean;
      llm_live_configured?: boolean;
      llm_provider?: string;
      llm_model?: string;
    }>('/api/health'),
  overview: (tag: string) => request<OverviewData>('/api/overview', undefined, tag),
  presets: () => request<{ presets: PulsoPreset[] }>('/api/pulso/presets'),
  evaluatePulso: (payload: Record<string, unknown>, tag: string) =>
    request<Veredicto>('/api/pulso/evaluate', { method: 'POST', body: JSON.stringify(payload) }, tag),
  approveTx: (payload: Record<string, unknown>, tag: string) =>
    request<{ tx: { state: string; tx_id: string }; message_es: string; backoff_schedule_s: number[] }>(
      '/api/tx/approve',
      { method: 'POST', body: JSON.stringify(payload) },
      tag
    ),
  reconcileTx: (txId: string, outcome: 'confirmed' | 'not_found', tag: string) =>
    request<{ tx: { state: string; tx_id: string }; message_es: string }>(
      '/api/tx/reconcile',
      { method: 'POST', body: JSON.stringify({ tx_id: txId, gateway_outcome: outcome }) },
      tag
    ),
  createSplit: (payload: Record<string, unknown>, tag: string) =>
    request<SplitResponse & { actual_transferred_usdt?: string }>(
      '/api/mesa/split',
      { method: 'POST', body: JSON.stringify(payload) },
      tag
    ),
  corridors: () => request<{ corridors: CorridorSpec[] }>('/api/mesa/corridors'),
  quoteCorridor: (corridorId: string, amountUsd: string, saveInUsdtApy: boolean) =>
    request<CorridorQuote>('/api/mesa/corridor-quote', {
      method: 'POST',
      body: JSON.stringify({
        corridor_id: corridorId,
        amount_usd: amountUsd,
        save_in_usdt_apy: saveInUsdtApy,
      }),
    }),
  transferPocket: (pocketId: string, amountUsdt: string, direction: 'deposit' | 'withdraw', tag: string) =>
    request<{ trace_id: string; pockets: Pocket[] }>(
      '/api/mesa/pocket',
      {
        method: 'POST',
        body: JSON.stringify({
          pocket_id: pocketId,
          amount_usdt: amountUsdt,
          direction,
          idempotency_key: makeIdemKey('pocket'),
        }),
      },
      tag
    ),
  auditOutbox: () => request<OutboxAudit>('/api/audit/outbox'),
  runEvals: (tag: string) => request<EvalSuiteReport>('/api/evals/run', { method: 'POST' }, tag),
};
