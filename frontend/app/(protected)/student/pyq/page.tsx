'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Navbar from '@/components/Navbar';
import {
  getPYQsByCourse,
  downloadPYQ,
  getImportantQuestions,
  PYQDocument,
  QuestionCluster,
} from '@/services/pyqApi';
import { studentApi, Course } from '@/services/studentApi';
import { getToken, getUser } from '@/utils/auth';

type TabType = 'papers' | 'important';

export default function StudentPYQPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<TabType>('papers');
  const [courses, setCourses] = useState<Course[]>([]);
  const [selectedCourse, setSelectedCourse] = useState<number | null>(null);
  const [pyqDocuments, setPyqDocuments] = useState<PYQDocument[]>([]);
  const [importantQuestions, setImportantQuestions] = useState<QuestionCluster[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Auth check
  useEffect(() => {
    const token = getToken();
    const user = getUser();
    
    if (!token || !user || user.role !== 'student') {
      router.push('/login');
      return;
    }

    loadCourses();
  }, [router]);

  // Load courses
  const loadCourses = async () => {
    try {
      const response = await studentApi.getEnrolledCourses();
      setCourses(response.data);
    } catch (err: any) {
      setError('Failed to load courses');
    }
  };

  // Load data when course or tab changes
  useEffect(() => {
    if (selectedCourse) {
      if (activeTab === 'papers') {
        loadPYQs();
      } else {
        loadImportantQuestions();
      }
    } else {
      setPyqDocuments([]);
      setImportantQuestions([]);
    }
  }, [selectedCourse, activeTab]);

  const loadPYQs = async () => {
    if (!selectedCourse) return;
    
    setLoading(true);
    setError('');
    
    try {
      const data = await getPYQsByCourse(selectedCourse);
      // Only show processed documents to students
      setPyqDocuments(data.filter((doc: { is_processed: any; }) => doc.is_processed));
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load PYQs');
    } finally {
      setLoading(false);
    }
  };

  const loadImportantQuestions = async () => {
    if (!selectedCourse) return;
    
    setLoading(true);
    setError('');
    
    try {
      const data = await getImportantQuestions(selectedCourse, 50);
      setImportantQuestions(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load important questions');
    } finally {
      setLoading(false);
    }
  };

  // Handle download
  const handleDownload = async (docId: number, fileName: string) => {
    try {
      await downloadPYQ(docId, fileName);
    } catch (error: any) {
      alert('Failed to download file: ' + (error.response?.data?.detail || error.message));
    }
  };

  // Format file size
  const formatFileSize = (bytes?: number) => {
    if (!bytes) return 'Unknown';
    const mb = bytes / (1024 * 1024);
    return mb < 1 ? `${(bytes / 1024).toFixed(2)} KB` : `${mb.toFixed(2)} MB`;
  };

  // Format date
  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar role="student" />
      
      <div className="max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">
          Previous Year Question Papers
        </h1>

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {/* Course Selection */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select Course
          </label>
          <select
            value={selectedCourse || ''}
            onChange={(e) => setSelectedCourse(Number(e.target.value) || null)}
            className="w-full border border-gray-300 rounded-lg p-3 text-gray-900 bg-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
          >
            <option value="" className="text-gray-500">-- Select a Course --</option>
            {courses.map((course) => (
              <option key={course.id} value={course.id} className="text-gray-900">
                {course.course_name}
              </option>
            ))}
          </select>
        </div>

        {/* Tabs */}
        {selectedCourse && (
          <>
            <div className="flex gap-2 mb-6 border-b border-gray-200">
              <button
                onClick={() => setActiveTab('papers')}
                className={`px-6 py-3 font-medium transition-colors ${
                  activeTab === 'papers'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                📄 Previous Year Papers
              </button>
              <button
                onClick={() => setActiveTab('important')}
                className={`px-6 py-3 font-medium transition-colors ${
                  activeTab === 'important'
                    ? 'text-blue-600 border-b-2 border-blue-600'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                ⭐ Important Questions
              </button>
            </div>

            {/* Tab Content */}
            <div className="bg-white rounded-lg shadow-md p-6">
              {activeTab === 'papers' ? (
                // Papers Tab
                <>
                  <h2 className="text-xl font-semibold text-gray-800 mb-4">
                    Available Papers
                  </h2>
                  
                  {loading ? (
                    <div className="text-center py-8 text-gray-500">Loading...</div>
                  ) : pyqDocuments.length === 0 ? (
                    <div className="text-center py-8 text-gray-500">
                      No previous year papers available for this course yet.
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {pyqDocuments.map((doc) => (
                        <div
                          key={doc.id}
                          className="border border-gray-200 rounded-lg p-4 hover:shadow-lg transition-shadow"
                        >
                          <div className="flex items-start gap-3">
                            <span className="text-3xl">
                              {doc.file_type === 'pdf' ? '📄' : 
                               doc.file_type.includes('doc') ? '📝' :
                               doc.file_type.includes('ppt') ? '📊' : '🖼️'}
                            </span>
                            <div className="flex-1">
                              <h3 className="font-medium text-gray-900 mb-1">
                                {doc.file_name}
                              </h3>
                              <p className="text-sm text-gray-500 mb-2">
                                {formatFileSize(doc.file_size)} • {formatDate(doc.uploaded_at)}
                              </p>
                              <button
                                onClick={() => handleDownload(doc.id, doc.file_name)}
                                className="w-full px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
                              >
                                📥 Download
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              ) : (
                // Important Questions Tab
                <>
                  <div className="mb-4">
                    <h2 className="text-xl font-semibold text-gray-800">
                      Most Important Questions
                    </h2>
                    <p className="text-sm text-gray-600 mt-1">
                      Questions ranked by frequency of occurrence across multiple years
                    </p>
                  </div>
                  
                  {loading ? (
                    <div className="text-center py-8 text-gray-500">Loading...</div>
                  ) : importantQuestions.length === 0 ? (
                    <div className="text-center py-8 text-gray-500">
                      No questions extracted yet. Ask your teacher to upload PYQ documents!
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {importantQuestions.map((cluster, index) => (
                        <div
                          key={cluster.id}
                          className="border-l-4 border-blue-500 bg-gray-50 p-4 rounded-r-lg"
                        >
                          <div className="flex items-start gap-3">
                            <div className="flex-shrink-0 w-8 h-8 bg-blue-500 text-white rounded-full flex items-center justify-center font-bold">
                              {index + 1}
                            </div>
                            <div className="flex-1">
                              <p className="text-gray-900 mb-2 leading-relaxed">
                                {cluster.representative_question}
                              </p>
                              <div className="flex flex-wrap gap-3 text-sm">
                                <span className="inline-flex items-center px-3 py-1 bg-green-100 text-green-800 rounded-full">
                                  📊 Appeared {cluster.total_occurrences} {cluster.total_occurrences === 1 ? 'time' : 'times'}
                                </span>
                                <span className="inline-flex items-center px-3 py-1 bg-blue-100 text-blue-800 rounded-full">
                                  ⚡ Importance: {cluster.importance_score.toFixed(0)}%
                                </span>
                                <span className={`inline-flex items-center px-3 py-1 rounded-full font-semibold ${
                                  cluster.importance_label === 'Highly Important' 
                                    ? 'bg-red-100 text-red-800' 
                                    : 'bg-orange-100 text-orange-800'
                                }`}>
                                  {cluster.importance_label === 'Highly Important' ? '🔥' : '⭐'} {cluster.importance_label}
                                </span>
                                {cluster.question_type && (
                                  <span className="inline-flex items-center px-3 py-1 bg-purple-100 text-purple-800 rounded-full">
                                    📝 {cluster.question_type}
                                  </span>
                                )}
                                {cluster.source_documents && cluster.source_documents.length > 0 ? (
                                  <div className="relative group">
                                    <span className="inline-flex items-center px-3 py-1 bg-gray-200 text-gray-700 rounded-full cursor-pointer hover:bg-gray-300 transition">
                                      📁 {cluster.source_doc_count} {cluster.source_doc_count === 1 ? 'source' : 'sources'}
                                    </span>
                                    <div className="absolute left-0 top-full mt-1 w-64 bg-white border border-gray-300 rounded-lg shadow-lg p-3 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10">
                                      <p className="text-xs font-semibold text-gray-600 mb-2">Source Documents:</p>
                                      {cluster.source_documents.map((doc) => (
                                        <button
                                          key={doc.id}
                                          onClick={() => handleDownload(doc.id, doc.file_name)}
                                          className="w-full text-left px-2 py-1.5 text-sm text-blue-600 hover:bg-blue-50 rounded flex items-center gap-2 mb-1"
                                        >
                                          <span>📄</span>
                                          <span className="truncate">{doc.file_name}</span>
                                        </button>
                                      ))}
                                    </div>
                                  </div>
                                ) : (
                                  <span className="inline-flex items-center px-3 py-1 bg-gray-200 text-gray-700 rounded-full">
                                    📁 {cluster.source_doc_count} {cluster.source_doc_count === 1 ? 'source' : 'sources'}
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
