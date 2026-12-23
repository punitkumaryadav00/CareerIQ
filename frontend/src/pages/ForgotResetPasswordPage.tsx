import { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2 } from 'lucide-react';
import { Button, Card, Input, Label } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';

export function ForgotResetPasswordPage() {
  const [step, setStep] = useState<'request' | 'reset' | 'done'>('request');
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [previewToken, setPreviewToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await api.post<{ reset_token_preview?: string }>('/auth/forgot-password', { email });
      if (data.reset_token_preview) {
        setPreviewToken(data.reset_token_preview);
        setToken(data.reset_token_preview);
      }
      setStep('reset');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Request failed.');
    } finally {
      setLoading(false);
    }
  };

  const submitReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post('/auth/reset-password', { token, new_password: newPassword });
      setStep('done');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not reset password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="ciq-grid-bg flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <Card className="w-full max-w-md p-7">
        {step === 'request' && (
          <form onSubmit={requestReset} className="space-y-4">
            <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Reset password</h1>
            <p className="text-sm text-slate-500">Enter your email to generate a secure password reset token.</p>
            {error && <p className="text-xs text-rose-500">{error}</p>}
            <div>
              <Label>Email address</Label>
              <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
            </div>
            <Button type="submit" className="w-full" loading={loading}>Send reset instructions</Button>
            <div className="text-center text-xs"><Link to="/login" className="text-indigo-500 hover:underline">Back to sign in</Link></div>
          </form>
        )}
        {step === 'reset' && (
          <form onSubmit={submitReset} className="space-y-4">
            <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Set new password</h1>
            {previewToken && (
              <div className="rounded-xl bg-amber-50 p-3 text-xs text-amber-800 dark:bg-amber-500/10 dark:text-amber-300">
                Dev preview token auto-filled (SMTP is disabled in local mode).
              </div>
            )}
            {error && <p className="text-xs text-rose-500">{error}</p>}
            <div>
              <Label>Reset token</Label>
              <Input required value={token} onChange={(e) => setToken(e.target.value)} />
            </div>
            <div>
              <Label>New password</Label>
              <Input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="Min 8 chars, letter + digit" />
            </div>
            <Button type="submit" className="w-full" loading={loading}>Update password</Button>
          </form>
        )}
        {step === 'done' && (
          <div className="space-y-4 text-center">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-500" />
            <h1 className="font-display text-xl font-bold text-slate-900 dark:text-white">Password updated</h1>
            <p className="text-sm text-slate-500">All prior refresh sessions were revoked. Sign in with your new password.</p>
            <Link to="/login"><Button className="w-full">Go to Sign in</Button></Link>
          </div>
        )}
      </Card>
    </div>
  );
}
