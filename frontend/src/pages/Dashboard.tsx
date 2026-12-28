import { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  FileCheck2,
  FolderKanban,
  ShieldAlert,
} from 'lucide-react';
import { dashboardApi, systemApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import { ErrorAlert } from '@/components/common/StateFeedback';
import { DashboardHeader } from '@/components/dashboard/DashboardHeader';
import { IntelligenceMetricCard } from '@/components/dashboard/IntelligenceMetricCard';
import { TenderReadinessOverview } from '@/components/dashboard/TenderReadinessOverview';
import { ComplianceCharts } from '@/components/dashboard/ComplianceCharts';
import { RecentAnalyses } from '@/components/dashboard/RecentAnalyses';
import { AttentionCenter } from '@/components/dashboard/AttentionCenter';
import { PatramHealthCard } from '@/components/dashboard/PatramHealthCard';
import { ActivityTimeline } from '@/components/dashboard/ActivityTimeline';
import { QuickActions } from '@/components/dashboard/QuickActions';

export function Dashboard() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [daysFilter, setDaysFilter] = useState('');
  const [selectedAnalysisId, setSelectedAnalysisId] = useState('');

  const overviewQuery = useQuery({
    queryKey: ['dashboard', 'overview'],
    queryFn: dashboardApi.overview,
  });

  const recentQuery = useQuery({
    queryKey: ['dashboard', 'recent', search, statusFilter, daysFilter],
    queryFn: () =>
      dashboardApi.recentAnalyses({
        search: search.trim() || undefined,
        status: statusFilter || undefined,
        days: daysFilter ? Number(daysFilter) : undefined,
        skip: 0,
        limit: 8,
      }),
  });

  const actionItemsQuery = useQuery({
    queryKey: ['dashboard', 'action-items'],
    queryFn: () => dashboardApi.actionItems({ limit: 8 }),
  });

  const activityQuery = useQuery({
    queryKey: ['dashboard', 'activity'],
    queryFn: () => dashboardApi.activity(8),
  });

  const modelStatusQuery = useQuery({
    queryKey: ['system', 'model-status'],
    queryFn: systemApi.modelStatus,
  });

  const analyses = recentQuery.data?.items ?? [];
  useEffect(() => {
    if (!selectedAnalysisId && analyses.length > 0) {
      setSelectedAnalysisId(analyses[0].id);
    }
  }, [analyses, selectedAnalysisId]);

  const readinessQuery = useQuery({
    queryKey: ['dashboard', 'readiness', selectedAnalysisId],
    queryFn: () => dashboardApi.readiness(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const handleRefresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    void queryClient.invalidateQueries({ queryKey: ['system', 'model-status'] });
  };

  const overview = overviewQuery.data;
  const isRefreshing =
    overviewQuery.isFetching || recentQuery.isFetching || actionItemsQuery.isFetching;

  return (
    <div className="space-y-6">
      <DashboardHeader
        isConnected={!overviewQuery.isError && !recentQuery.isError}
        isRefreshing={isRefreshing}
        onRefresh={handleRefresh}
      />

      {overviewQuery.isError && (
        <ErrorAlert
          message={extractApiError(overviewQuery.error)}
          onRetry={() => void overviewQuery.refetch()}
        />
      )}

      {/* 6 Intelligence Overview Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <IntelligenceMetricCard
          title="Total Analyses"
          value={overview?.total_analyses ?? 0}
          subtitle="View all analyses →"
          to="/analyses"
          icon={FolderKanban}
          accentClass="text-[#2563EB]"
        />
        <IntelligenceMetricCard
          title="Active Processing"
          value={overview?.active_processing ?? 0}
          subtitle="Live background jobs →"
          to="/analyses"
          icon={Activity}
          accentClass="text-[#3B82F6]"
        />
        <IntelligenceMetricCard
          title="Completed Analyses"
          value={overview?.completed_analyses ?? 0}
          subtitle="Completed evaluations →"
          to="/analyses"
          icon={CheckCircle2}
          accentClass="text-[#0F766E]"
        />
        <IntelligenceMetricCard
          title="Critical Risks"
          value={overview?.critical_risks ?? 0}
          subtitle="Open knockout & reliability →"
          to="/knockout"
          icon={AlertOctagon}
          accentClass="text-[#DC2626]"
        />
        <IntelligenceMetricCard
          title="Pending Reviews"
          value={overview?.pending_reviews ?? 0}
          subtitle="Review Required decisions →"
          to="/reliability"
          icon={ShieldAlert}
          accentClass="text-[#D97706]"
        />
        <IntelligenceMetricCard
          title="Documents Processed"
          value={overview?.documents_processed ?? 0}
          subtitle="Verified PDF uploads →"
          to="/analyses"
          icon={FileCheck2}
          accentClass="text-[#06B6D4]"
        />
      </div>

      {/* Tender Readiness Overview */}
      <TenderReadinessOverview
        analyses={analyses}
        selectedAnalysisId={selectedAnalysisId}
        onSelectAnalysis={setSelectedAnalysisId}
        readiness={readinessQuery.data}
        isLoading={readinessQuery.isLoading}
      />

      {/* Interactive Compliance & Risk Charts */}
      <ComplianceCharts readiness={readinessQuery.data} analyses={analyses} />

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <RecentAnalyses
            items={analyses}
            search={search}
            statusFilter={statusFilter}
            daysFilter={daysFilter}
            onSearchChange={setSearch}
            onStatusChange={setStatusFilter}
            onDaysChange={setDaysFilter}
            isLoading={recentQuery.isLoading}
          />
          <AttentionCenter
            items={actionItemsQuery.data ?? []}
            isLoading={actionItemsQuery.isLoading}
          />
        </div>

        <div className="space-y-6 lg:col-span-4">
          <PatramHealthCard
            status={modelStatusQuery.data}
            isFetching={modelStatusQuery.isFetching}
            onRetry={() => void modelStatusQuery.refetch()}
          />
          <QuickActions latestAnalysisId={analyses[0]?.id} />
          <ActivityTimeline
            items={activityQuery.data ?? []}
            isLoading={activityQuery.isLoading}
          />
        </div>
      </div>
    </div>
  );
}
