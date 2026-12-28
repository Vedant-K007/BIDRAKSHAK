import { Link } from 'react-router-dom';
import { Clock } from 'lucide-react';
import type { DashboardActivityItem } from '@/types/api';

export function ActivityTimeline({
  items,
  isLoading,
}: {
  items: DashboardActivityItem[];
  isLoading: boolean;
}) {
  return (
    <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm">
      <div className="flex items-center gap-2">
        <Clock className="h-4 w-4 text-[#2563EB]" />
        <h2 className="text-base font-semibold text-[#172B4D]">Tender Activity Timeline</h2>
      </div>

      {isLoading ? (
        <p className="mt-3 text-xs text-[#718096]">Loading recent activity...</p>
      ) : items.length === 0 ? (
        <p className="mt-3 text-xs text-[#718096]">No recent audit events recorded yet.</p>
      ) : (
        <ul className="mt-3 space-y-2.5">
          {items.slice(0, 6).map((ev) => (
            <li
              key={ev.id}
              className="flex items-start justify-between gap-2 border-l-2 border-[#3B82F6] pl-3 text-xs"
            >
              <div className="min-w-0">
                <Link
                  to={ev.target_route}
                  className="font-medium text-[#172B4D] hover:text-[#2563EB]"
                >
                  {ev.description}
                </Link>
                {ev.analysis_name && (
                  <div className="truncate text-[11px] text-[#718096]">{ev.analysis_name}</div>
                )}
              </div>
              <span className="shrink-0 text-[10px] text-[#718096]">
                {new Date(ev.created_at).toLocaleTimeString([], {
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

