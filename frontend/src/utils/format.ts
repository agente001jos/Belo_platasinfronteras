/** Formatting utilities for institutional fintech typography (tabular-nums). */

export function formatMoney(raw: string | number | undefined | null, decimals = 2): string {
  if (raw === undefined || raw === null || raw === '') return '0.00';
  const cleaned = String(raw).replace(/,/g, '').trim();
  const num = Number(cleaned);
  if (!Number.isFinite(num)) return String(raw);
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export const COUNTRY_META: Record<string, { name: string; rail: string; tone: string }> = {
  TODOS: { name: 'Todos (7 países)', rail: 'Red LATAM', tone: 'bg-belo/10 text-belo' },
  BR: { name: 'Brasil', rail: 'Pix Instantáneo', tone: 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300' },
  CO: { name: 'Colombia', rail: 'Twin / Cash App', tone: 'bg-amber-500/12 text-amber-700 dark:text-amber-300' },
  AR: { name: 'Argentina', rail: 'CVU / $belotag', tone: 'bg-sky-500/12 text-sky-700 dark:text-sky-300' },
  US: { name: 'EE. UU.', rail: 'ACH / Cash App', tone: 'bg-indigo-500/12 text-indigo-700 dark:text-indigo-300' },
  MX: { name: 'México', rail: 'SPEI / Twin 0%', tone: 'bg-teal-500/12 text-teal-700 dark:text-teal-300' },
  PE: { name: 'Perú', rail: 'Link / Interoper.', tone: 'bg-rose-500/12 text-rose-700 dark:text-rose-300' },
  VE: { name: 'Venezuela', rail: 'USDT Sin Fronteras', tone: 'bg-violet-500/12 text-violet-700 dark:text-violet-300' },
};

export function initialsFromName(name: string): string {
  const parts = name
    .replace(/\(.*?\)/g, '')
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (parts.length === 0) return 'BL';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
}
