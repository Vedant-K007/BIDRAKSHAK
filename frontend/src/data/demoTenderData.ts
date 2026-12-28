export interface DemoRequirement {
  id: string;
  clauseRef: string;
  title: string;
  category: string;
  requiredCondition: string;
  submittedEvidence: string;
  tenderSource: string;
  evidenceSource: string;
  highlightedPassage: string;
  decision: 'ACCEPT' | 'SEND_FOR_REVIEW' | 'ABSTAIN';
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  explanation: string;
  action: string;
}

export const DEMO_TENDER_META = {
  tenderTitle: 'Supply and Installation of Solar Street Lighting Systems',
  tenderId: 'BR-DEMO-2026-0142',
  bidderName: 'Aarohan Engineering Pvt. Ltd.',
  label: 'ILLUSTRATIVE SYNTHETIC DEMONSTRATION',
};

export const DEMO_REQUIREMENTS: DemoRequirement[] = [
  {
    id: 'turnover',
    clauseRef: 'Clause 4.2',
    title: 'Minimum Annual Turnover',
    category: 'Financial Eligibility',
    requiredCondition: 'Average annual turnover of at least ₹2.00 Crore over last 3 FYs',
    submittedEvidence: 'CA-certified turnover of ₹2.40 Crore (FY 2023–26)',
    tenderSource: 'Tender_Solar_2026.pdf · p.14',
    evidenceSource: 'CA_Turnover_Cert.pdf · p.1',
    highlightedPassage:
      'Clause 4.2: The bidder must demonstrate a minimum average annual turnover of ₹2.00 Crore during the preceding three financial years.',
    decision: 'ACCEPT',
    severity: 'LOW',
    explanation: 'CA-certified turnover of ₹2.40 Crore satisfies the ₹2.00 Crore threshold.',
    action: 'No action required unless amended by corrigendum.',
  },
  {
    id: 'similar-work',
    clauseRef: 'Clause 6.1',
    title: 'Similar-Work Experience',
    category: 'Technical Experience',
    requiredCondition: 'Three completed solar street lighting projects ≥ ₹50 Lakh each',
    submittedEvidence: 'Two verified completion certificates + one ambiguous work order',
    tenderSource: 'Tender_Solar_2026.pdf · p.18',
    evidenceSource: 'Work_Orders_Bundle.pdf · p.4',
    highlightedPassage:
      'Clause 6.1: Bidder shall have completed at least 3 similar solar street lighting installations each valuing not less than ₹50 Lakh.',
    decision: 'SEND_FOR_REVIEW',
    severity: 'HIGH',
    explanation:
      'Two projects are verified as completed; the third certificate lacks an explicit completion date.',
    action: 'Upload signed completion certificate for Project #3 or raise a pre-bid query.',
  },
  {
    id: 'gst',
    clauseRef: 'Clause 3.1',
    title: 'GST Registration Certificate',
    category: 'Mandatory Registrations',
    requiredCondition: 'Valid active GST registration in India',
    submittedEvidence: 'Active synthetic GSTIN certificate verified on p.1',
    tenderSource: 'Tender_Solar_2026.pdf · p.9',
    evidenceSource: 'GST_Registration_Synthetic.pdf · p.1',
    highlightedPassage:
      'Clause 3.1: Copies of valid GST registration certificate must be enclosed with the technical bid.',
    decision: 'ACCEPT',
    severity: 'LOW',
    explanation: 'Valid registration certificate matches Aarohan Engineering Pvt. Ltd.',
    action: 'Verified.',
  },
  {
    id: 'emd',
    clauseRef: 'Clause 5.1',
    title: 'Earnest Money Deposit (EMD)',
    category: 'EMD & Bid Security',
    requiredCondition: 'EMD of ₹2,00,000 via DD/NEFT or valid tender-compliant exemption',
    submittedEvidence: 'No EMD receipt or exemption proof uploaded',
    tenderSource: 'Tender_Solar_2026.pdf · p.11',
    evidenceSource: 'Not found in uploaded documents',
    highlightedPassage:
      'Clause 5.1: Bids without Earnest Money Deposit of ₹2,00,000 or valid exemption proof shall be summarily rejected.',
    decision: 'ABSTAIN',
    severity: 'CRITICAL',
    explanation: 'Mandatory EMD payment receipt or exemption certificate is missing.',
    action: 'Upload NEFT/DD receipt for ₹2,00,000 or verify MSME exemption eligibility before submission.',
  },
];

