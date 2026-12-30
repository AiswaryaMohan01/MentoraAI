'use client'
import { useState, useEffect } from 'react'
import Link from 'next/link'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { studentApi } from '@/services/studentApi'
import { BookOpen, MessageSquare, FileText, Plus, CheckCircle, Search } from 'lucide-react'

interface Course { id: number; course_name: string; description: string }
interface CourseMaterial { id: number; file_name: string; uploaded_at: string }
interface CoursePYQ { id: number; file_name: string; uploaded_at: string }
interface CourseResources {
  loading: boolean
  materials: CourseMaterial[]
  pyqs: CoursePYQ[]
}

export default function CoursesPage() {
  const [enrolled, setEnrolled] = useState<Course[]>([])
  const [available, setAvailable] = useState<Course[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [enrollingId, setEnrollingId] = useState<number | null>(null)
  const [tab, setTab] = useState<'enrolled' | 'browse'>('enrolled')
  const [expandedCourseId, setExpandedCourseId] = useState<number | null>(null)
  const [resourcesByCourse, setResourcesByCourse] = useState<Record<number, CourseResources>>({})

  useEffect(() => { fetchData() }, [])

  const fetchData = async () => {
    try {
      const [e, a] = await Promise.all([
        studentApi.getEnrolledCourses(),
        studentApi.getAvailableCourses(),
      ])
      setEnrolled(e.data)
      setAvailable(a.data)
    } catch { toast.error('Failed to load courses') }
    finally { setLoading(false) }
  }

  const handleEnroll = async (id: number) => {
    setEnrollingId(id)
    try {
      await studentApi.enroll(id)
      toast.success('Enrolled!')
      fetchData()
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to enroll')
    } finally { setEnrollingId(null) }
  }

  const filtered = (list: Course[]) =>
    list.filter(c => c.course_name.toLowerCase().includes(search.toLowerCase()))

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })

  const loadCourseResources = async (courseId: number) => {
    setResourcesByCourse(prev => ({
      ...prev,
      [courseId]: { ...(prev[courseId] || { materials: [], pyqs: [] }), loading: true }
    }))
    try {
      const [materialsRes, pyqsRes] = await Promise.all([
        studentApi.getCourseMaterials(courseId),
        studentApi.getCoursePYQs(courseId),
      ])
      setResourcesByCourse(prev => ({
        ...prev,
        [courseId]: {
          loading: false,
          materials: materialsRes.data,
          pyqs: pyqsRes.data,
        },
      }))
    } catch {
      toast.error('Failed to load course files')
      setResourcesByCourse(prev => ({
        ...prev,
        [courseId]: { ...(prev[courseId] || { materials: [], pyqs: [] }), loading: false },
      }))
    }
  }

  const handleToggleResources = async (courseId: number) => {
    const next = expandedCourseId === courseId ? null : courseId
    setExpandedCourseId(next)
    if (next && !resourcesByCourse[courseId]) {
      await loadCourseResources(courseId)
    }
  }

  const downloadWithAuth = async (url: string, fileName: string) => {
    try {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}${url}`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token') || ''}`,
        },
      })
      if (!response.ok) throw new Error('Download failed')
      const blob = await response.blob()
      const downloadUrl = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = downloadUrl
      a.download = fileName
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      window.URL.revokeObjectURL(downloadUrl)
    } catch {
      toast.error('Failed to download file')
    }
  }

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-6xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Courses</h1>
            <p className="text-gray-600 mt-1">{enrolled.length} enrolled · {available.length} available</p>
          </div>
          <div className="relative">
            <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search courses..."
              className="bg-white border border-gray-200 rounded-xl pl-9 pr-4 py-2 text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:border-primary w-56"
            />
          </div>
        </div>
        <div className="flex gap-1 border-b border-gray-200 mb-6">
          {([['enrolled', `My Courses (${enrolled.length})`], ['browse', `Browse (${available.length})`]] as const).map(([key, label]) => (
            <button key={key} onClick={() => setTab(key)}
              className={`px-5 py-3 text-sm font-medium border-b-2 transition ${tab === key ? 'border-primary text-gray-900' : 'border-transparent text-gray-600 hover:text-gray-900'}`}
            >{label}</button>
          ))}
        </div>
        {tab === 'enrolled' ? (
          filtered(enrolled).length === 0 ? (
            <div className="text-center py-16">
              <BookOpen className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-600">No enrolled courses yet</p>
              <button onClick={() => setTab('browse')} className="mt-2 text-primary text-sm hover:underline">Browse courses →</button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filtered(enrolled).map(course => (
                <div key={course.id} className="bg-white border border-gray-200 hover:border-primary rounded-xl p-5 transition">
                  <div className="w-10 h-10 bg-primary/10 rounded-xl flex items-center justify-center mb-3">
                    <BookOpen className="w-5 h-5 text-primary" />
                  </div>
                  <h3 className="font-semibold text-gray-900 mb-1">{course.course_name}</h3>
                  <p className="text-gray-600 text-sm mb-4 line-clamp-2">{course.description || 'No description'}</p>
                  <div className="flex items-center gap-2">
                    <Link href={`/student/chat?courseId=${course.id}`}
                      className="flex items-center gap-1.5 bg-primary hover:bg-primary-700 text-white text-xs px-3 py-1.5 rounded-lg transition"
                    >
                      <MessageSquare className="w-3 h-3" /> Chat
                    </Link>
                    <Link href={`/student/materials?courseId=${course.id}`}
                      className="flex items-center gap-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs px-3 py-1.5 rounded-lg transition"
                    >
                      <FileText className="w-3 h-3" /> Materials
                    </Link>
                    <button
                      onClick={() => handleToggleResources(course.id)}
                      className="flex items-center gap-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs px-3 py-1.5 rounded-lg transition"
                    >
                      <FileText className="w-3 h-3" /> {expandedCourseId === course.id ? 'Hide Files' : 'View Files'}
                    </button>
                  </div>
                  {expandedCourseId === course.id && (
                    <div className="mt-4 pt-4 border-t border-gray-200 space-y-4">
                      <div>
                        <h4 className="text-xs font-semibold text-gray-700 mb-2">Study Materials</h4>
                        {resourcesByCourse[course.id]?.loading ? (
                          <p className="text-xs text-gray-500">Loading...</p>
                        ) : (resourcesByCourse[course.id]?.materials?.length || 0) === 0 ? (
                          <p className="text-xs text-gray-500">No materials uploaded yet.</p>
                        ) : (
                          <div className="space-y-2">
                            {resourcesByCourse[course.id].materials.map((item) => (
                              <div key={item.id} className="flex items-center justify-between gap-2">
                                <div className="min-w-0">
                                  <p className="text-xs text-gray-900 truncate">{item.file_name}</p>
                                  <p className="text-[11px] text-gray-500">{formatDate(item.uploaded_at)}</p>
                                </div>
                                <button
                                  onClick={() => downloadWithAuth(`/materials/download/${item.id}`, item.file_name)}
                                  className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-2 py-1 rounded-md"
                                >
                                  Download
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                      <div>
                        <h4 className="text-xs font-semibold text-gray-700 mb-2">Previous Year Questions</h4>
                        {resourcesByCourse[course.id]?.loading ? (
                          <p className="text-xs text-gray-500">Loading...</p>
                        ) : (resourcesByCourse[course.id]?.pyqs?.length || 0) === 0 ? (
                          <p className="text-xs text-gray-500">No PYQs uploaded yet.</p>
                        ) : (
                          <div className="space-y-2">
                            {resourcesByCourse[course.id].pyqs.map((item) => (
                              <div key={item.id} className="flex items-center justify-between gap-2">
                                <div className="min-w-0">
                                  <p className="text-xs text-gray-900 truncate">{item.file_name}</p>
                                  <p className="text-[11px] text-gray-500">{formatDate(item.uploaded_at)}</p>
                                </div>
                                <button
                                  onClick={() => downloadWithAuth(`/pyq/download/${item.id}`, item.file_name)}
                                  className="text-xs bg-gray-100 hover:bg-gray-200 text-gray-700 px-2 py-1 rounded-md"
                                >
                                  Download
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )
        ) : (
          filtered(available).length === 0 ? (
            <div className="text-center py-16">
              <CheckCircle className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-600">You are enrolled in all available courses!</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filtered(available).map(course => (
                <div key={course.id} className="bg-white border border-gray-200 rounded-xl p-5">
                  <div className="w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center mb-3">
                    <BookOpen className="w-5 h-5 text-gray-400" />
                  </div>
                  <h3 className="font-semibold text-gray-900 mb-1">{course.course_name}</h3>
                  <p className="text-gray-600 text-sm mb-4 line-clamp-2">{course.description || 'No description'}</p>
                  <button
                    onClick={() => handleEnroll(course.id)}
                    disabled={enrollingId === course.id}
                    className="flex items-center gap-1.5 bg-primary hover:bg-primary-700 disabled:opacity-50 text-white text-xs px-3 py-1.5 rounded-lg transition"
                  >
                    <Plus className="w-3 h-3" />
                    {enrollingId === course.id ? 'Enrolling...' : 'Enroll Now'}
                  </button>
                </div>
              ))}
            </div>
          )
        )}
      </div>
    </div>
  )
}
