'use client'
import { useEffect, useState } from 'react'
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, LineElement,
  PointElement, Title, Tooltip, Legend, ArcElement, RadialLinearScale,
} from 'chart.js'
import { Bar, Doughnut, Line } from 'react-chartjs-2'
import { analyticsApi } from '@/services/api'
import { Users, TrendingUp, Award, CheckCircle } from 'lucide-react'

ChartJS.register(
  CategoryScale, LinearScale, BarElement, LineElement, PointElement,
  Title, Tooltip, Legend, ArcElement, RadialLinearScale
)

const chartDefaults = {
  plugins: { legend: { labels: { color: '#94a3b8', font: { size: 12 } } } },
  scales: {
    x: { ticks: { color: '#64748b' }, grid: { color: '#1e293b' } },
    y: { ticks: { color: '#64748b' }, grid: { color: '#1e293b' } },
  },
}

interface Props {
  analytics: any
  courseId: number
}

export default function AnalyticsChart({ analytics, courseId }: Props) {
  const [students, setStudents] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      try {
        const res = await analyticsApi.students(courseId)
        setStudents(res.data)
      } catch {}
      finally { setLoading(false) }
    }
    load()
  }, [courseId])

  const scoreDistribution = {
    labels: ['0-20%', '21-40%', '41-60%', '61-80%', '81-100%'],
    datasets: [{
      label: 'Students',
      data: [0, 0, 0, 0, 0].map((_, i) => {
        const low = i * 20, high = low + 20
        return students.filter(s => s.average_score >= low && s.average_score < high).length
      }),
      backgroundColor: ['#ef444430', '#f9731630', '#eab30830', '#22c55e30', '#6366f130'],
      borderColor: ['#ef4444', '#f97316', '#eab308', '#22c55e', '#6366f1'],
      borderWidth: 1.5,
      borderRadius: 6,
    }],
  }

  const studentScores = {
    labels: students.slice(0, 10).map(s => s.student_name.split(' ')[0]),
    datasets: [{
      label: 'Avg Score %',
      data: students.slice(0, 10).map(s => s.average_score),
      borderColor: '#6366f1',
      backgroundColor: '#6366f115',
      fill: true,
      tension: 0.4,
      pointBackgroundColor: '#6366f1',
      pointRadius: 5,
    }],
  }

  const passRateData = {
    labels: ['Passed (≥50%)', 'Failed (<50%)'],
    datasets: [{
      data: [
        analytics.exam_pass_rate ?? 50,
        100 - (analytics.exam_pass_rate ?? 50),
      ],
      backgroundColor: ['#22c55e30', '#ef444430'],
      borderColor: ['#22c55e', '#ef4444'],
      borderWidth: 1.5,
    }],
  }

  const kpis = [
    { label: 'Total Students', value: analytics.total_students, icon: Users, color: 'text-blue-400', bg: 'bg-blue-500/10' },
    { label: 'Avg Score', value: analytics.average_score ? `${analytics.average_score}%` : 'N/A', icon: TrendingUp, color: 'text-indigo-400', bg: 'bg-indigo-500/10' },
    { label: 'Pass Rate', value: analytics.exam_pass_rate ? `${analytics.exam_pass_rate}%` : 'N/A', icon: CheckCircle, color: 'text-green-400', bg: 'bg-green-500/10' },
    { label: 'Top Scorer', value: analytics.top_scorer || 'N/A', icon: Award, color: 'text-yellow-400', bg: 'bg-yellow-500/10' },
  ]

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} className="bg-slate-800 border border-slate-700 rounded-xl p-4">
            <div className="flex items-center justify-between mb-3">
              <span className="text-slate-400 text-sm">{label}</span>
              <div className={`w-8 h-8 ${bg} rounded-lg flex items-center justify-center`}>
                <Icon className={`w-4 h-4 ${color}`} />
              </div>
            </div>
            <p className="text-xl font-bold text-white truncate">{value}</p>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Score Distribution Bar */}
        <div className="lg:col-span-2 bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h3 className="font-semibold text-white mb-4">Score Distribution</h3>
          <Bar
            data={scoreDistribution}
            options={{ ...chartDefaults, responsive: true, plugins: { ...chartDefaults.plugins, legend: { display: false } } }}
            height={200}
          />
        </div>

        {/* Pass Rate Doughnut */}
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h3 className="font-semibold text-white mb-4">Pass Rate</h3>
          <Doughnut
            data={passRateData}
            options={{
              responsive: true,
              plugins: {
                legend: { labels: { color: '#94a3b8' }, position: 'bottom' },
                tooltip: { callbacks: { label: (c) => ` ${c.parsed.toFixed(1)}%` } },
              },
              cutout: '70%',
            }}
          />
        </div>
      </div>

      {/* Student Performance Line */}
      {students.length > 0 && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-5">
          <h3 className="font-semibold text-white mb-4">Top Student Scores</h3>
          <Line
            data={studentScores}
            options={{ ...chartDefaults, responsive: true, plugins: { ...chartDefaults.plugins } }}
            height={100}
          />
        </div>
      )}

      {/* Student Table */}
      {!loading && students.length > 0 && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-700">
            <h3 className="font-semibold text-white">Student Leaderboard</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-400 text-left border-b border-slate-700">
                  <th className="px-5 py-3 font-medium">Rank</th>
                  <th className="px-5 py-3 font-medium">Student</th>
                  <th className="px-5 py-3 font-medium">Exams Taken</th>
                  <th className="px-5 py-3 font-medium">Avg Score</th>
                </tr>
              </thead>
              <tbody>
                {students.map((s, i) => (
                  <tr key={s.student_id} className="border-b border-slate-700/50 hover:bg-slate-700/30 transition">
                    <td className="px-5 py-3">
                      <span className={`font-bold ${i === 0 ? 'text-yellow-400' : i === 1 ? 'text-slate-300' : i === 2 ? 'text-orange-400' : 'text-slate-500'}`}>
                        #{i + 1}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-white font-medium">{s.student_name}</td>
                    <td className="px-5 py-3 text-slate-300">{s.exams_taken}</td>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-20 h-1.5 bg-slate-700 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${s.average_score >= 80 ? 'bg-green-500' : s.average_score >= 60 ? 'bg-yellow-500' : 'bg-red-500'}`}
                            style={{ width: `${s.average_score}%` }}
                          />
                        </div>
                        <span className={`font-medium ${s.average_score >= 80 ? 'text-green-400' : s.average_score >= 60 ? 'text-yellow-400' : 'text-red-400'}`}>
                          {s.average_score}%
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
