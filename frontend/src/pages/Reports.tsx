import React, { useEffect, useState } from 'react'
import { useReportsStore, useQueryStore, useEmailStore } from '@/stores'
import { api } from '@/lib/api'
import { Card, CardHeader, CardContent, CardTitle, Button, Modal, EmptyState, Loading, ErrorState } from '@/components/ui'
import { Plus, Download, Trash2, FileText, Clock, CheckCircle, XCircle, AlertCircle } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

export const Reports: React.FC = () => {
  const reports = useReportsStore((state) => state.reports)
  const templates = useReportsStore((state) => state.templates)
  const selectedTemplateId = useReportsStore((state) => state.selectedTemplateId)
  
  const queryHistory = useQueryStore((state) => state.queryHistory)
  const connections = useEmailStore((state) => state.connections)
  
  const setReports = useReportsStore((state) => state.setReports)
  const addReport = useReportsStore((state) => state.addReport)
  const updateReport = useReportsStore((state) => state.updateReport)
  const deleteReport = useReportsStore((state) => state.deleteReport)
  const setSelectedTemplateId = useReportsStore((state) => state.setSelectedTemplateId)
  const setGenerating = useReportsStore((state) => state.setGenerating)
  
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [filter, setFilter] = useState<'all' | 'completed' | 'generating' | 'failed'>('all')
  
  // Form state
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [format, setFormat] = useState<'pdf' | 'excel' | 'pptx'>('pdf')
  const [selectedQueryId, setSelectedQueryId] = useState<string | ''>('')

  useEffect(() => {
    loadReports()
  }, [])

  const loadReports = async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      const response = await api.reports.list()
      setReports(response.data)
    } catch (err: any) {
      setError(err.message || 'Failed to load reports')
    } finally {
      setIsLoading(false)
    }
  }

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!title.trim() || !selectedTemplateId) return
    
    setGenerating(true)
    setIsModalOpen(false)
    
    try {
      const response = await api.reports.create({
        title,
        description,
        format,
        template_id: selectedTemplateId,
        connection_ids: connections.map((c) => c.id),
        query_id: selectedQueryId || undefined,
      })
      
      addReport(response.data)
      
      // Reset form
      setTitle('')
      setDescription('')
      setSelectedTemplateId(null)
      setSelectedQueryId('')
      setFormat('pdf')
    } catch (err: any) {
      setError(err.message || 'Failed to generate report')
    } finally {
      setGenerating(false)
    }
  }

  const handleDownload = async (id: string, title: string) => {
    try {
      const response = await api.reports.download(id)
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `${title}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err: any) {
      setError(err.message || 'Failed to download report')
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this report?')) return
    
    try {
      await api.reports.delete(id)
      deleteReport(id)
    } catch (err: any) {
      setError(err.message || 'Failed to delete report')
    }
  }

  const filteredReports = reports.filter((report) => {
    if (filter === 'all') return true
    return report.status === filter
  })

  if (isLoading) {
    return <Loading size="lg" text="Loading reports..." />
  }

  if (error) {
    return <ErrorState message={error} onRetry={loadReports} />
  }

  const selectedTemplate = templates.find((t) => t.id === selectedTemplateId)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Reports</h1>
          <p className="text-gray-600">Generate and manage reports from your email data</p>
        </div>
        <Button onClick={() => setIsModalOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Generate Report
        </Button>
      </div>

      {/* Filters */}
      <div className="flex gap-2">
        {(['all', 'completed', 'generating', 'failed'] as const).map((status) => (
          <Button
            key={status}
            variant={filter === status ? 'primary' : 'outline'}
            size="sm"
            onClick={() => setFilter(status)}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </Button>
        ))}
      </div>

      {/* Reports List */}
      {filteredReports.length === 0 ? (
        <Card>
          <CardContent className="p-12">
            <EmptyState
              icon={<FileText className="h-12 w-12 mx-auto" />}
              title="No reports found"
              description="Generate your first report to get started"
              action={{
                label: 'Generate Report',
                onClick: () => setIsModalOpen(true)
              }}
            />
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredReports.map((report) => (
            <Card key={report.id}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`h-12 w-12 rounded-lg flex items-center justify-center ${
                      report.format === 'pdf' ? 'bg-red-100' :
                      report.format === 'excel' ? 'bg-green-100' :
                      'bg-orange-100'
                    }`}>
                      <FileText className={`h-6 w-6 ${
                        report.format === 'pdf' ? 'text-red-600' :
                        report.format === 'excel' ? 'text-green-600' :
                        'text-orange-600'
                      }`} />
                    </div>
                    <div className="flex-1">
                      <CardTitle className="text-lg truncate">{report.title}</CardTitle>
                      <p className="text-sm text-gray-600 truncate">{report.description}</p>
                    </div>
                  </div>
                  <span className={`flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-full ${
                    report.status === 'completed' ? 'bg-green-100 text-green-700' :
                    report.status === 'generating' ? 'bg-yellow-100 text-yellow-700' :
                    'bg-red-100 text-red-700'
                  }`}>
                    {report.status === 'completed' && <CheckCircle className="h-3 w-3" />}
                    {report.status === 'generating' && <AlertCircle className="h-3 w-3" />}
                    {report.status === 'failed' && <XCircle className="h-3 w-3" />}
                    {report.status}
                  </span>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center gap-2 text-sm text-gray-600">
                    <Clock className="h-4 w-4" />
                    <span>{formatRelativeTime(report.createdAt)}</span>
                  </div>
                  <div className="flex gap-2 pt-2">
                    {report.status === 'completed' && (
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex-1"
                        onClick={() => handleDownload(report.id, report.title)}
                      >
                        <Download className="h-4 w-4 mr-2" />
                        Download
                      </Button>
                    )}
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      onClick={() => handleDelete(report.id)}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Generate Report Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Generate Report"
        size="lg"
      >
        <form onSubmit={handleGenerate} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Report Title
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Enter report title"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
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
              placeholder="Enter report description"
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Template
            </label>
            <select
              value={selectedTemplateId || ''}
              onChange={(e) => setSelectedTemplateId(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            >
              <option value="">Select a template</option>
              {templates.map((template) => (
                <option key={template.id} value={template.id}>
                  {template.name} - {template.format.toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          {selectedTemplate && (
            <div className="bg-gray-50 p-3 rounded-lg">
              <p className="text-sm text-gray-700">{selectedTemplate.description}</p>
              <p className="text-xs text-gray-500 mt-1">
                Sections: {selectedTemplate.sections.join(', ')}
              </p>
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Based on Query (Optional)
            </label>
            <select
              value={selectedQueryId}
              onChange={(e) => setSelectedQueryId(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Select a query (optional)</option>
              {queryHistory.slice(0, 10).map((query) => (
                <option key={query.id} value={query.id}>
                  {query.query.slice(0, 50)}...
                </option>
              ))}
            </select>
          </div>

          <div className="flex gap-3 pt-4">
            <Button
              type="button"
              variant="outline"
              className="flex-1"
              onClick={() => setIsModalOpen(false)}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              className="flex-1"
              disabled={!title.trim() || !selectedTemplateId}
            >
              Generate Report
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default Reports
