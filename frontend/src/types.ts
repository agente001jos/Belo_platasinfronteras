export type FrictionLevel = 'VERDE' | 'AMBAR' | 'ROJO';

export interface Pocket {
  pocket_id: string;
  name: string;
  currency: string;
  balance: string;
  apy_pct: string;
}

export interface SyntheticTx {
  id: string;
  date: string;
  country: string;
  rail: string;
  type: string;
  counterparty: string;
  merchant_ref: string;
  currency: string;
  amount_local: string;
  amount_usd: string;
  status: string;
  tag: string;
  note: string;
}

export interface LedgerTx {
  tx_id: string;
  trace_id: string;
  kind: string;
  recipient: string;
  currency: string;
  amount_local: string;
  amount_usd: string;
  friction: string;
  state: string;
  created_at: string;
}

export interface OverviewData {
  trace_id: string;
  user_tag: string;
  profile: {
    display_name: string;
    current_city: string;
    trusted_cosigner: { name: string; belotag: string; cosign_code_demo: string };
  };
  pockets: Pocket[];
  total_balance_usdt: string;
  yielding_balance_usdt: string;
  projected_annual_yield_usdt: string;
  agents_invoked: string[];
  latency_ms: number;
  recent_synthetic_txs: SyntheticTx[];
  recent_ledger_txs: LedgerTx[];
}

export interface PulsoPreset {
  id: string;
  badge: FrictionLevel;
  title: string;
  qr_payload: string;
  recipient_label: string;
  recipient_key: string;
  declared_amount: string;
  currency: string;
  source_pocket: 'wallet_main' | 'usdt_yield_10';
  active_unknown_call: boolean;
  chat_context: string;
  merchant_ref: string;
}

export interface ParsedQr {
  is_valid_format: boolean;
  crc_valid: boolean;
  crc_expected: string;
  crc_found: string;
  pix_key: string;
  merchant_name: string;
  merchant_city: string;
  country_code: string;
  currency_iso: string;
  amount: string | null;
  errors: string[];
}

export interface Veredicto {
  trace_id: string;
  tx_id: string;
  idempotency_key: string;
  friction: FrictionLevel;
  tx_state: string;
  headline_es: string;
  explanation_es: string;
  required_action: 'one_tap' | 'confirm_real_identity' | 'cooling_vault_15m';
  cooling_minutes: number;
  trusted_cosigner: string | null;
  tier1_ms: number;
  total_ms: number;
  agents_invoked: string[];
  parsed_qr: ParsedQr | null;
  amount_usd: string;
  traditional_fee_saved_usd: string;
  rules_triggered: string[];
  plan: Record<string, unknown>;
  evidencias: {
    mode: string;
    extracted_signals: string[];
    suspected_scam_phrases: string[];
    prompt_injection_detected: boolean;
    summary_es: string;
  } | null;
  shadow: {
    alerts: string[];
    preauth_b_conflict: boolean;
    coercion_score: number;
    prompt_injection_blocked: boolean;
    shadow_recommendation: string;
    audit_note_es: string;
  } | null;
}

export interface SplitResponse {
  trace_id: string;
  tx_id: string;
  idempotent_replay: boolean;
  split: {
    title: string;
    bill_currency: string;
    total_bill_amount: string;
    total_usd: string;
    exact_sum_usd: string;
    rounding_error_usd: string;
    belo_total_fee_usd: string;
    traditional_fee_saved_usd: string;
    shares: Array<{
      name: string;
      belotag: string;
      country: string;
      currency: string;
      share_usd: string;
      share_local: string;
      rail: string;
      traditional_fee_saved_usd: string;
    }>;
    anti_pasamanos: {
      pocket_name: string;
      auto_retain_pct: string;
      retained_usdt: string;
      projected_annual_yield_usdt: string;
      spread_saved_usd: string;
      strategy_note_es: string;
    };
  };
  pockets: Pocket[];
}

export interface EvalSuiteReport {
  passed: number;
  total: number;
  pass_rate_pct: number;
  all_passed: boolean;
  results: Array<{
    id: string;
    category: string;
    name: string;
    passed: boolean;
    trace_id: string;
    detail: string;
  }>;
}

export interface OutboxAudit {
  outbox_events: Array<{
    event_id: number;
    trace_id: string;
    tx_id: string;
    event_type: string;
    payload_json: string;
    created_at: string;
  }>;
  transactions: LedgerTx[];
}
