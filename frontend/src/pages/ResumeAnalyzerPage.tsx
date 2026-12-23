import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  UploadCloud,
  FileText,
  Trash2,
  GitCompare,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  Radar,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts';
import { Badge, Button, Card, EmptyState, Input, Label, PageHeader, ProgressBar, Select } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { ResumeAnalysis, ResumeRecord } from '@/types';
import { formatDate, scoreTone } from '@/utils/cn';

export function ResumeAnalyzerPage() {
  const queryClient = useQueryClient();
  const { pushToast } = useUiStore();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [versionLabel, setVersionLabel] = useState('');
  const [targetRole, setTargetRole] = useState('Full Stack Developer');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [compareA, setCompareA] = useState('');
  const [compareB, setCompareB] = useState('');
  const [compareResult, setCompareResult] = useState<{
    score_delta: number;
    skills_added: string[];
    skills_removed: string[];
    common_skills: string[];
    version_a: ResumeAnalysis;
    version_b: ResumeAnalysis;
  } | null>(null);

  const { data: resumes = [] } = useQuery({
    queryKey: ['resumes'],
    queryFn: () => api.get<ResumeRecord[]>('/resume'),
  });

  const { data: roles = ['Full Stack Developer', 'Python Developer', 'Frontend Developer', 'Backend Developer', 'Data Scientist', 'Machine Learning Engineer', 'DevOps Engineer'] } = useQuery({
    queryKey: ['supported-roles'],
    queryFn: () => api.get<string[]>('/skills/roles'),
  });

  const activeId = selectedId || resumes[0]?.id || null;
  const { data: activeDetail } = useQuery({
    queryKey: ['resume-detail', activeId],
    queryFn: () => api.get<ResumeRecord>(`/resume/${activeId}`),
    enabled: Boolean(activeId),
  });

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!selectedFile) throw new Error('Select a file first.');
      const form = new FormData();
      form.append('file', selectedFile);
      if (versionLabel.trim()) form.append('version_label', versionLabel.trim());
      return api.post<ResumeRecord>('/resume/upload', form);
    },
    onSuccess: (created) => {
      setSelectedFile(null);
      setVersionLabel('');
      setSelectedId(created.id);
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: 'Resume uploaded & analyzed', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Upload failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const reanalyzeMutation = useMutation({
    mutationFn: (resumeId: string) => api.post<ResumeAnalysis>(`/resume/${resumeId}/analyze`, { target_role: targetRole }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume-detail', activeId] });
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: `Re-analyzed for ${targetRole}`, variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Analysis failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/resume/${id}`),
    onSuccess: () => {
      setSelectedId(null);
      queryClient.invalidateQueries({ queryKey: ['resumes'] });
      pushToast({ title: 'Resume deleted', variant: 'info' });
    },
  });

  const compareMutation = useMutation({
    mutationFn: () => api.post<typeof compareResult>('/resume/compare', { resume_id_a: compareA, resume_id_b: compareB }),
    onSuccess: (res) => setCompareResult(res),
    onError: (err) => pushToast({ title: 'Comparison failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const analysis = activeDetail?.analyses?.[0];
  const tone = scoreTone(analysis?.overall_score ?? 0);
  const categoryChart = analysis?.skill_categories
    ? Object.entries(analysis.skill_categories).map(([category, items]) => ({ category, count: items.length }))
    : [];

  return (
    <div>
      <PageHeader
        title="AI Resume Analyzer"
        subtitle="Upload PDF, DOCX, or TXT resumes to extract structured content and evaluate quality across a transparent 100-point rubric."
      />

      {/* Upload Box */}
      <Card className="mb-6">
        <div className="grid gap-4 md:grid-cols-12 md:items-end">
          <div className="md:col-span-5">
            <Label>Resume File (PDF, DOCX, or TXT • max 5 MB)</Label>
            <label className="flex h-10 cursor-pointer items-center gap-2 rounded-xl border border-dashed border-indigo-300 bg-indigo-50/40 px-3.5 text-sm text-indigo-700 hover:bg-indigo-50 dark:border-indigo-500/40 dark:bg-indigo-500/10 dark:text-indigo-300">
              <UploadCloud className="h-4 w-4 shrink-0" />
              <span className="truncate">{selectedFile ? selectedFile.name : 'Choose resume file…'}</span>
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
          <div className="md:col-span-4">
            <Label>Version Label (optional)</Label>
            <Input value={versionLabel} onChange={(e) => setVersionLabel(e.target.value)} placeholder="e.g., Backend SWE v2" />
          </div>
          <div className="md:col-span-3">
            <Button className="w-full" disabled={!selectedFile} loading={uploadMutation.isPending} onClick={() => uploadMutation.mutate()}>
              <Sparkles className="h-4 w-4" /> Upload &amp; Analyze
            </Button>
          </div>
        </div>
      </Card>

      {!resumes.length ? (
        <EmptyState
          icon={FileText}
          title="No resumes uploaded yet"
          description="Upload a PDF, DOCX, or TXT resume above to unlock section parsing, weighted quality scoring, radar charts, and version comparisons."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Versions Sidebar */}
          <div className="space-y-4 lg:col-span-3">
            <Card className="p-4">
              <h3 className="mb-3 text-xs font-semibold tracking-wider text-slate-500 uppercase">Saved Versions</h3>
              <div className="space-y-2">
                {resumes.map((r) => (
                  <div
                    key={r.id}
                    onClick={() => setSelectedId(r.id)}
                    className={`cursor-pointer rounded-xl border p-3 transition ${
                      r.id === activeId
                        ? 'border-indigo-500 bg-indigo-50/70 dark:border-indigo-400 dark:bg-indigo-500/15'
                        : 'border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/60'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{r.version_label}</p>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteMutation.mutate(r.id);
                        }}
                        className="text-slate-400 hover:text-rose-500"
                        title="Delete version"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <p className="truncate text-xs text-slate-500">{r.filename}</p>
                    <div className="mt-2 flex items-center justify-between">
                      <Badge variant="indigo">{r.latest_score ?? '—'}/100</Badge>
                      <span className="text-[11px] text-slate-400">{formatDate(r.created_at)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            {resumes.length >= 2 && (
              <Card className="p-4">
                <h3 className="mb-3 flex items-center gap-1.5 text-xs font-semibold tracking-wider text-slate-500 uppercase">
                  <GitCompare className="h-3.5 w-3.5" /> Compare Versions
                </h3>
                <div className="space-y-2.5">
                  <Select value={compareA} onChange={(e) => setCompareA(e.target.value)}>
                    <option value="">Base version…</option>
                    {resumes.map((r) => <option key={r.id} value={r.id}>{r.version_label}</option>)}
                  </Select>
                  <Select value={compareB} onChange={(e) => setCompareB(e.target.value)}>
                    <option value="">Updated version…</option>
                    {resumes.map((r) => <option key={r.id} value={r.id}>{r.version_label}</option>)}
                  </Select>
                  <Button
                    size="sm"
                    variant="secondary"
                    className="w-full"
                    disabled={!compareA || !compareB || compareA === compareB}
                    loading={compareMutation.isPending}
                    onClick={() => compareMutation.mutate()}
                  >
                    Compare
                  </Button>
                </div>
              </Card>
            )}
          </div>

          {/* Analysis Details */}
          <div className="space-y-6 lg:col-span-9">
            {compareResult && (
              <Card className="border-indigo-300 bg-indigo-50/40 dark:border-indigo-500/30 dark:bg-indigo-500/5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">Version Comparison</h3>
                  <Badge variant={compareResult.score_delta >= 0 ? 'emerald' : 'rose'}>
                    Score Delta: {compareResult.score_delta >= 0 ? `+${compareResult.score_delta}` : compareResult.score_delta} pts
                  </Badge>
                </div>
                <div className="mt-3 grid gap-3 text-xs sm:grid-cols-3">
                  <div><p className="font-semibold text-emerald-600">Skills Added ({compareResult.skills_added.length})</p><p className="mt-1 text-slate-600 dark:text-slate-300">{compareResult.skills_added.join(', ') || 'None'}</p></div>
                  <div><p className="font-semibold text-rose-600">Skills Removed ({compareResult.skills_removed.length})</p><p className="mt-1 text-slate-600 dark:text-slate-300">{compareResult.skills_removed.join(', ') || 'None'}</p></div>
                  <div><p className="font-semibold text-slate-600 dark:text-slate-300">Common Skills ({compareResult.common_skills.length})</p><p className="mt-1 text-slate-500">{compareResult.common_skills.slice(0, 8).join(', ') || 'None'}</p></div>
                </div>
              </Card>
            )}

            {analysis && (
              <>
                {/* Score Header + Re-analyze */}
                <Card>
                  <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
                    <div>
                      <Badge variant="outline" className="mb-2">Target: {analysis.target_role}</Badge>
                      <div className="flex items-baseline gap-3">
                        <span className="font-display text-5xl font-extrabold text-slate-900 dark:text-white">
                          {analysis.overall_score}
                        </span>
                        <span className="text-lg text-slate-400">/ 100</span>
                        <Badge className={tone.bg}>{tone.label}</Badge>
                      </div>
                      <p className="mt-2 max-w-xl text-xs text-slate-500 dark:text-slate-400">
                        {analysis.scoring_methodology?.description}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Select value={targetRole} onChange={(e) => setTargetRole(e.target.value)} className="w-48">
                        {roles.map((r) => <option key={r} value={r}>{r}</option>)}
                      </Select>
                      <Button
                        size="sm"
                        loading={reanalyzeMutation.isPending}
                        onClick={() => activeId && reanalyzeMutation.mutate(activeId)}
                      >
                        Re-score Role
                      </Button>
                    </div>
                  </div>
                </Card>

                {/* Charts Row */}
                <div className="grid gap-6 md:grid-cols-2">
                  <Card>
                    <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Weighted Criteria Radar</h3>
                    <div className="h-64">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart data={analysis.breakdown}>
                          <PolarGrid stroke="rgba(148,163,184,0.3)" />
                          <PolarAngleAxis dataKey="criterion" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                          <Radar dataKey="percentage" stroke="#6366f1" fill="#6366f1" fillOpacity={0.35} />
                          <Tooltip />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>

                  <Card>
                    <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Extracted Skills by Category</h3>
                    {categoryChart.length ? (
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={categoryChart}>
                            <XAxis dataKey="category" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                            <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                            <Tooltip />
                            <Bar dataKey="count" fill="#7c3aed" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    ) : (
                      <p className="py-16 text-center text-xs text-slate-500">No technical skills detected.</p>
                    )}
                  </Card>
                </div>

                {/* Transparent Criteria Breakdown */}
                <Card>
                  <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Transparent Scoring Breakdown</h3>
                  <div className="grid gap-4 sm:grid-cols-2">
                    {analysis.breakdown.map((item) => (
                      <div key={item.criterion} className="rounded-xl border border-slate-200/70 p-3.5 dark:border-slate-800">
                        <div className="mb-1.5 flex items-center justify-between text-sm">
                          <span className="font-semibold text-slate-900 dark:text-white">{item.criterion}</span>
                          <span className="font-bold text-indigo-600 dark:text-indigo-400">
                            {item.score}/{item.max_score}
                          </span>
                        </div>
                        <ProgressBar value={item.percentage} />
                        {item.explanation && (
                          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{item.explanation}</p>
                        )}
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Keywords & Sections */}
                <div className="grid gap-6 md:grid-cols-2">
                  <Card>
                    <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Skills &amp; Keywords</h3>
                    <div className="space-y-3 text-xs">
                      <div>
                        <p className="mb-1.5 font-semibold text-emerald-600 dark:text-emerald-400">Matched Role Skills ({analysis.matched_skills.length})</p>
                        <div className="flex flex-wrap gap-1.5">
                          {analysis.matched_skills.length ? analysis.matched_skills.map((s) => <Badge key={s} variant="emerald">{s}</Badge>) : <span className="text-slate-400">None yet</span>}
                        </div>
                      </div>
                      <div>
                        <p className="mb-1.5 font-semibold text-rose-600 dark:text-rose-400">Missing Core Skills ({analysis.missing_skills.length})</p>
                        <div className="flex flex-wrap gap-1.5">
                          {analysis.missing_skills.length ? analysis.missing_skills.map((s) => <Badge key={s} variant="rose">{s}</Badge>) : <span className="text-emerald-500">All core role skills present!</span>}
                        </div>
                      </div>
                      <div>
                        <p className="mb-1.5 font-semibold text-amber-600 dark:text-amber-400">Missing Keywords</p>
                        <div className="flex flex-wrap gap-1.5">
                          {analysis.missing_keywords.map((k) => <Badge key={k} variant="amber">{k}</Badge>)}
                        </div>
                      </div>
                    </div>
                  </Card>

                  <Card>
                    <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Readability &amp; Missing Sections</h3>
                    <div className="grid grid-cols-2 gap-2.5 text-xs">
                      <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-slate-500">Word Count</p><p className="mt-1 text-base font-bold">{analysis.grammar_and_readability.word_count}</p></div>
                      <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-slate-500">Action Verbs</p><p className="mt-1 text-base font-bold">{analysis.grammar_and_readability.action_verbs_count}</p></div>
                      <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-slate-500">Quantified Bullets</p><p className="mt-1 text-base font-bold">{analysis.grammar_and_readability.quantified_bullets_count}</p></div>
                      <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60"><p className="text-slate-500">Avg Sentence Len</p><p className="mt-1 text-base font-bold">{analysis.grammar_and_readability.avg_sentence_length} w</p></div>
                    </div>
                    {analysis.missing_sections.length > 0 && (
                      <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
                        <span className="font-semibold text-amber-600">Missing sections:</span>
                        {analysis.missing_sections.map((s) => <Badge key={s} variant="amber">{s}</Badge>)}
                      </div>
                    )}
                    <ul className="mt-3 space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
                      {analysis.grammar_and_readability.suggestions.map((s) => (
                        <li key={s} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-500" />
                          <span>{s}</span>
                        </li>
                      ))}
                    </ul>
                  </Card>
                </div>

                {/* Actionable Recommendations */}
                <Card>
                  <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Actionable Improvement Recommendations</h3>
                  <div className="space-y-3">
                    {analysis.recommendations.map((rec, idx) => (
                      <div key={idx} className="flex items-start gap-3 rounded-xl border border-slate-200/70 p-3.5 dark:border-slate-800">
                        <AlertTriangle className={`mt-0.5 h-4 w-4 shrink-0 ${rec.priority === 'high' ? 'text-rose-500' : rec.priority === 'medium' ? 'text-amber-500' : 'text-indigo-500'}`} />
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="text-sm font-semibold text-slate-900 dark:text-white">{rec.title}</p>
                            <Badge variant={rec.priority === 'high' ? 'rose' : rec.priority === 'medium' ? 'amber' : 'indigo'}>
                              {rec.priority}
                            </Badge>
                            <Badge variant="outline">{rec.category}</Badge>
                          </div>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{rec.detail}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
