"use client";

import { useState } from "react";
import { UploadZone } from "@/components/UploadZone";
import { ResultsDashboard } from "@/components/ResultsDashboard";

export default function Home() {
  const [jobId, setJobId] = useState<string | null>(null);

  return (
    <main className="min-h-screen">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="mx-auto max-w-6xl px-4 py-6">
          <h1 className="font-display text-2xl font-semibold tracking-tight text-amber-400">
            AI Landscape Lighting Designer
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Upload a photo of your house, office, or landscape — get zones, product recommendations, and cost estimates.
          </p>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-4 py-10">
        {!jobId ? (
          <UploadZone onSuccess={setJobId} />
        ) : (
          <ResultsDashboard jobId={jobId} onReset={() => setJobId(null)} />
        )}
      </div>
    </main>
  );
}
