<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter, RouterLink, RouterView } from "vue-router";
import { TrainFront } from "@lucide/vue";
import { TABS, type TabDef } from "@/router";
import { haptic, setBackButton } from "@/telegram";
import UiToast from "@/components/ui/UiToast.vue";

const route = useRoute();
const router = useRouter();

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
  return route.path === tab.path || route.meta.parentTab === tab.id;
}

function onTabClick(tab: TabDef): void {
  if (!isActive(tab)) {
    haptic("light");
  }
}

function goBack(): void {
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
    releaseBackButton = setBackButton(!route.meta.tab, goBack);
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  releaseBackButton?.();
  setBackButton(false);
});
</script>

<template>
  <div class="flex h-dvh flex-col bg-bg text-text lg:flex-row">
    <!-- Escritorio (lg+): barra lateral fija con marca y pestañas -->
    <aside
      aria-label="Navegación lateral"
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
        <span class="truncate">{{ tab.label }}</span>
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
      aria-label="Navegación principal"
      class="fixed inset-x-4 z-50 flex h-[60px] items-center justify-around gap-1 rounded-full border-[0.5px] border-separator bg-surface p-1 shadow-float backdrop-blur-xl supports-[backdrop-filter]:bg-material lg:hidden"
      style="bottom: calc(env(safe-area-inset-bottom) + 12px)"
    >
      <RouterLink
        v-for="tab in TABS"
        :key="tab.id"
        :to="tab.path"
        :aria-current="isActive(tab) ? 'page' : undefined"
        class="flex h-12 min-w-0 items-center justify-center rounded-full transition-all duration-200 active:opacity-80 focus-visible:ring-2 focus-visible:ring-brand focus-visible:outline-none"
        :class="
          isActive(tab)
            ? 'gap-2 bg-brand-pastel px-4 text-on-brand-pastel'
            : 'size-12 text-hint'
        "
        @click="onTabClick(tab)"
      >
        <component :is="tab.icon" :size="22" :stroke-width="2" aria-hidden="true" />
        <span
          :class="isActive(tab) ? 'truncate text-[13px] font-semibold' : 'sr-only'"
          >{{ tab.label }}</span
        >
      </RouterLink>
    </nav>

    <UiToast />
  </div>
</template>
