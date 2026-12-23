import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { ShieldAlert } from 'lucide-react';
import { Button, Card, Input, Label } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { User } from '@/types';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type LoginForm = z.infer<typeof loginSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const { setSession } = useAuthStore();
  const { pushToast } = useUiStore();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginForm) => {
    setError(null);
    try {
      const data = await api.post<{ access_token: string; refresh_token: string; user: User }>('/auth/login', values);
      setSession(data.access_token, data.refresh_token, data.user);
      pushToast({ title: `Welcome back, ${data.user.full_name}`, variant: 'success' });
      navigate(data.user.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to sign in.');
    }
  };

  return (
    <div className="ciq-grid-bg flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <Card className="w-full max-w-md p-7 shadow-xl shadow-indigo-900/5">
        <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Sign in to CareerIQ</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Access your resume analyses, semantic job matches, and interview history.
        </p>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <Label htmlFor="email">Email address</Label>
            <Input id="email" type="email" placeholder="you@example.com" {...register('email')} />
            {errors.email && <p className="mt-1 text-xs text-rose-500">{errors.email.message}</p>}
          </div>
          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <Label htmlFor="password" className="mb-0">Password</Label>
              <Link to="/forgot-password" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
                Forgot password?
              </Link>
            </div>
            <Input id="password" type="password" placeholder="••••••••" {...register('password')} />
            {errors.password && <p className="mt-1 text-xs text-rose-500">{errors.password.message}</p>}
          </div>
          <Button type="submit" className="w-full" loading={isSubmitting}>
            Sign in
          </Button>
        </form>

        <div className="mt-5 rounded-xl border border-slate-200/70 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-900/60">
          <p className="text-[11px] font-semibold text-slate-600 dark:text-slate-300">Quick-fill local demo credentials</p>
          <div className="mt-2 flex gap-2">
            <Button
              type="button"
              size="sm"
              variant="outline"
              className="flex-1 text-xs"
              onClick={() => {
                setValue('email', 'alex.morgan@careeriq.dev');
                setValue('password', 'CareerDemo!2026');
              }}
            >
              Demo Student
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              className="flex-1 text-xs"
              onClick={() => {
                setValue('email', 'admin@careeriq.dev');
                setValue('password', 'AdminDemo!2026');
              }}
            >
              Demo Admin
            </Button>
          </div>
        </div>

        <p className="mt-5 text-center text-xs text-slate-500 dark:text-slate-400">
          New to CareerIQ?{' '}
          <Link to="/register" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
            Create an account
          </Link>
        </p>
      </Card>
    </div>
  );
}
