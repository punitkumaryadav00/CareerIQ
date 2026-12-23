import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Circle, ExternalLink, Map, Sparkles, Trash2 } from 'lucide-react';
import { Badge, Button, Card, EmptyState, Input, Label, PageHeader, ProgressBar, Select } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useAuthStore } from '@/store/authStore';
import { useUiStore } from '@/store/uiStore';
import type { LearningRoadmap } from '@/types';

export function RoadmapPage() {
  const [searchParams] = useSearchParams();
  const { user } = useAuthStore();
  const { pushToast } = useUiStore();
  const queryClient = useQueryClient();

  const [targetRole, setTargetRole] = useState(searchParams.get('role') || user?.preferred_job_roles?.[0] || 'Full Stack Developer');
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [durationWeeks, setDurationWeeks] = useState(6);
  const [customSkills, setCustomSkills] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: roadmaps = [] } = useQuery({
    queryKey: ['roadmaps'],
    queryFn: () => api.get<LearningRoadmap[]>('/roadmap'),
  });

  const { data: roles = ['Full Stack Developer', 'Frontend Developer', 'Backend Developer', 'Python Developer', 'Data Scientist', 'Machine Learning Engineer', 'DevOps Engineer', 'Cloud Engineer'] } = useQuery({
    queryKey: ['supported-roles'],
    queryFn: () => api.get<string[]>('/skills/roles'),
  });

  const active = roadmaps.find((r) => r.id === selectedId) || roadmaps[0] || null;

  const generateMutation = useMutation({
    mutationFn: () =>
      api.post<LearningRoadmap>('/roadmap/generate', {
        target_role: targetRole,
        weekly_hours: Number(weeklyHours),
        duration_weeks: Number(durationWeeks),
        skill_gap_id: searchParams.get('gapId') || undefined,
        missing_skills: customSkills.trim()
          ? customSkills.split(',').map((s) => s.trim()).filter(Boolean)
          : undefined,
        experience_level: user?.user_category || 'student',
      }),
    onSuccess: (created) => {
      setSelectedId(created.id);
      queryClient.invalidateQueries({ queryKey: ['roadmaps'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: 'Personalized roadmap created!', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Generation failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const toggleLessonMutation = useMutation({
    mutationFn: (vars: { roadmapId: string; milestoneId: string; lessonId: string; completed: boolean }) =>
      api.patch<LearningRoadmap>(`/roadmap/${vars.roadmapId}/progress`, {
        milestone_id: vars.milestoneId,
        lesson_id: vars.lessonId,
        completed: vars.completed,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roadmaps'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/roadmap/${id}`),
    onSuccess: () => {
      setSelectedId(null);
      queryClient.invalidateQueries({ queryKey: ['roadmaps'] });
      pushToast({ title: 'Roadmap removed', variant: 'info' });
    },
  });

  return (
    <div>
      <PageHeader
        title="Personalized Learning Roadmap"
        subtitle="Turn skill gaps into actionable weekly milestones with official learning documentation, hands-on projects, and live progress tracking."
      />

      <Card className="mb-6">
        <div className="grid gap-4 md:grid-cols-12 md:items-end">
          <div className="md:col-span-3">
            <Label>Target Role</Label>
            <Select value={targetRole} onChange={(e) => setTargetRole(e.target.value)}>
              {roles.map((r) => <option key={r} value={r}>{r}</option>)}
            </Select>
          </div>
          <div className="md:col-span-2">
            <Label>Duration (weeks)</Label>
            <Input type="number" min={2} max={16} value={durationWeeks} onChange={(e) => setDurationWeeks(Number(e.target.value))} />
          </div>
          <div className="md:col-span-2">
            <Label>Hours / week</Label>
            <Input type="number" min={2} max={40} value={weeklyHours} onChange={(e) => setWeeklyHours(Number(e.target.value))} />
          </div>
          <div className="md:col-span-3">
            <Label>Focus Skills (optional)</Label>
            <Input value={customSkills} onChange={(e) => setCustomSkills(e.target.value)} placeholder="Auto from latest gap analysis" />
          </div>
          <div className="md:col-span-2">
            <Button className="w-full" loading={generateMutation.isPending} onClick={() => generateMutation.mutate()}>
              <Sparkles className="h-4 w-4" /> Generate
            </Button>
          </div>
        </div>
      </Card>

      {!active ? (
        <EmptyState
          icon={Map}
          title="No learning roadmaps yet"
          description="Generate a customized week-by-week study roadmap above—it automatically pulls missing skills from your latest skill gap analysis."
        />
      ) : (
        <div className="space-y-6">
          {/* Switcher */}
          {roadmaps.length > 1 && (
            <div className="flex flex-wrap gap-2">
              {roadmaps.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelectedId(r.id)}
                  className={`cursor-pointer rounded-xl border px-3.5 py-2 text-xs font-medium transition ${
                    r.id === active.id
                      ? 'border-indigo-500 bg-indigo-50 text-indigo-700 dark:border-indigo-400 dark:bg-indigo-500/15 dark:text-indigo-300'
                      : 'border-slate-200 bg-white text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
                  }`}
                >
                  {r.target_role} • {r.progress_percent}%
                </button>
              ))}
            </div>
          )}

          {/* Active Roadmap Overview */}
          <Card>
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-display text-xl font-bold text-slate-900 dark:text-white">{active.target_role} Roadmap</h2>
                  <Badge variant="violet">{active.duration_weeks} Weeks</Badge>
                  <Badge variant="outline">{active.weekly_hours} hrs/week</Badge>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {active.completed_lessons} of {active.total_lessons} lessons completed ({active.progress_percent}%)
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={() => deleteMutation.mutate(active.id)}>
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </Button>
            </div>
            <ProgressBar value={active.progress_percent} className="mt-4 h-2.5" />
          </Card>

          {/* Milestones */}
          <div className="space-y-4">
            {active.milestones.map((ms) => (
              <Card key={ms.id} className={ms.completed ? 'border-emerald-300/70 dark:border-emerald-500/30' : ''}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={ms.completed ? 'emerald' : 'indigo'}>
                        {ms.completed ? 'Completed' : `Week ${ms.week}`}
                      </Badge>
                      <Badge variant="outline">{ms.difficulty}</Badge>
                      <span className="text-xs text-slate-400">~{ms.estimated_hours} hrs</span>
                    </div>
                    <h3 className="mt-2 text-base font-bold text-slate-900 dark:text-white">{ms.title}</h3>
                    <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{ms.objective}</p>
                  </div>
                </div>

                {/* Lessons */}
                <div className="mt-4 space-y-2">
                  {ms.lessons.map((lesson) => (
                    <button
                      key={lesson.id}
                      onClick={() =>
                        toggleLessonMutation.mutate({
                          roadmapId: active.id,
                          milestoneId: ms.id,
                          lessonId: lesson.id,
                          completed: !lesson.completed,
                        })
                      }
                      className="flex w-full cursor-pointer items-center justify-between gap-3 rounded-xl border border-slate-200/70 px-3.5 py-2.5 text-left text-sm transition hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                    >
                      <div className="flex items-center gap-2.5">
                        {lesson.completed ? (
                          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
                        ) : (
                          <Circle className="h-4 w-4 shrink-0 text-slate-300 dark:text-slate-600" />
                        )}
                        <span className={lesson.completed ? 'text-slate-400 line-through' : 'text-slate-800 dark:text-slate-200'}>
                          {lesson.title}
                        </span>
                      </div>
                      <span className="shrink-0 text-xs text-slate-400">{lesson.estimated_hours}h</span>
                    </button>
                  ))}
                </div>

                {/* Project & Verified Docs */}
                <div className="mt-4 grid gap-3 border-t border-slate-100 pt-4 text-xs md:grid-cols-2 dark:border-slate-800">
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60">
                    <p className="font-semibold text-slate-700 dark:text-slate-200">Practical Milestone Project</p>
                    <p className="mt-1 text-slate-600 dark:text-slate-400">{ms.practical_project}</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/60">
                    <p className="font-semibold text-slate-700 dark:text-slate-200">Recommended Learning Resources</p>
                    <div className="mt-1.5 flex flex-wrap gap-2">
                      {ms.resources.map((res) => (
                        <a
                          key={res.url}
                          href={res.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-medium text-indigo-600 shadow-sm hover:underline dark:bg-[#0c1222] dark:text-indigo-400"
                        >
                          {res.title} <ExternalLink className="h-3 w-3" />
                        </a>
                      ))}
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
