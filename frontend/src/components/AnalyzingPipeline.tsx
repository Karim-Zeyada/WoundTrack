import { useEffect, useState } from "react";

const PIPELINE_STEPS = [
  {
    title: "Checking focus & illumination quality",
    detail: "Computing Laplacian sharpness variance and exposure histogram",
  },
  {
    title: "Detecting 2.0 cm ArUco scale calibration marker",
    detail: "Measuring marker perimeter to calibrate pixels-per-centimeter (px/cm)",
  },
  {
    title: "Segmenting wound boundary & calculating real area (cm²)",
    detail: "Running wound segmentation mask and excluding calibration marker",
  },
  {
    title: "Classifying wound type, tissue composition & infection risk",
    detail: "Evaluating M1/M2/M3 classifiers, Red-Yellow-Black HSV tissue %, and Lab Δa* erythema",
  },
];

export function AnalyzingPipeline({ previewUrl }: { previewUrl: string }) {
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setActiveStep((prev) => (prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev));
    }, 650);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <div
      role="status"
      aria-live="polite"
      className="grid gap-6 rounded-2xl border border-line bg-surface p-6 md:grid-cols-[280px_1fr]"
    >
      <div className="relative overflow-hidden rounded-xl border border-line bg-ink">
        <img
          src={previewUrl}
          alt="Wound photo being analyzed"
          className="aspect-4/3 w-full object-cover opacity-85"
        />
        <div className="absolute inset-0 bg-gradient-to-b from-accent/10 via-accent/25 to-accent/10 animate-pulse" />
        <div className="absolute inset-x-3 bottom-3 rounded-lg bg-black/75 px-3 py-1.5 text-center text-xs font-medium text-white backdrop-blur">
          Analyzing biomedical image...
        </div>
      </div>

      <div className="flex flex-col justify-center space-y-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-accent">
            AI Acquisition & Processing Pipeline
          </div>
          <h3 className="mt-0.5 text-lg font-semibold text-ink">
            Processing Wound Assessment...
          </h3>
        </div>

        <ol className="space-y-3">
          {PIPELINE_STEPS.map((step, index) => {
            const done = index < activeStep;
            const current = index === activeStep;
            return (
              <li
                key={step.title}
                className={`flex items-start gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition-colors ${
                  current
                    ? "border-accent bg-accent-soft/60 text-ink"
                    : done
                      ? "border-line bg-surface text-ink"
                      : "border-line/60 bg-sunken/50 text-muted"
                }`}
              >
                <span
                  className={`mt-0.5 grid size-5 shrink-0 place-items-center rounded-full text-xs font-bold ${
                    done
                      ? "bg-ok text-white"
                      : current
                        ? "bg-accent text-white animate-pulse"
                        : "bg-line text-muted"
                  }`}
                  aria-hidden
                >
                  {done ? "✓" : index + 1}
                </span>
                <div className="min-w-0">
                  <div className="font-medium leading-snug">{step.title}</div>
                  <div className="text-xs text-muted">{step.detail}</div>
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
