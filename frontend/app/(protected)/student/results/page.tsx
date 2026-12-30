'use client'
import { useState, useEffect } from 'react'
import toast from 'react-hot-toast'
import Navbar from '@/components/Navbar'
import { studentApi } from '@/services/studentApi'
import { Trophy, Medal, Award, TrendingUp, BarChart2 } from 'lucide-react'

interface Result { id: number; exam_id: number; score: number; total_marks: number; rank: number | null; submitted_at: string }
interface LeaderboardEntry { rank: number; student_name: string; score: number; total_marks: number; is_me: boolean }

export default function ResultsPage() {
  const [results, setResults] = useState<Result[]>([])
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([])
  const [selectedExamId, setSelectedExamId] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    studentApi.getMyResults().then(res => {
      setResults(res.data)
      if (res.data.length > 0) setSelectedExamId(res.data[0].exam_id)
    }).catch(() => toast.error('Failed to load results'))
    .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (selectedExamId) {
      studentApi.getLeaderboard(selectedExamId).then(res => setLeaderboard(res.data))
        .catch(() => {})
    }
  }, [selectedExamId])

  const getRankIcon = (rank: number) => {
    if (rank === 1) return <Trophy className="w-4 h-4 text-yellow-500" />
    if (rank === 2) return <Medal className="w-4 h-4 text-gray-400" />
    if (rank === 3) return <Award className="w-4 h-4 text-amber-600" />
    return <span className="text-gray-500 text-sm font-bold">#{rank}</span>
  }

  if (loading) return (
    <div className="min-h-screen bg-section flex items-center justify-center">
      <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div className="min-h-screen bg-section">
      <Navbar role="student" />
      <div className="max-w-5xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">My Results</h1>
          <p className="text-gray-600 mt-1">{results.length} exams taken</p>
        </div>

        {results.length === 0 ? (
          <div className="text-center py-16">
            <BarChart2 className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-600">No exam results yet</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Results list */}
            <div>
              <h2 className="text-gray-900 font-semibold mb-3">All Results</h2>
              <div className="space-y-3">
                {results.map(r => {
                  const pct = Math.round((r.score / r.total_marks) * 100)
                  const isSelected = selectedExamId === r.exam_id
                  return (
                    <button key={r.id} onClick={() => setSelectedExamId(r.exam_id)}
                      className={`w-full text-left p-4 bg-white border rounded-xl transition ${isSelected ? 'border-primary' : 'border-gray-200 hover:border-gray-300'}`}
                    >
                      <div className="flex items-center justify-between mb-3">
                        <div>
                          <p className="text-gray-900 font-medium text-sm">Exam #{r.exam_id}</p>
                          <p className="text-gray-500 text-xs">{new Date(r.submitted_at).toLocaleDateString()}</p>
                        </div>
                        {r.rank && (
                          <div className="flex items-center gap-1">
                            {getRankIcon(r.rank)}
                          </div>
                        )}
                      </div>
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-gray-600 text-xs">{r.score}/{r.total_marks} marks</span>
                        <span className={`text-sm font-bold ${pct >= 80 ? 'text-green-600' : pct >= 50 ? 'text-yellow-600' : 'text-red-600'}`}>{pct}%</span>
                      </div>
                      <div className="h-1.5 bg-gray-200 rounded-full overflow-hidden">
                        <div className={`h-full rounded-full transition-all ${pct >= 80 ? 'bg-green-500' : pct >= 50 ? 'bg-yellow-500' : 'bg-red-500'}`}
                          style={{ width: `${pct}%` }} />
                      </div>
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Leaderboard */}
            <div>
              <h2 className="text-gray-900 font-semibold mb-3">Leaderboard</h2>
              {leaderboard.length === 0 ? (
                <div className="text-center py-8 text-gray-500 text-sm">Select an exam to view leaderboard</div>
              ) : (
                <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
                  <div className="grid grid-cols-3 text-xs text-gray-600 px-4 py-3 border-b border-gray-200">
                    <span>Rank</span><span>Student</span><span className="text-right">Score</span>
                  </div>
                  {leaderboard.slice(0, 10).map((entry, i) => (
                    <div key={i} className={`grid grid-cols-3 px-4 py-3 border-b border-gray-100 last:border-0 ${entry.is_me ? 'bg-primary/5' : ''}`}>
                      <div className="flex items-center gap-1.5">
                        {getRankIcon(entry.rank)}
                      </div>
                      <span className={`text-sm ${entry.is_me ? 'text-primary font-semibold' : 'text-gray-700'}`}>
                        {entry.student_name} {entry.is_me && '(You)'}
                      </span>
                      <span className="text-right text-sm text-gray-900">{entry.score}/{entry.total_marks}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
