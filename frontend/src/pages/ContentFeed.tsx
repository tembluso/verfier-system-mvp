import { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import {
  Search,
  Filter,
  ChevronLeft,
  ChevronRight,
  Bot,
  AlertTriangle,
  ExternalLink,
} from 'lucide-react'

interface Content {
  id: number
  title: string
  text_content: string
  source_url: string
  platform: string
  author_username: string
  vscore: number
  is_bot_flagged: boolean
  bot_confidence: number
  classification: string[]
  engagement_likes: number
  engagement_shares: number
  engagement_comments: number
  created_at: string
}

interface ContentResponse {
  items: Content[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

const platforms = ['all', 'twitter', 'facebook', 'instagram', 'telegram', 'youtube']
const categories = [
  'all',
  'political',
  'health',
  'financial',
  'social',
  'environmental',
  'technology',
]

export default function ContentFeed() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const [content, setContent] = useState<ContentResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const [searchQuery, setSearchQuery] = useState(searchParams.get('search') || '')
  const [platform, setPlatform] = useState(searchParams.get('platform') || 'all')
  const [category, setCategory] = useState(searchParams.get('category') || 'all')
  const [minVscore, setMinVscore] = useState(searchParams.get('min_vscore') || '')
  const [botFlagged, setBotFlagged] = useState(searchParams.get('bot_flagged') === 'true')
  const [page, setPage] = useState(parseInt(searchParams.get('page') || '1'))

  useEffect(() => {
    fetchContent()
  }, [page, platform, category, minVscore, botFlagged])

  const fetchContent = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      params.set('page', page.toString())
      params.set('per_page', '10')
      if (searchQuery) params.set('search', searchQuery)
      if (platform !== 'all') params.set('platform', platform)
      if (category !== 'all') params.set('category', category)
      if (minVscore) params.set('min_vscore', minVscore)
      if (botFlagged) params.set('bot_flagged', 'true')

      // Parallel requests for content and count (since backend doesn't return paginated structure)
      const [contentResponse, countResponse] = await Promise.all([
        api.get(`/api/content/?${params.toString()}`),
        api.get(`/api/content/count?${params.toString()}`)
      ])

      const items = contentResponse.data.map((item: any) => ({
        id: item.id,
        title: item.text_content ? item.text_content.substring(0, 50) + (item.text_content.length > 50 ? '...' : '') : 'No Title',
        text_content: item.text_content || '',
        source_url: item.original_url || '',
        platform: item.platform || 'other',
        author_username: item.author_username || 'unknown',
        vscore: item.v_score || 0,
        is_bot_flagged: item.bot_flag_status || false,
        bot_confidence: item.bot_score || 0,
        classification: item.category ? [item.category] : [],
        engagement_likes: item.likes || 0,
        engagement_shares: item.shares || 0,
        engagement_comments: item.comments || 0,
        created_at: item.timestamp || new Date().toISOString()
      }))

      const total = countResponse.data.count || 0

      setContent({
        items,
        total,
        page,
        per_page: 10,
        total_pages: Math.ceil(total / 10)
      })
    } catch (error) {
      console.error('Error fetching content:', error)
      setContent({
        items: [],
        total: 0,
        page: 1,
        per_page: 10,
        total_pages: 0
      })
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
    fetchContent()
  }

  const updateFilters = (key: string, value: string | boolean) => {
    const params = new URLSearchParams(searchParams)
    if (value && value !== 'all' && value !== false) {
      params.set(key, String(value))
    } else {
      params.delete(key)
    }
    params.set('page', '1')
    setSearchParams(params)
    setPage(1)
  }

  const getVscoreColor = (vscore: number) => {
    if (vscore >= 80) return 'bg-red-100 text-red-800'
    if (vscore >= 60) return 'bg-yellow-100 text-yellow-800'
    if (vscore >= 40) return 'bg-blue-100 text-blue-800'
    return 'bg-green-100 text-green-800'
  }

  const canViewHighVscore = user?.role !== 'general_user'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Content Feed</h1>
      </div>

      {/* Search and Filters */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <form onSubmit={handleSearch} className="flex gap-4 mb-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search content..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            Search
          </button>
        </form>

        <div className="flex flex-wrap gap-4 items-center">
          <div className="flex items-center gap-2">
            <Filter className="h-5 w-5 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">Filters:</span>
          </div>

          <select
            value={platform}
            onChange={(e) => {
              setPlatform(e.target.value)
              updateFilters('platform', e.target.value)
            }}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            {platforms.map((p) => (
              <option key={p} value={p}>
                {p === 'all' ? 'All Platforms' : p.charAt(0).toUpperCase() + p.slice(1)}
              </option>
            ))}
          </select>

          <select
            value={category}
            onChange={(e) => {
              setCategory(e.target.value)
              updateFilters('category', e.target.value)
            }}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c === 'all' ? 'All Categories' : c.charAt(0).toUpperCase() + c.slice(1)}
              </option>
            ))}
          </select>

          {canViewHighVscore && (
            <input
              type="number"
              value={minVscore}
              onChange={(e) => {
                setMinVscore(e.target.value)
                updateFilters('min_vscore', e.target.value)
              }}
              placeholder="Min V-Score"
              className="w-32 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          )}

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={botFlagged}
              onChange={(e) => {
                setBotFlagged(e.target.checked)
                updateFilters('bot_flagged', e.target.checked)
              }}
              className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
            />
            <Bot className="h-4 w-4 text-gray-500" />
            Bot flagged only
          </label>
        </div>
      </div>

      {/* Content List */}
      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
        </div>
      ) : !content || content.items.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
          <p className="text-gray-500">No content found matching your filters</p>
        </div>
      ) : (
        <>
          <div className="space-y-4">
            {content.items.map((item) => (
              <Link
                key={item.id}
                to={`/content/${item.id}`}
                className="block bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-2">
                      <span className="text-xs font-medium text-gray-500 uppercase">
                        {item.platform}
                      </span>
                      <span className="text-gray-300">•</span>
                      <span className="text-xs text-gray-500">@{item.author_username}</span>
                      {item.is_bot_flagged && (
                        <>
                          <span className="text-gray-300">•</span>
                          <span className="flex items-center text-xs text-yellow-600">
                            <Bot className="h-3 w-3 mr-1" />
                            Bot ({(item.bot_confidence * 100).toFixed(0)}%)
                          </span>
                        </>
                      )}
                    </div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-2">
                      {item.title}
                    </h3>
                    <p className="text-gray-600 text-sm line-clamp-2 mb-3">
                      {item.text_content}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {item.classification.map((cat) => (
                        <span
                          key={cat}
                          className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs"
                        >
                          {cat}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-2">
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${getVscoreColor(item.vscore)}`}>
                      <AlertTriangle className="h-4 w-4 inline mr-1" />
                      {item.vscore.toFixed(1)}
                    </span>
                    <div className="text-xs text-gray-500 text-right">
                      <div>{item.engagement_likes.toLocaleString()} likes</div>
                      <div>{item.engagement_shares.toLocaleString()} shares</div>
                    </div>
                    <a
                      href={item.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={(e) => e.stopPropagation()}
                      className="text-primary-600 hover:text-primary-700"
                    >
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  </div>
                </div>
              </Link>
            ))}
          </div>

          {/* Pagination */}
          {content.total_pages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <button
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page === 1}
                className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="h-5 w-5" />
              </button>
              <span className="px-4 py-2 text-sm text-gray-600">
                Page {page} of {content.total_pages}
              </span>
              <button
                onClick={() => setPage(Math.min(content.total_pages, page + 1))}
                disabled={page === content.total_pages}
                className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronRight className="h-5 w-5" />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
