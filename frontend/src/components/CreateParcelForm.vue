<script setup lang="ts">
import { reactive, ref } from 'vue'
import { createParcel } from '../api/parcels'
import { useNotify } from '../composables/useNotify'
import type { Parcel } from '../types'

const emit = defineEmits<{ created: [parcel: Parcel]; close: [] }>()
const notify = useNotify()

const form = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null)
const input = reactive({ sender_name: '', receiver_name: '', destination: '' })
const saving = ref(false)

// Same limits as the API (backend/app/schemas.py); the API still validates.
const required = (label: string) => (v: string) => !!v?.trim() || `กรุณากรอก${label}`
const maxLength = (n: number) => (v: string) => (v?.trim().length ?? 0) <= n || `ยาวได้ไม่เกิน ${n} ตัวอักษร`

async function submit() {
  if (!(await form.value?.validate())?.valid) return
  saving.value = true
  try {
    const parcel = await createParcel(input)
    notify.success(`สร้างพัสดุ ${parcel.tracking_number} แล้ว`)
    Object.assign(input, { sender_name: '', receiver_name: '', destination: '' })
    emit('created', parcel)
  } catch (err) {
    notify.error(err) // keep the form open with what the user typed
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <v-card flat border>
    <v-card-item>
      <v-card-title as="h2" class="panel-title">สร้างพัสดุใหม่</v-card-title>
      <v-card-subtitle>สถานะเริ่มต้นเป็น PENDING และระบบสร้างเลขพัสดุให้อัตโนมัติ</v-card-subtitle>
      <template #append>
        <v-btn icon="mdi-close" variant="text" size="small" aria-label="ปิดฟอร์ม" @click="emit('close')" />
      </template>
    </v-card-item>
    <v-card-text>
      <v-form ref="form" :disabled="saving" @submit.prevent="submit">
        <v-text-field
          v-model="input.sender_name"
          label="ผู้ส่ง"
          :rules="[required('ชื่อผู้ส่ง'), maxLength(255)]"
          autofocus
        />
        <v-text-field v-model="input.receiver_name" label="ผู้รับ" :rules="[required('ชื่อผู้รับ'), maxLength(255)]" />
        <v-textarea
          v-model="input.destination"
          label="ปลายทาง"
          rows="2"
          auto-grow
          :rules="[required('ปลายทาง'), maxLength(500)]"
        />
        <div class="d-flex ga-2 justify-end">
          <v-btn variant="text" @click="emit('close')">ปิด</v-btn>
          <v-btn type="submit" color="primary" variant="flat" :loading="saving">บันทึก</v-btn>
        </div>
      </v-form>
    </v-card-text>
  </v-card>
</template>
