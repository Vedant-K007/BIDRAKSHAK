import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Play, Search, Sparkles } from 'lucide-react';
import { analysesApi, complianceApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import { EmptyState, ErrorAlert, LoadingState, PageHeader } from '@/components/common/StateFeedback';
import { StatusBadge } from '@/components/common/StatusBadge';
import type { ComplianceMatrixRowResponse } from '@/types/api';

export function ComplianceMatrix() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const [decisionFilter, setDecisionFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedRow, setSelectedRow] = useState<ComplianceMatrixRowResponse | null>(null);
  const [reviewNote, setReviewNote] = useState('');
  const [runError, setRunError] = useState<string | null>(null);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'selector'],
    queryFn: () => analysesApi.list({ limit: 50 }),
  });

  const analyses = analysesQuery.data?.items || [];
  const activeId = searchParams.get('analysisId') || analyses[0]?.id || '';

  const summaryQuery = useQuery({
    queryKey: ['compliance', 'summary', activeId],
    queryFn: () => complianceApi.summary(activeId),
    enabled: Boolean(activeId),
  });

  const matrixQuery = useQuery({
    queryKey: ['compliance', 'matrix', activeId],
    queryFn: () => complianceApi.listMatrix(activeId),
    enabled: Boolean(activeId),
  });

  const refreshCompliance = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['compliance', 'summary', activeId] }),
      queryClient.invalidateQueries({ queryKey: ['compliance', 'matrix', activeId] }),
    ]);
  };

  const runMutation = useMutation({
    mutationFn: (useSynthetic: boolean) => complianceApi.run(activeId, useSynthetic),
    onSuccess: async () => {
      setRunError(null);
      await refreshCompliance();
    },
    onError: (err) => setRunError(extractApiError(err)),
  });

  const reviewMutation = useMutation({
    mutationFn: ({
      decisionId,
      decision,
      note,
    }: {
      decisionId: string;
      decision?: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN';
      note: string;
    }) => complianceApi.reviewDecision(decisionId, { decision, user_review_note: note }),
    onSuccess: async (updated) => {
      setSelectedRow(updated);
      setReviewNote('');
      await refreshCompliance();
    },
  });

  const rows = useMemo(() => {
    const raw = matrixQuery.data || [];
    return raw.filter((r) => {
      if (decisionFilter && r.decision !== decisionFilter) return false;
      if (
        searchQuery &&
        !`${r.requirement_name} ${r.tender_condition || ''} ${r.reason} ${r.extracted_evidence || ''}`
          .toLowerCase()
          .includes(searchQuery.toLowerCase())
      ) {
        return false;
      }
      return true;
    });
  }, [matrixQuery.data, decisionFilter, searchQuery]);

  const summary = summaryQuery.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Compliance Matrix"
        description="Evidence-backed compliance verification comparing tender requirements against bidder supporting documents."
        actions={
          activeId ? (
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Select Analysis"
                value={activeId}
                onChange={(e) => setSearchParams({ analysisId: e.target.value })}
                className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs text-[#172B4D]"
              >
                {analyses.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={runMutation.isPending}
                onClick={() => runMutation.mutate(false)}
                className="inline-flex items-center gap-1.5 rounded-md bg-[#2563EB] px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" /> Run Compliance (Patram)
              </button>
              <button
                type="button"
                disabled={runMutation.isPending}
                onClick={() => runMutation.mutate(true)}
                className="inline-flex items-center gap-1.5 rounded-md border border-[#0891B2] bg-cyan-50 px-3 py-1.5 text-xs font-semibold text-[#0891B2] hover:bg-cyan-100 disabled:opacity-50"
              >
                <Sparkles className="h-3.5 w-3.5" /> Run Synthetic Fixture
              </button>
            </div>
          ) : undefined
        }
      />

      {runError && <ErrorAlert message={runError} />}

      {summary?.is_synthetic_fixture && (
        <div className="rounded-md border border-cyan-200 bg-cyan-50 px-4 py-2.5 text-xs text-cyan-900">
          <strong>SYNTHETIC FIXTURE MODE:</strong> Compliance decisions below are derived from explicitly labelled synthetic fixtures, not live Patram 1.5 weights.
        </div>
      )}

      {!activeId ? (
        <EmptyState
          title="No analyses found"
          description="Create an analysis, upload tender & supporting PDFs, and run extraction first."
          action={
            <Link
              to="/analyses/new"
              className="inline-flex items-center rounded-md bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white"
            >
              New Analysis
            </Link>
          }
        />
      ) : summaryQuery.isLoading || matrixQuery.isLoading ? (
        <LoadingState message="Loading compliance matrix..." />
      ) : (
        <>
          {summary && (
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Total</div>
                  <div className="mt-1 text-xl font-semibold text-[#172B4D]">{summary.total_requirements}</div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Accept</div>
                  <div className="mt-1 text-xl font-semibold text-emerald-700">{summary.accepted_count}</div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Review</div>
                  <div className="mt-1 text-xl font-semibold text-amber-700">{summary.review_count}</div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Abstain</div>
                  <div className="mt-1 text-xl font-semibold text-slate-600">{summary.abstained_count}</div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Missing Evidence</div>
                  <div className="mt-1 text-xl font-semibold text-[#172B4D]">{summary.missing_evidence_count}</div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
                  <div className="text-[11px] uppercase text-[#64748B]">Disqualification Gaps</div>
                  <div className="mt-1 text-xl font-semibold text-red-700">{summary.potential_disqualifications}</div>
                </div>
              </div>
              <p className="text-xs text-[#64748B]">{summary.disclaimer}</p>
            </div>
          )}

          {/* Filter Bar */}
          <div className="flex flex-col gap-3 rounded-lg border border-[#E2E8F0] bg-white p-3 sm:flex-row">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search requirement, condition, or evidence..."
                className="w-full rounded-md border border-[#E2E8F0] py-1.5 pl-9 pr-3 text-sm"
              />
            </div>
            <select
              aria-label="Filter by Decision"
              value={decisionFilter}
              onChange={(e) => setDecisionFilter(e.target.value)}
              className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Decisions</option>
              <option value="ACCEPT">ACCEPT</option>
              <option value="SEND_FOR_REVIEW">SEND FOR REVIEW</option>
              <option value="ABSTAIN">ABSTAIN</option>
            </select>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Matrix Table */}
            <div className="overflow-hidden rounded-lg border border-[#E2E8F0] bg-white lg:col-span-2">
              {rows.length === 0 ? (
                <div className="p-8 text-center text-sm text-[#64748B]">
                  No compliance decisions yet. Click <strong>Run Compliance</strong> above after extracting tender requirements.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-[#E2E8F0] bg-slate-50 uppercase text-[#64748B]">
                      <tr>
                        <th className="px-3 py-2.5">Requirement</th>
                        <th className="px-3 py-2.5">Tender Page</th>
                        <th className="px-3 py-2.5">Bidder Evidence</th>
                        <th className="px-3 py-2.5">Decision</th>
                        <th className="px-3 py-2.5">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E2E8F0]">
                      {rows.map((r) => (
                        <tr
                          key={r.id}
                          onClick={() => setSelectedRow(r)}
                          className={`cursor-pointer ${
                            selectedRow?.id === r.id ? 'bg-blue-50/50' : 'hover:bg-slate-50'
                          }`}
                        >
                          <td className="px-3 py-2.5 font-medium text-[#172B4D]">
                            {r.requirement_name}
                            <div className="text-[11px] font-normal text-[#64748B]">
                              {r.tender_condition || 'Not found'}
                            </div>
                          </td>
                          <td className="px-3 py-2.5 text-[#64748B]">
                            {r.tender_source_page ? `p.${r.tender_source_page}` : '—'}
                          </td>
                          <td className="px-3 py-2.5 text-[#64748B]">
                            {r.supporting_document_name
                              ? `${r.supporting_document_name} (p.${r.supporting_page})`
                              : 'Missing'}
                          </td>
                          <td className="px-3 py-2.5">
                            <StatusBadge label={r.decision} />
                          </td>
                          <td className="px-3 py-2.5 text-[#64748B]">
                            {r.recommended_action || '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Detail & Manual Review Panel */}
            <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
              <h3 className="text-sm font-semibold text-[#172B4D]">Evidence &amp; Decision Detail</h3>
              {!selectedRow ? (
                <p className="mt-2 text-xs text-[#64748B]">
                  Select any row in the Compliance Matrix to inspect its tender source, matched bidder evidence, and corrective action.
                </p>
              ) : (
                <div className="mt-3 space-y-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#172B4D]">{selectedRow.requirement_name}</span>
                    <StatusBadge label={selectedRow.decision} />
                  </div>
                  <div>
                    <div className="font-medium text-[#64748B]">Tender Clause (p.{selectedRow.tender_source_page ?? '—'})</div>
                    <p className="mt-0.5 rounded bg-slate-50 p-2 text-[#172B4D]">
                      {selectedRow.tender_source_text || 'Not extracted'}
                    </p>
                  </div>
                  <div>
                    <div className="font-medium text-[#64748B]">
                      Matched Bidder Evidence ({selectedRow.supporting_document_name || 'None'})
                    </div>
                    <p className="mt-0.5 rounded bg-slate-50 p-2 text-[#172B4D]">
                      {selectedRow.extracted_evidence || 'No supporting evidence matched.'}
                    </p>
                  </div>
                  <div>
                    <div className="font-medium text-[#64748B]">Verification Explanation</div>
                    <p className="mt-0.5 text-[#172B4D]">{selectedRow.reason}</p>
                  </div>
                  {selectedRow.recommended_action && (
                    <div className="rounded border border-amber-200 bg-amber-50 p-2.5 text-amber-900">
                      <strong>Recommended Action:</strong> {selectedRow.recommended_action}
                    </div>
                  )}
                  <Link
                    to={`/analyses/${selectedRow.analysis_id}`}
                    className="inline-block font-medium text-[#2563EB] hover:underline"
                  >
                    Open Source Document Viewer →
                  </Link>

                  <div className="border-t border-[#E2E8F0] pt-3">
                    <label className="mb-1 block font-medium text-[#172B4D]">Manual Review Note</label>
                    <textarea
                      rows={2}
                      value={reviewNote}
                      onChange={(e) => setReviewNote(e.target.value)}
                      placeholder="Record reviewer observation (preserves original decision)..."
                      className="w-full rounded border border-[#E2E8F0] p-2 text-xs"
                    />
                    <div className="mt-2 flex gap-2">
                      <button
                        type="button"
                        disabled={reviewNote.trim().length < 2 || reviewMutation.isPending}
                        onClick={() =>
                          reviewMutation.mutate({
                            decisionId: selectedRow.id,
                            decision: 'SEND_FOR_REVIEW',
                            note: reviewNote.trim(),
                          })
                        }
                        className="rounded border border-[#E2E8F0] px-2.5 py-1 text-xs font-medium hover:bg-slate-50 disabled:opacity-50"
                      >
                        Save Review Note
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
