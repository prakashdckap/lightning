// Use direct backend URL to avoid proxy ECONNRESET on uploads (set in .env.local)
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";
const API_PREFIX = API_BASE ? API_BASE : "/api-backend";

export type UploadResponse = { job_id: string; status: string };

export async function uploadImage(file: File, prompt?: string | null): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  if (prompt != null && prompt.trim() !== "") form.append("prompt", prompt.trim());
  const res = await fetch(`${API_PREFIX}/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || "Upload failed");
  }
  return res.json();
}

export type ZoneDetection = {
  zone_type: string;
  confidence: number;
  bbox: number[];
  area_m2?: number;
  length_m?: number;
};

export type ProductOut = {
  id: number;
  name: string;
  category: string;
  lumens?: number;
  beam_angle?: number;
  ip_rating?: string;
  watt?: number;
  price: number;
  image_url?: string;
  use_case?: string;
};

export type Placement = {
  zone_type: string;
  product: ProductOut;
  quantity: number;
  position_px?: number[];
  position_normalized?: number[];
  score: number;
  reasoning?: string;
};

export type AnalysisResponse = {
  id: string;
  status: string;
  original_image_url: string;
  preview_image_url?: string;
  prompt?: string | null;
  zones: ZoneDetection[];
  placements: Placement[];
  sam2_used?: boolean;
  ic_used?: boolean;
  explanation?: string;
  error_message?: string;
};

export type CostBreakdown = {
  products_total: number;
  installation_total: number;
  wiring_total: number;
  total: number;
  line_items: Array<{
    product: string;
    quantity: number;
    unit_price: number;
    subtotal: number;
  }>;
};

export type EstimateResponse = {
  id: string;
  cost_breakdown: CostBreakdown;
  explanation?: string;
  placements_summary: Array<{ zone_type: string; product?: string; quantity?: number }>;
};

export function fileUrl(path: string): string {
  if (path.startsWith("http")) return path;
  return `${API_BASE}${path}`;
}

export async function getAnalysis(jobId: string): Promise<AnalysisResponse> {
  const res = await fetch(`${API_PREFIX}/analysis/${jobId}`);
  if (!res.ok) {
    if (res.status === 404) throw new Error("Analysis not found");
    throw new Error(await res.text());
  }
  return res.json();
}

export async function getEstimate(jobId: string): Promise<EstimateResponse> {
  const res = await fetch(`${API_PREFIX}/estimate/${jobId}`);
  if (!res.ok) {
    if (res.status === 404) throw new Error("Estimate not found");
    throw new Error(await res.text());
  }
  return res.json();
}
