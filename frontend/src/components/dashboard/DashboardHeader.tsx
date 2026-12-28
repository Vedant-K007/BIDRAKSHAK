import { Link } from 'react-router-dom';
import { FilePlus2, RefreshCw } from 'lucide-react';

interface DashboardHeaderProps {
  isConnected: boolean;
  isRefreshing: boolean;
  onRefresh: () => void;
}

export function DashboardHeader({ isConnected, isRefreshing, onRefresh }: DashboardHeaderProps) {
  return (
    <div className="flex flex-col gap-4 rounded-2xl border border-[#E5EAF2] bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-2.5">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#06B6D4]">
            Procurement Intelligence Command Center
          </span>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ${
              isConnected ? 'bg-teal-50 text-[#0F766E]' : 'bg-amber-50 text-[#D97706]'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                isConnected ? 'bg-[#0F766E]' : 'bg-[#D97706]'
              }`}
            />
            {isConnected ? 'Backend Connected' : 'Checking Connection'}
          </span>
        </div>
        <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-[#172B4D] sm:text-[28px]">
          Your Procurement Intelligence Center
        </h1>
        <p className="mt-1 text-sm text-[#718096]">
          Monitor tender readiness, uncover compliance gaps and resolve rejection risks before
          submission.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center gap-2 rounded-lg border border-[#E5EAF2] bg-white px-3.5 py-2 text-sm font-medium text-[#172B4D] hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 text-[#718096] ${isRefreshing ? 'animate-spin' : ''}`} />
          Refresh
        </button>
        <Link
          to="/analyses/new"
          className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
        >
          <FilePlus2 className="h-4 w-4" />
          New Tender Analysis
        </Link>
      </div>
    </div>
  );
}

