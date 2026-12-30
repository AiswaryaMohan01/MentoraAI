'use client'
import { useState, useEffect, useRef } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import ReactMarkdown from 'react-markdown'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { getToken } from '@/utils/auth'
import { coursesApi } from '@/services/api'
import { difyApi } from '@/services/dify'
import { Send, Bot, User, BookOpen, Sparkles, FileText } from 'lucide-react'

interface Course { 
  id: number
  course_name: string
  dify_dataset_id?: string | null
}
interface Message { role: 'user' | 'assistant'; content: string; sources?: any[] }

export default function ChatPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourseId, setSelectedCourseId] = useState<number | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingCourses, setLoadingCourses] = useState(true)
  const [conversationId, setConversationId] = useState<string>('')

  // Derived — no async fetch needed, dify_dataset_id comes with courses list
  const selectedCourse = courses.find(c => c.id === selectedCourseId)
  const selectedCourseDatasetId = selectedCourse?.dify_dataset_id ?? null

  useEffect(() => {
    if (!getToken()) { router.replace('/login'); return }
    const load = async () => {
      try {
        const res = await coursesApi.enrolled()
        setCourses(res.data)
        const urlCourseId = searchParams.get('courseId')
        if (urlCourseId) setSelectedCourseId(Number(urlCourseId))
        else if (res.data.length > 0) setSelectedCourseId(res.data[0].id)
      } catch { toast.error('Failed to load courses') }
      finally { setLoadingCourses(false) }
    }
    load()
  }, [])

  // Reset conversation when course changes
  useEffect(() => {
    if (!selectedCourseId) return
    setConversationId('')
    setMessages([])
  }, [selectedCourseId])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || !selectedCourseId || loading) return

    const userMessage: Message = { role: 'user', content: input }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    const history = messages.map(m => ({ role: m.role, content: m.content }))

    try {
      if (!selectedCourseDatasetId) {
        console.warn(`⚠️ No dify_dataset_id for course ${selectedCourseId}`)
      }
      const res = await difyApi.chat(
        input,
        selectedCourseId,
        history,
        conversationId,
        selectedCourseDatasetId  // passed from courses list, no extra API call
      )
      
      if (res.data.conversation_id) {
        setConversationId(res.data.conversation_id)
      }
      
      const aiMessage: Message = {
        role: 'assistant',
        content: res.data.answer,
        sources: res.data.sources,
      }
      setMessages(prev => [...prev, aiMessage])
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'AI query failed')
      setMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, something went wrong. Please try again.' }])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  const suggestedQuestions = [
    'Summarize the key concepts from the materials',
    'What are the most important topics for the exam?',
    'Explain the main theory in simple terms',
    'Give me practice questions on this topic',
  ]

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col">
      <Navbar role="student" />
      <div className="flex flex-1 overflow-hidden max-w-7xl mx-auto w-full px-4 py-4 gap-4">
        {/* Sidebar */}
        <div className="w-72 flex-shrink-0 flex flex-col gap-4">
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
            <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
              <BookOpen className="w-4 h-4" /> Select Course
            </h3>
            {loadingCourses ? (
              <div className="space-y-2">
                {[1,2,3].map(i => <div key={i} className="h-10 bg-slate-700 rounded-lg animate-pulse" />)}
              </div>
            ) : courses.length === 0 ? (
              <p className="text-slate-500 text-sm">No enrolled courses. Enroll first.</p>
            ) : (
              <div className="space-y-1.5">
                {courses.map(course => (
                  <button
                    key={course.id}
                    onClick={() => setSelectedCourseId(course.id)}
                    className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition ${
                      selectedCourseId === course.id
                        ? 'bg-indigo-600 text-white'
                        : 'text-slate-400 hover:bg-slate-700 hover:text-white'
                    }`}
                  >
                    {course.course_name}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Suggestions */}
          {messages.length === 0 && (
            <div className="bg-slate-800 border border-slate-700 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-yellow-400" /> Suggested Questions
              </h3>
              <div className="space-y-1.5">
                {suggestedQuestions.map(q => (
                  <button
                    key={q}
                    onClick={() => setInput(q)}
                    className="w-full text-left text-xs text-slate-400 hover:text-indigo-300 p-2 rounded-lg hover:bg-slate-700 transition"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Chat area */}
        <div className="flex-1 flex flex-col bg-slate-800 border border-slate-700 rounded-xl overflow-hidden">
          {/* Chat header */}
          <div className="px-5 py-4 border-b border-slate-700 flex items-center gap-3">
            <div className="w-9 h-9 bg-indigo-600/20 rounded-lg flex items-center justify-center">
              <Bot className="w-5 h-5 text-indigo-400" />
            </div>
            <div>
              <h2 className="font-semibold text-white text-sm">Mentora AI Tutor</h2>
              <p className="text-slate-400 text-xs">
                {selectedCourse
                  ? `📚 ${selectedCourse.course_name}${selectedCourseDatasetId ? ' · KB Ready' : ' · No KB attached'}`
                  : 'Select a course to start'}
              </p>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full text-center py-12">
                <div className="w-16 h-16 bg-indigo-600/20 rounded-2xl flex items-center justify-center mb-4">
                  <Bot className="w-8 h-8 text-indigo-400" />
                </div>
                <h3 className="text-white font-semibold mb-2">Your AI Tutor is Ready</h3>
                <p className="text-slate-400 text-sm max-w-sm">
                  Ask any question about your course materials. I'll search through the documents and give you accurate, cited answers.
                </p>
                {!selectedCourseDatasetId && selectedCourse && (
                  <p className="text-yellow-500 text-xs mt-3">
                    ⚠️ No knowledge base found for this course. Upload materials first.
                  </p>
                )}
              </div>
            )}

            {messages.map((msg, idx) => (
              <div key={idx} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 bg-indigo-600/20 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                    <Bot className="w-4 h-4 text-indigo-400" />
                  </div>
                )}
                <div className={`max-w-[75%] ${msg.role === 'user' ? 'order-1' : ''}`}>
                  <div className={`rounded-2xl px-4 py-3 ${
                    msg.role === 'user'
                      ? 'bg-indigo-600 text-white rounded-tr-sm'
                      : 'bg-slate-700 text-slate-100 rounded-tl-sm'
                  }`}>
                    {msg.role === 'assistant' ? (
                      <div className="prose-mentora text-sm">
                        <ReactMarkdown>{msg.content}</ReactMarkdown>
                      </div>
                    ) : (
                      <p className="text-sm">{msg.content}</p>
                    )}
                  </div>
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {msg.sources.slice(0, 2).map((src, i) => (
                        <div key={i} className="flex items-start gap-1.5 text-xs text-slate-500">
                          <FileText className="w-3 h-3 mt-0.5 flex-shrink-0 text-slate-600" />
                          <span>{src.source}{src.page ? ` (p.${src.page})` : ''}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="w-8 h-8 bg-slate-600 rounded-lg flex items-center justify-center flex-shrink-0 mt-1">
                    <User className="w-4 h-4 text-slate-300" />
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 bg-indigo-600/20 rounded-lg flex items-center justify-center flex-shrink-0">
                  <Bot className="w-4 h-4 text-indigo-400" />
                </div>
                <div className="bg-slate-700 rounded-2xl rounded-tl-sm px-4 py-3">
                  <div className="flex gap-1.5 items-center">
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:0ms]" />
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:150ms]" />
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:300ms]" />
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-slate-700">
            <div className="flex gap-3">
              <textarea
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={!selectedCourseId || loading}
                placeholder={selectedCourseId ? 'Ask anything about your course materials...' : 'Select a course first'}
                rows={1}
                className="flex-1 bg-slate-700 border border-slate-600 rounded-xl px-4 py-3 text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500 resize-none text-sm"
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || !selectedCourseId || loading}
                className="w-11 h-11 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-xl flex items-center justify-center transition flex-shrink-0"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-600 mt-2 text-center">Press Enter to send · Shift+Enter for new line</p>
          </div>
        </div>
      </div>
    </div>
  )
}
