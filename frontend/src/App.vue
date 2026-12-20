<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { useDisplay } from 'vuetify'
import CreateParcelForm from './components/CreateParcelForm.vue'
import ParcelDetail from './components/ParcelDetail.vue'
import ParcelTable from './components/ParcelTable.vue'
import { notice } from './composables/useNotify'
import type { Parcel } from './types'

const { lgAndUp } = useDisplay()
const table = ref<InstanceType<typeof ParcelTable> | null>(null)
const panel = ref<HTMLElement | null>(null)
const selectedId = ref<number | null>(null)
const creating = ref(false)

// Below lg the panel sits under the table, so bring it into view.
async function showPanel() {
  await nextTick()
  if (!lgAndUp.value) panel.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function open(id: number) {
  creating.value = false
  selectedId.value = id
  showPanel()
}

function startCreate() {
  creating.value = true
  showPanel()
}

function onCreated(parcel: Parcel) {
  table.value?.reload()
  open(parcel.id)
}
</script>

<template>
  <v-app>
    <v-app-bar color="primary" flat height="60">
      <div class="brand">
        <span class="brand-dot" aria-hidden="true" />
        <h1 class="brand-name">ติดตามพัสดุ</h1>
        <span class="brand-sub">Mini Parcel &amp; Status Tracker</span>
      </div>
      <v-spacer />
      <v-btn variant="flat" color="surface" class="mr-4 text-primary" prepend-icon="mdi-plus" @click="startCreate">
        สร้างพัสดุ
      </v-btn>
    </v-app-bar>

    <v-main>
      <v-container fluid class="page">
        <v-row>
          <v-col cols="12" lg="8">
            <ParcelTable ref="table" :selected-id="creating ? null : selectedId" @open="open" />
          </v-col>
          <v-col cols="12" lg="4">
            <div ref="panel" class="panel">
              <CreateParcelForm v-if="creating" @created="onCreated" @close="creating = false" />
              <ParcelDetail
                v-else-if="selectedId !== null"
                :parcel-id="selectedId"
                @updated="table?.reload()"
                @close="selectedId = null"
              />
              <v-card v-else flat border class="pa-6 text-body-2 text-medium-emphasis">
                เลือกพัสดุจากตาราง (คลิกแถวหรือปุ่ม "จัดการ") เพื่อดูเส้นทางสถานะและเปลี่ยนสถานะ
                หรือกด "สร้างพัสดุ" เพื่อเพิ่มรายการใหม่
              </v-card>
            </div>
          </v-col>
        </v-row>
      </v-container>
    </v-main>

    <v-snackbar v-model="notice.show" :color="notice.color" :timeout="notice.timeout" location="bottom right">
      {{ notice.text }}
      <template #actions>
        <v-btn variant="text" @click="notice.show = false">ปิด</v-btn>
      </template>
    </v-snackbar>
  </v-app>
</template>

<style scoped>
.page {
  max-width: 1600px;
  padding: 24px;
}
.brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding-left: 24px;
}
.brand-dot {
  align-self: center;
  width: 16px;
  height: 16px;
  border: 4px solid #fff;
  border-radius: 50%;
}
.brand-name {
  font-size: 1.25rem;
  font-weight: 600;
  margin: 0;
}
.brand-sub {
  font-size: 0.8125rem;
  opacity: 0.75;
}
@media (max-width: 599px) {
  .brand-sub {
    display: none;
  }
}
.panel {
  position: sticky;
  top: 84px;
  scroll-margin-top: 72px;
}
</style>
