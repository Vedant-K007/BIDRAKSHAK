import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { ProtectedRoute } from '@/components/common/ProtectedRoute';
import { AppShell } from '@/components/layout/AppShell';
import { Login } from '@/pages/Login';
import { Register } from '@/pages/Register';
import { LandingPage } from '@/pages/LandingPage';
import { Dashboard } from '@/pages/Dashboard';
import { NewAnalysis } from '@/pages/NewAnalysis';
import { MyAnalyses } from '@/pages/MyAnalyses';
import { AnalysisWorkspace } from '@/pages/AnalysisWorkspace';
import { ComplianceMatrix } from '@/pages/ComplianceMatrix';
import { KnockoutScreen } from '@/pages/KnockoutScreen';
import { ProofGraph } from '@/pages/ProofGraph';
import { ClauseDrift } from '@/pages/ClauseDrift';
import { SimilarWork } from '@/pages/SimilarWork';
import { ContradictionRadar } from '@/pages/ContradictionRadar';
import { PreBidQueries } from '@/pages/PreBidQueries';
import { Reports } from '@/pages/Reports';
import { Settings } from '@/pages/Settings';
import { ReliabilityDashboard } from '@/pages/ReliabilityDashboard';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function ProtectedPage({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <AppShell>{children}</AppShell>
    </ProtectedRoute>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/home" element={<LandingPage />} />
      <Route path="/landing" element={<LandingPage />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route path="/" element={<ProtectedPage><Dashboard /></ProtectedPage>} />
      <Route path="/analyses/new" element={<ProtectedPage><NewAnalysis /></ProtectedPage>} />
      <Route path="/analyses" element={<ProtectedPage><MyAnalyses /></ProtectedPage>} />
      <Route path="/analyses/:analysisId" element={<ProtectedPage><AnalysisWorkspace /></ProtectedPage>} />
      <Route path="/reliability" element={<ProtectedPage><ReliabilityDashboard /></ProtectedPage>} />
      <Route path="/compliance" element={<ProtectedPage><ComplianceMatrix /></ProtectedPage>} />
      <Route path="/knockout" element={<ProtectedPage><KnockoutScreen /></ProtectedPage>} />
      <Route path="/proofgraph" element={<ProtectedPage><ProofGraph /></ProtectedPage>} />
      <Route path="/clausedrift" element={<ProtectedPage><ClauseDrift /></ProtectedPage>} />
      <Route path="/similar-work" element={<ProtectedPage><SimilarWork /></ProtectedPage>} />
      <Route path="/contradictions" element={<ProtectedPage><ContradictionRadar /></ProtectedPage>} />
      <Route path="/prebid" element={<ProtectedPage><PreBidQueries /></ProtectedPage>} />
      <Route path="/reports" element={<ProtectedPage><Reports /></ProtectedPage>} />
      <Route path="/settings" element={<ProtectedPage><Settings /></ProtectedPage>} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

