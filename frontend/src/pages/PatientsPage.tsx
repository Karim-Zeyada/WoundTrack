import { useState, type FormEvent } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import { useAsync } from "../api/useAsync";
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
import { fmtDate } from "../lib/format";

export function PatientsPage() {
  const { data: patients, error, loading, reload } = useAsync(() => api.listPatients(), []);
  const { data: models } = useAsync(() => api.models(), []);
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function onSeedDemo() {
    setSeeding(true);
    setFormError(null);
    try {
      await api.seedDemo();
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSeeding(false);
    }
  }

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    setFormError(null);
    try {
      await api.createPatient({
        name: name.trim(),
        age: age ? Number(age) : null,
        notes: notes.trim() || null,
      });
      setName("");
      setAge("");
      setNotes("");
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Clinical Workspace"
        title="Patients & Wound Tracking"
        actions={
          <div className="flex flex-wrap items-center gap-2.5">
            <Button variant="secondary" onClick={onSeedDemo} disabled={seeding}>
              {seeding ? "Loading Demo Cases..." : "Load Demo Clinical Cases"}
            </Button>
            <ButtonLink to="/scan">Open Camera & Scan Wound</ButtonLink>
          </div>
        }
      />

      {models && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line bg-surface px-4 py-2.5 text-xs">
          <span className="font-semibold text-ink">AI Models:</span>
          {models.map((m) => (
            <Badge key={m.name} tone={m.loaded ? "ok" : "neutral"}>
              {m.name}: {m.loaded ? `ONNX loaded${m.metric_summary ? ` (${m.metric_summary})` : ""}` : "fallback active"}
            </Badge>
          ))}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="space-y-4">
          {error && <ErrorNote message={error} onRetry={reload} />}
          {loading && (
            <div className="space-y-3">
              <Skeleton className="h-20" />
              <Skeleton className="h-20" />
            </div>
          )}
          {!loading && patients && patients.length === 0 && (
            <EmptyState
              title="No patients registered yet"
              body="Add a patient on the right to start recording wound photos and tracking healing progress."
            />
          )}
          {!loading && patients && patients.length > 0 && (
            <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
              {patients.map((p) => (
                <Link
                  key={p.id}
                  to={`/patients/${p.id}`}
                  className="flex items-center justify-between gap-4 px-6 py-4 transition-colors hover:bg-sunken focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2.5">
                      <span className="truncate font-semibold text-ink">{p.name}</span>
                      {p.age !== null && (
                        <span className="text-xs text-muted tabular-nums">{p.age} yrs</span>
                      )}
                    </div>
                    {p.notes && <p className="mt-0.5 truncate text-xs text-muted">{p.notes}</p>}
                  </div>
                  <div className="flex shrink-0 items-center gap-3 text-xs text-muted">
                    <Badge tone={p.wound_count > 0 ? "accent" : "neutral"}>
                      {p.wound_count} {p.wound_count === 1 ? "wound" : "wounds"}
                    </Badge>
                    <span className="hidden sm:inline tabular-nums">{fmtDate(p.created_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <Panel title="Add Patient">
          <form onSubmit={onCreate} className="space-y-4">
            <Field label="Full name">
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Sarah Jenkins"
                className={inputClass}
              />
            </Field>
            <Field label="Age (optional)">
              <input
                type="number"
                min={0}
                max={130}
                value={age}
                onChange={(e) => setAge(e.target.value)}
                placeholder="64"
                className={inputClass}
              />
            </Field>
            <Field label="Clinical notes (optional)">
              <input
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Type 2 diabetes, left foot neuropathy"
                className={inputClass}
              />
            </Field>
            {formError && <ErrorNote message={formError} />}
            <Button type="submit" disabled={saving || !name.trim()} className="w-full">
              {saving ? "Creating..." : "Create patient"}
            </Button>
          </form>
        </Panel>
      </div>
    </div>
  );
}
