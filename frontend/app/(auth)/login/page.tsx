'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'
import { api } from '@/services/api'
import { setToken, setUser } from '@/utils/auth'
import { BookOpen, GraduationCap } from 'lucide-react'

export default function LoginPage() {
  const router = useRouter()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [loading, setLoading] = useState(false)
  const [form, setForm] = useState({
  name: '', email: '', password: '', role: 'student' as 'student',
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      if (mode === 'register') {
        await api.post('/auth/register', form)
        toast.success('Account created! Please log in.')
        setMode('login')
      } else {
        const res = await api.post('/auth/login', {
          email: form.email, password: form.password,
        })
        setToken(res.data.access_token)
        setUser(res.data.user)
        toast.success(`Welcome back, ${res.data.user.name}!`)
        if (res.data.user.role === 'teacher') {
          router.push('/teacher')
        } else {
          router.push('/student')
        }
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-white flex">
      {/* Left branding panel */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-center px-16 py-12 bg-section">
        <div className="max-w-lg">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-10 h-10 bg-primary rounded-md flex items-center justify-center">
              <GraduationCap className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-2xl font-semibold text-gray-900">Mentora AI</h1>
          </div>
          <h2 className="text-3xl font-semibold text-gray-900 mb-4 leading-relaxed">
            AI-Powered Learning Platform
          </h2>
          <p className="text-gray-600 text-base mb-10 leading-relaxed">
            Upload course materials, get instant answers from AI tutors, take exams, and track your academic progress.
          </p>
          <div className="space-y-4">
            {[
              { icon: BookOpen, title: 'Intelligent Study Materials', desc: 'AI-indexed documents with instant search and Q&A' },
              { icon: GraduationCap, title: 'AI Tutoring System', desc: 'Get accurate answers with source citations' },
              { icon: BookOpen, title: 'Automated Assessments', desc: 'AI-generated exams from your course content' },
            ].map(({ icon: Icon, title, desc }) => (
              <div key={title} className="flex items-start gap-3 p-4 bg-white rounded-md border border-gray-200">
                <div className="w-8 h-8 bg-gray-50 rounded flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Icon className="w-4 h-4 text-primary" />
                </div>
                <div>
                  <p className="text-gray-900 font-medium text-sm">{title}</p>
                  <p className="text-gray-600 text-sm mt-0.5 leading-relaxed">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right login form */}
      <div className="w-full lg:w-1/2 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          {/* Mobile logo */}
          <div className="lg:hidden flex items-center justify-center gap-2 mb-8">
            <div className="w-10 h-10 bg-primary rounded-md flex items-center justify-center">
              <GraduationCap className="w-6 h-6 text-white" />
            </div>
            <span className="text-2xl font-semibold text-gray-900">Mentora AI</span>
          </div>

          <div className="bg-white border border-gray-200 rounded-md p-8">
            <h2 className="text-2xl font-semibold text-gray-900 mb-2">
              {mode === 'login' ? 'Sign In' : 'Create Account'}
            </h2>
            <p className="text-gray-600 text-sm mb-6">
              {mode === 'login' ? 'Enter your credentials to continue' : 'Register to get started'}
            </p>

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <div>
                  <label className="block text-sm font-medium text-gray-900 mb-1.5">Full Name</label>
                  <input
                    type="text"
                    required
                    value={form.name}
                    onChange={e => setForm(p => ({ ...p, name: e.target.value }))}
                    className="w-full bg-white border border-gray-300 rounded-md px-4 py-2.5 text-gray-900 placeholder-gray-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
                    placeholder="John Doe"
                  />
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-900 mb-1.5">Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={e => setForm(p => ({ ...p, email: e.target.value }))}
                  className="w-full bg-white border border-gray-300 rounded-md px-4 py-2.5 text-gray-900 placeholder-gray-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
                  placeholder="you@example.com"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-900 mb-1.5">Password</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={form.password}
                  onChange={e => setForm(p => ({ ...p, password: e.target.value }))}
                  className="w-full bg-white border border-gray-300 rounded-md px-4 py-2.5 text-gray-900 placeholder-gray-400 focus:outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
                  placeholder="Minimum 6 characters"
                />
              </div>

              {/* {mode === 'register' && (
                <div>
                  <label className="block text-sm font-medium text-gray-900 mb-1.5">Account Type</label>
                  <div className="grid grid-cols-2 gap-3">
                    {(['student'] as const).map(r => (
                      <button
                        key={r}
                        type="button"
                        onClick={() => setForm(p => ({ ...p, role: r }))}
                        className={`py-2.5 rounded-md border text-sm font-medium transition ${
                          form.role === r
                            ? 'bg-primary text-white border-primary'
                            : 'bg-white text-gray-700 border-gray-300 hover:border-gray-400'
                        }`}
                      >
                        {r.charAt(0).toUpperCase() + r.slice(1)}
                      </button>
                    ))}
                  </div>
                </div>
              )} */}

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-primary text-white rounded-md py-2.5 font-medium hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
              >
                {loading ? 'Processing...' : mode === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            </form>

            <div className="mt-6 text-center">
              <button
                type="button"
                onClick={() => setMode(m => m === 'login' ? 'register' : 'login')}
                className="text-sm text-primary hover:underline"
              >
                {mode === 'login' ? "Don't have an account? Register" : 'Already have an account? Sign in'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
