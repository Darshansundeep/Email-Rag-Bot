import React, { useEffect, useState } from 'react'
import { Card, CardHeader, CardContent, CardTitle, Loading, ErrorState } from '@/components/ui'
import { Mail, MessageSquare, FileText, TrendingUp, BarChart3 } from 'lucide-react'

interface AnalyticsData {
  overview: {
    totalEmails: number
    totalQueries: number
    totalReports: number
    totalConnections: number
  }
  queries: {
    total: number
    averageResponseTime: number
    topQueries: Array<{ query: string; count: number }>
  }
  emails: {
    total: number
    byProvider: Array<{ provider: string; count: number }>
    recentSync: string
  }
  reports: {
    total: number
    byFormat: Array<{ format: string; count: number }>
    byStatus: Array<{ status: string; count: number }>
  }
}

export const Analytics: React.FC = () => {
  const [data, setData] = useState<AnalyticsData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadAnalytics()
  }, [])

  const loadAnalytics = async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      // In a real implementation, this would call the analytics API
      // For now, we'll use mock data
      const mockData: AnalyticsData = {
        overview: {
          totalEmails: 1234,
          totalQueries: 56,
          totalReports: 12,
          totalConnections: 3,
        },
        queries: {
          total: 56,
          averageResponseTime: 2.3,
          topQueries: [
            { query: 'Show me emails from last week', count: 12 },
            { query: 'What are the main topics?', count: 8 },
            { query: 'Find emails about project X', count: 6 },
          ],
        },
        emails: {
          total: 1234,
          byProvider: [
            { provider: 'Gmail', count: 800 },
            { provider: 'Outlook', count: 434 },
          ],
          recentSync: '2 hours ago',
        },
        reports: {
          total: 12,
          byFormat: [
            { format: 'PDF', count: 6 },
            { format: 'Excel', count: 4 },
            { format: 'PPTX', count: 2 },
          ],
          byStatus: [
            { status: 'completed', count: 10 },
            { status: 'generating', count: 1 },
            { status: 'failed', count: 1 },
          ],
        },
      }
      
      setData(mockData)
    } catch (err: any) {
      setError(err.message || 'Failed to load analytics')
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return <Loading size="lg" text="Loading analytics..." />
  }

  if (error) {
    return <ErrorState message={error} onRetry={loadAnalytics} />
  }

  if (!data) return null

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-gray-600">Overview of your email RAG system usage</p>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Emails</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">
                  {data.overview.totalEmails.toLocaleString()}
                </p>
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
                <p className="text-sm font-medium text-gray-600">Total Queries</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">
                  {data.overview.totalQueries}
                </p>
              </div>
              <div className="h-12 w-12 bg-purple-100 rounded-lg flex items-center justify-center">
                <MessageSquare className="h-6 w-6 text-purple-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Reports</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">
                  {data.overview.totalReports}
                </p>
              </div>
              <div className="h-12 w-12 bg-green-100 rounded-lg flex items-center justify-center">
                <FileText className="h-6 w-6 text-green-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Connections</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">
                  {data.overview.totalConnections}
                </p>
              </div>
              <div className="h-12 w-12 bg-orange-100 rounded-lg flex items-center justify-center">
                <TrendingUp className="h-6 w-6 text-orange-600" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Query Statistics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Query Statistics</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Total Queries</span>
                <span className="font-semibold">{data.queries.total}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Avg Response Time</span>
                <span className="font-semibold">{data.queries.averageResponseTime}s</span>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">Top Queries</p>
                <div className="space-y-2">
                  {data.queries.topQueries.map((item, idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between p-2 bg-gray-50 rounded"
                    >
                      <span className="text-sm truncate flex-1">{item.query}</span>
                      <span className="text-sm font-medium ml-2">{item.count}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Email Statistics</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Total Emails</span>
                <span className="font-semibold">{data.emails.total.toLocaleString()}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Last Sync</span>
                <span className="font-semibold">{data.emails.recentSync}</span>
              </div>
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">By Provider</p>
                <div className="space-y-2">
                  {data.emails.byProvider.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between">
                      <span className="text-sm">{item.provider}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-32 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{
                              width: `${(item.count / data.emails.total) * 100}%`
                            }}
                          />
                        </div>
                        <span className="text-sm font-medium w-12 text-right">
                          {item.count}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Report Statistics */}
      <Card>
        <CardHeader>
          <CardTitle>Report Statistics</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <p className="text-sm font-medium text-gray-700 mb-3">By Format</p>
              <div className="space-y-2">
                {data.reports.byFormat.map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between">
                    <span className="text-sm">{item.format}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-green-600 h-2 rounded-full"
                          style={{
                            width: `${(item.count / data.reports.total) * 100}%`
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium w-8 text-right">
                        {item.count}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700 mb-3">By Status</p>
              <div className="space-y-2">
                {data.reports.byStatus.map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between">
                    <span className="text-sm capitalize">{item.status}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-24 bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            item.status === 'completed' ? 'bg-green-600' :
                            item.status === 'generating' ? 'bg-yellow-600' :
                            'bg-red-600'
                          }`}
                          style={{
                            width: `${(item.count / data.reports.total) * 100}%`
                          }}
                        />
                      </div>
                      <span className="text-sm font-medium w-8 text-right">
                        {item.count}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

export default Analytics
