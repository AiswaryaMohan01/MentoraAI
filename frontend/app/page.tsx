'use client'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { getToken, getUserRole } from '@/utils/auth'

export default function HomePage() {
  const router = useRouter()

  useEffect(() => {
    const token = getToken()
    const role = getUserRole()
    if (!token) {
      router.replace('/login')
    } else if (role === 'teacher') {
      router.replace('/teacher')
    } else {
      router.replace('/student')
    }
  }, [router])

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-900">
      <div className="flex flex-col items-center gap-4">
        <div className="w-12 h-12 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-slate-400 text-sm">Loading Mentora AI...</p>
      </div>
    </div>
  )
}
