export type AnalysisStatus = 'DRAFT' | 'PROCESSING' | 'COMPLETED' | 'FAILED';

export type PatramState =
  | 'PATRAM_CONNECTED'
  | 'PATRAM_LOADING'
  | 'PATRAM_UNAVAILABLE'
  | 'SYNTHETIC_FIXTURE_MODE'
  | 'INFERENCE_FAILED';

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
}

export interface BusinessProfileUpsert {
  business_name: string;
  registration_number?: string | null;
  business_address?: string | null;
  contact_details?: string | null;
  business_category?: string | null;
  udyam_registration_number?: string | null;
  msme_category?: string | null;
}

export interface BusinessProfileResponse extends BusinessProfileUpsert {
  id: string;
  user_id: string;
  eligibility_note: string;
  created_at: string;
  updated_at: string;
}

export interface AnalysisCreate {
  name: string;
  tender_reference?: string | null;
  procuring_department?: string | null;
  notes?: string | null;
  business_profile_id?: string | null;
}

export interface AnalysisUpdate {
  name?: string;
  tender_reference?: string | null;
  procuring_department?: string | null;
  notes?: string | null;
  status?: AnalysisStatus;
}

export interface AnalysisResponse {
  id: string;
  user_id: string;
  business_profile_id: string | null;
  name: string;
  tender_reference: string | null;
  procuring_department: string | null;
  notes: string | null;
  status: AnalysisStatus;
  model_state: string;
  is_synthetic_fixture: boolean;
  created_at: string;
  updated_at: string;
}

export interface AnalysisListResponse {
  items: AnalysisResponse[];
  total: number;
  skip: number;
  limit: number;
}

export type DocumentRole =
  | 'TENDER'
  | 'CORRIGENDUM'
  | 'COMPANY_REGISTRATION'
  | 'GST_CERTIFICATE'
  | 'FINANCIAL_STATEMENT'
  | 'EXPERIENCE_CERTIFICATE'
  | 'EMD_DOCUMENT'
  | 'SUPPORTING';

export type JobStatus =
  | 'UPLOADED'
  | 'VALIDATING'
  | 'EXTRACTING_METADATA'
  | 'PROCESSING_PAGES'
  | 'RENDERING_PAGES'
  | 'COMPLETED'
  | 'FAILED';

export interface DocumentResponse {
  id: string;
  analysis_id: string;
  doc_role: DocumentRole;
  original_filename: string;
  storage_path: string;
  mime_type: string;
  file_size_bytes: number;
  sha256: string;
  page_count: number | null;
  processing_status: string;
  pdf_metadata: Record<string, string> | null;
  latest_job_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentPageResponse {
  id: string;
  document_id: string;
  page_number: number;
  width_px: number | null;
  height_px: number | null;
  width_pt: number | null;
  height_pt: number | null;
  dpi: number;
  text_layer: string | null;
  is_readable: boolean;
  quality_warnings: string[];
  injection_warnings: string[];
}

export interface ProcessingJobResponse {
  id: string;
  analysis_id: string;
  document_id: string | null;
  status: JobStatus;
  progress_pct: number;
  current_step: string | null;
  error_message: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExtractionStatsResponse {
  analysis_id: string;
  is_synthetic_fixture: boolean;
  total_pages: number;
  pages_succeeded: number;
  pages_failed: number;
  total_requirements: number;
  counts_by_status: Record<string, number>;
  counts_by_category: Record<string, number>;
}

export interface TenderRequirementResponse {
  id: string;
  analysis_id: string;
  requirement_key: string;
  category: string;
  requirement_name: string;
  extracted_value: string | null;
  normalized_value: Record<string, unknown> | null;
  source_document_id: string | null;
  raw_inference_id: string | null;
  source_page: number | null;
  source_text: string | null;
  extraction_status: string;
  evidence_type: string;
  model_version: string | null;
  validation_status: string;
  review_flag: boolean;
  user_correction_note: string | null;
  created_at: string;
  updated_at: string;
}

export interface RawInferenceResponse {
  id: string;
  document_page_id: string;
  job_id: string | null;
  attempt_index: number;
  model_id: string;
  revision: string | null;
  backend: string;
  is_synthetic_fixture: boolean;
  config_snapshot: Record<string, unknown> | null;
  prompt_text: string;
  raw_output: string | null;
  status: string;
  error_type: string | null;
  error_message: string | null;
  latency_ms: number | null;
  created_at: string;
}

export interface SupportingEvidenceResponse {
  id: string;
  analysis_id: string;
  requirement_id: string | null;
  document_id: string;
  raw_inference_id: string | null;
  page_number: number;
  extracted_text: string;
  doc_category: string | null;
  extracted_fields: Record<string, unknown> | null;
  valid_until_raw: string | null;
  currency_status: string;
  extraction_status: string;
  validation_status: string;
  is_synthetic_fixture: boolean;
  contradicts: boolean;
  review_flag: boolean;
  user_correction_note: string | null;
  created_at: string;
}

export interface ComplianceMatrixRowResponse {
  id: string;
  analysis_id: string;
  requirement_id: string;
  requirement_key: string;
  requirement_name: string;
  category: string;
  tender_condition: string | null;
  tender_source_document_id: string | null;
  tender_source_page: number | null;
  tender_source_text: string | null;
  supporting_evidence_id: string | null;
  supporting_document_id: string | null;
  supporting_document_name: string | null;
  supporting_page: number | null;
  extracted_evidence: string | null;
  verification_result: string;
  decision: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN';
  reason: string;
  recommended_action: string | null;
  validation_checks: string[];
  unresolved_issues: string[];
  is_synthetic_fixture: boolean;
  user_review_note: string | null;
  is_current: boolean;
  created_at: string;
}

export interface ComplianceSummaryResponse {
  analysis_id: string;
  is_synthetic_fixture: boolean;
  total_requirements: number;
  accepted_count: number;
  review_count: number;
  abstained_count: number;
  missing_evidence_count: number;
  potential_disqualifications: number;
  unresolved_contradictions: number;
  disclaimer: string;
}

export type SeverityLevel = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export interface ReliabilityFindingResponse {
  id: string;
  analysis_id: string;
  requirement_id?: string | null;
  decision_id?: string | null;
  reason_code: string;
  severity: SeverityLevel | string;
  explanation: string;
  affected_documents: string[];
  page_references: string[];
  recommended_action: string;
  resolution_status: 'OPEN' | 'RESOLVED' | string;
  resolved_by_user_id?: string | null;
  resolved_at?: string | null;
  resolution_note?: string | null;
  created_at: string;
}

export interface ResolveFindingRequest {
  resolution_note: string;
}

export interface DecisionOverrideRequest {
  override_decision: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN';
  override_reason: string;
}

export interface DecisionProvenanceResponse {
  id: string;
  analysis_id: string;
  decision_id: string;
  requirement_id: string;
  requirement_name: string;
  tender_clause?: string | null;
  tender_source_page?: number | null;
  supporting_document?: string | null;
  supporting_page?: number | null;
  proposed_decision: string;
  validated_decision: string;
  was_downgraded: boolean;
  downgrade_reason?: string | null;
  validation_checks: string[];
  failed_checks: string[];
  reason_codes: string[];
  rule_version: string;
  human_override_decision?: string | null;
  human_override_reason?: string | null;
  human_override_at?: string | null;
  created_at: string;
}

export interface ReliabilityDashboardResponse {
  analysis_id: string;
  total_decisions_validated: number;
  accept_count: number;
  send_for_review_count: number;
  abstain_count: number;
  unsupported_accept_blocked: number;
  invalid_source_references: number;
  contradictions_detected: number;
  stale_decisions_identified: number;
  unresolved_critical_findings: number;
  total_open_findings: number;
}

export interface TenderVersionResponse {
  id: string;
  analysis_id: string;
  document_id: string;
  version_identifier: string;
  version_type: string;
  source_filename: string;
  document_hash: string;
  page_count?: number | null;
  processing_status: string;
  previous_version_id?: string | null;
  precedence_status: string;
  supersession_note?: string | null;
  clause_count: number;
  created_at: string;
}

export interface ClauseDiffResponse {
  id: string;
  analysis_id: string;
  base_version_id: string;
  target_version_id: string;
  previous_clause_id?: string | null;
  new_clause_id?: string | null;
  change_classification: 'ADDED' | 'REMOVED' | 'MODIFIED' | 'UNCHANGED' | 'RENUMBERED' | 'AMBIGUOUS' | string;
  previous_text?: string | null;
  new_text?: string | null;
  previous_source_page?: number | null;
  new_source_page?: number | null;
  change_summary: string;
  changed_values: Record<string, unknown>;
  impacted_category?: string | null;
  affected_requirement_id?: string | null;
  affected_decision_id?: string | null;
  stale_decision_flagged: boolean;
  precedence_status: string;
  review_status: string;
  reviewer_note?: string | null;
  created_at: string;
}

export interface AffectedRequirementResponse {
  diff_id: string;
  requirement_id: string;
  requirement_name: string;
  category: string;
  change_classification: string;
  stale_decision_flagged: boolean;
  previous_decision?: string | null;
  current_decision?: string | null;
  review_status: string;
}

export interface ProofGraphNodeResponse {
  id: string;
  analysis_id: string;
  node_type: string;
  record_id: string;
  label: string;
  source_document_id?: string | null;
  source_document_name?: string | null;
  page_number?: number | null;
  status: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface ProofGraphEdgeResponse {
  id: string;
  analysis_id: string;
  source_node_id: string;
  target_node_id: string;
  relationship_type: string;
  supporting_reference?: string | null;
  created_at: string;
}

export interface ProofGraphResponse {
  analysis_id: string;
  nodes: ProofGraphNodeResponse[];
  edges: ProofGraphEdgeResponse[];
  node_count: number;
  edge_count: number;
  node_counts_by_type: Record<string, number>;
}

export interface ExperienceProjectResponse {
  id: string;
  analysis_id: string;
  certificate_id: string;
  document_id?: string | null;
  page_number: number;
  project_name: string;
  client_name?: string | null;
  client_category?: string | null;
  work_order_number?: string | null;
  project_description?: string | null;
  start_date_raw?: string | null;
  completion_date_raw?: string | null;
  contract_value_raw?: string | null;
  contract_value_inr?: number | null;
  completed_value_inr?: number | null;
  completion_status: string;
  work_order_ref?: string | null;
  completion_cert_ref?: string | null;
  source_text?: string | null;
  created_at: string;
}

export interface ExperienceEvaluationResponse {
  id: string;
  analysis_id: string;
  certificate_id: string;
  requirement_id?: string | null;
  project_name?: string | null;
  qualification_status: 'QUALIFIED' | 'NOT_QUALIFIED' | 'SEND_FOR_REVIEW' | 'INSUFFICIENT_EVIDENCE' | string;
  reason: string;
  checks_passed: string[];
  checks_failed: string[];
  created_at: string;
}

export interface SimilarWorkSummaryResponse {
  analysis_id: string;
  overall_outcome: string;
  required_project_count: number;
  qualified_count: number;
  aggregation_allowed: boolean;
  tender_condition?: string | null;
  evaluations: ExperienceEvaluationResponse[];
}

export interface KnockoutFindingResponse {
  id: string;
  analysis_id: string;
  requirement_id?: string | null;
  decision_id?: string | null;
  priority_rank: number;
  category: string;
  severity: string;
  tender_clause: string;
  source_page?: number | null;
  reason_for_criticality: string;
  available_evidence?: string | null;
  evidence_status: string;
  compliance_decision: string;
  corrective_action: string;
  review_status: string;
  action_status: 'PENDING' | 'IN_PROGRESS' | 'RESOLVED' | string;
  created_at: string;
}

export interface KnockoutReadinessResponse {
  analysis_id: string;
  critical_unresolved_conditions: number;
  potential_knockout_risks: number;
  missing_mandatory_documents: number;
  requirements_needing_review: number;
  conditions_supported_by_evidence: number;
  unprocessed_documents: number;
  unresolved_amendment_impacts: number;
  disclaimer: string;
  findings: KnockoutFindingResponse[];
}

export interface ContradictionResponse {
  id: string;
  analysis_id: string;
  field_category: string;
  field_key: string;
  severity: string;
  doc_a_id?: string | null;
  doc_a_name?: string | null;
  page_a: number;
  value_a: string;
  doc_b_id?: string | null;
  doc_b_name?: string | null;
  page_b: number;
  value_b: string;
  explanation: string;
  resolution_status: string;
  created_at: string;
}

export interface PreBidQueryResponse {
  id: string;
  analysis_id: string;
  requirement_id?: string | null;
  corrigendum_id?: string | null;
  issue_category: string;
  exact_clause?: string | null;
  source_document?: string | null;
  source_page?: number | null;
  ambiguity_summary: string;
  why_needed?: string | null;
  draft_question: string;
  edited_question?: string | null;
  potential_impact?: string | null;
  official_query_deadline?: string | null;
  review_status: string;
  affected_by_amendment: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClarificationResponseItem {
  id: string;
  analysis_id: string;
  query_id: string;
  recorded_by_user_id: string;
  response_text: string;
  response_source: string;
  response_date_raw?: string | null;
  resolves_ambiguity: boolean;
  created_at: string;
}

export interface GeneratedReportResponse {
  id: string;
  analysis_id: string;
  created_by_user_id?: string | null;
  report_type: string;
  report_format: 'PDF' | 'JSON' | 'MARKDOWN' | string;
  report_version: number;
  generation_status: string;
  file_checksum?: string | null;
  snapshot_json: Record<string, unknown>;
  error_detail?: string | null;
  created_at: string;
}

export interface DashboardOverviewResponse {
  total_analyses: number;
  active_processing: number;
  completed_analyses: number;
  critical_risks: number;
  pending_reviews: number;
  documents_processed: number;
}

export interface DashboardAnalysisItem {
  id: string;
  name: string;
  tender_reference?: string | null;
  procuring_department?: string | null;
  status: string;
  model_state: string;
  document_count: number;
  requirement_count: number;
  critical_risk_count: number;
  accept_count: number;
  review_count: number;
  abstain_count: number;
  created_at: string;
  updated_at: string;
}

export interface DashboardRecentAnalysesResponse {
  items: DashboardAnalysisItem[];
  total: number;
}

export interface DashboardActionItem {
  id: string;
  analysis_id: string;
  analysis_name: string;
  severity: string;
  title: string;
  reason: string;
  source_reference?: string | null;
  recommended_action: string;
  target_route: string;
  module: string;
}

export interface DashboardActivityItem {
  id: string;
  event_type: string;
  description: string;
  analysis_id?: string | null;
  analysis_name?: string | null;
  target_route: string;
  created_at: string;
}

export interface DashboardReadinessResponse {
  analysis_id: string;
  analysis_name: string;
  total_requirements: number;
  accept_count: number;
  send_for_review_count: number;
  abstain_count: number;
  unresolved_mandatory_count: number;
  missing_supporting_docs: number;
  disclaimer: string;
}

export interface HealthResponse {
  status: 'ok';
  environment: string;
  version: string;
}

export interface ReadinessResponse {
  status: 'ready' | 'not_ready';
  database_connected: boolean;
  database_error: string | null;
}

export interface ModelStatusResponse {
  state: PatramState;
  model_id: string;
  backend: string;
  cuda_available: boolean;
  hf_token_configured: boolean;
  vllm_reachable: boolean;
  blockers: string[];
}

