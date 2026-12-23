import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  FileSearch,
  ShieldCheck,
  Sparkles,
  Target,
  Map,
  MessageSquareCode,
  KanbanSquare,
  Check,
  ChevronDown,
  Cpu,
  Layers,
  TrendingUp,
} from 'lucide-react';
import { useState } from 'react';
import { Logo } from '@/components/brand/Logo';
import { Badge, Button, Card } from '@/components/ui/Primitives';

const FEATURES = [
  {
    icon: FileSearch,
    title: 'AI Resume Analyzer',
    description: 'Upload PDF or DOCX resumes and receive a transparent 7-criteria score out of 100, grammar feedback, and version comparisons.',
  },
  {
    icon: ShieldCheck,
    title: 'ATS Compatibility Checker',
    description: 'Compare your resume directly against any job description to surface matched skills, missing keywords, and structural gaps.',
  },
  {
    icon: Sparkles,
    title: 'Semantic Job Matching',
    description: 'Go beyond brittle keywords with vector embeddings, cosine similarity, and configurable weights for skills, experience, and preferences.',
  },
  {
    icon: Target,
    title: 'Skill Gap Analyzer',
    description: 'Benchmark your existing and transferable skills against target roles with priority rankings and visual coverage charts.',
  },
  {
    icon: Map,
    title: 'Personalized Roadmaps',
    description: 'Generate week-by-week learning plans with verified official documentation links, capstone projects, and progress tracking.',
  },
  {
    icon: MessageSquareCode,
    title: 'AI Interview Simulator',
    description: 'Practice Technical, HR, Behavioral, Coding, and Project-Based interviews one question at a time with structured rubric feedback.',
  },
];

const STEPS = [
  { step: '01', title: 'Build Your Profile & Upload Resume', desc: 'Choose Student/Fresher or Experienced mode, upload your PDF/DOCX resume, and extract structured skills automatically.' },
  { step: '02', title: 'Analyze, Check ATS & Match Jobs', desc: 'Run transparent scoring rubrics, inspect ATS keyword gaps, and rank opportunities via semantic vector embeddings.' },
  { step: '03', title: 'Close Gaps & Prepare to Land Offers', desc: 'Follow your personalized weekly roadmap, rehearse mock interviews, and track every application from saved to selected.' },
];

const SAMPLE_TESTIMONIALS = [
  {
    name: 'Priya N. (Sample Testimonial)',
    role: 'CS Graduate • Sample Content',
    quote: 'The transparent rubric showed me exactly why my projects section was losing points and turned my missing Node.js skills into a 4-week study plan.',
  },
  {
    name: 'Daniel R. (Sample Testimonial)',
    role: 'Backend Engineer • Sample Content',
    quote: 'Semantic job matching surfaced Python and FastAPI roles that matched my actual architecture work—not just jobs repeating one buzzword.',
  },
  {
    name: 'Maya L. (Sample Testimonial)',
    role: 'Career Switcher • Sample Content',
    quote: 'Practicing project-based interview questions one at a time highlighted missing tradeoff explanations before my real panel rounds.',
  },
];

const FAQS = [
  {
    q: 'Are CareerIQ resume and ATS scores arbitrary or guaranteed?',
    a: 'No. Every score uses a documented, weighted rubric covering skills, keywords, experience, education, structure, quantified impact, and readability. ATS checks are analytical estimates—they do not guarantee acceptance by any third-party ATS.',
  },
  {
    q: 'How does semantic job matching work?',
    a: 'CareerIQ supports Sentence Transformers (all-MiniLM-L6-v2) with cached MongoDB embeddings and cosine similarity, plus a deterministic local semantic vector fallback when running offline without GPU/PyTorch weights.',
  },
  {
    q: 'Is my resume sent to external AI APIs?',
    a: 'Never without your explicit consent. CareerIQ defaults to local NLP and rubric evaluation, and external LLM providers (Gemini or OpenAI) only execute when configured and opted into in Settings.',
  },
  {
    q: 'Are the jobs shown in local demos real live vacancies?',
    a: 'No. Demo listings are explicitly labeled [Sample Demo] with no invented application links. Administrators can also connect authorized APIs like Remotive, Arbeitnow, or Adzuna for live ingestion.',
  },
];

export function LandingPage() {
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="overflow-hidden">
      {/* Hero */}
      <section className="ciq-grid-bg relative border-b border-slate-200/70 pt-16 pb-20 sm:pt-24 sm:pb-28 dark:border-slate-800/70">
        <div className="pointer-events-none absolute inset-x-0 top-0 -z-0 h-[420px] bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.18),transparent_70%)] dark:bg-[radial-gradient(ellipse_at_top,rgba(99,102,241,0.28),transparent_70%)]" />
        <div className="relative z-10 mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="mx-auto max-w-3xl text-center"
          >
            <Badge variant="indigo" className="mb-5 px-3 py-1">
              <Sparkles className="h-3.5 w-3.5" /> Explainable AI Career Intelligence Platform
            </Badge>
            <h1 className="font-display text-4xl font-extrabold tracking-tight text-slate-900 sm:text-6xl dark:text-white">
              Turn your resume into{' '}
              <span className="ciq-gradient-text">career momentum</span>
            </h1>
            <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg dark:text-slate-300">
              Analyze resumes with transparent scoring, check ATS alignment, discover roles via
              semantic vector embeddings, close skill gaps with guided roadmaps, and practice
              role-specific interviews — all in one modern SaaS workspace.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <Link to="/register">
                <Button size="lg">
                  Start Free Workspace <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/login">
                <Button size="lg" variant="outline">
                  Explore Demo Account
                </Button>
              </Link>
            </div>
            <p className="mt-4 text-xs text-slate-500 dark:text-slate-400">
              Local-first NLP &amp; transparent scoring • MongoDB Atlas ready • Privacy-first AI consent
            </p>
          </motion.div>

          {/* Realistic Product UI Preview */}
          <motion.div
            initial={{ opacity: 0, y: 28 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.12 }}
            className="mx-auto mt-14 max-w-5xl"
          >
            <div className="overflow-hidden rounded-3xl border border-slate-200/80 bg-white p-2 shadow-2xl shadow-indigo-900/10 dark:border-slate-800 dark:bg-[#0c1222]">
              <div className="flex items-center gap-2 border-b border-slate-200/70 px-4 py-2.5 dark:border-slate-800/80">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                <span className="ml-3 text-xs font-medium text-slate-400">
                  Illustrative Preview • CareerIQ Intelligence Dashboard
                </span>
              </div>
              <div className="grid gap-4 p-5 md:grid-cols-3">
                <div className="rounded-2xl border border-slate-200/70 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900/60">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Resume Quality Rubric</p>
                  <p className="mt-1 font-display text-3xl font-bold text-slate-900 dark:text-white">84<span className="text-base font-normal text-slate-400">/100</span></p>
                  <div className="mt-3 space-y-2 text-xs">
                    {[
                      ['Technical Skills', 90],
                      ['Projects & Impact', 82],
                      ['Structure', 88],
                    ].map(([lbl, pct]) => (
                      <div key={String(lbl)}>
                        <div className="mb-1 flex justify-between text-slate-600 dark:text-slate-300">
                          <span>{lbl}</span>
                          <span>{pct}%</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800">
                          <div className="h-1.5 rounded-full bg-gradient-to-r from-indigo-500 to-violet-500" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-2xl border border-slate-200/70 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900/60">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Semantic Match Engine</p>
                  <div className="mt-3 space-y-2.5">
                    {[
                      ['Full Stack Developer', '89%', 'Semantic + Skills'],
                      ['Python Backend Engineer', '81%', 'FastAPI + SQL'],
                      ['Applied NLP Engineer', '74%', 'Embeddings'],
                    ].map(([title, score, tag]) => (
                      <div key={title} className="flex items-center justify-between rounded-xl bg-white p-2.5 shadow-sm dark:bg-[#0c1222]">
                        <div>
                          <p className="text-xs font-semibold text-slate-900 dark:text-white">{title}</p>
                          <p className="text-[11px] text-slate-500">{tag}</p>
                        </div>
                        <Badge variant="emerald">{score}</Badge>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-2xl border border-slate-200/70 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-900/60">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Weighted Scoring Architecture</p>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                    {[
                      { label: 'Semantic', weight: '35%', Icon: Cpu },
                      { label: 'Skills', weight: '30%', Icon: Layers },
                      { label: 'Experience', weight: '15%', Icon: TrendingUp },
                      { label: 'Edu & Prefs', weight: '20%', Icon: KanbanSquare },
                    ].map(({ label, weight, Icon }) => (
                      <div key={label} className="rounded-xl bg-white p-2.5 dark:bg-[#0c1222]">
                        <Icon className="h-4 w-4 text-indigo-500" />
                        <p className="mt-1.5 font-semibold text-slate-900 dark:text-white">{weight}</p>
                        <p className="text-[11px] text-slate-500">{label}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto mb-12 max-w-2xl text-center">
          <Badge variant="violet" className="mb-3">Platform Modules</Badge>
          <h2 className="font-display text-3xl font-bold text-slate-900 sm:text-4xl dark:text-white">
            Every career intelligence workflow, connected
          </h2>
          <p className="mt-3 text-slate-600 dark:text-slate-400">
            No disconnected demos. Every module writes to MongoDB and powers your live analytics dashboard.
          </p>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <Card key={feat.title} className="group hover:border-indigo-300 dark:hover:border-indigo-500/40">
                <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-50 to-violet-50 text-indigo-600 transition group-hover:scale-105 dark:from-indigo-500/15 dark:to-violet-500/15 dark:text-indigo-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">{feat.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">
                  {feat.description}
                </p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="border-y border-slate-200/70 bg-white py-20 dark:border-slate-800/70 dark:bg-[#0a0f1d]">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto mb-12 max-w-2xl text-center">
            <Badge variant="indigo" className="mb-3">Workflow</Badge>
            <h2 className="font-display text-3xl font-bold text-slate-900 sm:text-4xl dark:text-white">
              How CareerIQ works
            </h2>
          </div>
          <div className="grid gap-6 md:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.step} className="rounded-2xl border border-slate-200/70 bg-slate-50/70 p-6 dark:border-slate-800 dark:bg-[#0c1222]">
                <span className="font-display text-3xl font-extrabold ciq-gradient-text">{s.step}</span>
                <h3 className="mt-3 text-lg font-bold text-slate-900 dark:text-white">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Sample Testimonials */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto mb-12 max-w-2xl text-center">
          <Badge variant="amber" className="mb-3">Sample Testimonials (Placeholder Content)</Badge>
          <h2 className="font-display text-3xl font-bold text-slate-900 dark:text-white">
            Designed for students &amp; experienced professionals
          </h2>
          <p className="mt-2 text-xs text-slate-500">
            The quotes below are illustrative sample content for demonstration purposes until replaced with verified customer reviews.
          </p>
        </div>
        <div className="grid gap-5 md:grid-cols-3">
          {SAMPLE_TESTIMONIALS.map((t) => (
            <Card key={t.name}>
              <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">&ldquo;{t.quote}&rdquo;</p>
              <div className="mt-5 border-t border-slate-100 pt-4 dark:border-slate-800">
                <p className="text-sm font-semibold text-slate-900 dark:text-white">{t.name}</p>
                <p className="text-xs text-slate-500">{t.role}</p>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="border-y border-slate-200/70 bg-white py-20 dark:border-slate-800/70 dark:bg-[#0a0f1d]">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto mb-12 max-w-xl text-center">
            <Badge variant="indigo" className="mb-3">Pricing</Badge>
            <h2 className="font-display text-3xl font-bold text-slate-900 dark:text-white">Simple, transparent plans</h2>
          </div>
          <div className="grid gap-6 md:grid-cols-3">
            {[
              { name: 'Starter', price: '$0', desc: 'Students & exploration', items: ['Resume parsing & rubric score', 'ATS checker (unlimited local)', 'Sample & public job search', 'Application tracker'] },
              { name: 'Pro', price: '$19', desc: 'Active job seekers', featured: true, items: ['Multi-version resume comparisons', 'Full semantic match weights', 'Weekly roadmaps & progress sync', 'All 5 interview simulation modes'] },
              { name: 'Campus / Team', price: '$49', desc: 'Bootcamps & career cells', items: ['Admin analytics & RBAC', 'Custom job curation & sync', 'Cohort skill-gap reporting', 'MongoDB Atlas deployment guide'] },
            ].map((plan) => (
              <Card
                key={plan.name}
                className={plan.featured ? 'relative border-indigo-500 ring-2 ring-indigo-500/20 dark:border-indigo-500/70' : ''}
              >
                {plan.featured && (
                  <Badge variant="indigo" className="mb-3">Most Popular (Illustrative)</Badge>
                )}
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">{plan.name}</h3>
                <p className="text-xs text-slate-500">{plan.desc}</p>
                <p className="mt-4 font-display text-4xl font-extrabold text-slate-900 dark:text-white">
                  {plan.price}
                  <span className="text-sm font-normal text-slate-400">/mo</span>
                </p>
                <ul className="mt-5 space-y-2.5 text-sm text-slate-600 dark:text-slate-300">
                  {plan.items.map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
                <Link to="/register" className="mt-6 block">
                  <Button variant={plan.featured ? 'primary' : 'outline'} className="w-full">
                    Get Started
                  </Button>
                </Link>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="mx-auto max-w-3xl px-4 py-20 sm:px-6 lg:px-8">
        <h2 className="mb-8 text-center font-display text-3xl font-bold text-slate-900 dark:text-white">
          Frequently asked questions
        </h2>
        <div className="space-y-3">
          {FAQS.map((item, idx) => (
            <Card key={item.q} className="p-0 overflow-hidden">
              <button
                onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                className="flex w-full cursor-pointer items-center justify-between px-5 py-4 text-left text-sm font-semibold text-slate-900 dark:text-white"
              >
                <span>{item.q}</span>
                <ChevronDown className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${openFaq === idx ? 'rotate-180' : ''}`} />
              </button>
              {openFaq === idx && (
                <div className="border-t border-slate-100 px-5 py-3.5 text-sm leading-relaxed text-slate-600 dark:border-slate-800 dark:text-slate-400">
                  {item.a}
                </div>
              )}
            </Card>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200/70 bg-white py-10 dark:border-slate-800/70 dark:bg-[#0a0f1d]">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <Logo />
          <p className="text-xs text-slate-500">
            © {new Date().getFullYear()} CareerIQ. AI-Powered Career Intelligence Platform. Demo listings are clearly labeled.
          </p>
          <div className="flex gap-5 text-xs text-slate-500">
            <Link to="/jobs" className="hover:text-indigo-500">Jobs</Link>
            <Link to="/login" className="hover:text-indigo-500">Sign In</Link>
            <Link to="/register" className="hover:text-indigo-500">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
