'use client'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { getToken, getUserRole } from '@/utils/auth'

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()

  useEffect(() => {
    const token = getToken()
    const role = getUserRole()
    if (!token) {
      router.replace('/login')
    } else if (role === 'teacher') {
      router.replace('/teacher')
    }
  }, [router])

  return <>{children}</>
}
