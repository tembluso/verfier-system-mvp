import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import {
  FileText,
  AlertTriangle,
  Bot,
  TrendingUp,
  Activity,
  ArrowRight,
} from 'lucide-react'

interface DashboardMetrics {
  total_content_collected: number
  total_high_v_score_content: number
  total_bot_flagged_content: number
  pending_assignments: number
  content_by_category: Record<string, number>
  content_by_platform: Record<string, number>
  top_trending_topics: {
    topic_id: number
    topic_name: string
    content_count: number
    average_v_score: number
    trend: string
  }[]
  average_v_score: number
  alerts_count: number
  content_collected_today: number
}

interface TrendResponse {
  aggregate_data_points: {
    timestamp: string
    v_score: number
    count: number
  }[]
}

interface TrendData {
  date: string
  avg_vscore: number
  content_count: number
}

const COLORS = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899']

export default function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [trends, setTrends] = useState<TrendData[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    try {
      const [metricsRes, trendsRes] = await Promise.all([
        api.get('/api/dashboard/metrics'),
        api.get<TrendResponse>('/api/dashboard/trends'),
      ])
      setMetrics(metricsRes.data)

      // Transform trend data to expected format
      const trendData = trendsRes.data.aggregate_data_points?.map((point) => ({
        date: point.timestamp?.split(' ')[0] || '',
        avg_vscore: point.v_score || 0,
        content_count: point.count || 0,
      })) || []
      setTrends(trendData)
    } catch (error) {
      console.error('Error fetching dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!metrics) {
    return (
      <div className="text-center text-gray-500 py-12">
        Failed to load dashboard data
      </div>
    )
  }

  const statCards = [
    {
      title: 'Total Content',
      value: metrics.total_content_collected,
      icon: FileText,
      color: 'bg-blue-500',
    },
    {
      title: 'High V-Score',
      value: metrics.total_high_v_score_content,
      icon: AlertTriangle,
      color: 'bg-red-500',
    },
    {
      title: 'Bot Flagged',
      value: metrics.total_bot_flagged_content,
      icon: Bot,
      color: 'bg-yellow-500',
    },
    {
      title: 'Pending Tasks',
      value: metrics.pending_assignments,
      icon: Activity,
      color: 'bg-green-500',
    },
  ]

  // Transform category and platform data for charts
  const categoryData = Object.entries(metrics.content_by_category || {}).map(([category, count]) => ({
    category,
    count,
  }))

  const platformData = Object.entries(metrics.content_by_platform || {}).map(([platform, count]) => ({
    platform,
    count,
  }))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((stat) => (
          <div
            key={stat.title}
            className="bg-white rounded-xl shadow-sm p-6 border border-gray-200"
          >
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">{stat.title}</p>
                <p className="mt-2 text-3xl font-bold text-gray-900">{stat.value}</p>
              </div>
              <div className={`${stat.color} p-3 rounded-lg`}>
                <stat.icon className="h-6 w-6 text-white" />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* V-Score Trends */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <TrendingUp className="h-5 w-5 mr-2 text-primary-600" />
            V-Score Trends
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="avg_vscore"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  name="Avg V-Score"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Content by Category */}
        <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Content by Category
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryData}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ category, percent }) =>
                    `${category} (${(percent * 100).toFixed(0)}%)`
                  }
                >
                  {categoryData.map((_, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Top Trending Topics */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-900 flex items-center">
              <TrendingUp className="h-5 w-5 mr-2 text-primary-600" />
              Top Trending Topics
            </h2>
            <Link
              to="/topics"
              className="text-sm text-primary-600 hover:text-primary-700 flex items-center"
            >
              View all <ArrowRight className="h-4 w-4 ml-1" />
            </Link>
          </div>
        </div>
        <div className="divide-y divide-gray-200">
          {!metrics.top_trending_topics || metrics.top_trending_topics.length === 0 ? (
            <div className="p-6 text-center text-gray-500">
              No trending topics yet
            </div>
          ) : (
            metrics.top_trending_topics.map((topic) => (
              <div
                key={topic.topic_id}
                className="p-4 hover:bg-gray-50 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {topic.topic_name}
                    </p>
                    <p className="text-sm text-gray-500">
                      {topic.content_count} content items
                    </p>
                  </div>
                  <div className="ml-4">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        topic.average_v_score >= 70
                          ? 'bg-red-100 text-red-800'
                          : topic.average_v_score >= 50
                          ? 'bg-yellow-100 text-yellow-800'
                          : 'bg-green-100 text-green-800'
                      }`}
                    >
                      Avg V-Score: {topic.average_v_score}
                    </span>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Platform Distribution */}
      <div className="bg-white rounded-xl shadow-sm p-6 border border-gray-200">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">
          Content by Platform
        </h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {platformData.map((platform, index) => (
            <div
              key={platform.platform}
              className="bg-gray-50 rounded-lg p-4 text-center"
            >
              <div
                className="inline-block w-3 h-3 rounded-full mb-2"
                style={{ backgroundColor: COLORS[index % COLORS.length] }}
              />
              <p className="text-sm font-medium text-gray-900 capitalize">
                {platform.platform}
              </p>
              <p className="text-2xl font-bold text-gray-900">{platform.count}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
