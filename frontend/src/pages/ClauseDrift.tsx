import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, GitCompare, History, RefreshCw } from 'lucide-react';
import { analysesApi, clausedriftApi } from '@/services/endpoints';
import type { AffectedRequirementResponse, ClauseDiffResponse, TenderVersionResponse } from '@/types/api';

const CLASS_BADGES: Record<string, string> = {
  ADDED: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  REMOVED: 'bg-red-100 text-red-800 border-red-200',
  MODIFIED: 'bg-amber-100 text-amber-800 border-amber-200',
  RENUMBERED: 'bg-blue-100 text-blue-800 border-blue-200',
  AMBIGUOUS: 'bg-purple-100 text-purple-800 border-purple-200',
  UNCHANGED: 'bg-slate-100 text-slate-600 border-slate-200',
};

export function ClauseDrift() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [baseVersionId, setBaseVersionId] = useState<string>('');
  const [targetVersionId, setTargetVersionId] = useState<string>('');
  const [classificationFilter, setClassificationFilter] = useState<string>('');
  const [staleOnly, setStaleOnly] = useState<boolean>(false);

  const [newDocId, setNewDocId] = useState<string>('');
  const [newVerId, setNewVerId] = useState<string>('v1.1-CORR1');
  const [newVerType, setNewVerType] = useState<string>('CORRIGENDUM');
  const [supersessionNote, setSupersessionNote] = useState<string>('');

  const [resolvingDiffId, setResolvingDiffId] = useState<string | null>(null);
  const [reviewerNote, setReviewerNote] = useState<string>('');
  const [actionError, setActionError] = useState<string | null>(null);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'clausedrift'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const docsQuery = useQuery({
    queryKey: ['documents', selectedAnalysisId],
    queryFn: () => analysesApi.listDocuments(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const versionsQuery = useQuery({
    queryKey: ['clausedrift', 'versions', selectedAnalysisId],
    queryFn: () => clausedriftApi.listVersions(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  useEffect(() => {
    const vers = versionsQuery.data ?? [];
    if (vers.length >= 1 && !baseVersionId) {
      setBaseVersionId(vers[0].id);
    }
    if (vers.length >= 2 && !targetVersionId) {
      setTargetVersionId(vers[vers.length - 1].id);
    }
  }, [versionsQuery.data, baseVersionId, targetVersionId]);

  const diffsQuery = useQuery({
    queryKey: ['clausedrift', 'diffs', selectedAnalysisId, classificationFilter, staleOnly],
    queryFn: () =>
      clausedriftApi.listDiffs(selectedAnalysisId, {
        classification: classificationFilter || undefined,
        stale_only: staleOnly,
      }),
    enabled: Boolean(selectedAnalysisId),
  });

  const affectedQuery = useQuery({
    queryKey: ['clausedrift', 'affected', selectedAnalysisId],
    queryFn: () => clausedriftApi.listAffectedRequirements(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ['clausedrift', 'versions', selectedAnalysisId] });
    queryClient.invalidateQueries({ queryKey: ['clausedrift', 'diffs', selectedAnalysisId] });
    queryClient.invalidateQueries({ queryKey: ['clausedrift', 'affected', selectedAnalysisId] });
  };

  const createVersionMutation = useMutation({
    mutationFn: () =>
      clausedriftApi.createVersion(selectedAnalysisId, {
        document_id: newDocId,
        version_identifier: newVerId.trim(),
        version_type: newVerType,
        previous_version_id: baseVersionId || null,
        supersession_note: supersessionNote.trim() || null,
      }),
    onSuccess: () => {
      setActionError(null);
      setSupersessionNote('');
      invalidateAll();
    },
    onError: (err: Error) => setActionError(err.message || 'Failed to register version.'),
  });

  const compareMutation = useMutation({
    mutationFn: () =>
      clausedriftApi.compareVersions(selectedAnalysisId, {
        base_version_id: baseVersionId,
        target_version_id: targetVersionId,
      }),
    onSuccess: () => {
      setActionError(null);
      invalidateAll();
    },
    onError: (err: Error) => setActionError(err.message || 'Comparison failed.'),
  });

  const reevaluateMutation = useMutation({
    mutationFn: (diffId: string) => clausedriftApi.reevaluateDiff(diffId),
    onSuccess: () => {
      setActionError(null);
      invalidateAll();
    },
    onError: (err: Error) => setActionError(err.message || 'Re-evaluation failed.'),
  });

  const resolvePrecedenceMutation = useMutation({
    mutationFn: ({ diffId, note }: { diffId: string; note: string }) =>
      clausedriftApi.resolvePrecedence(diffId, {
        precedence_status: 'RESOLVED',
        reviewer_note: note,
      }),
    onSuccess: () => {
      setActionError(null);
      setResolvingDiffId(null);
      setReviewerNote('');
      invalidateAll();
    },
    onError: (err: Error) => setActionError(err.message || 'Failed to resolve precedence.'),
  });

  const versions = versionsQuery.data ?? [];
  const diffs = diffsQuery.data ?? [];
  const affected = affectedQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <GitCompare className="h-4 w-4" />
            Corrigendum & Amendment Intelligence
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">ClauseDrift Workspace</h1>
          <p className="mt-1 text-sm text-slate-500">
            Compare tender versions side by side, detect stale compliance decisions, and manage
            amendment precedence.
          </p>
        </div>

        <select
          aria-label="Select analysis"
          value={selectedAnalysisId}
          onChange={(e) => {
            setSelectedAnalysisId(e.target.value);
            setBaseVersionId('');
            setTargetVersionId('');
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
        >
          {analysesQuery.data?.items?.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name} ({a.status})
            </option>
          ))}
        </select>
      </div>

      {actionError && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          {actionError}
        </div>
      )}

      {selectedAnalysisId && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Version Timeline */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-1">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
              <History className="h-4 w-4 text-blue-600" />
              Version Timeline
            </h2>
            <div className="mt-3 space-y-3">
              {versions.length === 0 ? (
                <p className="text-xs text-slate-500">No tender versions registered yet.</p>
              ) : (
                versions.map((v: TenderVersionResponse) => (
                  <div key={v.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex items-center justify-between font-semibold text-[#172B4D]">
                      <span>{v.version_identifier}</span>
                      <span className="rounded bg-white px-2 py-0.5 text-[11px] text-slate-600 border border-slate-200">
                        {v.version_type}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600">{v.source_filename}</p>
                    <p className="mt-1 text-slate-500">
                      Clauses: {v.clause_count} · Precedence: {v.precedence_status}
                    </p>
                  </div>
                ))
              )}
            </div>

            <div className="mt-4 border-t border-slate-200 pt-4 space-y-2">
              <div className="text-xs font-semibold text-slate-700">Register Tender Version</div>
              <select
                aria-label="Select document"
                value={newDocId}
                onChange={(e) => setNewDocId(e.target.value)}
                className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              >
                <option value="">Select uploaded document...</option>
                {docsQuery.data?.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_filename} ({d.doc_role})
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="text"
                  value={newVerId}
                  onChange={(e) => setNewVerId(e.target.value)}
                  placeholder="Version ID"
                  className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
                />
                <select
                  aria-label="Version type"
                  value={newVerType}
                  onChange={(e) => setNewVerType(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1.5 text-xs"
                >
                  <option value="ORIGINAL_TENDER">ORIGINAL_TENDER</option>
                  <option value="CORRIGENDUM">CORRIGENDUM</option>
                  <option value="AMENDMENT">AMENDMENT</option>
                  <option value="REVISED_SCHEDULE">REVISED_SCHEDULE</option>
                  <option value="CLARIFICATION">CLARIFICATION</option>
                </select>
              </div>
              <input
                type="text"
                value={supersessionNote}
                onChange={(e) => setSupersessionNote(e.target.value)}
                placeholder="Supersession note (optional)"
                className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                disabled={!newDocId || !newVerId.trim() || createVersionMutation.isPending}
                onClick={() => createVersionMutation.mutate()}
                className="w-full rounded-lg bg-[#10243A] px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {createVersionMutation.isPending ? 'Registering...' : 'Register Version'}
              </button>
            </div>
          </div>

          {/* Compare Controls & Impact Analysis */}
          <div className="space-y-6 lg:col-span-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label="Base version"
                    value={baseVersionId}
                    onChange={(e) => setBaseVersionId(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-1.5 text-xs"
                  >
                    <option value="">Base version...</option>
                    {versions.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.version_identifier}
                      </option>
                    ))}
                  </select>
                  <span className="text-xs text-slate-400">vs</span>
                  <select
                    aria-label="Target version"
                    value={targetVersionId}
                    onChange={(e) => setTargetVersionId(e.target.value)}
                    className="rounded border border-slate-300 px-3 py-1.5 text-xs"
                  >
                    <option value="">Target version...</option>
                    {versions.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.version_identifier}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    disabled={!baseVersionId || !targetVersionId || compareMutation.isPending}
                    onClick={() => compareMutation.mutate()}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#2563EB] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${compareMutation.isPending ? 'animate-spin' : ''}`} />
                    Compare Versions
                  </button>
                </div>

                <div className="flex items-center gap-2">
                  <select
                    aria-label="Filter classification"
                    value={classificationFilter}
                    onChange={(e) => setClassificationFilter(e.target.value)}
                    className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
                  >
                    <option value="">All Changes</option>
                    <option value="MODIFIED">MODIFIED</option>
                    <option value="ADDED">ADDED</option>
                    <option value="REMOVED">REMOVED</option>
                    <option value="RENUMBERED">RENUMBERED</option>
                    <option value="AMBIGUOUS">AMBIGUOUS</option>
                    <option value="UNCHANGED">UNCHANGED</option>
                  </select>
                  <label className="flex items-center gap-1.5 text-xs text-slate-700">
                    <input
                      type="checkbox"
                      checked={staleOnly}
                      onChange={(e) => setStaleOnly(e.target.checked)}
                    />
                    Stale Only
                  </label>
                </div>
              </div>

              {/* Side-by-Side Diffs */}
              <div className="mt-4 space-y-4">
                {diffs.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    No clause diffs recorded yet. Select two versions and click Compare Versions.
                  </p>
                ) : (
                  diffs.map((d: ClauseDiffResponse) => (
                    <div key={d.id} className="rounded-lg border border-slate-200 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span
                            className={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${
                              CLASS_BADGES[d.change_classification] ?? CLASS_BADGES.UNCHANGED
                            }`}
                          >
                            {d.change_classification}
                          </span>
                          {d.impacted_category && (
                            <span className="rounded bg-cyan-50 px-2 py-0.5 text-xs font-medium text-cyan-800">
                              {d.impacted_category}
                            </span>
                          )}
                          {d.stale_decision_flagged && (
                            <span className="inline-flex items-center gap-1 rounded bg-red-50 px-2 py-0.5 text-xs font-medium text-red-700">
                              <AlertTriangle className="h-3 w-3" />
                              Stale Decision
                            </span>
                          )}
                          {d.precedence_status === 'AMBIGUOUS' && (
                            <span className="rounded bg-purple-50 px-2 py-0.5 text-xs font-medium text-purple-800">
                              Ambiguous Precedence
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-slate-500">Review: {d.review_status}</span>
                          {d.stale_decision_flagged && (
                            <button
                              type="button"
                              disabled={reevaluateMutation.isPending}
                              onClick={() => reevaluateMutation.mutate(d.id)}
                              className="rounded bg-[#2563EB] px-2.5 py-1 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                            >
                              Re-evaluate
                            </button>
                          )}
                          {d.precedence_status === 'AMBIGUOUS' && (
                            <button
                              type="button"
                              onClick={() => setResolvingDiffId(d.id)}
                              className="rounded border border-purple-300 px-2.5 py-1 text-xs font-medium text-purple-700 hover:bg-purple-50"
                            >
                              Resolve Precedence
                            </button>
                          )}
                        </div>
                      </div>

                      <p className="mt-2 text-xs text-slate-600">{d.change_summary}</p>

                      {resolvingDiffId === d.id && (
                        <div className="mt-3 flex flex-wrap items-center gap-2 rounded bg-purple-50 p-2.5">
                          <input
                            type="text"
                            value={reviewerNote}
                            onChange={(e) => setReviewerNote(e.target.value)}
                            placeholder="Explain precedence resolution"
                            className="flex-1 rounded border border-purple-300 bg-white px-2.5 py-1 text-xs"
                          />
                          <button
                            type="button"
                            disabled={reviewerNote.trim().length < 2}
                            onClick={() =>
                              resolvePrecedenceMutation.mutate({
                                diffId: d.id,
                                note: reviewerNote.trim(),
                              })
                            }
                            className="rounded bg-purple-700 px-2.5 py-1 text-xs font-medium text-white"
                          >
                            Save
                          </button>
                          <button
                            type="button"
                            onClick={() => setResolvingDiffId(null)}
                            className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                          >
                            Cancel
                          </button>
                        </div>
                      )}

                      <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                        <div className="rounded border border-slate-200 bg-red-50/40 p-3">
                          <div className="text-[11px] font-semibold uppercase text-slate-500">
                            Previous Clause {d.previous_source_page ? `(p.${d.previous_source_page})` : ''}
                          </div>
                          <p className="mt-1 text-xs text-slate-800">
                            {d.previous_text || '— (Not present in base version)'}
                          </p>
                        </div>
                        <div className="rounded border border-slate-200 bg-emerald-50/40 p-3">
                          <div className="text-[11px] font-semibold uppercase text-slate-500">
                            Updated Clause {d.new_source_page ? `(p.${d.new_source_page})` : ''}
                          </div>
                          <p className="mt-1 text-xs text-slate-800">
                            {d.new_text || '— (Removed in target version)'}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Impact Analysis Panel */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
                <CheckCircle2 className="h-4 w-4 text-cyan-700" />
                Impact Analysis Panel
              </h2>
              {affected.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">No affected requirements detected yet.</p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                    <thead className="bg-slate-50 font-semibold uppercase text-slate-500">
                      <tr>
                        <th className="px-3 py-2">Requirement</th>
                        <th className="px-3 py-2">Change</th>
                        <th className="px-3 py-2">Previous → Current Decision</th>
                        <th className="px-3 py-2">Review</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {affected.map((item: AffectedRequirementResponse) => (
                        <tr key={item.diff_id}>
                          <td className="px-3 py-2 font-medium text-[#172B4D]">
                            {item.requirement_name}
                            <div className="text-[11px] text-slate-500">{item.category}</div>
                          </td>
                          <td className="px-3 py-2">{item.change_classification}</td>
                          <td className="px-3 py-2">
                            {item.previous_decision || '—'} → {item.current_decision || '—'}
                          </td>
                          <td className="px-3 py-2">{item.review_status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
