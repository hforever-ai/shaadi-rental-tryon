import React, { useEffect, useRef, useState } from 'react';
import { Camera, RefreshCw, ShieldCheck, Timer, Upload, X } from 'lucide-react';
import { compressImageDataUrl, readAndCompressFile } from '../utils/imageTools';

interface CameraModalProps {
  open: boolean;
  mode: 'customer' | 'garment';
  onClose: () => void;
  onCapture: (dataUrl: string) => void;
}

export const CameraModal: React.FC<CameraModalProps> = ({ open, mode, onClose, onCapture }) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [facingMode, setFacingMode] = useState<'user' | 'environment'>(
    mode === 'garment' ? 'environment' : 'user',
  );
  const [countdown, setCountdown] = useState<number | null>(null);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [streamReady, setStreamReady] = useState(false);
  const [dpdpConsent, setDpdpConsent] = useState(false);

  const requiresConsent = mode === 'customer';
  const consentSatisfied = !requiresConsent || dpdpConsent;

  useEffect(() => {
    if (!open) return;
    setFacingMode(mode === 'garment' ? 'environment' : 'user');
    setDpdpConsent(false);
  }, [open, mode]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;

    async function startCamera() {
      setCameraError(null);
      setStreamReady(false);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((tr) => tr.stop());
        streamRef.current = null;
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError('Live camera is unavailable in this browser. Upload a clear photo below.');
        return;
      }

      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode,
            width: { ideal: 1080 },
            height: { ideal: 1440 },
          },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((tr) => tr.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play().catch(() => undefined);
          setStreamReady(true);
        }
      } catch {
        setCameraError(
          'Camera access was blocked or no camera was detected. You can upload a photo from your device instead.',
        );
      }
    }

    startCamera();

    return () => {
      cancelled = true;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((tr) => tr.stop());
        streamRef.current = null;
      }
    };
  }, [open, facingMode]);

  useEffect(() => {
    if (countdown === null) return;
    if (countdown === 0) {
      setCountdown(null);
      void captureFrame();
      return;
    }
    const timer = window.setTimeout(() => setCountdown((c) => (c !== null ? c - 1 : null)), 1000);
    return () => window.clearTimeout(timer);
  }, [countdown]);

  const captureFrame = async () => {
    if (!consentSatisfied) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !video.videoWidth || !video.videoHeight) return;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    if (facingMode === 'user') {
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const rawDataUrl = canvas.toDataURL('image/jpeg', 0.9);
    const compressed = await compressImageDataUrl(rawDataUrl, { maxDimension: 1280, quality: 0.85 });
    onCapture(compressed);
    onClose();
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!consentSatisfied) return;
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const compressed = await readAndCompressFile(file, { maxDimension: 1280, quality: 0.85 });
      onCapture(compressed);
      onClose();
    } catch {
      setCameraError('Could not read the selected image file.');
    }
  };

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={mode === 'customer' ? 'Full-body camera capture' : 'Counter garment camera scan'}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
    >
      <div
        className="w-full max-w-lg overflow-hidden rounded-sm border shadow-2xl"
        style={{
          backgroundColor: 'var(--bg-surface)',
          borderColor: 'var(--border)',
        }}
      >
        <div
          className="flex items-center justify-between border-b px-5 py-3.5"
          style={{ borderColor: 'var(--border)' }}
        >
          <div>
            <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              {mode === 'customer' ? 'Full-Body Mirror Capture' : 'Counter Saree / Garment Scanner'}
            </h2>
            <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
              {mode === 'customer'
                ? 'Stand straight facing the camera with head-to-toe visibility and arms slightly relaxed.'
                : 'Hold the folded saree packet or flat-lay outfit evenly under showroom light.'}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close camera modal"
            className="rounded-sm p-1.5 hover:opacity-75"
            style={{ color: 'var(--text-secondary)' }}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="relative aspect-[3/4] max-h-[54vh] w-full overflow-hidden bg-neutral-950">
          <video
            ref={videoRef}
            playsInline
            muted
            className={`h-full w-full object-cover ${facingMode === 'user' ? '-scale-x-100' : ''}`}
          />
          <canvas ref={canvasRef} className="hidden" />

          {/* Alignment Guide Overlay */}
          {streamReady && (
            <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
              {mode === 'customer' ? (
                <svg
                  viewBox="0 0 300 400"
                  className="h-[88%] w-auto opacity-65"
                  fill="none"
                  stroke="#f5e6cc"
                  strokeWidth="1.5"
                  strokeDasharray="6 5"
                  aria-hidden="true"
                >
                  <circle cx="150" cy="52" r="24" />
                  <path d="M110 95 C122 86, 178 86, 190 95 L212 185 L192 192 L178 135 L176 235 L192 378 L156 378 L150 262 L144 378 L108 378 L124 235 L122 135 L108 192 L88 185 Z" />
                </svg>
              ) : (
                <div className="h-[72%] w-[78%] border-2 border-dashed border-amber-200/75" />
              )}
            </div>
          )}

          {countdown !== null && countdown > 0 && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/35">
              <span className="font-display text-8xl font-bold text-white drop-shadow-lg">
                {countdown}
              </span>
            </div>
          )}

          {cameraError && (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center text-white">
              <Camera className="h-10 w-10 opacity-70" />
              <p className="max-w-xs text-sm text-neutral-200">{cameraError}</p>
            </div>
          )}
        </div>

        {/* DPDP Act Explicit Guest Photo Consent */}
        {requiresConsent && (
          <div
            className="border-t px-5 py-3"
            style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
          >
            <label className="flex items-start gap-2.5 text-xs leading-relaxed cursor-pointer" style={{ color: 'var(--text-primary)' }}>
              <input
                type="checkbox"
                checked={dpdpConsent}
                onChange={(e) => setDpdpConsent(e.target.checked)}
                className="mt-0.5 shrink-0"
              />
              <span>
                <strong className="inline-flex items-center gap-1" style={{ color: 'var(--accent)' }}>
                  <ShieldCheck className="h-3.5 w-3.5" />
                  DPDP Privacy Consent:
                </strong>{' '}
                I consent to temporary try-on processing of my photo. Photos are compressed on-device, kept ephemeral in browser memory, never stored in the database, and can be wiped in 1 tap.
              </span>
            </label>
          </div>
        )}

        <div
          className="flex flex-wrap items-center justify-between gap-2 border-t px-5 py-4"
          style={{ borderColor: 'var(--border)' }}
        >
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setFacingMode((prev) => (prev === 'user' ? 'environment' : 'user'))}
              className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Flip
            </button>
            <button
              type="button"
              disabled={!consentSatisfied}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium disabled:opacity-45"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              <Upload className="h-3.5 w-3.5" />
              Upload Photo
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={(e) => void handleFileUpload(e)}
              className="hidden"
            />
          </div>

          <div className="flex items-center gap-2">
            {mode === 'customer' && streamReady && (
              <button
                type="button"
                onClick={() => setCountdown(3)}
                disabled={countdown !== null || !consentSatisfied}
                className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-semibold disabled:opacity-45"
                style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
              >
                <Timer className="h-3.5 w-3.5" />
                3s Hands-Free
              </button>
            )}
            <button
              type="button"
              onClick={() => void captureFrame()}
              disabled={!streamReady || !consentSatisfied}
              className="inline-flex items-center gap-1.5 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider disabled:opacity-45"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              <Camera className="h-3.5 w-3.5" />
              Capture
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
