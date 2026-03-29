// frontend/src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "@/components/Layout";
import { Upload } from "@/pages/Upload";
import { TestCases } from "@/pages/TestCases";
import { Run } from "@/pages/Run";
import { Results } from "@/pages/Results";
import { Report } from "@/pages/Report";
import { Settings } from "@/pages/Settings";

const qc = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/upload" replace />} />
            <Route path="upload" element={<Upload />} />
            <Route path="testcases" element={<TestCases />} />
            <Route path="run" element={<Run />} />
            <Route path="results" element={<Results />} />
            <Route path="report" element={<Report />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
