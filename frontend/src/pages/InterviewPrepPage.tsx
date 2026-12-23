import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { MessageSquareCode, Play, Send, ChevronRight, ChevronLeft, Info } from 'lucide-react';
import { Badge, Button, Card, Input, Label, PageHeader, ProgressBar, Select, Textarea } from '@/components/ui/Primitives';
import { api, ApiError } from '@/services/api';
import { useUiStore } from '@/store/uiStore';
import type { InterviewEvaluation, InterviewSession } from '@/types';
import { formatDate, scoreTone } from '@/utils/cn';

const INTERVIEW_TYPES = ['Technical', 'HR', 'Behavioral', 'Coding', 'Project-Based'] as const;

export function InterviewPrepPage() {
  const queryClient = useQueryClient();
  const { pushToast } = useUiStore();

  const [role, setRole] = useState('Python Developer');
  const [experienceLevel, setExperienceLevel] = useState<'student' | 'junior' | 'mid' | 'senior'>('junior');
  const [technology, setTechnology] = useState('Python');
  const [interviewType, setInterviewType] = useState<(typeof INTERVIEW_TYPES)[number]>('Technical');
  const [difficulty, setDifficulty] = useState<'beginner' | 'intermediate' | 'advanced'>('intermediate');
  const [questionCount, setQuestionCount] = useState(5);

  const [activeSession, setActiveSession] = useState<InterviewSession | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [draftAnswer, setDraftAnswer] = useState('');

  const { data: history = [] } = useQuery({
    queryKey: ['interview-history'],
    queryFn: () => api.get<InterviewSession[]>('/interview/history'),
  });

  const startMutation = useMutation({
    mutationFn: () =>
      api.post<InterviewSession>('/interview/start', {
        role,
        experience_level: experienceLevel,
        technology: technology || undefined,
        interview_type: interviewType,
        difficulty,
        question_count: Number(questionCount),
        simulation_mode: true,
      }),
    onSuccess: (session) => {
      setActiveSession(session);
      setCurrentIdx(0);
      setDraftAnswer('');
      queryClient.invalidateQueries({ queryKey: ['interview-history'] });
      pushToast({ title: 'Mock interview started!', variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Failed to start', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const answerMutation = useMutation({
    mutationFn: (vars: { sessionId: string; questionId: string; answerText: string }) =>
      api.post<{
        question_id: string;
        evaluation: InterviewEvaluation;
        session_progress: { answered_count: number; question_count: number; average_score: number; status: string };
      }>('/interview/answer', {
        session_id: vars.sessionId,
        question_id: vars.questionId,
        answer_text: vars.answerText,
      }),
    onSuccess: (res) => {
      setActiveSession((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          answered_count: res.session_progress.answered_count,
          average_score: res.session_progress.average_score,
          status: res.session_progress.status,
          questions: prev.questions.map((q) =>
            q.id === res.question_id ? { ...q, user_answer: draftAnswer, evaluation: res.evaluation } : q
          ),
        };
      });
      queryClient.invalidateQueries({ queryKey: ['interview-history'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
      pushToast({ title: `Answer evaluated: ${res.evaluation.overall_score}/100`, variant: 'success' });
    },
    onError: (err) => pushToast({ title: 'Evaluation failed', description: err instanceof ApiError ? err.message : String(err), variant: 'error' }),
  });

  const currentQuestion = activeSession?.questions[currentIdx];

  return (
    <div>
      <PageHeader
        title="AI Interview Preparation"
        subtitle="Simulate Technical, HR, Behavioral, Coding, and Project-Based interviews one question at a time with structured multi-dimension coaching feedback."
      />

      <div className="mb-6 flex items-start gap-2.5 rounded-2xl border border-indigo-200/80 bg-indigo-50/70 p-4 text-xs text-indigo-800 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-200">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <p>
          Evaluations are structured practice estimates across technical accuracy, completeness, clarity, communication, and practical understanding—never guaranteed hiring outcomes.
        </p>
      </div>

      {/* Session Builder */}
      <Card className="mb-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6 lg:items-end">
          <div>
            <Label>Job Role</Label>
            <Input value={role} onChange={(e) => setRole(e.target.value)} />
          </div>
          <div>
            <Label>Technology</Label>
            <Input value={technology} onChange={(e) => setTechnology(e.target.value)} placeholder="Python, React…" />
          </div>
          <div>
            <Label>Interview Type</Label>
            <Select value={interviewType} onChange={(e) => setInterviewType(e.target.value as (typeof INTERVIEW_TYPES)[number])}>
              {INTERVIEW_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </Select>
          </div>
          <div>
            <Label>Level</Label>
            <Select value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value as typeof experienceLevel)}>
              <option value="student">Student / Fresher</option>
              <option value="junior">Junior</option>
              <option value="mid">Mid-level</option>
              <option value="senior">Senior</option>
            </Select>
          </div>
          <div>
            <Label>Difficulty &amp; Count</Label>
            <div className="flex gap-2">
              <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value as typeof difficulty)}>
                <option value="beginner">Easy</option>
                <option value="intermediate">Mid</option>
                <option value="advanced">Hard</option>
              </Select>
              <Input type="number" min={1} max={10} className="w-16" value={questionCount} onChange={(e) => setQuestionCount(Number(e.target.value))} />
            </div>
          </div>
          <Button loading={startMutation.isPending} onClick={() => startMutation.mutate()}>
            <Play className="h-4 w-4" /> Start Simulation
          </Button>
        </div>
      </Card>

      {/* Active Simulator */}
      {activeSession && currentQuestion && (
        <Card className="mb-6 border-indigo-300/80 dark:border-indigo-500/40">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="indigo">{activeSession.interview_type}</Badge>
              <Badge variant="violet">{currentQuestion.topic}</Badge>
              <Badge variant="outline">
                Question {currentIdx + 1} of {activeSession.questions.length}
              </Badge>
            </div>
            <div className="text-xs font-semibold text-slate-500">
              Session Avg: <span className="text-indigo-600 dark:text-indigo-400">{activeSession.average_score}/100</span>
            </div>
          </div>

          <ProgressBar value={((currentIdx + 1) / activeSession.questions.length) * 100} className="mb-5" />

          <h2 className="font-display text-lg font-bold leading-snug text-slate-900 sm:text-xl dark:text-white">
            {currentQuestion.question_text}
          </h2>

          {!currentQuestion.evaluation ? (
            <div className="mt-5 space-y-3">
              <Textarea
                rows={6}
                value={draftAnswer}
                onChange={(e) => setDraftAnswer(e.target.value)}
                placeholder="Type your interview answer clearly. Include core concepts, tradeoffs, and a practical example…"
              />
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-400">{draftAnswer.trim().split(/\s+/).filter(Boolean).length} words</span>
                <Button
                  loading={answerMutation.isPending}
                  disabled={draftAnswer.trim().length < 10}
                  onClick={() =>
                    answerMutation.mutate({
                      sessionId: activeSession.id,
                      questionId: currentQuestion.id,
                      answerText: draftAnswer,
                    })
                  }
                >
                  <Send className="h-4 w-4" /> Evaluate Answer
                </Button>
              </div>
            </div>
          ) : (
            <div className="mt-5 space-y-4">
              <div className="rounded-xl bg-slate-50 p-4 text-sm text-slate-700 dark:bg-slate-900/60 dark:text-slate-300">
                <p className="mb-1 text-xs font-semibold text-slate-500">Your Submitted Answer</p>
                <p>{currentQuestion.user_answer}</p>
              </div>

              <div className="grid gap-4 md:grid-cols-12">
                <div className="rounded-xl border border-slate-200/80 p-4 md:col-span-4 dark:border-slate-800">
                  <p className="text-xs text-slate-500">Overall Coaching Score</p>
                  <p className="mt-1 font-display text-4xl font-extrabold text-slate-900 dark:text-white">
                    {currentQuestion.evaluation.overall_score}
                  </p>
                  <Badge className={`mt-2 ${scoreTone(currentQuestion.evaluation.overall_score).bg}`}>
                    {scoreTone(currentQuestion.evaluation.overall_score).label}
                  </Badge>
                </div>
                <div className="grid gap-2.5 sm:grid-cols-2 md:col-span-8">
                  {Object.entries(currentQuestion.evaluation.dimensions).map(([k, val]) => (
                    <div key={k} className="rounded-xl border border-slate-200/70 p-2.5 text-xs dark:border-slate-800">
                      <div className="mb-1 flex justify-between capitalize">
                        <span>{k.replace(/_/g, ' ')}</span>
                        <span className="font-bold text-indigo-500">{val}</span>
                      </div>
                      <ProgressBar value={val} />
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2 text-xs">
                <div className="rounded-xl bg-emerald-50/60 p-3.5 dark:bg-emerald-500/10">
                  <p className="mb-1.5 font-semibold text-emerald-700 dark:text-emerald-300">Concepts Covered</p>
                  <div className="flex flex-wrap gap-1.5">
                    {currentQuestion.evaluation.matched_concepts.length
                      ? currentQuestion.evaluation.matched_concepts.map((c) => <Badge key={c} variant="emerald">{c}</Badge>)
                      : <span className="text-slate-500">None explicitly detected</span>}
                  </div>
                </div>
                <div className="rounded-xl bg-amber-50/60 p-3.5 dark:bg-amber-500/10">
                  <p className="mb-1.5 font-semibold text-amber-700 dark:text-amber-300">Missing Concepts to Include</p>
                  <div className="flex flex-wrap gap-1.5">
                    {currentQuestion.evaluation.missing_concepts.length
                      ? currentQuestion.evaluation.missing_concepts.map((c) => <Badge key={c} variant="amber">{c}</Badge>)
                      : <span className="text-emerald-600">Strong concept coverage!</span>}
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-indigo-200/70 bg-indigo-50/40 p-4 text-xs dark:border-indigo-500/20 dark:bg-indigo-500/5">
                <p className="font-semibold text-indigo-700 dark:text-indigo-300">Coaching Feedback</p>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700 dark:text-slate-300">
                  {currentQuestion.evaluation.feedback.map((f) => <li key={f}>{f}</li>)}
                </ul>
                <p className="mt-3 font-semibold text-slate-800 dark:text-white">Reference Model Answer</p>
                <p className="mt-1 leading-relaxed text-slate-600 dark:text-slate-300">
                  {currentQuestion.evaluation.suggested_answer}
                </p>
              </div>
            </div>
          )}

          <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 dark:border-slate-800">
            <Button
              variant="outline"
              size="sm"
              disabled={currentIdx === 0}
              onClick={() => {
                setCurrentIdx((i) => i - 1);
                setDraftAnswer('');
              }}
            >
              <ChevronLeft className="h-4 w-4" /> Previous
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={currentIdx >= activeSession.questions.length - 1}
              onClick={() => {
                setCurrentIdx((i) => i + 1);
                setDraftAnswer('');
              }}
            >
              Next Question <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </Card>
      )}

      {/* History */}
      <Card>
        <h3 className="mb-4 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
          <MessageSquareCode className="h-4 w-4 text-indigo-500" /> Interview History
        </h3>
        {history.length ? (
          <div className="grid gap-3 md:grid-cols-2">
            {history.map((s) => (
              <button
                key={s.id}
                onClick={() => {
                  setActiveSession(s);
                  setCurrentIdx(0);
                  setDraftAnswer('');
                }}
                className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-slate-200/70 p-3.5 text-left transition hover:border-indigo-300 dark:border-slate-800 dark:hover:border-indigo-500/40"
              >
                <div>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">{s.role}</p>
                  <p className="text-xs text-slate-500">
                    {s.interview_type} • {s.answered_count}/{s.question_count} answered • {formatDate(s.created_at)}
                  </p>
                </div>
                <Badge variant={s.average_score >= 70 ? 'emerald' : 'indigo'}>{s.average_score}/100</Badge>
              </button>
            ))}
          </div>
        ) : (
          <p className="py-6 text-center text-sm text-slate-500">No interview sessions completed yet.</p>
        )}
      </Card>
    </div>
  );
}
