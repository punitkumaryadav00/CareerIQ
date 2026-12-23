import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Trash2, Edit3, KanbanSquare, LayoutGrid, List } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';
import { Badge, Button, Card, EmptyState, Input, Label, Modal, PageHeader, Select, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { ApplicationItem, ApplicationStatus } from '@/types';
import { formatDate } from '@/utils/cn';

const STATUSES: ApplicationStatus[] = [
  'Interested',
  'Saved',
  'Applied',
  'Assessment',
  'Interview Scheduled',
  'Selected',
  'Rejected',
];

const STATUS_BADGE: Record<ApplicationStatus, 'default' | 'indigo' | 'violet' | 'amber' | 'emerald' | 'rose'> = {
  Interested: 'default',
  Saved: 'indigo',
  Applied: 'indigo',
  Assessment: 'violet',
  'Interview Scheduled': 'amber',
  Selected: 'emerald',
  Rejected: 'rose',
};

const EMPTY_FORM = {
  job_title: '',
  company_name: '',
  location: '',
  status: 'Applied' as ApplicationStatus,
  applied_date: '',
  interview_date: '',
  salary_expectation: '',
  job_url: '',
  notes: '',
};

export function ApplicationsPage() {
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();
  const [filterStatus, setFilterStatus] = useState('');
  const [viewMode, setViewMode] = useState<'table' | 'board'>('table');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState(EMPTY_FORM);

  const { data } = useQuery({
    queryKey: ['applications', filterStatus],
    queryFn: () =>
      api.get<{ items: ApplicationItem[]; status_counts: Record<string, number>; total: number }>(
        `/applications${filterStatus ? `?status=${encodeURIComponent(filterStatus)}` : ''}`
      ),
  });

  const saveMutation = useMutation({
    mutationFn: () =>
      editingId
        ? api.patch(`/applications/${editingId}`, form)
        : api.post('/applications', form),
    onSuccess: () => {
      setModalOpen(false);
      setEditingId(null);
      setForm(EMPTY_FORM);
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: editingId ? 'Application updated' : 'Application added', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Save failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const statusChangeMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: ApplicationStatus }) =>
      api.patch(`/applications/${id}`, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/applications/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['applications'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: 'Application removed', variant: 'info' });
    },
  });

  const funnelData = STATUSES.map((st) => ({ status: st.replace('Interview Scheduled', 'Interview'), count: data?.status_counts?.[st] || 0 }));

  const openEdit = (item: ApplicationItem) => {
    setEditingId(item.id);
    setForm({
      job_title: item.job_title,
      company_name: item.company_name,
      location: item.location || '',
      status: item.status,
      applied_date: item.applied_date || '',
      interview_date: item.interview_date || '',
      salary_expectation: item.salary_expectation || '',
      job_url: item.job_url || '',
      notes: item.notes || '',
    });
    setModalOpen(true);
  };

  return (
    <div>
      <PageHeader
        title="Job Application Tracker"
        subtitle="Track every role from Interested to Selected with dates, notes, status updates, and conversion analytics."
        action={
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 bg-white p-0.5 dark:border-slate-800 dark:bg-[#0c1222]">
              <button
                onClick={() => setViewMode('table')}
                className={`flex cursor-pointer items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium ${viewMode === 'table' ? 'bg-indigo-600 text-white' : 'text-slate-500'}`}
              >
                <List className="h-3.5 w-3.5" /> Table
              </button>
              <button
                onClick={() => setViewMode('board')}
                className={`flex cursor-pointer items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium ${viewMode === 'board' ? 'bg-indigo-600 text-white' : 'text-slate-500'}`}
              >
                <LayoutGrid className="h-3.5 w-3.5" /> Board
              </button>
            </div>
            <Button
              size="sm"
              onClick={() => {
                setEditingId(null);
                setForm(EMPTY_FORM);
                setModalOpen(true);
              }}
            >
              <Plus className="h-4 w-4" /> Add Application
            </Button>
          </div>
        }
      />

      {/* Funnel Chart */}
      <Card className="mb-6">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">Application Funnel ({data?.total ?? 0} total)</h3>
          <Select className="w-44" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">All Statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </Select>
        </div>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={funnelData}>
              <XAxis dataKey="status" tick={{ fontSize: 11, fill: '#94a3b8' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
              <Tooltip />
              <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {!data?.items?.length ? (
        <EmptyState
          icon={KanbanSquare}
          title="No applications tracked yet"
          description="Add a job application manually or click 'Track' on any role inside Job Matches."
          action={<Button size="sm" onClick={() => setModalOpen(true)}><Plus className="h-4 w-4" /> Add First Application</Button>}
        />
      ) : viewMode === 'board' ? (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {STATUSES.map((st) => {
            const colItems = data.items.filter((i) => i.status === st);
            return (
              <div key={st} className="w-64 shrink-0 rounded-2xl border border-slate-200/80 bg-slate-100/60 p-3 dark:border-slate-800 dark:bg-[#0a0f1d]">
                <div className="mb-3 flex items-center justify-between px-1">
                  <Badge variant={STATUS_BADGE[st]}>{st}</Badge>
                  <span className="text-xs font-semibold text-slate-400">{colItems.length}</span>
                </div>
                <div className="space-y-2.5">
                  {colItems.map((item) => (
                    <Card key={item.id} className="p-3">
                      <p className="text-sm font-semibold text-slate-900 dark:text-white">{item.job_title}</p>
                      <p className="text-xs text-slate-500">{item.company_name}</p>
                      {item.notes && <p className="mt-1.5 line-clamp-2 text-[11px] text-slate-400">{item.notes}</p>}
                      <div className="mt-2.5 flex items-center justify-between gap-2">
                        <select
                          value={item.status}
                          onChange={(e) => statusChangeMutation.mutate({ id: item.id, status: e.target.value as ApplicationStatus })}
                          className="rounded-lg border border-slate-200 bg-transparent px-1.5 py-1 text-[11px] dark:border-slate-700"
                        >
                          {STATUSES.map((s) => <option key={s} value={s} className="dark:bg-slate-900">{s}</option>)}
                        </select>
                        <div className="flex gap-1">
                          <button onClick={() => openEdit(item)} className="text-slate-400 hover:text-indigo-500"><Edit3 className="h-3.5 w-3.5" /></button>
                          <button onClick={() => deleteMutation.mutate(item.id)} className="text-slate-400 hover:text-rose-500"><Trash2 className="h-3.5 w-3.5" /></button>
                        </div>
                      </div>
                    </Card>
                  ))}
                  {!colItems.length && <p className="py-4 text-center text-[11px] text-slate-400">Empty</p>}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs font-semibold text-slate-500 dark:border-slate-800">
                <th className="px-5 py-3">Role &amp; Company</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Applied</th>
                <th className="px-4 py-3">Interview</th>
                <th className="px-4 py-3">Notes</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((item) => (
                <tr key={item.id} className="border-b border-slate-100 last:border-0 dark:border-slate-800/70">
                  <td className="px-5 py-3.5">
                    <p className="font-semibold text-slate-900 dark:text-white">{item.job_title}</p>
                    <p className="text-xs text-slate-500">{item.company_name}{item.location ? ` • ${item.location}` : ''}</p>
                  </td>
                  <td className="px-4 py-3.5">
                    <div className="flex items-center gap-2">
                      <Badge variant={STATUS_BADGE[item.status]}>{item.status}</Badge>
                      <select
                        value={item.status}
                        onChange={(e) => statusChangeMutation.mutate({ id: item.id, status: e.target.value as ApplicationStatus })}
                        className="rounded-lg border border-slate-200 bg-transparent px-1.5 py-1 text-xs dark:border-slate-700"
                        aria-label="Change status"
                      >
                        {STATUSES.map((s) => <option key={s} value={s} className="dark:bg-slate-900">{s}</option>)}
                      </select>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 text-xs text-slate-500">{item.applied_date || formatDate(item.created_at)}</td>
                  <td className="px-4 py-3.5 text-xs text-slate-500">{item.interview_date || '—'}</td>
                  <td className="max-w-[200px] truncate px-4 py-3.5 text-xs text-slate-500">{item.notes || '—'}</td>
                  <td className="px-5 py-3.5 text-right">
                    <div className="inline-flex gap-1">
                      <Button size="sm" variant="ghost" onClick={() => openEdit(item)}><Edit3 className="h-3.5 w-3.5" /></Button>
                      <Button size="sm" variant="ghost" onClick={() => deleteMutation.mutate(item.id)} className="hover:text-rose-500"><Trash2 className="h-3.5 w-3.5" /></Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editingId ? 'Edit Application' : 'Add Job Application'}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveMutation.mutate();
          }}
          className="space-y-3.5"
        >
          <div className="grid gap-3 sm:grid-cols-2">
            <div><Label>Job Title</Label><Input required value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} /></div>
            <div><Label>Company Name</Label><Input required value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} /></div>
            <div><Label>Location</Label><Input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></div>
            <div>
              <Label>Status</Label>
              <Select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value as ApplicationStatus })}>
                {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
              </Select>
            </div>
            <div><Label>Applied Date</Label><Input type="date" value={form.applied_date} onChange={(e) => setForm({ ...form, applied_date: e.target.value })} /></div>
            <div><Label>Interview Date</Label><Input type="date" value={form.interview_date} onChange={(e) => setForm({ ...form, interview_date: e.target.value })} /></div>
          </div>
          <div><Label>Job URL (optional)</Label><Input value={form.job_url} onChange={(e) => setForm({ ...form, job_url: e.target.value })} placeholder="https://…" /></div>
          <div><Label>Notes</Label><Textarea rows={3} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Recruiter name, referral, follow-up reminder…" /></div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" loading={saveMutation.isPending}>{editingId ? 'Save Changes' : 'Add Application'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
