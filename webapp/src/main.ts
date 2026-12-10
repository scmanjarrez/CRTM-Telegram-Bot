import "@/launchParams";
import { createApp } from "vue";
import App from "@/App.vue";
import type { Transport } from "@/api/types";
import { locale, setLocale } from "@/i18n";
import router from "@/router";
import OpenInTelegramView from "@/views/OpenInTelegramView.vue";
import { getInitDataRaw, getStartParam, setupTelegram } from "@/telegram";
import "@fontsource-variable/inter";
import "./style.css";

// Evita el menú nativo de enlaces al pulsar largo; los campos de texto conservan el suyo.
document.addEventListener("contextmenu", (event) => {
  const target = event.target;
  if (target instanceof Element && target.closest("a") !== null && target.closest("input, textarea") === null) {
    event.preventDefault();
  }
});

// El menú nativo de Android en pulsación larga depende del href, así que los enlaces internos no lo llevan;
// RouterLink navega desde su click y el teclado los reemplaza con Enter.
function neutralizeLink(a: HTMLAnchorElement): void {
  if (!(a.getAttribute("href") ?? "").startsWith("#/")) {
    return;
  }
  a.removeAttribute("href");
  a.setAttribute("role", "link");
  a.tabIndex = 0;
}

function neutralizeAll(root: ParentNode): void {
  root.querySelectorAll<HTMLAnchorElement>('a[href^="#/"]').forEach(neutralizeLink);
}

function watchInternalLinks(): void {
  const observer = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (mutation.type === "attributes") {
        if (mutation.target instanceof HTMLAnchorElement) {
          neutralizeLink(mutation.target);
        }
        continue;
      }
      mutation.addedNodes.forEach((node) => {
        if (node instanceof Element) {
          if (node instanceof HTMLAnchorElement) {
            neutralizeLink(node);
          }
          neutralizeAll(node);
        }
      });
    }
  });
  observer.observe(document.body, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["href"],
  });
  neutralizeAll(document);
}

document.addEventListener("keydown", (e) => {
  const t = e.target;
  if (e.key === "Enter" && t instanceof HTMLAnchorElement && t.getAttribute("role") === "link") {
    t.click();
  }
});

const TRANSPORTS: readonly Transport[] = ["bicimad", "metro", "cercanias", "emt", "interurbanos"];
const START_PARAM_RE = /^[A-Za-z0-9_-]{1,64}$/;

function isTransport(value: string): value is Transport {
  return TRANSPORTS.some((t) => t === value);
}

/**
 * Traduce el start_param (`stop-<t>-<id>`, `route-<t>-<routeId>`, `line-<t>-<line>`)
 * a una ruta de la app. Devuelve undefined si el formato no es válido.
 */
function deepLinkTarget(startParam: string): string | undefined {
  if (!START_PARAM_RE.test(startParam)) {
    return undefined;
  }
  const first = startParam.indexOf("-");
  const second = startParam.indexOf("-", first + 1);
  if (first < 0 || second < 0) {
    return undefined;
  }
  const kind = startParam.slice(0, first);
  const transport = startParam.slice(first + 1, second);
  const value = startParam.slice(second + 1);
  if (value.length === 0 || !isTransport(transport)) {
    return undefined;
  }
  const segment = encodeURIComponent(value);
  switch (kind) {
    case "stop":
      return `/parada/${transport}/${segment}`;
    case "route":
      return `/ruta/${transport}/${segment}`;
    case "line":
      return `/linea/${transport}/${segment}`;
    default:
      return undefined;
  }
}

async function bootstrap(): Promise<void> {
  setLocale(locale.value);
  await setupTelegram();
  // Without initData the app is not running inside Telegram: show the view to open it there.
  if (getInitDataRaw() === undefined) {
    createApp(OpenInTelegramView).mount("#app");
    return;
  }
  const app = createApp(App);
  app.use(router);
  await router.isReady();

  const startParam = getStartParam();
  const target = startParam ? deepLinkTarget(startParam) : undefined;
  if (target) {
    await router.replace(target);
  }

  app.mount("#app");
  watchInternalLinks();
}

void bootstrap();
