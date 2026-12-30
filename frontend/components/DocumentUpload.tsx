'use client'
import { useState, useRef, useEffect } from 'react'
import { Upload, X, FileText, Loader2, CheckCircle, AlertCircle } from 'lucide-react'
import { materialsApi, coursesApi } from '@/services/api'
import toast from 'react-hot-toast'

interface UploadFile {
  file: File
  status: 'pending' | 'uploading' | 'success' | 'error'
  progress: number
  error?: string
  id?: number
}

interface Course {
  id: number
  course_name: string
  description: string
}

interface DocumentUploadProps {
  courseId?: number
  onUploadComplete: () => void
  showCourseSelector?: boolean
}

export default function DocumentUpload({ 
  courseId: initialCourseId, 
  onUploadComplete,
  showCourseSelector = false 
}: DocumentUploadProps) {
  const [files, setFiles] = useState<UploadFile[]>([])
  const [isDragging, setIsDragging] = useState(false)
  const [courses, setCourses] = useState<Course[]>([])
  const [selectedCourseId, setSelectedCourseId] = useState<number | null>(initialCourseId || null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (showCourseSelector) {
      fetchCourses()
    }
  }, [showCourseSelector])

  const fetchCourses = async () => {
    try {
      const res = await coursesApi.list()
      setCourses(res.data)
      if (res.data.length > 0 && !selectedCourseId) {
        setSelectedCourseId(res.data[0].id)
      }
    } catch {
      toast.error('Failed to load courses')
    }
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const droppedFiles = Array.from(e.dataTransfer.files)
    addFiles(droppedFiles)
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const selectedFiles = Array.from(e.target.files)
      addFiles(selectedFiles)
      // Reset the input to allow selecting the same file again
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    }
  }

  const addFiles = (newFiles: File[]) => {
    // Check if course is selected
    const courseId = selectedCourseId || initialCourseId
    if (!courseId) {
      toast.error('Please select a course before uploading files')
      return
    }

    const validFiles = newFiles.filter(file => {
      const validTypes = ['.pdf', '.docx', '.pptx', '.txt', '.md']
      const ext = '.' + file.name.split('.').pop()?.toLowerCase()
      if (!validTypes.includes(ext)) {
        toast.error(`${file.name}: Invalid file type. Allowed: PDF, Word, PowerPoint, TXT, MD`)
        return false
      }
      return true
    })

    const uploadFiles: UploadFile[] = validFiles.map(file => ({
      file,
      status: 'pending',
      progress: 0
    }))

    setFiles(prev => [...prev, ...uploadFiles])
    uploadFiles.forEach(uf => uploadFile(uf, courseId))
  }

  const uploadFile = async (uploadFile: UploadFile, courseId: number) => {
    setFiles(prev => prev.map(f => 
      f.file === uploadFile.file ? { ...f, status: 'uploading' as const, progress: 0 } : f
    ))

    try {
      const res = await materialsApi.upload(courseId, uploadFile.file)
      
      setFiles(prev => prev.map(f => 
        f.file === uploadFile.file 
          ? { ...f, status: 'success' as const, progress: 100, id: res.data.id } 
          : f
      ))
      
      toast.success(`${uploadFile.file.name} uploaded successfully!`)
      
      // Small delay to ensure database has committed
      setTimeout(() => {
        onUploadComplete()
      }, 500)
    } catch (err: any) {
      console.error('Upload error:', err)
      const errorMsg = err.response?.data?.detail || err.message || 'Upload failed'
      setFiles(prev => prev.map(f => 
        f.file === uploadFile.file 
          ? { ...f, status: 'error' as const, error: errorMsg } 
          : f
      ))
      toast.error(`${uploadFile.file.name}: ${errorMsg}`)
    }
  }

  const removeFile = (file: File) => {
    setFiles(prev => prev.filter(f => f.file !== file))
  }

  const clearCompleted = () => {
    setFiles(prev => prev.filter(f => f.status === 'uploading' || f.status === 'pending'))
  }

  const courseId = selectedCourseId || initialCourseId

  return (
    <div className="space-y-4">
      {/* Course Selector */}
      {showCourseSelector && courses.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
          <label className="block text-sm font-medium text-gray-900 mb-2">
            Select Course <span className="text-red-500">*</span>
          </label>
          <select
            value={selectedCourseId || ''}
            onChange={(e) => setSelectedCourseId(Number(e.target.value))}
            className="w-full bg-white border border-gray-300 rounded-lg px-3 py-2 text-sm text-gray-900 focus:outline-none focus:border-primary"
          >
            <option value="" disabled>Choose a course...</option>
            {courses.map(course => (
              <option key={course.id} value={course.id}>
                {course.course_name}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Dropzone */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => {
          if (!courseId) {
            toast.error('Please select a course first')
            return
          }
          fileInputRef.current?.click()
        }}
        className={`
          border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all
          ${!courseId 
            ? 'border-gray-300 bg-gray-50 opacity-60 cursor-not-allowed' 
            : isDragging 
              ? 'border-primary bg-blue-50' 
              : 'border-gray-300 hover:border-primary bg-white'
          }
        `}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.pptx,.txt,.md"
          onChange={handleFileSelect}
          className="hidden"
          disabled={!courseId}
        />
        <Upload className={`w-12 h-12 mx-auto mb-3 ${
          !courseId ? 'text-gray-400' : isDragging ? 'text-primary' : 'text-gray-500'
        }`} />
        <p className="text-gray-900 font-medium mb-1">
          {!courseId 
            ? 'Select a course to upload files' 
            : isDragging 
              ? 'Drop files here' 
              : 'Click to upload or drag and drop'
          }
        </p>
        <p className="text-gray-600 text-sm">
          PDF, Word, PowerPoint, TXT, or MD files (any size)
        </p>
      </div>

      {/* Upload Queue */}
      {files.length > 0 && (
        <div className="bg-gray-50 border border-gray-200 rounded-xl p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-gray-900 font-medium">Uploading {files.length} file{files.length !== 1 ? 's' : ''}</h3>
            {files.some(f => f.status === 'success') && (
              <button
                onClick={clearCompleted}
                className="text-gray-600 hover:text-gray-900 text-sm transition"
              >
                Clear completed
              </button>
            )}
          </div>
          <div className="space-y-2">
            {files.map((uf, idx) => (
              <div key={idx} className="bg-white border border-gray-200 rounded-lg p-3">
                <div className="flex items-start gap-3">
                  <FileText className="w-5 h-5 text-gray-500 mt-0.5 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <p className="text-gray-900 text-sm font-medium truncate">{uf.file.name}</p>
                      {uf.status === 'uploading' && <Loader2 className="w-4 h-4 text-primary animate-spin flex-shrink-0" />}
                      {uf.status === 'success' && <CheckCircle className="w-4 h-4 text-green-600 flex-shrink-0" />}
                      {uf.status === 'error' && <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />}
                      {uf.status === 'pending' && (
                        <button onClick={() => removeFile(uf.file)} className="text-gray-500 hover:text-gray-900">
                          <X className="w-4 h-4" />
                        </button>
                      )}
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-600">
                      <span>{(uf.file.size / 1024 / 1024).toFixed(2)} MB</span>
                      {uf.status === 'uploading' && <span>• Uploading...</span>}
                      {uf.status === 'success' && <span className="text-green-600">• Uploaded</span>}
                      {uf.status === 'error' && <span className="text-red-600">• {uf.error}</span>}
                    </div>
                    {uf.status === 'uploading' && (
                      <div className="mt-2 w-full bg-gray-200 rounded-full h-1.5">
                        <div 
                          className="bg-primary h-1.5 rounded-full transition-all duration-300"
                          style={{ width: '60%' }}
                        />
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
