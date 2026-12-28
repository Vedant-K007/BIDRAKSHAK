import { Link } from 'react-router-dom';
import { ArrowRight, Search } from 'lucide-react';
import { StatusBadge } from '@/components/common/StatusBadge';
import type { DashboardAnalysisItem } from '@/types/api';

interface RecentAnalysesProps {
  items: DashboardAnalysisItem[];
  search: string;
  statusFilter: string;
  daysFilter: string;
  onSearchChange: (val: string) => void;
  onStatusChange: (val: string) => void;
  onDaysChange: (val: string) => void;
  isLoading: boolean;
}

export function RecentAnalyses({
  items,
  search,
  statusFilter,
  daysFilter,
  onSearchChange,
  onStatusChange,
  onDaysChange,
  isLoading,
}: RecentAnalysesProps) {
  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-[#172B4D]">Recent Tender Analyses</h2>
          <p className="text-xs text-[#718096]">
            Active and completed tender evaluations sorted by recent activity.
          </p>
        </div>
        <Link
          to="/analyses"
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#2563EB] hover:underline"
        >
          View all <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      {/* Filters */}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-[#718096]" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search tender title, ref, or department..."
            className="w-full rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] pl-8 pr-3 py-1.5 text-xs text-[#172B4D] focus:border-[#2563EB] focus:bg-white focus:outline-none"
          />
        </div>
        <select
          aria-label="Filter analysis status"
          value={statusFilter}
          onChange={(e) => onStatusChange(e.target.value)}
          className="rounded-lg border border-[#E5EAF2] bg-white px-2.5 py-1.5 text-xs text-[#172B4D]"
        >
          <option value="">All Statuses</option>
          <option value="DRAFT">DRAFT</option>
          <option value="PROCESSING">PROCESSING</option>
          <option value="COMPLETED">COMPLETED</option>
          <option value="FAILED">FAILED</option>
        </select>
        <select
          aria-label="Filter by date"
          value={daysFilter}
          onChange={(e) => onDaysChange(e.target.value)}
          className="rounded-lg border border-[#E5EAF2] bg-white px-2.5 py-1.5 text-xs text-[#172B4D]"
        >
          <option value="">All Dates</option>
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </select>
      </div>

      {/* List */}
      {isLoading ? (
        <div className="mt-4 space-y-2">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-16 animate-pulse rounded-xl bg-slate-100" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-4 rounded-xl border border-dashed border-[#E5EAF2] p-6 text-center text-xs text-[#718096]">
          No tender analyses match the current filters.
        </div>
      ) : (
        <div className="mt-4 space-y-2.5">
          {items.map((a) => (
            <div
              key={a.id}
              className="flex flex-col gap-3 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/60 p-3.5 transition hover:border-[#3B82F6] hover:bg-white sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/analyses/${a.id}`}
                    className="truncate text-sm font-semibold text-[#172B4D] hover:text-[#2563EB]"
                  >
                    {a.name}
                  </Link>
                  <StatusBadge label={a.status} />
                </div>
                <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-[#718096]">
                  <span className="font-mono">{a.tender_reference || 'No Ref'}</span>
                  <span>{a.procuring_department || 'Department N/A'}</span>
                  <span>Updated {new Date(a.updated_at).toLocaleDateString()}</span>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-3 text-xs">
                <div className="text-right">
                  <div className="text-[11px] text-[#718096]">
                    Docs: <span className="font-semibold text-[#172B4D]">{a.document_count}</span> ·
                    Reqs: <span className="font-semibold text-[#172B4D]">{a.requirement_count}</span>
                  </div>
                  <div className="text-[11px] text-[#718096]">
                    Critical Risks:{' '}
                    <span
                      className={`font-semibold ${
                        a.critical_risk_count > 0 ? 'text-[#DC2626]' : 'text-[#0F766E]'
                      }`}
                    >
                      {a.critical_risk_count}
                    </span>
                  </div>
                </div>
                <Link
                  to={`/analyses/${a.id}`}
                  className="rounded-lg border border-[#E5EAF2] bg-white px-3 py-1.5 text-xs font-semibold text-[#2563EB] hover:bg-[#EFF6FF]"
                >
                  Open Analysis
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

