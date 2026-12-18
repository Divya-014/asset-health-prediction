import { useEffect, useState } from 'react'
import { Shield, UserCheck } from 'lucide-react'
import { api, getErrorMessage } from '../api'
import type { User, UserRole } from '../api'

const ROLES: UserRole[] = ['Admin', 'Maintenance Manager', 'Technician']

export function SettingsPage({
  currentUser,
  onUserUpdated,
}: {
  currentUser: User | null
  onUserUpdated: () => void
}) {
  const [users, setUsers] = useState<User[]>([])
  const [loadingUsers, setLoadingUsers] = useState(false)
  const [savingId, setSavingId] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const isAdmin = currentUser?.role === 'Admin'

  async function loadUsers() {
    if (!isAdmin) return
    setLoadingUsers(true)
    setError('')
    try {
      const res = await api.get<User[]>('/users')
      setUsers(res.data)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load users.'))
    } finally {
      setLoadingUsers(false)
    }
  }

  useEffect(() => {
    loadUsers()
  }, [isAdmin])

  async function changeRole(userId: string, newRole: UserRole) {
    setSavingId(userId)
    setError('')
    setNotice('')
    try {
      const res = await api.patch<User>(`/users/${userId}/role`, { role: newRole })
      setUsers((prev) => prev.map((u) => (u.id === userId ? res.data : u)))
      setNotice(`Updated ${res.data.full_name}'s role to ${res.data.role}.`)
      if (currentUser && userId === currentUser.id) {
        onUserUpdated()
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to change user role.'))
    } finally {
      setSavingId(null)
    }
  }

  return (
    <div className="page-stack">
      <header className="page-header">
        <div>
          <p className="eyebrow">Account &amp; access</p>
          <h1>Settings</h1>
        </div>
      </header>

      <section className="card detail-section">
        <div className="section-heading">
          <h3>
            <UserCheck size={16} /> Signed-in Profile
          </h3>
          {currentUser && <span className="status-pill">{currentUser.role}</span>}
        </div>
        {currentUser ? (
          <div className="score-summary-grid">
            <div className="detail-box">
              <span>Full name</span>
              <strong>{currentUser.full_name}</strong>
            </div>
            <div className="detail-box">
              <span>Email</span>
              <strong>{currentUser.email}</strong>
            </div>
            <div className="detail-box">
              <span>Role</span>
              <strong>{currentUser.role}</strong>
            </div>
            <div className="detail-box">
              <span>User ID</span>
              <strong className="mono-small">{currentUser.id}</strong>
            </div>
          </div>
        ) : (
          <p className="table-subtext">Loading user profile...</p>
        )}
      </section>

      {isAdmin && (
        <section className="card table-card settings-users-card">
          <div className="card-heading padded-heading">
            <div>
              <p className="eyebrow">Administration</p>
              <h2>
                <Shield size={16} /> User Role Management
              </h2>
            </div>
          </div>

          {error && <p className="form-error padded-alert">{error}</p>}
          {notice && <p className="form-notice padded-alert">{notice}</p>}

          {loadingUsers ? (
            <div className="empty-state">Loading users...</div>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Status</th>
                  <th>Role</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id}>
                    <td>
                      <strong>{user.full_name}</strong>
                      <span className="table-subtext mono-small">{user.id}</span>
                    </td>
                    <td>{user.email}</td>
                    <td>
                      <span className={user.is_active ? 'status-active' : 'status-inactive'}>
                        {user.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>
                      <select
                        className="inline-select"
                        value={user.role}
                        disabled={savingId === user.id}
                        onChange={(e) => changeRole(user.id, e.target.value as UserRole)}
                      >
                        {ROLES.map((role) => (
                          <option key={role} value={role}>
                            {role}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </div>
  )
}
