<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ExternalLink, Send } from "@lucide/vue";
import { api } from "@/api/client";
import { useAsync } from "@/composables/useAsync";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiButton from "@/components/ui/UiButton.vue";
import UiCard from "@/components/ui/UiCard.vue";
import PlanViewer from "@/components/PlanViewer.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import { haptic, openLink } from "@/telegram";

type SendState = "idle" | "sending" | "sent" | "error";

const route = useRoute();
const router = useRouter();

const idx = computed(() => Number(route.params.idx));
const validIdx = computed(() => Number.isInteger(idx.value) && idx.value >= 0);

function goBack(): void {
  const previous: unknown = window.history.state?.back;
  if (typeof previous === "string") {
    router.back();
  } else {
    void router.push("/planos");
  }
}

const plans = useAsync(() => api.plans());
const plan = computed(() => plans.data.value?.find((p) => p.index === idx.value) ?? null);

const image = useAsync(() => api.planBlob(idx.value), { immediate: false });

const objectUrl = shallowRef<string | null>(null);
const size = shallowRef<{ width: number; height: number } | null>(null);
const decodeFailed = ref(false);

function revokeUrl(): void {
  if (objectUrl.value !== null) URL.revokeObjectURL(objectUrl.value);
  objectUrl.value = null;
}

watch(image.data, (blob) => {
  revokeUrl();
  size.value = null;
  decodeFailed.value = false;
  if (!blob) return;
  const url = URL.createObjectURL(blob);
  objectUrl.value = url;
  const probe = new Image();
  probe.onload = () => {
    if (objectUrl.value !== url) return;
    size.value = { width: probe.naturalWidth, height: probe.naturalHeight };
  };
  probe.onerror = () => {
    if (objectUrl.value === url) decodeFailed.value = true;
  };
  probe.src = url;
});

// Carga el blob solo para planos de imagen; los PDF no se visualizan.
watch(
  () => [validIdx.value, plan.value?.kind] as const,
  ([valid, kind]) => {
    if (valid && kind === "image") void image.run();
  },
  { immediate: true },
);

const sendState = ref<SendState>("idle");

async function sendToChat(): Promise<void> {
  sendState.value = "sending";
  try {
    await api.sendPlan(idx.value);
    sendState.value = "sent";
    haptic("success");
  } catch {
    sendState.value = "error";
    haptic("error");
  }
}

function retry(): void {
  if (plans.error.value) {
    void plans.run();
  } else {
    void image.run();
  }
}

onBeforeUnmount(() => {
  revokeUrl();
});
</script>

<template>
  <section class="flex flex-col">
    <PageHeader
      mode="nav"
      back
      :title="plan?.name ?? 'Plano'"
      @back="goBack"
    />

    <div class="h-[calc(100dvh-44px)] overflow-hidden">
      <StateViews
        v-if="!validIdx"
        kind="empty"
        message="Plano no válido"
        class="py-10"
      />

      <SkeletonList v-else-if="plans.loading.value && !plans.data.value" :rows="1" />

      <StateViews
        v-else-if="plans.error.value"
        :kind="plans.notStarted.value ? 'not-started' : 'error'"
        @retry="retry"
      />

      <StateViews
        v-else-if="plans.data.value && !plan"
        kind="empty"
        message="Este plano ya no existe"
        class="py-10"
      />

      <div v-else-if="plan?.kind === 'pdf'" class="flex flex-col gap-4 px-4 py-6">
        <UiCard variant="inset" class="flex flex-col gap-3">
          <p class="text-sm text-text">
            Los planos en PDF no se visualizan aquí. Envíalo al chat o ábrelo en el navegador.
          </p>
          <UiButton
            block
            :loading="sendState === 'sending'"
            aria-label="Enviar el plano al chat"
            @click="sendToChat"
          >
            <template #icon>
              <Send :size="18" aria-hidden="true" />
            </template>
            {{ sendState === "sent" ? "Enviado ✓" : "Enviar al chat" }}
          </UiButton>
          <UiButton
            v-if="plan.directUrl"
            block
            variant="secondary"
            aria-label="Abrir el enlace del plano"
            @click="openLink(plan.directUrl)"
          >
            <template #icon>
              <ExternalLink :size="18" aria-hidden="true" />
            </template>
            Abrir enlace
          </UiButton>
          <p v-if="sendState === 'error'" class="text-sm text-danger" role="alert">
            No se pudo enviar el plano
          </p>
        </UiCard>
      </div>

      <StateViews
        v-else-if="image.error.value"
        :kind="image.notStarted.value ? 'not-started' : 'error'"
        @retry="retry"
      />

      <StateViews
        v-else-if="decodeFailed"
        kind="error"
        message="No se pudo mostrar el plano."
        @retry="retry"
      />

      <PlanViewer
        v-else-if="objectUrl && size && plan"
        :key="objectUrl"
        :src="objectUrl"
        :width="size.width"
        :height="size.height"
        :alt="`Plano ${plan.name}`"
        class="h-full"
      />

      <SkeletonList v-else :rows="1" />
    </div>
  </section>
</template>
