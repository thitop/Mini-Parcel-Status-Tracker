import type { Parcel, ParcelCreateInput, ParcelListResponse, ParcelStatus } from '../types'
import { request } from './client'

export function listParcels(params: { page: number; pageSize: number; status?: ParcelStatus }) {
  const query = new URLSearchParams({ page: String(params.page), page_size: String(params.pageSize) })
  if (params.status) query.set('status', params.status)
  return request<ParcelListResponse>(`/parcels?${query}`)
}

export function getParcel(id: number) {
  return request<Parcel>(`/parcels/${id}`)
}

export function createParcel(input: ParcelCreateInput) {
  return request<Parcel>('/parcels', { method: 'POST', body: JSON.stringify(input) })
}

export function updateParcelStatus(id: number, status: ParcelStatus) {
  return request<Parcel>(`/parcels/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) })
}
