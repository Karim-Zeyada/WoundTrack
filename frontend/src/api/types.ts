// Mirrors backend/app/schemas.py — keep both files in sync.

export type WoundCategory = "acute" | "chronic";
export type RiskLevel = "low" | "medium" | "high";
export type TrendStatus = "insufficient_data" | "healing" | "stalled" | "worsening";
export type AreaUnit = "cm2" | "px";

export interface Patient {
  id: number;
  name: string;
  age: number | null;
  notes: string | null;
  created_at: string;
  wound_count: number;
}

export interface PatientCreate {
  name: string;
  age?: number | null;
  notes?: string | null;
}

export interface Wound {
  id: number;
  patient_id: number;
  location: string;
  category: WoundCategory;
  created_at: string;
  assessment_count: number;
}

export interface WoundCreate {
  location: string;
  category: WoundCategory;
}

export interface Symptoms {
  increasing_pain: boolean;
  warmth: boolean;
  swelling: boolean;
  pus: boolean;
  bad_odor: boolean;
  fever: boolean;
}

export interface Prediction {
  label: string;
  confidence: number;
}

export interface Tissue {
  granulation?: number;
  slough?: number;
  necrotic?: number;
  other?: number;
}

export interface Assessment {
  id: number;
  wound_id: number;
  captured_at: string;
  image_url: string;
  mask_url: string | null;
  overlay_url: string | null;
  area_px: number;
  area_cm2: number | null;
  px_per_cm: number | null;
  segmentation_source: "model" | "fallback";
  wound_type: Prediction | null;
  severity: Prediction | null;
  tissue: Tissue;
  redness_delta: number | null;
  infection_risk: RiskLevel;
  infection_reasons: string[];
  symptoms: Symptoms;
  quality_flags: string[];
  care_tips: string[];
}

export interface TrendPoint {
  assessment_id: number;
  captured_at: string;
  area: number;
  unit: AreaUnit;
}

export interface Trend {
  unit: AreaUnit | null;
  points: TrendPoint[];
  baseline_area: number | null;
  latest_area: number | null;
  reduction_pct: number | null;
  rate_per_week: number | null;
  days_elapsed: number | null;
  status: TrendStatus;
  message: string;
}

export interface WoundDetail extends Wound {
  patient_name: string;
  assessments: Assessment[];
  trend: Trend;
}

export interface ModelStatus {
  name: string;
  loaded: boolean;
  file: string;
  labels: string[];
  metric_summary?: string | null;
}

export interface PrecheckOut {
  marker_detected: boolean;
  px_per_cm: number | null;
  quality_flags: string[];
  ok: boolean;
}

