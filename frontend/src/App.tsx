import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { CompanySearchPage } from "./pages/CompanySearchPage";
import { CompanyVerifyPage } from "./pages/CompanyVerifyPage";
import { DashboardOverviewPage } from "./pages/DashboardOverviewPage";
import { HistoryReportsPage } from "./pages/HistoryReportsPage";
import { ImpactPage } from "./pages/ImpactPage";
import { JobDetectorPage } from "./pages/JobDetectorPage";
import { LandingPage } from "./pages/LandingPage";
import { LegalInfoPage } from "./pages/LegalInfoPage";
import { LoginPage } from "./pages/LoginPage";
import { OfferLetterScannerPage } from "./pages/OfferLetterScannerPage";
import { ProfileSettingsPage } from "./pages/ProfileSettingsPage";
import { QrScannerPage } from "./pages/QrScannerPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ScreenshotAnalyzerPage } from "./pages/ScreenshotAnalyzerPage";
import { UnifiedRiskPage } from "./pages/UnifiedRiskPage";
import { UpiDetectorPage } from "./pages/UpiDetectorPage";
import { UrlScannerPage } from "./pages/UrlScannerPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-brand-bg text-sm text-slate-600">
        Verifying session...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  if (user?.role !== "admin") {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/impact" element={<ImpactPage />} />
      <Route path="/about" element={<ImpactPage />} />
      <Route path="/contact" element={<LandingPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/verify-otp" element={<LoginPage />} />
      <Route path="/forgot-password" element={<LoginPage />} />
      <Route path="/privacy" element={<LegalInfoPage section="privacy" />} />
      <Route path="/terms" element={<LegalInfoPage section="terms" />} />
      <Route path="/help" element={<LegalInfoPage section="help" />} />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardOverviewPage />} />
        <Route path="company-search" element={<CompanySearchPage />} />
        <Route path="company-verify" element={<CompanyVerifyPage />} />
        <Route
          path="recruiter-verify"
          element={<CompanyVerifyPage title="Recruiter Identity Verification" />}
        />
        <Route path="offer-letter" element={<OfferLetterScannerPage />} />
        <Route path="job-detector" element={<JobDetectorPage />} />
        <Route path="upi-detector" element={<UpiDetectorPage />} />
        <Route path="qr-scanner" element={<QrScannerPage />} />
        <Route path="url-scanner" element={<UrlScannerPage />} />
        <Route path="screenshot-analyzer" element={<ScreenshotAnalyzerPage />} />
        <Route path="unified-risk" element={<UnifiedRiskPage />} />
        <Route path="report/:id" element={<HistoryReportsPage />} />
        <Route path="history" element={<HistoryReportsPage />} />
        <Route
          path="reports"
          element={<HistoryReportsPage title="Security Reports & PDF Exports" />}
        />
        <Route path="profile" element={<ProfileSettingsPage tab="profile" />} />
        <Route path="settings" element={<ProfileSettingsPage tab="settings" />} />
        <Route
          path="admin"
          element={
            <AdminRoute>
              <AdminDashboardPage />
            </AdminRoute>
          }
        />
        <Route
          path="admin/companies"
          element={
            <AdminRoute>
              <AdminDashboardPage />
            </AdminRoute>
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
