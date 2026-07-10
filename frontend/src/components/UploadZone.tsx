'use client';
/**
 * UploadZone — drag-and-drop + file-picker resume uploader.
 *
 * Features
 *  • react-dropzone for drag and drop
 *  • Client-side validation (type, size) before hitting the server
 *  • File preview card once selected
 *  • Inline error messages
 *  • Optional job-description textarea
 *  • Disabled state during upload
 */

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, X, AlertCircle, Briefcase, Sparkles, CheckCircle2 } from 'lucide-react';
import clsx from 'clsx';

const ACCEPTED_TYPES: Record<string, string[]> = {
  'application/pdf': ['.pdf'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
  'application/msword': ['.doc'],
};
const MAX_SIZE = 5 * 1024 * 1024; // 5 MB

interface Props {
  onAnalyze: (file: File, jobDescription: string) => void;
  disabled?: boolean;
}

export default function UploadZone({ onAnalyze, disabled = false }: Props) {
  const [file, setFile]           = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [jobDesc, setJobDesc]     = useState('');
  const [showJobDesc, setShowJobDesc] = useState(false);

  const onDrop = useCallback((accepted: File[], rejected: any[]) => {
    setFileError(null);

    if (rejected.length > 0) {
      const err = rejected[0].errors?.[0];
      if (err?.code === 'file-too-large') {
        setFileError('File is too large. Maximum size is 5 MB.');
      } else if (err?.code === 'file-invalid-type') {
        setFileError('Unsupported format. Please upload a PDF or DOCX file.');
      } else {
        setFileError('Invalid file. Please try a PDF or DOCX.');
      }
      return;
    }

    if (accepted.length > 0) {
      setFile(accepted[0]);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive, isDragAccept, isDragReject } =
    useDropzone({
      onDrop,
      accept: ACCEPTED_TYPES,
      maxSize: MAX_SIZE,
      multiple: false,
      disabled,
    });

  const clearFile = (e: React.MouseEvent) => {
    e.stopPropagation();
    setFile(null);
    setFileError(null);
  };

  const handleAnalyze = () => {
    if (!file) return;
    onAnalyze(file, jobDesc);
  };

  const fileSizeLabel = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="w-full space-y-5 animate-fade-in">
      {/* ── Drop zone ─────────────────────────────────────────── */}
      <div
        {...getRootProps()}
        className={clsx(
          'rounded-2xl cursor-pointer transition-all duration-300 p-8',
          'flex flex-col items-center justify-center gap-4 min-h-[220px] border-2',
          !file && (isDragActive ? 'border-teal-400 bg-teal-500/10 shadow-glow-sm' : 'border-dashed border-teal-500/30 hover:border-teal-400 hover:bg-teal-500/5'),
          isDragAccept && 'border-green-400 bg-green-500/10 shadow-glow-sm',
          isDragReject && 'border-red-400 bg-red-500/10',
          file && 'glass border-solid border-teal-500/40 cursor-default shadow-sm',
          disabled && 'opacity-60 pointer-events-none',
        )}
      >
        <input {...getInputProps()} id="resume-file-input" />

        {file ? (
          /* ── File preview ──────────────────────────────────── */
          <div className="w-full flex items-center gap-4 py-2">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-teal-500/20 to-cyan-500/20 border border-teal-500/30 flex items-center justify-center flex-shrink-0 shadow-sm">
              <FileText size={26} className="text-teal-400" />
            </div>
            <div className="flex-1 min-w-0 text-left">
              <div className="flex items-center gap-2">
                <p className="font-bold text-slate-100 truncate text-base">{file.name}</p>
                <CheckCircle2 size={16} className="text-teal-400 flex-shrink-0" />
              </div>
              <p className="text-xs text-navy-300 font-medium mt-1">
                {fileSizeLabel(file.size)} •{' '}
                <span className="text-teal-300 uppercase font-semibold">
                  {file.name.toLowerCase().endsWith('.pdf') ? 'PDF Document' : 'Word Document'}
                </span>
              </p>
            </div>
            <button
              onClick={clearFile}
              className="flex-shrink-0 p-2 rounded-xl hover:bg-white/10 text-navy-400 
                         hover:text-red-400 transition-colors"
              aria-label="Remove file"
              title="Remove file"
            >
              <X size={20} />
            </button>
          </div>
        ) : (
          /* ── Upload prompt ─────────────────────────────────── */
          <>
            <div
              className={clsx(
                'w-16 h-16 rounded-2xl flex items-center justify-center transition-all duration-300 shadow-sm',
                isDragAccept ? 'bg-green-500/20 scale-110' : isDragReject ? 'bg-red-500/20 scale-110' : 'bg-gradient-to-br from-teal-500/20 to-cyan-500/20 border border-teal-500/30 group-hover:scale-105',
              )}
            >
              <Upload
                size={30}
                className={clsx(
                  'transition-colors',
                  isDragAccept ? 'text-green-400 animate-bounce' : isDragReject ? 'text-red-400' : 'text-teal-400',
                )}
              />
            </div>

            <div className="text-center space-y-1.5">
              <p className="font-bold text-slate-100 text-base">
                {isDragActive ? 'Drop your resume file here!' : 'Drag & drop your resume here'}
              </p>
              <p className="text-xs sm:text-sm text-navy-300">
                or{' '}
                <span className="text-teal-400 font-semibold underline underline-offset-4 hover:text-teal-300 transition-colors">
                  click to browse files
                </span>
              </p>
              <div className="flex items-center justify-center gap-2 pt-2 text-[11px] text-navy-400 font-medium">
                <span className="px-2 py-0.5 rounded bg-navy-800 border border-white/[0.06]">PDF</span>
                <span className="px-2 py-0.5 rounded bg-navy-800 border border-white/[0.06]">DOCX</span>
                <span>Max 5 MB</span>
              </div>
            </div>
          </>
        )}
      </div>

      {/* ── File error ────────────────────────────────────────── */}
      {fileError && (
        <div className="flex items-center gap-3 px-4 py-3.5 rounded-xl bg-red-500/15 border border-red-500/30 animate-slide-down text-left">
          <AlertCircle size={18} className="text-red-400 flex-shrink-0" />
          <p className="text-xs sm:text-sm font-semibold text-red-200">{fileError}</p>
        </div>
      )}

      {/* ── Job description toggle + textarea ─────────────────── */}
      <div className="pt-1">
        <button
          onClick={() => setShowJobDesc(!showJobDesc)}
          className="flex items-center justify-between text-xs sm:text-sm text-navy-300 hover:text-teal-300 
                     transition-colors font-semibold w-full px-4 py-2.5 rounded-xl bg-navy-800/80 border border-white/[0.06] hover:border-teal-500/30"
          disabled={disabled}
        >
          <div className="flex items-center gap-2">
            <Briefcase size={16} className="text-teal-400" />
            <span>{showJobDesc ? 'Hide target job description' : '🎯 Add target job description (Recommended)'}</span>
          </div>
          <span className="text-xs text-navy-400 font-bold">
            {showJobDesc ? '▲' : '▼'}
          </span>
        </button>

        {showJobDesc && (
          <div className="mt-3 animate-slide-down space-y-1.5 text-left">
            <textarea
              id="job-description"
              value={jobDesc}
              onChange={e => setJobDesc(e.target.value)}
              placeholder="Paste the target job description or requirements here. Our AI will run TF-IDF semantic matching to uncover exact keyword and skill gaps..."
              rows={5}
              disabled={disabled}
              className={clsx(
                'w-full rounded-xl px-4 py-3 text-xs sm:text-sm resize-none',
                'bg-navy-900/90 border border-white/[0.1] shadow-inner',
                'text-slate-100 placeholder:text-navy-500 font-sans',
                'focus:outline-none focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20',
                'transition-all disabled:opacity-60',
              )}
            />
            <div className="flex justify-between items-center text-[11px] text-navy-400 px-1">
              <span>💡 Tip: Paste the requirements section for best keyword accuracy.</span>
              <span className="font-mono">{jobDesc.length} chars</span>
            </div>
          </div>
        )}
      </div>

      {/* ── Analyze button ────────────────────────────────────── */}
      <button
        onClick={handleAnalyze}
        disabled={!file || disabled}
        id="analyze-btn"
        className={clsx(
          'w-full py-4 rounded-xl font-bold text-sm sm:text-base flex items-center justify-center gap-2.5',
          'transition-all duration-300 shadow-md',
          file && !disabled
            ? 'bg-gradient-to-r from-teal-500 via-cyan-500 to-teal-600 hover:from-teal-400 hover:to-cyan-400 text-white shadow-glow-teal hover:shadow-glow-teal hover:scale-[1.01] active:scale-[0.99] cursor-pointer'
            : 'bg-navy-800 border border-white/[0.05] text-navy-500 cursor-not-allowed',
        )}
      >
        <Sparkles size={18} className={clsx(file && !disabled && 'animate-spin-slow')} />
        {disabled ? 'Running AI Deep Scan…' : 'Run 360° Resume Audit'}
      </button>
    </div>
  );
}
