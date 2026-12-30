'use client'
import { useEffect, useRef, useState } from 'react'
import { FileText, Download, Trash2, Loader2 } from 'lucide-react'
import { materialsApi } from '@/services/api'
import { difyApi } from '@/services/dify'
import toast from 'react-hot-toast'

interface Material {
  id: number
  file_name: string
  file_type: string
  file_size: number
  is_indexed: number
  uploaded_at: string
  dify_document_id?: string | null
}

interface DocumentListProps {
  materials: Material[]
  onDelete?: (id: number) => void
  canDelete?: boolean
  datasetId?: string | null
}

type DifyStatus = 'indexing' | 'completed' | 'error' | 'waiting' | null

export default function DocumentList({
  materials,
  onDelete,
  canDelete = false,
  datasetId = null,
}: DocumentListProps) {
  const [difyStatuses, setDifyStatuses] = useState<Record<number, DifyStatus>>({})
  const pollingTimersRef = useRef<Map<number, ReturnType<typeof setTimeout>>>(new Map())
  const pollingAttemptsRef = useRef<Map<number, number>>(new Map())

  const stopPolling = (materialId: number) => {
    const timer = pollingTimersRef.current.get(materialId)
    if (timer) {
      clearTimeout(timer)
      pollingTimersRef.current.delete(materialId)
    }
  }

  const pollDocumentStatus = async (material: Material) => {
    if (!datasetId || !material.dify_document_id) return

    const attempt = pollingAttemptsRef.current.get(material.id) || 0
    if (attempt >= 10) {
      stopPolling(material.id)
      return
    }
    pollingAttemptsRef.current.set(material.id, attempt + 1)

    const status = await difyApi.getDocumentStatus(datasetId, material.dify_document_id)
    if (status) {
      setDifyStatuses(prev => ({ ...prev, [material.id]: status }))
    }

    if (status === 'completed' || status === 'error') {
      stopPolling(material.id)
      return
    }

    const timer = setTimeout(() => pollDocumentStatus(material), 10000)
    pollingTimersRef.current.set(material.id, timer)
  }

  useEffect(() => {
    if (!datasetId) return
    materials.forEach(material => {
      if (!material.dify_document_id) return
      const current = difyStatuses[material.id]
      if (current === 'completed' || current === 'error') return
      if (!pollingTimersRef.current.has(material.id)) {
        pollDocumentStatus(material)
      }
    })
  }, [materials, datasetId])

  useEffect(() => {
    return () => {
      pollingTimersRef.current.forEach(timer => clearTimeout(timer))
      pollingTimersRef.current.clear()
      pollingAttemptsRef.current.clear()
    }
  }, [])
  const handleDownload = async (materialId: number, fileName: string) => {
    try {
      const response = await materialsApi.download(materialId)
      const blob = response.data
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = fileName
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      toast.success('Download started')
    } catch (err) {
      toast.error('Failed to download file')
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Are you sure you want to delete this document?')) return
    
    try {
      await materialsApi.delete(id)
      toast.success('Document deleted')
      onDelete?.(id)
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to delete')
    }
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / 1024 / 1024).toFixed(2) + ' MB'
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const getFileIcon = (fileType: string) => {
    if (fileType === '.pdf') return '📄'
    if (fileType === '.txt') return '📝'
    if (fileType === '.md') return '📋'
    return '📎'
  }

  if (materials.length === 0) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-xl p-12 text-center">
        <FileText className="w-16 h-16 text-slate-600 mx-auto mb-4" />
        <h3 className="text-white font-medium mb-2">No documents yet</h3>
        <p className="text-slate-400 text-sm">Upload course materials to get started</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-white font-medium">
          {materials.length} document{materials.length !== 1 ? 's' : ''}
        </h3>
      </div>
      
      <div className="grid gap-3">
        {materials.map(material => (
          <div 
            key={material.id}
            className="bg-slate-800 border border-slate-700 hover:border-slate-600 rounded-xl p-4 transition group"
          >
            <div className="flex items-start gap-4">
              {/* File Icon */}
              <div className="text-3xl flex-shrink-0">
                {getFileIcon(material.file_type)}
              </div>
              
              {/* File Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h4 className="text-white font-medium truncate">
                        {material.file_name}
                      </h4>
                      {material.dify_document_id && (
                        <span className="text-xs flex-shrink-0">
                          {difyStatuses[material.id] === 'completed' && '✅'}
                          {difyStatuses[material.id] === 'error' && '❌'}
                          {(difyStatuses[material.id] === 'indexing' ||
                            difyStatuses[material.id] === 'waiting' ||
                            difyStatuses[material.id] === null ||
                            difyStatuses[material.id] === undefined) && (
                            <Loader2 className="w-3 h-3 text-slate-400 animate-spin" />
                          )}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-slate-400">
                      <span>{formatFileSize(material.file_size)}</span>
                      <span>•</span>
                      <span>{formatDate(material.uploaded_at)}</span>
                    </div>
                  </div>
                </div>
                
                {/* Actions */}
                <div className="flex items-center gap-2 mt-3 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => handleDownload(material.id, material.file_name)}
                    className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 transition"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download
                  </button>
                  
                  {canDelete && onDelete && (
                    <>
                      <span className="text-slate-700">•</span>
                      <button
                        onClick={() => handleDelete(material.id)}
                        className="flex items-center gap-1.5 text-xs text-red-400 hover:text-red-300 transition"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        Delete
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
