import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Activity, RefreshCw, Sparkles, Upload, Wrench, X } from 'lucide-react'
import { api, getErrorMessage } from '../api'
import type {
  Asset,
  HealthScore,
  MaintenanceHistory,
  ReadingUploadResult,
  RecommendationResponse,
  SensorReading,
} from '../api'

type DetailTab = 'health' | 'sensors' | 'maintenance'

function defaultLocalDatetime(): string {
  const now = new Date()
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset())
  return now.toISOString().slice(0, 16)
}

export function AssetDetailModal({
  assetId,
  onClose,
  onUpdated,
}: {
  assetId: string
  onClose: () => void
  onUpdated: () => void
}) {
  const [tab, setTab] = useState<DetailTab>('health')
  const [asset, setAsset] = useState<Asset | null>(null)
  const [score, setScore] = useState<HealthScore | null>(null)
  const [recommendation, setRecommendation] = useState<RecommendationResponse | null>(null)
  const [readings, setReadings] = useState<SensorReading[]>([])
  const [history, setHistory] = useState<MaintenanceHistory[]>([])
  const [loading, setLoading] = useState(true)
  const [scoringNow, setScoringNow] = useState(false)
  const [loadingRec, setLoadingRec] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  // Single reading form
  const [timestamp, setTimestamp] = useState(defaultLocalDatetime)
  const [temperature, setTemperature] = useState('45')
  const [vibration, setVibration] = useState('1.5')
  const [pressure, setPressure] = useState('8')
  const [powerDraw, setPowerDraw] = useState('120')
  const [runtimeHours, setRuntimeHours] = useState('')
  const [submittingReading, setSubmittingReading] = useState(false)

  // CSV upload
  const [csvFile, setCsvFile] = useState<File | null>(null)
  const [uploadingCsv, setUploadingCsv] = useState(false)

  // Maintenance log form
  const [workDone, setWorkDone] = useState('')
  const [performedBy, setPerformedBy] = useState('')
  const [notes, setNotes] = useState('')
  const [savingMaint, setSavingMaint] = useState(false)

  async function loadAll() {
    setLoading(true)
    setError('')
    try {
      const [assetRes, scoreRes, recRes, readingRes, maintRes] = await Promise.all([
        api.get<Asset>(`/assets/${assetId}`),
        api.get<HealthScore>(`/assets/${assetId}/score`),
        api.get<RecommendationResponse>(`/assets/${assetId}/recommendation`),
        api.get<SensorReading[]>(`/assets/${assetId}/readings`, { params: { limit: 5000 } }),
        api.get<MaintenanceHistory[]>(`/assets/${assetId}/maintenance`),
      ])
      setAsset(assetRes.data)
      setScore(scoreRes.data)
      setRecommendation(recRes.data)
      setReadings(readingRes.data.slice(-20).reverse())
      setHistory(maintRes.data)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load asset details.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [assetId])

  async function recalculateScore() {
    setScoringNow(true)
    setError('')
    setNotice('')
    try {
      const scoreRes = await api.post<HealthScore>(`/assets/${assetId}/score`)
      setScore(scoreRes.data)
      const recRes = await api.get<RecommendationResponse>(`/assets/${assetId}/recommendation`)
      setRecommendation(recRes.data)
      setNotice('Health score recalculated.')
      onUpdated()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not recalculate score.'))
    } finally {
      setScoringNow(false)
    }
  }

  async function refreshRecommendation() {
    setLoadingRec(true)
    setError('')
    try {
      const recRes = await api.get<RecommendationResponse>(`/assets/${assetId}/recommendation`)
      setRecommendation(recRes.data)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not fetch recommendation.'))
    } finally {
      setLoadingRec(false)
    }
  }

  async function submitReading(event: FormEvent) {
    event.preventDefault()
    setSubmittingReading(true)
    setError('')
    setNotice('')
    try {
      await api.post(`/assets/${assetId}/readings`, {
        timestamp: new Date(timestamp).toISOString(),
        temperature: Number(temperature),
        vibration: Number(vibration),
        pressure: Number(pressure),
        power_draw: Number(powerDraw),
        runtime_hours: runtimeHours.trim() ? Number(runtimeHours) : null,
      })
      setNotice('Sensor reading saved and asset re-scored.')
      await loadAll()
      onUpdated()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save sensor reading.'))
    } finally {
      setSubmittingReading(false)
    }
  }

  async function submitCsv(event: FormEvent) {
    event.preventDefault()
    if (!csvFile) return
    setUploadingCsv(true)
    setError('')
    setNotice('')
    try {
      const formData = new FormData()
      formData.append('file', csvFile)
      const res = await api.post<ReadingUploadResult>(`/assets/${assetId}/readings/csv`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setCsvFile(null)
      setNotice(
        `CSV processed: ${res.data.accepted} accepted, ${res.data.duplicates} duplicates skipped.`,
      )
      await loadAll()
      onUpdated()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to upload CSV readings.'))
    } finally {
      setUploadingCsv(false)
    }
  }

  async function submitMaintenance(event: FormEvent) {
    event.preventDefault()
    setSavingMaint(true)
    setError('')
    setNotice('')
    try {
      await api.post(`/assets/${assetId}/maintenance`, {
        work_done: workDone,
        performed_by: performedBy.trim() || undefined,
        notes: notes.trim() || undefined,
      })
      setWorkDone('')
      setPerformedBy('')
      setNotes('')
      setNotice('Maintenance log saved.')
      const maintRes = await api.get<MaintenanceHistory[]>(`/assets/${assetId}/maintenance`)
      setHistory(maintRes.data)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to log maintenance.'))
    } finally {
      setSavingMaint(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel modal-wide" onClick={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">{asset ? `${asset.asset_type} · ${asset.location}` : 'Asset detail'}</p>
            <h2>{asset?.name ?? 'Loading asset...'}</h2>
            {asset && (
              <span className="modal-subtitle">
                {[asset.make, asset.model, asset.serial_number ? `SN: ${asset.serial_number}` : null]
                  .filter(Boolean)
                  .join(' · ') || 'No hardware metadata'}
              </span>
            )}
          </div>
          <button className="icon-button" onClick={onClose} title="Close">
            <X size={18} />
          </button>
        </div>

        <div className="segmented modal-tabs">
          <button className={tab === 'health' ? 'active' : ''} onClick={() => setTab('health')}>
            Health &amp; AI
          </button>
          <button className={tab === 'sensors' ? 'active' : ''} onClick={() => setTab('sensors')}>
            Sensors ({readings.length})
          </button>
          <button className={tab === 'maintenance' ? 'active' : ''} onClick={() => setTab('maintenance')}>
            Maintenance ({history.length})
          </button>
        </div>

        {error && <p className="form-error modal-alert">{error}</p>}
        {notice && <p className="form-notice modal-alert">{notice}</p>}

        {loading ? (
          <div className="empty-state">Loading asset telemetry and predictions...</div>
        ) : (
          <>
            {tab === 'health' && score && (
              <div className="detail-stack">
                <div className="score-summary-grid">
                  <div className="detail-box">
                    <span>Health score</span>
                    <div className="score-value-row">
                      <strong>{score.health_score ?? '—'}</strong>
                      {score.health_band ? (
                        <span className={`band ${score.health_band.toLowerCase()}`}>{score.health_band}</span>
                      ) : (
                        <span className="status-inactive">{score.data_status}</span>
                      )}
                    </div>
                  </div>
                  <div className="detail-box">
                    <span>7-day failure probability</span>
                    <strong>
                      {score.failure_probability !== null
                        ? `${(score.failure_probability * 100).toFixed(1)}%`
                        : '—'}
                    </strong>
                  </div>
                  <div className="detail-box">
                    <span>Estimated RUL (rough guide)</span>
                    <strong>{score.rul_hours !== null ? `${score.rul_hours} hrs` : 'N/A'}</strong>
                  </div>
                  <div className="detail-box">
                    <span>Data status</span>
                    <strong>{score.is_stale ? 'Stale / missing' : score.data_status}</strong>
                  </div>
                </div>

                <div className="detail-actions-row">
                  <span className="table-subtext">
                    Last scored: {new Date(score.scored_at).toLocaleString()}
                  </span>
                  <button
                    className="secondary-button"
                    disabled={scoringNow}
                    onClick={recalculateScore}
                    type="button"
                  >
                    <RefreshCw size={14} />
                    {scoringNow ? 'Scoring...' : 'Recalculate score'}
                  </button>
                </div>

                <section className="detail-section">
                  <div className="section-heading">
                    <h3>
                      <Activity size={16} /> Top SHAP Risk Reasons
                    </h3>
                  </div>
                  {score.top_reasons.length ? (
                    <div className="reason-list">
                      {score.top_reasons.map((reason) => (
                        <div className="reason-item" key={reason.feature}>
                          <div>
                            <strong>{reason.label}</strong>
                            <span className="table-subtext">{reason.feature}</span>
                          </div>
                          <span
                            className={
                              reason.impact.includes('increases')
                                ? 'priority critical'
                                : 'priority low'
                            }
                          >
                            {reason.impact}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="table-subtext">
                      No SHAP drivers available (at least 72 recent hourly readings are required).
                    </p>
                  )}
                </section>

                <section className="detail-section recommendation-box">
                  <div className="section-heading">
                    <h3>
                      <Sparkles size={16} /> Maintenance Recommendation
                    </h3>
                    <div className="inline-actions">
                      {recommendation && (
                        <span className="status-pill">
                          {recommendation.uses_template ? 'Template fallback' : 'Gemini AI'}
                        </span>
                      )}
                      <button
                        className="secondary-button small"
                        disabled={loadingRec}
                        onClick={refreshRecommendation}
                        type="button"
                      >
                        {loadingRec ? 'Loading...' : 'Refresh'}
                      </button>
                    </div>
                  </div>
                  <p className="recommendation-text">
                    {recommendation?.recommendation || 'No recommendation available.'}
                  </p>
                </section>
              </div>
            )}

            {tab === 'sensors' && (
              <div className="detail-stack">
                <div className="two-col-forms">
                  <form className="detail-section form-stack" onSubmit={submitReading}>
                    <h3>Add Single Sensor Reading</h3>
                    <div className="form-grid-2">
                      <label>
                        Timestamp
                        <input
                          type="datetime-local"
                          value={timestamp}
                          onChange={(e) => setTimestamp(e.target.value)}
                          required
                        />
                      </label>
                      <label>
                        Temperature
                        <input
                          type="number"
                          step="any"
                          value={temperature}
                          onChange={(e) => setTemperature(e.target.value)}
                          required
                        />
                      </label>
                      <label>
                        Vibration
                        <input
                          type="number"
                          step="any"
                          value={vibration}
                          onChange={(e) => setVibration(e.target.value)}
                          required
                        />
                      </label>
                      <label>
                        Pressure
                        <input
                          type="number"
                          step="any"
                          value={pressure}
                          onChange={(e) => setPressure(e.target.value)}
                          required
                        />
                      </label>
                      <label>
                        Power draw
                        <input
                          type="number"
                          step="any"
                          value={powerDraw}
                          onChange={(e) => setPowerDraw(e.target.value)}
                          required
                        />
                      </label>
                      <label>
                        Runtime hours (optional)
                        <input
                          type="number"
                          step="any"
                          value={runtimeHours}
                          onChange={(e) => setRuntimeHours(e.target.value)}
                        />
                      </label>
                    </div>
                    <button className="primary-button compact" disabled={submittingReading} type="submit">
                      {submittingReading ? 'Saving...' : 'Submit Reading & Score'}
                    </button>
                  </form>

                  <form className="detail-section form-stack" onSubmit={submitCsv}>
                    <h3>
                      <Upload size={16} /> Upload Readings CSV
                    </h3>
                    <p className="table-subtext">
                      Required columns: <code>timestamp, temperature, vibration, pressure, power_draw</code>
                    </p>
                    <input
                      type="file"
                      accept=".csv"
                      onChange={(e) => setCsvFile(e.target.files?.[0] ?? null)}
                      required
                    />
                    <button
                      className="secondary-button"
                      disabled={!csvFile || uploadingCsv}
                      type="submit"
                    >
                      {uploadingCsv ? 'Uploading...' : 'Upload CSV'}
                    </button>
                  </form>
                </div>

                <section className="detail-section">
                  <h3>Latest Sensor Readings</h3>
                  {readings.length ? (
                    <div className="mini-table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Timestamp</th>
                            <th>Temp</th>
                            <th>Vibration</th>
                            <th>Pressure</th>
                            <th>Power</th>
                          </tr>
                        </thead>
                        <tbody>
                          {readings.map((r) => (
                            <tr key={r.id}>
                              <td>{new Date(r.timestamp).toLocaleString()}</td>
                              <td>{r.temperature.toFixed(1)}</td>
                              <td>{r.vibration.toFixed(2)}</td>
                              <td>{r.pressure.toFixed(2)}</td>
                              <td>{r.power_draw.toFixed(1)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="empty-state">No sensor readings uploaded yet.</div>
                  )}
                </section>
              </div>
            )}

            {tab === 'maintenance' && (
              <div className="detail-stack">
                <form className="detail-section form-stack" onSubmit={submitMaintenance}>
                  <h3>
                    <Wrench size={16} /> Log Maintenance Entry
                  </h3>
                  <label>
                    Work done
                    <textarea
                      rows={2}
                      value={workDone}
                      onChange={(e) => setWorkDone(e.target.value)}
                      placeholder="Describe inspection or repair performed..."
                      required
                    />
                  </label>
                  <div className="form-grid-2">
                    <label>
                      Performed by (optional)
                      <input
                        value={performedBy}
                        onChange={(e) => setPerformedBy(e.target.value)}
                        placeholder="Technician name"
                      />
                    </label>
                    <label>
                      Notes (optional)
                      <input
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="Follow-up notes"
                      />
                    </label>
                  </div>
                  <button className="primary-button compact" disabled={savingMaint} type="submit">
                    {savingMaint ? 'Saving...' : 'Save Maintenance Log'}
                  </button>
                </form>

                <section className="detail-section">
                  <h3>Maintenance History</h3>
                  {history.length ? (
                    <div className="reason-list">
                      {history.map((item) => (
                        <div className="reason-item" key={item.id}>
                          <div>
                            <strong>{item.work_done}</strong>
                            <span className="table-subtext">
                              {item.performed_by || 'Maintenance team'} ·{' '}
                              {new Date(item.performed_at).toLocaleString()}
                              {item.notes ? ` · ${item.notes}` : ''}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-state">No maintenance history recorded yet.</div>
                  )}
                </section>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
