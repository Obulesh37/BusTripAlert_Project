import { useAuth } from '../context/AuthContext'

export default function StatusPage({ status }) {
  const { user } = useAuth()
  const pending = status === 'pending'
  return (
    <div className="container py-5">
      <div className={`alert ${pending ? 'alert-warning' : 'alert-danger'} mx-auto form-card`}>
        <h1 className="h4">{pending ? 'Operator Approval Pending' : 'Operator Registration Rejected'}</h1>
        <p>{pending ? 'Your account is waiting for administrator approval.' : 'This operator account was rejected.'}</p>
        {!pending && <p><strong>Reason:</strong> {user?.operator_profile?.rejection_reason || 'No reason provided.'}</p>}
      </div>
    </div>
  )
}
