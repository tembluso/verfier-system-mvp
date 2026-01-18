import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import {
  Bell,
  AlertTriangle,
  Check,
  Trash2,
  Filter,
  BellOff,
} from 'lucide-react'

interface Alert {
  id: number
  alert_type: string
  message: string
  is_read: boolean
  created_at: string
  content_id: number | null
  content?: {
    id: number
    title: string
    vscore: number
  }
}

interface Notification {
  id: number
  title: string
  message: string
  notification_type: string
  is_read: boolean
  created_at: string
}

export default function Alerts() {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState<'alerts' | 'notifications'>('alerts')
  const [showUnreadOnly, setShowUnreadOnly] = useState(false)

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const [alertsRes, notificationsRes] = await Promise.all([
        api.get('/api/workflow/alerts'),
        api.get('/api/workflow/notifications'),
      ])
      setAlerts(alertsRes.data)
      setNotifications(notificationsRes.data)
    } catch (error) {
      console.error('Error fetching data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleMarkAlertRead = async (alertId: number) => {
    try {
      await api.put(`/api/workflow/alerts/${alertId}/read`)
      setAlerts(alerts.map((a) => (a.id === alertId ? { ...a, is_read: true } : a)))
    } catch (error) {
      console.error('Error marking alert read:', error)
    }
  }

  const handleMarkNotificationRead = async (notificationId: number) => {
    try {
      await api.put(`/api/workflow/notifications/${notificationId}/read`)
      setNotifications(
        notifications.map((n) =>
          n.id === notificationId ? { ...n, is_read: true } : n
        )
      )
    } catch (error) {
      console.error('Error marking notification read:', error)
    }
  }

  const handleMarkAllRead = async () => {
    try {
      if (activeTab === 'alerts') {
        await Promise.all(
          alerts.filter((a) => !a.is_read).map((a) => api.put(`/api/workflow/alerts/${a.id}/read`))
        )
        setAlerts(alerts.map((a) => ({ ...a, is_read: true })))
      } else {
        await Promise.all(
          notifications
            .filter((n) => !n.is_read)
            .map((n) => api.put(`/api/workflow/notifications/${n.id}/read`))
        )
        setNotifications(notifications.map((n) => ({ ...n, is_read: true })))
      }
    } catch (error) {
      console.error('Error marking all read:', error)
    }
  }

  const getAlertTypeColor = (type: string) => {
    switch (type) {
      case 'high_vscore':
        return 'bg-red-100 text-red-700'
      case 'bot_detected':
        return 'bg-yellow-100 text-yellow-700'
      case 'viral_content':
        return 'bg-orange-100 text-orange-700'
      default:
        return 'bg-blue-100 text-blue-700'
    }
  }

  const getNotificationTypeColor = (type: string) => {
    switch (type) {
      case 'assignment':
        return 'bg-blue-100 text-blue-700'
      case 'case_update':
        return 'bg-purple-100 text-purple-700'
      case 'system':
        return 'bg-gray-100 text-gray-700'
      default:
        return 'bg-gray-100 text-gray-700'
    }
  }

  const filteredAlerts = showUnreadOnly ? alerts.filter((a) => !a.is_read) : alerts
  const filteredNotifications = showUnreadOnly
    ? notifications.filter((n) => !n.is_read)
    : notifications

  const unreadAlertsCount = alerts.filter((a) => !a.is_read).length
  const unreadNotificationsCount = notifications.filter((n) => !n.is_read).length

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Alerts & Notifications</h1>
        <button
          onClick={handleMarkAllRead}
          className="flex items-center px-4 py-2 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <Check className="h-4 w-4 mr-2" />
          Mark all as read
        </button>
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <div className="border-b border-gray-200">
          <div className="flex items-center justify-between px-4">
            <div className="flex">
              <button
                onClick={() => setActiveTab('alerts')}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'alerts'
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                <span className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" />
                  Alerts
                  {unreadAlertsCount > 0 && (
                    <span className="px-2 py-0.5 bg-red-100 text-red-700 rounded-full text-xs">
                      {unreadAlertsCount}
                    </span>
                  )}
                </span>
              </button>
              <button
                onClick={() => setActiveTab('notifications')}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'notifications'
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                <span className="flex items-center gap-2">
                  <Bell className="h-4 w-4" />
                  Notifications
                  {unreadNotificationsCount > 0 && (
                    <span className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs">
                      {unreadNotificationsCount}
                    </span>
                  )}
                </span>
              </button>
            </div>

            <label className="flex items-center gap-2 text-sm text-gray-600">
              <input
                type="checkbox"
                checked={showUnreadOnly}
                onChange={(e) => setShowUnreadOnly(e.target.checked)}
                className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
              />
              Unread only
            </label>
          </div>
        </div>

        {/* Alerts Tab */}
        {activeTab === 'alerts' && (
          <div className="divide-y divide-gray-200">
            {filteredAlerts.length === 0 ? (
              <div className="p-12 text-center">
                <BellOff className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-500">No alerts to display</p>
              </div>
            ) : (
              filteredAlerts.map((alert) => (
                <div
                  key={alert.id}
                  className={`p-4 hover:bg-gray-50 transition-colors ${
                    !alert.is_read ? 'bg-blue-50' : ''
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${getAlertTypeColor(
                            alert.alert_type
                          )}`}
                        >
                          {alert.alert_type.replace('_', ' ')}
                        </span>
                        {!alert.is_read && (
                          <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                        )}
                      </div>
                      <p className="text-sm text-gray-900">{alert.message}</p>
                      {alert.content && (
                        <Link
                          to={`/content/${alert.content.id}`}
                          className="mt-2 inline-block text-sm text-primary-600 hover:text-primary-700"
                        >
                          View content (V-Score: {alert.content.vscore.toFixed(1)}) →
                        </Link>
                      )}
                      <p className="text-xs text-gray-400 mt-1">
                        {new Date(alert.created_at).toLocaleString()}
                      </p>
                    </div>
                    {!alert.is_read && (
                      <button
                        onClick={() => handleMarkAlertRead(alert.id)}
                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                        title="Mark as read"
                      >
                        <Check className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* Notifications Tab */}
        {activeTab === 'notifications' && (
          <div className="divide-y divide-gray-200">
            {filteredNotifications.length === 0 ? (
              <div className="p-12 text-center">
                <BellOff className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-500">No notifications to display</p>
              </div>
            ) : (
              filteredNotifications.map((notification) => (
                <div
                  key={notification.id}
                  className={`p-4 hover:bg-gray-50 transition-colors ${
                    !notification.is_read ? 'bg-blue-50' : ''
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${getNotificationTypeColor(
                            notification.notification_type
                          )}`}
                        >
                          {notification.notification_type}
                        </span>
                        {!notification.is_read && (
                          <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                        )}
                      </div>
                      <h4 className="text-sm font-medium text-gray-900">
                        {notification.title}
                      </h4>
                      <p className="text-sm text-gray-600">{notification.message}</p>
                      <p className="text-xs text-gray-400 mt-1">
                        {new Date(notification.created_at).toLocaleString()}
                      </p>
                    </div>
                    {!notification.is_read && (
                      <button
                        onClick={() => handleMarkNotificationRead(notification.id)}
                        className="p-2 text-gray-400 hover:text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                        title="Mark as read"
                      >
                        <Check className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  )
}
