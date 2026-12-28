import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  MessageSquareMore,
  Upload,
} from 'lucide-react';

export function QuickActions({ latestAnalysisId }: { latestAnalysisId?: string }) {
  const docTarget = latestAnalysisId ? `/analyses/${latestAnalysisId}` : '/analyses/new';

  const actions = [
    { label: 'New Tender Analysis', to: '/analyses/new', icon: FilePlus2 },
    { label: 'Upload Tender Document', to: docTarget, icon: Upload },
    { label: 'Review Critical Risks', to: '/knockout', icon: AlertTriangle },
    { label: 'Open Compliance Matrix', to: '/compliance', icon: FileSpreadsheet },
    { label: 'Generate Compliance Report', to: '/reports', icon: FileText },
    { label: 'Review Pre-Bid Queries', to: '/prebid', icon: MessageSquareMore },
  ];

  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <h2 className="text-base font-semibold text-[#172B4D]">Quick Actions</h2>
      <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
        {actions.map((act) => (
          <Link
            key={act.label}
            to={act.to}
            className="flex items-center gap-2 rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] px-3 py-2 text-xs font-medium text-[#172B4D] transition hover:border-[#2563EB] hover:bg-[#EFF6FF] hover:text-[#2563EB]"
          >
            <act.icon className="h-3.5 w-3.5 shrink-0 text-[#2563EB]" />
            <span className="truncate">{act.label}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}

