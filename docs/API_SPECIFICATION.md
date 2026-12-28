# BidRakshak AI — REST API Specification (`docs/API_SPECIFICATION.md`)

**Base Prefix:** `/api/v1`  
**Auth:** JWT Bearer Token (`Authorization: Bearer <token>`) unless marked `Public`.  
**Standard Error Format:** `{"detail": "...", "error_code": "..."}`

---

## 1. Authentication
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/auth/register` | `RegisterRequest(email, password, full_name)` | `UserResponse(id, email, full_name, created_at)` | Public | `400` weak password, `409` email exists |
| `POST` | `/api/v1/auth/login` | `LoginRequest(email, password)` | `TokenResponse(access_token, token_type)` | Public | `401` invalid credentials |
| `GET` | `/api/v1/auth/me` | — | `UserResponse` | Required | `401` invalid/expired token |

## 2. Dashboard
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `GET` | `/api/v1/dashboard/summary` | — | `DashboardSummary(total_analyses, active_jobs, high_risk_count, upcoming_deadlines, model_state)` | Required | `401` |
| `GET` | `/api/v1/dashboard/recent-analyses` | `?limit=10` | `list[AnalysisSummary]` | Required | `401` |

## 3. Analyses
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/analyses` | `AnalysisCreate(name, tender_reference, business_profile_id?)` | `AnalysisDetail` | Required | `422` validation error |
| `GET` | `/api/v1/analyses` | `?skip=0&limit=20` | `list[AnalysisSummary]` | Required | `401` |
| `GET` | `/api/v1/analyses/{analysis_id}` | — | `AnalysisDetail` | Required | `404` not found, `403` forbidden |
| `DELETE` | `/api/v1/analyses/{analysis_id}` | — | `204 No Content` | Required | `404`, `403` |

## 4. Documents & Pages
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/analyses/{analysis_id}/documents` | `multipart/form-data (file, doc_role)` | `DocumentResponse` | Required | `400` invalid/unsafe PDF, `413` >25 MB, `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/documents` | — | `list[DocumentResponse]` | Required | `404`, `403` |
| `GET` | `/api/v1/documents/{document_id}` | — | `DocumentDetail(pages, quality_reports)` | Required | `404`, `403` |
| `GET` | `/api/v1/documents/{document_id}/pages/{page_number}` | — | `image/png` stream | Required | `404` invalid page/doc |

## 5. Processing Jobs
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/analyses/{analysis_id}/process` | `ProcessOptions(use_synthetic_fixture=false)` | `JobResponse(job_id, status)` | Required | `400` no tender PDF, `503` Patram unavailable (when live requested) |
| `GET` | `/api/v1/jobs/{job_id}` | — | `JobStatusResponse(status, progress_pct, current_step, error_message)` | Required | `404` |
| `POST` | `/api/v1/jobs/{job_id}/retry` | — | `JobResponse` | Required | `400` job not failed, `404` |

## 6. Requirements, Compliance & Evidence
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `GET` | `/api/v1/analyses/{analysis_id}/requirements` | — | `list[TenderRequirementResponse]` | Required | `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/compliance` | `?decision=ACCEPT|SEND_FOR_REVIEW|ABSTAIN` | `list[ComplianceDecisionResponse]` | Required | `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/evidence` | — | `ProofGraphResponse` | Required | `404` |
| `GET` | `/api/v1/evidence/{evidence_id}` | — | `SupportingEvidenceResponse` | Required | `404` |

## 7. ClauseDrift, Similar-Work, Contradictions & Pre-Bid
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/analyses/{analysis_id}/corrigenda` | `multipart/form-data (file, corrigendum_number?, precedence_instruction?)` | `CorrigendumResponse` | Required | `400`, `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/changes` | — | `ClauseDriftReportResponse` | Required | `404` |
| `POST` | `/api/v1/analyses/{analysis_id}/reevaluate` | — | `ClauseDriftReportResponse` | Required | `400`, `404` |
| `POST` | `/api/v1/analyses/{analysis_id}/evaluate-experience` | `ExperienceEvalRequest(certificates[])` | `SimilarWorkAssessmentResponse` | Required | `400`, `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/experience-results` | — | `SimilarWorkAssessmentResponse` | Required | `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/contradictions` | — | `list[ContradictionResponse]` | Required | `404` |
| `GET` | `/api/v1/analyses/{analysis_id}/queries` | — | `list[PreBidQueryResponse]` | Required | `404` |
| `POST` | `/api/v1/analyses/{analysis_id}/queries/generate` | — | `list[PreBidQueryResponse]` | Required | `404` |

## 8. Reports & System
| Method | URL | Request Schema | Response Schema | Auth | Error Conditions |
|---|---|---|---|---|---|
| `POST` | `/api/v1/analyses/{analysis_id}/reports` | `ReportCreate(format=MARKDOWN|JSON)` | `ReportResponse(report_id, format, download_url)` | Required | `404` |
| `GET` | `/api/v1/reports/{report_id}/download` | — | File download (`text/markdown` or `application/json`) | Required | `404` |
| `GET` | `/api/v1/system/health` | — | `HealthResponse(status, database_ok, version)` | Public | `503` DB down |
| `GET` | `/api/v1/system/model-status` | — | `ModelStatusResponse(state, model_id, blockers, details)` | Public | — |

