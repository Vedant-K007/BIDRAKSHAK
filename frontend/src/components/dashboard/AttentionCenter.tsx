import { Link } from 'react-router-dom';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import type { DashboardActionItem } from '@/types/api';

const SEV_STYLE: Record<string, string> = {
  CRITICAL: 'bg-red-50 text-[#DC2626] border-red-200',
  HIGH: 'bg-amber-50 text-[#D97706] border-amber-200',
  MEDIUM: 'bg-blue-50 text-[#2563EB] border-blue-200',
  LOW: 'bg-slate-100 text-[#718096] border-slate-200',
};

export function AttentionCenter({
  items,
  isLoading,
}: {
  items: DashboardActionItem[];
  isLoading: boolean;
}) {
  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-[#DC2626]" />
          <h2 className="text-base font-semibold text-[#172B4D]">Needs Your Attention</h2>
        </div>
        <span className="text-xs font-medium text-[#718096]">{items.length} open</span>
      </div>

      {isLoading ? (
        <p className="mt-4 text-xs text-[#718096]">Loading critical findings...</p>
      ) : items.length === 0 ? (
        <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC] p-4 text-xs text-[#0F766E]">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>No unresolved critical findings or contradictions detected.</span>
        </div>
      ) : (
        <div className="mt-4 space-y-2.5">
          {items.map((item) => (
            <div key={item.id} className="rounded-xl border border-[#E5EAF2] p-3.5 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${
                      SEV_STYLE[item.severity] ?? SEV_STYLE.MEDIUM
                    }`}
                  >
                    {item.severity}
                  </span>
                  <span className="font-semibold text-[#172B4D]">{item.title}</span>
                </div>
                <Link
                  to={item.target_route}
                  className="font-semibold text-[#2563EB] hover:underline"
                >
                  Open {item.module} →
                </Link>
              </div>
              <p className="mt-1.5 text-[#718096]">{item.reason}</p>
              <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#718096]">
                <span>
                  {item.analysis_name} {item.source_reference ? `· ${item.source_reference}` : ''}
                </span>
                <span className="font-medium text-[#172B4D]">Next: {item.recommended_action}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

