import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ShieldCheck, Info, CheckCircle2 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from 'recharts';
import { Badge, Button, Card, Input, Label, PageHeader, ProgressBar, Select, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { AtsAnalysis, ResumeRecord } from '@/types';
import { formatDate, scoreTone } from '@/utils/cn';

export function AtsCheckerPage() {
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const { pushToast } = useUiStore();

  const [resumeId, setResumeId] = useState('');
  const [resumeText, setResumeText] = useState('');
  const [targetRole, setTargetRole] = useState('');
  const [jobDescription, setJobDescription] = useState(searchParams.get('jd') || '');
  const [latestResult, setLatestResult] = useState<AtsAnalysis | null>(null);

  useEffect(() => {
    const prefillRole = searchParams.get('role');
    if (prefillRole) setTargetRole(prefillRole);
  }, [searchParams]);

  const { data: resumes = [] } = useQuery({
    queryKey: ['resumes'],
    queryFn: () => api.get<ResumeRecord[]>('/resume'),
  });

  const { data: history = [] } = useQuery({
    queryKey: ['ats-history'],
    queryFn: () => api.get<AtsAnalysis[]>('/ats/history'),
  });

  const analyzeMutation = useMutation({
    mutationFn: () =>
      api.post<AtsAnalysis>('/ats/analyze', {
        resume_id: resumeId || undefined,
        resume_text: !resumeId ? resumeText : undefined,
        job_description: jobDescription,
        target_role: targetRole || undefined,
      }),
    onSuccess: (res) => {
      setLatestResult(res);
      queryClient.invalidateQueries({ queryKey: ['ats-history'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: `ATS Check Complete: ${res.ats_score}%`, variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'ATS check failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const result = latestResult || history[0] || null;
  const tone = scoreTone(result?.ats_score ?? 0);

  return (
    <div>
      <PageHeader
        title="ATS Compatibility Checker"
        subtitle="Compare your resume against any job description across keywords, technical skills, experience, education, title relevance, certifications, and readability."
      />

      <div className="mb-6 flex items-start gap-2.5 rounded-2xl border border-blue-200/80 bg-blue-50/70 p-4 text-xs text-blue-800 dark:border-blue-500/30 dark:bg-blue-500/10 dark:text-blue-200">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <p>
          <strong>Important transparency note:</strong> CareerIQ&apos;s ATS score is a deterministic analytical estimate. It does not claim or guarantee compatibility with any proprietary third-party ATS platform.
        </p>
      </div>

      <Card className="mb-6">
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3">
            <div>
              <Label>Saved Resume (optional — or paste text below)</Label>
              <Select value={resumeId} onChange={(e) => setResumeId(e.target.value)}>
                <option value="">Paste resume text manually</option>
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>{r.version_label} ({r.filename})</option>
                ))}
              </Select>
            </div>
            {!resumeId && (
              <div>
                <Label>Paste Resume Text</Label>
                <Textarea
                  rows={7}
                  value={resumeText}
                  onChange={(e) => setResumeText(e.target.value)}
                  placeholder="Paste your plain resume text here (skills, experience, projects, education)…"
                />
              </div>
            )}
            <div>
              <Label>Target Job Role</Label>
              <Input value={targetRole} onChange={(e) => setTargetRole(e.target.value)} placeholder="e.g., Full Stack Developer" />
            </div>
          </div>

          <div className="flex flex-col space-y-3">
            <div className="flex-1">
              <Label>Job Description</Label>
              <Textarea
                rows={resumeId ? 6 : 10}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the complete job description requirements and responsibilities here…"
              />
            </div>
            <Button
              loading={analyzeMutation.isPending}
              disabled={jobDescription.trim().length < 30 || (!resumeId && resumeText.trim().length < 30)}
              onClick={() => analyzeMutation.mutate()}
            >
              <ShieldCheck className="h-4 w-4" /> Check ATS Alignment
            </Button>
          </div>
        </div>
      </Card>

      {result && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-4">
              <Badge variant="outline" className="mb-2">{result.target_role}</Badge>
              <p className="text-xs font-medium text-slate-500">ATS Compatibility Estimate</p>
              <div className="mt-2 flex items-baseline gap-2.5">
                <span className="font-display text-5xl font-extrabold text-slate-900 dark:text-white">
                  {result.ats_score}
                </span>
                <span className="text-lg text-slate-400">/ 100</span>
              </div>
              <Badge className={`mt-3 ${tone.bg}`}>{tone.label}</Badge>
              <div className="mt-5 space-y-2.5 border-t border-slate-100 pt-4 text-xs dark:border-slate-800">
                <div className="flex justify-between">
                  <span className="text-slate-500">Required Experience</span>
                  <span className="font-semibold">{result.experience_analysis.required_years}+ yrs</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Detected Experience</span>
                  <span className="font-semibold">{result.experience_analysis.candidate_years} yrs</span>
                </div>
              </div>
            </Card>

            <Card className="lg:col-span-8">
              <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Resume vs Job Requirements</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.skill_comparison_chart}>
                    <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#94a3b8' }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="matched" name="Matched" fill="#10b981" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="missing" name="Missing" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <Card>
            <h3 className="mb-4 text-sm font-bold text-slate-900 dark:text-white">Weighted Breakdown</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {result.breakdown.map((b) => (
                <div key={b.criterion} className="rounded-xl border border-slate-200/70 p-3 dark:border-slate-800">
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="font-semibold">{b.criterion}</span>
                    <span className="text-indigo-500">{b.score}/{b.max_score}</span>
                  </div>
                  <ProgressBar value={b.percentage} />
                </div>
              ))}
            </div>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Skills Alignment</h3>
              <p className="mb-1.5 text-xs font-semibold text-emerald-600">Matching Technical Skills ({result.matching_skills.length})</p>
              <div className="mb-3 flex flex-wrap gap-1.5">
                {result.matching_skills.length ? result.matching_skills.map((s) => <Badge key={s} variant="emerald">{s}</Badge>) : <span className="text-xs text-slate-400">None</span>}
              </div>
              <p className="mb-1.5 text-xs font-semibold text-rose-600">Missing Technical Skills ({result.missing_skills.length})</p>
              <div className="flex flex-wrap gap-1.5">
                {result.missing_skills.length ? result.missing_skills.map((s) => <Badge key={s} variant="rose">{s}</Badge>) : <span className="text-xs text-emerald-500">All detected job skills matched!</span>}
              </div>
            </Card>

            <Card>
              <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Keyword Alignment</h3>
              <p className="mb-1.5 text-xs font-semibold text-emerald-600">Matched Keywords ({result.matched_keywords.length})</p>
              <div className="mb-3 flex flex-wrap gap-1.5">
                {result.matched_keywords.slice(0, 14).map((k) => <Badge key={k} variant="indigo">{k}</Badge>)}
              </div>
              <p className="mb-1.5 text-xs font-semibold text-amber-600">Missing Keywords ({result.missing_keywords.length})</p>
              <div className="flex flex-wrap gap-1.5">
                {result.missing_keywords.slice(0, 14).map((k) => <Badge key={k} variant="amber">{k}</Badge>)}
              </div>
            </Card>
          </div>

          <Card>
            <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Optimization Recommendations</h3>
            <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
              {result.recommendations.map((rec) => (
                <li key={rec} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-indigo-500" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </Card>

          {history.length > 1 && (
            <Card>
              <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">Recent ATS History</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-4">Target Role</th>
                      <th className="py-2 pr-4">Resume</th>
                      <th className="py-2 pr-4">Score</th>
                      <th className="py-2">Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.slice(0, 8).map((h) => (
                      <tr
                        key={h.id}
                        onClick={() => setLatestResult(h)}
                        className="cursor-pointer border-b border-slate-100 hover:bg-slate-50 dark:border-slate-800/60 dark:hover:bg-slate-800/40"
                      >
                        <td className="py-2.5 pr-4 font-medium">{h.target_role}</td>
                        <td className="py-2.5 pr-4 text-slate-500">{h.resume_label}</td>
                        <td className="py-2.5 pr-4"><Badge variant="indigo">{h.ats_score}%</Badge></td>
                        <td className="py-2.5 text-slate-400">{formatDate(h.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
