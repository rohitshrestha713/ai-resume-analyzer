'use client';
/**
 * AnalysisProgress — animated multi-step progress indicator.
 *
 * Shown during the upload → parse → analyze pipeline.
 * Each step has a pending / active / done / error state.
 */

import { CheckCircle, Circle, Loader, XCircle } from 'lucide-react';
import clsx from 'clsx';
import { AnalysisStep } from '../lib/types';

interface Props {
  steps: AnalysisStep[];
  errorMessage?: string | null;
}

function StepIcon({ status }: { status: AnalysisStep['status'] }) {
  switch (status) {
    case 'done':
      return <CheckCircle size={20} className="text-teal-400" />;
    case 'active':
      return <Loader size={20} className="text-teal-400 animate-spin" />;
    case 'error':
      return <XCircle size={20} className="text-red-400" />;
    default:
      return <Circle size={20} className="text-navy-600" />;
  }
}

export default function AnalysisProgress({ steps, errorMessage }: Props) {
  return (
    <div className="w-full max-w-md mx-auto animate-fade-in">
      <div className="glass p-8 space-y-6">
        {/* Header */}
        <div className="text-center space-y-1">
          <div className="w-12 h-12 rounded-xl bg-teal-600/15 flex items-center justify-center mx-auto mb-4">
            <Loader size={22} className="text-teal-400 animate-spin-slow" />
          </div>
          <h2 className="text-lg font-semibold text-slate-100">Analyzing your resume…</h2>
          <p className="text-sm text-navy-400">This usually takes 5–10 seconds</p>
        </div>

        {/* Steps */}
        <div className="space-y-0">
          {steps.map((step, i) => (
            <div key={step.id}>
              {/* Step row */}
              <div className="flex items-center gap-3 py-2">
                <div className="flex-shrink-0">
                  <StepIcon status={step.status} />
                </div>
                <span
                  className={clsx(
                    'text-sm font-medium transition-colors',
                    step.status === 'active' && 'text-teal-300',
                    step.status === 'done'   && 'text-slate-300',
                    step.status === 'error'  && 'text-red-300',
                    step.status === 'pending' && 'text-navy-500',
                  )}
                >
                  {step.label}
                </span>
                {step.status === 'active' && (
                  <span className="ml-auto flex gap-0.5">
                    {[0, 1, 2].map(d => (
                      <span
                        key={d}
                        className="w-1 h-1 rounded-full bg-teal-500 animate-pulse"
                        style={{ animationDelay: `${d * 0.2}s` }}
                      />
                    ))}
                  </span>
                )}
              </div>

              {/* Connector line between steps */}
              {i < steps.length - 1 && (
                <div
                  className={clsx(
                    'step-connector ml-2.5',
                    step.status === 'done' && 'done',
                  )}
                />
              )}
            </div>
          ))}
        </div>

        {/* Overall progress bar */}
        <div>
          <div className="score-bar-track">
            <div
              className="score-bar-fill bg-teal-500"
              style={{
                width: `${
                  (steps.filter(s => s.status === 'done').length / steps.length) * 100
                }%`,
              }}
            />
          </div>
          <p className="text-xs text-navy-500 mt-1.5 text-right">
            {steps.filter(s => s.status === 'done').length} / {steps.length} complete
          </p>
        </div>

        {/* Error message */}
        {errorMessage && (
          <div className="px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-sm text-red-300">
            {errorMessage}
          </div>
        )}
      </div>
    </div>
  );
}
