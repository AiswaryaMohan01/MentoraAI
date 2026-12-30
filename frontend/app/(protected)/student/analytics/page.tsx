'use client'
import { useState, useEffect } from 'react'
import { useEffect as useLayoutEffect } from 'react'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { studentApi } from '@/services/studentApi'
import { TrendingUp, Award, ClipboardList, BookOpen, BarChart2 } from 'lucide-react'
import { Line, Bar, Doughnut } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale, LinearScale, PointElement, LineElement,
  BarElement, ArcElement, Tooltip, Legend, Filler
} from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Tooltip, Legend, Filler)

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    studentApi.getAnalytics()
      .then(res => setAnalytics(res.data))
      .catch(() => toast.error('Failed to load analytics'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  if (!analytics) return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="text-center py-16 text-gray-600">
        <BarChart2 className="w-12 h-12 mx-auto mb-3 opacity-30" />
        <p>No analytics data available. Take some exams first!</p>
      </div>
    </div>
  )

  const chartOptions = {
    responsive: true,
    plugins: { legend: { labels: { color: '#4b5563' } } },
    scales: {
      x: { ticks: { color: '#6b7280' }, grid: { color: '#e5e7eb' } },
      y: { ticks: { color: '#6b7280' }, grid: { color: '#e5e7eb' }, min: 0, max: 100 },
    }
  }

  const lineData = {
    labels: analytics.scores_over_time?.map((s: any) => s.exam_title || 'Exam') || [],
    datasets: [{
      label: 'Score %',
      data: analytics.scores_over_time?.map((s: any) => s.score_pct) || [],
      borderColor: '#3b82f6',
      backgroundColor: 'rgba(59,130,246,0.1)',
      fill: true,
      tension: 0.4,
    }]
  }

  const barData = {
    labels: analytics.per_course_avg?.map((c: any) => c.course_name) || [],
    datasets: [{
      label: 'Avg Score %',
      data: analytics.per_course_avg?.map((c: any) => c.avg_score) || [],
      backgroundColor: '#3b82f6',
      borderRadius: 6,
    }]
  }

  const doughnutData = {
    labels: ['Passed (≥50%)', 'Failed (<50%)'],
    datasets: [{
      data: [analytics.pass_count || 0, analytics.fail_count || 0],
      backgroundColor: ['#22c55e', '#ef4444'],
      borderColor: ['#166534', '#991b1b'],
      borderWidth: 1,
    }]
  }

  const stats = [
    { label: 'Exams Taken', value: analytics.exams_taken || 0, icon: ClipboardList, color: 'text-blue-600', bg: 'bg-blue-50', border: 'border-blue-200' },
    { label: 'Avg Score', value: `${analytics.average_score || 0}%`, icon: TrendingUp, color: 'text-green-600', bg: 'bg-green-50', border: 'border-green-200' },
    { label: 'Best Rank', value: analytics.best_rank ? `#${analytics.best_rank}` : 'N/A', icon: Award, color: 'text-yellow-600', bg: 'bg-yellow-50', border: 'border-yellow-200' },
    { label: 'Courses', value: analytics.courses_enrolled || 0, icon: BookOpen, color: 'text-purple-600', bg: 'bg-purple-50', border: 'border-purple-200' },
  ]

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">My Analytics</h1>
          <p className="text-gray-600 mt-1">Track your learning progress</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {stats.map(({ label, value, icon: Icon, color, bg, border }) => (
            <div key={label} className={`bg-white border ${border} rounded-xl p-5`}>
              <div className="flex items-center justify-between mb-3">
                <span className="text-gray-600 text-sm">{label}</span>
                <div className={`w-9 h-9 ${bg} rounded-lg flex items-center justify-center`}>
                  <Icon className={`w-4 h-4 ${color}`} />
                </div>
              </div>
              <p className="text-3xl font-bold text-gray-900">{value}</p>
            </div>
          ))}
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {analytics.scores_over_time?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-xl p-5">
              <h2 className="text-gray-900 font-semibold mb-4">Score Progress Over Time</h2>
              <Line data={lineData} options={chartOptions} />
            </div>
          )}
          {analytics.per_course_avg?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-xl p-5">
              <h2 className="text-gray-900 font-semibold mb-4">Average Score Per Course</h2>
              <Bar data={barData} options={chartOptions} />
            </div>
          )}
        </div>

        {(analytics.pass_count !== undefined || analytics.fail_count !== undefined) && (
          <div className="bg-white border border-gray-200 rounded-xl p-5 max-w-sm">
            <h2 className="text-gray-900 font-semibold mb-4">Pass / Fail Ratio</h2>
            <Doughnut data={doughnutData} options={{ responsive: true, plugins: { legend: { labels: { color: '#4b5563' } } } }} />
          </div>
        )}
      </div>
    </div>
  )
}
