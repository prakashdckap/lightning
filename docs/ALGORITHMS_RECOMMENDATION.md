# Algorithm Recommendations: Find Zones → Suggest Lights → Recreate Image

Goal: Upload a landscape image → **find exact regions** (rooms, footpath, outdoor, walls, etc.) → **suggest your light products** → **place them in suitable spots** → **recreate the image** with lights added.

---

## 1. Finding exact things (rooms, footpath, outdoor, etc.)

You need **pixel-accurate regions** with **labels** (e.g. “footpath”, “wall”, “outdoor”, “room”).

### Option A: **SAM 2.1 (Segment Anything Model 2.1)** — recommended for masks

- **Pros:** Very accurate masks, works on any scene, promptable (point/box), or use “mask everything” then label.
- **Cons:** Does **not** output the class by itself (only the mask). You need a second step to get “this mask = footpath”.

**Typical use:**
- **Prompt-based:** Run a **detector** (e.g. YOLO, DETR) to get rough boxes + labels → use each box as a **prompt to SAM 2.1** → get a **precise mask** per region. So: detector gives “footpath” + bbox; SAM gives the exact footpath mask.
- **Auto-mask then label:** Run SAM’s “segment everything” → get many masks → run a **classifier** or **CLIP** on each crop to get “footpath”, “wall”, “outdoor”, etc.

So **SAM 2.1 is a strong choice for the “exact shape” of each region**; you pair it with something that gives **labels** (detector or classifier).

### Option B: **Semantic segmentation (one model, class + mask)**

- **OneFormer**, **Mask2Former**, **SegFormer**, **DeepLabV3+** (trained on e.g. ADE20k, or a custom “landscape” dataset).
- **Pros:** One model gives both **class** (room, footpath, outdoor, wall, sky, tree…) and **mask**.
- **Cons:** You need the right classes in the dataset (or train/fine-tune on your own “rooms, footpath, outdoor, garden, wall, entrance” etc.).

**Verdict:** For “exact things like rooms, footpath, outdoor”:
- **Best flexibility:** **SAM 2.1** (masks) + **detector or classifier** (labels). Good if you want state-of-the-art masks and can plug in your own labels.
- **Simpler pipeline:** **Semantic segmentation** (e.g. Mask2Former/OneFormer) if your class set matches (or you train custom).

---

## 2. Suggesting lights and placing them

- **Suggest lights:** Keep your current **rule-based + weighted scoring** (by zone type, lumens, beam angle, IP, price). Map zone labels to your product categories (pathway → path lights, wall → wall wash, outdoor/garden → accent, etc.).
- **Suitable places:** Use the **masks** from SAM (or semantic seg):
  - **Footpath:** place path lights along centerline or at regular spacing along the path mask.
  - **Wall:** place wall washers along the wall mask (e.g. every N meters).
  - **Tree / garden:** place uplights/accents at mask centroids or along contours.

So: **SAM 2.1 (or semantic seg) → zone labels + masks → your existing “suggest + place” logic** is the right pipeline.

---

## 3. Recreating the image (add lights and render)

You want the final image to **show the lights** in a realistic way.

### “IC” = Inpainting + Composition

- **Composition (current):** Overlay light **effects** (glows, soft blend) at placement positions. Fast, no heavy model. What we do now in `preview_render.py`.
- **Inpainting:** Use a **diffusion model** (e.g. **Stable Diffusion Inpainting**, **SDXL + ControlNet Inpaint**) to “paint” light fixtures or light effects into the scene. More realistic, but needs GPU and more compute.

**Best approach for “recreate the image”:**
- **Lightweight / web-friendly:** **Composition only** (glow overlay, night mode, gamma) — current approach.
- **More realistic:** **Inpainting (IC)** — use SD Inpainting (or SD + ControlNet) to generate the lit scene from the original image + placement map (e.g. mask where lights go, or a control image). Then optionally **compose** product cutouts on top for fixture appearance.

So **yes, an “IC” (Inpainting + Composition) pipeline is a good and industry-appropriate choice** for the “recreate” step; SAM 2.1 is not for this step — it’s for the **segmentation** step.

---

## 4. Recommended end-to-end pipeline

| Step | Recommended algorithm | Alternative |
|------|------------------------|------------|
| **1. Find exact regions** | **SAM 2.1** (masks) + **detector or classifier** (labels for rooms, footpath, outdoor, wall, etc.) | OneFormer / Mask2Former / custom semantic seg |
| **2. Suggest lights** | **Rule-based + weighted scoring** (by zone type and product specs) | Learned recommender (optional later) |
| **3. Place lights** | **Geometry on masks** (centerlines, spacing, centroids) using SAM (or seg) masks | Heuristic on bboxes only (current) |
| **4. Recreate image** | **Inpainting (IC)** e.g. SD Inpainting or SDXL + ControlNet, then **composition** for product/glow overlay | Composition-only (current glow overlay) |

So:
- **SAM 2.1** is best for **finding exact regions** (masks); pair it with something that gives **labels** (rooms, footpath, outdoor, etc.).
- **IC (Inpainting + Composition)** is best for **recreating the image** with lights; SAM 2.1 is not used in this step.

---

## 5. Summary

- **For “find exact things” (rooms, footpath, outdoor):** **SAM 2.1 is an excellent choice** for the segmentation (masks). Add a detector or classifier (or semantic seg model) to get the labels.
- **For “recreate the image” with lights:** **IC (Inpainting + Composition)** is a strong choice: diffusion inpainting for realistic lighting, plus composition for overlays.
- **Better alternatives to consider:**
  - **Segmentation:** If you want one model for both class + mask and your labels exist in a dataset, **Mask2Former / OneFormer** (or similar) can replace “detector + SAM” with a single semantic seg model.
  - **Recreate:** For maximum realism, **Stable Diffusion Inpainting** or **SDXL + ControlNet** (e.g. depth or canny) for the “recreate” step, then your composition for product/glow on top.

---

## 6. Implementation in this repo

- **SAM 2** is implemented in `backend/app/ai/segmentation.py`. Enable with `USE_SAM2=true` in `.env` and install: `pip install sam2`. The pipeline runs detector first, then refines each zone’s bbox with SAM 2 to get a precise mask and uses the mask centroid/area for placement.
- **IC (Inpainting + Composition)** is implemented in `backend/app/ai/inpaint_ic.py` and used from `backend/app/ai/inpainting.py`. Enable with `USE_INPAINTING=true` and install: `pip install diffusers transformers accelerate torch`. Uses Stable Diffusion Inpainting to fill light regions, then composites the procedural glow layer on top.
