<script setup lang="ts">
import { reactive } from "vue";
import { useRouter } from "vue-router";
import { ExternalLink, Info, Map as MapIcon, Send } from "@lucide/vue";
import { api } from "@/api/client";
import type { PlanDto } from "@/api/types";
import { useAsync } from "@/composables/useAsync";
import { t } from "@/i18n";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import { haptic, openLink } from "@/telegram";

type SendState = "sending" | "sent" | "error";

const router = useRouter();

function goBack(): void {
  const previous: unknown = window.history.state?.back;
  if (typeof previous === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}

const plans = useAsync(() => api.plans());
const sendState = reactive<Record<number, SendState>>({});

async function sendToChat(plan: PlanDto): Promise<void> {
  sendState[plan.index] = "sending";
  try {
    await api.sendPlan(plan.index);
    sendState[plan.index] = "sent";
    haptic("success");
  } catch {
    sendState[plan.index] = "error";
    haptic("error");
  }
}
</script>

<template>
  <section class="flex flex-col gap-6 pb-6">
    <PageHeader :title="t('plans.title')" back @back="goBack" />

    <div class="flex flex-col gap-6 px-4 md:px-6">
      <UiCard variant="inset" class="flex items-start gap-3">
        <Info :size="20" aria-hidden="true" class="mt-0.5 shrink-0 text-brand" />
        <p class="text-sm text-text">{{ t("plans.hint") }}</p>
      </UiCard>

      <SkeletonList v-if="plans.loading.value && !plans.data.value" :rows="3" />

      <StateViews
        v-else-if="plans.error.value"
        :kind="plans.notStarted.value ? 'not-started' : 'error'"
        @retry="plans.run"
      />

      <StateViews
        v-else-if="plans.data.value && plans.data.value.length === 0"
        kind="empty"
        :message="t('plans.empty')"
        class="py-10 text-center"
      />

      <ListGroup v-else-if="plans.data.value">
        <template v-for="plan in plans.data.value" :key="plan.index">
          <ListRow
            v-if="plan.kind === 'image'"
            :to="`/planos/${plan.index}`"
            :title="plan.name"
            chevron
          >
            <template #leading>
              <MapIcon :size="24" aria-hidden="true" class="shrink-0 text-brand" />
            </template>
          </ListRow>

          <li v-else class="flex flex-col">
            <div class="flex min-h-14 items-center gap-3">
              <button
                type="button"
                class="flex min-h-14 min-w-0 flex-1 items-center gap-3 px-4 py-3 text-left active:opacity-80 transition-opacity duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand motion-reduce:transition-none"
                :disabled="sendState[plan.index] === 'sending'"
                :aria-label="t('plans.sendAria', { name: plan.name })"
                @click="sendToChat(plan)"
              >
                <MapIcon :size="24" aria-hidden="true" class="shrink-0 text-brand" />
                <span class="flex min-w-0 flex-1 flex-col">
                  <span class="font-semibold break-words text-text">{{ plan.name }}</span>
                  <span class="text-xs text-hint">{{ t("plans.pdfHint") }}</span>
                  <span
                    v-if="sendState[plan.index] === 'sending'"
                    class="text-xs text-hint"
                  >{{ t("plans.sending") }}</span>
                  <span
                    v-else-if="sendState[plan.index] === 'sent'"
                    class="text-xs text-success"
                  >{{ t("plans.sent") }}</span>
                </span>
                <Send :size="16" aria-hidden="true" class="shrink-0 text-hint" />
              </button>

              <button
                v-if="plan.directUrl"
                type="button"
                class="mr-2 flex size-11 shrink-0 items-center justify-center rounded-[14px] text-hint active:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                :aria-label="t('plans.openAria', { name: plan.name })"
                @click="openLink(plan.directUrl)"
              >
                <ExternalLink :size="20" aria-hidden="true" />
              </button>
            </div>

            <p
              v-if="sendState[plan.index] === 'error'"
              class="px-4 pb-3 text-sm text-danger"
              role="alert"
            >
              {{ t("plans.sendError") }}
            </p>
          </li>
        </template>
      </ListGroup>
    </div>
  </section>
</template>
