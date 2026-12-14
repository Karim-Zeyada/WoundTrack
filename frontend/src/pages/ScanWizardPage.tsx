import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { api } from "../api/client";
import type { Assessment, Patient, Symptoms, Wound, WoundCategory } from "../api/types";
import { AnalyzingPipeline } from "../components/AnalyzingPipeline";
import { CameraCapture, type CapturedPhoto } from "../components/CameraCapture";
import { RiskBadge, TissueBar } from "../components/indicators";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  Button,
  ButtonLink,
  ErrorNote,
  Field,
  Panel,
  inputClass,
} from "../components/ui";
import { fmtArea, fmtDateTime, fmtPct, humanize } from "../lib/format";

const DEFAULT_SYMPTOMS: Symptoms = {
  increasing_pain: false,
  warmth: false,
  swelling: false,
  pus: false,
  bad_odor: false,
  fever: false,
};

const SYMPTOM_CARDS: { key: keyof Symptoms; label: string; sub: string }[] = [
  { key: "increasing_pain", label: "Increasing pain", sub: "Throbbing or worsening tenderness" },
  { key: "warmth", label: "Warm to touch", sub: "Skin around wound feels hot" },
  { key: "swelling", label: "Swelling", sub: "Puffiness or tightness near edge" },
  { key: "pus", label: "Pus / drainage", sub: "Thick yellow, green, or cloudy fluid" },
  { key: "bad_odor", label: "Unpleasant odor", sub: "Strong smell from dressing" },
  { key: "fever", label: "Fever / chills", sub: "Body temperature > 38 °C (100.4 °F)" },
];

type Step = 1 | 2 | 3 | 4;

export function ScanWizardPage() {
  const { woundId: paramWoundId } = useParams();
  const initialWoundId = paramWoundId ? Number(paramWoundId) : null;

  const [step, setStep] = useState<Step>(initialWoundId ? 2 : 1);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState<number | null>(null);
  const [wounds, setWounds] = useState<Wound[]>([]);
  const [targetWoundId, setTargetWoundId] = useState<number | null>(initialWoundId);
  const [targetLabel, setTargetLabel] = useState<string>(
    initialWoundId ? `Wound #${initialWoundId}` : "",
  );

  // Quick-create patient + wound state
  const [newPatientName, setNewPatientName] = useState("");
  const [newWoundLocation, setNewWoundLocation] = useState("");
  const [newWoundCategory, setNewWoundCategory] = useState<WoundCategory>("chronic");
  const [creatingTarget, setCreatingTarget] = useState(false);

  // Capture & analysis state
  const [photo, setPhoto] = useState<CapturedPhoto | null>(null);
  const [symptoms, setSymptoms] = useState<Symptoms>(DEFAULT_SYMPTOMS);
  const [capturedAt, setCapturedAt] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Assessment | null>(null);

  useEffect(() => {
    if (initialWoundId) {
      api
        .getWound(initialWoundId)
        .then((w) => setTargetLabel(`${w.patient_name} — ${w.location} (${w.category})`))
        .catch(() => {});
      return;
    }
    api
      .listPatients()
      .then((list) => {
        setPatients(list);
        if (list[0]) setSelectedPatientId(list[0].id);
      })
      .catch(() => {});
  }, [initialWoundId]);

  useEffect(() => {
    if (!selectedPatientId) {
      setWounds([]);
      return;
    }
    api
      .listWounds(selectedPatientId)
      .then((list) => {
        setWounds(list);
        if (list[0]) {
          setTargetWoundId(list[0].id);
          const p = patients.find((x) => x.id === selectedPatientId);
          setTargetLabel(`${p?.name ?? "Patient"} — ${list[0].location} (${list[0].category})`);
        } else {
          setTargetWoundId(null);
        }
      })
      .catch(() => {});
  }, [selectedPatientId, patients]);

  async function onQuickCreateTarget(e: FormEvent) {
    e.preventDefault();
    if (!newWoundLocation.trim()) return;
    setCreatingTarget(true);
    setError(null);
    try {
      let pid = selectedPatientId;
      let pname = patients.find((p) => p.id === pid)?.name ?? "";
      if (!pid || newPatientName.trim()) {
        const createdP = await api.createPatient({
          name: newPatientName.trim() || "Demo Patient",
        });
        pid = createdP.id;
        pname = createdP.name;
      }
      const createdW = await api.createWound(pid, {
        location: newWoundLocation.trim(),
        category: newWoundCategory,
      });
      setTargetWoundId(createdW.id);
      setTargetLabel(`${pname} — ${createdW.location} (${createdW.category})`);
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setCreatingTarget(false);
    }
  }

  async function runAnalysis() {
    if (!photo || !targetWoundId) return;
    setStep(4);
    setAnalyzing(true);
    setError(null);
    setResult(null);

    const minDelay = new Promise((r) => window.setTimeout(r, 2500));
    try {
      const [created] = await Promise.all([
        api.createAssessment(
          targetWoundId,
          photo.file,
          symptoms,
          capturedAt ? new Date(capturedAt).toISOString() : undefined,
        ),
        minDelay,
      ]);
      setResult(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setStep(3);
    } finally {
      setAnalyzing(false);
    }
  }

  const steps = [
    { num: 1 as const, label: "1. Patient & Wound" },
    { num: 2 as const, label: "2. Camera Capture" },
    { num: 3 as const, label: "3. Symptoms" },
    { num: 4 as const, label: "4. AI Analysis" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={
          initialWoundId ? (
            <Link to={`/wounds/${initialWoundId}`} className="hover:text-ink">
              ← Back to wound timeline
            </Link>
          ) : (
            <Link to="/" className="hover:text-ink">
              ← Back to patients
            </Link>
          )
        }
        title="Guided Wound Capture & Assessment"
        actions={targetLabel && <Badge tone="accent">{targetLabel}</Badge>}
      />

      {/* Stepper Bar */}
      <ol className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {steps.map((s) => {
          const active = step === s.num;
          const done = step > s.num;
          return (
            <li
              key={s.num}
              className={`flex items-center gap-2 rounded-xl border px-3.5 py-2.5 text-xs font-semibold transition-colors ${
                active
                  ? "border-accent bg-accent-soft text-accent-strong"
                  : done
                    ? "border-line bg-surface text-ink"
                    : "border-line/60 bg-sunken/60 text-muted"
              }`}
            >
              <span
                className={`grid size-5 shrink-0 place-items-center rounded-full text-[11px] ${
                  done
                    ? "bg-ok text-white"
                    : active
                      ? "bg-accent text-white"
                      : "bg-line text-muted"
                }`}
              >
                {done ? "✓" : s.num}
              </span>
              <span className="truncate">{s.label.split(". ")[1]}</span>
            </li>
          );
        })}
      </ol>

      {error && <ErrorNote message={error} />}

      {/* STEP 1: Select or Quick-Create Patient & Wound */}
      {step === 1 && (
        <div className="grid gap-6 md:grid-cols-2">
          <Panel title="Select Existing Patient & Wound">
            {patients.length === 0 ? (
              <p className="text-sm text-muted">
                No patients exist yet. Create your first patient & wound on the right to open the
                camera immediately.
              </p>
            ) : (
              <div className="space-y-4">
                <Field label="Patient">
                  <select
                    value={selectedPatientId ?? ""}
                    onChange={(e) => setSelectedPatientId(Number(e.target.value))}
                    className={inputClass}
                  >
                    {patients.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} {p.age !== null ? `(${p.age} yrs)` : ""}
                      </option>
                    ))}
                  </select>
                </Field>

                {wounds.length > 0 ? (
                  <>
                    <Field label="Wound location">
                      <select
                        value={targetWoundId ?? ""}
                        onChange={(e) => {
                          const wid = Number(e.target.value);
                          setTargetWoundId(wid);
                          const w = wounds.find((x) => x.id === wid);
                          const p = patients.find((x) => x.id === selectedPatientId);
                          if (w) {
                            setTargetLabel(`${p?.name ?? "Patient"} — ${w.location} (${w.category})`);
                          }
                        }}
                        className={inputClass}
                      >
                        {wounds.map((w) => (
                          <option key={w.id} value={w.id}>
                            {w.location} ({w.category} · {w.assessment_count} photos)
                          </option>
                        ))}
                      </select>
                    </Field>
                    <Button
                      type="button"
                      disabled={!targetWoundId}
                      onClick={() => setStep(2)}
                      className="w-full"
                    >
                      Open Camera for Selected Wound →
                    </Button>
                  </>
                ) : (
                  <p className="text-xs text-muted">
                    This patient has no registered wound yet. Add the wound location on the right.
                  </p>
                )}
              </div>
            )}
          </Panel>

          <Panel title="Or Quick-Create New Patient / Wound">
            <form onSubmit={onQuickCreateTarget} className="space-y-4">
              <Field
                label="New patient name"
                hint={
                  selectedPatientId
                    ? "Leave blank to add the wound to the selected patient on the left."
                    : "Required for your first patient."
                }
              >
                <input
                  required={!selectedPatientId}
                  value={newPatientName}
                  onChange={(e) => setNewPatientName(e.target.value)}
                  placeholder="e.g. Ahmed Hassan"
                  className={inputClass}
                />
              </Field>
              <Field label="Wound anatomical location">
                <input
                  required
                  value={newWoundLocation}
                  onChange={(e) => setNewWoundLocation(e.target.value)}
                  placeholder="e.g. Right forearm burn / Left heel ulcer"
                  className={inputClass}
                />
              </Field>
              <Field label="Category">
                <select
                  value={newWoundCategory}
                  onChange={(e) => setNewWoundCategory(e.target.value as WoundCategory)}
                  className={inputClass}
                >
                  <option value="chronic">Chronic (diabetic / pressure / venous ulcer)</option>
                  <option value="acute">Acute (cut / burn / abrasion / surgical)</option>
                </select>
              </Field>
              <Button
                type="submit"
                disabled={creatingTarget || !newWoundLocation.trim()}
                className="w-full"
              >
                {creatingTarget ? "Setting up..." : "Create & Open Camera →"}
              </Button>
            </form>
          </Panel>
        </div>
      )}

      {/* STEP 2: Camera Capture */}
      {step === 2 && (
        <Panel
          title="Step 2 — Capture Wound Photograph"
          action={
            !initialWoundId && (
              <Button variant="ghost" onClick={() => setStep(1)} className="h-8 text-xs">
                Change wound
              </Button>
            )
          }
        >
          <CameraCapture
            photo={photo}
            onCapture={(c) => setPhoto(c)}
            onClear={() => setPhoto(null)}
            onContinue={() => setStep(3)}
          />
        </Panel>
      )}

      {/* STEP 3: Symptom Checklist */}
      {step === 3 && photo && (
        <Panel title="Step 3 — Quick Symptom Check">
          <div className="space-y-6">
            <p className="text-sm text-muted">
              Tap any symptoms present today. These combine with periwound redness (Δa*) to score
              infection risk.
            </p>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {SYMPTOM_CARDS.map((s) => {
                const checked = symptoms[s.key];
                return (
                  <button
                    key={s.key}
                    type="button"
                    onClick={() => setSymptoms({ ...symptoms, [s.key]: !checked })}
                    className={`flex items-start gap-3 rounded-xl border p-3.5 text-left transition-colors ${
                      checked
                        ? "border-accent bg-accent-soft/80 text-ink"
                        : "border-line bg-surface hover:bg-sunken text-ink"
                    }`}
                  >
                    <span
                      className={`mt-0.5 grid size-5 shrink-0 place-items-center rounded-md border text-xs font-bold ${
                        checked
                          ? "border-accent bg-accent text-white"
                          : "border-line bg-sunken text-transparent"
                      }`}
                    >
                      ✓
                    </span>
                    <div>
                      <div className="text-sm font-semibold">{s.label}</div>
                      <div className="text-xs text-muted">{s.sub}</div>
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="max-w-xs">
              <Field
                label="Capture timestamp (optional)"
                hint="Leave blank for right now; set a past date to test multi-week healing curves."
              >
                <input
                  type="datetime-local"
                  value={capturedAt}
                  onChange={(e) => setCapturedAt(e.target.value)}
                  className={inputClass}
                />
              </Field>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
              <Button type="button" variant="secondary" onClick={() => setStep(2)}>
                ← Back to photo
              </Button>
              <Button type="button" onClick={() => void runAnalysis()} className="min-w-48">
                Analyze Wound Now →
              </Button>
            </div>
          </div>
        </Panel>
      )}

      {/* STEP 4: Live Analyzing Pipeline -> Complete Result */}
      {step === 4 && photo && (
        <div className="space-y-6">
          {analyzing && <AnalyzingPipeline previewUrl={photo.previewUrl} />}

          {!analyzing && result && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-ok/30 bg-ok-soft px-5 py-4">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wide text-ok">
                    Assessment Complete · Saved to Patient Record
                  </div>
                  <div className="text-sm font-medium text-ink">
                    Captured {fmtDateTime(result.captured_at)} · Area:{" "}
                    <strong className="tabular-nums">
                      {fmtArea(result.area_cm2, result.area_px)}
                    </strong>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="secondary"
                    onClick={() => {
                      setPhoto(null);
                      setResult(null);
                      setSymptoms(DEFAULT_SYMPTOMS);
                      setStep(2);
                    }}
                  >
                    Capture Another Photo
                  </Button>
                  <ButtonLink to={`/wounds/${result.wound_id}`}>
                    View Healing Timeline & PDF →
                  </ButtonLink>
                </div>
              </div>

              <Panel
                title="AI Segmentation & Biometric Measurements"
                action={<RiskBadge level={result.infection_risk} />}
              >
                {result.quality_flags.length > 0 && (
                  <div className="mb-4 rounded-xl border border-warn/30 bg-warn-soft px-4 py-2.5 text-xs text-warn">
                    <strong className="font-semibold">Acquisition notes: </strong>
                    {result.quality_flags.join(" · ")}
                  </div>
                )}

                <div className="grid gap-4 sm:grid-cols-2">
                  <figure className="space-y-1.5">
                    <img
                      src={result.image_url}
                      alt="Original captured wound"
                      className="aspect-4/3 w-full rounded-xl border border-line object-cover"
                    />
                    <figcaption className="text-xs text-muted">Original photograph</figcaption>
                  </figure>
                  {result.overlay_url && (
                    <figure className="space-y-1.5">
                      <img
                        src={result.overlay_url}
                        alt="Segmented wound outline"
                        className="aspect-4/3 w-full rounded-xl border border-line object-cover"
                      />
                      <figcaption className="text-xs text-muted">
                        Detected wound boundary ({result.segmentation_source})
                      </figcaption>
                    </figure>
                  )}
                </div>

                <dl className="mt-6 grid grid-cols-2 gap-4 border-t border-line pt-4 text-sm sm:grid-cols-4">
                  <div>
                    <dt className="text-xs text-muted">Calibrated area</dt>
                    <dd className="font-semibold tabular-nums">
                      {fmtArea(result.area_cm2, result.area_px)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Wound type (M1)</dt>
                    <dd className="font-semibold">
                      {result.wound_type
                        ? `${result.wound_type.label} (${fmtPct(result.wound_type.confidence)})`
                        : "Model not trained yet"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Severity (M2/M3)</dt>
                    <dd className="font-semibold">
                      {result.severity
                        ? `${result.severity.label} (${fmtPct(result.severity.confidence)})`
                        : "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Periwound redness Δa*</dt>
                    <dd className="font-semibold tabular-nums">
                      {result.redness_delta !== null ? result.redness_delta : "—"}
                    </dd>
                  </div>
                </dl>
              </Panel>

              <Panel title="Tissue Composition (Red-Yellow-Black Model)">
                <TissueBar tissue={result.tissue} />
              </Panel>

              <div className="grid gap-6 sm:grid-cols-2">
                <Panel title="Infection-Risk Factors">
                  {result.infection_reasons.length === 0 ? (
                    <p className="text-sm text-muted">
                      No elevated periwound redness or warning symptoms reported.
                    </p>
                  ) : (
                    <ul className="list-inside list-disc space-y-1 text-sm">
                      {result.infection_reasons.map((r) => (
                        <li key={r}>{humanize(r)}</li>
                      ))}
                    </ul>
                  )}
                </Panel>

                <Panel title="Care Guidance" action={<Badge tone="neutral">Educational</Badge>}>
                  <ul className="list-inside list-disc space-y-1.5 text-sm text-ink">
                    {result.care_tips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </Panel>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
