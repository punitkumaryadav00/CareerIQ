import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Bookmark, Building2, MapPin, ShieldCheck, ExternalLink, CheckCircle2, AlertCircle } from 'lucide-react';
import { Badge, Button, Card, ProgressBar } from '@/components/ui/Primitives';
import { api } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { JobItem } from '@/types';
import { formatSalary, scoreTone } from '@/utils/cn';

export function JobDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();

  const { data: job, isLoading } = useQuery({
    queryKey: ['job-detail', id],
    queryFn: () => api.get<JobItem>(`/jobs/${id}`),
    enabled: Boolean(id),
  });

  const saveMutation = useMutation({
    mutationFn: () => api.post<{ is_saved: boolean }>(`/jobs/${id}/save`),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['job-detail', id] });
      pushToast({ title: res.is_saved ? 'Job saved' : 'Removed from saved', variant: 'info' });
    },
  });

  const trackMutation = useMutation({
    mutationFn: () =>
      api.post('/applications', {
        job_id: job?.id,
        job_title: job?.title,
        company_name: job?.company_name,
        location: job?.location,
        status: 'Applied',
        job_url: job?.apply_url || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      pushToast({ title: 'Tracked as Applied in Application Tracker!', variant: 'success' });
    },
  });

  if (isLoading) return <Card className="h-64 animate-pulse" />;
  if (!job) return <Card><p className="text-sm text-slate-500">Job not found.</p></Card>;

  const tone = scoreTone(job.match?.match_score ?? 0);

  return (
    <div className="space-y-6">
      <Link to="/jobs" className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-indigo-500">
        <ArrowLeft className="h-3.5 w-3.5" /> Back to jobs
      </Link>

      <Card>
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
          <div>
            <div className="mb-2 flex flex-wrap gap-1.5">
              {job.is_sample && <Badge variant="amber">Sample Demonstration Listing</Badge>}
              <Badge variant="indigo">{job.category}</Badge>
              <Badge variant="outline" className="capitalize">{job.work_mode}</Badge>
              <Badge variant="outline" className="capitalize">{job.job_type}</Badge>
            </div>
            <h1 className="font-display text-2xl font-bold text-slate-900 sm:text-3xl dark:text-white">{job.title}</h1>
            <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600 dark:text-slate-300">
              <span className="inline-flex items-center gap-1.5"><Building2 className="h-4 w-4" /> {job.company_name}</span>
              <span className="inline-flex items-center gap-1.5"><MapPin className="h-4 w-4" /> {job.location}</span>
              <span>{formatSalary(job.salary_min, job.salary_max, job.currency)}</span>
              <span>{job.min_experience_years}+ yrs exp</span>
            </div>
          </div>

          {job.match && (
            <div className={`shrink-0 rounded-2xl border px-5 py-3 text-center ${tone.bg}`}>
              <p className="font-display text-3xl font-extrabold">{job.match.match_score}%</p>
              <p className="text-xs font-semibold">Semantic Match</p>
              <p className="text-[10px] opacity-80">Cosine: {job.match.cosine_similarity}</p>
            </div>
          )}
        </div>

        <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
          {job.apply_url ? (
            <a href={job.apply_url} target="_blank" rel="noreferrer">
              <Button size="sm">Apply Externally <ExternalLink className="h-3.5 w-3.5" /></Button>
            </a>
          ) : (
            <Button size="sm" disabled title="Sample demo jobs do not link to live external postings">
              Sample Demo (No Live Link)
            </Button>
          )}
          {user && (
            <>
              <Button size="sm" variant="secondary" onClick={() => trackMutation.mutate()}>
                Add to Tracker
              </Button>
              <Button size="sm" variant="outline" onClick={() => saveMutation.mutate()}>
                <Bookmark className={`h-4 w-4 ${job.is_saved ? 'fill-current text-indigo-500' : ''}`} />
                {job.is_saved ? 'Saved' : 'Save Job'}
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => navigate(`/ats?role=${encodeURIComponent(job.title)}&jd=${encodeURIComponent(job.description)}`)}
              >
                <ShieldCheck className="h-4 w-4" /> Check ATS Fit
              </Button>
            </>
          )}
        </div>
      </Card>

      {job.match && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Match Breakdown</h2>
            <div className="space-y-3 text-xs">
              {Object.entries(job.match.sub_scores).map(([k, val]) => (
                <div key={k}>
                  <div className="mb-1 flex justify-between capitalize">
                    <span className="font-medium text-slate-700 dark:text-slate-300">{k}</span>
                    <span className="font-bold text-indigo-500">{val}%</span>
                  </div>
                  <ProgressBar value={val} />
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Why This Job Matches &amp; Gaps</h2>
            <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
              {job.match.reasons.map((r) => (
                <li key={r} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  <span>{r}</span>
                </li>
              ))}
              {job.match.missing_qualifications.map((g) => (
                <li key={g} className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
                  <span>{g}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      )}

      <Card>
        <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Role Description</h2>
        <p className="whitespace-pre-line text-sm leading-relaxed text-slate-600 dark:text-slate-300">{job.description}</p>
        <div className="mt-5 grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2 dark:border-slate-800">
          <div>
            <p className="mb-2 text-xs font-semibold text-slate-700 dark:text-slate-200">Required Skills</p>
            <div className="flex flex-wrap gap-1.5">
              {job.required_skills.map((s) => (
                <Badge key={s} variant={job.match?.matched_skills?.includes(s) ? 'emerald' : 'indigo'}>{s}</Badge>
              ))}
            </div>
          </div>
          <div>
            <p className="mb-2 text-xs font-semibold text-slate-700 dark:text-slate-200">Preferred Skills</p>
            <div className="flex flex-wrap gap-1.5">
              {job.preferred_skills.length ? job.preferred_skills.map((s) => <Badge key={s} variant="outline">{s}</Badge>) : <span className="text-xs text-slate-400">None listed</span>}
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
