import { apiClient } from '@/services/apiClient';
import type {
  AnalysisCreate,
  AnalysisListResponse,
  AnalysisResponse,
  AnalysisStatus,
  AnalysisUpdate,
  BusinessProfileResponse,
  BusinessProfileUpsert,
  ComplianceMatrixRowResponse,
  ComplianceSummaryResponse,
  DocumentPageResponse,
  DocumentResponse,
  DocumentRole,
  ExtractionStatsResponse,
  HealthResponse,
  ModelStatusResponse,
  ProcessingJobResponse,
  RawInferenceResponse,
  ReadinessResponse,
  SupportingEvidenceResponse,
  TenderRequirementResponse,
  TokenResponse,
  UserResponse,
} from '@/types/api';

export const authApi = {
  register: async (payload: { email: string; password: string; full_name: string }) => {
    const { data } = await apiClient.post<UserResponse>('/auth/register', payload);
    return data;
  },
  login: async (payload: { email: string; password: string }) => {
    const { data } = await apiClient.post<TokenResponse>('/auth/login', payload);
    return data;
  },
  logout: async (refresh_token: string) => {
    await apiClient.post('/auth/logout', { refresh_token });
  },
  me: async () => {
    const { data } = await apiClient.get<UserResponse>('/auth/me');
    return data;
  },
};

export const profileApi = {
  get: async () => {
    const { data } = await apiClient.get<BusinessProfileResponse>('/users/profile');
    return data;
  },
  upsert: async (payload: BusinessProfileUpsert) => {
    const { data } = await apiClient.put<BusinessProfileResponse>('/users/profile', payload);
    return data;
  },
};

export const analysesApi = {
  list: async (params?: { skip?: number; limit?: number; status?: AnalysisStatus | '' }) => {
    const query: Record<string, unknown> = {
      skip: params?.skip ?? 0,
      limit: params?.limit ?? 20,
    };
    if (params?.status) {
      query.status = params.status;
    }
    const { data } = await apiClient.get<AnalysisListResponse>('/analyses', { params: query });
    return data;
  },
  get: async (id: string) => {
    const { data } = await apiClient.get<AnalysisResponse>(`/analyses/${id}`);
    return data;
  },
  create: async (payload: AnalysisCreate) => {
    const { data } = await apiClient.post<AnalysisResponse>('/analyses', payload);
    return data;
  },
  update: async (id: string, payload: AnalysisUpdate) => {
    const { data } = await apiClient.patch<AnalysisResponse>(`/analyses/${id}`, payload);
    return data;
  },
  remove: async (id: string) => {
    await apiClient.delete(`/analyses/${id}`);
  },
  listDocuments: async (id: string) => {
    const { data } = await apiClient.get<DocumentResponse[]>(`/analyses/${id}/documents`);
    return data;
  },
};

export const documentsApi = {
  upload: async (
    analysisId: string,
    docRole: DocumentRole,
    file: File,
    onProgress?: (pct: number) => void,
  ) => {
    const formData = new FormData();
    formData.append('doc_role', docRole);
    formData.append('file', file);
    const { data } = await apiClient.post<DocumentResponse>(
      `/analyses/${analysisId}/documents`,
      formData,
      {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
      },
    );
    return data;
  },
  listPages: async (documentId: string) => {
    const { data } = await apiClient.get<DocumentPageResponse[]>(`/documents/${documentId}/pages`);
    return data;
  },
  fetchPageImageBlobUrl: async (documentId: string, pageNumber: number) => {
    const { data } = await apiClient.get<Blob>(`/documents/${documentId}/pages/${pageNumber}`, {
      responseType: 'blob',
    });
    return URL.createObjectURL(data);
  },
  downloadOriginal: async (documentId: string, filename: string) => {
    const { data } = await apiClient.get<Blob>(`/documents/${documentId}/download`, {
      responseType: 'blob',
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  },
  remove: async (documentId: string) => {
    await apiClient.delete(`/documents/${documentId}`);
  },
};

export const jobsApi = {
  listForAnalysis: async (analysisId: string) => {
    const { data } = await apiClient.get<ProcessingJobResponse[]>(`/analyses/${analysisId}/jobs`);
    return data;
  },
  get: async (jobId: string) => {
    const { data } = await apiClient.get<ProcessingJobResponse>(`/jobs/${jobId}`);
    return data;
  },
  retry: async (jobId: string) => {
    const { data } = await apiClient.post<ProcessingJobResponse>(`/jobs/${jobId}/retry`);
    return data;
  },
};

export const extractionApi = {
  start: async (analysisId: string, useSyntheticFixture = false) => {
    const { data } = await apiClient.post<ProcessingJobResponse>(
      `/analyses/${analysisId}/process`,
      { use_synthetic_fixture: useSyntheticFixture },
    );
    return data;
  },
  retryFailed: async (analysisId: string, useSyntheticFixture = false) => {
    const { data } = await apiClient.post<ProcessingJobResponse>(
      `/analyses/${analysisId}/extraction/retry-failed`,
      { use_synthetic_fixture: useSyntheticFixture },
    );
    return data;
  },
  listRequirements: async (
    analysisId: string,
    params?: { category?: string; extraction_status?: string; search?: string },
  ) => {
    const { data } = await apiClient.get<TenderRequirementResponse[]>(
      `/analyses/${analysisId}/requirements`,
      { params },
    );
    return data;
  },
  reviewRequirement: async (
    requirementId: string,
    payload: { review_flag: boolean; user_correction_note?: string },
  ) => {
    const { data } = await apiClient.post<TenderRequirementResponse>(
      `/requirements/${requirementId}/review`,
      payload,
    );
    return data;
  },
  listRawOutputs: async (analysisId: string) => {
    const { data } = await apiClient.get<RawInferenceResponse[]>(
      `/analyses/${analysisId}/raw-outputs`,
    );
    return data;
  },
  stats: async (analysisId: string) => {
    const { data } = await apiClient.get<ExtractionStatsResponse>(
      `/analyses/${analysisId}/extraction/stats`,
    );
    return data;
  },
};

export const complianceApi = {
  run: async (analysisId: string, useSyntheticFixture = false) => {
    const { data } = await apiClient.post<ProcessingJobResponse>(
      `/analyses/${analysisId}/compliance/run`,
      { use_synthetic_fixture: useSyntheticFixture },
    );
    return data;
  },
  summary: async (analysisId: string) => {
    const { data } = await apiClient.get<ComplianceSummaryResponse>(
      `/analyses/${analysisId}/compliance/summary`,
    );
    return data;
  },
  listMatrix: async (
    analysisId: string,
    params?: { decision?: string; category?: string; search?: string },
  ) => {
    const { data } = await apiClient.get<ComplianceMatrixRowResponse[]>(
      `/analyses/${analysisId}/compliance`,
      { params },
    );
    return data;
  },
  reviewDecision: async (
    decisionId: string,
    payload: { decision?: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN'; user_review_note: string },
  ) => {
    const { data } = await apiClient.post<ComplianceMatrixRowResponse>(
      `/compliance/decisions/${decisionId}/review`,
      payload,
    );
    return data;
  },
  listEvidence: async (analysisId: string) => {
    const { data } = await apiClient.get<SupportingEvidenceResponse[]>(
      `/analyses/${analysisId}/evidence`,
    );
    return data;
  },
};

export const reliabilityApi = {
  validate: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').ReliabilityDashboardResponse>(
        `/analyses/${analysisId}/reliability/validate`
      )
      .then((r) => r.data),
  getDashboard: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').ReliabilityDashboardResponse>(
        `/analyses/${analysisId}/reliability/dashboard`
      )
      .then((r) => r.data),
  listFindings: (
    analysisId: string,
    params?: { severity?: string; reason_code?: string; resolution_status?: string }
  ) =>
    apiClient
      .get<import('@/types/api').ReliabilityFindingResponse[]>(
        `/analyses/${analysisId}/reliability/findings`,
        { params }
      )
      .then((r) => r.data),
  resolveFinding: (findingId: string, payload: import('@/types/api').ResolveFindingRequest) =>
    apiClient
      .post<import('@/types/api').ReliabilityFindingResponse>(
        `/reliability/findings/${findingId}/resolve`,
        payload
      )
      .then((r) => r.data),
  listProvenance: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').DecisionProvenanceResponse[]>(
        `/analyses/${analysisId}/reliability/provenance`
      )
      .then((r) => r.data),
  overrideDecision: (
    decisionId: string,
    payload: import('@/types/api').DecisionOverrideRequest
  ) =>
    apiClient
      .post<import('@/types/api').DecisionProvenanceResponse>(
        `/reliability/decisions/${decisionId}/override`,
        payload
      )
      .then((r) => r.data),
};

export const clausedriftApi = {
  createVersion: (
    analysisId: string,
    payload: {
      document_id: string;
      version_identifier: string;
      version_type: string;
      previous_version_id?: string | null;
      supersession_note?: string | null;
    }
  ) =>
    apiClient
      .post<import('@/types/api').TenderVersionResponse>(
        `/analyses/${analysisId}/clausedrift/versions`,
        payload
      )
      .then((r) => r.data),
  listVersions: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').TenderVersionResponse[]>(
        `/analyses/${analysisId}/clausedrift/versions`
      )
      .then((r) => r.data),
  compareVersions: (
    analysisId: string,
    payload: { base_version_id: string; target_version_id: string }
  ) =>
    apiClient
      .post<import('@/types/api').ClauseDiffResponse[]>(
        `/analyses/${analysisId}/clausedrift/compare`,
        payload
      )
      .then((r) => r.data),
  listDiffs: (
    analysisId: string,
    params?: {
      classification?: string;
      impacted_category?: string;
      review_status?: string;
      stale_only?: boolean;
    }
  ) =>
    apiClient
      .get<import('@/types/api').ClauseDiffResponse[]>(
        `/analyses/${analysisId}/clausedrift/diffs`,
        { params }
      )
      .then((r) => r.data),
  listAffectedRequirements: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').AffectedRequirementResponse[]>(
        `/analyses/${analysisId}/clausedrift/affected-requirements`
      )
      .then((r) => r.data),
  reevaluateDiff: (diffId: string) =>
    apiClient
      .post<import('@/types/api').ClauseDiffResponse>(
        `/clausedrift/diffs/${diffId}/reevaluate`
      )
      .then((r) => r.data),
  resolvePrecedence: (
    diffId: string,
    payload: { precedence_status: 'RESOLVED' | 'CLEAR'; reviewer_note: string }
  ) =>
    apiClient
      .post<import('@/types/api').ClauseDiffResponse>(
        `/clausedrift/diffs/${diffId}/resolve-precedence`,
        payload
      )
      .then((r) => r.data),
};

export const proofgraphApi = {
  build: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').ProofGraphResponse>(
        `/analyses/${analysisId}/proofgraph/build`
      )
      .then((r) => r.data),
  getGraph: (
    analysisId: string,
    params?: { node_type?: string; relationship_type?: string; search?: string }
  ) =>
    apiClient
      .get<import('@/types/api').ProofGraphResponse>(
        `/analyses/${analysisId}/proofgraph`,
        { params }
      )
      .then((r) => r.data),
  getRequirementGraph: (analysisId: string, requirementId: string) =>
    apiClient
      .get<import('@/types/api').ProofGraphResponse>(
        `/analyses/${analysisId}/proofgraph/requirements/${requirementId}`
      )
      .then((r) => r.data),
  getEvidenceGraph: (analysisId: string, evidenceId: string) =>
    apiClient
      .get<import('@/types/api').ProofGraphResponse>(
        `/analyses/${analysisId}/proofgraph/evidence/${evidenceId}`
      )
      .then((r) => r.data),
};

export const similarWorkApi = {
  extract: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').ExperienceProjectResponse[]>(
        `/analyses/${analysisId}/similar-work/extract`
      )
      .then((r) => r.data),
  listProjects: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').ExperienceProjectResponse[]>(
        `/analyses/${analysisId}/similar-work/projects`
      )
      .then((r) => r.data),
  evaluate: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').SimilarWorkSummaryResponse>(
        `/analyses/${analysisId}/similar-work/evaluate`
      )
      .then((r) => r.data),
};

export const knockoutApi = {
  screen: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').KnockoutReadinessResponse>(
        `/analyses/${analysisId}/knockout/screen`
      )
      .then((r) => r.data),
  getReadiness: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').KnockoutReadinessResponse>(
        `/analyses/${analysisId}/knockout/readiness`
      )
      .then((r) => r.data),
  updateAction: (findingId: string, actionStatus: 'PENDING' | 'IN_PROGRESS' | 'RESOLVED') =>
    apiClient
      .patch<import('@/types/api').KnockoutFindingResponse>(
        `/knockout/findings/${findingId}/action`,
        { action_status: actionStatus }
      )
      .then((r) => r.data),
};

export const contradictionsApi = {
  detect: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').ContradictionResponse[]>(
        `/analyses/${analysisId}/contradictions/detect`
      )
      .then((r) => r.data),
  list: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').ContradictionResponse[]>(
        `/analyses/${analysisId}/contradictions`
      )
      .then((r) => r.data),
  review: (
    contradictionId: string,
    payload: {
      review_note: string;
      resolution_status: 'OPEN' | 'RESOLVED' | 'NEEDS_REVIEW';
      reevaluation_requested?: boolean;
    }
  ) =>
    apiClient
      .post(`/contradictions/${contradictionId}/review`, payload)
      .then((r) => r.data),
};

export const prebidApi = {
  list: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').PreBidQueryResponse[]>(
        `/analyses/${analysisId}/pre-bid-queries`
      )
      .then((r) => r.data),
  generate: (analysisId: string) =>
    apiClient
      .post<import('@/types/api').PreBidQueryResponse[]>(
        `/analyses/${analysisId}/pre-bid-queries/generate`
      )
      .then((r) => r.data),
  update: (
    queryId: string,
    payload: { edited_question: string; ambiguity_summary?: string }
  ) =>
    apiClient
      .patch<import('@/types/api').PreBidQueryResponse>(`/pre-bid-queries/${queryId}`, payload)
      .then((r) => r.data),
  approve: (queryId: string) =>
    apiClient
      .post<import('@/types/api').PreBidQueryResponse>(`/pre-bid-queries/${queryId}/approve`)
      .then((r) => r.data),
  reject: (queryId: string) =>
    apiClient
      .post<import('@/types/api').PreBidQueryResponse>(`/pre-bid-queries/${queryId}/reject`)
      .then((r) => r.data),
  markSubmitted: (queryId: string) =>
    apiClient
      .post<import('@/types/api').PreBidQueryResponse>(
        `/pre-bid-queries/${queryId}/mark-submitted`
      )
      .then((r) => r.data),
  resolve: (queryId: string) =>
    apiClient
      .post<import('@/types/api').PreBidQueryResponse>(`/pre-bid-queries/${queryId}/resolve`)
      .then((r) => r.data),
  recordResponse: (
    queryId: string,
    payload: {
      response_text: string;
      response_source: string;
      response_date_raw?: string | null;
      resolves_ambiguity: boolean;
    }
  ) =>
    apiClient
      .post<import('@/types/api').ClarificationResponseItem>(
        `/pre-bid-queries/${queryId}/responses`,
        payload
      )
      .then((r) => r.data),
  listResponses: (queryId: string) =>
    apiClient
      .get<import('@/types/api').ClarificationResponseItem[]>(
        `/pre-bid-queries/${queryId}/responses`
      )
      .then((r) => r.data),
};

export const reportsApi = {
  generate: (
    analysisId: string,
    payload: { report_format: 'PDF' | 'JSON' | 'MARKDOWN'; report_type?: string }
  ) =>
    apiClient
      .post<import('@/types/api').GeneratedReportResponse>(
        `/analyses/${analysisId}/reports/generate`,
        payload
      )
      .then((r) => r.data),
  list: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').GeneratedReportResponse[]>(`/analyses/${analysisId}/reports`)
      .then((r) => r.data),
  downloadBlob: async (reportId: string, filename: string) => {
    const { data } = await apiClient.get<Blob>(`/reports/${reportId}/download`, {
      responseType: 'blob',
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  exportCsvBlob: async (
    analysisId: string,
    kind: 'compliance' | 'findings' | 'pre-bid-queries'
  ) => {
    const { data } = await apiClient.get<Blob>(`/analyses/${analysisId}/exports/${kind}.csv`, {
      responseType: 'blob',
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${kind}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};

export const dashboardApi = {
  overview: () =>
    apiClient
      .get<import('@/types/api').DashboardOverviewResponse>('/dashboard/overview')
      .then((r) => r.data),
  recentAnalyses: (params?: {
    search?: string;
    status?: string;
    days?: number;
    skip?: number;
    limit?: number;
  }) =>
    apiClient
      .get<import('@/types/api').DashboardRecentAnalysesResponse>('/dashboard/recent-analyses', {
        params,
      })
      .then((r) => r.data),
  actionItems: (params?: { analysis_id?: string; limit?: number }) =>
    apiClient
      .get<import('@/types/api').DashboardActionItem[]>('/dashboard/action-items', { params })
      .then((r) => r.data),
  activity: (limit = 12) =>
    apiClient
      .get<import('@/types/api').DashboardActivityItem[]>('/dashboard/activity', {
        params: { limit },
      })
      .then((r) => r.data),
  readiness: (analysisId: string) =>
    apiClient
      .get<import('@/types/api').DashboardReadinessResponse>(`/dashboard/readiness/${analysisId}`)
      .then((r) => r.data),
};

export const systemApi = {
  health: async () => {
    const { data } = await apiClient.get<HealthResponse>('/system/health');
    return data;
  },
  readiness: async () => {
    const { data } = await apiClient.get<ReadinessResponse>('/system/readiness');
    return data;
  },
  modelStatus: async () => {
    const { data } = await apiClient.get<ModelStatusResponse>('/system/model-status');
    return data;
  },
};

