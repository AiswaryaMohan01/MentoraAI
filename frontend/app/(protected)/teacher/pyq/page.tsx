'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Navbar from '@/components/Navbar';
import {
  uploadPYQ,
  getPYQsByCourse,
  downloadPYQ,
  PYQDocument,
} from '@/services/pyqApi';
import { coursesApi } from '@/services/api';
import { getToken, getUser } from '@/utils/auth';

interface Course {
  id: number;
  course_name: string;
  description: string;
}

export default function TeacherPYQPage() {
  const router = useRouter();
  const [courses, setCourses] = useState<Course[]>([]);
  const [selectedCourse, setSelectedCourse] = useState<number | null>(null);
  const [pyqDocuments, setPyqDocuments] = useState<PYQDocument[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Auth check
  useEffect(() => {
    const token = getToken();
    const user = getUser();
    
    if (!token || !user || user.role !== 'teacher') {
      router.push('/login');
      return;
    }

    loadCourses();
  }, [router]);

  // Load courses
  const loadCourses = async () => {
    try {
      const response = await coursesApi.list();
      setCourses(response.data);
    } catch (err: any) {
      setError('Failed to load courses');
    }
  };

  // Load PYQs when course selected
  useEffect(() => {
    if (selectedCourse) {
      loadPYQs();
    } else {
      setPyqDocuments([]);
    }
  }, [selectedCourse]);

  const loadPYQs = async () => {
    if (!selectedCourse) return;
    
    setLoading(true);
    setError('');
    
    try {
      const data = await getPYQsByCourse(selectedCourse);
      setPyqDocuments(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load PYQs');
    } finally {
      setLoading(false);
    }
  };

  // Handle file upload
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selectedCourse) {
      setError('Please select a course first');
      return;
    }

    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const allowedTypes = ['pdf', 'doc', 'docx', 'ppt', 'pptx', 'jpg', 'jpeg', 'png'];
    const fileExt = file.name.split('.').pop()?.toLowerCase();
    
    if (!fileExt || !allowedTypes.includes(fileExt)) {
      setError(`Invalid file type. Allowed: ${allowedTypes.join(', ')}`);
      e.target.value = '';
      return;
    }

    // Validate file size (max 20MB)
    if (file.size > 20 * 1024 * 1024) {
      setError('File size must be less than 20MB');
      e.target.value = '';
      return;
    }

    setUploading(true);
    setError('');
    setSuccess('');

    try {
      await uploadPYQ(selectedCourse, file);
      setSuccess('File uploaded successfully! Processing in background...');
      e.target.value = '';
      
      // Reload PYQs after a short delay
      setTimeout(() => {
        loadPYQs();
        setSuccess('');
      }, 2000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload file');
    } finally {
      setUploading(false);
    }
  };

  // Handle delete
  const handleDelete = async (docId: number, fileName: string) => {
    if (!confirm(`Are you sure you want to delete "${fileName}"?`)) {
      return;
    }
    if (!selectedCourse) return;

    try {
      await coursesApi.deletePYQ(selectedCourse, docId);
      setPyqDocuments(prev => prev.filter(doc => doc.id !== docId));
      setSuccess('Document deleted successfully');
      setTimeout(() => setSuccess(''), 3000);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete document');
    }
  };

  // Handle download
  const handleDownload = async (docId: number, fileName: string) => {
    try {
      await downloadPYQ(docId, fileName);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to download file');
    }
  };

  // Get status badge color
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800';
      case 'processing':
        return 'bg-yellow-100 text-yellow-800';
      case 'failed':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  // Format file size
  const formatFileSize = (bytes?: number) => {
    if (!bytes) return 'Unknown';
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(2)} MB`;
  };

  // Format date
  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar role="teacher" />
      
      <div className="max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">
          Previous Year Question Papers
        </h1>

        {/* Error/Success Messages */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}
        {success && (
          <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-lg text-green-700">
            {success}
          </div>
        )}

        {/* Course Selection */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Select Course <span className="text-red-500">*</span>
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

        {/* Upload Section */}
        {selectedCourse && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">
              📁 Upload PYQ Documents
            </h2>
            <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-400 transition-colors">
              <input
                type="file"
                id="file-upload"
                className="hidden"
                onChange={handleFileUpload}
                accept=".pdf,.doc,.docx,.ppt,.pptx,.jpg,.jpeg,.png"
                disabled={uploading}
              />
              <label
                htmlFor="file-upload"
                className={`cursor-pointer ${uploading ? 'opacity-50' : ''}`}
              >
                <div className="text-4xl mb-3">📄</div>
                <p className="text-lg font-medium text-gray-700 mb-2">
                  {uploading ? 'Uploading...' : 'Click to upload or drag & drop'}
                </p>
                <p className="text-sm text-gray-500">
                  Supported formats: PDF, Word (.doc/.docx), PowerPoint (.ppt/.pptx), Images (.jpg/.png)
                </p>
                <p className="text-xs text-gray-400 mt-1">
                  Maximum file size: 20MB
                </p>
              </label>
            </div>
          </div>
        )}

        {/* Documents List */}
        {selectedCourse && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">
              Uploaded Documents
            </h2>
            
            {loading ? (
              <div className="text-center py-8 text-gray-500">Loading...</div>
            ) : pyqDocuments.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                No documents uploaded yet. Upload your first PYQ document above!
              </div>
            ) : (
              <div className="space-y-4">
                {pyqDocuments.map((doc) => (
                  <div
                    key={doc.id}
                    className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <span className="text-2xl">
                            {doc.file_type === 'pdf' ? '📄' : 
                             doc.file_type.includes('doc') ? '📝' :
                             doc.file_type.includes('ppt') ? '📊' : '🖼️'}
                          </span>
                          <div>
                            <h3 className="font-medium text-gray-900">{doc.file_name}</h3>
                            <p className="text-sm text-gray-500">
                              Uploaded by {doc.uploader_name} on {formatDate(doc.uploaded_at)}
                            </p>
                          </div>
                        </div>
                        
                        <div className="flex items-center gap-4 text-sm text-gray-600 mb-2">
                          <span>📦 {formatFileSize(doc.file_size)}</span>
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(doc.processing_status)}`}>
                            {doc.processing_status.charAt(0).toUpperCase() + doc.processing_status.slice(1)}
                          </span>
                        </div>
                        
                        {doc.error_message && (
                          <p className="text-sm text-red-600 mt-2">
                            ⚠️ Error: {doc.error_message}
                          </p>
                        )}
                      </div>
                      
                      <div className="flex gap-2 ml-4">
                        <button
                          onClick={() => handleDownload(doc.id, doc.file_name)}
                          className="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
                        >
                          Download
                        </button>
                        <button
                          onClick={() => handleDelete(doc.id, doc.file_name)}
                          className="px-4 py-2 text-sm bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
