'use client';
/**
 * ErrorBoundary — class-based React error boundary.
 * Catches render errors in child components and shows a
 * graceful fallback instead of a blank / broken page.
 */

import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

interface Props {
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends React.Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    // Log to console in dev; swap with an error reporting service in prod
    console.error('[ErrorBoundary]', error, info.componentStack);
  }

  reset = () => this.setState({ hasError: false, error: undefined });

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback;

      return (
        <div className="glass p-6 flex flex-col items-center gap-4 text-center animate-fade-in">
          <AlertTriangle size={32} className="text-amber-400" />
          <div>
            <p className="font-semibold text-slate-200 mb-1">
              Something went wrong displaying this section.
            </p>
            <p className="text-sm text-navy-400">
              {this.state.error?.message ?? 'Unknown error'}
            </p>
          </div>
          <button
            onClick={this.reset}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-teal-600/20 
                       hover:bg-teal-600/30 text-teal-400 text-sm font-medium transition-colors"
          >
            <RefreshCw size={14} />
            Try again
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
