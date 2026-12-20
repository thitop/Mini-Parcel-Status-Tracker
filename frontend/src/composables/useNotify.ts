import { reactive } from 'vue'
import { ApiError } from '../api/client'

const FIELD_LABELS: Record<string, string> = {
  sender_name: 'ผู้ส่ง',
  receiver_name: 'ผู้รับ',
  destination: 'ปลายทาง',
  status: 'สถานะ',
  page: 'หน้า',
  page_size: 'จำนวนต่อหน้า',
}

/** Thai message for any error the API layer can throw. */
export function describeError(err: unknown): string {
  if (!(err instanceof ApiError)) return 'เกิดข้อผิดพลาดที่ไม่คาดคิด กรุณาลองใหม่'
  switch (err.code) {
    case 'NETWORK_ERROR':
    case 'SERVER_UNAVAILABLE':
      return 'เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ ตรวจสอบว่า backend ทำงานอยู่ แล้วลองใหม่'
    case 'VALIDATION_ERROR': {
      const fields = err.details.map((d) => {
        const name = d.field.split('.').pop() ?? d.field
        return FIELD_LABELS[name] ?? name
      })
      return fields.length ? `ข้อมูลไม่ถูกต้อง: ${fields.join(', ')}` : 'ข้อมูลไม่ถูกต้อง'
    }
    case 'PARCEL_NOT_FOUND':
      return 'ไม่พบพัสดุนี้'
    case 'INVALID_STATUS_TRANSITION':
      return `เปลี่ยนสถานะไม่ได้: ${err.message}`
    case 'TRACKING_NUMBER_GENERATION_FAILED':
      return 'สร้างเลขพัสดุไม่สำเร็จ กรุณาลองใหม่'
    default:
      return err.message
  }
}

// One snackbar for the whole app.
export const notice = reactive({ show: false, text: '', color: 'success', timeout: 4000 })

export function useNotify() {
  return {
    success(text: string) {
      Object.assign(notice, { show: true, text, color: 'success', timeout: 4000 })
    },
    error(err: unknown) {
      Object.assign(notice, { show: true, text: describeError(err), color: 'error', timeout: 7000 })
    },
  }
}
