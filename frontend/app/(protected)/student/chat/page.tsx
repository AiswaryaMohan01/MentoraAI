'use client'
import { useState, useEffect, useRef, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import toast from 'react-hot-toast'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Navbar from '@/components/Navbar'
import CitationCard from '@/components/CitationCard'
import { studentApi } from '@/services/studentApi'
import { difyApi } from '@/services/dify'
import { Send, Bot, User, BookOpen, Loader2, ChevronDown } from 'lucide-react'

// ← dify_dataset_id added to Course interface
interface Course {
  id: number
  course_name: string
  dify_dataset_id?: string | null
}
interface Source { content: string; source: string; page?: number }
interface Message { role: 'user' | 'assistant'; content: string; sources?: Source[] }

function ChatContent() {
  const searchParams = useSearchParams()
  const initialCourseId = searchParams.get('courseId') ? Number(searchParams.get('courseId')) : null

  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourseId, setSelectedCourseId] = useState<number | null>(initialCourseId)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [showCourseMenu, setShowCourseMenu] = useState(false)
  const [conversationId, setConversationId] = useState<string>('')
  const [chatSessionId, setChatSessionId] = useState<number | null>(null)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  // Derived — no async fetch needed, dify_dataset_id comes with courses list
  const selectedCourse = courses.find(c => c.id === selectedCourseId) ?? null
  const selectedCourseDatasetId = selectedCourse?.dify_dataset_id ?? null
  const datasetReady = !!selectedCourseDatasetId

  useEffect(() => {
    studentApi.getEnrolledCourses().then(res => {
      setCourses(res.data)
      if (!selectedCourseId && res.data.length > 0) setSelectedCourseId(res.data[0].id)
    })
  }, [])

  // Reset conversation + messages when course changes
  useEffect(() => {
    if (!selectedCourseId) return
    setConversationId('')
    setMessages([])
    setChatSessionId(null)
    if (!selectedCourseDatasetId) {
      console.warn(`⚠️ No dataset_id for course ${selectedCourseId}`)
    }
  }, [selectedCourseId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || !selectedCourseId || loading) return
    const q = input.trim()
    setInput('')

    const userMessage: Message = { role: 'user', content: q }
    setMessages(prev => [...prev, userMessage])
    setLoading(true)

    try {
      const chatHistory = messages.map(m => ({ role: m.role, content: m.content }))

      if (!selectedCourseDatasetId) {
        console.warn(`⚠️ No dify_dataset_id for course ${selectedCourseId}`)
      }

      // Pass dataset_id directly from courses list — no extra API call
      const res = await difyApi.chat(
        q,
        selectedCourseId,
        chatHistory,
        conversationId,
        selectedCourseDatasetId  // ← passes correct KB ID
      )

      if (res.data.conversation_id) {
        setConversationId(res.data.conversation_id)
      }

      setMessages(prev => [...prev, {
        role: 'assistant',
        content: res.data.answer,
        sources: res.data.sources,
      }])

      try {
        const saveRes = await studentApi.saveChat(
          selectedCourseId,
          q,
          res.data.answer,
          chatSessionId
        )
        if (saveRes.data?.session_id) {
          setChatSessionId(saveRes.data.session_id)
        }
      } catch (e) {
        console.warn('Failed to save chat history')
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Chat failed')
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.'
      }])
    } finally { setLoading(false) }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  const speakText = (text: string) => {
    if (!window.speechSynthesis) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.onstart = () => setIsSpeaking(true)
    utterance.onend = () => setIsSpeaking(false)
    utterance.onerror = () => setIsSpeaking(false)
    window.speechSynthesis.speak(utterance)
  }

  const stopSpeaking = () => {
    window.speechSynthesis.cancel()
    setIsSpeaking(false)
  }

  return (
    <div className="flex flex-col h-screen bg-white">
      <Navbar role="student" />
      <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full px-4 py-4 overflow-hidden">
        {/* Course Selector */}
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-gray-900">AI Chat Tutor</h1>
            <p className="text-gray-600 text-sm">Ask questions about your course materials</p>
          </div>
          <div className="relative">
            <button
              onClick={() => setShowCourseMenu(!showCourseMenu)}
              className="flex items-center gap-2 bg-white border border-gray-300 hover:border-gray-400 rounded-lg px-4 py-2 text-sm text-gray-900 transition"
            >
              <BookOpen className="w-4 h-4 text-gray-600" />
              {selectedCourse?.course_name || 'Select course'}
              <ChevronDown className="w-3.5 h-3.5 text-gray-600" />
            </button>
            {showCourseMenu && (
              <div className="absolute right-0 mt-1 w-56 bg-white border border-gray-300 rounded-lg shadow-lg z-10 py-1">
                {courses.map(c => (
                  <button key={c.id}
                    onClick={() => { setSelectedCourseId(c.id); setShowCourseMenu(false) }}
                    className={`w-full text-left px-4 py-2.5 text-sm hover:bg-gray-50 transition ${c.id === selectedCourseId ? 'text-primary font-medium' : 'text-gray-900'}`}
                  >{c.course_name}</button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto space-y-4 pb-2 pr-1 bg-gray-50 rounded-lg p-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full gap-4 py-16">
              <div className="w-16 h-16 bg-gray-100 rounded-lg flex items-center justify-center">
                <Bot className="w-8 h-8 text-gray-600" />
              </div>
              <div className="text-center">
                <h3 className="text-gray-900 font-semibold">Mentora AI Tutor</h3>
                <p className="text-gray-600 text-sm mt-1">Ask me anything about your course materials</p>
                {!datasetReady && selectedCourse && (
                  <p className="text-yellow-600 text-xs mt-2">
                    ⚠️ No knowledge base found. Upload materials first.
                  </p>
                )}
              </div>
              {['Explain the main concepts', 'Summarize key points', 'Give me practice questions'].map(s => (
                <button key={s} onClick={() => setInput(s)}
                  className="bg-white border border-gray-300 hover:border-gray-400 text-gray-900 text-sm px-4 py-2 rounded-lg transition"
                >{s}</button>
              ))}
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className="space-y-2">
              {m.role === 'user' ? (
                <div className="bg-gray-100 rounded-lg px-4 py-3">
                  <div className="flex items-start gap-2">
                    <User className="w-4 h-4 text-gray-600 mt-0.5 flex-shrink-0" />
                    <p className="text-sm text-gray-900 leading-relaxed">{m.content}</p>
                  </div>
                </div>
              ) : (
                <div className="bg-white border border-gray-200 rounded-lg px-4 py-3">
                  <div className="flex items-start gap-2 mb-2">
                    <Bot className="w-4 h-4 text-gray-600 mt-0.5 flex-shrink-0" />
                    <span className="text-xs font-medium text-gray-600">AI Response</span>
                    {isSpeaking ? (
                      <button
                        onClick={stopSpeaking}
                        className="ml-2 p-1 rounded text-gray-400 hover:text-gray-600"
                      >
                        ⏹
                      </button>
                    ) : (
                      <button
                        onClick={() => speakText(m.content)}
                        className="ml-2 p-1 rounded text-gray-400 hover:text-gray-600"
                      >
                        🔊
                      </button>
                    )}
                  </div>
                  <div className="prose prose-sm max-w-none text-gray-900 
                    [&_table]:w-full [&_table]:border-collapse [&_table]:my-4
                    [&_th]:bg-gradient-to-r [&_th]:from-blue-500 [&_th]:to-blue-600 [&_th]:text-white 
                    [&_th]:font-semibold [&_th]:px-4 [&_th]:py-3 [&_th]:text-left [&_th]:border [&_th]:border-blue-600
                    [&_td]:px-4 [&_td]:py-3 [&_td]:border [&_td]:border-gray-300 [&_td]:bg-white
                    [&_tr:nth-child(even)_td]:bg-gray-50
                    [&_tr:hover_td]:bg-blue-50 [&_tr:hover_td]:transition-colors
                    [&_p]:my-2 [&_p]:leading-relaxed
                    [&_ul]:my-2 [&_ul]:ml-4 [&_li]:my-1
                    [&_strong]:font-semibold [&_strong]:text-gray-900
                    [&_code]:bg-gray-100 [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:rounded [&_code]:text-sm [&_code]:font-mono">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {m.content}
                    </ReactMarkdown>
                  </div>
                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-gray-100">
                      <CitationCard sources={m.sources} />
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="bg-white border border-gray-200 rounded-lg px-4 py-3">
              <div className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 text-gray-600 animate-spin" />
                <span className="text-sm text-gray-600">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        {!selectedCourseId ? (
          <div className="mt-4 p-4 bg-gray-50 border border-gray-300 rounded-lg text-gray-600 text-sm text-center">
            Select a course above to start chatting
          </div>
        ) : (
          <div className="mt-4 bg-white border border-gray-300 rounded-lg focus-within:border-primary transition">
            <textarea
              ref={inputRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                datasetReady
                  ? 'Ask a question about your course material...'
                  : 'No knowledge base — upload materials first'
              }
              rows={1}
              className="w-full bg-transparent text-gray-900 placeholder-gray-400 px-4 py-3 text-sm resize-none focus:outline-none"
              style={{ maxHeight: '120px' }}
            />
            <div className="flex items-center justify-between px-3 pb-3 pt-1">
              <span className="text-gray-600 text-xs">Enter to send · Shift+Enter for newline</span>
              <button
                onClick={handleSend}
                disabled={!input.trim() || loading}
                className="w-9 h-9 bg-primary hover:bg-primary/90 disabled:opacity-40 text-white rounded-lg flex items-center justify-center transition"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-white" />}>
      <ChatContent />
    </Suspense>
  )
}
