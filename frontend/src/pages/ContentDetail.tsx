import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import {
  ArrowLeft,
  Bot,
  AlertTriangle,
  ExternalLink,
  ThumbsUp,
  Share2,
  MessageCircle,
  Clock,
  User,
  Send,
  Trash2,
} from 'lucide-react'

interface Content {
  id: number
  title: string
  text_content: string
  source_url: string
  platform: string
  author_username: string
  author_followers: number
  vscore: number
  is_bot_flagged: boolean
  bot_confidence: number
  classification: string[]
  engagement_likes: number
  engagement_shares: number
  engagement_comments: number
  latitude: number | null
  longitude: number | null
  location_name: string | null
  created_at: string
  ingested_at: string
}

interface Note {
  id: number
  content: string
  created_at: string
  user: {
    id: number
    full_name: string
  }
}

export default function ContentDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [content, setContent] = useState<Content | null>(null)
  const [notes, setNotes] = useState<Note[]>([])
  const [newNote, setNewNote] = useState('')
  const [loading, setLoading] = useState(true)
  const [submittingNote, setSubmittingNote] = useState(false)

  useEffect(() => {
    fetchContent()
    fetchNotes()
  }, [id])

  const fetchContent = async () => {
    try {
      const response = await api.get(`/api/content/${id}`)
      setContent(response.data)
    } catch (error) {
      console.error('Error fetching content:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchNotes = async () => {
    try {
      const response = await api.get(`/api/content/${id}/notes`)
      setNotes(response.data)
    } catch (error) {
      console.error('Error fetching notes:', error)
    }
  }

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newNote.trim()) return

    setSubmittingNote(true)
    try {
      await api.post(`/api/content/${id}/notes`, { content: newNote })
      setNewNote('')
      fetchNotes()
    } catch (error) {
      console.error('Error adding note:', error)
    } finally {
      setSubmittingNote(false)
    }
  }

  const handleDeleteNote = async (noteId: number) => {
    try {
      await api.delete(`/api/content/${id}/notes/${noteId}`)
      fetchNotes()
    } catch (error) {
      console.error('Error deleting note:', error)
    }
  }

  const getVscoreColor = (vscore: number) => {
    if (vscore >= 80) return 'bg-red-100 text-red-800 border-red-200'
    if (vscore >= 60) return 'bg-yellow-100 text-yellow-800 border-yellow-200'
    if (vscore >= 40) return 'bg-blue-100 text-blue-800 border-blue-200'
    return 'bg-green-100 text-green-800 border-green-200'
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!content) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Content not found</p>
        <button
          onClick={() => navigate('/content')}
          className="mt-4 text-primary-600 hover:text-primary-700"
        >
          Back to Content Feed
        </button>
      </div>
    )
  }

  const canAddNotes = user?.role !== 'general_user'

  return (
    <div className="space-y-6">
      <button
        onClick={() => navigate(-1)}
        className="flex items-center text-gray-600 hover:text-gray-900"
      >
        <ArrowLeft className="h-5 w-5 mr-2" />
        Back
      </button>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        {/* Header */}
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="text-sm font-medium text-gray-500 uppercase">
                  {content.platform}
                </span>
                <span className="text-gray-300">•</span>
                <span className="text-sm text-gray-500">@{content.author_username}</span>
                {content.is_bot_flagged && (
                  <>
                    <span className="text-gray-300">•</span>
                    <span className="flex items-center text-sm text-yellow-600">
                      <Bot className="h-4 w-4 mr-1" />
                      Bot Suspected ({(content.bot_confidence * 100).toFixed(0)}%)
                    </span>
                  </>
                )}
              </div>
              <h1 className="text-2xl font-bold text-gray-900">{content.title}</h1>
            </div>
            <div className={`px-4 py-2 rounded-lg border ${getVscoreColor(content.vscore)}`}>
              <div className="flex items-center">
                <AlertTriangle className="h-5 w-5 mr-2" />
                <div>
                  <div className="text-xs font-medium">V-Score</div>
                  <div className="text-xl font-bold">{content.vscore.toFixed(1)}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-6 border-b border-gray-200">
          <p className="text-gray-700 whitespace-pre-wrap">{content.text_content}</p>

          <div className="mt-4 flex flex-wrap gap-2">
            {content.classification.map((cat) => (
              <span
                key={cat}
                className="px-3 py-1 bg-gray-100 text-gray-700 rounded-full text-sm"
              >
                {cat}
              </span>
            ))}
          </div>
        </div>

        {/* Metadata */}
        <div className="p-6 grid grid-cols-2 md:grid-cols-4 gap-6">
          <div className="flex items-center gap-3">
            <ThumbsUp className="h-5 w-5 text-gray-400" />
            <div>
              <div className="text-sm text-gray-500">Likes</div>
              <div className="font-semibold">{content.engagement_likes.toLocaleString()}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Share2 className="h-5 w-5 text-gray-400" />
            <div>
              <div className="text-sm text-gray-500">Shares</div>
              <div className="font-semibold">{content.engagement_shares.toLocaleString()}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <MessageCircle className="h-5 w-5 text-gray-400" />
            <div>
              <div className="text-sm text-gray-500">Comments</div>
              <div className="font-semibold">{content.engagement_comments.toLocaleString()}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <User className="h-5 w-5 text-gray-400" />
            <div>
              <div className="text-sm text-gray-500">Author Followers</div>
              <div className="font-semibold">{content.author_followers.toLocaleString()}</div>
            </div>
          </div>
        </div>

        {/* Additional Info */}
        <div className="p-6 bg-gray-50 border-t border-gray-200">
          <div className="flex flex-wrap gap-6 text-sm">
            <div className="flex items-center gap-2 text-gray-600">
              <Clock className="h-4 w-4" />
              <span>Created: {new Date(content.created_at).toLocaleString()}</span>
            </div>
            {content.location_name && (
              <div className="text-gray-600">
                Location: {content.location_name}
              </div>
            )}
            <a
              href={content.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2 text-primary-600 hover:text-primary-700"
            >
              <ExternalLink className="h-4 w-4" />
              View Original
            </a>
          </div>
        </div>
      </div>

      {/* Notes Section */}
      {canAddNotes && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200">
          <div className="p-6 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">Analyst Notes</h2>
          </div>

          <div className="p-6">
            <form onSubmit={handleAddNote} className="mb-6">
              <textarea
                value={newNote}
                onChange={(e) => setNewNote(e.target.value)}
                placeholder="Add a note about this content..."
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 resize-none"
                rows={3}
              />
              <div className="mt-2 flex justify-end">
                <button
                  type="submit"
                  disabled={submittingNote || !newNote.trim()}
                  className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  <Send className="h-4 w-4 mr-2" />
                  Add Note
                </button>
              </div>
            </form>

            <div className="space-y-4">
              {notes.length === 0 ? (
                <p className="text-center text-gray-500 py-4">No notes yet</p>
              ) : (
                notes.map((note) => (
                  <div
                    key={note.id}
                    className="p-4 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="text-gray-700">{note.content}</p>
                        <p className="mt-2 text-sm text-gray-500">
                          {note.user.full_name} • {new Date(note.created_at).toLocaleString()}
                        </p>
                      </div>
                      {note.user.id === user?.id && (
                        <button
                          onClick={() => handleDeleteNote(note.id)}
                          className="text-gray-400 hover:text-red-500"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
