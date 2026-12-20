<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { listParcels } from '../api/parcels'
import { describeError } from '../composables/useNotify'
import { STATUS_META, formatDateTime } from '../status'
import { PARCEL_STATUSES, type Parcel, type ParcelStatus } from '../types'
import StatusChip from './StatusChip.vue'

defineProps<{ selectedId: number | null }>()
const emit = defineEmits<{ open: [id: number] }>()

const headers = [
  { title: 'เลขพัสดุ', key: 'tracking_number', sortable: false },
  { title: 'ผู้ส่ง', key: 'sender_name', sortable: false },
  { title: 'ผู้รับ', key: 'receiver_name', sortable: false },
  { title: 'ปลายทาง', key: 'destination', sortable: false },
  { title: 'สถานะ', key: 'status', sortable: false },
  { title: 'อัปเดตล่าสุด', key: 'updated_at', sortable: false },
  { title: '', key: 'actions', sortable: false, align: 'end' as const },
]
const pageSizes = [5, 10, 20, 50]

const filter = ref<ParcelStatus | 'ALL'>('ALL')
const page = ref(1)
const pageSize = ref(10)
const items = ref<Parcel[]>([])
const total = ref(0)
const loading = ref(false)
const loadError = ref('')

let latestRequest = 0
async function load() {
  const requestId = ++latestRequest
  loading.value = true
  loadError.value = ''
  try {
    const status = filter.value === 'ALL' ? undefined : filter.value
    const res = await listParcels({ page: page.value, pageSize: pageSize.value, status })
    if (requestId !== latestRequest) return // a newer filter/page already won
    items.value = res.items
    total.value = res.total
  } catch (err) {
    if (requestId !== latestRequest) return
    loadError.value = describeError(err)
  } finally {
    if (requestId === latestRequest) loading.value = false
  }
}

// A new filter starts again from page 1; both changes land in one load.
watch(filter, () => {
  page.value = 1
})
watch([filter, page, pageSize], load, { immediate: true })

const emptyText = computed(() =>
  filter.value === 'ALL'
    ? 'ยังไม่มีพัสดุ กด "สร้างพัสดุ" เพื่อเพิ่มรายการแรก'
    : `ไม่มีพัสดุสถานะ ${filter.value} (${STATUS_META[filter.value].label})`,
)

defineExpose({ reload: load })
</script>

<template>
  <v-card flat border>
    <div class="toolbar">
      <span class="toolbar-label" id="status-filter-label">กรองตามสถานะ</span>
      <v-chip-group v-model="filter" mandatory selected-class="chip-selected" aria-labelledby="status-filter-label">
        <v-chip value="ALL" size="small" variant="outlined" filter>ทั้งหมด</v-chip>
        <v-chip
          v-for="s in PARCEL_STATUSES"
          :key="s"
          :value="s"
          size="small"
          variant="outlined"
          filter
          :color="STATUS_META[s].color"
        >
          <span class="data">{{ s }}</span>
        </v-chip>
      </v-chip-group>
    </div>

    <v-alert v-if="loadError" type="error" variant="tonal" density="compact" class="mx-4 mb-3">
      โหลดรายการไม่สำเร็จ: {{ loadError }}
      <template #append>
        <v-btn size="small" variant="outlined" @click="load">ลองใหม่</v-btn>
      </template>
    </v-alert>

    <v-data-table-server
      v-model:page="page"
      v-model:items-per-page="pageSize"
      :headers="headers"
      :items="items"
      :items-length="total"
      :items-per-page-options="pageSizes"
      :loading="loading"
      :no-data-text="loadError ? 'โหลดข้อมูลไม่ได้' : emptyText"
      :row-props="({ item }) => ({ class: item.id === selectedId ? 'row-selected' : '' })"
      density="comfortable"
      mobile-breakpoint="sm"
      hover
      class="parcel-table"
      @click:row="(_: Event, { item }: { item: Parcel }) => emit('open', item.id)"
    >
      <template #item.tracking_number="{ item }">
        <span class="data">{{ item.tracking_number }}</span>
      </template>
      <template #item.destination="{ item }">
        <span class="clamp" :title="item.destination">{{ item.destination }}</span>
      </template>
      <template #item.status="{ item }">
        <StatusChip :status="item.status" />
      </template>
      <template #item.updated_at="{ item }">
        <span class="text-medium-emphasis text-no-wrap">{{ formatDateTime(item.updated_at) }}</span>
      </template>
      <template #item.actions="{ item }">
        <v-btn
          size="small"
          variant="text"
          color="primary"
          :aria-label="`จัดการพัสดุ ${item.tracking_number}`"
          @click.stop="emit('open', item.id)"
        >
          จัดการ
        </v-btn>
      </template>
    </v-data-table-server>
  </v-card>
</template>

<style scoped>
.toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 12px;
  padding: 12px 16px 4px;
}
.toolbar-label {
  font-size: 0.875rem;
  color: rgba(0, 0, 0, 0.66);
}
.parcel-table :deep(tbody tr) {
  cursor: pointer;
}
.parcel-table :deep(tr.row-selected) {
  background: #e4ebf6;
}
.clamp {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  max-width: 280px;
}
.parcel-table :deep(th) {
  font-weight: 600 !important;
  white-space: nowrap;
}
</style>
