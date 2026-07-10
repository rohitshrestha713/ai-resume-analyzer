'use client';
/**
 * ResultsDashboard — the main results view after analysis.
 *
 * Layout
 *  Top bar : candidate info + Download Report button (always visible)
 *  Hero    : ScoreRing + score breakdown bars
 *  Sections: ATS Issues, Keyword Gap, Grammar, Suggestions
 *            (each in a collapsible SectionCard with ErrorBoundary)
 */

import { useState } from 'react';
import {
  Download, RefreshCw, Shield, Tag, MessageSquare,
  Lightbulb, User, Mail, Phone, Linkedin, CheckCircle,
  XCircle, AlertTriangle, ChevronRight, BarChart3,
} from 'lucide-react';
import clsx from 'clsx';

import ScoreRing from './ScoreRing';
import SectionCard from './SectionCard';
import { ErrorBoundary } from './ErrorBoundary';
import { getReportUrl } from '../lib/api';
import { AnalysisResult } from '../lib/types';

interface Props {
  result: AnalysisResult;
  onReset: () => void;
}

// ── Score bar helper ──────────────────────────────────────────────
function ScoreBar({ label, score, color }: { label: string; score: number; color: string }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="text-navy-400">{label}</span>
        <span className="font-semibold" style={{ color }}>{score}/100</span>
      </div>
      <div className="score-bar-track">
        <div
          className="score-bar-fill"
          style={{ width: `${score}%`, background: color }}
        />
      </div>
    </div>
  );
}

function scoreBarColor(score: number): string {
  if (score >= 80) return '#22C55E';
  if (score >= 60) return '#0D9488';
  if (score >= 40) return '#F59E0B';
  return '#EF4444';
}

// ── ATS Issues section body ───────────────────────────────────────
function AtsBody({ ats }: { ats: AnalysisResult['ats_issues'] }) {
  if (!ats.issues || ats.issues.length === 0) {
    return (
      <div className="flex items-center gap-2 text-green-400 text-sm py-2">
        <CheckCircle size={16} />
        <span>No ATS issues detected — great formatting!</span>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {ats.issues.map((issue, i) => (
        <div
          key={i}
          className={clsx(
            'rounded-xl p-4 border',
            issue.severity === 'critical'
              ? 'bg-red-500/8 border-red-500/20'
              : 'bg-amber-500/8 border-amber-500/20',
          )}
        >
          <div className="flex items-start gap-2">
            {issue.severity === 'critical'
              ? <XCircle size={15} className="text-red-400 mt-0.5 flex-shrink-0" />
              : <AlertTriangle size={15} className="text-amber-400 mt-0.5 flex-shrink-0" />}
            <div className="space-y-1">
              <p className={clsx(
                'text-sm font-medium',
                issue.severity === 'critical' ? 'text-red-300' : 'text-amber-300',
              )}>
                {issue.message}
              </p>
              <p className="text-xs text-navy-400 flex items-start gap-1">
                <ChevronRight size={12} className="mt-0.5 flex-shrink-0 text-teal-500" />
                {issue.suggestion}
              </p>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ── Keyword Analysis section body ─────────────────────────────────
function KeywordBody({ kw }: { kw: NonNullable<AnalysisResult['keyword_analysis']> }) {
  const [showAll, setShowAll] = useState(false);
  const missing = kw.missing_keywords;
  const matched = kw.matched_keywords;
  const displayMissing = showAll ? missing : missing.slice(0, 12);
  const displayMatched = showAll ? matched : matched.slice(0, 12);

  return (
    <div className="space-y-5">
      {/* Stats row */}
      <div className="grid grid-cols-3 gap-3 text-center">
        {[
          { label: 'Similarity',  value: `${kw.similarity_score}%`, color: 'text-teal-400' },
          { label: 'Matched',     value: kw.matched_count,           color: 'text-green-400' },
          { label: 'Missing',     value: missing.length,             color: 'text-red-400'  },
        ].map(stat => (
          <div key={stat.label} className="glass p-3 rounded-xl">
            <p className={clsx('text-lg font-bold', stat.color)}>{stat.value}</p>
            <p className="text-xs text-navy-400 mt-0.5">{stat.label}</p>
          </div>
        ))}
      </div>

      {/* Missing keywords */}
      {missing.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-2">
            Keywords to add
          </p>
          <div className="flex flex-wrap gap-2">
            {displayMissing.map(kw => (
              <span key={kw} className="tag-missing">{kw}</span>
            ))}
          </div>
        </div>
      )}

      {/* Matched keywords */}
      {matched.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-2">
            Already in your resume
          </p>
          <div className="flex flex-wrap gap-2">
            {displayMatched.map(kw => (
              <span key={kw} className="tag-matched">{kw}</span>
            ))}
          </div>
        </div>
      )}

      {(missing.length > 12 || matched.length > 12) && (
        <button
          onClick={() => setShowAll(!showAll)}
          className="text-xs text-teal-400 hover:text-teal-300 transition-colors"
        >
          {showAll ? 'Show less' : 'Show all keywords'}
        </button>
      )}
    </div>
  );
}

// ── Grammar section body ──────────────────────────────────────────
function GrammarBody({ grammar }: { grammar: AnalysisResult['grammar'] }) {
  if (grammar.error && grammar.issue_count === 0) {
    return (
      <p className="text-sm text-navy-400">
        Grammar check was skipped: {grammar.error}
      </p>
    );
  }

  if (grammar.issue_count === 0) {
    return (
      <div className="flex items-center gap-2 text-green-400 text-sm py-2">
        <CheckCircle size={16} />
        <span>No grammar or spelling issues found!</span>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {grammar.issues.slice(0, 10).map((issue, i) => (
        <div key={i} className="rounded-xl p-3 bg-amber-500/8 border border-amber-500/15 space-y-1.5">
          <p className="text-sm text-amber-300 font-medium">{issue.message}</p>
          <p className="text-xs font-mono text-navy-400 bg-navy-900/50 px-2 py-1 rounded">
            …{issue.context}…
          </p>
          {issue.replacements.length > 0 && (
            <p className="text-xs text-teal-400">
              Suggestions: {issue.replacements.join(', ')}
            </p>
          )}
        </div>
      ))}
      {grammar.issue_count > 10 && (
        <p className="text-xs text-navy-400">
          …and {grammar.issue_count - 10} more issues in the downloaded report.
        </p>
      )}
    </div>
  );
}

// ── Suggestions section body ──────────────────────────────────────
function SuggestionsBody({ suggestions }: { suggestions: AnalysisResult['suggestions'] }) {
  const { action_verbs, missing_sections, content_improvements, priority_fixes } = suggestions;

  return (
    <div className="space-y-6">
      {/* Priority fixes */}
      {priority_fixes.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-3">
            Top Priority Actions
          </p>
          <div className="space-y-2">
            {priority_fixes.map((fix, i) => (
              <div key={i} className="flex items-start gap-2 text-sm">
                <span className="w-5 h-5 rounded-full bg-teal-600/20 text-teal-400 text-xs font-bold 
                                 flex items-center justify-center flex-shrink-0 mt-0.5">
                  {i + 1}
                </span>
                <span className="text-slate-300">{fix.action}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Missing sections */}
      {missing_sections.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-3">
            Sections to Add
          </p>
          <div className="space-y-2">
            {missing_sections.map((sec, i) => (
              <div key={i} className="rounded-xl p-3 bg-teal-600/8 border border-teal-600/20">
                <p className="text-sm font-medium text-teal-300 mb-0.5">{sec.section}</p>
                <p className="text-xs text-navy-400">{sec.suggestion}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Weak verbs */}
      {action_verbs.weak_verbs_found.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-2">
            Replace Weak Verbs
          </p>
          <div className="flex flex-wrap gap-2 mb-3">
            {action_verbs.weak_verbs_found.map(v => (
              <span key={v} className="tag-missing">{v}</span>
            ))}
          </div>
          <p className="text-xs text-navy-400 mb-2">Try these instead:</p>
          <div className="flex flex-wrap gap-2">
            {action_verbs.recommended_verbs.slice(0, 15).map(v => (
              <span key={v} className="tag-neutral">{v}</span>
            ))}
          </div>
        </div>
      )}

      {/* Content tips */}
      {content_improvements.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-navy-400 uppercase tracking-wider mb-2">
            Content Tips
          </p>
          <ul className="space-y-1.5">
            {content_improvements.map((tip, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-navy-300">
                <ChevronRight size={14} className="text-teal-500 mt-0.5 flex-shrink-0" />
                {tip}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────

export default function ResultsDashboard({ result, onReset }: Props) {
  const { parsed_data, ats_issues, keyword_analysis, grammar, score, suggestions } = result;

  const handleDownload = () => {
    window.open(getReportUrl(result.resume_id), '_blank');
  };

  const atsBadge    = ats_issues.total_issues > 0
    ? `${ats_issues.total_issues} issue${ats_issues.total_issues > 1 ? 's' : ''}`
    : 'All clear';
  const atsBadgeColor = ats_issues.total_issues === 0 ? 'text-green-400' : 'text-amber-400';
  const grammarBadge  = grammar.issue_count > 0 ? `${grammar.issue_count} found` : 'Clean';
  const keywordBadge  = keyword_analysis
    ? `${keyword_analysis.keyword_score}/100`
    : 'No JD provided';

  return (
    <div className="w-full max-w-3xl mx-auto space-y-5 animate-fade-in">

      {/* ── Top bar ──────────────────────────────────────────── */}
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div>
          {parsed_data.name && (
            <h2 className="text-lg font-bold text-slate-100">{parsed_data.name}</h2>
          )}
          <div className="flex items-center gap-3 mt-1 flex-wrap">
            {parsed_data.email && (
              <span className="flex items-center gap-1 text-xs text-navy-400">
                <Mail size={11} /> {parsed_data.email}
              </span>
            )}
            {parsed_data.phone && (
              <span className="flex items-center gap-1 text-xs text-navy-400">
                <Phone size={11} /> {parsed_data.phone}
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onReset}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm text-navy-400
                       hover:text-slate-300 hover:bg-white/[0.05] transition-all"
          >
            <RefreshCw size={14} /> New Analysis
          </button>
          <button
            onClick={handleDownload}
            id="download-report-btn"
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500
                       text-white text-sm font-semibold transition-all shadow-glow-sm
                       hover:shadow-glow-teal"
          >
            <Download size={15} />
            Download Report
          </button>
        </div>
      </div>

      {/* ── Score hero card ───────────────────────────────────── */}
      <div className="glass p-6">
        <div className="flex flex-col sm:flex-row items-center gap-6">
          {/* Ring */}
          <div className="flex-shrink-0">
            <ScoreRing score={score.overall} grade={score.grade} size={148} />
          </div>

          {/* Breakdown bars */}
          <div className="flex-1 w-full space-y-3">
            <h3 className="text-sm font-semibold text-navy-400 uppercase tracking-wider mb-4">
              Score Breakdown
            </h3>
            <ScoreBar
              label="Formatting / ATS"
              score={score.formatting_score}
              color={scoreBarColor(score.formatting_score)}
            />
            <ScoreBar
              label="Content Quality"
              score={score.content_score}
              color={scoreBarColor(score.content_score)}
            />
            {score.breakdown.keyword && (
              <ScoreBar
                label="Keyword Match"
                score={score.keyword_score}
                color={scoreBarColor(score.keyword_score)}
              />
            )}
            {!score.breakdown.keyword && (
              <div className="text-xs text-navy-500 py-1">
                💡 Add a job description to unlock keyword match scoring.
              </div>
            )}
          </div>
        </div>

        {/* Parsed fields summary */}
        <div className="mt-5 pt-4 border-t border-white/[0.06] flex flex-wrap gap-3">
          {parsed_data.skills.slice(0, 8).map(skill => (
            <span key={skill} className="tag-neutral">{skill}</span>
          ))}
          {parsed_data.skills.length > 8 && (
            <span className="tag-neutral">+{parsed_data.skills.length - 8} more</span>
          )}
        </div>
      </div>

      {/* ── Section cards ─────────────────────────────────────── */}
      <ErrorBoundary>
        <SectionCard
          title="ATS Compatibility"
          icon={<Shield size={17} />}
          badge={atsBadge}
          badgeColor={atsBadgeColor}
          defaultOpen={ats_issues.total_issues > 0}
        >
          <AtsBody ats={ats_issues} />
        </SectionCard>
      </ErrorBoundary>

      <ErrorBoundary>
        <SectionCard
          title="Keyword & Skill Gap"
          icon={<Tag size={17} />}
          badge={keywordBadge}
          badgeColor="text-teal-400"
          defaultOpen={!!keyword_analysis}
        >
          {keyword_analysis ? (
            <KeywordBody kw={keyword_analysis} />
          ) : (
            <p className="text-sm text-navy-400 py-2">
              No job description was provided. Add one in the upload form to see keyword analysis.
            </p>
          )}
        </SectionCard>
      </ErrorBoundary>

      <ErrorBoundary>
        <SectionCard
          title="Grammar & Spelling"
          icon={<MessageSquare size={17} />}
          badge={grammarBadge}
          badgeColor={grammar.issue_count === 0 ? 'text-green-400' : 'text-amber-400'}
          defaultOpen={grammar.issue_count > 0}
        >
          <GrammarBody grammar={grammar} />
        </SectionCard>
      </ErrorBoundary>

      <ErrorBoundary>
        <SectionCard
          title="Improvement Suggestions"
          icon={<Lightbulb size={17} />}
          badge={`${suggestions.priority_fixes.length + suggestions.missing_sections.length} tips`}
          badgeColor="text-teal-400"
          defaultOpen
        >
          <SuggestionsBody suggestions={suggestions} />
        </SectionCard>
      </ErrorBoundary>

      {/* ── Second download button (bottom) ──────────────────── */}
      <button
        onClick={handleDownload}
        className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl
                   border border-teal-600/30 text-teal-400 hover:bg-teal-600/10
                   text-sm font-semibold transition-all"
      >
        <Download size={16} />
        Download Full PDF Report
      </button>

    </div>
  );
}
