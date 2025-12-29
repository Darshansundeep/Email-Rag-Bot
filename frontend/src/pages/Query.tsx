import React, { useEffect, useState, useRef } from 'react'
import { useQueryStore, useEmailStore } from '@/stores'
import { api } from '@/lib/api'
import { Card, CardHeader, CardContent, CardTitle, Button, EmptyState, Loading, ErrorState } from '@/components/ui'
import { Send, MessageSquare, Trash2, Copy, Check } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

export const Query: React.FC = () => {
  const messages = useQueryStore((state) => state.messages)
  const currentQuery = useQueryStore((state) => state.currentQuery)
  const isStreaming = useQueryStore((state) => state.isStreaming)
  const isLoading = useQueryStore((state) => state.isLoading)
  const error = useQueryStore((state) => state.error)
  
  const connections = useEmailStore((state) => state.connections)
  
  const setCurrentQuery = useQueryStore((state) => state.setCurrentQuery)
  const addMessage = useQueryStore((state) => state.addMessage)
  const updateLastMessage = useQueryStore((state) => state.updateLastMessage)
  const clearMessages = useQueryStore((state) => state.clearMessages)
  const setStreaming = useQueryStore((state) => state.setStreaming)
  const setLoading = useQueryStore((state) => state.setLoading)
  const setError = useQueryStore((state) => state.setError)
  const addQueryToHistory = useQueryStore((state) => state.addQueryToHistory)
  
  const [copiedMessageId, setCopiedMessageId] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!currentQuery.trim() || isStreaming) return
    
    const userMessage = {
      role: 'user' as const,
      content: currentQuery,
      timestamp: new Date().toISOString(),
    }
    
    addMessage(userMessage)
    setCurrentQuery('')
    setStreaming(true)
    setError(null)

    try {
      // Get selected connection IDs (all connections by default)
      const connectionIds = connections.map((c) => c.id)
      
      // Make API call
      const response = await api.query.ask({
        query: userMessage.content,
        connection_ids: connectionIds,
      })

      // Add assistant message
      const assistantMessage = {
        role: 'assistant' as const,
        content: response.data.response,
        timestamp: new Date().toISOString(),
        sources: response.data.sources,
      }
      
      addMessage(assistantMessage)
      
      // Add to history
      addQueryToHistory({
        id: response.data.id,
        query: userMessage.content,
        response: response.data.response,
        timestamp: new Date().toISOString(),
        sources: response.data.sources,
        connectionIds,
      })
    } catch (err: any) {
      setError(err.message || 'Failed to get response')
      addMessage({
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your query. Please try again.',
        timestamp: new Date().toISOString(),
      })
    } finally {
      setStreaming(false)
      setLoading(false)
    }
  }

  const handleClear = () => {
    if (confirm('Are you sure you want to clear this conversation?')) {
      clearMessages()
    }
  }

  const handleCopy = (content: string, messageId: string) => {
    navigator.clipboard.writeText(content)
    setCopiedMessageId(messageId)
    setTimeout(() => setCopiedMessageId(null), 2000)
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Query</h1>
          <p className="text-gray-600">Ask questions about your emails</p>
        </div>
        {messages.length > 0 && (
          <Button
            variant="outline"
            onClick={handleClear}
          >
            <Trash2 className="h-4 w-4 mr-2" />
            Clear
          </Button>
        )}
      </div>

      {/* Messages */}
      <Card className="flex-1 flex flex-col overflow-hidden">
        <CardContent className="flex-1 overflow-y-auto p-4">
          {messages.length === 0 ? (
            <EmptyState
              icon={<MessageSquare className="h-12 w-12 mx-auto" />}
              title="Start a conversation"
              description="Ask a question about your emails and I'll help you find answers"
            />
          ) : (
            <div className="space-y-4">
              {messages.map((message, idx) => (
                <div
                  key={idx}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-2xl rounded-lg p-4 ${
                      message.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-100 text-gray-900'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1">
                        <p className="whitespace-pre-wrap">{message.content}</p>
                        {message.sources && message.sources.length > 0 && (
                          <div className="mt-3 pt-3 border-t border-gray-300">
                            <p className="text-xs font-medium mb-2">Sources:</p>
                            <ul className="text-xs space-y-1">
                              {message.sources.map((source, i) => (
                                <li key={i} className="flex items-center gap-1">
                                  <span className="w-1.5 h-1.5 bg-blue-600 rounded-full" />
                                  {source}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                      <button
                        onClick={() => handleCopy(message.content, `${idx}`)}
                        className="flex-shrink-0 opacity-50 hover:opacity-100 transition-opacity"
                      >
                        {copiedMessageId === `${idx}` ? (
                          <Check className="h-4 w-4" />
                        ) : (
                          <Copy className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                    <p className={`text-xs mt-2 ${
                      message.role === 'user' ? 'text-blue-200' : 'text-gray-500'
                    }`}>
                      {formatRelativeTime(message.timestamp)}
                    </p>
                  </div>
                </div>
              ))}
              {isStreaming && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 rounded-lg p-4">
                    <div className="flex items-center gap-1">
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </CardContent>

        {/* Input */}
        <div className="border-t border-gray-200 p-4">
          {error && (
            <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}
          <form onSubmit={handleSubmit} className="flex gap-2">
            <textarea
              ref={inputRef}
              value={currentQuery}
              onChange={(e) => setCurrentQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your emails... (Press Enter to send, Shift+Enter for new line)"
              disabled={isStreaming || isLoading}
              rows={1}
              className="flex-1 px-4 py-3 border border-gray-300 rounded-lg resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
              style={{ minHeight: '48px', maxHeight: '200px' }}
            />
            <Button
              type="submit"
              disabled={!currentQuery.trim() || isStreaming || isLoading}
              className="px-6"
            >
              {isStreaming || isLoading ? (
                <Loading size="sm" />
              ) : (
                <Send className="h-5 w-5" />
              )}
            </Button>
          </form>
        </div>
      </Card>
    </div>
  )
}

export default Query
