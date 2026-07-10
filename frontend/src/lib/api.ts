/**
 * API client — wraps all FastAPI endpoint calls with typed responses
 * and consistent error handling.
 */
import axios, { AxiosError } from 'axios';
import { AnalysisResult, UploadResult } from './types';

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 90_000, // 90 s — grammar + LT JVM can be slow on first run
});

// ── Upload ────────────────────────────────────────────────────────

/**
 * Upload a resume file.  Returns the resume_id + initial parsed data.
 */
export async function uploadResume(file: File): Promise<UploadResult> {
  const form = new FormData();
  form.append('file', file);

  const { data } = await client.post<UploadResult>('/api/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 30_000,
  });

  return data;
}

// ── Analyze ───────────────────────────────────────────────────────

/**
 * Run full analysis (keyword gap + grammar + suggestions + score).
 * jobDescription is optional — pass empty string to skip keyword matching.
 */
export async function analyzeResume(
  resumeId: string,
  jobDescription: string,
): Promise<AnalysisResult> {
  const { data } = await client.post<AnalysisResult>('/api/analyze', {
    resume_id: resumeId,
    job_description: jobDescription,
  });

  return data;
}

// ── Results ───────────────────────────────────────────────────────

/**
 * Fetch stored results for a previously analyzed resume.
 */
export async function getResults(resumeId: string): Promise<AnalysisResult> {
  const { data } = await client.get<AnalysisResult>(`/api/results/${resumeId}`);
  return data;
}

// ── Report ────────────────────────────────────────────────────────

/**
 * Returns the URL to stream the PDF report.
 * Call this with window.open() or an <a href> to trigger download.
 */
export function getReportUrl(resumeId: string): string {
  return `${BASE_URL}/api/report/${resumeId}`;
}

// ── Health check ──────────────────────────────────────────────────

export async function checkHealth(): Promise<boolean> {
  try {
    await client.get('/health', { timeout: 5_000 });
    return true;
  } catch {
    return false;
  }
}

// ── Error parser ──────────────────────────────────────────────────

/**
 * Convert an Axios error into a human-readable message
 * suitable for display in the UI (no raw stack traces).
 */
export function parseApiError(error: unknown): string {
  if (error instanceof AxiosError) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string' && detail.length < 300) return detail;

    if (error.code === 'ECONNABORTED') {
      return 'The request timed out. The server may be processing a large file — please try again.';
    }
    if (!error.response) {
      return 'Cannot reach the server. Ensure the backend is running on port 8000.';
    }
    if (error.response.status === 413) {
      return 'File is too large. Maximum allowed size is 5 MB.';
    }
    if (error.response.status === 400) {
      return detail || 'Invalid file. Please upload a PDF or DOCX resume.';
    }
    if (error.response.status === 422) {
      return detail || 'Could not parse the resume. Try a different file.';
    }
    if (error.response.status >= 500) {
      return 'Server error. Please wait a moment and try again.';
    }
  }
  return 'An unexpected error occurred. Please refresh and try again.';
}
