// Must be the first import of main.ts: it runs before the router module.
//
// Telegram passes its launch parameters (initData, theme, start param) in the URL fragment, as
// "#tgWebAppData=...". The router uses hash history and, as soon as it is created, rewrites any
// fragment that does not start with "/" into "#/tgWebAppData=...", which breaks the SDK parsing.
// Here the parameters are saved in the place the SDK reads them from, and the fragment is
// reduced to the app route before the router sees it.

const LAUNCH_PARAMS_KEY = "tapps/launchParams";
const LAUNCH_PARAMS_START = /(^|[?&#])(tgWebApp[A-Za-z]*=)/;

function splitFragment(fragment: string): { route: string; params: string } | undefined {
  const match = LAUNCH_PARAMS_START.exec(fragment);
  if (match === null) {
    return undefined;
  }
  const paramsStart = match.index + match[1].length;
  const route = fragment.slice(0, match.index).replace(/[?&#]+$/, "");
  return { route, params: fragment.slice(paramsStart) };
}

function preserveLaunchParams(): void {
  const split = splitFragment(window.location.hash.slice(1));
  if (split === undefined) {
    return;
  }
  try {
    window.sessionStorage.setItem(LAUNCH_PARAMS_KEY, JSON.stringify(split.params));
  } catch {
    // Storage unavailable: the SDK will still try the navigation entry.
  }
  const route = split.route.startsWith("/") ? split.route : `/${split.route}`;
  const url = `${window.location.pathname}${window.location.search}#${route}`;
  window.history.replaceState(window.history.state, "", url);
}

preserveLaunchParams();
