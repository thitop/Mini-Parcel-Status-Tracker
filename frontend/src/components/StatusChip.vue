<script setup lang="ts">
import { STATUS_META } from '../status'
import type { ParcelStatus } from '../types'

defineProps<{ status: ParcelStatus }>()
</script>

<template>
  <v-chip :color="STATUS_META[status].color" size="small" variant="tonal" label class="status-chip">
    <span class="station-dot" :style="{ borderColor: STATUS_META[status].color }" aria-hidden="true" />
    <span class="data">{{ status }}</span>
  </v-chip>
</template>

<style scoped>
.status-chip {
  font-weight: 500;
}
.station-dot {
  width: 9px;
  height: 9px;
  margin-right: 6px;
  border: 2.5px solid;
  border-radius: 50%;
  background: #fff;
}
</style>
