import { cn } from '@/utils/cn';

interface LogoProps {
  className?: string;
  compact?: boolean;
}

export function Logo({ className, compact = false }: LogoProps) {
  return (
    <div className={cn('flex items-center gap-2.5 select-none', className)}>
      <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 via-blue-600 to-violet-600 shadow-sm shadow-indigo-500/30">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
          <path
            d="M4.5 17.5L9.5 8.5L13.5 14L18.5 6.5"
            stroke="white"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="18.5" cy="6.5" r="2.1" fill="#C7D2FE" />
        </svg>
      </div>
      {!compact && (
        <div className="flex flex-col leading-none">
          <span className="font-display text-lg font-extrabold tracking-tight text-slate-900 dark:text-white">
            Career<span className="ciq-gradient-text">IQ</span>
          </span>
          <span className="text-[10px] font-medium tracking-wider text-slate-500 uppercase dark:text-slate-400">
            Intelligence
          </span>
        </div>
      )}
    </div>
  );
}
