'use client';
/**
 * SectionCard — collapsible accordion card for a result section.
 *
 * Props
 *   title     : section label
 *   icon      : JSX icon element
 *   badge     : optional badge text (e.g. "3 issues", "85/100")
 *   badgeColor: tailwind text class for the badge
 *   defaultOpen: expand on first render
 *   children  : section body content
 */

import { useState, useRef, useEffect } from 'react';
import { ChevronDown } from 'lucide-react';
import clsx from 'clsx';

interface Props {
  title: string;
  icon: React.ReactNode;
  badge?: string;
  badgeColor?: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
}

export default function SectionCard({
  title,
  icon,
  badge,
  badgeColor = 'text-teal-400',
  defaultOpen = false,
  children,
}: Props) {
  const [open, setOpen] = useState(defaultOpen);
  const contentRef = useRef<HTMLDivElement>(null);
  const [maxHeight, setMaxHeight] = useState<string>(defaultOpen ? '9999px' : '0px');

  useEffect(() => {
    if (open) {
      const h = contentRef.current?.scrollHeight;
      setMaxHeight(h ? `${h + 40}px` : '9999px');
    } else {
      setMaxHeight('0px');
    }
  }, [open]);

  return (
    <div className="glass overflow-hidden">
      {/* Header / trigger */}
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-3 px-5 py-4 hover:bg-white/[0.03] transition-colors"
        aria-expanded={open}
        id={`section-${title.replace(/\s+/g, '-').toLowerCase()}`}
      >
        <span className="text-teal-500 flex-shrink-0">{icon}</span>
        <span className="flex-1 text-left font-semibold text-slate-100 text-sm">
          {title}
        </span>
        {badge && (
          <span className={clsx('text-xs font-medium mr-2 flex-shrink-0', badgeColor)}>
            {badge}
          </span>
        )}
        <ChevronDown
          size={16}
          className={clsx(
            'text-navy-500 transition-transform duration-300 flex-shrink-0',
            open && 'rotate-180',
          )}
        />
      </button>

      {/* Collapsible body */}
      <div
        ref={contentRef}
        style={{ maxHeight, opacity: open ? 1 : 0 }}
        className="accordion-content"
        role="region"
        aria-labelledby={`section-${title.replace(/\s+/g, '-').toLowerCase()}`}
      >
        <div className="px-5 pb-5 pt-1 border-t border-white/[0.06]">
          {children}
        </div>
      </div>
    </div>
  );
}
