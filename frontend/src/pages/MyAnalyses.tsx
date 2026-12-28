import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { FilePlus2, Search, Trash2 } from 'lucide-react';
import { analysesApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import type { AnalysisStatus } from '@/types/api';
import { EmptyState, ErrorAlert, LoadingState, PageHeader } from '@/components/common/StateFeedback';
import { StatusBadge } from '@/components/common/StatusBadge';

const PAGE_SIZE = 10;

export function MyAnalyses() {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<AnalysisStatus | ''>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortOrder, setSortOrder] = useState<'newest' | 'name'>('newest');
  const [page, setPage] = useState(0);

  const listQuery = useQuery({
    queryKey: ['analyses', 'list', page, statusFilter],
    queryFn: () =>
      analysesApi.list({
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE,
        status: statusFilter,
      }),
  });

  const deleteMutation = useMutation({
    mutationFn: analysesApi.remove,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['analyses'] });
    },
  });

  const filteredItems = useMemo(() => {
    const raw = listQuery.data?.items || [];
    const q = searchQuery.trim().toLowerCase();
    const matched = q
      ? raw.filter((a) =>
          `${a.name} ${a.tender_reference || ''} ${a.procuring_department || ''}`
            .toLowerCase()
            .includes(q),
        )
      : raw;
    if (sortOrder === 'name') {
      return [...matched].sort((a, b) => a.name.localeCompare(b.name));
    }
    return matched;
  }, [listQuery.data, searchQuery, sortOrder]);

  const total = listQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div>
      <PageHeader
        title="My Analyses"
        description="Search, filter, inspect, and manage your saved tender compliance workspaces."
        actions={
          <Link
            to="/analyses/new"
            className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <FilePlus2 className="h-4 w-4" />
            New Analysis
          </Link>
        }
      />

      {/* Filter & Search Bar */}
      <div className="mb-4 flex flex-col gap-3 rounded-lg border border-[#E2E8F0] bg-white p-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by analysis name, reference, or department..."
            className="w-full rounded-md border border-[#E2E8F0] py-1.5 pl-9 pr-3 text-sm focus:border-[#2563EB] focus:outline-none"
          />
        </div>
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as AnalysisStatus | '');
            setPage(0);
          }}
          className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="PROCESSING">Processing</option>
          <option value="COMPLETED">Completed</option>
          <option value="FAILED">Failed</option>
        </select>
        <select
          aria-label="Sort order"
          value={sortOrder}
          onChange={(e) => setSortOrder(e.target.value as 'newest' | 'name')}
          className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-sm"
        >
          <option value="newest">Newest First</option>
          <option value="name">Name (A–Z)</option>
        </select>
      </div>

      {listQuery.isLoading ? (
        <LoadingState message="Loading analyses..." />
      ) : listQuery.isError ? (
        <ErrorAlert
          message={extractApiError(listQuery.error)}
          onRetry={() => void listQuery.refetch()}
        />
      ) : filteredItems.length === 0 ? (
        <EmptyState
          title="No matching analyses found"
          description="Create a new tender analysis or adjust your search/status filters."
          action={
            <Link
              to="/analyses/new"
              className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
            >
              Create Analysis
            </Link>
          }
        />
      ) : (
        <div className="overflow-hidden rounded-lg border border-[#E2E8F0] bg-white">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#E2E8F0] bg-slate-50 text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-4 py-3 font-medium">Name</th>
                  <th className="px-4 py-3 font-medium">Tender Reference</th>
                  <th className="px-4 py-3 font-medium">Department</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Created</th>
                  <th className="px-4 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {filteredItems.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-medium text-[#172B4D]">
                      <Link
                        to={`/analyses/${item.id}`}
                        className="hover:text-[#2563EB] hover:underline"
                      >
                        {item.name}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-[#64748B]">{item.tender_reference || '—'}</td>
                    <td className="px-4 py-3 text-[#64748B]">{item.procuring_department || '—'}</td>
                    <td className="px-4 py-3">
                      <StatusBadge label={item.status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-[#64748B]">
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => deleteMutation.mutate(item.id)}
                        disabled={deleteMutation.isPending}
                        className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                        aria-label={`Delete ${item.name}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between border-t border-[#E2E8F0] px-4 py-3 text-xs text-[#64748B]">
            <span>
              Page {page + 1} of {totalPages} ({total} total)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page === 0}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
                className="rounded border border-[#E2E8F0] px-2.5 py-1 disabled:opacity-50"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page + 1 >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded border border-[#E2E8F0] px-2.5 py-1 disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

