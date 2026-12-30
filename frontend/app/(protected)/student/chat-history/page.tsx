'use client'
import { useState, useEffect } from 'react'
import Navbar from '@/components/Navbar'
import { studentApi } from '@/services/studentApi'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { BookOpen, MessageSquare } from 'lucide-react'

interface SessionItem {
  id: number
  title: string
  created_at: string
}

interface CourseSessions {
  course_id: number
  course_name: string
  sessions: SessionItem[]
}

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export default function ChatHistoryPage() {
  const [courses, setCourses] = useState<CourseSessions[]>([])
  const [loading, setLoading] = useState(true)
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null)
  const [messagesBySession, setMessagesBySession] = useState<Record<number, ChatMessage[]>>({})
  const [loadingSessionId, setLoadingSessionId] = useState<number | null>(null)

  useEffect(() => {
    const load = async () => {
      try {
        const res = await studentApi.getChatSessions()
        setCourses(res.data)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })

  const handleSessionClick = async (sessionId: number) => {
    if (activeSessionId === sessionId) {
      setActiveSessionId(null)
      return
    }
    setActiveSessionId(sessionId)
    if (!messagesBySession[sessionId]) {
      setLoadingSessionId(sessionId)
      try {
        const res = await studentApi.getChatSessionMessages(sessionId)
        setMessagesBySession(prev => ({ ...prev, [sessionId]: res.data }))
      } finally {
        setLoadingSessionId(null)
      }
    }
  }

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-6xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Chat History</h1>
          <p className="text-gray-600 mt-1">Previous conversations grouped by course</p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
          </div>
        ) : courses.length === 0 ? (
          <div className="bg-white border border-dashed border-gray-300 rounded-xl p-12 text-center">
            <MessageSquare className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-600">No chat history yet</p>
          </div>
        ) : (
          <div className="space-y-6">
            {courses.map(course => (
              <div key={course.course_id} className="bg-white border border-gray-200 rounded-xl p-5">
                <div className="flex items-center gap-2 mb-4">
                  <BookOpen className="w-4 h-4 text-primary" />
                  <h2 className="font-semibold text-gray-900">{course.course_name}</h2>
                </div>

                {course.sessions.length === 0 ? (
                  <p className="text-sm text-gray-500">No conversations yet.</p>
                ) : (
                  <div className="space-y-3">
                    {course.sessions.map(session => (
                      <div key={session.id} className="border border-gray-200 rounded-lg">
                        <button
                          onClick={() => handleSessionClick(session.id)}
                          className="w-full text-left px-4 py-3 flex items-center justify-between hover:bg-gray-50"
                        >
                          <div>
                            <p className="text-sm font-medium text-gray-900">{session.title}</p>
                            <p className="text-xs text-gray-500">{formatDate(session.created_at)}</p>
                          </div>
                          <span className="text-xs text-gray-400">
                            {activeSessionId === session.id ? 'Hide' : 'View'}
                          </span>
                        </button>

                        {activeSessionId === session.id && (
                          <div className="border-t border-gray-200 px-4 py-3 space-y-3 bg-gray-50">
                            {loadingSessionId === session.id ? (
                              <p className="text-sm text-gray-500">Loading messages...</p>
                            ) : (messagesBySession[session.id]?.length || 0) === 0 ? (
                              <p className="text-sm text-gray-500">No messages found.</p>
                            ) : (
                              <div className="space-y-3">
                                {messagesBySession[session.id].map(msg => (
                                  <div key={msg.id} className={msg.role === 'user' ? 'text-right' : 'text-left'}>
                                    <div
                                      className={`inline-block max-w-[90%] px-3 py-2 rounded-lg text-sm ${
                                        msg.role === 'user'
                                          ? 'bg-primary text-white'
                                          : 'bg-white border border-gray-200 text-gray-900'
                                      }`}
                                    >
                                      {msg.role === 'assistant' ? (
                                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                                      ) : (
                                        msg.content
                                      )}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
