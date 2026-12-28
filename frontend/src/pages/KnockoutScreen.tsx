import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { analysesApi, knockoutApi } from '@/services/endpoints';
import type { KnockoutFindingResponse } from '@/types/api';

const SEVERITY_BADGES: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-800 border-red-200',
  HIGH: 'bg-orange-100 text-orange-800 border-orange-200',
  MEDIUM: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

export function KnockoutScreen() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'knockout'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const readinessQuery = useQuery({
    queryKey: ['knockout', 'readiness', selectedAnalysisId],
    queryFn: () => knockoutApi.getReadiness(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const screenMutation = useMutation({
    mutationFn: () => knockoutApi.screen(selectedAnalysisId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knockout', 'readiness', selectedAnalysisId] });
    },
  });

  const actionMutation = useMutation({
    mutationFn: ({
      findingId,
      status,
    }: {
      findingId: string;
      status: 'PENDING' | 'IN_PROGRESS' | 'RESOLVED';
    }) => knockoutApi.updateAction(findingId, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knockout', 'readiness', selectedAnalysisId] });
    },
  });

  const data = readinessQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-red-700">
            <AlertTriangle className="h-4 w-4" />
            Pre-Bid Disqualification Screening
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">Knockout-First Screening</h1>
          <p className="mt-1 text-sm text-slate-500">
            Prioritizes potential disqualifiers, missing mandatory proofs, and unresolved
            amendments before bid preparation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => setSelectedAnalysisId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            {analysesQuery.data?.items?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.status})
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={!selectedAnalysisId || screenMutation.isPending}
            onClick={() => screenMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${screenMutation.isPending ? 'animate-spin' : ''}`} />
            Run Screening
          </button>
        </div>
      </div>

      {data && (
        <>
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
            {data.disclaimer}
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Critical Unresolved</div>
              <div className="mt-1 text-2xl font-bold text-red-700">
                {data.critical_unresolved_conditions}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Potential Knockouts</div>
              <div className="mt-1 text-2xl font-bold text-[#172B4D]">
                {data.potential_knockout_risks}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Missing Mandatory Docs</div>
              <div className="mt-1 text-2xl font-bold text-orange-700">
                {data.missing_mandatory_documents}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Supported Conditions</div>
              <div className="mt-1 text-2xl font-bold text-emerald-700">
                {data.conditions_supported_by_evidence}
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold text-[#172B4D]">
              Prioritized Knockout Findings ({data.findings.length})
            </h2>
            {data.findings.length === 0 ? (
              <p className="mt-3 text-xs text-slate-500">No knockout risks identified.</p>
            ) : (
              <div className="mt-4 space-y-3">
                {data.findings.map((f: KnockoutFindingResponse) => (
                  <div key={f.id} className="rounded-lg border border-slate-200 p-4 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-slate-100 px-2 py-0.5 font-mono font-semibold text-slate-700">
                          P{f.priority_rank}
                        </span>
                        <span
                          className={`inline-flex rounded-full border px-2 py-0.5 font-medium ${
                            SEVERITY_BADGES[f.severity] ?? SEVERITY_BADGES.MEDIUM
                          }`}
                        >
                          {f.severity}
                        </span>
                        <span className="font-semibold text-[#172B4D]">{f.category}</span>
                      </div>

                      <select
                        aria-label={`Action status for ${f.category}`}
                        value={f.action_status}
                        onChange={(e) =>
                          actionMutation.mutate({
                            findingId: f.id,
                            status: e.target.value as 'PENDING' | 'IN_PROGRESS' | 'RESOLVED',
                          })
                        }
                        className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                      >
                        <option value="PENDING">PENDING</option>
                        <option value="IN_PROGRESS">IN_PROGRESS</option>
                        <option value="RESOLVED">RESOLVED</option>
                      </select>
                    </div>
                    <p className="mt-2 font-medium text-slate-800">
                      Clause {f.source_page ? `(p.${f.source_page})` : ''}: {f.tender_clause}
                    </p>
                    <p className="mt-1 text-slate-600">{f.reason_for_criticality}</p>
                    <p className="mt-1 text-blue-700">Action: {f.corrective_action}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
