"use client";

import { useState, useCallback } from "react";
import { uploadImage } from "@/lib/api";

type Props = { onSuccess: (jobId: string) => void };

export function UploadZone({ onSuccess }: Props) {
  const [drag, setDrag] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prompt, setPrompt] = useState("");

  const handleFile = useCallback(
    async (file: File | null) => {
      if (!file || !file.type.startsWith("image/")) {
        setError("Please choose an image file (JPEG, PNG, etc.).");
        return;
      }
      setError(null);
      setLoading(true);
      try {
        const { job_id } = await uploadImage(file, prompt || undefined);
        onSuccess(job_id);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Upload failed");
      } finally {
        setLoading(false);
      }
    },
    [onSuccess, prompt]
  );

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDrag(false);
    const file = e.dataTransfer.files[0];
    handleFile(file || null);
  };

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    handleFile(file || null);
  };

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-8">
      <h2 className="font-display text-lg font-medium text-slate-200">
        Upload your image
      </h2>
      <p className="mt-1 text-sm text-slate-500">
        House, office, or landscape — we’ll detect zones and recommend lighting.
      </p>

      <div className="mt-4">
        <label htmlFor="lighting-prompt" className="block text-sm font-medium text-slate-400">
          Lighting style or instructions <span className="text-slate-600">(optional)</span>
        </label>
        <input
          id="lighting-prompt"
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="e.g. warm evening glow, minimal path lights only, dramatic uplighting"
          disabled={loading}
          className="mt-1.5 w-full rounded-lg border border-slate-600 bg-slate-800 px-4 py-2.5 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500/50 focus:outline-none focus:ring-1 focus:ring-amber-500/50 disabled:opacity-60"
        />
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        className={`mt-6 flex min-h-[220px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed transition-colors ${
          drag ? "border-amber-500 bg-amber-500/10" : "border-slate-600 bg-slate-800/50 hover:border-slate-500"
        }`}
      >
        <input
          type="file"
          accept="image/*"
          onChange={onInputChange}
          disabled={loading}
          className="absolute h-0 w-0 opacity-0"
          id="file-upload"
        />
        <label htmlFor="file-upload" className="flex cursor-pointer flex-col items-center gap-2">
          {loading ? (
            <>
              <div className="h-10 w-10 animate-spin rounded-full border-2 border-amber-500 border-t-transparent" />
              <span className="text-sm text-slate-400">Processing…</span>
            </>
          ) : (
            <>
              <svg
                className="h-12 w-12 text-slate-500"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
                />
              </svg>
              <span className="text-sm font-medium text-slate-300">
                Drop an image here or click to browse
              </span>
              <span className="text-xs text-slate-500">JPEG, PNG</span>
            </>
          )}
        </label>
      </div>

      {error && (
        <p className="mt-4 text-sm text-red-400" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
