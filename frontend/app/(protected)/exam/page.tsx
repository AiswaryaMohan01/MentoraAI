'use client'
import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { getToken } from '@/utils/auth'
import { coursesApi, examsApi, resultsApi } from '@/services/api'
import { ClipboardList, CheckCircle, XCircle, Clock, Award, ChevronRight, BookOpen } from 'lucide-react'

interface Course { id: number; course_name: string }
interface Exam { id: number; exam_title: string; duration_minutes: number; questions: Question[] }
interface Question {
  id: number; question_text: string
  option_a: string; option_b: string; option_c: string; option_d: string; marks: number
}

type ExamState = 'browse' | 'taking' | 'submitted'

export default function ExamPage() {
  const router = useRouter()
  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourse, setSelectedCourse] = useState<number | null>(null)
  const [exams, setExams] = useState<Exam[]>([])
  const [activeExam, setActiveExam] = useState<Exam | null>(null)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [examState, setExamState] = useState<ExamState>('browse')
  const [result, setResult] = useState<any>(null)
  const [timeLeft, setTimeLeft] = useState(0)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!getToken()) { router.replace('/login'); return }
    const load = async () => {
      try {
        const res = await coursesApi.enrolled()
        setCourses(res.data)
        if (res.data.length > 0) setSelectedCourse(res.data[0].id)
      } catch { toast.error('Failed to load courses') }
    }
    load()
  }, [])

  useEffect(() => {
    if (selectedCourse) loadExams(selectedCourse)
  }, [selectedCourse])

  useEffect(() => {
    if (examState !== 'taking' || timeLeft <= 0) return
    const t = setInterval(() => {
      setTimeLeft(s => {
        if (s <= 1) { clearInterval(t); handleSubmit(); return 0 }
        return s - 1
      })
    }, 1000)
    return () => clearInterval(t)
  }, [examState, timeLeft])

  const loadExams = async (courseId: number) => {
    try {
      const res = await examsApi.listByCourse(courseId)
      setExams(res.data)
    } catch { toast.error('Failed to load exams') }
  }

  const startExam = async (exam: Exam) => {
    try {
      const res = await examsApi.get(exam.id)
      setActiveExam(res.data)
      setAnswers({})
      setTimeLeft(exam.duration_minutes * 60)
      setExamState('taking')
    } catch { toast.error('Failed to load exam') }
  }

  const handleSubmit = async () => {
    if (!activeExam) return
    setLoading(true)
    try {
      const res = await examsApi.submit(activeExam.id, answers)
      setResult(res.data)
      setExamState('submitted')
      toast.success('Exam submitted!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to submit')
    } finally {
      setLoading(false)
    }
  }

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0')
    const s = (seconds % 60).toString().padStart(2, '0')
    return `${m}:${s}`
  }

  const options = ['A', 'B', 'C', 'D'] as const
  const optionKeys = { A: 'option_a', B: 'option_b', C: 'option_c', D: 'option_d' }

  // Result view
  if (examState === 'submitted' && result) {
    const pct = Math.round((result.score / result.total_marks) * 100)
    const passed = pct >= 50
    return (
      <div className="min-h-screen bg-slate-900">
        <Navbar role="student" />
        <div className="max-w-2xl mx-auto px-4 py-12">
          <div className="bg-slate-800 border border-slate-700 rounded-2xl p-8 text-center">
            <div className={`w-20 h-20 mx-auto rounded-full flex items-center justify-center mb-5 ${passed ? 'bg-green-500/20' : 'bg-red-500/20'}`}>
              {passed ? <CheckCircle className="w-10 h-10 text-green-400" /> : <XCircle className="w-10 h-10 text-red-400" />}
            </div>
            <h2 className="text-2xl font-bold text-white mb-1">{passed ? '🎉 Congratulations!' : 'Keep Studying!'}</h2>
            <p className="text-slate-400 mb-6">{passed ? 'You passed the exam!' : 'You can do better next time.'}</p>
            <div className="grid grid-cols-3 gap-4 mb-6">
              <div className="bg-slate-700/50 rounded-xl p-4">
                <p className="text-3xl font-bold text-white">{pct}%</p>
                <p className="text-slate-400 text-sm mt-1">Score</p>
              </div>
              <div className="bg-slate-700/50 rounded-xl p-4">
                <p className="text-3xl font-bold text-white">{result.score}/{result.total_marks}</p>
                <p className="text-slate-400 text-sm mt-1">Marks</p>
              </div>
              {result.rank && (
                <div className="bg-slate-700/50 rounded-xl p-4">
                  <p className="text-3xl font-bold text-yellow-400">#{result.rank}</p>
                  <p className="text-slate-400 text-sm mt-1">Rank</p>
                </div>
              )}
            </div>
            <button
              onClick={() => { setExamState('browse'); setActiveExam(null); setResult(null) }}
              className="bg-indigo-600 hover:bg-indigo-500 text-white px-6 py-2.5 rounded-xl transition"
            >
              Back to Exams
            </button>
          </div>
        </div>
      </div>
    )
  }

  // Taking exam view
  if (examState === 'taking' && activeExam) {
    const answered = Object.keys(answers).length
    const total = activeExam.questions?.length || 0
    const progress = total > 0 ? (answered / total) * 100 : 0
    return (
      <div className="min-h-screen bg-slate-900">
        <div className="sticky top-0 z-50 bg-slate-800 border-b border-slate-700 px-4 py-3">
          <div className="max-w-3xl mx-auto flex items-center justify-between">
            <div>
              <h2 className="font-bold text-white">{activeExam.exam_title}</h2>
              <p className="text-slate-400 text-sm">{answered}/{total} answered</p>
            </div>
            <div className="flex items-center gap-4">
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-mono font-bold ${
                timeLeft < 300 ? 'bg-red-900/50 text-red-400' : 'bg-slate-700 text-white'
              }`}>
                <Clock className="w-4 h-4" />
                {formatTime(timeLeft)}
              </div>
              <button
                onClick={handleSubmit}
                disabled={loading}
                className="bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white px-4 py-1.5 rounded-xl text-sm font-medium transition"
              >
                {loading ? 'Submitting...' : 'Submit Exam'}
              </button>
            </div>
          </div>
          {/* Progress bar */}
          <div className="max-w-3xl mx-auto mt-2">
            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
              <div className="h-full bg-indigo-500 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
        </div>

        <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
          {activeExam.questions?.map((q, idx) => (
            <div key={q.id} className="bg-slate-800 border border-slate-700 rounded-xl p-5">
              <div className="flex items-start gap-3 mb-4">
                <span className="w-7 h-7 bg-indigo-600/20 text-indigo-400 rounded-lg flex items-center justify-center text-sm font-bold flex-shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <p className="text-white font-medium leading-relaxed">{q.question_text}</p>
              </div>
              <div className="space-y-2 ml-10">
                {options.map(opt => {
                  const text = q[optionKeys[opt] as keyof Question] as string
                  const selected = answers[String(q.id)] === opt
                  return (
                    <button
                      key={opt}
                      onClick={() => setAnswers(prev => ({ ...prev, [String(q.id)]: opt }))}
                      className={`w-full flex items-center gap-3 p-3 rounded-xl border text-left text-sm transition ${
                        selected
                          ? 'bg-indigo-600/20 border-indigo-500 text-white'
                          : 'bg-slate-700/50 border-slate-600 text-slate-300 hover:border-slate-500 hover:bg-slate-700'
                      }`}
                    >
                      <span className={`w-6 h-6 rounded-full border flex items-center justify-center text-xs font-bold flex-shrink-0 ${
                        selected ? 'bg-indigo-600 border-indigo-600 text-white' : 'border-slate-500 text-slate-400'
                      }`}>{opt}</span>
                      {text}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full bg-green-600 hover:bg-green-500 disabled:opacity-50 text-white py-3.5 rounded-xl font-semibold transition"
          >
            {loading ? 'Submitting...' : `Submit Exam (${answered}/${total} answered)`}
          </button>
        </div>
      </div>
    )
  }

  // Browse exams view
  return (
    <div className="min-h-screen bg-slate-900">
      <Navbar role="student" />
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white">Exams</h1>
          <p className="text-slate-400 mt-1">Select a course and take available exams</p>
        </div>

        {/* Course selector */}
        <div className="flex gap-2 flex-wrap mb-6">
          {courses.map(c => (
            <button
              key={c.id}
              onClick={() => setSelectedCourse(c.id)}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition ${
                selectedCourse === c.id
                  ? 'bg-indigo-600 text-white'
                  : 'bg-slate-800 text-slate-400 border border-slate-700 hover:border-slate-600'
              }`}
            >
              {c.course_name}
            </button>
          ))}
        </div>

        {exams.length === 0 ? (
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-12 text-center">
            <ClipboardList className="w-12 h-12 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No exams available for this course yet.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {exams.map(exam => (
              <div key={exam.id} className="bg-slate-800 border border-slate-700 rounded-xl p-5 hover:border-indigo-500/50 transition">
                <div className="flex items-start justify-between mb-3">
                  <div className="w-10 h-10 bg-indigo-600/20 rounded-xl flex items-center justify-center">
                    <ClipboardList className="w-5 h-5 text-indigo-400" />
                  </div>
                  <span className="text-xs bg-slate-700 text-slate-400 px-2 py-1 rounded-lg flex items-center gap-1">
                    <Clock className="w-3 h-3" /> {exam.duration_minutes} min
                  </span>
                </div>
                <h3 className="font-semibold text-white mb-1">{exam.exam_title}</h3>
                <p className="text-slate-400 text-sm mb-4">
                  {exam.questions?.length || 0} questions · {exam.questions?.reduce((s, q) => s + q.marks, 0) || 0} marks
                </p>
                <button
                  onClick={() => startExam(exam)}
                  className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-xl text-sm font-medium transition"
                >
                  Start Exam <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
