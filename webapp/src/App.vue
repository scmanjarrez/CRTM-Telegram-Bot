<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter, RouterLink, RouterView } from "vue-router";
import { TrainFront } from "@lucide/vue";
import { TABS, type TabDef } from "@/router";
import { t } from "@/i18n";
import { haptic, setBackButton } from "@/telegram";
import UiToast from "@/components/ui/UiToast.vue";
import { useToast } from "@/composables/useToast";

const route = useRoute();
const router = useRouter();
const toast = useToast();

// Pestaña de origen: la última pestaña raíz visitada (F6).
const originTab = ref<TabDef['id'] | null>(null);

watch(
  () => route.path,
  () => {
    toast.dismiss();
    const tab = TABS.find((t) => t.path === route.path);
    if (tab) {
      originTab.value = tab.id;
    }
  },
);

const showTabs = computed<boolean>(() => !route.meta.fullscreen);
const mainEl = ref<HTMLElement | null>(null);

watch(
  () => route.path,
  () => {
    void nextTick(() => {
      if (mainEl.value) {
        mainEl.value.scrollTop = 0;
      }
    });
  },
);

function isActive(tab: TabDef): boolean {
  if (route.meta.parentTab === 'buscar' && originTab.value === 'inicio') {
    return tab.id === 'inicio';
  }
  return route.path === tab.path || route.meta.parentTab === tab.id;
}

function onTabClick(tab: TabDef): void {
  if (!isActive(tab)) {
    haptic("light");
  }
}

function goBack(): void {
  // Pestaña raíz distinta de Inicio: no hay historial útil, ir a Inicio.
  if (route.meta.tab && route.meta.tab !== "home") {
    void router.push("/");
    return;
  }
  const previous: unknown = window.history.state?.back;
  if (typeof previous === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}

let releaseBackButton: (() => void) | undefined;

watch(
  () => route.fullPath,
  () => {
    releaseBackButton?.();
    releaseBackButton = setBackButton(route.meta.tab !== "home", goBack);
  },
  { immediate: true },
);

// Teclado virtual abierto: la barra inferior tapa los resultados en Android.
const keyboardOpen = ref(false);
let keyboardSeen = false;
let keyboardCloseTimer: ReturnType<typeof setTimeout> | undefined;

function isTextField(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  return (
    target.tagName === "INPUT" ||
    target.tagName === "TEXTAREA" ||
    target.isContentEditable
  );
}

const KEYBOARD_GAP = 120;

function viewportKeyboardOpen(): boolean {
  const vv = window.visualViewport;
  return !vv || vv.height < window.innerHeight - KEYBOARD_GAP;
}

function onFocusIn(event: FocusEvent): void {
  if (isTextField(event.target)) {
    clearTimeout(keyboardCloseTimer);
    keyboardOpen.value = viewportKeyboardOpen();
    keyboardSeen = keyboardOpen.value;
  }
}

function onViewportResize(): void {
  const active = document.activeElement;
  const open = viewportKeyboardOpen();
  if (open && isTextField(active)) {
    keyboardSeen = true;
  }
  if (!open && keyboardSeen && isTextField(active)) {
    // Teclado cerrado con Atrás: soltar el foco para que vuelva la barra.
    keyboardSeen = false;
    (active as HTMLElement).blur();
    keyboardOpen.value = false;
    return;
  }
  keyboardOpen.value = open && isTextField(active);
}

function onFocusOut(): void {
  // Pequeña espera para no parpadear al pasar de un input a otro.
  clearTimeout(keyboardCloseTimer);
  keyboardCloseTimer = setTimeout(() => {
    keyboardOpen.value = false;
    keyboardSeen = false;
  }, 100);
}

onMounted(() => {
  document.addEventListener("focusin", onFocusIn);
  document.addEventListener("focusout", onFocusOut);
  window.visualViewport?.addEventListener("resize", onViewportResize);
});

onBeforeUnmount(() => {
  document.removeEventListener("focusin", onFocusIn);
  document.removeEventListener("focusout", onFocusOut);
  window.visualViewport?.removeEventListener("resize", onViewportResize);
  clearTimeout(keyboardCloseTimer);
  releaseBackButton?.();
  setBackButton(false);
});
</script>

<template>
  <div class="flex h-dvh flex-col bg-bg text-text lg:flex-row">
    <!-- Escritorio (lg+): barra lateral fija con marca y pestañas -->
    <aside
      :aria-label="t('nav.sideAria')"
      class="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-[248px] lg:flex-col lg:gap-2 lg:bg-surface lg:px-4 lg:py-6"
    >
      <div class="mb-4 flex items-center gap-3 px-2">
        <span
          class="flex size-11 items-center justify-center rounded-full bg-brand-pastel text-on-brand-pastel"
          aria-hidden="true"
        >
          <TrainFront :size="22" />
        </span>
        <span class="text-xl font-bold">CRTM</span>
      </div>

      <RouterLink
        v-for="tab in TABS"
        :key="tab.id"
        :to="tab.path"
        :aria-current="isActive(tab) ? 'page' : undefined"
        class="flex min-h-11 items-center gap-3 rounded-full px-3 py-3 text-base transition-colors duration-200 focus-visible:ring-2 focus-visible:ring-brand focus-visible:outline-none"
        :class="
          isActive(tab)
            ? 'bg-brand-pastel font-semibold text-on-brand-pastel'
            : 'text-hint hover:bg-surface-2'
        "
        @click="onTabClick(tab)"
      >
        <component :is="tab.icon" :size="22" aria-hidden="true" />
        <span class="truncate">{{ t(tab.labelKey) }}</span>
      </RouterLink>
    </aside>

    <main
      ref="mainEl"
      class="flex min-h-0 flex-1 flex-col overflow-y-auto lg:pl-[248px]"
      :class="showTabs ? 'pb-[calc(var(--nav-h)+16px)] lg:pb-0' : 'pb-0'"
    >
      <div class="mx-auto flex w-full max-w-6xl flex-1 flex-col">
        <RouterView v-slot="{ Component, route: r }">
          <Transition name="page" mode="out-in">
            <component :is="Component" :key="r.path" />
          </Transition>
        </RouterView>
      </div>
    </main>

    <!-- Móvil/tablet (<lg): barra inferior plana a ancho completo -->
    <nav
      v-if="showTabs"
      v-show="!keyboardOpen"
      :aria-label="t('nav.mainAria')"
      class="fixed inset-x-4 z-50 flex h-[60px] items-center gap-1 rounded-full border-[0.5px] border-separator bg-surface p-1 shadow-float backdrop-blur-xl supports-[backdrop-filter]:bg-material lg:hidden"
      style="bottom: calc(env(safe-area-inset-bottom) + 12px)"
    >
      <RouterLink
        v-for="tab in TABS"
        :key="tab.id"
        :to="tab.path"
        :aria-current="isActive(tab) ? 'page' : undefined"
        class="flex h-12 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-full transition-colors duration-200 active:opacity-80 focus-visible:ring-2 focus-visible:ring-brand focus-visible:outline-none"
        :class="
          isActive(tab)
            ? 'bg-brand-pastel text-on-brand-pastel'
            : 'text-hint'
        "
        @click="onTabClick(tab)"
      >
        <component :is="tab.icon" :size="20" :stroke-width="2" aria-hidden="true" />
        <span class="max-w-full truncate text-[11px] font-semibold leading-none">{{
          t(tab.labelKey)
        }}</span>
      </RouterLink>
    </nav>

    <UiToast />
  </div>
</template>
