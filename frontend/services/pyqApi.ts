import { api } from './api';

// PYQ Document interface
export interface PYQDocument {
  id: number;
  course_id: number;
  course_name: string;
  file_name: string;
  file_type: string;
  file_size?: number;
  uploaded_by: number;
  uploader_name: string;
  uploaded_at: string;
  is_processed: boolean;
  processing_status: string;
  error_message?: string;
}

// Question Cluster interface
export interface QuestionCluster {
  id: number;
  representative_question: string;
  total_occurrences: number;
  importance_score: number;
  source_doc_count: number;
  question_type?: string;
  source_documents?: Array<{
    id: number;
    file_name: string;
  }>;
  importance_label: string;  // "Highly Important" or "Important"
}

// Upload PYQ document
export const uploadPYQ = async (courseId: number, file: File) => {
  const formData = new FormData();
  formData.append('course_id', courseId.toString());
  formData.append('file', file);

  const response = await api.post('/pyq/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

// Get all PYQs for a course
export const getPYQsByCourse = async (courseId: number): Promise<PYQDocument[]> => {
  const response = await api.get(`/pyq/course/${courseId}`);
  return response.data;
};

// Delete PYQ document
export const deletePYQ = async (docId: number) => {
  const response = await api.delete(`/pyq/${docId}`);
  return response.data;
};

// Download PYQ document
export const downloadPYQ = async (docId: number, fileName: string) => {
  try {
    const response = await api.get(`/pyq/download/${docId}`, {
      responseType: 'blob',
    });
    
    // Create blob link to download
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', fileName);
    document.body.appendChild(link);
    link.click();
    
    // Clean up
    link.parentNode?.removeChild(link);
    window.URL.revokeObjectURL(url);
  } catch (error: any) {
    console.error('Download error:', error);
    throw error;
  }
};

// Get important questions for a course
export const getImportantQuestions = async (
  courseId: number,
  limit: number = 20
): Promise<QuestionCluster[]> => {
  const response = await api.get(
    `/pyq/important-questions/${courseId}?limit=${limit}`
  );
  return response.data;
};

// Trigger processing for a document
export const triggerProcessing = async (docId: number) => {
  const response = await api.post(`/pyq/process/${docId}`, {});
  return response.data;
};
