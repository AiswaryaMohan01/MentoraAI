'use client'
import { useRouter, usePathname } from 'next/navigation'
import Link from 'next/link'
import { GraduationCap, LogOut, User, BookOpen, MessageSquare, ClipboardList, BarChart2, Target, Clock } from 'lucide-react'
import { clearAuth, getUser } from '@/utils/auth'
import toast from 'react-hot-toast'
import { useState, useEffect } from 'react'

interface NavbarProps {
  role?: 'teacher' | 'student'
}

const studentLinks = [
  { href: '/student', label: 'Dashboard', icon: BarChart2 },
  { href: '/student/courses', label: 'Courses', icon: BookOpen },
  { href: '/student/chat', label: 'AI Chat', icon: MessageSquare },
  { href: '/student/chat-history', label: 'Chat History', icon: Clock },
  { href: '/student/exams', label: 'Exams', icon: ClipboardList },
  { href: '/student/pyq', label: 'PYQ', icon: Target },
  { href: '/student/results', label: 'Results', icon: BarChart2 },
  { href: '/student/analytics', label: 'Analytics', icon: BarChart2 },
]

export default function Navbar({ role }: NavbarProps) {
  const router = useRouter()
  const pathname = usePathname()
  const [mounted, setMounted] = useState(false)
  const user = getUser()

  useEffect(() => {
    setMounted(true)
  }, [])

  const handleLogout = () => {
    clearAuth()
    toast.success('Logged out successfully')
    router.push('/login')
  }

  return (
    <header className="sticky top-0 z-50 bg-white border-b border-gray-200">
      <div className="max-w-screen-2xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-2.5 hover:opacity-80 transition flex-shrink-0">
            <div className="w-9 h-9 bg-primary rounded-md flex items-center justify-center">
              <GraduationCap className="w-5 h-5 text-white" />
            </div>
            <span className="text-lg font-semibold text-gray-900 hidden sm:block">Mentora AI</span>
          </Link>

          {/* Student nav */}
          {role === 'student' && (
            <nav className="hidden md:flex items-center gap-1">
              {studentLinks.map(({ href, label, icon: Icon }) => {
                const active = pathname === href || (href !== '/student' && pathname?.startsWith(href))
                return (
                  <Link key={href} href={href}
                    className={`flex items-center gap-1.5 px-3 py-2 rounded-md text-sm transition ${
                      active
                        ? 'bg-primary/10 text-primary font-medium'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {label}
                  </Link>
                )
              })}
            </nav>
          )}
        </div>

        {/* Right side */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-2 bg-gray-50 rounded-md border border-gray-200">
            <User className="w-4 h-4 text-gray-600" />
            <span className="text-sm text-gray-900 hidden sm:block font-medium">
              {mounted ? (user?.name || 'User') : 'User'}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
              role === 'teacher'
                ? 'bg-purple-100 text-purple-700'
                : 'bg-blue-100 text-blue-700'
            }`}>
              {mounted ? (role || user?.role) : (role || 'user')}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-1.5 px-3 py-2 text-gray-600 hover:text-red-600 hover:bg-red-50 rounded-md transition text-sm"
          >
            <LogOut className="w-4 h-4" />
            <span className="hidden sm:block">Logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}

