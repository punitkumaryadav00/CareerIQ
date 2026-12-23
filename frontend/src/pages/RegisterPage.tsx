import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Award, GraduationCap, ShieldAlert } from 'lucide-react';
import { Button, Card, Input, Label } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { User } from '@/types';
import { cn } from '@/utils/cn';

const registerSchema = z.object({
  full_name: z.string().min(2, 'Enter your full name'),
  email: z.string().email('Enter a valid email address'),
  password: z
    .string()
    .min(8, 'Minimum 8 characters')
    .regex(/[A-Za-z]/, 'Include at least one letter')
    .regex(/\d/, 'Include at least one number'),
  user_category: z.enum(['student', 'experienced']),
});

type RegisterForm = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const navigate = useNavigate();
  const { setSession } = useAuthStore();
  const { pushToast } = useUiStore();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { user_category: 'student' },
  });

  const selectedCategory = watch('user_category');

  const onSubmit = async (values: RegisterForm) => {
    setError(null);
    try {
      const data = await api.post<{ access_token: string; refresh_token: string; user: User }>('/auth/register', values);
      setSession(data.access_token, data.refresh_token, data.user);
      pushToast({ title: 'Account created!', description: 'Complete your profile to boost job matching.', variant: 'success' });
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to register account.');
    }
  };

  return (
    <div className="ciq-grid-bg flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <Card className="w-full max-w-md p-7 shadow-xl shadow-indigo-900/5">
        <h1 className="font-display text-2xl font-bold text-slate-900 dark:text-white">Create your CareerIQ account</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Your dashboard and resume scoring adapt automatically to your experience stage.
        </p>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <Label>Career Stage</Label>
            <div className="grid grid-cols-2 gap-2.5">
              {[
                { val: 'student' as const, label: 'Student / Fresher', icon: GraduationCap },
                { val: 'experienced' as const, label: 'Experienced Pro', icon: Award },
              ].map((opt) => {
                const Icon = opt.icon;
                const active = selectedCategory === opt.val;
                return (
                  <button
                    key={opt.val}
                    type="button"
                    onClick={() => setValue('user_category', opt.val)}
                    className={cn(
                      'flex cursor-pointer flex-col items-center gap-1.5 rounded-xl border p-3 text-xs font-semibold transition',
                      active
                        ? 'border-indigo-500 bg-indigo-50 text-indigo-700 dark:border-indigo-400 dark:bg-indigo-500/15 dark:text-indigo-300'
                        : 'border-slate-200 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800'
                    )}
                  >
                    <Icon className="h-5 w-5" />
                    <span>{opt.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <Label htmlFor="full_name">Full name</Label>
            <Input id="full_name" placeholder="Jordan Taylor" {...register('full_name')} />
            {errors.full_name && <p className="mt-1 text-xs text-rose-500">{errors.full_name.message}</p>}
          </div>
          <div>
            <Label htmlFor="email">Email address</Label>
            <Input id="email" type="email" placeholder="jordan@example.com" {...register('email')} />
            {errors.email && <p className="mt-1 text-xs text-rose-500">{errors.email.message}</p>}
          </div>
          <div>
            <Label htmlFor="password">Password</Label>
            <Input id="password" type="password" placeholder="Min 8 chars, letter + digit" {...register('password')} />
            {errors.password && <p className="mt-1 text-xs text-rose-500">{errors.password.message}</p>}
          </div>
          <Button type="submit" className="w-full" loading={isSubmitting}>
            Create account
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-slate-500 dark:text-slate-400">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
