import { useState } from 'react';
import { ChevronDown, Cpu, RefreshCw } from 'lucide-react';
import { StatusBadge } from '@/components/common/StatusBadge';
import type { ModelStatusResponse } from '@/types/api';

interface PatramHealthCardProps {
  status?: ModelStatusResponse;
  isFetching: boolean;
  onRetry: () => void;
}

export function PatramHealthCard({ status, isFetching, onRetry }: PatramHealthCardProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Cpu className="h-4 w-4 text-[#06B6D4]" />
          <h2 className="text-base font-semibold text-[#172B4D]">Patram Intelligence Engine</h2>
        </div>
        <button
          type="button"
          onClick={onRetry}
          disabled={isFetching}
          title="Retry health check"
          className="rounded-lg border border-[#E5EAF2] p-1.5 text-[#718096] hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {!status ? (
        <p className="mt-3 text-xs text-[#718096]">Checking Patram 1.5 availability...</p>
      ) : (
        <div className="mt-3 space-y-2.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-[#718096]">Status</span>
            <StatusBadge label={status.state} />
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[#718096]">Model</span>
            <code className="font-mono text-[#172B4D]">{status.model_id}</code>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-[#718096]">Backend / CUDA</span>
            <span className="font-medium text-[#172B4D]">
              {status.backend} · {status.cuda_available ? 'CUDA Ready' : 'CPU Only'}
            </span>
          </div>

          {status.blockers.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-amber-900">
              {status.blockers[0]}
            </div>
          )}

          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="flex w-full items-center justify-between pt-1 text-[11px] font-medium text-[#2563EB] hover:underline"
          >
            <span>Technical Details</span>
            <ChevronDown className={`h-3.5 w-3.5 transition ${expanded ? 'rotate-180' : ''}`} />
          </button>

          {expanded && (
            <div className="rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] p-2.5 text-[11px] text-[#718096] space-y-1">
              <div>HF Token: {status.hf_token_configured ? 'Configured' : 'Not configured'}</div>
              <div>vLLM Reachable: {status.vllm_reachable ? 'Yes' : 'No'}</div>
              {status.blockers.map((b, i) => (
                <div key={i} className="text-amber-800">
                  • {b}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

