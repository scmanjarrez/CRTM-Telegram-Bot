import { createApp } from "vue";
import App from "@/App.vue";
import type { Transport } from "@/api/types";
import router from "@/router";
import { getStartParam, setupTelegram } from "@/telegram";
import "@fontsource-variable/inter";
import "./style.css";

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
  await setupTelegram();
  const app = createApp(App);
  app.use(router);
  await router.isReady();

  const startParam = getStartParam();
  const target = startParam ? deepLinkTarget(startParam) : undefined;
  if (target) {
    await router.replace(target);
  }

  app.mount("#app");
}

void bootstrap();
