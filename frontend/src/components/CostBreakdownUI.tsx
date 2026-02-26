"use client";

import type { CostBreakdown } from "@/lib/api";

type Props = { breakdown: CostBreakdown };

export function CostBreakdownUI({ breakdown }: Props) {
  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900/80 p-6">
      <h3 className="font-display text-lg font-medium text-slate-200">Cost breakdown</h3>
      <div className="mt-4 space-y-2">
        {breakdown.line_items?.map((item, i) => (
          <div
            key={i}
            className="flex justify-between text-sm"
          >
            <span className="text-slate-400">
              {item.product} × {item.quantity}
            </span>
            <span className="text-slate-300">${item.subtotal.toFixed(2)}</span>
          </div>
        ))}
        <div className="border-t border-slate-700 pt-3">
          <div className="flex justify-between text-sm text-slate-400">
            <span>Products subtotal</span>
            <span>${breakdown.products_total.toFixed(2)}</span>
          </div>
          <div className="flex justify-between text-sm text-slate-400">
            <span>Installation</span>
            <span>${breakdown.installation_total.toFixed(2)}</span>
          </div>
          <div className="flex justify-between text-sm text-slate-400">
            <span>Wiring</span>
            <span>${breakdown.wiring_total.toFixed(2)}</span>
          </div>
        </div>
        <div className="flex justify-between border-t border-slate-600 pt-4 text-lg font-semibold text-amber-400">
          <span>Total</span>
          <span>${breakdown.total.toFixed(2)}</span>
        </div>
      </div>
    </div>
  );
}
