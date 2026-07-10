'use client';
/**
 * Home page — single-page flow:
 *   idle       → Structured 2-column Hero + Upload Portal + Feature Suite
 *   uploading  → Progress animation (step 1)
 *   analyzing  → Progress animation (steps 2–5)
 *   results    → ResultsDashboard
 *   error      → Error card with retry button
 */

import { useState, useCallback } from 'react';
import toast from 'react-hot-toast';
import { 
  FileSearch, AlertCircle, RefreshCw, Sparkles, ShieldCheck, 
  Zap, Cpu, CheckCircle2, ArrowRight, BarChart3, FileText,
  Target, Award, Layers
} from 'lucide-react';

import UploadZone       from '../components/UploadZone';
import AnalysisProgress from '../components/AnalysisProgress';
import ResultsDashboard from '../components/ResultsDashboard';
import { ErrorBoundary } from '../components/ErrorBoundary';

import { uploadResume, analyzeResume, parseApiError } from '../lib/api';
import type { AnalysisResult, AnalysisStep, AppState } from '../lib/types';

// ── Initial step definitions ──────────────────────────────────────
const INITIAL_STEPS: AnalysisStep[] = [
  { id: 'upload',   label: 'Uploading file to secure local server', status: 'pending' },
  { id: 'parse',    label: 'Extracting text & layout structure',     status: 'pending' },
  { id: 'ats',      label: 'Auditing ATS parser compatibility',      status: 'pending' },
  { id: 'keywords', label: 'Running TF-IDF semantic keyword scan',  status: 'pending' },
  { id: 'score',    label: 'Calculating grade & action suggestions', status: 'pending' },
];

function delay(ms: number): Promise<void> {
  return new Promise(r => setTimeout(r, ms));
}

// ── Component ─────────────────────────────────────────────────────
export default function HomePage() {
  const [appState,      setAppState]      = useState<AppState>('idle');
  const [steps,         setSteps]         = useState<AnalysisStep[]>(INITIAL_STEPS);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [errorMessage,  setErrorMessage]  = useState<string | null>(null);

  const markStep = useCallback(
    (id: string, status: AnalysisStep['status']) => {
      setSteps(prev => prev.map(s => (s.id === id ? { ...s, status } : s)));
    },
    [],
  );

  const activateStep = (id: string) => markStep(id, 'active');
  const doneStep     = (id: string) => markStep(id, 'done');
  const errorStep    = (id: string) => markStep(id, 'error');

  const handleAnalyze = async (file: File, jobDescription: string) => {
    setSteps(INITIAL_STEPS.map(s => ({ ...s, status: 'pending' })));
    setErrorMessage(null);
    setAnalysisResult(null);
    setAppState('uploading');

    try {
      activateStep('upload');
      const uploadResult = await uploadResume(file);
      doneStep('upload');

      setAppState('analyzing');

      activateStep('parse');
      await delay(400);
      doneStep('parse');

      activateStep('ats');
      await delay(350);
      doneStep('ats');

      activateStep('keywords');
      const result = await analyzeResume(uploadResult.resume_id, jobDescription);
      doneStep('keywords');

      activateStep('score');
      await delay(250);
      doneStep('score');

      await delay(300);
      setAnalysisResult(result);
      setAppState('results');
      toast.success('Analysis complete!');
    } catch (err) {
      const msg = parseApiError(err);
      setErrorMessage(msg);
      setSteps(prev =>
        prev.map(s => (s.status === 'active' ? { ...s, status: 'error' } : s)),
      );
      setAppState('error');
      toast.error(msg, { duration: 7000 });
    }
  };

  const handleReset = () => {
    setAppState('idle');
    setSteps(INITIAL_STEPS.map(s => ({ ...s, status: 'pending' })));
    setAnalysisResult(null);
    setErrorMessage(null);
  };

  return (
    <div className="min-h-screen bg-mesh text-slate-100 flex flex-col selection:bg-teal-500 selection:text-white">
      {/* ── Header ─────────────────────────────────────────────── */}
      <header className="border-b border-white/[0.08] bg-navy-900/80 backdrop-blur-md sticky top-0 z-30 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center shadow-glow-sm">
              <FileSearch size={20} className="text-white" />
            </div>
            <div>
              <span className="font-extrabold text-slate-100 text-base sm:text-lg tracking-tight block">
                AI Resume Analyzer
              </span>
              <span className="text-[10px] uppercase tracking-wider text-teal-400 font-semibold block">
                Enterprise ATS & NLP Auditor
              </span>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-teal-500/10 border border-teal-500/25 text-teal-400 text-xs font-medium">
              <span className="w-2 h-2 rounded-full bg-teal-400 animate-pulse" />
              Local NLP Engine Active
            </div>
          </div>
        </div>
      </header>

      {/* ── Main content ───────────────────────────────────────── */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-8 py-10 sm:py-16">
        {/* ── Idle: Hero Grid + Features ───────────────────────── */}
        {appState === 'idle' && (
          <div className="space-y-20 animate-fade-in">
            {/* 2-Column Hero */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
              
              {/* Left Column: Value Prop & Trust Badges */}
              <div className="lg:col-span-7 space-y-6 text-left">
                <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-gradient-to-r from-teal-500/15 via-cyan-500/15 to-indigo-500/15 border border-teal-500/30 text-teal-300 text-xs sm:text-sm font-semibold shadow-sm">
                  <Sparkles size={15} className="text-teal-400 animate-spin-slow" />
                  Powered by TF-IDF & spaCy NLP Engines
                </div>

                <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-100 leading-[1.15]">
                  Turn Your Resume Into An{' '}
                  <span className="bg-gradient-to-r from-teal-400 via-cyan-300 to-indigo-400 bg-clip-text text-transparent">
                    Interview Magnet
                  </span>
                </h1>

                <p className="text-navy-300 text-base sm:text-lg leading-relaxed max-w-2xl">
                  Stop getting rejected by automated bots. Instantly audit your resume for hidden ATS structural traps, semantic keyword gaps, and passive action verbs. Get an executive letter-graded critique in seconds.
                </p>

                {/* Trust Metrics Bar */}
                <div className="grid grid-cols-3 gap-3 pt-2 max-w-lg">
                  <div className="glass p-3.5 rounded-xl border border-white/[0.08] text-center sm:text-left">
                    <div className="flex items-center justify-center sm:justify-start gap-1.5 text-teal-400 font-bold text-lg sm:text-xl">
                      <Zap size={18} />
                      <span>0.4s</span>
                    </div>
                    <p className="text-[11px] sm:text-xs text-navy-400 font-medium mt-0.5">Avg Analysis Speed</p>
                  </div>

                  <div className="glass p-3.5 rounded-xl border border-white/[0.08] text-center sm:text-left">
                    <div className="flex items-center justify-center sm:justify-start gap-1.5 text-cyan-400 font-bold text-lg sm:text-xl">
                      <Target size={18} />
                      <span>98%</span>
                    </div>
                    <p className="text-[11px] sm:text-xs text-navy-400 font-medium mt-0.5">ATS Compatibility</p>
                  </div>

                  <div className="glass p-3.5 rounded-xl border border-white/[0.08] text-center sm:text-left">
                    <div className="flex items-center justify-center sm:justify-start gap-1.5 text-indigo-400 font-bold text-lg sm:text-xl">
                      <ShieldCheck size={18} />
                      <span>100%</span>
                    </div>
                    <p className="text-[11px] sm:text-xs text-navy-400 font-medium mt-0.5">Local & Secure</p>
                  </div>
                </div>
              </div>

              {/* Right Column: Interactive Upload Portal */}
              <div className="lg:col-span-5">
                <div className="glass p-6 sm:p-8 rounded-3xl border border-teal-500/30 shadow-glow-teal relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-32 h-32 bg-teal-500/10 rounded-full blur-2xl -mr-10 -mt-10 pointer-events-none" />
                  
                  <div className="flex items-center justify-between pb-4 mb-4 border-b border-white/[0.08]">
                    <div className="flex items-center gap-2">
                      <div className="w-3 h-3 rounded-full bg-teal-400 animate-pulse" />
                      <span className="font-bold text-sm text-slate-200">Interactive Audit Portal</span>
                    </div>
                    <span className="text-xs font-semibold px-2.5 py-0.5 rounded-md bg-navy-800 text-teal-300 border border-teal-500/20">
                      PDF & DOCX
                    </span>
                  </div>

                  <UploadZone onAnalyze={handleAnalyze} disabled={false} />
                </div>
              </div>

            </div>

            {/* ── 360° AI Analysis Suite Grid ────────────────────── */}
            <div className="space-y-8 pt-6 border-t border-white/[0.06]">
              <div className="text-center max-w-2xl mx-auto space-y-2">
                <h2 className="text-2xl sm:text-3xl font-bold text-slate-100 tracking-tight">
                  What Our AI Audits In Your Resume
                </h2>
                <p className="text-navy-400 text-sm sm:text-base">
                  Our dual-engine pipeline combines structural layout inspections with semantic natural language processing.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                
                {/* Card 1 */}
                <div className="glass p-6 rounded-2xl border border-white/[0.08] hover-card-glow space-y-3">
                  <div className="w-12 h-12 rounded-xl bg-teal-500/15 border border-teal-500/30 flex items-center justify-center text-teal-400">
                    <Layers size={24} />
                  </div>
                  <h3 className="font-bold text-slate-100 text-lg">ATS Structural Audit</h3>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Detects multi-column scramblers, hidden tables, text boxes, and embedded images that break enterprise ATS parsers.
                  </p>
                </div>

                {/* Card 2 */}
                <div className="glass p-6 rounded-2xl border border-white/[0.08] hover-card-glow space-y-3">
                  <div className="w-12 h-12 rounded-xl bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
                    <Target size={24} />
                  </div>
                  <h3 className="font-bold text-slate-100 text-lg">Semantic JD Matcher</h3>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Evaluates TF-IDF cosine similarity against your custom job description with intelligent morphological word stemming.
                  </p>
                </div>

                {/* Card 3 */}
                <div className="glass p-6 rounded-2xl border border-white/[0.08] hover-card-glow space-y-3">
                  <div className="w-12 h-12 rounded-xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
                    <Award size={24} />
                  </div>
                  <h3 className="font-bold text-slate-100 text-lg">Action Verb Booster</h3>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Identifies weak passive phrasing and suggests powerful action-driven alternatives tailored to your industry.
                  </p>
                </div>

                {/* Card 4 */}
                <div className="glass p-6 rounded-2xl border border-white/[0.08] hover-card-glow space-y-3">
                  <div className="w-12 h-12 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400">
                    <FileText size={24} />
                  </div>
                  <h3 className="font-bold text-slate-100 text-lg">Executive PDF Critique</h3>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Generate and download a letter-graded (A+ to D) branded PDF report outlining every priority fix and score breakdown.
                  </p>
                </div>

              </div>
            </div>

            {/* ── How It Works Section ───────────────────────────── */}
            <div className="glass p-8 sm:p-12 rounded-3xl border border-white/[0.08] space-y-8">
              <div className="text-center max-w-xl mx-auto space-y-2">
                <span className="text-teal-400 text-xs font-bold uppercase tracking-wider">Simple 3-Step Workflow</span>
                <h2 className="text-2xl sm:text-3xl font-bold text-slate-100">How You Get To Interview-Ready</h2>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
                <div className="text-center space-y-3">
                  <div className="w-14 h-14 rounded-2xl bg-navy-800 border border-teal-500/40 text-teal-400 font-extrabold text-xl flex items-center justify-center mx-auto shadow-sm">
                    1
                  </div>
                  <h4 className="font-bold text-slate-200 text-base">Drop Your Resume</h4>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Upload any standard PDF or DOCX file. Optionally paste a job description for tailored keyword matching.
                  </p>
                </div>

                <div className="text-center space-y-3">
                  <div className="w-14 h-14 rounded-2xl bg-navy-800 border border-cyan-500/40 text-cyan-400 font-extrabold text-xl flex items-center justify-center mx-auto shadow-sm">
                    2
                  </div>
                  <h4 className="font-bold text-slate-200 text-base">AI Deep-Scan Audit</h4>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Our dual engine scans layout geometry, grammar rules, keyword density, and contact completeness in under a second.
                  </p>
                </div>

                <div className="text-center space-y-3">
                  <div className="w-14 h-14 rounded-2xl bg-navy-800 border border-indigo-500/40 text-indigo-400 font-extrabold text-xl flex items-center justify-center mx-auto shadow-sm">
                    3
                  </div>
                  <h4 className="font-bold text-slate-200 text-base">Fix & Download Report</h4>
                  <p className="text-navy-400 text-xs sm:text-sm leading-relaxed">
                    Review interactive priority cards, apply recommended action verbs, and download your branded PDF report.
                  </p>
                </div>
              </div>
            </div>

          </div>
        )}

        {/* ── Uploading / Analyzing: progress ───────────────────── */}
        {(appState === 'uploading' || appState === 'analyzing') && (
          <div className="flex justify-center py-12 animate-fade-in">
            <AnalysisProgress steps={steps} />
          </div>
        )}

        {/* ── Error state ─────────────────────────────────────── */}
        {appState === 'error' && (
          <div className="max-w-lg mx-auto py-12 animate-fade-in space-y-6">
            <AnalysisProgress steps={steps} errorMessage={errorMessage} />
            <button
              onClick={handleReset}
              className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl
                         bg-navy-800 border border-white/10 text-slate-200 hover:bg-navy-700
                         text-sm font-semibold transition-all shadow-sm"
            >
              <RefreshCw size={16} />
              Start over
            </button>
          </div>
        )}

        {/* ── Results ─────────────────────────────────────────── */}
        {appState === 'results' && analysisResult && (
          <ErrorBoundary
            fallback={
              <div className="glass p-8 text-center space-y-4 max-w-md mx-auto">
                <AlertCircle size={36} className="text-red-400 mx-auto" />
                <p className="text-slate-200 font-semibold text-lg">
                  Failed to render results.
                </p>
                <button
                  onClick={handleReset}
                  className="px-5 py-2.5 rounded-xl bg-teal-600/20 text-teal-400 text-sm font-medium hover:bg-teal-600/30 transition-all"
                >
                  Start over
                </button>
              </div>
            }
          >
            <ResultsDashboard result={analysisResult} onReset={handleReset} />
          </ErrorBoundary>
        )}
      </main>

      {/* ── Footer ─────────────────────────────────────────────── */}
      <footer className="border-t border-white/[0.06] bg-navy-950/60 py-8 text-center text-xs text-navy-500 mt-auto">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="font-medium text-navy-400">
            AI Resume Analyzer · Powered by FastAPI, Next.js & spaCy
          </p>
          <p className="flex items-center gap-1.5">
            <ShieldCheck size={14} className="text-teal-500" />
            <span>Files processed locally & never stored permanently.</span>
          </p>
        </div>
      </footer>
    </div>
  );
}
