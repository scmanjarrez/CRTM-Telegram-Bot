import {
  backButton,
  emitEvent,
  hapticFeedback,
  init,
  miniApp,
  mockTelegramEnv,
  openLink as sdkOpenLink,
  retrieveLaunchParams,
  retrieveRawInitData,
  swipeBehavior,
  themeParams,
  viewport,
} from "@tma.js/sdk";

const MOCK_THEME_PARAMS = {
  bg_color: "#ffffff",
  text_color: "#000000",
  hint_color: "#708499",
  link_color: "#2481cc",
  button_color: "#3390ec",
  button_text_color: "#ffffff",
  secondary_bg_color: "#f1f1f1",
} as const;

function warn(...args: unknown[]): void {
  if (import.meta.env.DEV) {
    console.warn("[telegram]", ...args);
  }
}

function attempt(name: string, fn: () => void): void {
  try {
    fn();
  } catch (err) {
    warn(`${name} no disponible`, err);
  }
}

async function attemptAsync(name: string, fn: () => Promise<void>): Promise<void> {
  try {
    await fn();
  } catch (err) {
    warn(`${name} no disponible`, err);
  }
}

function withTimeout<T>(p: Promise<T>, ms: number, name: string): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      reject(new Error(`${name} sin respuesta tras ${ms} ms`));
    }, ms);
  });
  return Promise.race([p, timeout]).finally(() => {
    clearTimeout(timer);
  });
}

function mockOnEvent(event: { name: string; params: unknown }, next: () => void): void {
  // Diferido para que el listener del SDK esté suscrito antes de emitir la respuesta.
  const later = (fn: () => void): void => {
    setTimeout(fn, 0);
  };
  switch (event.name) {
    case "web_app_request_theme":
      later(() => {
        emitEvent("theme_changed", { theme_params: MOCK_THEME_PARAMS });
      });
      return;
    case "web_app_request_viewport":
      later(() => {
        emitEvent("viewport_changed", {
          height: window.innerHeight,
          width: window.innerWidth,
          is_expanded: true,
          is_state_stable: true,
        });
      });
      return;
    case "web_app_request_safe_area":
      later(() => {
        emitEvent("safe_area_changed", { left: 0, top: 0, right: 0, bottom: 0 });
      });
      return;
    case "web_app_request_content_safe_area":
      later(() => {
        emitEvent("content_safe_area_changed", { left: 0, top: 0, right: 0, bottom: 0 });
      });
      return;
    default:
      next();
  }
}

function mockEnvIfNeeded(): void {
  try {
    retrieveLaunchParams();
    // Hay parámetros de lanzamiento reales: estamos dentro de Telegram.
    warn("Entorno Telegram real: se ignora VITE_MOCK_INIT_DATA");
    return;
  } catch {
    // Fuera de Telegram: continuar con el mock.
  }
  const mockInitData: unknown = import.meta.env.VITE_MOCK_INIT_DATA;
  if (!import.meta.env.DEV || typeof mockInitData !== "string" || mockInitData.length === 0) {
    return;
  }
  const launchParams = new URLSearchParams({
    tgWebAppData: mockInitData,
    tgWebAppVersion: "8.0",
    tgWebAppPlatform: "tdesktop",
    tgWebAppThemeParams: JSON.stringify(MOCK_THEME_PARAMS),
  });
  attempt("mockTelegramEnv", () => {
    mockTelegramEnv({ launchParams, onEvent: mockOnEvent });
  });
}

export type ThemeMode = "auto" | "light" | "dark";

const THEME_STORAGE_KEY = "crtm.theme";
const CHROME_COLORS = { light: "#F2F2F7", dark: "#000000" } as const;

let themeMode: ThemeMode = "auto";
let systemDark = false;

function readStoredThemeMode(): ThemeMode {
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY);
    if (stored === "light" || stored === "dark" || stored === "auto") {
      return stored;
    }
  } catch {
    // Silencioso: almacenamiento no disponible.
  }
  return "auto";
}

function applyChrome(dark: boolean): void {
  const bg = dark ? CHROME_COLORS.dark : CHROME_COLORS.light;
  attempt("miniApp.setHeaderColor", () => {
    miniApp.setHeaderColor(bg);
  });
  attempt("miniApp.setBgColor", () => {
    miniApp.setBgColor(bg);
  });
  attempt("miniApp.setBottomBarColor", () => {
    miniApp.setBottomBarColor(bg);
  });
}

function applyResolvedTheme(): void {
  const dark = themeMode === "auto" ? systemDark : themeMode === "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  applyChrome(dark);
}

function onSystemThemeChange(dark: boolean): void {
  systemDark = dark;
  if (themeMode === "auto") {
    applyResolvedTheme();
  }
}

/** Fija el modo de tema. En `auto` sigue al sistema/Telegram; en `light`/`dark` lo ignora. */
export function setThemeMode(mode: ThemeMode): void {
  themeMode = mode;
  applyResolvedTheme();
}

function setupColorScheme(sdkThemeMounted: boolean): void {
  if (sdkThemeMounted) {
    attempt("themeParams.isDark", () => {
      systemDark = themeParams.isDark();
      themeParams.isDark.sub((dark) => {
        onSystemThemeChange(dark);
      });
    });
  } else {
    attempt("matchMedia", () => {
      const query = window.matchMedia("(prefers-color-scheme: dark)");
      systemDark = query.matches;
      query.onchange = (event: MediaQueryListEvent): void => {
        onSystemThemeChange(event.matches);
      };
    });
  }
  applyResolvedTheme();
}

export async function setupTelegram(): Promise<void> {
  themeMode = readStoredThemeMode();
  mockEnvIfNeeded();

  attempt("init", () => {
    init();
  });

  let sdkThemeMounted = false;
  attempt("themeParams", () => {
    themeParams.mount();
    sdkThemeMounted = true;
  });
  setupColorScheme(sdkThemeMounted);

  await attemptAsync("viewport", async () => {
    await withTimeout(viewport.mount(), 1500, "viewport.mount");
    viewport.bindCssVars();
  });
  attempt("viewport.expand", () => {
    viewport.expand();
  });

  attempt("miniApp", () => {
    miniApp.mount();
    miniApp.ready();
  });
  // Reaplicar tras montar miniApp para que el cromo (cabecera/fondo/barra) tome color.
  applyResolvedTheme();

  attempt("swipeBehavior", () => {
    if (swipeBehavior.isSupported()) {
      swipeBehavior.mount();
      swipeBehavior.disableVertical();
    }
  });

  attempt("backButton", () => {
    backButton.mount();
  });
}

export function getInitDataRaw(): string | undefined {
  try {
    return retrieveRawInitData() || undefined;
  } catch {
    return undefined;
  }
}

export function getStartParam(): string | undefined {
  try {
    return retrieveLaunchParams().tgWebAppStartParam || undefined;
  } catch {
    return undefined;
  }
}

export function haptic(kind: "light" | "success" | "error"): void {
  try {
    if (kind === "light") {
      hapticFeedback.impactOccurred("light");
    } else {
      hapticFeedback.notificationOccurred(kind);
    }
  } catch {
    // Silencioso: haptics no soportados.
  }
}

/** True si el botón atrás nativo de Telegram está soportado y montado. Perezoso: se evalúa al llamar. */
export function hasNativeBack(): boolean {
  try {
    return backButton.isSupported() && backButton.isMounted();
  } catch {
    return false;
  }
}

export function setBackButton(visible: boolean, onClick?: () => void): () => void {
  let unsubscribe: VoidFunction | undefined;
  attempt("backButton", () => {
    if (visible) {
      backButton.show();
      if (onClick) {
        unsubscribe = backButton.onClick(onClick);
      }
    } else {
      backButton.hide();
    }
  });
  return () => {
    try {
      unsubscribe?.();
    } catch {
      // Silencioso: listener ya retirado o componente no soportado.
    }
    unsubscribe = undefined;
  };
}

export function openLink(url: string): void {
  try {
    sdkOpenLink(url);
  } catch {
    window.open(url, "_blank", "noopener,noreferrer");
  }
}
