<script setup lang="ts">
import { computed } from 'vue'
import { MAIN_LINE, STATUS_META } from '../status'
import type { ParcelStatus } from '../types'

// The status rules drawn as a transit line: four stations, plus the CANCELLED branch.
// Whether the branch is open comes from the API, so a rule change in the backend shows here too.
const props = defineProps<{ status: ParcelStatus; allowed: ParcelStatus[] }>()

const cancelled = computed(() => props.status === 'CANCELLED')
const current = computed(() => MAIN_LINE.indexOf(props.status)) // -1 when cancelled
const branchOpen = computed(() => props.allowed.includes('CANCELLED'))

function stationState(index: number) {
  if (cancelled.value) return 'dimmed'
  if (index < current.value) return 'passed'
  return index === current.value ? 'current' : 'ahead'
}
</script>

<template>
  <div class="status-line">
    <ol class="stations" aria-label="เส้นทางสถานะพัสดุ">
      <li
        v-for="(s, i) in MAIN_LINE"
        :key="s"
        :class="['station', stationState(i)]"
        :style="{ '--c': STATUS_META[s].color }"
        :aria-current="s === status ? 'step' : undefined"
      >
        <span class="dot" aria-hidden="true" />
        <span class="code data">{{ s }}</span>
        <span class="label">{{ STATUS_META[s].label }}</span>
      </li>
    </ol>

    <div :class="['branch', { open: branchOpen, taken: cancelled }]" :style="{ '--c': STATUS_META.CANCELLED.color }">
      <span class="dot" aria-hidden="true" />
      <span class="code data">CANCELLED</span>
      <span class="label">
        <template v-if="cancelled">ยกเลิกแล้ว (สถานะสุดท้าย)</template>
        <template v-else-if="branchOpen">ทางแยก: ยกเลิกได้จากสถานะปัจจุบัน</template>
        <template v-else>ยกเลิกไม่ได้จากสถานะ {{ status }}</template>
      </span>
    </div>
  </div>
</template>

<style scoped>
.stations {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  list-style: none;
  padding: 0;
  margin: 0;
}
.station {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 2px;
  --track: #c9d0da;
}
/* Track segment arriving at this station from the previous one. */
.station + .station::before {
  content: '';
  position: absolute;
  top: 8px;
  right: 50%;
  width: 100%;
  height: 4px;
  background: var(--track);
  z-index: 0;
}
.station.passed::before,
.station.current::before {
  --track: var(--c);
}
.dot {
  position: relative;
  z-index: 1;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 4px solid var(--track);
  background: #fff;
}
.passed .dot {
  border-color: var(--c);
  background: var(--c);
}
.current .dot {
  border-color: var(--c);
  border-width: 6px;
}
.code {
  margin-top: 6px;
  font-size: 0.75rem;
  font-weight: 500;
  color: rgba(0, 0, 0, 0.5);
}
.passed .code,
.current .code {
  color: var(--c);
}
.current .code {
  font-weight: 700;
}
.label {
  font-size: 0.8125rem;
  color: rgba(0, 0, 0, 0.66);
}
.current .label {
  color: rgba(0, 0, 0, 0.87);
  font-weight: 600;
}
.dimmed {
  opacity: 0.45;
}

/* The CANCELLED branch hangs under the first two stations. */
.branch {
  display: grid;
  grid-template-columns: 20px auto;
  align-items: center;
  column-gap: 8px;
  margin: 14px 0 0 calc(12.5% - 10px);
  padding-left: 0;
  color: rgba(0, 0, 0, 0.5);
  --track: #c9d0da;
}
.branch .dot {
  grid-row: span 2;
}
.branch .code {
  margin: 0;
}
.branch .label {
  grid-column: 2;
}
.branch.open .dot {
  border-color: var(--c);
  border-style: dashed;
}
.branch.open .code {
  color: var(--c);
}
.branch.taken .dot {
  border-color: var(--c);
  border-width: 6px;
}
.branch.taken .code {
  color: var(--c);
  font-weight: 700;
}
.branch.taken .label {
  color: rgba(0, 0, 0, 0.87);
  font-weight: 600;
}
</style>
