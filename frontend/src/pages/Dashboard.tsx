import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useEmailStore, useQueryStore, useReportsStore } from '@/stores'
import { api } from '@/lib/api'
import { Card, CardHeader, CardContent, CardTitle, Button, EmptyState, Loading, ErrorState } from '@/components/ui'
import { Mail, MessageSquare, FileText, Plus, ArrowRight } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

export const Dashboard: React.FC = () => {
  const navigate = useNavigate()
  const connections = useEmailStore((state) => state.connections)
  const queryHistory = useQueryStore((state) => state.queryHistory)
  const reports = useReportsStore((state) => state.reports)
  
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadDashboardData()
  }, [])

  const loadDashboardData = async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      // Load connections
      const connectionsRes = await api.emailConnections.list()
      useEmailStore.getState().setConnections(connectionsRes.data)
      
      // Load query history
      const queriesRes = await api.query.history({ limit: 5 })
      useQueryStore.getState().setQueryHistory(queriesRes.data)
      
      // Load reports
      const reportsRes = await api.reports.list({ limit: 5 })
      useReportsStore.getState().setReports(reportsRes.data)
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard data')
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return <Loading size="lg" text="Loading dashboard..." />
  }

  if (error) {
    return <ErrorState message={error} onRetry={loadDashboardData} />
  }

  const totalEmails = connections.reduce((sum, conn) => sum + conn.emailCount, 0)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600">Welcome back! Here's an overview of your email RAG system.</p>
        </div>
        <Button onClick={() => navigate('/query')}>
          <Plus className="h-4 w-4 mr-2" />
          New Query
        </Button>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Email Connections</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{connections.length}</p>
              </div>
              <div className="h-12 w-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <Mail className="h-6 w-6 text-blue-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Emails Synced</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{totalEmails.toLocaleString()}</p>
              </div>
              <div className="h-12 w-12 bg-green-100 rounded-lg flex items-center justify-center">
                <Mail className="h-6 w-6 text-green-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Queries Made</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{queryHistory.length}</p>
              </div>
              <div className="h-12 w-12 bg-purple-100 rounded-lg flex items-center justify-center">
                <MessageSquare className="h-6 w-6 text-purple-600" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button
              variant="outline"
              className="w-full justify-between"
              onClick={() => navigate('/connections')}
            >
              <span>Connect Email Account</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button
              variant="outline"
              className="w-full justify-between"
              onClick={() => navigate('/query')}
            >
              <span>Ask a Question</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
            <Button
              variant="outline"
              className="w-full justify-between"
              onClick={() => navigate('/reports')}
            >
              <span>Generate Report</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Reports</CardTitle>
          </CardHeader>
          <CardContent>
            {reports.length === 0 ? (
              <EmptyState
                icon={<FileText className="h-12 w-12 mx-auto" />}
                title="No reports yet"
                description="Generate your first report to get started"
                action={{
                  label: 'Create Report',
                  onClick: () => navigate('/reports')
                }}
              />
            ) : (
              <div className="space-y-3">
                {reports.slice(0, 3).map((report) => (
                  <div
                    key={report.id}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {report.title}
                      </p>
                      <p className="text-xs text-gray-500">
                        {formatRelativeTime(report.createdAt)}
                      </p>
                    </div>
                    <span className={`ml-2 px-2 py-1 text-xs font-medium rounded-full ${
                      report.status === 'completed' ? 'bg-green-100 text-green-700' :
                      report.status === 'generating' ? 'bg-yellow-100 text-yellow-700' :
                      'bg-gray-100 text-gray-700'
                    }`}>
                      {report.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Queries */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Recent Queries</CardTitle>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/query')}
            >
              View All
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {queryHistory.length === 0 ? (
            <EmptyState
              icon={<MessageSquare className="h-12 w-12 mx-auto" />}
              title="No queries yet"
              description="Start asking questions about your emails"
              action={{
                label: 'Ask a Question',
                onClick: () => navigate('/query')
              }}
            />
          ) : (
            <div className="space-y-3">
              {queryHistory.slice(0, 5).map((query) => (
                <div
                  key={query.id}
                  className="p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer"
                  onClick={() => navigate('/query')}
                >
                  <p className="text-sm font-medium text-gray-900 mb-1">
                    {query.query}
                  </p>
                  <p className="text-xs text-gray-500 mb-2">
                    {formatRelativeTime(query.timestamp)}
                  </p>
                  <p className="text-sm text-gray-600 line-clamp-2">
                    {query.response}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default Dashboard
