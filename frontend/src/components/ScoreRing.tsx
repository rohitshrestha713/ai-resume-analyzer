'use client';
/**
 * ScoreRing — animated SVG circular progress indicator.
 *
 * Props
 *   score   : 0–100 numeric score
 *   grade   : letter grade string (A+, B, etc.)
 *   size    : ring diameter in px (default 160)
 *   animated: animate on mount (default true)
 */

import { useEffect, useRef } from 'react';

interface Props {
  score: number;
  grade: string;
  size?: number;
  animated?: boolean;
}

function scoreColor(score: number): string {
  if (score >= 80) return '#22C55E'; // green
  if (score >= 60) return '#0D9488'; // teal
  if (score >= 40) return '#F59E0B'; // amber
  return '#EF4444'; // red
}

export default function ScoreRing({
  score,
  grade,
  size = 160,
  animated = true,
}: Props) {
  const circleRef = useRef<SVGCircleElement>(null);

  const radius      = (size / 2) * 0.72;
  const stroke      = (size / 2) * 0.09;
  const circumference = 2 * Math.PI * radius;
  const targetOffset  = circumference * (1 - score / 100);
  const color = scoreColor(score);

  useEffect(() => {
    const el = circleRef.current;
    if (!el) return;

    if (animated) {
      // Start from full offset (empty ring), then animate to target
      el.style.strokeDashoffset = String(circumference);
      const raf = requestAnimationFrame(() => {
        el.style.strokeDashoffset = String(targetOffset);
      });
      return () => cancelAnimationFrame(raf);
    } else {
      el.style.strokeDashoffset = String(targetOffset);
    }
  }, [score, circumference, targetOffset, animated]);

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        aria-label={`Resume score: ${score} out of 100`}
        role="img"
      >
        {/* Background track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={stroke}
          className="score-ring-track"
        />
        {/* Animated fill */}
        <circle
          ref={circleRef}
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={stroke}
          stroke={color}
          strokeDasharray={circumference}
          strokeDashoffset={circumference}
          strokeLinecap="round"
          className="score-ring-fill"
          style={{ fill: 'none' }}
        />
      </svg>

      {/* Centre text */}
      <div className="absolute inset-0 flex flex-col items-center justify-center gap-0.5">
        <span
          className="font-bold leading-none tabular-nums"
          style={{ fontSize: size * 0.22, color }}
        >
          {score}
        </span>
        <span
          className="font-semibold leading-none"
          style={{ fontSize: size * 0.1, color: 'rgba(255,255,255,0.45)' }}
        >
          /100
        </span>
        <span
          className="font-bold mt-1 px-2 py-0.5 rounded-full text-xs"
          style={{
            background: color + '22',
            color,
            border: `1px solid ${color}44`,
            fontSize: size * 0.09,
          }}
        >
          {grade}
        </span>
      </div>
    </div>
  );
}
