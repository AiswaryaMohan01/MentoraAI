'use client'
import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { getUser } from '@/utils/auth'
import { studentApi } from '@/services/studentApi'
import {
  BookOpen, MessageSquare, ClipboardList, BarChart2,
  TrendingUp, Award, Clock, Plus, ChevronRight, FileText,
  Target, Brain, Layers
} from 'lucide-react'

interface Course { id: number; course_name: string; description: string }
interface Result { id: number; exam_id: number; score: number; total_marks: number; rank: number; submitted_at: string }

export default function StudentDashboard() {
  const router = useRouter()
  const user = getUser()
  const [courses, setCourses] = useState<Course[]>([])
  const [available, setAvailable] = useState<Course[]>([])
  const [results, setResults] = useState<Result[]>([])
  const [analytics, setAnalytics] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [enrollingId, setEnrollingId] = useState<number | null>(null)

  useEffect(() => { fetchData() }, [])

  const fetchData = async () => {
    try {
      const [enrolledRes, availRes, resultsRes, analyticsRes] = await Promise.all([
        studentApi.getEnrolledCourses(),
        studentApi.getAvailableCourses(),
        studentApi.getMyResults(),
        studentApi.getAnalytics().catch(() => ({ data: null })),
      ])
      setCourses(enrolledRes.data)
      setAvailable(availRes.data)
      setResults(resultsRes.data)
      setAnalytics(analyticsRes.data)
    } catch { toast.error('Failed to load dashboard') }
    finally { setLoading(false) }
  }

  const handleEnroll = async (courseId: number) => {
    setEnrollingId(courseId)
    try {
      await studentApi.enroll(courseId)
      toast.success('Enrolled!')
      fetchData()
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to enroll')
    } finally { setEnrollingId(null) }
  }

  const stats = [
    { label: 'Enrolled Courses', value: courses.length, icon: BookOpen, color: 'text-primary' },
    { label: 'Exams Taken', value: analytics?.exams_taken ?? results.length, icon: ClipboardList, color: 'text-primary' },
    { label: 'Average Score', value: analytics ? `${analytics.average_score}%` : '-', icon: TrendingUp, color: 'text-primary' },
    { label: 'Best Rank', value: analytics?.best_rank ? `#${analytics.best_rank}` : '-', icon: Award, color: 'text-primary' },
  ]

  const quickActions = [
    { label: 'AI Chat Tutor', desc: 'Ask questions, get cited answers', href: '/student/chat', icon: Brain },
    { label: 'Take an Exam', desc: 'Test your knowledge with MCQs', href: '/student/exams', icon: ClipboardList },
    { label: 'PYQ Papers', desc: 'Previous year papers & important questions', href: '/student/pyq', icon: Target },
    { label: 'My Results', desc: 'View scores and rankings', href: '/student/results', icon: BarChart2 },
  ]

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-7xl mx-auto px-4 py-8">

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">
            Welcome back, {user?.name?.split(' ')[0]} 👋
          </h1>
          <p className="text-gray-600 mt-1">Here's your learning overview</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {stats.map(({ label, value, icon: Icon, color }) => (
            <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-gray-600 text-sm">{label}</span>
                <div className="w-8 h-8 bg-blue-50 rounded-lg flex items-center justify-center">
                  <Icon className={`w-4 h-4 ${color}`} />
                </div>
              </div>
              <p className="text-2xl font-bold text-gray-900">{value}</p>
            </div>
          ))}
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {quickActions.map(({ label, desc, href, icon: Icon }) => (
            <Link key={label} href={href}
              className="bg-white border border-gray-200 p-5 rounded-xl hover:border-primary hover:shadow-sm transition group"
            >
              <Icon className="w-6 h-6 mb-3 text-primary" />
              <p className="font-semibold text-sm text-gray-900">{label}</p>
              <p className="text-xs text-gray-600 mt-0.5">{desc}</p>
              <ChevronRight className="w-3.5 h-3.5 mt-3 text-gray-400 group-hover:translate-x-1 transition-transform" />
            </Link>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* My Courses */}
          <div className="lg:col-span-2 bg-white border border-gray-200 rounded-xl">
            <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
              <h2 className="font-semibold text-gray-900">My Courses</h2>
              <Link href="/student/courses" className="text-primary hover:text-blue-800 text-sm">View all →</Link>
            </div>
            <div className="p-5">
              {courses.length === 0 ? (
                <div className="text-center py-8">
                  <BookOpen className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                  <p className="text-gray-600 text-sm">Not enrolled in any course yet</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {courses.slice(0, 4).map(course => (
                    <div key={course.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl border border-gray-200 hover:border-primary transition">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 bg-blue-50 rounded-lg flex items-center justify-center">
                          <BookOpen className="w-4 h-4 text-primary" />
                        </div>
                        <div>
                          <p className="text-gray-900 text-sm font-medium">{course.course_name}</p>
                          <p className="text-gray-600 text-xs line-clamp-1">{course.description || 'No description'}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Link href={`/student/chat?courseId=${course.id}`}
                          className="text-xs text-primary hover:text-blue-800 flex items-center gap-1"
                        >
                          <MessageSquare className="w-3 h-3" /> Chat
                        </Link>
                        <Link href={`/student/materials?courseId=${course.id}`}
                          className="text-xs text-gray-600 hover:text-gray-900 flex items-center gap-1"
                        >
                          <FileText className="w-3 h-3" /> Materials
                        </Link>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Recent Results */}
          <div className="bg-white border border-gray-200 rounded-xl">
            <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
              <h2 className="font-semibold text-gray-900">Recent Results</h2>
              <Link href="/student/results" className="text-primary hover:text-blue-800 text-sm">All →</Link>
            </div>
            <div className="p-4 space-y-3">
              {results.length === 0 ? (
                <div className="text-center py-8">
                  <ClipboardList className="w-8 h-8 text-gray-300 mx-auto mb-2" />
                  <p className="text-gray-600 text-xs">No exams taken yet</p>
                </div>
              ) : results.slice(0, 5).map(r => {
                const pct = Math.round((r.score / r.total_marks) * 100)
                return (
                  <div key={r.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl border border-gray-200">
                    <div className="flex items-center gap-2">
                      <div className={`w-9 h-9 rounded-lg flex items-center justify-center text-xs font-bold ${
                        pct >= 80 ? 'bg-green-50 text-green-600' :
                        pct >= 50 ? 'bg-yellow-50 text-yellow-600' :
                        'bg-red-50 text-red-600'
                      }`}>{pct}%</div>
                      <div>
                        <p className="text-gray-900 text-xs font-medium">Exam #{r.exam_id}</p>
                        <p className="text-gray-600 text-xs">{r.score}/{r.total_marks} marks</p>
                      </div>
                    </div>
                    {r.rank && <span className="text-yellow-600 text-xs font-bold">#{r.rank}</span>}
                  </div>
                )
              })}
            </div>
          </div>
        </div>

        {/* Available courses to enroll */}
        {available.length > 0 && (
          <div className="mt-6 bg-white border border-gray-200 rounded-xl">
            <div className="px-5 py-4 border-b border-gray-200">
              <h2 className="font-semibold text-gray-900">Available Courses</h2>
            </div>
            <div className="p-5 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {available.map(course => (
                <div key={course.id} className="p-4 bg-gray-50 border border-gray-200 rounded-xl">
                  <p className="text-gray-900 text-sm font-medium mb-1">{course.course_name}</p>
                  <p className="text-gray-600 text-xs mb-3 line-clamp-2">{course.description || 'No description'}</p>
                  <button
                    onClick={() => handleEnroll(course.id)}
                    disabled={enrollingId === course.id}
                    className="flex items-center gap-1.5 bg-primary hover:bg-blue-800 disabled:opacity-50 text-white text-xs px-3 py-1.5 rounded-lg transition"
                  >
                    <Plus className="w-3 h-3" />
                    {enrollingId === course.id ? 'Enrolling...' : 'Enroll'}
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
