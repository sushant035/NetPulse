import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'
import { api, type Alert, type Device } from './api/client'

const emptyForm = {
  device_id: '',
  name: '',
  device_type: 'router' as Device['device_type'],
  ip_address: '',
  status: 'online' as Device['status'],
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [health, setHealth] = useState<'checking' | 'ok' | 'offline'>('checking')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState(emptyForm)

  async function refresh() {
    setLoading(true)
    setError('')
    try {
      const [healthResult, deviceResult, alertResult] = await Promise.all([
        api.health(),
        api.listDevices(),
        api.listAlerts(),
      ])
      setHealth(healthResult.status === 'ok' ? 'ok' : 'offline')
      setDevices(deviceResult)
      setAlerts(alertResult)
    } catch (caught) {
      setHealth('offline')
      setError(caught instanceof Error ? caught.message : 'Unable to reach NetPulse')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refresh()
  }, [])

  async function register(event: FormEvent) {
    event.preventDefault()
    setError('')
    try {
      await api.registerDevice(form)
      setForm(emptyForm)
      await refresh()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to register device')
    }
  }

  async function setStatus(device: Device, status: Device['status']) {
    setError('')
    try {
      await api.updateStatus(device.device_id, status)
      await refresh()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to update status')
    }
  }

  const onlineCount = devices.filter((device) => device.status === 'online').length

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">N</span>
          <span>NetPulse</span>
        </div>
        <div className={`health health-${health}`}>
          <span className="health-dot" />
          {health === 'checking' ? 'Checking API' : health === 'ok' ? 'API online' : 'API offline'}
        </div>
      </header>

      <section className="content">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Operations overview</p>
            <h1>Device monitoring</h1>
          </div>
          <button className="secondary-button" type="button" onClick={() => void refresh()}>
            Refresh
          </button>
        </div>

        {error && <div className="error-banner" role="alert">{error}</div>}

        <div className="metrics">
          <article><span>Registered</span><strong>{devices.length}</strong></article>
          <article><span>Online</span><strong>{onlineCount}</strong></article>
          <article><span>Offline</span><strong>{devices.length - onlineCount}</strong></article>
          <article><span>Alerts</span><strong>{alerts.length}</strong></article>
        </div>

        <div className="workspace">
          <section className="panel devices-panel">
            <div className="panel-heading">
              <h2>Devices</h2>
              <span>{devices.length} total</span>
            </div>

            {loading ? (
              <div className="empty-state">Loading devices…</div>
            ) : devices.length === 0 ? (
              <div className="empty-state">No devices registered</div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Device</th><th>Type</th><th>IP address</th><th>Status</th><th /></tr></thead>
                  <tbody>
                    {devices.map((device) => (
                      <tr key={device.device_id}>
                        <td><strong>{device.name}</strong><span>{device.device_id}</span></td>
                        <td>{device.device_type}</td>
                        <td className="mono">{device.ip_address}</td>
                        <td><span className={`status status-${device.status}`}>{device.status}</span></td>
                        <td>
                          <button
                            className="status-button"
                            type="button"
                            onClick={() => void setStatus(device, device.status === 'online' ? 'offline' : 'online')}
                          >
                            Set {device.status === 'online' ? 'offline' : 'online'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <aside className="panel register-panel">
            <div className="panel-heading"><h2>Register device</h2></div>
            <form onSubmit={register}>
              <label>Device ID<input required value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} placeholder="RTR-101" /></label>
              <label>Name<input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Branch Router" /></label>
              <label>Type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as Device['device_type'] })}><option>router</option><option>switch</option><option>server</option></select></label>
              <label>IP address<input required value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="192.168.10.1" /></label>
              <label>Status<select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as Device['status'] })}><option>online</option><option>offline</option></select></label>
              <button className="primary-button" type="submit">Register device</button>
            </form>
          </aside>
        </div>

        <section className="panel alerts-panel">
          <div className="panel-heading"><h2>Recent alerts</h2><span>{alerts.length} total</span></div>
          {alerts.length === 0 ? <div className="empty-state">No alerts recorded</div> : (
            <div className="alert-list">
              {[...alerts].reverse().map((alert, index) => (
                <article key={`${alert.device_id}-${alert.timestamp}-${index}`}>
                  <span className="alert-mark">!</span>
                  <div><strong>{alert.device_id}</strong><p>{alert.message}</p></div>
                  <time>{new Date(alert.timestamp).toLocaleString()}</time>
                </article>
              ))}
            </div>
          )}
        </section>
      </section>
    </main>
  )
}

export default App
