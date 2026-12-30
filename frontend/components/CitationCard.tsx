'use client'
import { useState } from 'react'
import { FileText, ChevronDown, ChevronUp } from 'lucide-react'

interface Source {
  content: string
  source: string
  page?: number
}

interface CitationCardProps {
  sources: Source[]
}

export default function CitationCard({ sources }: CitationCardProps) {
  const [expandedIndex, setExpandedIndex] = useState<number | null>(null)

  if (!sources || sources.length === 0) return null

  const toggleExpand = (index: number) => {
    setExpandedIndex(expandedIndex === index ? null : index)
  }

  return (
    <div className="mt-4 space-y-2">
      <div className="flex items-center gap-2 text-sm text-gray-600 mb-2 font-medium">
        <FileText className="w-4 h-4" />
        <span>Referenced Sources ({sources.length})</span>
      </div>
      
      {sources.map((source, index) => (
        <div 
          key={index}
          className="bg-gray-50 border border-gray-200 rounded-md overflow-hidden"
        >
          {/* Header */}
          <button
            onClick={() => toggleExpand(index)}
            className="w-full flex items-center justify-between gap-3 p-3 hover:bg-gray-100 transition text-left"
          >
            <div className="flex items-center gap-2 flex-1 min-w-0">
              <span className="text-primary text-sm font-medium flex-shrink-0">
                [{index + 1}]
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-sm text-gray-900 font-medium truncate">
                  {source.source}
                </p>
                {source.page && (
                  <p className="text-xs text-gray-600">
                    Page {source.page}
                  </p>
                )}
              </div>
            </div>
            {expandedIndex === index ? (
              <ChevronUp className="w-4 h-4 text-gray-500 flex-shrink-0" />
            ) : (
              <ChevronDown className="w-4 h-4 text-gray-500 flex-shrink-0" />
            )}
          </button>

          {/* Expanded Content */}
          {expandedIndex === index && (
            <div className="px-3 pb-3 pt-1 border-t border-gray-200">
              <div className="bg-white rounded border border-gray-200 p-3 mt-2">
                <p className="text-sm text-gray-700 leading-relaxed">
                  "{source.content}"
                </p>
              </div>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
