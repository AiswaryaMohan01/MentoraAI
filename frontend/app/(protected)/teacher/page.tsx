'use client'
import { useState, useEffect, useRef } from 'react'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import AnalyticsChart from '@/components/AnalyticsChart'
import DocumentUpload from '@/components/DocumentUpload'
import DocumentList from '@/components/DocumentList'
import { getToken, getUser } from '@/utils/auth'
import { coursesApi, materialsApi, examsApi, analyticsApi } from '@/services/api'
import {
  BookOpen, Upload, Plus, ClipboardList, BarChart2,
  Users, FileText, Sparkles, Trash2, CheckCircle, Clock,
  ChevronDown, ChevronUp, X
} from 'lucide-react'

interface Course { id: number; course_name: string; description: string; dify_dataset_id?: string | null }
interface Material { id: number; file_name: string; file_type: string; file_size: number; is_indexed: number; uploaded_at: string; dify_document_id?: string | null }
interface Exam { id: number; exam_title: string; duration_minutes: number; questions: any[] }

type Tab = 'overview' | 'courses' | 'materials' | 'exams' | 'analytics'

export default function TeacherDashboard() {
  const router = useRouter()
  const user = getUser()
  const fileRef = useRef<HTMLInputElement>(null)
  const pollingIntervalsRef = useRef<Map<number, NodeJS.Timeout>>(new Map())

  const [tab, setTab] = useState<Tab>('overview')
  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourse, setSelectedCourse] = useState<Course | null>(null)
  const [materials, setMaterials] = useState<Material[]>([])
  const [exams, setExams] = useState<Exam[]>([])
  const [analytics, setAnalytics] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)

  // Modals
  const [showCreateCourse, setShowCreateCourse] = useState(false)
  const [showCreateExam, setShowCreateExam] = useState(false)
  const [showAddQuestion, setShowAddQuestion] = useState<number | null>(null)
  const [availableCourses, setAvailableCourses] = useState<Course[]>([])
  const [courseForm, setCourseForm] = useState({ course_name: '', description: '', isNew: true })
  const [examForm, setExamForm] = useState({ exam_title: '', duration_minutes: 60 })
  const [questionForm, setQuestionForm] = useState({
    question_text: '', option_a: '', option_b: '', option_c: '', option_d: '',
    correct_answer: 'A', marks: 1,
  })
  const [aiTopic, setAiTopic] = useState('')
  const [aiGenerating, setAiGenerating] = useState(false)

  useEffect(() => {
    if (!getToken()) { router.replace('/login'); return }
    fetchCourses()
    
    // Cleanup all polling intervals on unmount
    return () => {
      pollingIntervalsRef.current.forEach(interval => clearInterval(interval))
      pollingIntervalsRef.current.clear()
    }
  }, [])

  useEffect(() => {
    if (selectedCourse) {
      fetchMaterials(selectedCourse.id)
      fetchExams(selectedCourse.id)
      fetchAnalytics(selectedCourse.id)
    }
  }, [selectedCourse])

  const fetchCourses = async () => {
    try {
      const res = await coursesApi.list()
      setCourses(res.data)
      if (res.data.length > 0 && !selectedCourse) setSelectedCourse(res.data[0])
    } catch { toast.error('Failed to load courses') }
    finally { setLoading(false) }
  }
  
  const fetchAvailableCourses = async () => {
    try {
      const res = await coursesApi.available()
      setAvailableCourses(res.data)
    } catch { toast.error('Failed to load available courses') }
  }

  const fetchMaterials = async (courseId: number) => {
    try {
      const res = await materialsApi.list(courseId)
      setMaterials(res.data)
      console.log('[FETCH] Materials fetched:', res.data.length, 'files')
      
      // Start polling for any materials that are still processing
      const processingMaterials = res.data.filter((m: Material) => m.is_indexed === 0)
      console.log('[FETCH] Found', processingMaterials.length, 'materials with is_indexed=0')
      
      processingMaterials.forEach((material: Material) => {
        console.log(`[FETCH] Starting polling for material ${material.id} (${material.file_name})`)
        startPollingMaterialStatus(material.id)
      })
    } catch (err) {
      console.error('[FETCH] Failed to fetch materials:', err)
    }
  }

  const startPollingMaterialStatus = (materialId: number) => {
    console.log(`[POLLING] Starting polling for material ${materialId}`)
    
    // Clear existing interval if any
    const existingInterval = pollingIntervalsRef.current.get(materialId)
    if (existingInterval) {
      console.log(`[POLLING] Clearing existing interval for material ${materialId}`)
      clearInterval(existingInterval)
    }

    // Poll every 2 seconds
    const interval = setInterval(async () => {
      try {
        console.log(`[POLLING] Checking status for material ${materialId}...`)
        const res = await materialsApi.status(materialId)
        const { status, is_indexed } = res.data
        console.log(`[POLLING] Material ${materialId} status: ${status} (is_indexed=${is_indexed})`)

        // Update material in state
        setMaterials(prev => {
          const updated = prev.map(m => 
            m.id === materialId ? { ...m, is_indexed } : m
          )
          console.log(`[POLLING] Updated materials state for material ${materialId}`)
          return updated
        })

        // Stop polling if indexing is complete (success or failure)
        if (status === 'indexed') {
          console.log(`[POLLING] Material ${materialId} indexed successfully - stopping polling`)
          toast.success(`"${res.data.file_name}" indexed successfully!`)
          clearInterval(interval)
          pollingIntervalsRef.current.delete(materialId)
        } else if (status === 'failed') {
          console.log(`[POLLING] Material ${materialId} indexing failed - stopping polling`)
          toast.error(`"${res.data.file_name}" indexing failed`)
          clearInterval(interval)
          pollingIntervalsRef.current.delete(materialId)
        }
      } catch (err) {
        console.error(`[POLLING] Failed to check status for material ${materialId}:`, err)
        // Stop polling on error after 5 attempts would be better, but for now just stop
        clearInterval(interval)
        pollingIntervalsRef.current.delete(materialId)
      }
    }, 2000) // Poll every 2 seconds

    pollingIntervalsRef.current.set(materialId, interval)
    console.log(`[POLLING] Interval set for material ${materialId}`)
  }

  const fetchExams = async (courseId: number) => {
    try {
      const res = await examsApi.listByCourse(courseId)
      setExams(res.data)
    } catch {}
  }

  const fetchAnalytics = async (courseId: number) => {
    try {
      const res = await analyticsApi.course(courseId)
      setAnalytics(res.data)
    } catch {}
  }

  const handleCreateCourse = async () => {
    if (!courseForm.course_name.trim()) return toast.error('Course name required')
    try {
      const res = await coursesApi.createOrJoin(courseForm)
      const isNew = !courses.some(c => c.id === res.data.id)
      setCourses(p => isNew ? [...p, res.data] : p)
      setSelectedCourse(res.data)
      setShowCreateCourse(false)
      setCourseForm({ course_name: '', description: '', isNew: true })
      toast.success(isNew ? 'Course created!' : 'Joined existing course!')
      fetchCourses()
    } catch (err: any) { toast.error(err.response?.data?.detail || 'Failed to create/join course') }
  }

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !selectedCourse) {
      setUploading(false)
      return
    }
    
    // Reset the input value immediately to allow re-uploading
    if (fileRef.current) fileRef.current.value = ''
    
    setUploading(true)
    
    try {
      console.log('[UPLOAD] Uploading file:', file.name)
      const response = await materialsApi.upload(selectedCourse.id, file)
      const uploadedMaterial = response.data
      
      console.log('[UPLOAD] Upload response:', uploadedMaterial)
      console.log('[UPLOAD] Material ID:', uploadedMaterial?.id)
      console.log('[UPLOAD] Material is_indexed:', uploadedMaterial?.is_indexed)
      
      toast.success('File uploaded!')
      
      // Refresh materials list
      console.log('[UPLOAD] Fetching updated materials list...')
      await fetchMaterials(selectedCourse.id)
      
      // Start polling for the newly uploaded material
      if (uploadedMaterial?.id) {
        console.log('[UPLOAD] Starting polling for material', uploadedMaterial.id)
        startPollingMaterialStatus(uploadedMaterial.id)
      } else {
        console.warn('[UPLOAD] No material ID in response - cannot start polling')
      }
    } catch (err: any) {
      console.error('[UPLOAD] Upload error:', err)
      const errorMsg = err.response?.data?.detail || err.message || 'Upload failed'
      toast.error(errorMsg)
    } finally {
      // Always reset uploading state
      setUploading(false)
    }
  }

  const handleDeleteMaterial = async (id: number) => {
    setMaterials(p => p.filter(m => m.id !== id))
    fetchMaterials(selectedCourse!.id)
  }

  const handleDeleteCourse = async (courseId: number, courseName: string) => {
    if (!confirm(`Are you sure you want to delete "${courseName}"? This cannot be undone.`)) return
    try {
      await coursesApi.delete(courseId)
      setCourses(prev => prev.filter(c => c.id !== courseId))
      if (selectedCourse?.id === courseId) {
        const remaining = courses.filter(c => c.id !== courseId)
        setSelectedCourse(remaining.length > 0 ? remaining[0] : null)
      }
      toast.success('Course deleted')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to delete course')
    }
  }

  const handleCreateExam = async () => {
    if (!selectedCourse || !examForm.exam_title.trim()) return
    try {
      const res = await examsApi.create(selectedCourse.id, examForm)
      setExams(p => [...p, res.data])
      setShowCreateExam(false)
      setExamForm({ exam_title: '', duration_minutes: 60 })
      toast.success('Exam created!')
    } catch (err: any) { toast.error(err.response?.data?.detail || 'Failed to create exam') }
  }

  const handleAddQuestion = async (examId: number) => {
    // Validation
    if (!questionForm.question_text.trim()) {
      toast.error('Please enter question text')
      return
    }
    if (!questionForm.option_a.trim() || !questionForm.option_b.trim() || 
        !questionForm.option_c.trim() || !questionForm.option_d.trim()) {
      toast.error('Please fill all options (A, B, C, D)')
      return
    }
    
    try {
      await examsApi.addQuestion(examId, questionForm)
      toast.success('Question added!')
      fetchExams(selectedCourse!.id)
      setShowAddQuestion(null)
      setQuestionForm({ question_text: '', option_a: '', option_b: '', option_c: '', option_d: '', correct_answer: 'A', marks: 1 })
    } catch (err: any) { 
      toast.error(err.response?.data?.detail || 'Failed to add question') 
    }
  }

  const handleAIGenerate = async (examId: number) => {
    if (!aiTopic.trim()) return toast.error('Enter a topic')
    setAiGenerating(true)
    try {
      const res = await examsApi.generateQuestions(examId, aiTopic, 5)
      toast.success(`${res.data.length} questions generated!`)
      fetchExams(selectedCourse!.id)
      setAiTopic('')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'AI generation failed')
    } finally { setAiGenerating(false) }
  }

  const stats = [
    { label: 'Total Courses', value: courses.length, icon: BookOpen, color: 'text-blue-600', bg: 'bg-blue-50' },
    { label: 'Materials', value: materials.length, icon: FileText, color: 'text-green-600', bg: 'bg-green-50' },
    { label: 'Exams', value: exams.length, icon: ClipboardList, color: 'text-purple-600', bg: 'bg-purple-50' },
    { label: 'Students', value: analytics?.total_students ?? '-', icon: Users, color: 'text-yellow-600', bg: 'bg-yellow-50' },
  ]

  const tabs: { key: Tab; label: string; icon: any }[] = [
    { key: 'overview', label: 'Overview', icon: BarChart2 },
    { key: 'courses', label: 'Courses', icon: BookOpen },
    { key: 'materials', label: 'Materials', icon: FileText },
    { key: 'exams', label: 'Exams', icon: ClipboardList },
    { key: 'analytics', label: 'Analytics', icon: BarChart2 },
  ]

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="teacher" />
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Teacher Dashboard</h1>
            <p className="text-gray-600 mt-1">Welcome, {user?.name}</p>
          </div>
          <button
            onClick={() => setShowCreateCourse(true)}
            className="flex items-center gap-2 bg-primary hover:bg-primary-700 text-white px-4 py-2.5 rounded-xl text-sm font-medium transition"
          >
            <Plus className="w-4 h-4" /> New Course
          </button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {stats.map(({ label, value, icon: Icon, color, bg }) => (
            <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-gray-600 text-sm">{label}</span>
                <div className={`w-8 h-8 ${bg} rounded-lg flex items-center justify-center`}>
                  <Icon className={`w-4 h-4 ${color}`} />
                </div>
              </div>
              <p className="text-2xl font-bold text-gray-900">{value}</p>
            </div>
          ))}
        </div>

        {/* Course Selector */}
        {courses.length > 0 && (
          <div className="flex gap-2 flex-wrap mb-6">
            <span className="text-gray-600 text-sm self-center mr-1">Course:</span>
            {courses.map(c => (
              <button
                key={c.id}
                onClick={() => setSelectedCourse(c)}
                className={`px-3 py-1.5 rounded-xl text-sm font-medium transition ${
                  selectedCourse?.id === c.id
                    ? 'bg-primary text-white hover:bg-primary-700'
                    : 'bg-white text-gray-600 border border-gray-200 hover:border-gray-300'
                }`}
              >
                {c.course_name}
              </button>
            ))}
          </div>
        )}

        {/* Tabs */}
        <div className="border-b border-gray-200 mb-6">
          <div className="flex gap-1">
            {tabs.map(({ key, label, icon: Icon }) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition ${
                  tab === key
                    ? 'border-primary text-primary'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Tab Content */}

        {/* OVERVIEW */}
        {tab === 'overview' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-gray-200 rounded-xl p-5">
              <h3 className="font-semibold text-gray-900 mb-4">Course Performance</h3>
              {analytics ? (
                <div className="space-y-3">
                  {[
                    { label: 'Students Enrolled', value: analytics.total_students },
                    { label: 'Average Score', value: analytics.average_score ? `${analytics.average_score}%` : 'N/A' },
                    { label: 'Pass Rate', value: analytics.exam_pass_rate ? `${analytics.exam_pass_rate}%` : 'N/A' },
                    { label: 'Top Scorer', value: analytics.top_scorer || 'N/A' },
                  ].map(({ label, value }) => (
                    <div key={label} className="flex justify-between items-center py-2 border-b border-gray-200 last:border-0">
                      <span className="text-gray-600 text-sm">{label}</span>
                      <span className="text-gray-900 font-medium">{value}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-gray-500 text-sm">Select a course to see analytics</p>
              )}
            </div>
            <div className="bg-white border border-gray-200 rounded-xl p-5">
              <h3 className="font-semibold text-gray-900 mb-4">Quick Actions</h3>
              <div className="space-y-2">
                {[
                  { label: 'Upload Study Material', action: () => { setTab('materials'); setTimeout(() => fileRef.current?.click(), 100) }, icon: Upload },
                  { label: 'Create New Exam', action: () => { setTab('exams'); setShowCreateExam(true) }, icon: ClipboardList },
                  { label: 'View Analytics', action: () => setTab('analytics'), icon: BarChart2 },
                ].map(({ label, action, icon: Icon }) => (
                  <button
                    key={label}
                    onClick={action}
                    className="w-full flex items-center gap-3 p-3 bg-gray-50 hover:bg-gray-100 border border-gray-200 rounded-xl text-sm text-gray-900 transition"
                  >
                    <Icon className="w-4 h-4 text-primary" />
                    {label}
                  </button>
                ))}
                {/* PYQ Link */}
                <button
                  onClick={() => router.push('/teacher/pyq')}
                  className="w-full flex items-center gap-3 p-3 bg-gradient-to-r from-purple-50 to-blue-50 hover:from-purple-100 hover:to-blue-100 border border-purple-200 rounded-xl text-sm text-gray-900 transition"
                >
                  <FileText className="w-4 h-4 text-purple-600" />
                  <span className="flex-1 text-left">Previous Year Papers</span>
                  <span className="text-xs bg-purple-600 text-white px-2 py-0.5 rounded-full">New</span>
                </button>
              </div>
            </div>
          </div>
        )}

        {/* COURSES */}
        {tab === 'courses' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {courses.map(c => (
              <div key={c.id} className={`bg-white border rounded-xl p-4 hover:border-primary transition cursor-pointer ${
                selectedCourse?.id === c.id ? 'border-primary' : 'border-gray-200'
              }`} onClick={() => setSelectedCourse(c)}>
                <div className="w-10 h-10 bg-blue-50 rounded-lg flex items-center justify-center mb-3">
                  <BookOpen className="w-5 h-5 text-blue-600" />
                </div>
                <h3 className="font-semibold text-gray-900">{c.course_name}</h3>
                <p className="text-gray-600 text-sm mt-1 line-clamp-2">{c.description || 'No description'}</p>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    handleDeleteCourse(c.id, c.course_name)
                  }}
                  className="mt-3 inline-flex items-center gap-1.5 text-xs text-red-600 hover:text-red-700"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Delete Course
                </button>
              </div>
            ))}
            <button
              onClick={() => setShowCreateCourse(true)}
              className="bg-white border border-dashed border-gray-300 rounded-xl p-4 flex flex-col items-center justify-center gap-2 hover:border-primary transition min-h-[130px]"
            >
              <Plus className="w-8 h-8 text-gray-400" />
              <span className="text-gray-600 text-sm">New Course</span>
            </button>
          </div>
        )}

        {/* MATERIALS */}
        {tab === 'materials' && !selectedCourse && (
          <div className="bg-white border border-dashed border-gray-300 rounded-xl p-16 text-center">
            <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-gray-900 font-semibold mb-2">No Course Selected</h3>
            <p className="text-gray-600 text-sm mb-4">Select a course from the list below to upload materials</p>
            <button
              onClick={() => setTab('courses')}
              className="bg-primary hover:bg-primary-700 text-white px-4 py-2 rounded-xl text-sm transition"
            >
              Go to Courses
            </button>
          </div>
        )}
        {tab === 'materials' && selectedCourse && (
          <div>
            <div className="mb-6">
              <h2 className="font-semibold text-gray-900 text-xl mb-2">{selectedCourse.course_name} – Materials</h2>
              <p className="text-gray-600 text-sm">Upload course documents for AI-powered tutoring</p>
            </div>
            
            <div className="grid lg:grid-cols-2 gap-6">
              <div>
                <DocumentUpload 
                  courseId={selectedCourse.id}
                  onUploadComplete={() => fetchMaterials(selectedCourse.id)}
                />
              </div>
              <div>
                <DocumentList 
                  materials={materials}
                  onDelete={handleDeleteMaterial}
                  canDelete={true}
                  datasetId={selectedCourse?.dify_dataset_id ?? null}
                />
              </div>
            </div>
          </div>
        )}

        {/* EXAMS */}
        {tab === 'exams' && !selectedCourse && (
          <div className="bg-white border border-dashed border-gray-300 rounded-xl p-16 text-center">
            <ClipboardList className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-gray-900 font-semibold mb-2">No Course Selected</h3>
            <p className="text-gray-600 text-sm mb-4">Select a course from the list below to create exams</p>
            <button
              onClick={() => setTab('courses')}
              className="bg-primary hover:bg-primary-700 text-white px-4 py-2 rounded-xl text-sm transition"
            >
              Go to Courses
            </button>
          </div>
        )}
        {tab === 'exams' && selectedCourse && (
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-gray-900">{selectedCourse.course_name} – Exams</h2>
              <button
                onClick={() => setShowCreateExam(true)}
                className="flex items-center gap-2 bg-primary hover:bg-primary-700 text-white px-4 py-2 rounded-xl text-sm font-medium transition"
              >
                <Plus className="w-4 h-4" /> New Exam
              </button>
            </div>
            {exams.length === 0 ? (
              <div className="bg-white border border-dashed border-gray-300 rounded-xl p-12 text-center">
                <ClipboardList className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                <p className="text-gray-600">No exams yet. Create one!</p>
              </div>
            ) : (
              <div className="space-y-4">
                {exams.map(exam => (
                  <div key={exam.id} className="bg-white border border-gray-200 rounded-xl overflow-hidden">
                    <div className="p-4 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-purple-50 rounded-xl flex items-center justify-center">
                          <ClipboardList className="w-5 h-5 text-purple-600" />
                        </div>
                        <div>
                          <h3 className="font-semibold text-gray-900">{exam.exam_title}</h3>
                          <p className="text-gray-600 text-sm">{exam.questions?.length || 0} questions · {exam.duration_minutes} min</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => setShowAddQuestion(showAddQuestion === exam.id ? null : exam.id)}
                          className="flex items-center gap-1.5 bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-1.5 rounded-lg text-sm transition"
                        >
                          <Plus className="w-3.5 h-3.5" /> Add Question
                        </button>
                      </div>
                    </div>

                    {/* Questions List */}
                    {exam.questions && exam.questions.length > 0 && (
                      <div className="border-t border-gray-200 bg-gray-50/50">
                        <div className="p-4 space-y-3">
                          <h4 className="font-medium text-gray-900 text-sm mb-3">Questions ({exam.questions.length})</h4>
                          {exam.questions.map((q: any, idx: number) => (
                            <div key={q.id} className="bg-white border border-gray-200 rounded-lg p-4">
                              <div className="flex items-start justify-between mb-2">
                                <p className="font-medium text-gray-900 text-sm">Q{idx + 1}. {q.question_text}</p>
                                <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded">{q.marks} mark{q.marks !== 1 ? 's' : ''}</span>
                              </div>
                              <div className="grid grid-cols-2 gap-2 mt-3">
                                <div className={`text-sm px-3 py-2 rounded ${q.correct_answer === 'A' ? 'bg-green-50 border border-green-300 text-green-900 font-medium' : 'bg-gray-50 text-gray-700'}`}>
                                  A) {q.option_a}
                                </div>
                                <div className={`text-sm px-3 py-2 rounded ${q.correct_answer === 'B' ? 'bg-green-50 border border-green-300 text-green-900 font-medium' : 'bg-gray-50 text-gray-700'}`}>
                                  B) {q.option_b}
                                </div>
                                <div className={`text-sm px-3 py-2 rounded ${q.correct_answer === 'C' ? 'bg-green-50 border border-green-300 text-green-900 font-medium' : 'bg-gray-50 text-gray-700'}`}>
                                  C) {q.option_c}
                                </div>
                                <div className={`text-sm px-3 py-2 rounded ${q.correct_answer === 'D' ? 'bg-green-50 border border-green-300 text-green-900 font-medium' : 'bg-gray-50 text-gray-700'}`}>
                                  D) {q.option_d}
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Add Question Panel */}
                    {showAddQuestion === exam.id && (
                      <div className="border-t border-gray-200 p-5 bg-gray-50">
                        <div className="flex items-center justify-between mb-4">
                          <h4 className="font-medium text-gray-900 text-sm">Add Question</h4>
                          <button onClick={() => setShowAddQuestion(null)}>
                            <X className="w-4 h-4 text-gray-600 hover:text-gray-900" />
                          </button>
                        </div>

                        {/* AI Generate */}
                        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 mb-4">
                          <div className="flex items-center gap-2 mb-2">
                            <Sparkles className="w-4 h-4 text-primary" />
                            <span className="text-sm font-medium text-blue-900">AI Generate Questions</span>
                          </div>
                          <div className="flex gap-2">
                            <input
                              value={aiTopic}
                              onChange={e => setAiTopic(e.target.value)}
                              placeholder="Enter topic (e.g. 'Neural Networks')"
                              className="flex-1 bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary"
                            />
                            <button
                              onClick={() => handleAIGenerate(exam.id)}
                              disabled={aiGenerating}
                              className="bg-primary hover:bg-primary-700 disabled:opacity-50 text-white px-3 py-2 rounded-lg text-sm flex items-center gap-1.5 transition"
                            >
                              {aiGenerating ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                              Generate 5
                            </button>
                          </div>
                        </div>

                        {/* Manual Add */}
                        <div className="space-y-3">
                          <textarea
                            value={questionForm.question_text}
                            onChange={e => setQuestionForm(p => ({ ...p, question_text: e.target.value }))}
                            placeholder="Question text"
                            rows={2}
                            className="w-full bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary resize-none"
                          />
                          <div className="grid grid-cols-2 gap-2">
                            {['A', 'B', 'C', 'D'].map(opt => (
                              <input
                                key={opt}
                                value={questionForm[`option_${opt.toLowerCase()}` as keyof typeof questionForm] as string}
                                onChange={e => setQuestionForm(p => ({ ...p, [`option_${opt.toLowerCase()}`]: e.target.value }))}
                                placeholder={`Option ${opt}`}
                                className="bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary"
                              />
                            ))}
                          </div>
                          <div className="flex gap-3">
                            <select
                              value={questionForm.correct_answer}
                              onChange={e => setQuestionForm(p => ({ ...p, correct_answer: e.target.value }))}
                              className="bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-primary"
                            >
                              {['A','B','C','D'].map(o => <option key={o} value={o}>Correct: {o}</option>)}
                            </select>
                            <input
                              type="number" min={1} value={questionForm.marks}
                              onChange={e => setQuestionForm(p => ({ ...p, marks: Number(e.target.value) }))}
                              className="w-24 bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-primary"
                              placeholder="Marks"
                            />
                            <button
                              onClick={() => handleAddQuestion(exam.id)}
                              className="flex-1 bg-green-600 hover:bg-green-700 text-white py-2 rounded-lg text-sm font-medium transition"
                            >
                              Add Question
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ANALYTICS */}
        {tab === 'analytics' && (
          <div>
            {analytics && selectedCourse ? (
              <AnalyticsChart analytics={analytics} courseId={selectedCourse.id} />
            ) : (
              <div className="text-center py-12 text-gray-600">
                Select a course to view analytics
              </div>
            )}
          </div>
        )}
      </div>

      {/* Create/Join Course Modal */}
      {showCreateCourse && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          onClick={() => setShowCreateCourse(false)}>
          <div className="bg-white border border-gray-200 rounded-2xl p-6 w-full max-w-md"
            onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-5">
              <h3 className="font-bold text-gray-900">Create or Join Course</h3>
              <button onClick={() => setShowCreateCourse(false)}><X className="w-5 h-5 text-gray-600 hover:text-gray-900" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-sm text-gray-700 mb-1.5 block">Select Existing or Enter New *</label>
                <input
                  list="available-courses"
                  value={courseForm.course_name}
                  onChange={e => {
                    setCourseForm(p => ({ ...p, course_name: e.target.value }))
                    if (!availableCourses.length) fetchAvailableCourses()
                  }}
                  onFocus={() => { if (!availableCourses.length) fetchAvailableCourses() }}
                  className="w-full bg-white border border-gray-300 rounded-xl px-4 py-3 text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary"
                  placeholder="Type to create new or select existing..."
                />
                <datalist id="available-courses">
                  {availableCourses.map(c => (
                    <option key={c.id} value={c.course_name} />
                  ))}
                </datalist>
                <p className="text-xs text-gray-600 mt-2">
                  If the course exists, you'll be assigned to it. Otherwise, a new course will be created.
                </p>
              </div>
              <div>
                <label className="text-sm text-gray-700 mb-1.5 block">Description (optional for new courses)</label>
                <textarea
                  value={courseForm.description}
                  onChange={e => setCourseForm(p => ({ ...p, description: e.target.value }))}
                  rows={3}
                  className="w-full bg-white border border-gray-300 rounded-xl px-4 py-3 text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary resize-none"
                  placeholder="Brief course description..."
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button onClick={() => setShowCreateCourse(false)} className="flex-1 py-2.5 rounded-xl border border-gray-300 text-gray-700 hover:bg-gray-50 transition text-sm">Cancel</button>
                <button onClick={handleCreateCourse} className="flex-1 py-2.5 rounded-xl bg-primary hover:bg-primary-700 text-white transition text-sm font-medium">
                  {availableCourses.some(c => c.course_name === courseForm.course_name) ? 'Join Course' : 'Create Course'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Create Exam Modal */}
      {showCreateExam && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-gray-200 rounded-2xl p-6 w-full max-w-md">
            <div className="flex items-center justify-between mb-5">
              <h3 className="font-bold text-gray-900">Create New Exam</h3>
              <p className="text-sm text-gray-500">Course: <span className="font-medium text-gray-700">{selectedCourse?.course_name}</span></p>
              <button onClick={() => setShowCreateExam(false)}><X className="w-5 h-5 text-gray-600 hover:text-gray-900" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-sm text-gray-700 mb-1.5 block">Exam Title *</label>
                <input
                  value={examForm.exam_title}
                  onChange={e => setExamForm(p => ({ ...p, exam_title: e.target.value }))}
                  className="w-full bg-white border border-gray-300 rounded-xl px-4 py-3 text-gray-900 placeholder-gray-500 focus:outline-none focus:border-primary"
                  placeholder="e.g. Midterm Exam 2024"
                />
              </div>
              <div>
                <label className="text-sm text-gray-700 mb-1.5 block">Duration (minutes)</label>
                <input
                  type="number" min={5} value={examForm.duration_minutes}
                  onChange={e => setExamForm(p => ({ ...p, duration_minutes: Number(e.target.value) }))}
                  className="w-full bg-white border border-gray-300 rounded-xl px-4 py-3 text-gray-900 focus:outline-none focus:border-primary"
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button onClick={() => setShowCreateExam(false)} className="flex-1 py-2.5 rounded-xl border border-gray-300 text-gray-700 hover:bg-gray-50 transition text-sm">Cancel</button>
                <button onClick={handleCreateExam} className="flex-1 py-2.5 rounded-xl bg-primary hover:bg-primary-700 text-white transition text-sm font-medium">Create Exam</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
