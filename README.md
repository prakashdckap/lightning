# AI Landscape Lighting Designer

Production-ready customer-facing AI web application: users upload an image of their house, office, or landscape; the system detects zones, recommends lighting products, places lights, generates a preview, explanation, and cost estimate.

## Tech Stack

- **Frontend:** Next.js 14, TypeScript, TailwindCSS
- **Backend:** FastAPI (Python 3.11), PostgreSQL, SQLAlchemy (async), Pydantic
- **AI:** YOLOv8 (detection), placement algorithm, optional SAM/MiDaS/SD inpainting, OpenAI GPT-4o (explanation)

## Architecture

```
backend/
  app/
    api/          # Routes: upload, analysis, estimate
    services/     # Pipeline: process_upload, get_analysis, get_estimate
    models/       # SQLAlchemy + Pydantic schemas
    ai/           # detector, placement, scoring, inpainting, explanation
    utils/        # Storage (local/S3)
frontend/
  src/
    app/          # Next.js app router pages
    components/   # UploadZone, ResultsDashboard, CostBreakdownUI
    lib/          # API client
```

## Workflow

1. User uploads image → stored (local or S3).
2. Zone detection (YOLOv8 or mock) → wall, pathway, garden, tree, entrance.
3. Placement rules: pathway 1 per 2 m, wall washer every 3 m, tree 1 uplight per tree, garden 2 per 10 m², entrance 2.
4. Product matching: rule-based filter + weighted scoring (lumens, beam, IP, use case, price).
5. Preview: inpainting (or copy of original if no GPU).
6. Cost: Total = (Product × Quantity) + Installation + Wiring per meter.
7. Explanation: OpenAI GPT-4o or template.

## Setup

### Prerequisites

- Python 3.10+ (use `python3` on Debian/Ubuntu; for venv: `sudo apt install python3.10-venv`)
- Node.js 20+
- **Optional:** PostgreSQL 14+ for production; default config uses **SQLite** so nothing else is required for local dev.

### Backend

```bash
cd backend
cp .env.example .env
# Optional: use SQLite (no PostgreSQL) by setting in .env:
#   DATABASE_URL=sqlite+aiosqlite:///./lighting.db
# Otherwise start PostgreSQL or use the default in .env.example.

python3 -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Seed products (creates DB tables and sample products)
python3 scripts/seed_products.py

# Optional: Import LandscapePro product data and link product images ("train the data")
# 1. Put product images in assets/ with filenames like ACC-100-WW.png, PTH-50-WW.png, etc.
# 2. Run (from backend directory):
python3 scripts/import_products.py
# This replaces the product table with LandscapePro SKUs and copies images to uploads/product_images/.

# Start API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Note:** If `python3 -m venv .venv` fails with "ensurepip is not available", install the venv package:  
`sudo apt install python3.10-venv` (or your Python version, e.g. `python3.11-venv`).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). **Recommended:** copy `frontend/.env.local.example` to `frontend/.env.local` with `NEXT_PUBLIC_API_URL=http://localhost:8000` so the frontend talks to the backend directly (avoids proxy connection reset on uploads).

### Docker (full stack)

```bash
# From repo root
docker compose up -d

# Seed products (one-off)
docker compose exec backend python3 scripts/seed_products.py
```

- API: [http://localhost:8000](http://localhost:8000)
- Frontend: [http://localhost:3000](http://localhost:3000)
- Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/upload` | Upload image; returns `job_id` |
| GET | `/analysis/{id}` | Zones, placements, preview URL, explanation |
| GET | `/estimate/{id}` | Cost breakdown and total |

## Database Schema

**products**

| Column     | Type    |
|-----------|---------|
| id        | PK      |
| name      | string  |
| category  | pathway / wall / garden / tree / entrance |
| lumens    | int     |
| beam_angle| float   |
| ip_rating | string  |
| watt      | float   |
| price     | float   |
| image_url | string  |
| use_case  | text    |

**analysis_jobs**

| Column             | Type   |
|--------------------|--------|
| id                 | PK (uuid) |
| original_image_url | string |
| preview_image_url  | string |
| status             | pending / processing / completed / failed |
| zones              | JSON   |
| placements         | JSON   |
| explanation        | text   |
| cost_breakdown     | JSON   |
| total_cost         | float  |
| created_at         | datetime |
| error_message     | text   |

## Environment (.env)

See `backend/.env.example`. Key variables:

- `DATABASE_URL` – PostgreSQL async URL
- `USE_LOCAL_STORAGE` – true for local files, false for S3
- `OPENAI_API_KEY` – optional, for GPT-4o explanations
- `INSTALLATION_COST_PER_FIXTURE`, `WIRING_COST_PER_METER` – cost formula

### Optional: SAM 2 and IC (Inpainting + Composition)

- **SAM 2** (precise zone masks): `pip install sam2`, then set `USE_SAM2=true`. After detection, each zone bbox is refined with SAM 2 to a pixel-accurate mask; placement uses mask centroid and area. GPU recommended.
- **IC** (realistic preview): `pip install diffusers transformers accelerate torch`, then set `USE_INPAINTING=true`. Preview uses Stable Diffusion Inpainting on light regions, then composites the glow layer. GPU recommended.

## Placement Scoring

Products are scored per zone with weights: lumens 25%, beam angle 20%, IP rating 20%, use case 20%, price 15%. Rule-based filters (e.g. pathway → higher lumens, IP65) plus weighted sum; best product per zone is selected and quantity from placement rules.

## License

MIT.
# lightning
# lightning
