import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertOctagon,
  CheckCircle2,
  FileWarning,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import { analysesApi, reliabilityApi } from '@/services/endpoints';
import type {
  DecisionProvenanceResponse,
  ReliabilityFindingResponse,
} from '@/types/api';

const SEVERITY_BADGES: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-800 border-red-200',
  HIGH: 'bg-orange-100 text-orange-800 border-orange-200',
  MEDIUM: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

const DECISION_BADGES: Record<string, string> = {
  ACCEPT: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  SEND_FOR_REVIEW: 'bg-amber-100 text-amber-800 border-amber-200',
  ABSTAIN: 'bg-red-100 text-red-800 border-red-200',
};

export function ReliabilityDashboard() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [severityFilter, setSeverityFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');

  const [resolvingFindingId, setResolvingFindingId] = useState<string | null>(null);
  const [resolutionNote, setResolutionNote] = useState<string>('');

  const [overridingDecisionId, setOverridingDecisionId] = useState<string | null>(null);
  const [overrideDecision, setOverrideDecision] = useState<'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN'>(
    'SEND_FOR_REVIEW'
  );
  const [overrideReason, setOverrideReason] = useState<string>('');
  const [actionError, setActionError] = useState<string | null>(null);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'reliability-selector'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const dashboardQuery = useQuery({
    queryKey: ['reliability', 'dashboard', selectedAnalysisId],
    queryFn: () => reliabilityApi.getDashboard(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const findingsQuery = useQuery({
    queryKey: ['reliability', 'findings', selectedAnalysisId, severityFilter, statusFilter],
    queryFn: () =>
      reliabilityApi.listFindings(selectedAnalysisId, {
        severity: severityFilter || undefined,
        resolution_status: statusFilter || undefined,
      }),
    enabled: Boolean(selectedAnalysisId),
  });

  const provenanceQuery = useQuery({
    queryKey: ['reliability', 'provenance', selectedAnalysisId],
    queryFn: () => reliabilityApi.listProvenance(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ['reliability', 'dashboard', selectedAnalysisId] });
    queryClient.invalidateQueries({ queryKey: ['reliability', 'findings', selectedAnalysisId] });
    queryClient.invalidateQueries({ queryKey: ['reliability', 'provenance', selectedAnalysisId] });
  };

  const validateMutation = useMutation({
    mutationFn: () => reliabilityApi.validate(selectedAnalysisId),
    onSuccess: () => {
      setActionError(null);
      invalidateAll();
    },
    onError: (err: Error) => {
      setActionError(err.message || 'Reliability validation failed.');
    },
  });

  const resolveMutation = useMutation({
    mutationFn: ({ findingId, note }: { findingId: string; note: string }) =>
      reliabilityApi.resolveFinding(findingId, { resolution_note: note }),
    onSuccess: () => {
      setActionError(null);
      setResolvingFindingId(null);
      setResolutionNote('');
      invalidateAll();
    },
    onError: (err: Error) => {
      setActionError(err.message || 'Failed to resolve finding.');
    },
  });

  const overrideMutation = useMutation({
    mutationFn: ({
      decisionId,
      decision,
      reason,
    }: {
      decisionId: string;
      decision: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN';
      reason: string;
    }) =>
      reliabilityApi.overrideDecision(decisionId, {
        override_decision: decision,
        override_reason: reason,
      }),
    onSuccess: () => {
      setActionError(null);
      setOverridingDecisionId(null);
      setOverrideReason('');
      invalidateAll();
    },
    onError: (err: Error) => {
      setActionError(err.message || 'Failed to record human override.');
    },
  });

  const dashboard = dashboardQuery.data;
  const findings = findingsQuery.data ?? [];
  const provenance = provenanceQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <ShieldCheck className="h-4 w-4" />
            Track 3 — Zero Silent Errors
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">
            Zero Silent Errors Reliability Engine
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Independent decision validation, unsupported ACCEPT blocking, provenance checks, and
            human-review audit trail.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => setSelectedAnalysisId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-blue-600 focus:outline-none"
          >
            {analysesQuery.isLoading && <option value="">Loading analyses...</option>}
            {!analysesQuery.isLoading && !analysesQuery.data?.items?.length && (
              <option value="">No analyses available</option>
            )}
            {analysesQuery.data?.items?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.status})
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={!selectedAnalysisId || validateMutation.isPending}
            onClick={() => validateMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${validateMutation.isPending ? 'animate-spin' : ''}`} />
            {validateMutation.isPending ? 'Validating...' : 'Run Reliability Validation'}
          </button>
        </div>
      </div>

      {actionError && (
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          {actionError}
        </div>
      )}

      {!selectedAnalysisId && !analysesQuery.isLoading && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Create an analysis and run compliance matching to inspect reliability validation results.
        </div>
      )}

      {selectedAnalysisId && dashboard && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Decisions Validated</span>
              <ShieldCheck className="h-4 w-4 text-blue-600" />
            </div>
            <p className="mt-2 text-2xl font-bold text-[#172B4D]">
              {dashboard.total_decisions_validated}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              ACCEPT: {dashboard.accept_count} · REVIEW: {dashboard.send_for_review_count} ·
              ABSTAIN: {dashboard.abstain_count}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Unsupported ACCEPT Blocked</span>
              <AlertOctagon className="h-4 w-4 text-red-600" />
            </div>
            <p className="mt-2 text-2xl font-bold text-red-700">
              {dashboard.unsupported_accept_blocked}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Downgraded to ABSTAIN or SEND_FOR_REVIEW
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Invalid Source References</span>
              <FileWarning className="h-4 w-4 text-orange-600" />
            </div>
            <p className="mt-2 text-2xl font-bold text-[#172B4D]">
              {dashboard.invalid_source_references}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Missing or out-of-bounds page references
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Contradictions Detected</span>
              <ShieldAlert className="h-4 w-4 text-amber-600" />
            </div>
            <p className="mt-2 text-2xl font-bold text-[#172B4D]">
              {dashboard.contradictions_detected}
            </p>
            <p className="mt-1 text-xs text-slate-500">Cross-document evidence conflicts</p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Stale Decisions Identified</span>
              <RefreshCw className="h-4 w-4 text-cyan-700" />
            </div>
            <p className="mt-2 text-2xl font-bold text-[#172B4D]">
              {dashboard.stale_decisions_identified}
            </p>
            <p className="mt-1 text-xs text-slate-500">Superseded by newer clauses or edits</p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Open Critical Findings</span>
              <CheckCircle2 className="h-4 w-4 text-slate-500" />
            </div>
            <p className="mt-2 text-2xl font-bold text-[#172B4D]">
              {dashboard.unresolved_critical_findings}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Total open findings: {dashboard.total_open_findings}
            </p>
          </div>
        </div>
      )}

      {selectedAnalysisId && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-semibold text-[#172B4D]">Reliability Findings</h2>
              <p className="text-xs text-slate-500">
                Every detected silent-error risk, missing reference, or contradiction with
                recommended remediation.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <select
                aria-label="Filter by severity"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-700"
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
              <select
                aria-label="Filter by resolution status"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-700"
              >
                <option value="">All Statuses</option>
                <option value="OPEN">OPEN</option>
                <option value="RESOLVED">RESOLVED</option>
              </select>
            </div>
          </div>

          {findingsQuery.isLoading ? (
            <p className="mt-4 text-sm text-slate-500">Loading findings...</p>
          ) : findings.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No reliability findings match the selected filters.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Reason Code</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Explanation</th>
                    <th className="px-4 py-3">References</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {findings.map((f: ReliabilityFindingResponse) => (
                    <tr key={f.id} className="align-top">
                      <td className="px-4 py-3 font-mono text-xs font-medium text-[#172B4D]">
                        {f.reason_code}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${
                            SEVERITY_BADGES[f.severity] ?? SEVERITY_BADGES.LOW
                          }`}
                        >
                          {f.severity}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-700">
                        <p>{f.explanation}</p>
                        <p className="mt-1 text-slate-500">
                          Action: <span className="font-medium">{f.recommended_action}</span>
                        </p>
                        {f.resolution_note && (
                          <p className="mt-1 text-emerald-700">
                            Resolution note: {f.resolution_note}
                          </p>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {f.page_references.length > 0 ? f.page_references.join(', ') : 'None'}
                      </td>
                      <td className="px-4 py-3 text-xs font-medium">
                        <span
                          className={
                            f.resolution_status === 'RESOLVED'
                              ? 'text-emerald-700'
                              : 'text-amber-700'
                          }
                        >
                          {f.resolution_status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs">
                        {f.resolution_status === 'OPEN' && (
                          <>
                            {resolvingFindingId === f.id ? (
                              <div className="space-y-2">
                                <input
                                  type="text"
                                  value={resolutionNote}
                                  onChange={(e) => setResolutionNote(e.target.value)}
                                  placeholder="Enter resolution note"
                                  className="w-44 rounded border border-slate-300 px-2 py-1 text-xs"
                                />
                                <div className="flex gap-1">
                                  <button
                                    type="button"
                                    disabled={
                                      resolutionNote.trim().length < 2 || resolveMutation.isPending
                                    }
                                    onClick={() =>
                                      resolveMutation.mutate({
                                        findingId: f.id,
                                        note: resolutionNote.trim(),
                                      })
                                    }
                                    className="rounded bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                                  >
                                    Save
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setResolvingFindingId(null);
                                      setResolutionNote('');
                                    }}
                                    className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600"
                                  >
                                    Cancel
                                  </button>
                                </div>
                              </div>
                            ) : (
                              <button
                                type="button"
                                onClick={() => setResolvingFindingId(f.id)}
                                className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                              >
                                Resolve
                              </button>
                            )}
                          </>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {selectedAnalysisId && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div>
            <h2 className="text-base font-semibold text-[#172B4D]">
              Decision Provenance & Human Review Overrides
            </h2>
            <p className="text-xs text-slate-500">
              Full trace from tender clause and supporting evidence to validated decision. Human
              overrides are recorded separately without overwriting system decisions.
            </p>
          </div>

          {provenanceQuery.isLoading ? (
            <p className="mt-4 text-sm text-slate-500">Loading provenance records...</p>
          ) : provenance.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No decision provenance records yet. Click Run Reliability Validation above.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Requirement</th>
                    <th className="px-4 py-3">Tender / Supporting Source</th>
                    <th className="px-4 py-3">Proposed → Validated</th>
                    <th className="px-4 py-3">Checks & Rule Ver.</th>
                    <th className="px-4 py-3">Human Override</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {provenance.map((p: DecisionProvenanceResponse) => (
                    <tr key={p.id} className="align-top">
                      <td className="px-4 py-3 text-xs font-medium text-[#172B4D]">
                        {p.requirement_name}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>
                          Tender: {p.tender_clause ? `"${p.tender_clause}"` : 'N/A'} (p.
                          {p.tender_source_page ?? '?'})
                        </div>
                        <div className="mt-1">
                          Support: {p.supporting_document ?? 'None'}{' '}
                          {p.supporting_page ? `(p.${p.supporting_page})` : ''}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${
                              DECISION_BADGES[p.proposed_decision] ?? 'bg-slate-100 text-slate-700'
                            }`}
                          >
                            {p.proposed_decision}
                          </span>
                          <span className="text-slate-400">→</span>
                          <span
                            className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${
                              DECISION_BADGES[p.validated_decision] ?? 'bg-slate-100 text-slate-700'
                            }`}
                          >
                            {p.validated_decision}
                          </span>
                        </div>
                        {p.was_downgraded && p.downgrade_reason && (
                          <p className="mt-1 text-red-700">Downgraded: {p.downgrade_reason}</p>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        <div>Rule v{p.rule_version}</div>
                        {p.failed_checks.length > 0 ? (
                          <div className="mt-1 text-red-700">
                            Failed: {p.failed_checks.join(', ')}
                          </div>
                        ) : (
                          <div className="mt-1 text-emerald-700">All checks passed</div>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs">
                        {p.human_override_decision ? (
                          <div className="space-y-1">
                            <span
                              className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${
                                DECISION_BADGES[p.human_override_decision] ??
                                'bg-slate-100 text-slate-700'
                              }`}
                            >
                              {p.human_override_decision}
                            </span>
                            <p className="text-slate-600">{p.human_override_reason}</p>
                          </div>
                        ) : overridingDecisionId === p.decision_id ? (
                          <div className="space-y-2">
                            <select
                              aria-label="Override decision"
                              value={overrideDecision}
                              onChange={(e) =>
                                setOverrideDecision(
                                  e.target.value as 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN'
                                )
                              }
                              className="w-40 rounded border border-slate-300 px-2 py-1 text-xs"
                            >
                              <option value="ACCEPT">ACCEPT</option>
                              <option value="SEND_FOR_REVIEW">SEND_FOR_REVIEW</option>
                              <option value="ABSTAIN">ABSTAIN</option>
                            </select>
                            <input
                              type="text"
                              value={overrideReason}
                              onChange={(e) => setOverrideReason(e.target.value)}
                              placeholder="Justification for override"
                              className="w-40 rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                            <div className="flex gap-1">
                              <button
                                type="button"
                                disabled={
                                  overrideReason.trim().length < 3 || overrideMutation.isPending
                                }
                                onClick={() =>
                                  overrideMutation.mutate({
                                    decisionId: p.decision_id,
                                    decision: overrideDecision,
                                    reason: overrideReason.trim(),
                                  })
                                }
                                className="rounded bg-[#2563EB] px-2 py-1 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                              >
                                Confirm
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  setOverridingDecisionId(null);
                                  setOverrideReason('');
                                }}
                                className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-600"
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setOverridingDecisionId(p.decision_id)}
                            className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                          >
                            Override
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
