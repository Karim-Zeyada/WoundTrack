import type {
  Assessment,
  ModelStatus,
  Patient,
  PatientCreate,
  PrecheckOut,
  Symptoms,
  Wound,
  WoundCreate,
  WoundDetail,
} from "./types";

export class ApiError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`;
    try {
      const body: unknown = await res.json();
      if (body && typeof body === "object" && "detail" in body) {
        const detail = (body as { detail: unknown }).detail;
        message = typeof detail === "string" ? detail : JSON.stringify(detail);
      }
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, message);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  listPatients: () => request<Patient[]>("/api/patients"),
  getPatient: (id: number) => request<Patient>(`/api/patients/${id}`),
  createPatient: (body: PatientCreate) => request<Patient>("/api/patients", json(body)),

  listWounds: (patientId: number) => request<Wound[]>(`/api/patients/${patientId}/wounds`),
  createWound: (patientId: number, body: WoundCreate) =>
    request<Wound>(`/api/patients/${patientId}/wounds`, json(body)),
  getWound: (id: number) => request<WoundDetail>(`/api/wounds/${id}`),

  getAssessment: (id: number) => request<Assessment>(`/api/assessments/${id}`),
  deleteAssessment: (id: number) =>
    request<void>(`/api/assessments/${id}`, { method: "DELETE" }),
  createAssessment: (woundId: number, image: File, symptoms: Symptoms, capturedAt?: string) => {
    const form = new FormData();
    form.append("image", image);
    form.append("symptoms", JSON.stringify(symptoms));
    if (capturedAt) form.append("captured_at", capturedAt);
    return request<Assessment>(`/api/wounds/${woundId}/assessments`, {
      method: "POST",
      body: form,
    });
  },

  precheckPhoto: (image: File) => {
    const form = new FormData();
    form.append("image", image);
    return request<PrecheckOut>("/api/precheck", {
      method: "POST",
      body: form,
    });
  },

  models: () => request<ModelStatus[]>("/api/models"),
  seedDemo: () => request<{ patients_created: number; assessments_created: number }>("/api/demo/seed", { method: "POST" }),
  reportUrl: (woundId: number) => `/api/wounds/${woundId}/report.pdf`,
  markerUrl: "/api/marker.png",
};
