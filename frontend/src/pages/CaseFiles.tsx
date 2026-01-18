import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import {
  Plus,
  FolderOpen,
  FileText,
  Download,
  Calendar,
} from 'lucide-react'

interface CaseFile {
  id: number
  title: string
  description: string | null
  is_finalized: boolean
  created_at: string
  created_by_id: number
  content_count?: number
}

interface ContentItem {
  id: number
  title: string
  vscore: number
  platform: string
}

export default function CaseFiles() {
  const [caseFiles, setCaseFiles] = useState<CaseFile[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [selectedCase, setSelectedCase] = useState<CaseFile | null>(null)
  const [caseContents, setCaseContents] = useState<ContentItem[]>([])

  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [contentIds, setContentIds] = useState('')
  const [availableContent, setAvailableContent] = useState<ContentItem[]>([])

  useEffect(() => {
    fetchCaseFiles()
    fetchAvailableContent()
  }, [])

  const fetchCaseFiles = async () => {
    try {
      const response = await api.get('/api/workflow/case-files')
      setCaseFiles(response.data)
    } catch (error) {
      console.error('Error fetching case files:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchAvailableContent = async () => {
    try {
      const response = await api.get('/api/content?per_page=100&min_vscore=50')
      setAvailableContent(response.data.items || [])
    } catch (error) {
      console.error('Error fetching content:', error)
    }
  }

  const fetchCaseContents = async (caseId: number) => {
    try {
      const response = await api.get(`/api/workflow/case-files/${caseId}/contents`)
      setCaseContents(response.data)
    } catch (error) {
      console.error('Error fetching case contents:', error)
    }
  }

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault()

    const ids = contentIds
      .split(',')
      .map((id) => parseInt(id.trim()))
      .filter((id) => !isNaN(id))

    try {
      await api.post('/api/workflow/case-files', {
        title,
        description,
        content_ids: ids,
      })
      fetchCaseFiles()
      setShowCreateModal(false)
      setTitle('')
      setDescription('')
      setContentIds('')
    } catch (error) {
      console.error('Error creating case file:', error)
    }
  }

  const handleExport = async (caseId: number) => {
    try {
      const response = await api.get(`/api/workflow/case-files/${caseId}/export`, {
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `case-file-${caseId}.json`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (error) {
      console.error('Error exporting case file:', error)
    }
  }

  const handleViewCase = (caseFile: CaseFile) => {
    setSelectedCase(caseFile)
    fetchCaseContents(caseFile.id)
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
        <h1 className="text-2xl font-bold text-gray-900">Case Files</h1>
        <button
          onClick={() => setShowCreateModal(true)}
          className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="h-5 w-5 mr-2" />
          Create Case File
        </button>
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-lg">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Create New Case File
            </h2>

            <form onSubmit={handleCreateCase} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Title
                </label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Description
                </label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                  rows={3}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Content IDs (comma-separated)
                </label>
                <input
                  type="text"
                  value={contentIds}
                  onChange={(e) => setContentIds(e.target.value)}
                  placeholder="e.g., 1, 2, 3"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                />
                {availableContent.length > 0 && (
                  <div className="mt-2 max-h-32 overflow-y-auto">
                    <p className="text-xs text-gray-500 mb-1">Available high V-Score content:</p>
                    <div className="space-y-1">
                      {availableContent.slice(0, 5).map((content) => (
                        <div
                          key={content.id}
                          className="text-xs text-gray-600 flex justify-between"
                        >
                          <span>#{content.id}: {content.title.substring(0, 40)}...</span>
                          <span className="text-red-600">V: {content.vscore.toFixed(1)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
                >
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Case Detail Modal */}
      {selectedCase && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl shadow-xl p-6 w-full max-w-2xl max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">{selectedCase.title}</h2>
              <button
                onClick={() => setSelectedCase(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                ×
              </button>
            </div>

            <p className="text-gray-600 mb-4">{selectedCase.description}</p>

            <div className="flex items-center gap-4 mb-4 text-sm text-gray-500">
              <span className={`px-2 py-1 rounded-full ${selectedCase.is_finalized ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>
                {selectedCase.is_finalized ? 'Finalized' : 'In Progress'}
              </span>
              <span className="flex items-center gap-1">
                <Calendar className="h-4 w-4" />
                {new Date(selectedCase.created_at).toLocaleDateString()}
              </span>
            </div>

            <h3 className="font-medium text-gray-900 mb-2">
              Included Content ({caseContents.length})
            </h3>
            <div className="space-y-2 mb-4">
              {caseContents.map((content) => (
                <Link
                  key={content.id}
                  to={`/content/${content.id}`}
                  className="block p-3 bg-gray-50 rounded-lg hover:bg-gray-100"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-900">{content.title}</span>
                    <span className="text-sm text-red-600">V: {content.vscore.toFixed(1)}</span>
                  </div>
                  <span className="text-xs text-gray-500">{content.platform}</span>
                </Link>
              ))}
            </div>

            <div className="flex gap-3">
              <button
                onClick={() => handleExport(selectedCase.id)}
                className="flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
              >
                <Download className="h-4 w-4 mr-2" />
                Export
              </button>
              <button
                onClick={() => setSelectedCase(null)}
                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Case Files List */}
      {caseFiles.length === 0 ? (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
          <FolderOpen className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-500 mb-4">No case files created yet</p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="text-primary-600 hover:text-primary-700 font-medium"
          >
            Create your first case file
          </button>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {caseFiles.map((caseFile) => (
            <div
              key={caseFile.id}
              className="bg-white rounded-xl shadow-sm border border-gray-200 p-6"
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5 text-primary-600" />
                  <h3 className="font-semibold text-gray-900">{caseFile.title}</h3>
                </div>
                <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${caseFile.is_finalized ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>
                  {caseFile.is_finalized ? 'Finalized' : 'In Progress'}
                </span>
              </div>

              <p className="text-sm text-gray-600 mb-4 line-clamp-2">
                {caseFile.description || 'No description'}
              </p>

              <div className="flex items-center gap-4 text-sm text-gray-500 mb-4">
                <span className="flex items-center gap-1">
                  <FileText className="h-4 w-4" />
                  {caseFile.content_count || 0} items
                </span>
              </div>

              <div className="flex items-center justify-between text-xs text-gray-400">
                <span>Case #{caseFile.id}</span>
                <span>{new Date(caseFile.created_at).toLocaleDateString()}</span>
              </div>

              <div className="flex gap-2 mt-4 pt-4 border-t border-gray-100">
                <button
                  onClick={() => handleViewCase(caseFile)}
                  className="flex-1 px-3 py-1.5 text-sm text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
                >
                  View Details
                </button>
                <button
                  onClick={() => handleExport(caseFile.id)}
                  className="px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <Download className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
