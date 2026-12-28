import { Link } from 'react-router-dom';
import type { DashboardAnalysisItem, DashboardReadinessResponse } from '@/types/api';

interface TenderReadinessOverviewProps {
  analyses: DashboardAnalysisItem[];
  selectedAnalysisId: string;
  onSelectAnalysis: (id: string) => void;
  readiness?: DashboardReadinessResponse;
  isLoading: boolean;
}

export function TenderReadinessOverview({
  analyses,
  selectedAnalysisId,
  onSelectAnalysis,
  readiness,
  isLoading,
}: TenderReadinessOverviewProps) {
  const totalDecs = readiness
    ? readiness.accept_count + readiness.send_for_review_count + readiness.abstain_count
    : 0;

  const pct = (val: number) => (totalDecs > 0 ? Math.round((val / totalDecs) * 100) : 0);

  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-[#172B4D]">Tender Readiness Overview</h2>
          <p className="text-xs text-[#718096]">
            Evidence-grounded breakdown for the selected tender analysis.
          </p>
        </div>

        {analyses.length > 0 && (
          <select
            aria-label="Select tender for readiness"
            value={selectedAnalysisId}
            onChange={(e) => onSelectAnalysis(e.target.value)}
            className="rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] px-3 py-1.5 text-xs font-medium text-[#172B4D]"
          >
            {analyses.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
        )}
      </div>

      {analyses.length === 0 ? (
        <div className="mt-5 rounded-xl border border-dashed border-[#E5EAF2] bg-[#F4F7FC] p-6 text-center">
          <p className="text-sm font-medium text-[#172B4D]">Analyze your first tender.</p>
          <p className="mt-1 text-xs text-[#718096]">
            Upload tender documents to see requirement-by-requirement readiness metrics.
          </p>
          <Link
            to="/analyses/new"
            className="mt-3 inline-flex rounded-lg bg-[#2563EB] px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            Upload Tender Documents
          </Link>
        </div>
      ) : isLoading || !readiness ? (
        <p className="mt-4 text-xs text-[#718096]">Loading readiness summary...</p>
      ) : (
        <div className="mt-5 space-y-4">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <div className="rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] p-3">
              <div className="text-[11px] text-[#718096]">Requirements</div>
              <div className="mt-1 text-lg font-semibold text-[#172B4D]">
                {readiness.total_requirements}
              </div>
            </div>
            <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-3">
              <div className="text-[11px] text-[#0F766E]">Accepted</div>
              <div className="mt-1 text-lg font-semibold text-[#0F766E]">
                {readiness.accept_count}
              </div>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-3">
              <div className="text-[11px] text-[#D97706]">Review Required</div>
              <div className="mt-1 text-lg font-semibold text-[#D97706]">
                {readiness.send_for_review_count}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] text-[#718096]">Insufficient Proof</div>
              <div className="mt-1 text-lg font-semibold text-[#172B4D]">
                {readiness.abstain_count}
              </div>
            </div>
            <div className="rounded-lg border border-red-200 bg-red-50/50 p-3">
              <div className="text-[11px] text-[#DC2626]">Unresolved</div>
              <div className="mt-1 text-lg font-semibold text-[#DC2626]">
                {readiness.unresolved_mandatory_count}
              </div>
            </div>
            <div className="rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] p-3">
              <div className="text-[11px] text-[#718096]">Missing Docs</div>
              <div className="mt-1 text-lg font-semibold text-[#172B4D]">
                {readiness.missing_supporting_docs}
              </div>
            </div>
          </div>

          {/* Segmented progress bar */}
          <div className="space-y-1.5">
            <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
              {totalDecs > 0 && (
                <>
                  <div
                    style={{ width: `${pct(readiness.accept_count)}%` }}
                    className="bg-[#0F766E]"
                    title={`Accepted: ${readiness.accept_count}`}
                  />
                  <div
                    style={{ width: `${pct(readiness.send_for_review_count)}%` }}
                    className="bg-[#D97706]"
                    title={`Review Required: ${readiness.send_for_review_count}`}
                  />
                  <div
                    style={{ width: `${pct(readiness.abstain_count)}%` }}
                    className="bg-slate-400"
                    title={`Insufficient Proof: ${readiness.abstain_count}`}
                  />
                </>
              )}
            </div>
            <p className="text-[11px] text-[#718096]">{readiness.disclaimer}</p>
          </div>
        </div>
      )}
    </div>
  );
}

