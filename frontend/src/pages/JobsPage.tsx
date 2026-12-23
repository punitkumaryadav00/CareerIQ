import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Briefcase,
  Bookmark,
  MapPin,
  Sparkles,
  Search,
  SlidersHorizontal,
  Building2,
  Clock,
  DollarSign,
} from 'lucide-react';
import { Badge, Button, Card, EmptyState, Input, Label, PageHeader, Select } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { JobItem } from '@/types';
import { formatSalary, scoreTone } from '@/utils/cn';

export function JobsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { user } = useAuthStore();
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();

  const tab = (searchParams.get('tab') as 'recommended' | 'all' | 'saved') || (user ? 'recommended' : 'all');
  const [searchQ, setSearchQ] = useState('');
  const [location, setLocation] = useState('');
  const [workMode, setWorkMode] = useState('');
  const [technology, setTechnology] = useState('');
  const [company, setCompany] = useState('');
  const [minSalary, setMinSalary] = useState('');
  const [maxExp, setMaxExp] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  // Configurable semantic weights
  const [wSemantic, setWSemantic] = useState(35);
  const [wSkills, setWSkills] = useState(30);
  const [wExp, setWExp] = useState(15);

  const { data: recData, isLoading: recLoading, refetch: refetchRec } = useQuery({
    queryKey: ['jobs-recommended', workMode],
    queryFn: () =>
      api.get<{
        items: JobItem[];
        embedding_engine: { provider: string; model_name: string };
      }>(`/jobs/recommended${workMode ? `?work_mode=${workMode}` : ''}`),
    enabled: Boolean(user) && tab === 'recommended',
  });

  const allQueryString = new URLSearchParams({
    ...(searchQ ? { q: searchQ } : {}),
    ...(location ? { location } : {}),
    ...(workMode ? { work_mode: workMode } : {}),
    ...(technology ? { technology } : {}),
    ...(company ? { company } : {}),
    ...(minSalary ? { min_salary: minSalary } : {}),
    ...(maxExp ? { max_experience: maxExp } : {}),
  }).toString();

  const { data: allData, isLoading: allLoading } = useQuery({
    queryKey: ['jobs-all', allQueryString],
    queryFn: () => api.get<{ items: JobItem[]; pagination: { total: number } }>(`/jobs?${allQueryString}`),
    enabled: tab === 'all',
  });

  const { data: savedData, isLoading: savedLoading } = useQuery({
    queryKey: ['jobs-saved'],
    queryFn: () => api.get<JobItem[]>('/jobs/saved'),
    enabled: Boolean(user) && tab === 'saved',
  });

  const customMatchMutation = useMutation({
    mutationFn: () =>
      api.post<{ results: JobItem[] }>('/matching/analyze', {
        weights: {
          semantic: wSemantic / 100,
          skills: wSkills / 100,
          experience: wExp / 100,
          education: 0.1,
          preferences: 0.1,
        },
        top_k: 20,
      }),
    onSuccess: () => {
      refetchRec();
      pushToast({ title: 'Re-ranked jobs using custom weights', variant: 'success' });
    },
  });

  const saveMutation = useMutation({
    mutationFn: (jobId: string) => api.post<{ is_saved: boolean }>(`/jobs/${jobId}/save`),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['jobs-recommended'] });
      queryClient.invalidateQueries({ queryKey: ['jobs-all'] });
      queryClient.invalidateQueries({ queryKey: ['jobs-saved'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: res.is_saved ? 'Job saved' : 'Removed from saved', variant: 'info' });
    },
    onError: (err) => pushToast({ title: 'Action failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const trackMutation = useMutation({
    mutationFn: (job: JobItem) =>
      api.post('/applications', {
        job_id: job.id,
        job_title: job.title,
        company_name: job.company_name,
        location: job.location,
        status: 'Interested',
        job_url: job.apply_url || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: 'Added to Application Tracker', variant: 'success' });
    },
  });

  const rawItems =
    tab === 'recommended' ? recData?.items || [] : tab === 'saved' ? savedData || [] : allData?.items || [];
  const loading = tab === 'recommended' ? recLoading : tab === 'saved' ? savedLoading : allLoading;

  return (
    <div>
      <PageHeader
        title="AI Job Matches & Search"
        subtitle="Discover roles ranked with vector embeddings, cosine similarity, and explainable multi-factor matching. Sample listings are clearly flagged."
        badge={
          recData?.embedding_engine && tab === 'recommended' ? (
            <Badge variant="violet">
              <Sparkles className="h-3 w-3" /> {recData.embedding_engine.model_name}
            </Badge>
          ) : undefined
        }
        action={
          <Button variant="outline" size="sm" onClick={() => setShowFilters((s) => !s)}>
            <SlidersHorizontal className="h-4 w-4" /> Filters &amp; Weights
          </Button>
        }
      />

      {/* Tabs */}
      <div className="mb-5 flex flex-wrap gap-2">
        {[
          ...(user ? [{ id: 'recommended', label: 'AI Recommended' }] : []),
          { id: 'all', label: 'Browse All Jobs' },
          ...(user ? [{ id: 'saved', label: 'Saved Jobs' }] : []),
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setSearchParams({ tab: t.id })}
            className={`cursor-pointer rounded-xl px-4 py-2 text-sm font-medium transition ${
              tab === t.id
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-[#0c1222] dark:text-slate-300'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Filters / Weights */}
      {showFilters && (
        <Card className="mb-6">
          {tab === 'recommended' ? (
            <div className="grid gap-4 sm:grid-cols-4 sm:items-end">
              <div>
                <Label>Semantic Weight ({wSemantic}%)</Label>
                <input type="range" min={0} max={70} value={wSemantic} onChange={(e) => setWSemantic(Number(e.target.value))} className="w-full accent-indigo-600" />
              </div>
              <div>
                <Label>Skills Weight ({wSkills}%)</Label>
                <input type="range" min={0} max={70} value={wSkills} onChange={(e) => setWSkills(Number(e.target.value))} className="w-full accent-indigo-600" />
              </div>
              <div>
                <Label>Experience Weight ({wExp}%)</Label>
                <input type="range" min={0} max={50} value={wExp} onChange={(e) => setWExp(Number(e.target.value))} className="w-full accent-indigo-600" />
              </div>
              <Button size="sm" loading={customMatchMutation.isPending} onClick={() => customMatchMutation.mutate()}>
                Recalculate Match Scores
              </Button>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div><Label>Keyword / Role</Label><Input value={searchQ} onChange={(e) => setSearchQ(e.target.value)} placeholder="Python, Full Stack…" /></div>
              <div><Label>Location</Label><Input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Remote, New York…" /></div>
              <div>
                <Label>Work Mode</Label>
                <Select value={workMode} onChange={(e) => setWorkMode(e.target.value)}>
                  <option value="">All Modes</option>
                  <option value="remote">Remote</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="onsite">On-site</option>
                </Select>
              </div>
              <div><Label>Technology</Label><Input value={technology} onChange={(e) => setTechnology(e.target.value)} placeholder="React, FastAPI, AWS…" /></div>
              <div><Label>Company</Label><Input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Company name…" /></div>
              <div><Label>Min Salary (USD)</Label><Input type="number" value={minSalary} onChange={(e) => setMinSalary(e.target.value)} placeholder="60000" /></div>
              <div><Label>Max Min-Experience (yrs)</Label><Input type="number" value={maxExp} onChange={(e) => setMaxExp(e.target.value)} placeholder="2" /></div>
              <div className="flex items-end">
                <Button variant="outline" size="sm" className="w-full" onClick={() => { setSearchQ(''); setLocation(''); setWorkMode(''); setTechnology(''); setCompany(''); setMinSalary(''); setMaxExp(''); }}>
                  Reset Filters
                </Button>
              </div>
            </div>
          )}
        </Card>
      )}

      {/* Search bar quick access on All tab */}
      {tab === 'all' && !showFilters && (
        <div className="mb-5 flex gap-2.5">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
            <Input className="pl-10" value={searchQ} onChange={(e) => setSearchQ(e.target.value)} placeholder="Search roles, skills, companies…" />
          </div>
          <Select className="w-36" value={workMode} onChange={(e) => setWorkMode(e.target.value)}>
            <option value="">All Modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">On-site</option>
          </Select>
        </div>
      )}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => <Card key={i} className="h-44 animate-pulse bg-slate-100 dark:bg-slate-900" />)}
        </div>
      ) : !rawItems.length ? (
        <EmptyState
          icon={Briefcase}
          title="No matching jobs found"
          description="Try broadening your filters or saving a recommended opportunity from the AI feed."
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {rawItems.map((job) => {
            const matchScore = job.match?.match_score;
            const tone = scoreTone(matchScore ?? 0);
            return (
              <Card key={job.id} className="flex flex-col justify-between transition hover:border-indigo-300 dark:hover:border-indigo-500/40">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
                        {job.is_sample && <Badge variant="amber">Sample Demo</Badge>}
                        <Badge variant="outline" className="capitalize">{job.work_mode}</Badge>
                        <Badge variant="outline" className="capitalize">{job.job_type}</Badge>
                      </div>
                      <Link to={`/jobs/${job.id}`} className="text-base font-bold text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400">
                        {job.title}
                      </Link>
                      <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                        <span className="inline-flex items-center gap-1"><Building2 className="h-3.5 w-3.5" /> {job.company_name}</span>
                        <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {job.location}</span>
                        <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {job.min_experience_years}+ yrs</span>
                        <span className="inline-flex items-center gap-1"><DollarSign className="h-3.5 w-3.5" /> {formatSalary(job.salary_min, job.salary_max, job.currency)}</span>
                      </div>
                    </div>
                    {matchScore != null && (
                      <div className="shrink-0 text-right">
                        <div className={`rounded-xl border px-2.5 py-1.5 text-center ${tone.bg}`}>
                          <p className="font-display text-lg font-extrabold leading-none">{matchScore}%</p>
                          <p className="mt-0.5 text-[10px] font-medium">Match</p>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {job.required_skills.slice(0, 7).map((skill) => {
                      const matched = job.match?.matched_skills?.includes(skill);
                      return (
                        <Badge key={skill} variant={matched ? 'emerald' : 'default'}>
                          {skill}
                        </Badge>
                      );
                    })}
                  </div>

                  {job.match?.reasons?.[0] && (
                    <p className="mt-3 text-xs text-slate-600 dark:text-slate-400">
                      <span className="font-semibold text-indigo-600 dark:text-indigo-400">Why it matches: </span>
                      {job.match.reasons[0]}
                    </p>
                  )}
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                  <div className="flex gap-2">
                    <Link to={`/jobs/${job.id}`}>
                      <Button size="sm" variant="secondary">View Analysis</Button>
                    </Link>
                    {user && (
                      <Button size="sm" variant="outline" onClick={() => trackMutation.mutate(job)}>
                        Track
                      </Button>
                    )}
                  </div>
                  {user && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => saveMutation.mutate(job.id)}
                      className={job.is_saved ? 'text-indigo-600 dark:text-indigo-400' : ''}
                    >
                      <Bookmark className={`h-4 w-4 ${job.is_saved ? 'fill-current' : ''}`} />
                      {job.is_saved ? 'Saved' : 'Save'}
                    </Button>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
