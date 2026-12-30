'use client'
import { useState, useEffect, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import DocumentList from '@/components/DocumentList'
import { studentApi } from '@/services/studentApi'
import { FileText, BookOpen, CheckCircle, Clock } from 'lucide-react'

interface Course { id: number; course_name: string }
interface Material { id: number; file_name: string; file_type: string; file_size: number; is_indexed: number; uploaded_at: string }

function MaterialsContent() {
  const searchParams = useSearchParams()
  const initialCourseId = searchParams.get('courseId') ? Number(searchParams.get('courseId')) : null

  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourse, setSelectedCourse] = useState<number | null>(initialCourseId)
  const [materials, setMaterials] = useState<Material[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    studentApi.getEnrolledCourses().then(res => {
      setCourses(res.data)
      if (!selectedCourse && res.data.length > 0) setSelectedCourse(res.data[0].id)
    }).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (selectedCourse) {
      studentApi.getMaterials(selectedCourse).then(res => setMaterials(res.data))
        .catch(() => toast.error('Failed to load materials'))
    }
  }, [selectedCourse])

  const formatSize = (bytes: number) => {
    if (!bytes) return ''
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Course Materials</h1>
          <p className="text-gray-600 mt-1">Study materials uploaded by your teachers</p>
        </div>
        <div className="flex gap-2 flex-wrap mb-6">
          {courses.map(c => (
            <button key={c.id} onClick={() => setSelectedCourse(c.id)}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition ${
                selectedCourse === c.id
                  ? 'bg-primary text-white hover:bg-primary-700'
                  : 'bg-white text-gray-600 border border-gray-200 hover:border-gray-300'
              }`}
            >
              {c.course_name}
            </button>
          ))}
        </div>
        {materials.length === 0 ? (
          <div className="bg-white border border-dashed border-gray-300 rounded-xl p-16 text-center">
            <FileText className="w-12 h-12 text-gray-400 mx-auto mb-3" />
            <p className="text-gray-600">No materials uploaded for this course yet</p>
          </div>
        ) : (
          <DocumentList materials={materials} canDelete={false} />
        )}
        {materials.length > 0 && (
          <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-xl">
            <p className="text-blue-900 text-sm flex items-center gap-2">
              <BookOpen className="w-4 h-4" />
              These materials are indexed for AI Chat. Go to <strong className="mx-1">AI Chat Tutor</strong> to ask questions about them.
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

export default function MaterialsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-section flex items-center justify-center"><div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>}>
      <MaterialsContent />
    </Suspense>
  )
}
