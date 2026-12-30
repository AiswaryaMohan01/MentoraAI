'use client'
import { useState, useEffect, useCallback } from 'react'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { studentApi } from '@/services/studentApi'
import { ClipboardList, Clock, ChevronRight, Trophy, CheckCircle, XCircle, AlertCircle } from 'lucide-react'

interface Exam { id: number; exam_title: string; course_id: number; exam_date: string | null; course_name?: string }
interface Question { id: number; question_text: string; option_a: string; option_b: string; option_c: string; option_d: string }

type Phase = 'list' | 'taking' | 'submitted'

export default function ExamsPage() {
  const [exams, setExams] = useState<Exam[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [activeExam, setActiveExam] = useState<Exam | null>(null)
  const [answers, setAnswers] = useState<Record<number, string>>({})
  const [phase, setPhase] = useState<Phase>('list')
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [timeLeft, setTimeLeft] = useState(0)
  const [courses, setCourses] = useState<any[]>([])

  useEffect(() => {
    studentApi.getEnrolledCourses().then(res => {
      setCourses(res.data)
      fetchExams(res.data.map((c: any) => c.id))
    })
  }, [])

  const fetchExams = async (courseIds: number[]) => {
    try {
      const allExams: Exam[] = []
      for (const id of courseIds) {
        const res = await studentApi.getExams(id)
        const examsWithCourse = res.data.map((e: Exam) => ({
          ...e,
          course_name: courses.find(c => c.id === id)?.course_name || `Course ${id}`
        }))
        allExams.push(...examsWithCourse)
      }
      setExams(allExams)
    } catch { toast.error('Failed to load exams') }
  }

  useEffect(() => {
    if (phase === 'taking' && timeLeft > 0) {
      const t = setTimeout(() => setTimeLeft(t => t - 1), 1000)
      return () => clearTimeout(t)
    }
    if (phase === 'taking' && timeLeft === 0 && questions.length > 0) {
      toast('Time is up! Submitting automatically.', { icon: '⏰' })
      handleSubmit()
    }
  }, [phase, timeLeft])

  const startExam = async (exam: Exam) => {
    setLoading(true)
    try {
      const res = await studentApi.getExamQuestions(exam.id)
      setQuestions(res.data)
      setActiveExam(exam)
      setAnswers({})
      setTimeLeft(res.data.length * 90) // 90s per question
      setPhase('taking')
    } catch { toast.error('Failed to load exam') }
    finally { setLoading(false) }
  }

  const handleSubmit = async () => {
    if (!activeExam) return
    // Convert answers object to dict format: {question_id: "A"}
    const answersDict: Record<string, string> = {}
    Object.entries(answers).forEach(([qId, answer]) => {
      answersDict[qId] = answer
    })
    setLoading(true)
    try {
      const res = await studentApi.submitExam(activeExam.id, answersDict)
      setResult(res.data)
      setPhase('submitted')
      toast.success('Exam submitted successfully!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Submission failed')
    } finally { setLoading(false) }
  }

  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60).toString().padStart(2, '0')
    const s = (secs % 60).toString().padStart(2, '0')
    return `${m}:${s}`
  }

  const answered = Object.keys(answers).length
  const total = questions.length

  if (phase === 'taking' && activeExam) return (
    <div className="min-h-screen bg-section">
      <div className="sticky top-0 z-10 bg-white border-b border-gray-200 px-4 py-3">
        <div className="max-w-3xl mx-auto flex items-center justify-between">
          <div>
            <h2 className="text-gray-900 font-semibold">{activeExam.exam_title}</h2>
            <p className="text-gray-600 text-sm">{answered}/{total} answered</p>
          </div>
          <div className="flex items-center gap-4">
            <span className={`flex items-center gap-1.5 font-mono text-sm font-bold ${timeLeft < 60 ? 'text-red-600' : 'text-gray-700'}`}>
              <Clock className="w-4 h-4" />
              {formatTime(timeLeft)}
            </span>
            <button onClick={handleSubmit} disabled={loading}
              className="bg-primary hover:bg-primary-700 disabled:opacity-50 text-white px-4 py-2 rounded-xl text-sm font-medium transition"
            >
              {loading ? 'Submitting...' : 'Submit Exam'}
            </button>
          </div>
        </div>
        {/* Progress bar */}
        <div className="max-w-3xl mx-auto mt-2 h-1.5 bg-gray-200 rounded-full overflow-hidden">
          <div className="h-full bg-primary transition-all" style={{ width: total ? `${(answered/total)*100}%` : '0%' }} />
        </div>
      </div>
      <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
        {questions.map((q, idx) => (
          <div key={q.id} className={`bg-white border rounded-xl p-6 ${answers[q.id] ? 'border-primary' : 'border-gray-200'}`}>
            <p className="text-gray-600 text-xs mb-2">Question {idx + 1} of {total}</p>
            <p className="text-gray-900 font-medium mb-5 leading-relaxed">{q.question_text}</p>
            <div className="grid grid-cols-1 gap-3">
              {(['a', 'b', 'c', 'd'] as const).map(opt => {
                const text = q[`option_${opt}` as keyof Question] as string
                if (!text) return null
                const selected = answers[q.id] === opt.toUpperCase()
                return (
                  <button key={opt} onClick={() => setAnswers(prev => ({ ...prev, [q.id]: opt.toUpperCase() }))}
                    className={`flex items-center gap-3 p-3.5 rounded-xl border text-left text-sm transition ${
                      selected
                        ? 'bg-primary/10 border-primary text-gray-900'
                        : 'bg-gray-50 border-gray-200 text-gray-700 hover:border-gray-300'
                    }`}
                  >
                    <span className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${
                      selected ? 'bg-primary text-white' : 'bg-gray-200 text-gray-600'
                    }`}>{opt.toUpperCase()}</span>
                    {text}
                  </button>
                )
              })}
            </div>
          </div>
        ))}
        <div className="text-center pb-8">
          <button onClick={handleSubmit} disabled={loading}
            className="bg-primary hover:bg-primary-700 disabled:opacity-50 text-white px-8 py-3 rounded-xl font-medium transition"
          >
            {loading ? 'Submitting...' : 'Submit Exam'}
          </button>
        </div>
      </div>
    </div>
  )

  if (phase === 'submitted' && result) {
    const pct = Math.round((result.score / result.total_marks) * 100)
    return (
      <div className="min-h-screen bg-section">
        <Navbar role="student" />
        <div className="max-w-2xl mx-auto px-4 py-16 text-center">
          <div className={`w-24 h-24 mx-auto mb-6 rounded-full flex items-center justify-center ${
            pct >= 80 ? 'bg-green-100' : pct >= 50 ? 'bg-yellow-100' : 'bg-red-100'
          }`}>
            {pct >= 80 ? <Trophy className="w-12 h-12 text-green-600" />
              : pct >= 50 ? <CheckCircle className="w-12 h-12 text-yellow-600" />
              : <XCircle className="w-12 h-12 text-red-600" />}
          </div>
          <h2 className="text-3xl font-bold text-gray-900 mb-2">
            {pct >= 80 ? 'Excellent!' : pct >= 50 ? 'Good job!' : 'Keep practicing!'}
          </h2>
          <p className="text-gray-600 mb-8">Exam submitted successfully</p>
          <div className="grid grid-cols-3 gap-4 mb-8">
            {[
              { label: 'Score', value: `${result.score}/${result.total_marks}` },
              { label: 'Percentage', value: `${pct}%` },
              { label: 'Rank', value: result.rank ? `#${result.rank}` : 'N/A' },
            ].map(({ label, value }) => (
              <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
                <p className="text-gray-600 text-xs mb-1">{label}</p>
                <p className="text-gray-900 text-2xl font-bold">{value}</p>
              </div>
            ))}
          </div>
          <div className="flex items-center justify-center gap-3">
            <button onClick={() => setPhase('list')} className="bg-primary hover:bg-primary-700 text-white px-6 py-2.5 rounded-xl transition">
              Back to Exams
            </button>
            <a href="/student/results" className="bg-gray-100 hover:bg-gray-200 text-gray-700 px-6 py-2.5 rounded-xl transition">
              View All Results
            </a>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Exams</h1>
          <p className="text-gray-600 mt-1">{exams.length} exam(s) available</p>
        </div>
        {exams.length === 0 ? (
          <div className="text-center py-16">
            <ClipboardList className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-600">No exams available yet</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {exams.map(exam => (
              <div key={exam.id} className="bg-white border border-gray-200 hover:border-primary rounded-xl p-5 transition">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-gray-900 font-semibold">{exam.exam_title}</h3>
                    <p className="text-primary text-sm mt-0.5">{exam.course_name}</p>
                  </div>
                  <ClipboardList className="w-5 h-5 text-gray-400" />
                </div>
                {exam.exam_date && (
                  <p className="text-gray-600 text-xs mb-4 flex items-center gap-1.5">
                    <Clock className="w-3 h-3" />
                    {new Date(exam.exam_date).toLocaleDateString()}
                  </p>
                )}
                <button onClick={() => startExam(exam)} disabled={loading}
                  className="flex items-center gap-2 bg-primary hover:bg-primary-700 disabled:opacity-50 text-white text-sm px-4 py-2 rounded-xl transition"
                >
                  Start Exam <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
