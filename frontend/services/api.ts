import axios from 'axios'
import { getToken, clearAuth } from '@/utils/auth'

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      clearAuth()
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ── Auth ──────────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: { name: string; email: string; password: string; role: string }) =>
    api.post('/auth/register', data),
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
  me: () => api.get('/auth/me'),
}

// ── Courses ───────────────────────────────────────────────────────────────

export const coursesApi = {
  createOrJoin: (data: { course_name: string; description?: string }) =>
    api.post('/courses/create-or-join', data),
  available: () => api.get('/courses/available'),
  list: () => api.get('/courses/list'),
  enrolled: () => api.get('/courses/enrolled'),
  enroll: (course_id: number) => api.post('/courses/enroll', { course_id }),
  get: (id: number) => api.get(`/courses/${id}`),
  delete: (courseId: number) => api.delete(`/courses/${courseId}`),
  deleteMaterial: (courseId: number, materialId: number) =>
    api.delete(`/courses/${courseId}/materials/${materialId}`),
  deletePYQ: (courseId: number, pyqId: number) =>
    api.delete(`/courses/${courseId}/pyqs/${pyqId}`),
  createAssignment: (courseId: number, data: object) =>
    api.post(`/courses/${courseId}/assignments`, data),
  getAssignments: (courseId: number) => api.get(`/courses/${courseId}/assignments`),
}

// ── Materials ─────────────────────────────────────────────────────────────

export const materialsApi = {
  upload: async (courseId: number, file: File) => {
    const formData = new FormData()
    formData.append('file', file)

    // FastAPI handles upload + Dify KB indexing server-side
    return api.post(`/materials/upload?course_id=${courseId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },
  list: (courseId: number) => api.get(`/materials/course/${courseId}`, {
    headers: { 'Cache-Control': 'no-cache' }
  }),
  status: (materialId: number) => api.get(`/materials/${materialId}/status`),
  download: (materialId: number) => api.get(`/materials/download/${materialId}`, { responseType: 'blob' }),
  delete: (materialId: number) => api.delete(`/materials/${materialId}`),
}

// ── Chat ──────────────────────────────────────────────────────────────────

export const chatApi = {
  query: (question: string, courseId: number, chatHistory: object[] = []) =>
    api.post('/chat/query', { question, course_id: courseId, chat_history: chatHistory }),
}

// ── Exams ─────────────────────────────────────────────────────────────────

export const examsApi = {
  create: (courseId: number, data: object) =>
    api.post(`/exams/create?course_id=${courseId}`, data),
  addQuestion: (examId: number, data: object) =>
    api.post(`/exams/${examId}/add-question`, data),
  generateQuestions: (examId: number, topic: string, num: number = 5) =>
    api.post(`/exams/${examId}/generate-questions?topic=${encodeURIComponent(topic)}&num_questions=${num}`),
  listByCourse: (courseId: number) => api.get(`/exams/course/${courseId}`),
  get: (examId: number) => api.get(`/exams/${examId}`),
  submit: (examId: number, answers: Record<string, string>) =>
    api.post('/exams/submit', { exam_id: examId, answers }),
}

// ── Results ───────────────────────────────────────────────────────────────

export const resultsApi = {
  my: () => api.get('/results/my'),
  byStudent: (studentId: number) => api.get(`/results/student/${studentId}`),
  byExam: (examId: number) => api.get(`/results/exam/${examId}`),
}

// ── Analytics ─────────────────────────────────────────────────────────────

export const analyticsApi = {
  course: (courseId: number) => api.get(`/analytics/course/${courseId}`),
  students: (courseId: number) => api.get(`/analytics/course/${courseId}/students`),
  examStats: (examId: number) => api.get(`/analytics/exam/${examId}/stats`),
}
