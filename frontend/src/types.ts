// Mirrors backend/app/schemas.py
export const PARCEL_STATUSES = ['PENDING', 'PACKED', 'SHIPPED', 'DELIVERED', 'CANCELLED'] as const
export type ParcelStatus = (typeof PARCEL_STATUSES)[number]

export interface Parcel {
  id: number
  tracking_number: string
  sender_name: string
  receiver_name: string
  destination: string
  status: ParcelStatus
  created_at: string
  updated_at: string
  allowed_next_statuses: ParcelStatus[]
}

export interface ParcelListResponse {
  items: Parcel[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface ParcelCreateInput {
  sender_name: string
  receiver_name: string
  destination: string
}
