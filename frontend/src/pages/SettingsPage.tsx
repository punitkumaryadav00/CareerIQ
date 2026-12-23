import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Moon, Sun, ShieldCheck, Flag, MailCheck, LogOut } from 'lucide-react';
import { Badge, Button, Card, Input, Label, PageHeader, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { User } from '@/types';

export function SettingsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, setUser, clearSession } = useAuthStore();
  const { theme, setTheme, pushToast } = useUiStore();
  const [reportText, setReportText] = useState('');
  const [verifyToken, setVerifyToken] = useState('');

  const consentMutation = useMutation({
    mutationFn: (enabled: boolean) => api.patch<User>('/profile', { external_ai_consent: enabled }),
    onSuccess: (updated) => {
      setUser(updated);
      pushToast({ title: updated.external_ai_consent ? 'External AI consent enabled' : 'Local-only AI mode enforced', variant: 'info' });
    },
  });

  const requestVerifyMutation = useMutation({
    mutationFn: () => api.post<{ verification_token_preview?: string; already_verified?: boolean }>('/auth/request-email-verification'),
    onSuccess: (res) => {
      if (res.verification_token_preview) {
        setVerifyToken(res.verification_token_preview);
        pushToast({ title: 'Verification token generated', description: 'Preview token auto-filled (local dev mode).', variant: 'info' });
      } else {
        pushToast({ title: 'Check your inbox', variant: 'info' });
      }
    },
  });

  const confirmVerifyMutation = useMutation({
    mutationFn: () => api.post('/auth/verify-email', { token: verifyToken }),
    onSuccess: () => {
      if (user) setUser({ ...user, email_verified: true });
      setVerifyToken('');
      pushToast({ title: 'Email verified successfully!', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Verification failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const logoutAllMutation = useMutation({
    mutationFn: () => api.post('/auth/logout', {}),
    onSuccess: () => {
      clearSession();
      queryClient.clear();
      pushToast({ title: 'Signed out of all devices', variant: 'info' });
      navigate('/login');
    },
  });

  const reportMutation = useMutation({
    mutationFn: () => api.post('/reports', { target_type: 'platform', reason: reportText }),
    onSuccess: () => {
      setReportText('');
      pushToast({ title: 'Report submitted to administrators', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Could not submit report', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader title="Settings & Privacy" subtitle="Manage appearance, email verification, AI data consent, sessions, and feedback reports." />

      <Card>
        <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Appearance</h2>
        <div className="flex gap-3">
          <Button variant={theme === 'light' ? 'primary' : 'outline'} size="sm" onClick={() => setTheme('light')}>
            <Sun className="h-4 w-4" /> Light Mode
          </Button>
          <Button variant={theme === 'dark' ? 'primary' : 'outline'} size="sm" onClick={() => setTheme('dark')}>
            <Moon className="h-4 w-4" /> Dark Mode
          </Button>
        </div>
      </Card>

      <Card>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <MailCheck className="h-4 w-4 text-indigo-500" /> Email Verification
            </h2>
            <p className="mt-1 text-xs text-slate-500">{user?.email}</p>
          </div>
          <Badge variant={user?.email_verified ? 'emerald' : 'amber'}>
            {user?.email_verified ? 'Verified' : 'Unverified'}
          </Badge>
        </div>
        {!user?.email_verified && (
          <div className="mt-4 space-y-3">
            <Button size="sm" variant="secondary" loading={requestVerifyMutation.isPending} onClick={() => requestVerifyMutation.mutate()}>
              Request Verification Token
            </Button>
            {verifyToken && (
              <div className="flex gap-2">
                <Input value={verifyToken} onChange={(e) => setVerifyToken(e.target.value)} placeholder="Paste verification token" />
                <Button size="sm" loading={confirmVerifyMutation.isPending} onClick={() => confirmVerifyMutation.mutate()}>
                  Confirm
                </Button>
              </div>
            )}
          </div>
        )}
      </Card>

      <Card>
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <ShieldCheck className="h-4 w-4 text-emerald-500" /> AI Data Privacy &amp; Consent
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
              CareerIQ never sends your resume text or interview answers to external LLM providers (Gemini / OpenAI) unless you explicitly opt in below AND the backend has a configured provider key.
            </p>
          </div>
          <Badge variant={user?.external_ai_consent ? 'amber' : 'emerald'}>
            {user?.external_ai_consent ? 'External Opt-In' : 'Local Only'}
          </Badge>
        </div>
        <div className="mt-4">
          <Button
            size="sm"
            variant={user?.external_ai_consent ? 'outline' : 'secondary'}
            loading={consentMutation.isPending}
            onClick={() => consentMutation.mutate(!user?.external_ai_consent)}
          >
            {user?.external_ai_consent ? 'Revoke External AI Consent' : 'Allow Optional External LLM Coaching'}
          </Button>
        </div>
      </Card>

      <Card>
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
          <Flag className="h-4 w-4 text-indigo-500" /> Submit Feedback or Report
        </h2>
        <Label>Issue or suggestion</Label>
        <Textarea rows={3} value={reportText} onChange={(e) => setReportText(e.target.value)} placeholder="Describe a bug, inaccurate listing, or improvement idea…" />
        <Button className="mt-3" size="sm" disabled={reportText.trim().length < 5} loading={reportMutation.isPending} onClick={() => reportMutation.mutate()}>
          Submit Report
        </Button>
      </Card>

      <Card className="flex flex-wrap items-center justify-between gap-3 border-rose-200/70 dark:border-rose-500/20">
        <div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">Active Sessions</h2>
          <p className="text-xs text-slate-500">Revoke all refresh tokens across every browser and device.</p>
        </div>
        <Button size="sm" variant="danger" loading={logoutAllMutation.isPending} onClick={() => logoutAllMutation.mutate()}>
          <LogOut className="h-4 w-4" /> Sign Out Everywhere
        </Button>
      </Card>
    </div>
  );
}
