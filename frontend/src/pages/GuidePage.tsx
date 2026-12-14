import { api } from "../api/client";
import { PageHeader } from "../components/Layout";
import { Panel } from "../components/ui";

export function GuidePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Standardized Acquisition Protocol"
        title="How to Photograph a Wound for Accurate cm² Tracking"
      />

      <div className="grid gap-6 md:grid-cols-[1fr_280px]">
        <Panel title="Capture Checklist">
          <ol className="list-inside list-decimal space-y-3 text-sm leading-relaxed">
            <li>
              <strong>Print the 2 cm calibration marker:</strong> Download the ArUco marker on the
              right and confirm with a ruler that the black square measures{" "}
              <code className="rounded bg-sunken px-1.5 py-0.5">2.0 cm × 2.0 cm</code>.
            </li>
            <li>
              <strong>Place the marker in the same plane as the wound:</strong> Set it 1–2 cm beside
              the wound on healthy skin (do not touch the wound bed).
            </li>
            <li>
              <strong>Use diffuse lighting without flash:</strong> Indirect daylight or an overhead
              room lamp works best. Flash creates specular glare that skews tissue color percentages.
            </li>
            <li>
              <strong>Hold the phone parallel (20–30 cm away):</strong> Tilting the camera foreshortens
              the wound area. Tap the screen to focus before capturing.
            </li>
          </ol>
        </Panel>

        <Panel title="2 cm ArUco Marker (ID 0)">
          <div className="flex flex-col items-center gap-3 text-center">
            <img
              src={api.markerUrl}
              alt="ArUco 4x4 ID 0 calibration marker"
              className="size-40 rounded-lg border border-line bg-white p-2"
            />
            <p className="text-xs text-muted">
              Print at 100% scale so the inner black square is 2.0 cm wide.
            </p>
            <a
              href={api.markerUrl}
              download="woundtrack_marker_2cm.png"
              className="inline-flex h-9 items-center justify-center rounded-lg bg-accent px-3 text-xs font-medium text-white hover:bg-accent-strong"
            >
              Download marker PNG
            </a>
          </div>
        </Panel>
      </div>
    </div>
  );
}
