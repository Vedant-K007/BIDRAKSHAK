import { cn } from '@/utils/cn';

interface BrandLogoProps {
  variant?: 'light' | 'dark';
  compact?: boolean;
  className?: string;
}

export function BrandLogo({ variant = 'light', compact = false, className }: BrandLogoProps) {
  const isLight = variant === 'light';
  return (
    <div className={cn('inline-flex items-center gap-2.5 select-none', className)}>
      <img
        src="/bidrakshak-logo.png"
        alt="BidRakshak AI Logo"
        className="h-9 w-9 rounded-lg bg-white object-contain p-0.5 shadow-sm"
      />
      {!compact && (
        <div className="leading-tight">
          <div
            className={cn(
              'text-sm font-semibold tracking-tight',
              isLight ? 'text-white' : 'text-[#071B3A]',
            )}
          >
            BidRakshak AI
          </div>
          <div
            className={cn(
              'text-[10px] font-medium uppercase tracking-wider',
              isLight ? 'text-blue-200' : 'text-[#64748B]',
            )}
          >
            Zero Silent Errors
          </div>
        </div>
      )}
    </div>
  );
}
