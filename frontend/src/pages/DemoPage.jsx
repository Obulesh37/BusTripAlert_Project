import { useEffect, useState } from 'react'
import api from '../services/api'

export default function DemoPage() {
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  useEffect(() => {
    api.get('/auth/demo/')
      .then(({ data }) => setMessage(data.status))
      .catch((requestError) => setError(requestError.response?.data?.detail || 'Demo access denied'))
  }, [])
  return (
    <div className="container py-5">
      {message && <div className="alert alert-success">{message}</div>}
      {error && <div className="alert alert-danger">{error}</div>}
    </div>
  )
}
