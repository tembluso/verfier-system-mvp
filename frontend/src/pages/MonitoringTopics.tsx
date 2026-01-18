import { useState, useEffect } from 'react'
import api from '../services/api'
import {
  Plus,
  Target,
  Trash2,
  Edit2,
  X,
  Check,
  AlertCircle,
} from 'lucide-react'

interface MonitoringTopic {
  id: number
  name: string
  keywords: string[] | null
  hashtags: string[] | null
  is_active: boolean
  created_at: string
  total_content_collected: number
  average_v_score: number
}

export default function MonitoringTopics() {
  const [topics, setTopics] = useState<MonitoringTopic[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editingTopic, setEditingTopic] = useState<MonitoringTopic | null>(null)
  const [error, setError] = useState('')

  const [name, setName] = useState('')
  const [keywords, setKeywords] = useState('')
  const [hashtags, setHashtags] = useState('')

  useEffect(() => {
    fetchTopics()
  }, [])

  const fetchTopics = async () => {
    try {
      const response = await api.get('/api/monitoring/topics')
      setTopics(response.data)
    } catch (error) {
      console.error('Error fetching topics:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!name.trim() || !keywords.trim()) {
      setError('Please fill in name and keywords')
      return
    }

    const keywordArray = keywords.split(',').map((k) => k.trim()).filter(Boolean)
    const hashtagArray = hashtags ? hashtags.split(',').map((h) => h.trim()).filter(Boolean) : []

    try {
      if (editingTopic) {
        await api.put(`/api/monitoring/topics/${editingTopic.id}`, {
          name,
          keywords: keywordArray,
        })
      } else {
        await api.post('/api/monitoring/topics', {
          name,
          keywords: keywordArray,
          hashtags: hashtagArray,
        })
      }
      fetchTopics()
      resetForm()
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string } } }
      setError(error.response?.data?.detail || 'An error occurred')
    }
  }

  const handleEdit = (topic: MonitoringTopic) => {
    setEditingTopic(topic)
    setName(topic.name)
    setKeywords((topic.keywords || []).join(', '))
    setHashtags((topic.hashtags || []).join(', '))
    setShowForm(true)
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this topic?')) return

    try {
      await api.delete(`/api/monitoring/topics/${id}`)
      fetchTopics()
    } catch (error) {
      console.error('Error deleting topic:', error)
    }
  }

  const handleToggleActive = async (topic: MonitoringTopic) => {
    try {
      await api.put(`/api/monitoring/topics/${topic.id}`, {
        is_active: !topic.is_active,
      })
      fetchTopics()
    } catch (error) {
      console.error('Error toggling topic:', error)
    }
  }

  const resetForm = () => {
    setShowForm(false)
    setEditingTopic(null)
    setName('')
    setKeywords('')
    setHashtags('')
    setError('')
  }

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
        <h1 className="text-2xl font-bold text-gray-900">Monitoring Topics</h1>
        <button
          onClick={() => setShowForm(true)}
          className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="h-5 w-5 mr-2" />
          Add Topic
        </button>
      </div>

      {/* Form Modal */}
      {showForm && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-md">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">
                {editingTopic ? 'Edit Topic' : 'New Monitoring Topic'}
              </h2>
              <button
                onClick={resetForm}
                className="text-gray-400 hover:text-gray-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center text-red-700 text-sm">
                <AlertCircle className="h-4 w-4 mr-2" />
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Topic Name
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  placeholder="e.g., COVID-19 Misinformation"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Keywords (comma-separated)
                </label>
                <textarea
                  value={keywords}
                  onChange={(e) => setKeywords(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  rows={3}
                  placeholder="e.g., vaccine, 5g, microchip"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Hashtags (comma-separated, optional)
                </label>
                <textarea
                  value={hashtags}
                  onChange={(e) => setHashtags(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  rows={2}
                  placeholder="e.g., #fakenews, #misinformation"
                />
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="button"
                  onClick={resetForm}
                  className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
                >
                  {editingTopic ? 'Save Changes' : 'Create Topic'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Topics List */}
      {topics.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
          <Target className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-500 mb-4">No monitoring topics configured yet</p>
          <button
            onClick={() => setShowForm(true)}
            className="text-primary-600 hover:text-primary-700 font-medium"
          >
            Create your first topic
          </button>
        </div>
      ) : (
        <div className="grid gap-4">
          {topics.map((topic) => (
            <div
              key={topic.id}
              className={`bg-white rounded-xl shadow-sm border p-6 ${
                topic.is_active ? 'border-gray-200' : 'border-gray-200 opacity-60'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="text-lg font-semibold text-gray-900">{topic.name}</h3>
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        topic.is_active
                          ? 'bg-green-100 text-green-700'
                          : 'bg-gray-100 text-gray-600'
                      }`}
                    >
                      {topic.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </div>

                  <div className="mb-3">
                    <p className="text-sm text-gray-500 mb-1">Keywords:</p>
                    <div className="flex flex-wrap gap-1">
                      {(topic.keywords || []).map((keyword) => (
                        <span
                          key={keyword}
                          className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded text-sm"
                        >
                          {keyword}
                        </span>
                      ))}
                    </div>
                  </div>

                  {topic.hashtags && topic.hashtags.length > 0 && (
                    <div className="mb-3">
                      <p className="text-sm text-gray-500 mb-1">Hashtags:</p>
                      <div className="flex flex-wrap gap-1">
                        {topic.hashtags.map((hashtag) => (
                          <span
                            key={hashtag}
                            className="px-2 py-0.5 bg-purple-50 text-purple-700 rounded text-sm"
                          >
                            {hashtag}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex items-center gap-4 text-sm text-gray-500">
                    <span>{topic.total_content_collected} content items</span>
                    <span>Avg V-Score: {topic.average_v_score?.toFixed(1) || '0.0'}</span>
                  </div>

                  <p className="text-xs text-gray-400 mt-2">
                    Created: {new Date(topic.created_at).toLocaleDateString()}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleToggleActive(topic)}
                    className={`p-2 rounded-lg transition-colors ${
                      topic.is_active
                        ? 'text-green-600 hover:bg-green-50'
                        : 'text-gray-400 hover:bg-gray-100'
                    }`}
                    title={topic.is_active ? 'Deactivate' : 'Activate'}
                  >
                    <Check className="h-5 w-5" />
                  </button>
                  <button
                    onClick={() => handleEdit(topic)}
                    className="p-2 text-gray-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
                  >
                    <Edit2 className="h-5 w-5" />
                  </button>
                  <button
                    onClick={() => handleDelete(topic.id)}
                    className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                  >
                    <Trash2 className="h-5 w-5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
