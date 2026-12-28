import {
  AlertCircle,
  AlertOctagon,
  CheckCircle2,
  Clock,
  FileQuestion,
  ShieldAlert,
} from 'lucide-react';
import { cn } from '@/utils/cn';

const VARIANT_STYLES: Record<string, string> = {
  COMPLETED: 'bg-[#F0FDF4] text-[#15803D] border-emerald-200',
  ACCEPT: 'bg-[#F0FDF4] text-[#15803D] border-emerald-200',
  QUALIFIED: 'bg-[#F0FDF4] text-[#15803D] border-emerald-200',
  EXTRACTED: 'bg-[#F0FDF4] text-[#15803D] border-emerald-200',
  PATRAM_CONNECTED: 'bg-[#F0FDF4] text-[#15803D] border-emerald-200',
  PROCESSING: 'bg-[#EFF6FF] text-[#1D4ED8] border-blue-200',
  PATRAM_LOADING: 'bg-[#EFF6FF] text-[#1D4ED8] border-blue-200',
  DRAFT: 'bg-[#F1F5F9] text-[#475569] border-slate-200',
  ABSTAIN: 'bg-[#F1F5F9] text-[#475569] border-slate-300',
  INSUFFICIENT_EVIDENCE: 'bg-[#F1F5F9] text-[#475569] border-slate-300',
  NOT_FOUND: 'bg-[#F1F5F9] text-[#475569] border-slate-200',
  FAILED: 'bg-[#FEF2F2] text-[#B91C1C] border-red-200',
  CRITICAL: 'bg-[#FEF2F2] text-[#B91C1C] border-red-200',
  NOT_QUALIFIED: 'bg-[#FEF2F2] text-[#B91C1C] border-red-200',
  UNREADABLE: 'bg-[#FEF2F2] text-[#B91C1C] border-red-200',
  INFERENCE_FAILED: 'bg-[#FEF2F2] text-[#B91C1C] border-red-200',
  AMBIGUOUS: 'bg-[#FFFBEB] text-[#B45309] border-amber-200',
  SEND_FOR_REVIEW: 'bg-[#FFFBEB] text-[#B45309] border-amber-200',
  NEEDS_REVIEW: 'bg-[#FFFBEB] text-[#B45309] border-amber-200',
  PATRAM_UNAVAILABLE: 'bg-[#FFFBEB] text-[#B45309] border-amber-200',
  SYNTHETIC_FIXTURE_MODE: 'bg-cyan-50 text-[#0891B2] border-cyan-200',
  PLANNED: 'bg-[#F1F5F9] text-[#64748B] border-slate-200',
};

const DISPLAY_LABELS: Record<string, string> = {
  ACCEPT: 'Accepted',
  SEND_FOR_REVIEW: 'Review Required',
  ABSTAIN: 'Insufficient Evidence',
};

function renderStatusIcon(label: string) {
  if (['ACCEPT', 'COMPLETED', 'QUALIFIED', 'EXTRACTED', 'PATRAM_CONNECTED'].includes(label)) {
    return <CheckCircle2 className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
  }
  if (['SEND_FOR_REVIEW', 'AMBIGUOUS', 'NEEDS_REVIEW', 'PATRAM_UNAVAILABLE'].includes(label)) {
    return <AlertCircle className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
  }
  if (['ABSTAIN', 'INSUFFICIENT_EVIDENCE', 'NOT_FOUND'].includes(label)) {
    return <FileQuestion className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
  }
  if (['FAILED', 'CRITICAL', 'NOT_QUALIFIED', 'UNREADABLE', 'INFERENCE_FAILED'].includes(label)) {
    return <AlertOctagon className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
  }
  if (['PROCESSING', 'PATRAM_LOADING'].includes(label)) {
    return <Clock className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
  }
  return <ShieldAlert className="h-3.5 w-3.5 shrink-0" strokeWidth={2} />;
}

export function StatusBadge({ label, className }: { label: string; className?: string }) {
  const style = VARIANT_STYLES[label] || 'bg-[#F1F5F9] text-[#475569] border-slate-200';
  const text = DISPLAY_LABELS[label] || label.replace(/_/g, ' ');
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium tracking-wide',
        style,
        className,
      )}
    >
      {renderStatusIcon(label)}
      {text}
    </span>
  );
}
