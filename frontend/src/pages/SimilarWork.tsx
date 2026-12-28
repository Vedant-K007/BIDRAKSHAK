import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Briefcase, CheckCircle2, RefreshCw } from 'lucide-react';
import { analysesApi, similarWorkApi } from '@/services/endpoints';
import type {
  ExperienceEvaluationResponse,
  ExperienceProjectResponse,
  SimilarWorkSummaryResponse,
} from '@/types/api';

const OUTCOME_BADGES: Record<string, string> = {
  QUALIFIED: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  NOT_QUALIFIED: 'bg-red-100 text-red-800 border-red-200',
  SEND_FOR_REVIEW: 'bg-amber-100 text-amber-800 border-amber-200',
  INSUFFICIENT_EVIDENCE: 'bg-slate-100 text-slate-700 border-slate-200',
};

export function SimilarWork() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [evaluationResult, setEvaluationResult] = useState<SimilarWorkSummaryResponse | null>(null);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'similar-work'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const projectsQuery = useQuery({
    queryKey: ['similar-work', 'projects', selectedAnalysisId],
    queryFn: () => similarWorkApi.listProjects(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const extractMutation = useMutation({
    mutationFn: () => similarWorkApi.extract(selectedAnalysisId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['similar-work', 'projects', selectedAnalysisId] });
    },
  });

  const evaluateMutation = useMutation({
    mutationFn: () => similarWorkApi.evaluate(selectedAnalysisId),
    onSuccess: (data) => {
      setEvaluationResult(data);
      queryClient.invalidateQueries({ queryKey: ['similar-work', 'projects', selectedAnalysisId] });
    },
  });

  const projects = projectsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <Briefcase className="h-4 w-4" />
            Tender-Specific Experience Qualification
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">Similar-Work Solver</h1>
          <p className="mt-1 text-sm text-slate-500">
            Evaluates bidder experience certificates against exact project count, value, date
            window, completion status, and aggregation rules.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => {
              setSelectedAnalysisId(e.target.value);
              setEvaluationResult(null);
            }}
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
            disabled={!selectedAnalysisId || extractMutation.isPending}
            onClick={() => extractMutation.mutate()}
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            Extract Projects
          </button>

          <button
            type="button"
            disabled={!selectedAnalysisId || evaluateMutation.isPending}
            onClick={() => evaluateMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${evaluateMutation.isPending ? 'animate-spin' : ''}`} />
            Evaluate Experience
          </button>
        </div>
      </div>

      {evaluationResult && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs text-slate-500">Overall Outcome</div>
            <div className="mt-1 text-lg font-bold text-[#172B4D]">
              {evaluationResult.overall_outcome}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs text-slate-500">Qualified / Required</div>
            <div className="mt-1 text-lg font-bold text-[#172B4D]">
              {evaluationResult.qualified_count} / {evaluationResult.required_project_count}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs text-slate-500">Aggregation Allowed</div>
            <div className="mt-1 text-lg font-bold text-[#172B4D]">
              {evaluationResult.aggregation_allowed ? 'Yes (Explicit)' : 'No'}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs text-slate-500">Tender Condition</div>
            <div className="mt-1 text-xs text-slate-700">
              {evaluationResult.tender_condition || 'No explicit experience clause found'}
            </div>
          </div>
        </div>
      )}

      {selectedAnalysisId && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-[#172B4D]">Extracted Experience Projects</h2>
          {projects.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">
              No experience projects extracted yet. Click Extract Projects to inspect uploaded
              experience certificates.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Project</th>
                    <th className="px-3 py-2">Client</th>
                    <th className="px-3 py-2">Value</th>
                    <th className="px-3 py-2">Completion</th>
                    <th className="px-3 py-2">References</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {projects.map((p: ExperienceProjectResponse) => (
                    <tr key={p.id}>
                      <td className="px-3 py-2 font-medium text-[#172B4D]">
                        {p.project_name}
                        {p.project_description && (
                          <div className="mt-0.5 text-[11px] text-slate-500">
                            {p.project_description.slice(0, 100)}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {p.client_name || '—'}
                        {p.client_category && (
                          <div className="text-[11px] text-slate-500">{p.client_category}</div>
                        )}
                      </td>
                      <td className="px-3 py-2">{p.contract_value_raw || '—'}</td>
                      <td className="px-3 py-2">
                        {p.completion_status} {p.completion_date_raw ? `(${p.completion_date_raw})` : ''}
                      </td>
                      <td className="px-3 py-2 text-slate-500">
                        p.{p.page_number} · WO: {p.work_order_ref || p.work_order_number || 'Missing'} ·
                        CC: {p.completion_cert_ref || 'Missing'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {evaluationResult && evaluationResult.evaluations.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-[#172B4D]">
            <CheckCircle2 className="h-4 w-4 text-cyan-700" />
            Project-by-Project Evaluation Results
          </h2>
          <div className="mt-4 space-y-3">
            {evaluationResult.evaluations.map((ev: ExperienceEvaluationResponse) => (
              <div key={ev.id} className="rounded-lg border border-slate-200 p-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#172B4D]">
                    {ev.project_name || ev.certificate_id}
                  </span>
                  <span
                    className={`inline-flex rounded-full border px-2 py-0.5 font-medium ${
                      OUTCOME_BADGES[ev.qualification_status] ?? OUTCOME_BADGES.INSUFFICIENT_EVIDENCE
                    }`}
                  >
                    {ev.qualification_status}
                  </span>
                </div>
                <p className="mt-1 text-slate-700">{ev.reason}</p>
                <div className="mt-2 flex flex-wrap gap-3 text-[11px]">
                  <span className="text-emerald-700">
                    Passed: {ev.checks_passed.length ? ev.checks_passed.join(', ') : 'None'}
                  </span>
                  <span className="text-red-700">
                    Failed/Missing: {ev.checks_failed.length ? ev.checks_failed.join(', ') : 'None'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
