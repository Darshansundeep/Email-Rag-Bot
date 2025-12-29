import React, { useEffect, useState } from 'react'
import { useEmailStore } from '@/stores'
import { api } from '@/lib/api'
import { Card, CardHeader, CardContent, CardTitle, Button, Modal, EmptyState, Loading, ErrorState } from '@/components/ui'
import { Plus, Mail, RefreshCw, Trash2, Globe, FileText } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

export const EmailConnections: React.FC = () => {
  const connections = useEmailStore((state) => state.connections)
  const setConnections = useEmailStore((state) => state.setConnections)
  const updateConnection = useEmailStore((state) => state.updateConnection)
  const removeConnection = useEmailStore((state) => state.removeConnection)
  
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [syncingConnectionId, setSyncingConnectionId] = useState<string | null>(null)

  useEffect(() => {
    loadConnections()
  }, [])

  const loadConnections = async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      const response = await api.emailConnections.list()
      setConnections(response.data)
    } catch (err: any) {
      setError(err.message || 'Failed to load connections')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSync = async (id: string) => {
    setSyncingConnectionId(id)
    updateConnection(id, { status: 'syncing' })
    
    try {
      await api.emailConnections.sync(id)
      await loadConnections()
    } catch (err: any) {
      updateConnection(id, { status: 'error' })
      setError(err.message || 'Sync failed')
    } finally {
      setSyncingConnectionId(null)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this connection?')) return
    
    try {
      await api.emailConnections.delete(id)
      removeConnection(id)
    } catch (err: any) {
      setError(err.message || 'Failed to delete connection')
    }
  }

  const handleAddGmail = async () => {
    try {
      const response = await api.emailConnections.getOAuthUrl('gmail')
      window.location.href = response.data.url
    } catch (err: any) {
      setError(err.message || 'Failed to initiate Gmail OAuth')
    }
  }

  const handleAddOutlook = async () => {
    try {
      const response = await api.emailConnections.getOAuthUrl('outlook')
      window.location.href = response.data.url
    } catch (err: any) {
      setError(err.message || 'Failed to initiate Outlook OAuth')
    }
  }

  if (isLoading) {
    return <Loading size="lg" text="Loading connections..." />
  }

  if (error) {
    return <ErrorState message={error} onRetry={loadConnections} />
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Email Connections</h1>
          <p className="text-gray-600">Manage your email accounts and sync emails</p>
        </div>
        <Button onClick={() => setIsModalOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Add Connection
        </Button>
      </div>

      {/* Connections List */}
      {connections.length === 0 ? (
        <Card>
          <CardContent className="p-12">
            <EmptyState
              icon={<Mail className="h-12 w-12 mx-auto" />}
              title="No email connections"
              description="Connect your email accounts to start querying and analyzing emails"
              action={{
                label: 'Add Connection',
                onClick: () => setIsModalOpen(true)
              }}
            />
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {connections.map((connection) => (
            <Card key={connection.id}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`h-12 w-12 rounded-lg flex items-center justify-center ${
                      connection.provider === 'gmail' ? 'bg-red-100' :
                      connection.provider === 'outlook' ? 'bg-blue-100' :
                      'bg-gray-100'
                    }`}>
                      {connection.provider === 'gmail' || connection.provider === 'outlook' ? (
                        <Globe className="h-6 w-6 text-gray-700" />
                      ) : (
                        <FileText className="h-6 w-6 text-gray-700" />
                      )}
                    </div>
                    <div>
                      <CardTitle className="text-lg">{connection.name}</CardTitle>
                      <p className="text-sm text-gray-600">{connection.email}</p>
                    </div>
                  </div>
                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                    connection.status === 'connected' ? 'bg-green-100 text-green-700' :
                    connection.status === 'syncing' ? 'bg-yellow-100 text-yellow-700' :
                    connection.status === 'error' ? 'bg-red-100 text-red-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {connection.status}
                  </span>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Emails Synced</span>
                    <span className="font-medium">{connection.emailCount.toLocaleString()}</span>
                  </div>
                  {connection.lastSync && (
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600">Last Sync</span>
                      <span className="font-medium">{formatRelativeTime(connection.lastSync)}</span>
                    </div>
                  )}
                  <div className="flex gap-2 pt-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="flex-1"
                      onClick={() => handleSync(connection.id)}
                      disabled={syncingConnectionId === connection.id}
                    >
                      {syncingConnectionId === connection.id ? (
                        <>
                          <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                          Syncing...
                        </>
                      ) : (
                        <>
                          <RefreshCw className="h-4 w-4 mr-2" />
                          Sync
                        </>
                      )}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      onClick={() => handleDelete(connection.id)}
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

      {/* Add Connection Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Add Email Connection"
      >
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4">
            <Button
              variant="outline"
              className="h-24 flex-col"
              onClick={handleAddGmail}
            >
              <div className="h-10 w-10 bg-red-100 rounded-lg flex items-center justify-center mb-2">
                <Globe className="h-5 w-5 text-red-600" />
              </div>
              <span className="font-medium">Connect Gmail</span>
            </Button>
            <Button
              variant="outline"
              className="h-24 flex-col"
              onClick={handleAddOutlook}
            >
              <div className="h-10 w-10 bg-blue-100 rounded-lg flex items-center justify-center mb-2">
                <Globe className="h-5 w-5 text-blue-600" />
              </div>
              <span className="font-medium">Connect Outlook</span>
            </Button>
            <Button
              variant="outline"
              className="h-24 flex-col"
              onClick={() => {
                // TODO: Implement local file upload
                alert('Local file upload coming soon!')
              }}
            >
              <div className="h-10 w-10 bg-gray-100 rounded-lg flex items-center justify-center mb-2">
                <FileText className="h-5 w-5 text-gray-600" />
              </div>
              <span className="font-medium">Upload Local Files</span>
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

export default EmailConnections
