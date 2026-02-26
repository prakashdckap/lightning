"""Explanation generation using OpenAI GPT-4o."""
from typing import List, Optional

from app.config import get_settings

settings = get_settings()


def generate_explanation(
    zones: List[dict],
    placements: List[dict],
    cost_breakdown: dict,
) -> str:
    """
    Generate natural language explanation of zones, placements, and cost.
    Uses OpenAI GPT-4o when API key is set; otherwise returns template text.
    """
    if settings.openai_api_key:
        return _generate_with_openai(zones, placements, cost_breakdown)
    return _template_explanation(zones, placements, cost_breakdown)


def _template_explanation(
    zones: List[dict],
    placements: List[dict],
    cost_breakdown: dict,
) -> str:
    """Fallback when OpenAI is not configured."""
    lines = [
        "**Landscape lighting design summary**\n",
        f"We detected {len(zones)} zone(s): " + ", ".join(z.get('zone_type', '') for z in zones) + ".",
        f"Recommended {len(placements)} product placement(s):",
    ]
    for p in placements:
        prod = p.get("product", {})
        lines.append(f"- **{prod.get('name', 'Product')}** (×{p.get('quantity', 1)}): {p.get('zone_type', '')} — score {p.get('score', 0):.2f}")
    total = cost_breakdown.get("total", 0)
    lines.append(f"\n**Estimated total cost:** ${total:,.2f} (products + installation + wiring).")
    return "\n".join(lines)


def _generate_with_openai(
    zones: List[dict],
    placements: List[dict],
    cost_breakdown: dict,
) -> str:
    """Call OpenAI GPT-4o for explanation."""
    try:
        import openai
        client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        # Synchronous wrapper for simplicity in pipeline
        import asyncio
        return asyncio.run(_call_gpt(client, zones, placements, cost_breakdown))
    except Exception:
        return _template_explanation(zones, placements, cost_breakdown)


async def _call_gpt(client, zones: List[dict], placements: List[dict], cost_breakdown: dict) -> str:
    prompt = f"""You are a professional landscape lighting designer. Summarize this design in 2–4 short paragraphs for the customer.

Zones detected: {zones}
Placements (product, quantity, zone): {placements}
Cost breakdown: {cost_breakdown}

Write a clear, friendly explanation of why these lights were chosen and where they are placed, and mention the total cost."""
    resp = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500,
    )
    return resp.choices[0].message.content or _template_explanation(zones, placements, cost_breakdown)
