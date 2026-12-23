import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Target, ExternalLink, Map, ArrowRight } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from 'recharts';
import { Badge, Button, Card, Input, Label, PageHeader, ProgressBar, Select } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { SkillGapResult } from '@/types';

export function SkillGapPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { pushToast } = useUiStore();
  const [targetRole, setTargetRole] = useState('Full Stack Developer');
  const [extraSkills, setExtraSkills] = useState('');
  const [result, setResult] = useState<SkillGapResult | null>(null);

  const { data: roles = ['Full Stack Developer', 'Frontend Developer', 'Backend Developer', 'Python Developer', 'Data Scientist', 'Machine Learning Engineer', 'DevOps Engineer', 'Cloud Engineer', 'Data Analyst', 'Cybersecurity Analyst', 'Mobile Developer', 'QA Automation Engineer'] } = useQuery({
    queryKey: ['supported-roles'],
    queryFn: () => api.get<string[]>('/skills/roles'),
  });

  const { data: history = [] } = useQuery({
    queryKey: ['skill-gap-history'],
    queryFn: () => api.get<SkillGapResult[]>('/skills/history'),
  });

  const analyzeMutation = useMutation({
    mutationFn: () =>
      api.post<SkillGapResult>('/skills/gap-analysis', {
        target_role: targetRole,
        additional_skills: extraSkills
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      }),
    onSuccess: (res) => {
      setResult(res);
      queryClient.invalidateQueries({ queryKey: ['skill-gap-history'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: `Readiness: ${res.readiness_score}% for ${res.target_role}`, variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Analysis failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const active = result || history[0] || null;

  return (
    <div>
      <PageHeader
        title="AI Skill Gap Analyzer"
        subtitle="Compare your profile and resume skills against target career roles to spot missing capabilities and prioritize what to learn next."
      />

      <Card className="mb-6">
        <div className="grid gap-4 md:grid-cols-12 md:items-end">
          <div className="md:col-span-4">
            <Label>Target Job Role</Label>
            <Select value={targetRole} onChange={(e) => setTargetRole(e.target.value)}>
              {roles.map((r) => <option key={r} value={r}>{r}</option>)}
            </Select>
          </div>
          <div className="md:col-span-5">
            <Label>Additional Skills to Include (comma-separated, optional)</Label>
            <Input value={extraSkills} onChange={(e) => setExtraSkills(e.target.value)} placeholder="e.g., TypeScript, Docker, Redis" />
          </div>
          <div className="md:col-span-3">
            <Button className="w-full" loading={analyzeMutation.isPending} onClick={() => analyzeMutation.mutate()}>
              <Target className="h-4 w-4" /> Analyze Gaps
            </Button>
          </div>
        </div>
      </Card>

      {active && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-4">
              <Badge variant="indigo" className="mb-2">{active.target_role}</Badge>
              <p className="text-xs text-slate-500">Role Readiness Score</p>
              <p className="mt-1 font-display text-5xl font-extrabold text-slate-900 dark:text-white">
                {active.readiness_score}%
              </p>
              <div className="mt-4 space-y-3 text-xs">
                <div>
                  <div className="mb-1 flex justify-between"><span>Required Skills Coverage</span><span className="font-semibold">{active.required_coverage_percent}%</span></div>
                  <ProgressBar value={active.required_coverage_percent} colorClass="bg-indigo-500" />
                </div>
                <div>
                  <div className="mb-1 flex justify-between"><span>Preferred Skills Coverage</span><span className="font-semibold">{active.preferred_coverage_percent}%</span></div>
                  <ProgressBar value={active.preferred_coverage_percent} colorClass="bg-violet-500" />
                </div>
              </div>
              <Button
                className="mt-5 w-full"
                variant="secondary"
                onClick={() => navigate(`/roadmap?role=${encodeURIComponent(active.target_role)}&gapId=${active.id}`)}
              >
                <Map className="h-4 w-4" /> Generate Roadmap <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Card>

            <Card className="lg:col-span-8">
              <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Skill Coverage by Domain</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={active.category_coverage}>
                    <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="existing" stackId="a" name="Existing" fill="#10b981" />
                    <Bar dataKey="partial" stackId="a" name="Transferable / Partial" fill="#f59e0b" />
                    <Bar dataKey="missing" stackId="a" name="Missing" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid gap-5 md:grid-cols-3">
            <Card>
              <h3 className="mb-3 text-sm font-bold text-emerald-600 dark:text-emerald-400">
                Existing Skills ({active.existing_skills.length})
              </h3>
              <div className="space-y-2.5">
                {active.existing_skills.map((s) => (
                  <div key={s.skill} className="text-xs">
                    <div className="mb-1 flex justify-between">
                      <span className="font-semibold">{s.skill}</span>
                      <span className="text-slate-400">{s.proficiency}%</span>
                    </div>
                    <ProgressBar value={s.proficiency} colorClass="bg-emerald-500" />
                  </div>
                ))}
                {!active.existing_skills.length && <p className="text-xs text-slate-400">No overlapping skills detected yet.</p>}
              </div>
            </Card>

            <Card>
              <h3 className="mb-3 text-sm font-bold text-amber-600 dark:text-amber-400">
                Partially Matching ({active.partial_skills.length})
              </h3>
              <div className="space-y-2.5">
                {active.partial_skills.map((s) => (
                  <div key={s.skill} className="rounded-xl border border-amber-200/70 bg-amber-50/40 p-2.5 text-xs dark:border-amber-500/20 dark:bg-amber-500/5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900 dark:text-white">{s.skill}</span>
                      <Badge variant="amber">{s.importance}</Badge>
                    </div>
                    <p className="mt-1 text-slate-600 dark:text-slate-400">{s.reason}</p>
                  </div>
                ))}
                {!active.partial_skills.length && <p className="text-xs text-slate-400">None flagged.</p>}
              </div>
            </Card>

            <Card>
              <h3 className="mb-3 text-sm font-bold text-rose-600 dark:text-rose-400">
                Missing Skills ({active.missing_skills.length})
              </h3>
              <div className="space-y-2.5">
                {active.missing_skills.map((s) => (
                  <div key={s.skill} className="rounded-xl border border-rose-200/70 bg-rose-50/40 p-2.5 text-xs dark:border-rose-500/20 dark:bg-rose-500/5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900 dark:text-white">{s.skill}</span>
                      <Badge variant={s.priority === 'critical' ? 'rose' : 'outline'}>{s.priority}</Badge>
                    </div>
                    {s.resource && (
                      <a
                        href={s.resource.url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1.5 inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                      >
                        {s.resource.title} <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                ))}
                {!active.missing_skills.length && <p className="text-xs text-emerald-500">Zero missing skills!</p>}
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
