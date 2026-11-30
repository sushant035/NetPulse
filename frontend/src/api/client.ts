const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

export type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
  location?: string | null
}

export type Alert = {
  device_id: string
  message: string
  timestamp: string
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    ...options,
  })

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`
    try {
      const body = await response.json()
      detail = body.detail ?? detail
    } catch {
      // Keep the status-based fallback.
    }
    throw new Error(detail)
  }

  return response.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  listDevices: () => request<Device[]>('/devices'),
  registerDevice: (device: Omit<Device, 'location'>) =>
    request<Device>('/devices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(device),
    }),
  updateStatus: (deviceId: string, status: Device['status']) =>
    request<Device>(`/devices/${encodeURIComponent(deviceId)}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    }),
  listAlerts: () => request<Alert[]>('/alerts'),
}
