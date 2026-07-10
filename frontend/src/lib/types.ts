/**
 * TypeScript types shared across the frontend.
 * Mirror the JSON shapes returned by the FastAPI backend.
 */

// ── Parsed resume fields ──────────────────────────────────────────
export interface ParsedData {
  name: string | null;
  email: string | null;
  phone: string | null;
  linkedin: string | null;
  summary: string;
  experience: string;
  education: string;
  skills: string[];
  certifications: string;
  raw_text?: string;
  page_count?: number;
  has_images?: boolean;
}

// ── ATS check ─────────────────────────────────────────────────────
export interface AtsIssue {
  type: string;
  severity: 'critical' | 'warning' | 'info';
  message: string;
  suggestion: string;
}

export interface AtsResult {
  issues: AtsIssue[];
  formatting_score: number;
  total_issues: number;
  error?: string;
}

// ── Keyword analysis ──────────────────────────────────────────────
export interface KeywordAnalysis {
  similarity_score: number;
  matched_keywords: string[];
  missing_keywords: string[];
  keyword_score: number;
  total_jd_keywords: number;
  matched_count: number;
  error?: string;
}

// ── Grammar ───────────────────────────────────────────────────────
export interface GrammarIssue {
  message: string;
  rule: string;
  context: string;
  offset: number;
  length: number;
  replacements: string[];
  category: string;
}

export interface GrammarResult {
  issues: GrammarIssue[];
  issue_count: number;
  error?: string;
}

// ── Score ─────────────────────────────────────────────────────────
export interface ScoreComponent {
  score: number;
  weight: number;
}

export interface Score {
  overall: number;
  formatting_score: number;
  keyword_score: number;
  content_score: number;
  grade: string;
  breakdown: {
    formatting: ScoreComponent;
    keyword: ScoreComponent | null;
    content: ScoreComponent;
  };
}

// ── Suggestions ───────────────────────────────────────────────────
export interface ActionVerbSuggestions {
  weak_verbs_found: string[];
  recommended_verbs: string[];
  categories: Record<string, string[]>;
}

export interface MissingSectionSuggestion {
  section: string;
  suggestion: string;
  priority: 'high' | 'medium' | 'low';
}

export interface PriorityFix {
  priority: number;
  type: string;
  action: string;
}

export interface Suggestions {
  action_verbs: ActionVerbSuggestions;
  missing_sections: MissingSectionSuggestion[];
  content_improvements: string[];
  priority_fixes: PriorityFix[];
}

// ── Full analysis result ──────────────────────────────────────────
export interface AnalysisResult {
  resume_id: string;
  job_id?: string;
  filename?: string;
  parsed_data: ParsedData;
  ats_issues: AtsResult;
  keyword_analysis: KeywordAnalysis | null;
  grammar: GrammarResult;
  score: Score;
  suggestions: Suggestions;
  job_description?: string;
}

// ── Upload result (before full analysis) ──────────────────────────
export interface UploadResult {
  resume_id: string;
  filename: string;
  cached: boolean;
  message: string;
  parsed_data: ParsedData;
  ats_issues: AtsResult;
  score: Score;
}

// ── App state machine ─────────────────────────────────────────────
export type AppState = 'idle' | 'uploading' | 'analyzing' | 'results' | 'error';

export interface AnalysisStep {
  id: string;
  label: string;
  status: 'pending' | 'active' | 'done' | 'error';
}
