/**
 * Student-specific API calls — all hit /student/* endpoints
 */
import { api } from './api'

export interface Course {
  id: number;
  course_name: string;
  description?: string;
  dify_dataset_id?: string | null;
}

export const studentApi = {
  // Courses
  getEnrolledCourses: () => api.get('/student/courses'),
  getAvailableCourses: () => api.get('/student/courses/available'),
  enroll: (courseId: number) => api.post(`/student/courses/${courseId}/enroll`),

  // Materials
  getMaterials: (courseId: number) => api.get(`/student/courses/${courseId}/materials`),
  getCourseMaterials: (courseId: number) => api.get(`/courses/${courseId}/materials`),
  getCoursePYQs: (courseId: number) => api.get(`/courses/${courseId}/pyqs`),

  // AI Chat — args: (courseId, question, chatHistory?)
  chat: (courseId: number, question: string, chatHistory: object[] = []) =>
    api.post('/student/chat', { question, course_id: courseId, chat_history: chatHistory }),
  saveChat: (courseId: number, question: string, answer: string, sessionId?: number | null) =>
    api.post('/student/chat', { question, course_id: courseId, answer, session_id: sessionId ?? null }),
  getChatSessions: () => api.get('/student/chat-sessions'),
  getChatSessionMessages: (sessionId: number) => api.get(`/student/chat-sessions/${sessionId}`),

  // Exams
  getExams: (courseId: number) => api.get(`/student/courses/${courseId}/exams`),
  getExamQuestions: (examId: number) => api.get(`/student/exams/${examId}/questions`),
  submitExam: (examId: number, answers: Record<string, string>) =>
    api.post('/exams/submit', { exam_id: examId, answers }),
  getLeaderboard: (examId: number) => api.get(`/student/results/${examId}/leaderboard`),

  // Results
  getMyResults: () => api.get('/student/results'),

  // Analytics
  getAnalytics: () => api.get('/student/analytics'),

  // PYQ Analysis
  analyzePYQ: (courseId: number) => api.post(`/student/courses/${courseId}/pyq-analysis`),
}
