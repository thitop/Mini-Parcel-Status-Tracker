import type { ParcelStatus } from './types'

// Each status is a station with its own line colour; the colours are only used for status.
export const STATUS_META: Record<ParcelStatus, { label: string; color: string }> = {
  PENDING: { label: 'รอดำเนินการ', color: '#5b6472' },
  PACKED: { label: 'แพ็กแล้ว', color: '#1f5fbf' },
  SHIPPED: { label: 'กำลังจัดส่ง', color: '#b45309' },
  DELIVERED: { label: 'ส่งถึงแล้ว', color: '#15803d' },
  CANCELLED: { label: 'ยกเลิก', color: '#b91c1c' },
}

// The main line, in order. CANCELLED is a branch off it, not a station on it.
export const MAIN_LINE: ParcelStatus[] = ['PENDING', 'PACKED', 'SHIPPED', 'DELIVERED']

const dateTime = new Intl.DateTimeFormat('th-TH', { dateStyle: 'medium', timeStyle: 'short' })
export const formatDateTime = (iso: string) => dateTime.format(new Date(iso))
