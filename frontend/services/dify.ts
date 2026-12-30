/**
 * Dify AI Service - Integrates with Dify locally running at http://localhost/v1
 */

import axios from 'axios'
import { getUser } from '@/utils/auth'

const DIFY_BASE_URL = 'http://localhost/v1'
const DIFY_APP_API_KEY = process.env.NEXT_PUBLIC_DIFY_APP_API_KEY
const DIFY_DATASET_API_KEY = process.env.NEXT_PUBLIC_DIFY_DATASET_API_KEY
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

const difyClient = axios.create({
  baseURL: DIFY_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

const difyDatasetClient = axios.create({
  baseURL: DIFY_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

if (DIFY_APP_API_KEY) {
  difyClient.defaults.headers.common.Authorization = `Bearer ${DIFY_APP_API_KEY}`
}

if (DIFY_DATASET_API_KEY) {
  difyDatasetClient.defaults.headers.common.Authorization = `Bearer ${DIFY_DATASET_API_KEY}`
}

interface ChatResponse {
  data: {
    answer: string
    conversation_id: string
    sources: Array<{
      content: string
      source: string
      page?: number
    }>
  }
}

type DocumentIndexingStatus = 'indexing' | 'completed' | 'error' | 'waiting' | null

const DIFY_SESSION_USER_KEY = 'dify_session_user'

const getDifyUser = () => {
  const authUser = getUser()
  if (authUser?.id) return `student_${authUser.id}`

  if (typeof window !== 'undefined') {
    let sessionUser = sessionStorage.getItem(DIFY_SESSION_USER_KEY)
    if (!sessionUser) {
      sessionUser = `student_session_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`
      sessionStorage.setItem(DIFY_SESSION_USER_KEY, sessionUser)
    }
    return sessionUser
  }

  return 'student_session_unknown'
}

export const difyApi = {
  // ─── UPDATED: routes through FastAPI → Dify pipeline ──────────────────────
  chat: async (
    question: string,
    courseId: number,
    chatHistory: object[] = [],
    conversationId: string = '',
    datasetId?: string | null
  ): Promise<ChatResponse> => {
    try {
      const safeConversationId =
        conversationId === 'new' || conversationId === '' ? null : conversationId

      console.log('📤 Dify chat request via FastAPI:', {
        courseId,
        datasetId: datasetId || 'none',
        question,
        conversationId: safeConversationId || 'new',
      })

      const response = await axios.post(
        `${API_BASE_URL}/chat/dify`,
        {
          question,
          course_id: courseId,
          dataset_id: datasetId || '',
          conversation_id: safeConversationId,
          user_id: getDifyUser(),
        },
        {
          headers: { 'Content-Type': 'application/json' },
          withCredentials: true,
        }
      )

      console.log('📥 FastAPI /chat/dify response:', {
        conversationId: response.data.conversation_id,
        chunksUsed: response.data.chunks_used,
        hasAnswer: !!response.data.answer,
      })

      return {
        data: {
          answer: response.data.answer || 'No response generated',
          conversation_id: response.data.conversation_id || '',
          sources: response.data.sources || [],
        },
      }
    } catch (error: any) {
      console.error('❌ FastAPI /chat/dify Error:', JSON.stringify(error.response?.data, null, 2))
      throw error
    }
  },

  // ─── unchanged below ───────────────────────────────────────────────────────

  uploadToKnowledgeBase: async (file: File, datasetId: string): Promise<any> => {
    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await difyDatasetClient.post(
        `/datasets/${datasetId}/document/create_by_file`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          timeout: 120000,
        }
      )
      return response.data
    } catch (error: any) {
      console.error('❌ Dify KB Upload Error:', error.message)
      return null
    }
  },

  getDocumentStatus: async (datasetId: string, documentId: string): Promise<DocumentIndexingStatus> => {
    try {
      const response = await difyDatasetClient.get(`/datasets/${datasetId}/documents`)
      const documents = response.data?.data || response.data?.documents || []
      const doc = documents.find(
        (item: any) => item?.id === documentId || item?.document?.id === documentId
      )
      return doc?.indexing_status || null
    } catch (error: any) {
      console.error('❌ Dify document status error:', error.message)
      return null
    }
  },

  getCourseDatasetId: async (_courseId: number): Promise<string | null> => null,
}