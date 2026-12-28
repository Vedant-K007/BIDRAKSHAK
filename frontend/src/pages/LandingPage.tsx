import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowUpRight,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  FileSearch,
  FileWarning,
  GitCompare,
  MessageSquareMore,
  Network,
  Radar,
  ShieldCheck,
} from 'lucide-react';
import { PublicNavbar } from '@/components/landing/PublicNavbar';
import { StatusBadge } from '@/components/common/StatusBadge';
import { BrandLogo } from '@/components/common/BrandLogo';
import { DEMO_REQUIREMENTS, DEMO_TENDER_META } from '@/data/demoTenderData';

const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Upload your documents',
    description: 'Tender PDFs, corrigendums, and bidder supporting certificates with SHA-256 verification.',
    previewTitle: 'Ingestion & Page Quality Check',
    previewDetail: 'Tender_Solar_2026.pdf (24 pages) · Corrigendum_1.pdf (2 pages) · 100% readable.',
  },
  {
    step: '02',
    title: 'Extract requirements',
    description: 'Patram 1.5 reads rendered page images to extract eligibility, financial, and technical clauses.',
    previewTitle: 'Structured Requirement Extraction',
    previewDetail: 'Clause 4.2 Turnover · Clause 5.1 EMD · Clause 6.1 Similar Work — all page-grounded.',
  },
  {
    step: '03',
    title: 'Verify the evidence',
    description: 'Deterministic rules + Zero Silent Errors match every requirement against bidder proof.',
    previewTitle: 'Evidence-First Compliance Matrix',
    previewDetail: 'Accepted (2) · Review Required (1) · Insufficient Evidence (1). Zero unsupported ACCEPTs.',
  },
  {
    step: '04',
    title: 'Resolve potential risks',
    description: 'Review knockout risks, contradictions, pre-bid queries, and export an audit-ready PDF.',
    previewTitle: 'Actionable Pre-Submission Checklist',
    previewDetail: 'Upload missing ₹2,00,000 EMD proof and clarify Clause 6.1 before deadline.',
  },
];

const FAQS = [
  {
    q: 'What documents can I upload?',
    a: 'You can upload original tender PDFs, corrigendums/amendments, company registration, GST, Udyam/MSME certificates, audited financial statements, CA turnover certificates, work orders, completion certificates, and EMD receipts.',
  },
  {
    q: 'How does BidRakshak verify a requirement?',
    a: 'Rendered PDF pages are read via Patram 1.5 (or explicitly labelled synthetic fixture mode when GPU/HF access is unavailable), normalized into Pydantic schemas, and checked by deterministic financial, experience, expiry, and cross-document contradiction rules.',
  },
  {
    q: 'What happens when evidence is missing?',
    a: 'BidRakshak AI never guesses or auto-accepts. Missing or unreadable evidence produces ABSTAIN (Insufficient Evidence) or SEND_FOR_REVIEW (Review Required) with exact remediation steps.',
  },
  {
    q: 'Can I upload multiple corrigendums?',
    a: 'Yes. ClauseDrift preserves original tender versions, tracks corrigendums chronologically, highlights changed thresholds or deadlines side by side, and flags affected compliance decisions as stale for re-evaluation.',
  },
  {
    q: 'Can I verify the original source of a decision?',
    a: 'Yes. Every requirement, evidence record, and decision retains its source document and page number, and ProofGraph traces the complete chain from tender clause to decision.',
  },
  {
    q: 'Does BidRakshak guarantee tender acceptance?',
    a: 'No. BidRakshak AI is decision-support software that surfaces potential rejection risks and missing proofs. Final eligibility and award decisions rest solely with the procuring authority.',
  },
  {
    q: 'How are my documents handled?',
    a: 'Uploaded PDFs are validated for MIME/magic bytes, stored under user- and analysis-scoped UUID paths, isolated by JWT ownership checks, and scanned for prompt-injection text.',
  },
];

export function LandingPage() {
  const [selectedReqId, setSelectedReqId] = useState<string>(DEMO_REQUIREMENTS[0].id);
  const [activeStage, setActiveStage] = useState<number>(0);
  const [zeroSilentStep, setZeroSilentStep] = useState<'ABSTAIN' | 'SEND_FOR_REVIEW' | 'ACCEPT'>('ABSTAIN');
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  const selectedReq =
    DEMO_REQUIREMENTS.find((r) => r.id === selectedReqId) ?? DEMO_REQUIREMENTS[0];

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#0F172A]">
      <PublicNavbar />

      {/* 6.2 HERO SECTION */}
      <section
        className="relative flex min-h-[92vh] items-center justify-center overflow-hidden bg-[#071B3A] pt-20 text-white"
        style={{
          backgroundImage: `linear-gradient(180deg, rgba(7,27,58,0.68) 0%, rgba(24,90,219,0.45) 52%, rgba(7,27,58,0.72) 100%), url('/hero-infrastructure.svg')`,
          backgroundSize: 'cover',
          backgroundPosition: 'center bottom',
        }}
      >
        <div className="mx-auto max-w-[1280px] px-4 py-24 text-center sm:px-6 lg:px-8">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-blue-200">
            AI-Powered Tender Compliance
          </p>
          <h1 className="mx-auto mt-5 max-w-4xl text-[40px] font-semibold leading-[1.08] tracking-tight text-white sm:text-[64px] lg:text-[74px]">
            Know what could get
            <br />
            your bid rejected.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-blue-100 sm:text-xl">
            Check tender requirements against your documents, identify rejection risks and verify
            every finding with the original evidence.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              to="/register"
              className="group inline-flex items-center gap-3 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-[#071B3A] shadow-lg transition-all duration-150 hover:-translate-y-0.5 hover:bg-blue-50"
            >
              <span>Analyze a Tender</span>
              <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#071B3A] text-white transition-transform duration-150 group-hover:translate-x-0.5">
                <ArrowUpRight className="h-4 w-4" />
              </span>
            </Link>

            <a
              href="#product-preview"
              className="inline-flex items-center gap-2 rounded-xl px-5 py-3 text-sm font-medium text-white/90 underline-offset-4 transition-all hover:text-white hover:underline"
            >
              Explore Sample Analysis
              <ArrowUpRight className="h-4 w-4" />
            </a>
          </div>
        </div>
      </section>

      {/* 6.3 INTERACTIVE PRODUCT PREVIEW */}
      <section id="product-preview" className="mx-auto max-w-[1280px] px-4 py-24 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-3xl font-semibold tracking-tight text-[#071B3A] sm:text-5xl">
            Every requirement. Every document. Every decision.
          </h2>
          <p className="mx-auto mt-4 max-w-2xl text-base text-[#475569] sm:text-lg">
            Trace each compliance finding back to the exact tender clause and supporting evidence.
          </p>
        </div>

        <div className="mt-12 overflow-hidden rounded-[20px] border border-[#E2E8F0] bg-white shadow-xl">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] bg-[#0B2142] px-6 py-3.5 text-xs text-white">
            <div className="flex items-center gap-3">
              <span className="font-mono text-blue-200">{DEMO_TENDER_META.tenderId}</span>
              <span className="font-semibold">{DEMO_TENDER_META.tenderTitle}</span>
            </div>
            <span className="rounded border border-cyan-400/40 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[11px] text-cyan-200">
              {DEMO_TENDER_META.label}
            </span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12">
            {/* Requirement list */}
            <div className="border-b border-[#E2E8F0] bg-[#F7F9FC] p-5 lg:col-span-5 lg:border-b-0 lg:border-r">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#64748B]">
                Extracted Requirements (Click to inspect)
              </div>
              <div className="mt-3 space-y-2.5">
                {DEMO_REQUIREMENTS.map((req) => {
                  const active = req.id === selectedReq.id;
                  return (
                    <button
                      key={req.id}
                      type="button"
                      onClick={() => setSelectedReqId(req.id)}
                      className={`w-full rounded-xl border p-3.5 text-left transition-all ${
                        active
                          ? 'border-[#185ADB] bg-[#EFF6FF] shadow-sm'
                          : 'border-[#E2E8F0] bg-white hover:border-blue-300'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs text-[#64748B]">{req.clauseRef}</span>
                        <StatusBadge label={req.decision} />
                      </div>
                      <div className="mt-1.5 text-sm font-semibold text-[#0F172A]">
                        {req.title}
                      </div>
                      <div className="mt-0.5 text-xs text-[#475569]">{req.requiredCondition}</div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Highlighted Passage & Evidence Panel */}
            <div className="p-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs text-[#185ADB]">{selectedReq.tenderSource}</span>
                  <h3 className="mt-0.5 text-lg font-semibold text-[#0F172A]">
                    {selectedReq.title}
                  </h3>
                </div>
                <StatusBadge label={selectedReq.decision} />
              </div>

              <div className="mt-5 rounded-xl border border-blue-200 bg-[#EFF6FF] p-4">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#185ADB]">
                  Highlighted Tender Clause
                </div>
                <p className="mt-1.5 text-sm leading-relaxed text-[#0F172A]">
                  “{selectedReq.highlightedPassage}”
                </p>
              </div>

              <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F7F9FC] p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                    Submitted Evidence
                  </div>
                  <p className="mt-1 text-sm font-medium text-[#0F172A]">
                    {selectedReq.submittedEvidence}
                  </p>
                  <p className="mt-1 font-mono text-xs text-[#64748B]">
                    {selectedReq.evidenceSource}
                  </p>
                </div>
                <div className="rounded-xl border border-[#E2E8F0] bg-[#F7F9FC] p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                    Decision & Corrective Action
                  </div>
                  <p className="mt-1 text-sm text-[#0F172A]">{selectedReq.explanation}</p>
                  <p className="mt-1.5 text-xs font-medium text-[#185ADB]">
                    Next: {selectedReq.action}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6.4 PROBLEM SECTION */}
      <section className="border-y border-[#E2E8F0] bg-white py-24">
        <div className="mx-auto max-w-[1280px] px-4 sm:px-6 lg:px-8">
          <h2 className="max-w-2xl text-3xl font-semibold tracking-tight text-[#071B3A] sm:text-5xl">
            A single missed clause can put your bid at risk.
          </h2>
          <div className="mt-12 grid grid-cols-1 gap-8 md:grid-cols-2">
            {[
              {
                icon: FileWarning,
                title: 'Missing mandatory certificates',
                desc: 'Bids are rejected at technical opening when an EMD receipt, Udyam annexure, or signed declaration is omitted.',
                snippet: 'Clause 5.1: Bids without EMD ₹2,00,000 shall be summarily rejected.',
              },
              {
                icon: AlertTriangle,
                title: 'Incorrect financial eligibility',
                desc: 'Submitting turnover from the wrong financial year or misreading net-worth conditions leads to silent disqualification.',
                snippet: 'Clause 4.2: Minimum average annual turnover over preceding 3 FYs.',
              },
              {
                icon: GitCompare,
                title: 'Overlooked corrigendums',
                desc: 'Amendments frequently revise EMD values, turnover thresholds, or submission deadlines after the original tender.',
                snippet: 'Corrigendum 1: Turnover threshold revised from ₹2 Cr to ₹3 Cr.',
              },
              {
                icon: Radar,
                title: 'Conflicting bidder information',
                desc: 'Mismatched GSTINs, entity names, or project completion dates across uploaded PDFs trigger scrutiny.',
                snippet: 'GST Certificate vs Financial Statement: Conflicting registration ID.',
              },
            ].map((item) => (
              <div
                key={item.title}
                className="flex gap-4 rounded-xl border border-[#E2E8F0] bg-[#F7F9FC] p-6"
              >
                <item.icon className="h-6 w-6 shrink-0 text-[#B91C1C]" />
                <div>
                  <h3 className="text-base font-semibold text-[#0F172A]">{item.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#475569]">{item.desc}</p>
                  <p className="mt-3 rounded border border-[#E2E8F0] bg-white px-3 py-1.5 font-mono text-xs text-[#64748B]">
                    {item.snippet}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6.5 HOW IT WORKS */}
      <section id="how-it-works" className="mx-auto max-w-[1280px] px-4 py-24 sm:px-6 lg:px-8">
        <h2 className="text-center text-3xl font-semibold tracking-tight text-[#071B3A] sm:text-5xl">
          From tender PDF to audit-ready clarity.
        </h2>
        <div className="mt-12 grid grid-cols-1 gap-4 md:grid-cols-4">
          {HOW_IT_WORKS_STEPS.map((st, idx) => (
            <button
              key={st.step}
              type="button"
              onClick={() => setActiveStage(idx)}
              className={`rounded-xl border p-5 text-left transition-all ${
                activeStage === idx
                  ? 'border-[#185ADB] bg-[#EFF6FF] shadow-sm'
                  : 'border-[#E2E8F0] bg-white hover:border-blue-300'
              }`}
            >
              <div className="font-mono text-xs font-semibold text-[#185ADB]">STEP {st.step}</div>
              <div className="mt-2 text-base font-semibold text-[#0F172A]">{st.title}</div>
              <p className="mt-1.5 text-xs leading-relaxed text-[#475569]">{st.description}</p>
            </button>
          ))}
        </div>
        <div className="mt-6 rounded-2xl border border-[#E2E8F0] bg-white p-6 shadow-sm">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#0891B2]">
            Stage {HOW_IT_WORKS_STEPS[activeStage].step} Preview
          </div>
          <div className="mt-1 text-lg font-semibold text-[#0F172A]">
            {HOW_IT_WORKS_STEPS[activeStage].previewTitle}
          </div>
          <p className="mt-1 font-mono text-sm text-[#475569]">
            {HOW_IT_WORKS_STEPS[activeStage].previewDetail}
          </p>
        </div>
      </section>

      {/* 6.6 FEATURE SHOWCASE */}
      <section id="features" className="border-t border-[#E2E8F0] bg-white py-24">
        <div className="mx-auto max-w-[1280px] space-y-20 px-4 sm:px-6 lg:px-8">
          {[
            {
              code: 'FEATURE 01 — Compliance Analyzer',
              heading: 'Check every requirement against your documents.',
              desc: 'Every extracted condition is matched against financial statements, certificates, and declarations with page-level provenance.',
              icon: ShieldCheck,
              preview: 'Compliance Matrix · Turnover: Accepted · GST: Accepted · EMD: Insufficient Evidence',
            },
            {
              code: 'FEATURE 02 — ProofGraph',
              heading: 'See the evidence behind every decision.',
              desc: 'Trace Tender Clause → Extracted Requirement → Bidder Document → Evidence Page → Compliance Decision.',
              icon: Network,
              preview: 'Tender Clause 4.2 → Requirement → CA_Turnover_Cert.pdf (p.1) → Accepted',
            },
            {
              code: 'FEATURE 03 — ClauseDrift',
              heading: 'Know exactly what changed.',
              desc: 'Side-by-side comparison of original tender clauses against corrigendums, automatically flagging stale decisions.',
              icon: GitCompare,
              preview: 'Original: ₹2.00 Crore → Corrigendum 1: ₹3.00 Crore · Stale Decision Flagged',
            },
            {
              code: 'FEATURE 04 — Knockout Screening',
              heading: 'Find the issues that could disqualify your bid.',
              desc: 'Prioritized disqualifiers, missing mandatory proofs, and unresolved amendments surfaced before bid preparation.',
              icon: AlertTriangle,
              preview: 'P1 Critical: Missing EMD ₹2,00,000 · P4 High: Ambiguous Project #3 Completion Date',
            },
            {
              code: 'FEATURE 05 — Contradiction Radar',
              heading: 'Catch conflicting information across documents.',
              desc: 'Normalizes harmless formatting variations while surfacing genuine GSTIN, turnover, and date conflicts.',
              icon: Radar,
              preview: 'GST_Cert.pdf (p.1): 27ABCDE1234F1Z5 vs Financial_Stmt.pdf (p.1): 27ZZZZZ9999Z1Z1',
            },
            {
              code: 'FEATURE 06 — Similar-Work Solver',
              heading: 'Check whether your experience qualifies.',
              desc: 'Evaluates each work order and completion certificate individually without assuming project aggregation.',
              icon: Briefcase,
              preview: 'Required: 3 projects ≥ ₹50L · Qualified: 2 · Needs Review: 1 (Aggregation: Not Permitted)',
            },
            {
              code: 'FEATURE 07 — Pre-Bid Queries',
              heading: 'Clarify ambiguous requirements before submission.',
              desc: 'Drafts grounded clarification questions citing exact clauses and pages for your review and external submission.',
              icon: MessageSquareMore,
              preview: '[DRAFT] Clause 6.1 (p.18): Please clarify whether project aggregation is permitted.',
            },
            {
              code: 'FEATURE 08 — Document Quality',
              heading: 'Identify evidence that cannot be reliably verified.',
              desc: 'OpenCV page checks flag unreadable scans, low resolution, and untrusted prompt-injection instructions.',
              icon: FileSearch,
              preview: 'Page 7 Warning: Low contrast scan · Page 12: Suspicious instruction text quarantined',
            },
          ].map((feat, idx) => (
            <div
              key={feat.code}
              className={`grid grid-cols-1 items-center gap-10 lg:grid-cols-12 ${
                idx % 2 === 1 ? 'lg:flex-row-reverse' : ''
              }`}
            >
              <div className="lg:col-span-6">
                <div className="text-xs font-semibold uppercase tracking-wider text-[#185ADB]">
                  {feat.code}
                </div>
                <h3 className="mt-2 text-2xl font-semibold tracking-tight text-[#071B3A] sm:text-3xl">
                  {feat.heading}
                </h3>
                <p className="mt-3 text-base leading-relaxed text-[#475569]">{feat.desc}</p>
              </div>
              <div className="rounded-2xl border border-[#E2E8F0] bg-[#F7F9FC] p-6 lg:col-span-6">
                <div className="flex items-center gap-2.5 text-sm font-semibold text-[#0F172A]">
                  <feat.icon className="h-5 w-5 text-[#185ADB]" />
                  <span>Live Workspace Module</span>
                </div>
                <div className="mt-3 rounded-lg border border-[#E2E8F0] bg-white p-4 font-mono text-xs text-[#475569]">
                  {feat.preview}
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 6.7 ZERO SILENT ERRORS SECTION */}
      <section className="bg-[#071B3A] py-24 text-white">
        <div className="mx-auto max-w-[1280px] px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-[#60A5FA]">
              Track 3 — Zero Silent Errors
            </p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight sm:text-5xl">
              When evidence is insufficient, the system should say so.
            </h2>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
            <div className="rounded-2xl border border-emerald-500/30 bg-white/5 p-6">
              <StatusBadge label="ACCEPT" />
              <p className="mt-3 text-sm text-blue-100">
                Sufficient traceable evidence supports the requirement and passes deterministic rules.
              </p>
            </div>
            <div className="rounded-2xl border border-amber-500/30 bg-white/5 p-6">
              <StatusBadge label="SEND_FOR_REVIEW" />
              <p className="mt-3 text-sm text-blue-100">
                The evidence is ambiguous, conflicting, or requires human verification.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-500/40 bg-white/5 p-6">
              <StatusBadge label="ABSTAIN" />
              <p className="mt-3 text-sm text-blue-100">
                Available evidence is missing, unreadable, or insufficient for a responsible decision.
              </p>
            </div>
          </div>

          <div className="mt-10 rounded-2xl border border-white/15 bg-white/5 p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-blue-200">
                  Illustrative Reliability Transition
                </div>
                <div className="mt-1 text-sm text-white">
                  Requirement: Earnest Money Deposit (₹2,00,000)
                </div>
              </div>
              <div className="flex gap-2">
                {(['ABSTAIN', 'SEND_FOR_REVIEW', 'ACCEPT'] as const).map((state) => (
                  <button
                    key={state}
                    type="button"
                    onClick={() => setZeroSilentStep(state)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                      zeroSilentStep === state
                        ? 'bg-[#2563EB] text-white'
                        : 'bg-white/10 text-blue-100 hover:bg-white/20'
                    }`}
                  >
                    {state === 'ABSTAIN'
                      ? '1. No Receipt'
                      : state === 'SEND_FOR_REVIEW'
                      ? '2. Partial Exemption'
                      : '3. Verified Receipt'}
                  </button>
                ))}
              </div>
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-white/10 pt-4 text-sm">
              <StatusBadge label={zeroSilentStep} />
              <span className="text-blue-100">
                {zeroSilentStep === 'ABSTAIN' &&
                  'No EMD proof uploaded — system refuses to guess and abstains.'}
                {zeroSilentStep === 'SEND_FOR_REVIEW' &&
                  'Udyam certificate uploaded, but tender wording requires human verification of exemption.'}
                {zeroSilentStep === 'ACCEPT' &&
                  'Verified NEFT receipt for ₹2,00,000 on p.1 satisfies Clause 5.1.'}
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* 6.8 TARGET USERS */}
      <section id="solutions" className="mx-auto max-w-[1280px] px-4 py-24 sm:px-6 lg:px-8">
        <h2 className="text-3xl font-semibold tracking-tight text-[#071B3A] sm:text-4xl">
          Built for Indian procurement teams.
        </h2>
        <div className="mt-10 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-5">
          {[
            { role: 'MSMEs', benefit: 'Catch disqualifying gaps before investing in bid preparation.' },
            { role: 'Contractors', benefit: 'Verify work orders and completion certificates against similar-work rules.' },
            { role: 'Suppliers', benefit: 'Track corrigendums and technical spec changes across tender versions.' },
            { role: 'Tender Consultants', benefit: 'Review multi-document client bids with page-level ProofGraph traceability.' },
            { role: 'Compliance Teams', benefit: 'Export audit-ready PDF reports and formula-safe CSV matrices.' },
          ].map((u) => (
            <div key={u.role} className="rounded-xl border border-[#E2E8F0] bg-white p-5">
              <CheckCircle2 className="h-5 w-5 text-[#185ADB]" />
              <h3 className="mt-3 text-base font-semibold text-[#0F172A]">{u.role}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-[#475569]">{u.benefit}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 6.9 FAQ */}
      <section id="faq" className="border-t border-[#E2E8F0] bg-white py-24">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-center text-3xl font-semibold tracking-tight text-[#071B3A] sm:text-4xl">
            Frequently Asked Questions
          </h2>
          <div className="mt-10 divide-y divide-[#E2E8F0] rounded-2xl border border-[#E2E8F0]">
            {FAQS.map((item, idx) => (
              <div key={item.q} className="p-5">
                <button
                  type="button"
                  onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                  className="flex w-full items-center justify-between text-left text-sm font-semibold text-[#0F172A]"
                >
                  <span>{item.q}</span>
                  <ChevronDown
                    className={`h-4 w-4 text-[#64748B] transition-transform ${
                      openFaq === idx ? 'rotate-180' : ''
                    }`}
                  />
                </button>
                {openFaq === idx && (
                  <p className="mt-2.5 text-sm leading-relaxed text-[#475569]">{item.a}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6.10 FINAL CTA & FOOTER */}
      <section className="bg-[#185ADB] py-20 text-center text-white">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">
            Review your bid before the deadline.
          </h2>
          <p className="mt-4 text-base text-blue-100">
            Evidence-backed compliance analysis powered by Patram 1.5 and Zero Silent Errors.
          </p>
          <div className="mt-8">
            <Link
              to="/register"
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-semibold text-[#071B3A] shadow-md hover:bg-blue-50"
            >
              Start Your Analysis
              <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-[#E2E8F0] bg-[#071B3A] py-12 text-xs text-blue-200">
        <div className="mx-auto flex max-w-[1280px] flex-col justify-between gap-6 px-4 sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <div>
            <BrandLogo variant="light" />
            <p className="mt-2 max-w-md text-blue-200/80">
              Decision-support software for Indian MSMEs. Not legal advice or a guarantee of tender
              acceptance.
            </p>
          </div>
          <div className="flex flex-wrap gap-6">
            <Link to="/login" className="hover:text-white">
              Sign In
            </Link>
            <Link to="/register" className="hover:text-white">
              Create Account
            </Link>
            <a href="#features" className="hover:text-white">
              Features
            </a>
            <a href="#faq" className="hover:text-white">
              FAQ
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
