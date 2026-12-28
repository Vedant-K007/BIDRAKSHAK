import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { MessageSquareMore, RefreshCw } from 'lucide-react';
import { analysesApi, prebidApi } from '@/services/endpoints';
import type { PreBidQueryResponse } from '@/types/api';

const STATUS_BADGES: Record<string, string> = {
  DRAFT: 'bg-slate-100 text-slate-700 border-slate-200',
  NEEDS_REVIEW: 'bg-amber-100 text-amber-800 border-amber-200',
  APPROVED: 'bg-blue-100 text-blue-800 border-blue-200',
  REJECTED: 'bg-red-100 text-red-800 border-red-200',
  SUBMITTED: 'bg-indigo-100 text-indigo-800 border-indigo-200',
  RESPONSE_RECEIVED: 'bg-cyan-100 text-cyan-800 border-cyan-200',
  RESOLVED: 'bg-emerald-100 text-emerald-800 border-emerald-200',
};

export function PreBidQueries() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [search, setSearch] = useState<string>('');
  const [selectedQueryId, setSelectedQueryId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState<string>('');
  const [respText, setRespText] = useState<string>('');
  const [respSource, setRespSource] = useState<string>('');
  const [resolvesAmbiguity, setResolvesAmbiguity] = useState<boolean>(true);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'prebid'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const queriesQuery = useQuery({
    queryKey: ['prebid', selectedAnalysisId],
    queryFn: () => prebidApi.list(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['prebid', selectedAnalysisId] });
  };

  const generateMutation = useMutation({
    mutationFn: () => prebidApi.generate(selectedAnalysisId),
    onSuccess: invalidate,
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, text }: { id: string; text: string }) =>
      prebidApi.update(id, { edited_question: text }),
    onSuccess: invalidate,
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => prebidApi.approve(id),
    onSuccess: invalidate,
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) => prebidApi.reject(id),
    onSuccess: invalidate,
  });

  const submitMutation = useMutation({
    mutationFn: (id: string) => prebidApi.markSubmitted(id),
    onSuccess: invalidate,
  });

  const resolveMutation = useMutation({
    mutationFn: (id: string) => prebidApi.resolve(id),
    onSuccess: invalidate,
  });

  const responseMutation = useMutation({
    mutationFn: (id: string) =>
      prebidApi.recordResponse(id, {
        response_text: respText.trim(),
        response_source: respSource.trim(),
        resolves_ambiguity: resolvesAmbiguity,
      }),
    onSuccess: () => {
      setRespText('');
      setRespSource('');
      invalidate();
    },
  });

  const allQueries = queriesQuery.data ?? [];
  const filtered = useMemo(() => {
    return allQueries.filter((q) => {
      if (statusFilter && q.review_status !== statusFilter) return false;
      if (search.trim()) {
        const s = search.toLowerCase();
        return (
          q.issue_category.toLowerCase().includes(s) ||
          (q.edited_question || q.draft_question).toLowerCase().includes(s)
        );
      }
      return true;
    });
  }, [allQueries, statusFilter, search]);

  const selected = useMemo(
    () => allQueries.find((q) => q.id === selectedQueryId) ?? filtered[0] ?? null,
    [allQueries, filtered, selectedQueryId]
  );

  useEffect(() => {
    if (selected) {
      setEditDraft(selected.edited_question || selected.draft_question);
    }
  }, [selected]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <MessageSquareMore className="h-4 w-4" />
            Grounded Pre-Bid Clarification Centre
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">Pre-Bid Query Generator</h1>
          <p className="mt-1 text-sm text-slate-500">
            Drafts clarification questions from ambiguous clauses with exact page references.
            External submission remains your responsibility.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => {
              setSelectedAnalysisId(e.target.value);
              setSelectedQueryId(null);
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
            disabled={!selectedAnalysisId || generateMutation.isPending}
            onClick={() => generateMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${generateMutation.isPending ? 'animate-spin' : ''}`} />
            Generate Queries
          </button>
        </div>
      </div>

      {selectedAnalysisId && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Total Queries</div>
              <div className="mt-1 text-xl font-bold text-[#172B4D]">{allQueries.length}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Needs Review</div>
              <div className="mt-1 text-xl font-bold text-amber-700">
                {allQueries.filter((q) => q.review_status === 'NEEDS_REVIEW').length}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Approved</div>
              <div className="mt-1 text-xl font-bold text-blue-700">
                {allQueries.filter((q) => q.review_status === 'APPROVED').length}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Submitted</div>
              <div className="mt-1 text-xl font-bold text-indigo-700">
                {allQueries.filter((q) => q.review_status === 'SUBMITTED').length}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs text-slate-500">Resolved</div>
              <div className="mt-1 text-xl font-bold text-emerald-700">
                {allQueries.filter((q) => q.review_status === 'RESOLVED').length}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-1">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search queries..."
                  className="flex-1 rounded border border-slate-300 px-2.5 py-1.5 text-xs"
                />
                <select
                  aria-label="Filter status"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1.5 text-xs"
                >
                  <option value="">All</option>
                  <option value="DRAFT">DRAFT</option>
                  <option value="NEEDS_REVIEW">NEEDS_REVIEW</option>
                  <option value="APPROVED">APPROVED</option>
                  <option value="SUBMITTED">SUBMITTED</option>
                  <option value="RESOLVED">RESOLVED</option>
                </select>
              </div>

              <div className="mt-3 space-y-2">
                {filtered.length === 0 ? (
                  <p className="text-xs text-slate-500">No clarification queries generated yet.</p>
                ) : (
                  filtered.map((q: PreBidQueryResponse) => (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setSelectedQueryId(q.id)}
                      className={`w-full rounded-lg border p-3 text-left text-xs ${
                        selected?.id === q.id
                          ? 'border-blue-500 bg-blue-50/40'
                          : 'border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-semibold text-[#172B4D]">
                          {q.issue_category}
                        </span>
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${
                            STATUS_BADGES[q.review_status] ?? STATUS_BADGES.DRAFT
                          }`}
                        >
                          {q.review_status}
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-slate-600">
                        {q.edited_question || q.draft_question}
                      </p>
                    </button>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
              {!selected ? (
                <p className="text-sm text-slate-500">Select a query to inspect and manage it.</p>
              ) : (
                <div className="space-y-4 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-sm font-bold text-[#172B4D]">
                      {selected.issue_category}
                    </span>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 font-medium ${
                        STATUS_BADGES[selected.review_status] ?? STATUS_BADGES.DRAFT
                      }`}
                    >
                      {selected.review_status}
                    </span>
                  </div>

                  <div className="rounded bg-slate-50 p-3">
                    <div className="font-semibold text-slate-600">
                      Source Clause:{' '}
                      <Link to={`/analyses/${selectedAnalysisId}`} className="text-blue-600 underline">
                        {selected.source_document || 'Tender'} (p.{selected.source_page ?? '?'})
                      </Link>
                    </div>
                    <p className="mt-1 text-slate-800">{selected.exact_clause || 'Not available'}</p>
                  </div>

                  <div>
                    <span className="font-semibold text-slate-600">Ambiguity:</span>{' '}
                    {selected.ambiguity_summary}
                  </div>
                  {selected.potential_impact && (
                    <div>
                      <span className="font-semibold text-slate-600">Potential Impact:</span>{' '}
                      {selected.potential_impact}
                    </div>
                  )}

                  <div>
                    <label className="block font-semibold text-slate-600">
                      Clarification Question (Draft / Editable)
                    </label>
                    <textarea
                      rows={3}
                      value={editDraft}
                      onChange={(e) => setEditDraft(e.target.value)}
                      className="mt-1 w-full rounded border border-slate-300 p-2 text-xs"
                    />
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => updateMutation.mutate({ id: selected.id, text: editDraft })}
                      className="rounded bg-[#10243A] px-3 py-1.5 font-medium text-white"
                    >
                      Save Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => approveMutation.mutate(selected.id)}
                      className="rounded bg-[#2563EB] px-3 py-1.5 font-medium text-white"
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      onClick={() => rejectMutation.mutate(selected.id)}
                      className="rounded border border-red-300 px-3 py-1.5 font-medium text-red-700"
                    >
                      Reject
                    </button>
                    <button
                      type="button"
                      onClick={() => submitMutation.mutate(selected.id)}
                      className="rounded border border-indigo-300 px-3 py-1.5 font-medium text-indigo-700"
                    >
                      Mark Submitted
                    </button>
                    <button
                      type="button"
                      onClick={() => resolveMutation.mutate(selected.id)}
                      className="rounded border border-emerald-300 px-3 py-1.5 font-medium text-emerald-700"
                    >
                      Resolve
                    </button>
                  </div>

                  <div className="border-t border-slate-200 pt-4 space-y-2">
                    <div className="font-semibold text-slate-700">Record Authority Response</div>
                    <input
                      type="text"
                      value={respSource}
                      onChange={(e) => setRespSource(e.target.value)}
                      placeholder="Response source (e.g., Pre-bid minutes / Corrigendum 2)"
                      className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-xs"
                    />
                    <textarea
                      rows={2}
                      value={respText}
                      onChange={(e) => setRespText(e.target.value)}
                      placeholder="Authority response text"
                      className="w-full rounded border border-slate-300 p-2 text-xs"
                    />
                    <label className="flex items-center gap-2 text-xs text-slate-700">
                      <input
                        type="checkbox"
                        checked={resolvesAmbiguity}
                        onChange={(e) => setResolvesAmbiguity(e.target.checked)}
                      />
                      Response resolves ambiguity (triggers reliability re-validation)
                    </label>
                    <button
                      type="button"
                      disabled={!respText.trim() || !respSource.trim() || responseMutation.isPending}
                      onClick={() => responseMutation.mutate(selected.id)}
                      className="rounded bg-cyan-700 px-3 py-1.5 font-medium text-white disabled:opacity-50"
                    >
                      Record Response
                    </button>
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
