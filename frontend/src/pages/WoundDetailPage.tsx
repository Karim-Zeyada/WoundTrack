import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { api } from "../api/client";
import type { Assessment, Symptoms } from "../api/types";
import { useAsync } from "../api/useAsync";
import { HealingChart } from "../components/HealingChart";
import { RiskBadge, TissueBar, TrendBadge } from "../components/indicators";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  Button,
  ButtonLink,
  EmptyState,
  ErrorNote,
  Field,
  Panel,
  Skeleton,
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

const SYMPTOM_LABELS: { key: keyof Symptoms; label: string }[] = [
  { key: "increasing_pain", label: "Increasing pain" },
  { key: "warmth", label: "Warmth around wound" },
  { key: "swelling", label: "Swelling / induration" },
  { key: "pus", label: "Pus or cloudy drainage" },
  { key: "bad_odor", label: "Unpleasant odor" },
  { key: "fever", label: "Fever / chills" },
];

export function WoundDetailPage() {
  const { woundId } = useParams();
  const id = Number(woundId);
  const { data: wound, error, loading, reload } = useAsync(() => api.getWound(id), [id]);

  const [file, setFile] = useState<File | null>(null);
  const [capturedAt, setCapturedAt] = useState("");
  const [symptoms, setSymptoms] = useState<Symptoms>(DEFAULT_SYMPTOMS);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  async function onUpload(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setUploadError(null);
    try {
      const created = await api.createAssessment(
        id,
        file,
        symptoms,
        capturedAt ? new Date(capturedAt).toISOString() : undefined,
      );
      setFile(null);
      setCapturedAt("");
      setSymptoms(DEFAULT_SYMPTOMS);
      setSelectedId(created.id);
      reload();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : String(err));
    } finally {
      setUploading(false);
    }
  }

  const assessments = wound?.assessments ?? [];
  const active: Assessment | undefined =
    assessments.find((a) => a.id === selectedId) ?? assessments[assessments.length - 1];

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={
          wound ? (
            <Link to={`/patients/${wound.patient_id}`} className="hover:text-ink">
              ← {wound.patient_name}
            </Link>
          ) : (
            "Wound"
          )
        }
        title={wound ? `${wound.location} (${wound.category})` : "Loading wound..."}
        actions={
          wound && (
            <>
              <ButtonLink to={`/wounds/${wound.id}/scan`}>
                Open Camera & Capture Photo
              </ButtonLink>
              <a
                href={api.reportUrl(wound.id)}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-10 items-center justify-center rounded-lg border border-line bg-surface px-4 text-sm font-medium text-ink transition-colors hover:bg-sunken"
              >
                Export PDF report
              </a>
            </>
          )
        }
      />

      {error && <ErrorNote message={error} onRetry={reload} />}
      {loading && <Skeleton className="h-64" />}

      {wound && (
        <>
          <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
            <Panel
              title="Healing trajectory"
              action={<TrendBadge status={wound.trend.status} />}
            >
              <p className="mb-4 text-sm text-muted">{wound.trend.message}</p>
              <HealingChart trend={wound.trend} />
              {wound.trend.points.length >= 2 && (
                <dl className="mt-4 grid grid-cols-2 gap-4 border-t border-line pt-4 text-sm sm:grid-cols-4">
                  <div>
                    <dt className="text-xs text-muted">Baseline</dt>
                    <dd className="font-semibold tabular-nums">
                      {wound.trend.baseline_area} {wound.trend.unit}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Latest</dt>
                    <dd className="font-semibold tabular-nums">
                      {wound.trend.latest_area} {wound.trend.unit}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Area reduction</dt>
                    <dd className="font-semibold tabular-nums">
                      {wound.trend.reduction_pct !== null ? `${wound.trend.reduction_pct}%` : "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Elapsed</dt>
                    <dd className="font-semibold tabular-nums">
                      {wound.trend.days_elapsed !== null ? `${wound.trend.days_elapsed} days` : "—"}
                    </dd>
                  </div>
                </dl>
              )}
            </Panel>

            <Panel title="New Photo Assessment">
              <form onSubmit={onUpload} className="space-y-4">
                <Field
                  label="Wound photograph"
                  hint="Include the 2 cm ArUco marker beside the wound for calibrated cm²."
                >
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    required
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                    className="block w-full text-xs text-muted file:mr-3 file:rounded-lg file:border-0 file:bg-accent-soft file:px-3 file:py-2 file:text-xs file:font-medium file:text-accent-strong"
                  />
                </Field>
                <Field label="Capture date (optional, for back-dated series)">
                  <input
                    type="datetime-local"
                    value={capturedAt}
                    onChange={(e) => setCapturedAt(e.target.value)}
                    className={inputClass}
                  />
                </Field>
                <fieldset className="space-y-2">
                  <legend className="text-sm font-medium text-ink">Patient symptoms</legend>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {SYMPTOM_LABELS.map((s) => (
                      <label key={s.key} className="flex items-center gap-2 text-ink">
                        <input
                          type="checkbox"
                          checked={symptoms[s.key]}
                          onChange={(e) =>
                            setSymptoms({ ...symptoms, [s.key]: e.target.checked })
                          }
                          className="rounded border-line text-accent focus:ring-accent"
                        />
                        {s.label}
                      </label>
                    ))}
                  </div>
                </fieldset>
                {uploadError && <ErrorNote message={uploadError} />}
                <Button type="submit" disabled={uploading || !file} className="w-full">
                  {uploading ? "Analyzing photo..." : "Analyze & save"}
                </Button>
              </form>
            </Panel>
          </div>

          {assessments.length === 0 ? (
            <EmptyState
              title="No photos uploaded yet"
              body="Upload the first wound photo above to run segmentation, tissue analysis, and infection-risk scoring."
            />
          ) : (
            active && (
              <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
                <Panel title={`History (${assessments.length})`} className="h-fit">
                  <div className="space-y-1.5">
                    {[...assessments].reverse().map((a) => (
                      <button
                        key={a.id}
                        onClick={() => setSelectedId(a.id)}
                        className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs transition-colors ${
                          a.id === active.id
                            ? "bg-accent-soft font-semibold text-accent-strong"
                            : "hover:bg-sunken text-ink"
                        }`}
                      >
                        <span>{fmtDateTime(a.captured_at)}</span>
                        <span className="tabular-nums">{fmtArea(a.area_cm2, a.area_px)}</span>
                      </button>
                    ))}
                  </div>
                </Panel>

                <div className="space-y-6">
                  <Panel
                    title={`Assessment — ${fmtDateTime(active.captured_at)}`}
                    action={<RiskBadge level={active.infection_risk} />}
                  >
                    {active.quality_flags.length > 0 && (
                      <div className="mb-4 rounded-xl border border-warn/30 bg-warn-soft px-4 py-2.5 text-xs text-warn">
                        <strong className="font-semibold">Photo notes: </strong>
                        {active.quality_flags.join(" · ")}
                      </div>
                    )}

                    <div className="grid gap-4 sm:grid-cols-2">
                      <figure className="space-y-1.5">
                        <img
                          src={active.image_url}
                          alt="Original wound"
                          className="aspect-4/3 w-full rounded-xl border border-line object-cover"
                        />
                        <figcaption className="text-xs text-muted">Original capture</figcaption>
                      </figure>
                      {active.overlay_url && (
                        <figure className="space-y-1.5">
                          <img
                            src={active.overlay_url}
                            alt="Segmented wound outline"
                            className="aspect-4/3 w-full rounded-xl border border-line object-cover"
                          />
                          <figcaption className="text-xs text-muted">
                            Segmented boundary ({active.segmentation_source})
                          </figcaption>
                        </figure>
                      )}
                    </div>

                    <dl className="mt-6 grid grid-cols-2 gap-4 border-t border-line pt-4 text-sm sm:grid-cols-4">
                      <div>
                        <dt className="text-xs text-muted">Wound area</dt>
                        <dd className="font-semibold tabular-nums">
                          {fmtArea(active.area_cm2, active.area_px)}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted">Wound type (M1)</dt>
                        <dd className="font-semibold">
                          {active.wound_type
                            ? `${active.wound_type.label} (${fmtPct(active.wound_type.confidence)})`
                            : "Model not trained"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted">Severity (M2/M3)</dt>
                        <dd className="font-semibold">
                          {active.severity
                            ? `${active.severity.label} (${fmtPct(active.severity.confidence)})`
                            : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted">Periwound redness Δa*</dt>
                        <dd className="font-semibold tabular-nums">
                          {active.redness_delta !== null ? active.redness_delta : "—"}
                        </dd>
                      </div>
                    </dl>
                  </Panel>

                  <Panel title="Tissue Composition (Red-Yellow-Black Model)">
                    <TissueBar tissue={active.tissue} />
                  </Panel>

                  <div className="grid gap-6 sm:grid-cols-2">
                    <Panel title="Infection-Risk Factors">
                      {active.infection_reasons.length === 0 ? (
                        <p className="text-sm text-muted">
                          No redness elevation or warning symptoms reported.
                        </p>
                      ) : (
                        <ul className="list-inside list-disc space-y-1 text-sm">
                          {active.infection_reasons.map((r) => (
                            <li key={r}>{humanize(r)}</li>
                          ))}
                        </ul>
                      )}
                    </Panel>

                    <Panel
                      title="Care Guidance"
                      action={<Badge tone="neutral">Educational</Badge>}
                    >
                      <ul className="list-inside list-disc space-y-1.5 text-sm text-ink">
                        {active.care_tips.map((tip) => (
                          <li key={tip}>{tip}</li>
                        ))}
                      </ul>
                    </Panel>
                  </div>
                </div>
              </div>
            )
          )}
        </>
      )}
    </div>
  );
}
