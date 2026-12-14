import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { PrecheckOut } from "../api/types";
import { Badge, Button } from "./ui";

export interface CapturedPhoto {
  file: File;
  previewUrl: string;
  precheck: PrecheckOut | null;
}

export function CameraCapture({
  photo,
  onCapture,
  onClear,
  onContinue,
}: {
  photo: CapturedPhoto | null;
  onCapture: (captured: CapturedPhoto) => void;
  onClear: () => void;
  onContinue: () => void;
}) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const nativeCameraInputRef = useRef<HTMLInputElement | null>(null);
  const galleryInputRef = useRef<HTMLInputElement | null>(null);

  const [cameraActive, setCameraActive] = useState(false);
  const [facingMode, setFacingMode] = useState<"environment" | "user">("environment");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [checkingQuality, setCheckingQuality] = useState(false);

  const stopCamera = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  }, []);

  const startCamera = useCallback(
    async (mode: "environment" | "user" = facingMode) => {
      stopCamera();
      setCameraError(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError(
          "Live browser camera requires HTTPS or localhost. Use 'Open Phone Camera App' below.",
        );
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: mode },
            width: { ideal: 1280 },
            height: { ideal: 960 },
          },
          audio: false,
        });
        streamRef.current = stream;
        setCameraActive(true);
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
      } catch (err) {
        setCameraError(
          err instanceof Error
            ? `Camera permission or stream unavailable (${err.message}). Use 'Open Phone Camera App' below.`
            : "Could not access live camera stream.",
        );
      }
    },
    [facingMode, stopCamera],
  );

  useEffect(() => {
    return () => stopCamera();
  }, [stopCamera]);

  useEffect(() => {
    if (cameraActive && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(() => {});
    }
  }, [cameraActive]);

  async function processFile(file: File) {
    stopCamera();
    const previewUrl = URL.createObjectURL(file);
    setCheckingQuality(true);
    let precheck: PrecheckOut | null = null;
    try {
      precheck = await api.precheckPhoto(file);
    } catch {
      precheck = null;
    } finally {
      setCheckingQuality(false);
    }
    onCapture({ file, previewUrl, precheck });
  }

  async function snapFromVideo() {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, "image/jpeg", 0.92),
    );
    if (!blob) return;
    const file = new File([blob], `wound_${Date.now()}.jpg`, { type: "image/jpeg" });
    await processFile(file);
  }

  async function flipCamera() {
    const next = facingMode === "environment" ? "user" : "environment";
    setFacingMode(next);
    if (cameraActive) {
      await startCamera(next);
    }
  }

  // Hidden file inputs for native phone camera and photo gallery
  const fileInputs = (
    <>
      <input
        ref={nativeCameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void processFile(f);
          e.target.value = "";
        }}
      />
      <input
        ref={galleryInputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void processFile(f);
          e.target.value = "";
        }}
      />
    </>
  );

  // 1) Photo Preview + Instant Quality & Marker Check
  if (photo) {
    const pc = photo.precheck;
    return (
      <div className="space-y-4">
        {fileInputs}
        <div className="relative overflow-hidden rounded-2xl border border-line bg-ink">
          <img
            src={photo.previewUrl}
            alt="Captured wound preview"
            className="aspect-4/3 w-full object-contain"
          />
          <div className="absolute top-3 left-3 flex flex-wrap gap-2">
            {checkingQuality && <Badge tone="neutral">Checking photo quality...</Badge>}
            {pc && (
              <>
                <Badge tone={pc.ok ? "ok" : "warn"}>
                  {pc.ok ? "Focus & lighting OK" : "Quality warning"}
                </Badge>
                <Badge tone={pc.marker_detected ? "ok" : "warn"}>
                  {pc.marker_detected
                    ? `2 cm marker detected (${pc.px_per_cm} px/cm)`
                    : "No 2 cm marker (pixel area only)"}
                </Badge>
              </>
            )}
          </div>
        </div>

        {pc && pc.quality_flags.length > 0 && (
          <div className="rounded-xl border border-warn/30 bg-warn-soft px-4 py-3 text-xs text-warn">
            <strong className="font-semibold">Tip before analyzing: </strong>
            {pc.quality_flags.join(" · ")}. You can retake the photo or continue anyway.
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button
            type="button"
            variant="secondary"
            onClick={() => {
              onClear();
              void startCamera();
            }}
          >
            Retake photo
          </Button>
          <Button type="button" onClick={onContinue} className="min-w-44">
            Continue to symptoms →
          </Button>
        </div>
      </div>
    );
  }

  // 2) Live Viewfinder or Launch Screen
  return (
    <div className="space-y-4">
      {fileInputs}

      {cameraActive ? (
        <div className="relative overflow-hidden rounded-2xl border border-line bg-ink">
          <video
            ref={videoRef}
            playsInline
            muted
            autoPlay
            className="aspect-4/3 w-full object-cover"
          />

          {/* Standardized Acquisition Framing Guide Overlay */}
          <div className="pointer-events-none absolute inset-0 flex flex-col justify-between p-4">
            <div className="flex items-center justify-between">
              <span className="rounded-full bg-black/60 px-3 py-1 text-xs font-medium text-white backdrop-blur">
                Hold parallel · 20–30 cm away · No flash
              </span>
              <span className="rounded-full bg-black/60 px-2.5 py-1 text-xs text-white/80 backdrop-blur">
                {facingMode === "environment" ? "Rear camera" : "Front camera"}
              </span>
            </div>

            <div className="relative mx-auto flex h-48 w-64 items-center justify-center">
              {/* Wound target circle */}
              <div className=" flex size-40 items-center justify-center rounded-full border-2 border-dashed border-white/80 bg-white/5">
                <span className="rounded bg-black/50 px-2 py-0.5 text-[11px] font-medium text-white">
                  Center wound here
                </span>
              </div>
              {/* 2 cm ArUco marker box beside wound */}
              <div className="absolute -right-4 bottom-3 flex size-14 flex-col items-center justify-center rounded-md border-2 border-accent bg-black/55 text-center text-[10px] font-semibold leading-tight text-white">
                <span>2 cm</span>
                <span>Marker</span>
              </div>
            </div>

            <div className="text-center text-xs text-white/85">
              Place the printed 2 cm ArUco marker on healthy skin beside the wound
            </div>
          </div>

          {/* Camera controls bar */}
          <div className="flex items-center justify-between bg-black/80 px-5 py-3.5 text-white">
            <button
              type="button"
              onClick={stopCamera}
              className="rounded-lg px-3 py-1.5 text-xs font-medium text-white/80 hover:bg-white/10 hover:text-white"
            >
              Close
            </button>

            <button
              type="button"
              onClick={() => void snapFromVideo()}
              aria-label="Capture wound photo"
              className="grid size-14 place-items-center rounded-full border-4 border-white bg-accent transition-transform active:scale-95"
            >
              <span className="size-10 rounded-full bg-white" />
            </button>

            <button
              type="button"
              onClick={() => void flipCamera()}
              className="rounded-lg px-3 py-1.5 text-xs font-medium text-white/80 hover:bg-white/10 hover:text-white"
            >
              Flip camera
            </button>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-line bg-sunken/70 p-6">
          <div className="mx-auto max-w-md space-y-5 text-center">
            <div className="mx-auto grid size-12 place-items-center rounded-2xl bg-accent-soft text-accent-strong">
              <svg viewBox="0 0 24 24" className="size-6" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M6.827 6.175A2.31 2.31 0 0 1 5.186 7.23c-.38.054-.757.112-1.134.175C2.999 7.58 2.25 8.507 2.25 9.574V18a2.25 2.25 0 0 0 2.25 2.25h15A2.25 2.25 0 0 0 21.75 18V9.574c0-1.067-.75-1.994-1.802-2.169a47.865 47.865 0 0 0-1.134-.175 2.31 2.31 0 0 1-1.64-1.055l-.822-1.316a2.192 2.192 0 0 0-1.736-1.039 48.774 48.774 0 0 0-5.232 0 2.192 2.192 0 0 0-1.736 1.039l-.821 1.316Z"
                />
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M16.5 12.75a4.5 4.5 0 1 1-9 0 4.5 4.5 0 0 1 9 0Z"
                />
              </svg>
            </div>

            <div className="space-y-1">
              <h3 className="text-base font-semibold text-ink">Capture Wound Photograph</h3>
              <p className="text-xs leading-relaxed text-muted">
                Use the live camera viewfinder with on-screen framing guides, or open your
                phone&apos;s native camera app. Place the 2 cm ArUco marker beside the wound for
                calibrated cm² measurement.
              </p>
            </div>

            {cameraError && (
              <div className="rounded-xl border border-warn/30 bg-warn-soft px-3.5 py-2.5 text-left text-xs text-warn">
                {cameraError}
              </div>
            )}

            <div className="grid gap-2.5 sm:grid-cols-3">
              <Button type="button" onClick={() => void startCamera()} className="w-full">
                Live Camera Guide
              </Button>
              <Button
                type="button"
                variant="secondary"
                onClick={() => nativeCameraInputRef.current?.click()}
                className="w-full"
              >
                Phone Camera App
              </Button>
              <Button
                type="button"
                variant="secondary"
                onClick={() => galleryInputRef.current?.click()}
                className="w-full"
              >
                Upload Photo
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
