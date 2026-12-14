import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { api } from "../api/client";
import type { WoundCategory } from "../api/types";
import { useAsync } from "../api/useAsync";
import { PageHeader } from "../components/Layout";
import {
  Badge,
  Button,
  EmptyState,
  ErrorNote,
  Field,
  Panel,
  Skeleton,
  inputClass,
} from "../components/ui";
import { fmtDate } from "../lib/format";

export function PatientDetailPage() {
  const { patientId } = useParams();
  const id = Number(patientId);
  const patient = useAsync(() => api.getPatient(id), [id]);
  const wounds = useAsync(() => api.listWounds(id), [id]);

  const [location, setLocation] = useState("");
  const [category, setCategory] = useState<WoundCategory>("chronic");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function onCreateWound(e: FormEvent) {
    e.preventDefault();
    if (!location.trim()) return;
    setSaving(true);
    setFormError(null);
    try {
      await api.createWound(id, { location: location.trim(), category });
      setLocation("");
      wounds.reload();
      patient.reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={
          <Link to="/" className="hover:text-ink">
            ← All patients
          </Link>
        }
        title={patient.data ? patient.data.name : "Patient"}
      />

      {patient.error && <ErrorNote message={patient.error} onRetry={patient.reload} />}

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="space-y-4">
          {wounds.loading && <Skeleton className="h-24" />}
          {!wounds.loading && wounds.data && wounds.data.length === 0 && (
            <EmptyState
              title="No wounds recorded for this patient"
              body="Register a wound location on the right to begin uploading photos and tracking healing."
            />
          )}
          {!wounds.loading && wounds.data && wounds.data.length > 0 && (
            <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
              {wounds.data.map((w) => (
                <Link
                  key={w.id}
                  to={`/wounds/${w.id}`}
                  className="flex items-center justify-between gap-4 px-6 py-4 transition-colors hover:bg-sunken focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent"
                >
                  <div className="min-w-0">
                    <div className="font-semibold text-ink">{w.location}</div>
                    <div className="mt-0.5 text-xs text-muted">
                      Registered {fmtDate(w.created_at)}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone={w.category === "chronic" ? "warn" : "neutral"}>
                      {w.category}
                    </Badge>
                    <Badge tone="accent">
                      {w.assessment_count} {w.assessment_count === 1 ? "photo" : "photos"}
                    </Badge>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <Panel title="Register Wound">
          <form onSubmit={onCreateWound} className="space-y-4">
            <Field label="Anatomical location">
              <input
                required
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g. Left plantar heel"
                className={inputClass}
              />
            </Field>
            <Field
              label="Category"
              hint="Chronic wounds trigger the 4-week <40% stalled-healing alert."
            >
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as WoundCategory)}
                className={inputClass}
              >
                <option value="chronic">Chronic (diabetic / pressure / venous ulcer)</option>
                <option value="acute">Acute (cut / burn / abrasion / surgical)</option>
              </select>
            </Field>
            {formError && <ErrorNote message={formError} />}
            <Button type="submit" disabled={saving || !location.trim()} className="w-full">
              {saving ? "Adding..." : "Add wound"}
            </Button>
          </form>
        </Panel>
      </div>
    </div>
  );
}
