// Formateo y niveles de datos meteorológicos (funciones puras; textos vía i18n).
import { t, bcp47 } from '@/i18n';

export type UvTone = 'success' | 'warning' | 'danger' | 'hint';

export interface UvLevel {
  label: string;
  tone: UvTone;
}

const TIME_ZONE = 'Europe/Madrid';
const COMPASS_KEYS = [
  'weather.compassN',
  'weather.compassNE',
  'weather.compassE',
  'weather.compassSE',
  'weather.compassS',
  'weather.compassSW',
  'weather.compassW',
  'weather.compassNW',
] as const;

// Redondea a entero y formatea como temperatura, p. ej. "5°".
export function formatTemp(v: number | null): string | null {
  if (v === null) return null;
  return `${Math.round(v)}°`;
}

// Redondea a entero y formatea como porcentaje, p. ej. "13%".
export function formatPercent(v: number | null): string | null {
  if (v === null) return null;
  return `${Math.round(v)}%`;
}

// Milímetros con 1 decimal según idioma, p. ej. "0,4 mm"; "0 mm" si es cero.
export function formatMm(v: number | null): string | null {
  if (v === null) return null;
  const rounded = Math.round(v * 10) / 10;
  if (rounded === 0) return '0 mm';
  const num = rounded.toLocaleString(bcp47.value, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
    useGrouping: false,
  });
  return `${num} mm`;
}

// Presión atmosférica en hPa redondeada, p. ej. "1030 hPa".
export function formatHpa(v: number | null): string | null {
  if (v === null) return null;
  return `${Math.round(v)} hPa`;
}

// Distancia en km redondeada, p. ej. "10 km".
export function formatKm(v: number | null): string | null {
  if (v === null) return null;
  return `${Math.round(v)} km`;
}

// Velocidad del viento en km/h redondeada, p. ej. "12 km/h".
export function formatKmh(v: number | null): string | null {
  if (v === null) return null;
  return `${Math.round(v)} km/h`;
}

// Extrae las partes de fecha/hora en zona Europe/Madrid para un instante unix (segundos).
function madridParts(unix: number): Record<string, string> {
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: TIME_ZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  });
  const out: Record<string, string> = {};
  for (const part of fmt.formatToParts(new Date(unix * 1000))) {
    out[part.type] = part.value;
  }
  return out;
}

// Hora en punto "HH:00" en Europe/Madrid.
export function formatHour(unix: number): string {
  const p = madridParts(unix);
  return `${p.hour}:00`;
}

// Hora exacta "HH:mm" en Europe/Madrid.
export function formatClock(unix: number): string {
  const p = madridParts(unix);
  return `${p.hour}:${p.minute}`;
}

// Día relativo ("Hoy", "Mañana") o día corto capitalizado ("Lun") en Europe/Madrid.
export function formatWeekday(unix: number, index: number): string {
  if (index === 0) return t('weather.today');
  if (index === 1) return t('weather.tomorrow');
  const short = new Intl.DateTimeFormat(bcp47.value, {
    timeZone: TIME_ZONE,
    weekday: 'short',
  })
    .format(new Date(unix * 1000))
    .replace(/\.$/, '');
  return short.charAt(0).toUpperCase() + short.slice(1);
}

// Rumbo cardinal (8 puntos) a partir de grados, traducido.
export function compassPoint(deg: number): string {
  const normalized = ((deg % 360) + 360) % 360;
  const index = Math.round(normalized / 45) % 8;
  return t(COMPASS_KEYS[index]);
}

// Rotación en grados de la flecha de viento (rumbo de origen invertido).
export function windArrowRotation(bearing: number): number {
  return (bearing + 180) % 360;
}

// Nivel de índice UV según cortes OMS; null si no hay dato.
export function uvLevel(uvi: number | null): UvLevel | null {
  if (uvi === null) return null;
  if (uvi < 3) return { label: t('weather.uvLow'), tone: 'success' };
  if (uvi < 6) return { label: t('weather.uvModerate'), tone: 'warning' };
  if (uvi < 8) return { label: t('weather.uvHigh'), tone: 'warning' };
  if (uvi < 11) return { label: t('weather.uvVeryHigh'), tone: 'danger' };
  return { label: t('weather.uvExtreme'), tone: 'danger' };
}
