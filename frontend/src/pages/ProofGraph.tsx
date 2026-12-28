import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Network, RefreshCw, Search, ZoomIn, ZoomOut } from 'lucide-react';
import { analysesApi, proofgraphApi } from '@/services/endpoints';
import type { ProofGraphEdgeResponse, ProofGraphNodeResponse } from '@/types/api';

const LAYER_ORDER = [
  'TENDER_DOCUMENT',
  'TENDER_CLAUSE',
  'REQUIREMENT',
  'SUPPORTING_DOCUMENT',
  'EVIDENCE',
  'EVIDENCE_MATCH',
  'COMPLIANCE_DECISION',
  'RELIABILITY_VALIDATION',
  'RELIABILITY_FINDING',
];

const NODE_COLORS: Record<string, string> = {
  TENDER_DOCUMENT: '#10243A',
  TENDER_CLAUSE: '#1E40AF',
  REQUIREMENT: '#2563EB',
  SUPPORTING_DOCUMENT: '#0E7490',
  EVIDENCE: '#0891B2',
  EVIDENCE_MATCH: '#0284C7',
  COMPLIANCE_DECISION: '#047857',
  RELIABILITY_VALIDATION: '#4338CA',
  RELIABILITY_FINDING: '#B91C1C',
};

export function ProofGraph() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [nodeTypeFilter, setNodeTypeFilter] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [viewMode, setViewMode] = useState<'graph' | 'list'>('graph');
  const [zoom, setZoom] = useState<number>(1);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [collapsedLayers, setCollapsedLayers] = useState<Record<string, boolean>>({});

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'proofgraph'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const graphQuery = useQuery({
    queryKey: ['proofgraph', selectedAnalysisId, nodeTypeFilter, searchTerm],
    queryFn: () =>
      proofgraphApi.getGraph(selectedAnalysisId, {
        node_type: nodeTypeFilter || undefined,
        search: searchTerm.trim() || undefined,
      }),
    enabled: Boolean(selectedAnalysisId),
  });

  const buildMutation = useMutation({
    mutationFn: () => proofgraphApi.build(selectedAnalysisId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['proofgraph', selectedAnalysisId] });
    },
  });

  const nodes = graphQuery.data?.nodes ?? [];
  const edges = graphQuery.data?.edges ?? [];

  const positioned = useMemo(() => {
    const byLayer: Record<string, ProofGraphNodeResponse[]> = {};
    for (const n of nodes) {
      if (collapsedLayers[n.node_type]) continue;
      if (!byLayer[n.node_type]) byLayer[n.node_type] = [];
      byLayer[n.node_type].push(n);
    }
    const coords: Record<string, { x: number; y: number }> = {};
    const activeLayers = LAYER_ORDER.filter((l) => (byLayer[l]?.length ?? 0) > 0);
    activeLayers.forEach((layer, colIdx) => {
      byLayer[layer].forEach((n, rowIdx) => {
        coords[n.id] = { x: 40 + colIdx * 230, y: 40 + rowIdx * 92 };
      });
    });
    return {
      coords,
      width: Math.max(700, activeLayers.length * 240 + 80),
      height: Math.max(360, Math.max(1, ...activeLayers.map((l) => byLayer[l].length)) * 100 + 60),
    };
  }, [nodes, collapsedLayers]);

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId]
  );

  const connectedEdges = useMemo(
    () =>
      selectedNode
        ? edges.filter((e) => e.source_node_id === selectedNode.id || e.target_node_id === selectedNode.id)
        : [],
    [edges, selectedNode]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <Network className="h-4 w-4" />
            End-to-End Evidence Traceability
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">ProofGraph Explorer</h1>
          <p className="mt-1 text-sm text-slate-500">
            Trace tender clauses, extracted requirements, supporting documents, compliance
            decisions, and reliability findings.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => {
              setSelectedAnalysisId(e.target.value);
              setSelectedNodeId(null);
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
            disabled={!selectedAnalysisId || buildMutation.isPending}
            onClick={() => buildMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${buildMutation.isPending ? 'animate-spin' : ''}`} />
            {buildMutation.isPending ? 'Building...' : 'Build / Refresh Graph'}
          </button>
        </div>
      </div>

      {selectedAnalysisId && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search nodes..."
                className="rounded-lg border border-slate-300 pl-8 pr-3 py-1.5 text-xs"
              />
            </div>

            <select
              aria-label="Filter node type"
              value={nodeTypeFilter}
              onChange={(e) => setNodeTypeFilter(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
            >
              <option value="">All Node Types</option>
              {LAYER_ORDER.map((lt) => (
                <option key={lt} value={lt}>
                  {lt}
                </option>
              ))}
            </select>

            <span className="text-xs text-slate-500">
              Nodes: {graphQuery.data?.node_count ?? 0} · Edges: {graphQuery.data?.edge_count ?? 0}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.5, Number((z - 0.15).toFixed(2))))}
              aria-label="Zoom out"
              className="rounded border border-slate-300 p-1.5 text-slate-600 hover:bg-slate-50"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(1.8, Number((z + 0.15).toFixed(2))))}
              aria-label="Zoom in"
              className="rounded border border-slate-300 p-1.5 text-slate-600 hover:bg-slate-50"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setViewMode(viewMode === 'graph' ? 'list' : 'graph')}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {viewMode === 'graph' ? 'Switch to List View' : 'Switch to Graph View'}
            </button>
          </div>
        </div>
      )}

      {selectedAnalysisId && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-2">
            {nodes.length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">
                No ProofGraph nodes found. Click Build / Refresh Graph to generate relationships from
                persisted records.
              </p>
            ) : viewMode === 'list' ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="bg-slate-50 font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Label</th>
                      <th className="px-3 py-2">Source</th>
                      <th className="px-3 py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {nodes.map((n) => (
                      <tr
                        key={n.id}
                        onClick={() => setSelectedNodeId(n.id)}
                        className="cursor-pointer hover:bg-slate-50"
                      >
                        <td className="px-3 py-2 font-mono text-[11px]">{n.node_type}</td>
                        <td className="px-3 py-2 font-medium text-[#172B4D]">{n.label}</td>
                        <td className="px-3 py-2 text-slate-500">
                          {n.source_document_name || '—'} {n.page_number ? `(p.${n.page_number})` : ''}
                        </td>
                        <td className="px-3 py-2">{n.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div>
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {LAYER_ORDER.filter((l) => (graphQuery.data?.node_counts_by_type?.[l] ?? 0) > 0).map(
                    (l) => (
                      <button
                        key={l}
                        type="button"
                        onClick={() =>
                          setCollapsedLayers((prev) => ({ ...prev, [l]: !prev[l] }))
                        }
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                          collapsedLayers[l]
                            ? 'border-slate-300 bg-slate-100 text-slate-500'
                            : 'border-blue-200 bg-blue-50 text-blue-800'
                        }`}
                      >
                        {l} ({graphQuery.data?.node_counts_by_type?.[l]})
                      </button>
                    )
                  )}
                </div>

                <div className="overflow-auto rounded-lg border border-slate-100 bg-[#F5F7FA]">
                  <svg
                    width={positioned.width * zoom}
                    height={positioned.height * zoom}
                    viewBox={`0 0 ${positioned.width} ${positioned.height}`}
                  >
                    {edges.map((e: ProofGraphEdgeResponse) => {
                      const s = positioned.coords[e.source_node_id];
                      const t = positioned.coords[e.target_node_id];
                      if (!s || !t) return null;
                      const isHighlighted =
                        selectedNodeId === e.source_node_id || selectedNodeId === e.target_node_id;
                      return (
                        <line
                          key={e.id}
                          x1={s.x + 170}
                          y1={s.y + 28}
                          x2={t.x}
                          y2={t.y + 28}
                          stroke={isHighlighted ? '#2563EB' : '#CBD5E1'}
                          strokeWidth={isHighlighted ? 2.5 : 1.5}
                        />
                      );
                    })}
                    {nodes.map((n: ProofGraphNodeResponse) => {
                      const pos = positioned.coords[n.id];
                      if (!pos) return null;
                      const active = selectedNodeId === n.id;
                      return (
                        <g
                          key={n.id}
                          transform={`translate(${pos.x}, ${pos.y})`}
                          onClick={() => setSelectedNodeId(n.id)}
                          className="cursor-pointer"
                        >
                          <rect
                            width={175}
                            height={56}
                            rx={8}
                            fill="#FFFFFF"
                            stroke={active ? '#2563EB' : NODE_COLORS[n.node_type] ?? '#64748B'}
                            strokeWidth={active ? 2.5 : 1.5}
                          />
                          <text
                            x={10}
                            y={18}
                            fontSize={9}
                            fontWeight="bold"
                            fill={NODE_COLORS[n.node_type] ?? '#475569'}
                          >
                            {n.node_type}
                          </text>
                          <text x={10} y={36} fontSize={11} fill="#172B4D">
                            {n.label.slice(0, 22)}
                          </text>
                          <text x={10} y={49} fontSize={9} fill="#64748B">
                            {n.page_number ? `p.${n.page_number} · ` : ''}
                            {n.status}
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                </div>
              </div>
            )}
          </div>

          {/* Evidence Inspection Panel */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-sm font-semibold text-[#172B4D]">Evidence Inspection Panel</h2>
            {!selectedNode ? (
              <p className="mt-3 text-xs text-slate-500">
                Select any node in the graph or list to inspect its source document, page reference,
                extracted content, and connected relationships.
              </p>
            ) : (
              <div className="mt-3 space-y-3 text-xs">
                <div>
                  <span className="font-semibold text-slate-500">Node Type:</span>{' '}
                  <span className="font-mono text-[#172B4D]">{selectedNode.node_type}</span>
                </div>
                <div>
                  <span className="font-semibold text-slate-500">Label:</span>{' '}
                  <span className="font-medium text-[#172B4D]">{selectedNode.label}</span>
                </div>
                <div>
                  <span className="font-semibold text-slate-500">Status:</span> {selectedNode.status}
                </div>
                {selectedNode.source_document_name && (
                  <div>
                    <span className="font-semibold text-slate-500">Source:</span>{' '}
                    <Link
                      to={`/analyses/${selectedAnalysisId}`}
                      className="text-blue-600 underline hover:text-blue-800"
                    >
                      {selectedNode.source_document_name}
                      {selectedNode.page_number ? ` (p.${selectedNode.page_number})` : ''}
                    </Link>
                  </div>
                )}
                {Object.keys(selectedNode.metadata_json || {}).length > 0 && (
                  <div className="rounded bg-slate-50 p-2.5">
                    <div className="font-semibold text-slate-600">Metadata</div>
                    <pre className="mt-1 whitespace-pre-wrap break-words text-[11px] text-slate-700">
                      {JSON.stringify(selectedNode.metadata_json, null, 2)}
                    </pre>
                  </div>
                )}
                <div>
                  <div className="font-semibold text-slate-600">
                    Connected Relationships ({connectedEdges.length})
                  </div>
                  <ul className="mt-1 space-y-1">
                    {connectedEdges.map((e) => (
                      <li key={e.id} className="rounded border border-slate-100 bg-slate-50 px-2 py-1">
                        <span className="font-mono text-[11px] text-blue-700">
                          {e.relationship_type}
                        </span>
                        {e.supporting_reference && (
                          <span className="ml-1 text-slate-600">— {e.supporting_reference}</span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
