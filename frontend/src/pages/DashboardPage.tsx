import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  FileSearch,
  ShieldCheck,
  Briefcase,
  Bookmark,
  Send,
  MessageSquareCode,
  Code2,
  Map,
  UserCheck,
  ArrowRight,
  Sparkles,
  GraduationCap,
  Award,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { Badge, Button, Card, PageHeader, ProgressBar } from '@/components/ui/Primitives';
import { api } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { formatDate } from '@/utils/cn';

interface OverviewResponse {
  user_category: 'student' | 'experienced';
  metrics: {
    resume_score: number | null;
    ats_score: number | null;
    recommended_jobs: number;
    saved_jobs: number;
    applied_jobs: number;
    total_applications: number;
    interview_sessions: number;
    average_interview_score: number;
    skills_acquired: number;
    roadmap_completion: number;
    profile_completion: number;
  };
  next_steps: { title: string; action: string; detail: string }[];
  recent_activity: { type: string; title: string; timestamp: string }[];
}

interface AnalyticsResponse {
  weekly_activity: { date: string; label: string; actions: number }[];
  resume_trend: { label: string; score: number; date: string }[];
  application_funnel: { status: string; count: number }[];
  match_scores: { title: string; match_score: number; semantic: number; skills: number }[];
  roadmap_breakdown: { week: string; completed: number; remaining: number }[];
}

export function DashboardPage() {
  const { user } = useAuthStore();

  const { data: overview, isLoading } = useQuery({
    queryKey: ['dashboard-overview'],
    queryFn: () => api.get<OverviewResponse>('/dashboard/overview'),
  });

  const { data: analytics } = useQuery({
    queryKey: ['dashboard-analytics'],
    queryFn: () => api.get<AnalyticsResponse>('/dashboard/analytics'),
  });

  const m = overview?.metrics;
  const isStudent = (overview?.user_category || user?.user_category) === 'student';

  const kpis = [
    { label: 'Resume Score', value: m?.resume_score != null ? `${m.resume_score}/100` : '—', icon: FileSearch, to: '/resume', color: 'text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-500/15' },
    { label: 'ATS Score', value: m?.ats_score != null ? `${m.ats_score}%` : '—', icon: ShieldCheck, to: '/ats', color: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-500/15' },
    { label: 'Matched Jobs', value: String(m?.recommended_jobs ?? 0), icon: Briefcase, to: '/jobs', color: 'text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-500/15' },
    { label: 'Saved Jobs', value: String(m?.saved_jobs ?? 0), icon: Bookmark, to: '/jobs?tab=saved', color: 'text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-500/15' },
    { label: 'Applied Jobs', value: String(m?.applied_jobs ?? 0), icon: Send, to: '/applications', color: 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-500/15' },
    { label: 'Interview Avg', value: m?.interview_sessions ? `${m.average_interview_score}/100` : '—', icon: MessageSquareCode, to: '/interview', color: 'text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-500/15' },
    { label: 'Skills Tracked', value: String(m?.skills_acquired ?? 0), icon: Code2, to: '/skills', color: 'text-cyan-600 dark:text-cyan-400 bg-cyan-50 dark:bg-cyan-500/15' },
    { label: 'Roadmap Done', value: `${m?.roadmap_completion ?? 0}%`, icon: Map, to: '/roadmap', color: 'text-purple-600 dark:text-purple-400 bg-purple-50 dark:bg-purple-500/15' },
  ];

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name?.split(' ')[0] || 'there'}`}
        subtitle={
          isStudent
            ? 'Student / Fresher Workspace — prioritize strong projects, foundational skills, internships, and interview readiness.'
            : 'Experienced Professional Workspace — track ATS precision, role alignment, system-design interviews, and application conversion.'
        }
        badge={
          <Badge variant={isStudent ? 'indigo' : 'violet'}>
            {isStudent ? (
              <>
                <GraduationCap className="h-3.5 w-3.5" /> Student / Fresher
              </>
            ) : (
              <>
                <Award className="h-3.5 w-3.5" /> Experienced
              </>
            )}
          </Badge>
        }
        action={
          <Link to="/resume">
            <Button size="sm">
              <FileSearch className="h-4 w-4" /> Analyze Resume
            </Button>
          </Link>
        }
      />

      {/* Profile completion banner */}
      <Card className="mb-6 flex flex-col gap-4 bg-gradient-to-r from-indigo-600/10 via-blue-600/5 to-violet-600/10 sm:flex-row sm:items-center sm:justify-between dark:from-indigo-500/15 dark:via-blue-500/10 dark:to-violet-500/15">
        <div className="flex items-start gap-3.5">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <UserCheck className="h-5 w-5" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Profile Completion: {m?.profile_completion ?? 0}%
              </h2>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              All metrics on this dashboard are calculated live from your MongoDB records.
            </p>
            <ProgressBar value={m?.profile_completion ?? 0} className="mt-2 max-w-xs" />
          </div>
        </div>
        <Link to="/profile">
          <Button variant="outline" size="sm">
            Update Profile <ArrowRight className="h-3.5 w-3.5" />
          </Button>
        </Link>
      </Card>

      {/* KPI Grid */}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((item) => {
          const Icon = item.icon;
          return (
            <Link key={item.label} to={item.to}>
              <Card className="h-full transition hover:-translate-y-0.5 hover:border-indigo-300 dark:hover:border-indigo-500/40">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{item.label}</p>
                  <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${item.color}`}>
                    <Icon className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 font-display text-2xl font-bold text-slate-900 dark:text-white">
                  {isLoading ? '…' : item.value}
                </p>
              </Card>
            </Link>
          );
        })}
      </div>

      {/* Charts */}
      <div className="mb-6 grid gap-6 lg:grid-cols-2">
        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Weekly Platform Activity</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics?.weekly_activity || []}>
                <defs>
                  <linearGradient id="actGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <Tooltip />
                <Area type="monotone" dataKey="actions" stroke="#6366f1" strokeWidth={2.5} fill="url(#actGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Semantic Match Distribution</h3>
          {analytics?.match_scores?.length ? (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.match_scores.slice(0, 6)} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis type="category" dataKey="title" width={120} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip />
                  <Bar dataKey="match_score" name="Overall Match %" fill="#6366f1" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-60 flex-col items-center justify-center text-center text-sm text-slate-500">
              <Sparkles className="mb-2 h-7 w-7 text-indigo-400" />
              <p>Run job matching to populate your match distribution chart.</p>
              <Link to="/jobs" className="mt-3">
                <Button size="sm" variant="secondary">Explore Job Matches</Button>
              </Link>
            </div>
          )}
        </Card>
      </div>

      {/* Secondary Analytics Row */}
      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Resume Score Trend</h3>
          {analytics?.resume_trend?.length ? (
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.resume_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="score" stroke="#7c3aed" strokeWidth={2.5} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-16 text-center text-xs text-slate-500">Upload resumes to chart score progression.</p>
          )}
        </Card>

        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Application Pipeline</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(analytics?.application_funnel || []).map((f) => ({ ...f, short: f.status.replace('Interview Scheduled', 'Interview') }))}>
                <XAxis dataKey="short" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                <Tooltip />
                <Bar dataKey="count" fill="#10b981" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Roadmap Lesson Progress</h3>
          {analytics?.roadmap_breakdown?.length ? (
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.roadmap_breakdown}>
                  <XAxis dataKey="week" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip />
                  <Bar dataKey="completed" stackId="a" name="Completed" fill="#6366f1" />
                  <Bar dataKey="remaining" stackId="a" name="Remaining" fill="rgba(148,163,184,0.3)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="py-16 text-center text-xs text-slate-500">Generate a roadmap to visualize weekly milestones.</p>
          )}
        </Card>
      </div>

      {/* Recommendations & Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Recommended Next Steps</h3>
          {overview?.next_steps?.length ? (
            <div className="space-y-3">
              {overview.next_steps.map((step) => (
                <Link
                  key={step.title}
                  to={step.action}
                  className="flex items-center justify-between gap-3 rounded-xl border border-slate-200/70 p-3.5 transition hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-800 dark:hover:border-indigo-500/40 dark:hover:bg-indigo-500/5"
                >
                  <div>
                    <p className="text-sm font-semibold text-slate-900 dark:text-white">{step.title}</p>
                    <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{step.detail}</p>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-indigo-500" />
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-emerald-600 dark:text-emerald-400">
              Great momentum — all core onboarding workflows have live data! Keep iterating on applications and interviews.
            </p>
          )}
        </Card>

        <Card>
          <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Recent Activity</h3>
          {overview?.recent_activity?.length ? (
            <ul className="space-y-3">
              {overview.recent_activity.map((act, idx) => (
                <li key={`${act.title}-${idx}`} className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3 last:border-0 last:pb-0 dark:border-slate-800/80">
                  <div>
                    <Badge variant="outline" className="mb-1 text-[10px] uppercase">{act.type}</Badge>
                    <p className="text-sm text-slate-800 dark:text-slate-200">{act.title}</p>
                  </div>
                  <span className="shrink-0 text-xs text-slate-400">{formatDate(act.timestamp)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-6 text-center text-sm text-slate-500">
              No activity recorded yet. Upload a resume or save a job to start tracking progress.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
