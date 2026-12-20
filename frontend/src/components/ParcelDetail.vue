<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ApiError } from '../api/client'
import { getParcel, updateParcelStatus } from '../api/parcels'
import { describeError, useNotify } from '../composables/useNotify'
import { STATUS_META, formatDateTime } from '../status'
import type { Parcel, ParcelStatus } from '../types'
import StatusLine from './StatusLine.vue'

const props = defineProps<{ parcelId: number }>()
const emit = defineEmits<{ updated: [parcel: Parcel]; close: [] }>()
const notify = useNotify()

const parcel = ref<Parcel | null>(null)
const loading = ref(false)
const loadError = ref('')
const moving = ref<ParcelStatus | null>(null)
const confirmingCancel = ref(false)

const forward = computed(() => parcel.value?.allowed_next_statuses.filter((s) => s !== 'CANCELLED') ?? [])
const canCancel = computed(() => parcel.value?.allowed_next_statuses.includes('CANCELLED') ?? false)

async function load() {
  const id = props.parcelId
  loading.value = true
  loadError.value = ''
  try {
    const fresh = await getParcel(id)
    if (id === props.parcelId) parcel.value = fresh // ignore a reply for a parcel we already left
  } catch (err) {
    if (id === props.parcelId) loadError.value = describeError(err)
  } finally {
    if (id === props.parcelId) loading.value = false
  }
}

watch(
  () => props.parcelId,
  () => {
    parcel.value = null
    confirmingCancel.value = false
    load()
  },
  { immediate: true },
)

async function move(target: ParcelStatus) {
  moving.value = target
  try {
    const updated = await updateParcelStatus(props.parcelId, target)
    parcel.value = updated
    notify.success(`เปลี่ยนสถานะ ${updated.tracking_number} เป็น ${target} แล้ว`)
    emit('updated', updated)
  } catch (err) {
    notify.error(err)
    if (err instanceof ApiError && err.status === 409) {
      // Someone else moved it first: show where it really is now.
      await load()
      if (parcel.value) emit('updated', parcel.value)
    }
  } finally {
    moving.value = null
    confirmingCancel.value = false
  }
}
</script>

<template>
  <v-card flat border :loading="loading && !!parcel">
    <v-card-item>
      <v-card-subtitle>รายละเอียดพัสดุ #{{ parcelId }}</v-card-subtitle>
      <v-card-title as="h2" class="data tracking">{{ parcel?.tracking_number ?? '' }}</v-card-title>
      <template #append>
        <v-btn icon="mdi-close" variant="text" size="small" aria-label="ปิดรายละเอียด" @click="emit('close')" />
      </template>
    </v-card-item>

    <v-card-text v-if="loadError && !parcel">
      <v-alert type="error" variant="tonal" density="compact">
        โหลดรายละเอียดไม่สำเร็จ: {{ loadError }}
        <template #append>
          <v-btn size="small" variant="outlined" @click="load">ลองใหม่</v-btn>
        </template>
      </v-alert>
    </v-card-text>

    <v-card-text v-else-if="!parcel">
      <v-skeleton-loader type="heading, paragraph, paragraph" boilerplate />
    </v-card-text>

    <template v-else>
      <v-card-text>
        <StatusLine :status="parcel.status" :allowed="parcel.allowed_next_statuses" />
      </v-card-text>

      <v-card-text class="pt-0">
        <h3 class="section-label">เปลี่ยนสถานะ</h3>
        <p v-if="!parcel.allowed_next_statuses.length" class="text-body-2 text-medium-emphasis">
          พัสดุนี้อยู่ในสถานะสุดท้ายแล้ว ({{ parcel.status }}) จึงเปลี่ยนสถานะไม่ได้อีก
        </p>

        <div v-else-if="confirmingCancel" class="confirm" role="alertdialog" aria-labelledby="confirm-cancel-text">
          <p id="confirm-cancel-text" class="text-body-2 mb-3">
            ยืนยันยกเลิกพัสดุ <span class="data">{{ parcel.tracking_number }}</span>? CANCELLED เป็นสถานะสุดท้าย
            เปลี่ยนกลับไม่ได้
          </p>
          <div class="d-flex flex-wrap ga-2">
            <v-btn color="error" variant="flat" :loading="moving === 'CANCELLED'" @click="move('CANCELLED')">
              ยืนยันยกเลิกพัสดุ
            </v-btn>
            <v-btn variant="text" :disabled="!!moving" @click="confirmingCancel = false">ไม่ยกเลิก</v-btn>
          </div>
        </div>

        <div v-else class="d-flex flex-wrap ga-2">
          <v-btn
            v-for="s in forward"
            :key="s"
            color="primary"
            variant="flat"
            append-icon="mdi-arrow-right"
            :loading="moving === s"
            :disabled="!!moving && moving !== s"
            @click="move(s)"
          >
            ไป <span class="data mx-1">{{ s }}</span> · {{ STATUS_META[s].label }}
          </v-btn>
          <v-btn v-if="canCancel" color="error" variant="outlined" :disabled="!!moving" @click="confirmingCancel = true">
            ยกเลิกพัสดุ
          </v-btn>
        </div>
      </v-card-text>

      <v-divider />

      <v-card-text>
        <dl class="facts">
          <dt>ผู้ส่ง</dt>
          <dd>{{ parcel.sender_name }}</dd>
          <dt>ผู้รับ</dt>
          <dd>{{ parcel.receiver_name }}</dd>
          <dt>ปลายทาง</dt>
          <dd>{{ parcel.destination }}</dd>
          <dt>สร้างเมื่อ</dt>
          <dd class="data">{{ formatDateTime(parcel.created_at) }}</dd>
          <dt>อัปเดตล่าสุด</dt>
          <dd class="data">{{ formatDateTime(parcel.updated_at) }}</dd>
        </dl>
      </v-card-text>
    </template>
  </v-card>
</template>

<style scoped>
.tracking {
  font-size: 1.375rem;
  font-weight: 500;
}
.section-label {
  font-size: 0.875rem;
  font-weight: 600;
  margin: 8px 0 8px;
  color: rgba(0, 0, 0, 0.66);
}
.confirm {
  padding: 12px;
  border: 1px solid rgba(185, 28, 28, 0.4);
  border-radius: 4px;
  background: #fdf2f2;
}
.facts {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 8px 16px;
  margin: 0;
}
.facts dt {
  color: rgba(0, 0, 0, 0.6);
  font-size: 0.875rem;
}
.facts dd {
  margin: 0;
  overflow-wrap: anywhere;
}
</style>
