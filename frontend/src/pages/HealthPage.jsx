import { useEffect, useState } from 'react'
import api from '../services/api'

export default function HealthPage() {
  const [state, setState] = useState({ loading: true, data: null, error: null })

  useEffect(() => {
    api.get('/health/')
      .then(({ data }) => setState({ loading: false, data, error: null }))
      .catch((error) => setState({ loading: false, data: null, error: error.message }))
  }, [])

  return (
    <div className="container py-5">
      <div className="card shadow-sm mx-auto" style={{ maxWidth: 560 }}>
        <div className="card-body p-4 text-center">
          <h1 className="h3 mb-3">Backend Health</h1>
          {state.loading && <div className="spinner-border text-primary" role="status" />}
          {state.data && <div className="alert alert-success mb-0">Backend connected</div>}
          {state.error && <div className="alert alert-danger mb-0">Backend unavailable: {state.error}</div>}
        </div>
      </div>
    </div>
  )
}
