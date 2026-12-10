import { computed, ref } from "vue";

export type LocaleCode = string;

export const FALLBACK: LocaleCode = "en_gb";

const STORAGE_KEY = "crtm.locale";

// Cada fichero locales/<idioma>_<REGION>.json es un diccionario plano; el código es su nombre sin extensión.
const files = import.meta.glob<Record<string, string>>("../locales/*.json", {
  eager: true,
  import: "default",
});

const messages: Record<LocaleCode, Record<string, string>> = {};
for (const [path, dict] of Object.entries(files)) {
  const match = /([^/]+)\.json$/.exec(path);
  if (match?.[1] !== undefined) {
    messages[match[1]] = dict;
  }
}

function isKnown(code: string): boolean {
  return Object.keys(messages).includes(code);
}

function readStored(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    // Silencioso: almacenamiento no disponible.
    return null;
  }
}

function writeStored(code: LocaleCode): void {
  try {
    localStorage.setItem(STORAGE_KEY, code);
  } catch {
    // Silencioso: no se pudo persistir; el idioma se aplica igualmente.
  }
}

/** Busca un idioma por etiqueta del navegador: exacta (`en-GB`) o por prefijo de idioma (`es`). */
function matchTag(tag: string): LocaleCode | undefined {
  const normalized = tag.toLowerCase().replace("-", "_");
  if (isKnown(normalized)) {
    return normalized;
  }
  const prefix = normalized.split("_")[0];
  return Object.keys(messages).find((code) => code.split("_")[0] === prefix);
}

function resolveInitial(): LocaleCode {
  const stored = readStored();
  if (stored !== null && isKnown(stored)) {
    return stored;
  }
  const languages = typeof navigator !== "undefined" ? navigator.languages : [];
  for (const tag of languages) {
    const match = matchTag(tag);
    if (match !== undefined) {
      return match;
    }
  }
  return FALLBACK;
}

/** Idioma actual. Leerlo dentro de `t`/`tn` los hace reactivos. */
export const locale = ref<LocaleCode>(resolveInitial());

/** Código BCP 47 derivado del idioma actual: `es_es` → `es-ES`. */
export const bcp47 = computed<string>(() => {
  const [lang = "", region = ""] = locale.value.split("_");
  return region === "" ? lang : `${lang}-${region.toUpperCase()}`;
});

export function setLocale(code: LocaleCode): void {
  if (!isKnown(code)) {
    return;
  }
  locale.value = code;
  writeStored(code);
  document.documentElement.lang = code.split("_")[0];
}

function lookup(key: string): string | undefined {
  return messages[locale.value]?.[key] ?? messages[FALLBACK]?.[key];
}

function interpolate(text: string, params?: Record<string, string | number>): string {
  if (params === undefined) {
    return text;
  }
  return text.replace(/\{(\w+)\}/g, (whole, name: string) =>
    Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : whole,
  );
}

/** Traduce `key` con el idioma actual, luego el de respaldo y finalmente devuelve la propia clave. */
export function t(key: string, params?: Record<string, string | number>): string {
  const text = lookup(key);
  return text === undefined ? key : interpolate(text, params);
}

/** Plural: prueba `${key}_<categoria>` y luego `${key}_other`. `count` queda disponible como `{count}`. */
export function tn(key: string, count: number, params?: Record<string, string | number>): string {
  const category = new Intl.PluralRules(bcp47.value).select(count);
  const merged = { ...params, count };
  for (const candidate of [`${key}_${category}`, `${key}_other`]) {
    const text = lookup(candidate);
    if (text !== undefined) {
      return interpolate(text, merged);
    }
  }
  return key;
}

/** Opciones para el selector de idioma, ordenadas por nombre visible. */
export const localeOptions = computed(() =>
  Object.keys(messages)
    .map((code) => ({
      value: code,
      label: messages[code]?.["meta.name"] ?? code,
    }))
    .sort((a, b) => a.label.localeCompare(b.label, bcp47.value)),
);
