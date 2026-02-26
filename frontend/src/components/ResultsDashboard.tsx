"use client";

import { useEffect, useState } from "react";
import { getAnalysis, getEstimate, fileUrl, type AnalysisResponse, type EstimateResponse } from "@/lib/api";
import { CostBreakdownUI } from "./CostBreakdownUI";

type Props = { jobId: string; onReset: () => void };

export function ResultsDashboard({ jobId, onReset }: Props) {
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [estimate, setEstimate] = useState<EstimateResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  // Cache-bust product images so removed files don't show from browser cache
  const [imageCacheBust] = useState(() => String(Date.now()));

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      try {
        const [a, e] = await Promise.all([getAnalysis(jobId), getEstimate(jobId)]);
        if (!cancelled) {
          setAnalysis(a);
          setEstimate(e);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load results");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    poll();
    return () => {
      cancelled = true;
    };
  }, [jobId]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-700 bg-slate-900/80 p-12">
        <div className="h-12 w-12 animate-spin rounded-full border-2 border-amber-500 border-t-transparent" />
        <p className="mt-4 text-slate-400">Loading analysis and estimate…</p>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="rounded-2xl border border-red-900/50 bg-slate-900/80 p-8">
        <p className="text-red-400">{error || "No analysis data"}</p>
        <button
          type="button"
          onClick={onReset}
          className="mt-4 rounded-lg bg-slate-700 px-4 py-2 text-sm text-slate-200 hover:bg-slate-600"
        >
          Try another image
        </button>
      </div>
    );
  }

  const originalUrl = fileUrl(analysis.original_image_url);
  // Cache-bust so the preview always shows the latest rendered output
  const previewUrl = analysis.preview_image_url
    ? `${fileUrl(analysis.preview_image_url)}?v=${jobId}`
    : null;

  return (
    <div className="space-y-8 pb-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display text-xl font-semibold text-amber-400">Results</h2>
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span className={analysis.sam2_used ? "text-emerald-400" : ""} title="Zone refinement with Segment Anything Model 2">
            SAM 2: {analysis.sam2_used ? "On" : "Off"}
          </span>
          <span className={analysis.ic_used ? "text-emerald-400" : ""} title="Inpainting + Composition for preview">
            IC: {analysis.ic_used ? "On" : "Off"}
          </span>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="rounded-lg border border-slate-600 bg-slate-800 px-4 py-2 text-sm text-slate-300 hover:bg-slate-700"
        >
          New design
        </button>
      </div>

      {/* Original and Preview side by side on all but smallest screens */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 overflow-hidden">
          <p className="border-b border-slate-700 bg-slate-800/50 px-4 py-2 text-sm font-medium text-slate-300">
            Original
          </p>
          <div className="relative min-h-[200px] aspect-video bg-slate-800">
            <img
              src={originalUrl}
              alt="Your uploaded image"
              className="h-full w-full object-contain"
              onError={(e) => {
                e.currentTarget.style.display = "none";
                const el = e.currentTarget.nextElementSibling as HTMLElement;
                if (el) el.style.display = "flex";
              }}
            />
            <div className="hidden h-full min-h-[200px] items-center justify-center text-slate-500 text-sm" aria-hidden>
              Image failed to load
            </div>
          </div>
        </div>
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 overflow-hidden">
          <p className="border-b border-slate-700 bg-slate-800/50 px-4 py-2 text-sm font-medium text-slate-300">
            Preview — suggested lights with glow
          </p>
          <div className="relative min-h-[200px] aspect-video bg-slate-800">
            {previewUrl ? (
              <>
                <img
                  src={previewUrl}
                  alt="Preview with suggested lighting"
                  className="h-full w-full object-contain"
                  onError={(e) => {
                    e.currentTarget.style.display = "none";
                    const el = e.currentTarget.nextElementSibling as HTMLElement;
                    if (el) el.style.display = "flex";
                  }}
                />
                <div className="hidden h-full min-h-[200px] items-center justify-center text-slate-500 text-sm" aria-hidden>
                  Preview failed to load
                </div>
              </>
            ) : (
              <div className="flex h-full min-h-[200px] items-center justify-center text-slate-500 text-sm">
                No preview generated
              </div>
            )}
          </div>
        </div>
      </div>

      {analysis.prompt ? (
        <div className="rounded-2xl border border-amber-500/20 bg-slate-900/80 p-4">
          <span className="text-xs font-medium uppercase tracking-wider text-amber-400/80">Style prompt</span>
          <p className="mt-1.5 text-slate-300">{analysis.prompt}</p>
        </div>
      ) : null}

      <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
        <h3 className="font-display text-lg font-medium text-slate-200">Detected zones</h3>
        <p className="mt-1 text-xs text-slate-500" title="From YOLO: detection confidence; from fallback: zone coverage">
          Percentage = detection confidence (model) or zone coverage (fallback)
        </p>
        {analysis.zones?.length > 0 ? (
          <ul className="mt-3 flex flex-wrap gap-2">
            {analysis.zones.map((z, i) => (
              <li
                key={i}
                className="rounded-full bg-slate-700 px-3 py-1 text-sm text-slate-300"
              >
                {z.zone_type} ({(z.confidence * 100).toFixed(0)}%)
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3 text-sm text-slate-500">No zones detected in this image.</p>
        )}
      </div>

      {analysis.placements?.length > 0 ? (
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
          <h3 className="font-display text-lg font-medium text-slate-200">Recommended placements</h3>
          <ul className="mt-4 space-y-3">
            {analysis.placements.map((p, i) => (
              <li
                key={i}
                className="flex items-center gap-4 rounded-lg border border-slate-700 bg-slate-800/50 px-4 py-3"
              >
                {p.product.image_url ? (
                  <img
                    src={`${fileUrl(p.product.image_url)}?t=${imageCacheBust}`}
                    alt=""
                    className="h-14 w-14 shrink-0 rounded object-cover bg-slate-700"
                    onError={(e) => {
                      e.currentTarget.style.display = "none";
                      const fallback = e.currentTarget.nextElementSibling as HTMLElement;
                      if (fallback) fallback.style.display = "block";
                    }}
                  />
                ) : null}
                <div
                  className="h-14 w-14 shrink-0 rounded bg-slate-700"
                  aria-hidden
                  style={p.product.image_url ? { display: "none" } : undefined}
                />
                <div className="min-w-0 flex-1">
                  <span className="font-medium text-slate-200">{p.product.name}</span>
                  <span className="ml-2 text-slate-500">× {p.quantity}</span>
                  <span className="ml-2 rounded bg-slate-700 px-2 py-0.5 text-xs text-slate-400">
                    {p.zone_type}
                  </span>
                </div>
                <span className="shrink-0 text-amber-400">${(p.product.price * p.quantity).toFixed(2)}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
          <h3 className="font-display text-lg font-medium text-slate-200">Recommended placements</h3>
          <p className="mt-3 text-sm text-slate-500">No product recommendations for the detected zones.</p>
        </div>
      )}

      {analysis.explanation && (
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
          <h3 className="font-display text-lg font-medium text-slate-200">Explanation</h3>
          <div className="mt-3 whitespace-pre-wrap text-sm text-slate-400 leading-relaxed">
            {analysis.explanation}
          </div>
        </div>
      )}

      {estimate?.cost_breakdown ? (
        <CostBreakdownUI breakdown={estimate.cost_breakdown} />
      ) : (
        <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
          <h3 className="font-display text-lg font-medium text-slate-200">Cost breakdown</h3>
          <p className="mt-3 text-sm text-slate-500">No cost data available.</p>
        </div>
      )}
    </div>
  );
}
