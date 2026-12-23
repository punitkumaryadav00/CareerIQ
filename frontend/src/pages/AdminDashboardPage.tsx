import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Shield, RefreshCw, Plus, Trash2, CheckCircle2, Database, Users, Building2, Edit3 } from 'lucide-react';
import { Badge, Button, Card, Input, Label, Modal, PageHeader, Select, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { JobItem, User } from '@/types';
import { formatDate } from '@/utils/cn';

interface AdminAnalytics {
  total_users: number;
  active_users: number;
  students_count: number;
  experienced_count: number;
  total_jobs: number;
  active_jobs: number;
  sample_jobs: number;
  resumes_uploaded: number;
  resume_analyses: number;
  ats_checks: number;
  applications_tracked: number;
  interview_sessions: number;
  cached_job_embeddings: number;
  open_reports: number;
  recent_logs: { id: string; admin_email: string; action: string; target_type: string; created_at: string }[];
}

export function AdminDashboardPage() {
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<'overview' | 'jobs' | 'companies' | 'categories' | 'users' | 'ingestion' | 'reports'>('overview');
  const [jobModal, setJobModal] = useState(false);
  const [editingJobId, setEditingJobId] = useState<string | null>(null);
  const [newJob, setNewJob] = useState({
    title: '',
    company_name: '',
    location: 'Remote',
    work_mode: 'remote' as 'remote' | 'hybrid' | 'onsite',
    job_type: 'full-time' as 'full-time' | 'part-time' | 'internship' | 'contract',
    category: 'Software Engineering',
    description: '',
    required_skills: '',
    min_experience_years: 0,
    is_sample: true,
  });
  const [companyForm, setCompanyForm] = useState({ name: '', industry: '', location: '', description: '' });
  const [catForm, setCatForm] = useState({ name: '', description: '' });
  const [rankedModal, setRankedModal] = useState<{
    jobTitle: string;
    candidates: { candidate: { id: string; full_name: string; email: string; user_category: string }; match: { match_score: number; reasons: string[] } }[];
  } | null>(null);
  const [syncProvider, setSyncProvider] = useState<'remotive' | 'arbeitnow' | 'adzuna'>('remotive');
  const [syncQuery, setSyncQuery] = useState('software engineer');

  const { data: analytics } = useQuery({
    queryKey: ['admin-analytics'],
    queryFn: () => api.get<AdminAnalytics>('/admin/analytics'),
  });
  const { data: users = [] } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => api.get<User[]>('/admin/users'),
    enabled: tab === 'users',
  });
  const { data: jobs = [] } = useQuery({
    queryKey: ['admin-jobs'],
    queryFn: () => api.get<JobItem[]>('/admin/jobs'),
    enabled: tab === 'jobs',
  });
  const { data: companies = [] } = useQuery({
    queryKey: ['admin-companies'],
    queryFn: () => api.get<{ id: string; name: string; industry?: string; location?: string; is_sample?: boolean }[]>('/admin/companies'),
    enabled: tab === 'companies',
  });
  const { data: categories = [] } = useQuery({
    queryKey: ['admin-categories'],
    queryFn: () => api.get<{ id: string; name: string; slug: string; description?: string }[]>('/admin/categories'),
    enabled: tab === 'categories',
  });
  const { data: runs = [] } = useQuery({
    queryKey: ['admin-ingestion'],
    queryFn: () => api.get<{ id: string; provider: string; status: string; inserted_count: number; updated_count: number; error?: string; started_at: string }[]>('/admin/ingestion-runs'),
    enabled: tab === 'ingestion',
  });
  const { data: reports = [] } = useQuery({
    queryKey: ['admin-reports'],
    queryFn: () => api.get<{ id: string; user_email: string; target_type: string; reason: string; status: string; created_at: string }[]>('/admin/reports'),
    enabled: tab === 'reports',
  });

  const saveJobMutation = useMutation({
    mutationFn: () => {
      const payload = {
        ...newJob,
        required_skills: newJob.required_skills.split(',').map((s) => s.trim()).filter(Boolean),
        min_experience_years: Number(newJob.min_experience_years) || 0,
      };
      return editingJobId ? api.patch(`/admin/jobs/${editingJobId}`, payload) : api.post('/admin/jobs', payload);
    },
    onSuccess: () => {
      setJobModal(false);
      setEditingJobId(null);
      queryClient.invalidateQueries({ queryKey: ['admin-jobs'] });
      queryClient.invalidateQueries({ queryKey: ['admin-analytics'] });
      pushToast({ title: editingJobId ? 'Job listing updated' : 'Job listing created', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Save failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const toggleJobMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => api.patch(`/admin/jobs/${id}`, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-jobs'] }),
  });

  const deleteJobMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/admin/jobs/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-jobs'] });
      queryClient.invalidateQueries({ queryKey: ['admin-analytics'] });
    },
  });

  const rankCandidatesMutation = useMutation({
    mutationFn: async (job: JobItem) => {
      const res = await api.post<{
        candidates: { candidate: { id: string; full_name: string; email: string; user_category: string }; match: { match_score: number; reasons: string[] } }[];
      }>('/matching/rank-candidates', { job_id: job.id, top_k: 15 });
      return { jobTitle: job.title, candidates: res.candidates };
    },
    onSuccess: (res) => setRankedModal(res),
    onError: (err) => pushToast({ title: 'Ranking failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const createCompanyMutation = useMutation({
    mutationFn: () => api.post('/admin/companies', { ...companyForm, is_sample: true }),
    onSuccess: () => {
      setCompanyForm({ name: '', industry: '', location: '', description: '' });
      queryClient.invalidateQueries({ queryKey: ['admin-companies'] });
      pushToast({ title: 'Company added', variant: 'success' });
    },
  });
  const deleteCompanyMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/admin/companies/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-companies'] }),
  });

  const createCategoryMutation = useMutation({
    mutationFn: () => api.post('/admin/categories', catForm),
    onSuccess: () => {
      setCatForm({ name: '', description: '' });
      queryClient.invalidateQueries({ queryKey: ['admin-categories'] });
      pushToast({ title: 'Category added', variant: 'success' });
    },
  });
  const deleteCategoryMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/admin/categories/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-categories'] }),
  });

  const toggleUserMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => api.patch(`/admin/users/${id}`, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-users'] }),
  });

  const syncMutation = useMutation({
    mutationFn: () => api.post('/admin/jobs/sync', { provider: syncProvider, query: syncQuery, limit: 15 }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-ingestion'] });
      queryClient.invalidateQueries({ queryKey: ['admin-analytics'] });
      pushToast({ title: 'Ingestion run recorded', variant: 'info' });
    },
  });

  const resolveReportMutation = useMutation({
    mutationFn: (id: string) => api.patch(`/admin/reports/${id}/resolve`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['admin-reports'] }),
  });

  const openEditJob = (j: JobItem) => {
    setEditingJobId(j.id);
    setNewJob({
      title: j.title,
      company_name: j.company_name,
      location: j.location,
      work_mode: j.work_mode,
      job_type: j.job_type,
      category: j.category,
      description: j.description,
      required_skills: j.required_skills.join(', '),
      min_experience_years: j.min_experience_years,
      is_sample: j.is_sample,
    });
    setJobModal(true);
  };

  return (
    <div>
      <PageHeader
        title="Admin Control Panel"
        subtitle="Role-protected administration for users, curated job listings, companies, categories, candidate ranking, ingestion pipelines, and reports."
        badge={<Badge variant="violet"><Shield className="h-3 w-3" /> RBAC Protected</Badge>}
      />

      <div className="mb-6 flex flex-wrap gap-2">
        {(['overview', 'jobs', 'companies', 'categories', 'users', 'ingestion', 'reports'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`cursor-pointer rounded-xl px-4 py-2 text-sm font-medium capitalize transition ${
              tab === t ? 'bg-indigo-600 text-white' : 'border border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-[#0c1222] dark:text-slate-300'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'overview' && analytics && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ['Total Users', analytics.total_users, `${analytics.students_count} students / ${analytics.experienced_count} exp`],
              ['Active Jobs', analytics.active_jobs, `${analytics.sample_jobs} sample demo`],
              ['Resume Analyses', analytics.resume_analyses, `${analytics.resumes_uploaded} uploaded`],
              ['ATS / Interviews', `${analytics.ats_checks} / ${analytics.interview_sessions}`, `${analytics.cached_job_embeddings} cached embeddings`],
            ].map(([lbl, val, sub]) => (
              <Card key={String(lbl)}>
                <p className="text-xs font-medium text-slate-500">{lbl}</p>
                <p className="mt-2 font-display text-3xl font-extrabold text-slate-900 dark:text-white">{val}</p>
                <p className="mt-1 text-[11px] text-slate-400">{sub}</p>
              </Card>
            ))}
          </div>
          <Card>
            <h3 className="mb-3 text-sm font-bold">Recent Admin Audit Logs</h3>
            <ul className="space-y-2 text-xs">
              {analytics.recent_logs.length ? analytics.recent_logs.map((l) => (
                <li key={l.id} className="flex justify-between border-b border-slate-100 pb-2 last:border-0 dark:border-slate-800">
                  <span><strong>{l.admin_email}</strong> — {l.action} ({l.target_type})</span>
                  <span className="text-slate-400">{formatDate(l.created_at)}</span>
                </li>
              )) : <li className="text-slate-400">No admin actions logged yet.</li>}
            </ul>
          </Card>
        </div>
      )}

      {tab === 'jobs' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <Button
              size="sm"
              onClick={() => {
                setEditingJobId(null);
                setNewJob({ title: '', company_name: '', location: 'Remote', work_mode: 'remote', job_type: 'full-time', category: 'Software Engineering', description: '', required_skills: '', min_experience_years: 0, is_sample: true });
                setJobModal(true);
              }}
            >
              <Plus className="h-4 w-4" /> Create Job
            </Button>
          </div>
          <Card className="overflow-x-auto p-0">
            <table className="w-full min-w-[780px] text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                  <th className="px-4 py-3">Job Title</th>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Source</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((j) => (
                  <tr key={j.id} className="border-b border-slate-100 last:border-0 dark:border-slate-800/60">
                    <td className="px-4 py-3 font-semibold">{j.title}</td>
                    <td className="px-4 py-3 text-slate-500">{j.company_name}</td>
                    <td className="px-4 py-3"><Badge variant={j.is_sample ? 'amber' : 'emerald'}>{j.source || (j.is_sample ? 'sample' : 'curated')}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={j.is_active ? 'emerald' : 'rose'}>{j.is_active ? 'Active' : 'Inactive'}</Badge></td>
                    <td className="px-4 py-3 text-right">
                      <Button size="sm" variant="ghost" onClick={() => rankCandidatesMutation.mutate(j)} title="Rank matching candidates">
                        <Users className="h-3.5 w-3.5" /> Rank
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => openEditJob(j)} title="Edit job">
                        <Edit3 className="h-3.5 w-3.5" />
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => toggleJobMutation.mutate({ id: j.id, is_active: !j.is_active })}>
                        {j.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button size="sm" variant="ghost" onClick={() => deleteJobMutation.mutate(j.id)} className="hover:text-rose-500">
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}

      {tab === 'companies' && (
        <div className="space-y-4">
          <Card>
            <h3 className="mb-3 flex items-center gap-2 text-sm font-bold"><Building2 className="h-4 w-4 text-indigo-500" /> Add Company</h3>
            <div className="grid gap-3 sm:grid-cols-4 sm:items-end">
              <div><Label>Company Name</Label><Input value={companyForm.name} onChange={(e) => setCompanyForm({ ...companyForm, name: e.target.value })} /></div>
              <div><Label>Industry</Label><Input value={companyForm.industry} onChange={(e) => setCompanyForm({ ...companyForm, industry: e.target.value })} /></div>
              <div><Label>Location</Label><Input value={companyForm.location} onChange={(e) => setCompanyForm({ ...companyForm, location: e.target.value })} /></div>
              <Button disabled={!companyForm.name.trim()} loading={createCompanyMutation.isPending} onClick={() => createCompanyMutation.mutate()}>Add Company</Button>
            </div>
          </Card>
          <Card className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {companies.map((c) => (
              <div key={c.id} className="flex items-start justify-between gap-2 rounded-xl border border-slate-200/70 p-3 text-xs dark:border-slate-800">
                <div>
                  <p className="font-semibold text-slate-900 dark:text-white">{c.name}</p>
                  <p className="text-slate-500">{c.industry || 'Technology'} • {c.location || 'Remote'}</p>
                </div>
                <button onClick={() => deleteCompanyMutation.mutate(c.id)} className="text-slate-400 hover:text-rose-500"><Trash2 className="h-3.5 w-3.5" /></button>
              </div>
            ))}
          </Card>
        </div>
      )}

      {tab === 'categories' && (
        <div className="space-y-4">
          <Card>
            <h3 className="mb-3 text-sm font-bold">Add Job Category</h3>
            <div className="grid gap-3 sm:grid-cols-4 sm:items-end">
              <div><Label>Category Name</Label><Input value={catForm.name} onChange={(e) => setCatForm({ ...catForm, name: e.target.value })} /></div>
              <div className="sm:col-span-2"><Label>Description</Label><Input value={catForm.description} onChange={(e) => setCatForm({ ...catForm, description: e.target.value })} /></div>
              <Button disabled={!catForm.name.trim()} loading={createCategoryMutation.isPending} onClick={() => createCategoryMutation.mutate()}>Add Category</Button>
            </div>
          </Card>
          <Card className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {categories.map((c) => (
              <div key={c.id} className="flex items-start justify-between gap-2 rounded-xl border border-slate-200/70 p-3 text-xs dark:border-slate-800">
                <div>
                  <p className="font-semibold text-slate-900 dark:text-white">{c.name}</p>
                  <p className="text-slate-500">{c.description || c.slug}</p>
                </div>
                <button onClick={() => deleteCategoryMutation.mutate(c.id)} className="text-slate-400 hover:text-rose-500"><Trash2 className="h-3.5 w-3.5" /></button>
              </div>
            ))}
          </Card>
        </div>
      )}

      {tab === 'users' && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[640px] text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                <th className="px-4 py-3">Name &amp; Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-slate-100 last:border-0 dark:border-slate-800/60">
                  <td className="px-4 py-3"><p className="font-semibold">{u.full_name}</p><p className="text-slate-500">{u.email}</p></td>
                  <td className="px-4 py-3"><Badge variant={u.role === 'admin' ? 'violet' : 'default'}>{u.role}</Badge></td>
                  <td className="px-4 py-3 capitalize">{u.user_category}</td>
                  <td className="px-4 py-3"><Badge variant={u.is_active ? 'emerald' : 'rose'}>{u.is_active ? 'Active' : 'Disabled'}</Badge></td>
                  <td className="px-4 py-3 text-right">
                    {u.role !== 'admin' && (
                      <Button size="sm" variant="outline" onClick={() => toggleUserMutation.mutate({ id: u.id, is_active: !u.is_active })}>
                        {u.is_active ? 'Deactivate' : 'Reactivate'}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === 'ingestion' && (
        <div className="space-y-4">
          <Card>
            <h3 className="mb-3 flex items-center gap-2 text-sm font-bold"><Database className="h-4 w-4 text-indigo-500" /> Authorized Job Feed Sync</h3>
            <div className="grid gap-3 sm:grid-cols-4 sm:items-end">
              <div>
                <Label>Provider</Label>
                <Select value={syncProvider} onChange={(e) => setSyncProvider(e.target.value as typeof syncProvider)}>
                  <option value="remotive">Remotive (Public API)</option>
                  <option value="arbeitnow">Arbeitnow (Public API)</option>
                  <option value="adzuna">Adzuna (API Key Required)</option>
                </Select>
              </div>
              <div className="sm:col-span-2"><Label>Search Query</Label><Input value={syncQuery} onChange={(e) => setSyncQuery(e.target.value)} /></div>
              <Button loading={syncMutation.isPending} onClick={() => syncMutation.mutate()}>
                <RefreshCw className="h-4 w-4" /> Trigger Sync
              </Button>
            </div>
          </Card>
          <Card>
            <h3 className="mb-3 text-sm font-bold">Recent Ingestion Runs</h3>
            <div className="space-y-2 text-xs">
              {runs.length ? runs.map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200/70 p-3 dark:border-slate-800">
                  <div>
                    <Badge variant={r.status === 'completed' ? 'emerald' : 'rose'}>{r.status}</Badge>
                    <span className="ml-2 font-semibold capitalize">{r.provider}</span>
                    {r.error && <p className="mt-1 text-rose-500">{r.error}</p>}
                  </div>
                  <span className="text-slate-400">+{r.inserted_count} new / {r.updated_count} updated • {formatDate(r.started_at)}</span>
                </div>
              )) : <p className="text-slate-400">No ingestion runs recorded yet.</p>}
            </div>
          </Card>
        </div>
      )}

      {tab === 'reports' && (
        <Card className="space-y-3">
          {reports.length ? reports.map((r) => (
            <div key={r.id} className="flex items-start justify-between gap-3 rounded-xl border border-slate-200/70 p-3.5 text-xs dark:border-slate-800">
              <div>
                <div className="flex items-center gap-2">
                  <Badge variant={r.status === 'open' ? 'amber' : 'emerald'}>{r.status}</Badge>
                  <span className="font-semibold">{r.user_email}</span>
                  <span className="text-slate-400">{r.target_type}</span>
                </div>
                <p className="mt-1.5 text-slate-600 dark:text-slate-300">{r.reason}</p>
              </div>
              {r.status === 'open' && (
                <Button size="sm" variant="outline" onClick={() => resolveReportMutation.mutate(r.id)}>
                  <CheckCircle2 className="h-3.5 w-3.5" /> Resolve
                </Button>
              )}
            </div>
          )) : <p className="py-6 text-center text-sm text-slate-400">No reports submitted.</p>}
        </Card>
      )}

      <Modal open={jobModal} onClose={() => setJobModal(false)} title={editingJobId ? 'Edit Job Listing' : 'Create Job Listing'}>
        <form onSubmit={(e) => { e.preventDefault(); saveJobMutation.mutate(); }} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div><Label>Title</Label><Input required value={newJob.title} onChange={(e) => setNewJob({ ...newJob, title: e.target.value })} /></div>
            <div><Label>Company</Label><Input required value={newJob.company_name} onChange={(e) => setNewJob({ ...newJob, company_name: e.target.value })} /></div>
            <div><Label>Location</Label><Input required value={newJob.location} onChange={(e) => setNewJob({ ...newJob, location: e.target.value })} /></div>
            <div>
              <Label>Work Mode</Label>
              <Select value={newJob.work_mode} onChange={(e) => setNewJob({ ...newJob, work_mode: e.target.value as typeof newJob.work_mode })}>
                <option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option>
              </Select>
            </div>
          </div>
          <div><Label>Required Skills (comma-separated)</Label><Input value={newJob.required_skills} onChange={(e) => setNewJob({ ...newJob, required_skills: e.target.value })} placeholder="Python, FastAPI, MongoDB" /></div>
          <div><Label>Description</Label><Textarea required minLength={30} rows={4} value={newJob.description} onChange={(e) => setNewJob({ ...newJob, description: e.target.value })} /></div>
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <input type="checkbox" checked={newJob.is_sample} onChange={(e) => setNewJob({ ...newJob, is_sample: e.target.checked })} />
            Mark as Sample / Demonstration listing
          </label>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setJobModal(false)}>Cancel</Button>
            <Button type="submit" loading={saveJobMutation.isPending}>{editingJobId ? 'Save Changes' : 'Create Job'}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(rankedModal)} onClose={() => setRankedModal(null)} title={`Ranked Candidates — ${rankedModal?.jobTitle || ''}`}>
        <div className="space-y-2.5">
          {rankedModal?.candidates?.length ? rankedModal.candidates.map((row) => (
            <div key={row.candidate.id} className="rounded-xl border border-slate-200/70 p-3 text-xs dark:border-slate-800">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="font-semibold text-slate-900 dark:text-white">{row.candidate.full_name}</p>
                  <p className="text-slate-500">{row.candidate.email} • {row.candidate.user_category}</p>
                </div>
                <Badge variant="indigo">{row.match.match_score}% Match</Badge>
              </div>
              {row.match.reasons[0] && <p className="mt-1.5 text-slate-500">{row.match.reasons[0]}</p>}
            </div>
          )) : <p className="py-6 text-center text-sm text-slate-400">No active candidates to rank.</p>}
        </div>
      </Modal>
    </div>
  );
}
