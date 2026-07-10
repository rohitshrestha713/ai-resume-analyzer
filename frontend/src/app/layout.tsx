import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import { Toaster } from 'react-hot-toast';
import './globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'AI Resume Analyzer — ATS Score, Gap Analysis & Expert Suggestions',
  description:
    'Instantly analyze your resume for ATS compatibility, keyword gaps, and grammar issues. ' +
    'Get a detailed 0–100 score breakdown and a downloadable PDF report in seconds.',
  keywords:
    'resume analyzer, ATS checker, resume score, keyword gap analysis, grammar check, ' +
    'job description matching, resume builder, ATS compatibility',
  openGraph: {
    title: 'AI Resume Analyzer',
    description: 'Get an instant ATS score and expert improvement suggestions for your resume.',
    type: 'website',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📄</text></svg>" />
      </head>
      <body className="font-sans antialiased">
        {children}

        {/* Global toast notifications */}
        <Toaster
          position="top-right"
          gutter={10}
          toastOptions={{
            duration: 4500,
            style: {
              background: '#1E293B',
              color: '#F1F5F9',
              border: '1px solid rgba(13, 148, 136, 0.25)',
              borderRadius: '0.75rem',
              fontSize: '0.875rem',
              padding: '12px 16px',
              boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
            },
            success: {
              iconTheme: { primary: '#14B8A6', secondary: '#0F172A' },
            },
            error: {
              iconTheme: { primary: '#EF4444', secondary: '#0F172A' },
              duration: 6000,
            },
            loading: {
              iconTheme: { primary: '#14B8A6', secondary: '#0F172A' },
            },
          }}
        />
      </body>
    </html>
  );
}
