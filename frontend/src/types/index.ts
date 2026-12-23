export type UserCategory = 'student' | 'experienced';
export type UserRole = 'user' | 'admin';
export type WorkMode = 'remote' | 'hybrid' | 'onsite' | 'any';

export interface WorkExperienceItem {
  title: string;
  company: string;
  location?: string | null;
  start_date: string;
  end_date?: string | null;
  is_current?: boolean;
  description?: string | null;
}

export interface ProjectItem {
  name: string;
  description?: string | null;
  technologies: string[];
  url?: string | null;
}

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  user_category: UserCategory;
  is_active: boolean;
  email_verified: boolean;
  phone?: string | null;
  profile_picture?: string | null;
  headline?: string | null;
  bio?: string | null;
  education?: string | null;
  university?: string | null;
  graduation_year?: number | null;
  degree?: string | null;
  years_of_experience?: number;
  work_experience: WorkExperienceItem[];
  technical_skills: string[];
  soft_skills: string[];
  certifications: string[];
  projects: ProjectItem[];
  preferred_job_roles: string[];
  preferred_locations: string[];
  expected_salary?: number | null;
  work_mode_preference: WorkMode;
  external_ai_consent?: boolean;
  profile_completion?: number;
  created_at?: string;
}

export interface ResumeCriterion {
  criterion: string;
  score: number;
  max_score: number;
  percentage: number;
  explanation?: string;
}

export interface ResumeRecommendation {
  priority: 'high' | 'medium' | 'low';
  category: string;
  title: string;
  detail: string;
}

export interface ResumeAnalysis {
  id: string;
  resume_id: string;
  resume_filename?: string;
  version_label?: string;
  overall_score: number;
  target_role: string;
  scoring_methodology?: {
    weights: Record<string, number>;
    description: string;
  };
  breakdown: ResumeCriterion[];
  grammar_and_readability: {
    word_count: number;
    avg_sentence_length: number;
    weak_phrases_found: string[];
    action_verbs_count: number;
    quantified_bullets_count: number;
    suggestions: string[];
  };
  missing_sections: string[];
  missing_keywords: string[];
  matched_skills: string[];
  missing_skills: string[];
  recommendations: ResumeRecommendation[];
  skill_categories: Record<string, string[]>;
  parsed_summary?: {
    technical_skills: string[];
    soft_skills: string[];
    certifications: string[];
    achievements: string[];
    job_titles: string[];
    sections_present: string[];
    keywords: string[];
    experience_years: number;
    internships_detected: boolean;
  };
  llm_coaching_note?: string | null;
  analysis_provider?: string;
  created_at: string;
}

export interface ResumeRecord {
  id: string;
  filename: string;
  version_number: number;
  version_label: string;
  size_bytes: number;
  parser_engine: string;
  latest_score?: number | null;
  created_at: string;
  raw_text_preview?: string;
  latest_analysis?: ResumeAnalysis;
  analyses?: ResumeAnalysis[];
  parsed_data?: {
    technical_skills: string[];
    soft_skills: string[];
    sections_present: string[];
    job_titles: string[];
  };
}

export interface AtsAnalysis {
  id: string;
  resume_label: string;
  ats_score: number;
  target_role: string;
  disclaimer: string;
  breakdown: ResumeCriterion[];
  matched_keywords: string[];
  missing_keywords: string[];
  matching_skills: string[];
  missing_skills: string[];
  soft_skills_matched: string[];
  soft_skills_missing: string[];
  experience_analysis: {
    required_years: number;
    candidate_years: number;
    meets_requirement: boolean;
  };
  skill_comparison_chart: { category: string; matched: number; missing: number }[];
  recommendations: string[];
  created_at: string;
}

export interface JobMatchInfo {
  match_score: number;
  cosine_similarity: number;
  weights?: Record<string, number>;
  sub_scores: {
    semantic: number;
    skills: number;
    experience: number;
    education: number;
    preferences: number;
  };
  matched_skills: string[];
  missing_skills: string[];
  reasons: string[];
  missing_qualifications: string[];
}

export interface JobItem {
  id: string;
  title: string;
  company_name: string;
  location: string;
  work_mode: 'remote' | 'hybrid' | 'onsite';
  job_type: 'full-time' | 'part-time' | 'internship' | 'contract';
  category: string;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  min_experience_years: number;
  max_experience_years?: number | null;
  education_requirement?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  currency?: string;
  apply_url?: string | null;
  is_sample: boolean;
  is_active: boolean;
  source?: string;
  is_saved?: boolean;
  match?: JobMatchInfo;
  created_at?: string;
}

export interface SkillGapEntry {
  skill: string;
  category: string;
  importance: 'required' | 'preferred';
  proficiency: number;
  priority?: string;
  reason?: string;
  resource?: { title: string; url: string };
}

export interface SkillGapResult {
  id: string;
  target_role: string;
  readiness_score: number;
  required_coverage_percent: number;
  preferred_coverage_percent: number;
  total_role_skills: number;
  existing_skills: SkillGapEntry[];
  partial_skills: SkillGapEntry[];
  missing_skills: SkillGapEntry[];
  learning_priority: SkillGapEntry[];
  category_coverage: { category: string; existing: number; partial: number; missing: number; total: number }[];
  created_at: string;
}

export interface RoadmapLesson {
  id: string;
  title: string;
  skill: string;
  estimated_hours: number;
  completed: boolean;
}

export interface RoadmapMilestone {
  id: string;
  week: number;
  title: string;
  objective: string;
  skills: string[];
  categories: string[];
  difficulty: string;
  estimated_hours: number;
  topics: string[];
  practical_project: string;
  resources: { skill: string; title: string; url: string; type: string }[];
  lessons: RoadmapLesson[];
  completed: boolean;
}

export interface LearningRoadmap {
  id: string;
  target_role: string;
  experience_level: string;
  weekly_hours: number;
  duration_weeks: number;
  total_lessons: number;
  completed_lessons: number;
  progress_percent: number;
  milestones: RoadmapMilestone[];
  created_at: string;
}

export interface InterviewEvaluation {
  overall_score: number;
  dimensions: {
    technical_accuracy: number;
    completeness: number;
    clarity: number;
    communication: number;
    practical_understanding: number;
  };
  matched_concepts: string[];
  missing_concepts: string[];
  feedback: string[];
  llm_coaching_note?: string | null;
  suggested_answer: string;
  evaluator_provider: string;
  disclaimer: string;
}

export interface InterviewQuestion {
  id: string;
  order: number;
  topic: string;
  interview_type: string;
  difficulty: string;
  question_text: string;
  expected_concepts: string[];
  user_answer?: string | null;
  evaluation?: InterviewEvaluation | null;
}

export interface InterviewSession {
  id: string;
  role: string;
  experience_level: string;
  technology?: string | null;
  interview_type: string;
  difficulty: string;
  simulation_mode: boolean;
  question_count: number;
  answered_count: number;
  average_score: number;
  status: string;
  questions: InterviewQuestion[];
  created_at: string;
}

export type ApplicationStatus =
  | 'Interested'
  | 'Saved'
  | 'Applied'
  | 'Assessment'
  | 'Interview Scheduled'
  | 'Selected'
  | 'Rejected';

export interface ApplicationItem {
  id: string;
  job_id?: string | null;
  job_title: string;
  company_name: string;
  location?: string | null;
  status: ApplicationStatus;
  applied_date?: string | null;
  interview_date?: string | null;
  salary_expectation?: string | null;
  job_url?: string | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApiEnvelope<T> {
  success: boolean;
  message?: string;
  data: T;
  error?: { code: string; message: string; details?: Record<string, unknown> };
}
