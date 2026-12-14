import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router";
import { Layout } from "./components/Layout";
import "./index.css";
import { GuidePage } from "./pages/GuidePage";
import { PatientDetailPage } from "./pages/PatientDetailPage";
import { PatientsPage } from "./pages/PatientsPage";
import { ScanWizardPage } from "./pages/ScanWizardPage";
import { WoundDetailPage } from "./pages/WoundDetailPage";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<PatientsPage />} />
          <Route path="scan" element={<ScanWizardPage />} />
          <Route path="patients/:patientId" element={<PatientDetailPage />} />
          <Route path="wounds/:woundId" element={<WoundDetailPage />} />
          <Route path="wounds/:woundId/scan" element={<ScanWizardPage />} />
          <Route path="guide" element={<GuidePage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
