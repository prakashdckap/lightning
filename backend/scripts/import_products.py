"""
Import LandscapePro product data into the products table and link product images.
Run from backend: python3 scripts/import_products.py

Product images: place PNGs in repo assets/ or in backend/uploads/product_images/
with filenames starting with SKU (e.g. ACC-100-WW.png, PTH-50-WW-xxx.png).
Override path: ASSETS_DIR=/path/to/images python3 scripts/import_products.py
"""
import asyncio
import os
import shutil
import sys
from pathlib import Path

_backend = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_backend))
sys.path.insert(0, str(_backend / "scripts"))

from sqlalchemy import delete, select
from app.models.database import AsyncSessionLocal, init_db
from app.models.database_models import Product
from app.utils.storage import _upload_dir_path
from product_data import CATEGORY_MAP, LANDSCAPE_PRO_PRODUCTS, PRODUCT_IMAGE_FILES

# Where to look for product images (set ASSETS_DIR env to override)
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ASSETS_DIR = Path(os.environ.get("ASSETS_DIR", "")) if os.environ.get("ASSETS_DIR") else (REPO_ROOT / "assets")
PRODUCT_IMAGES_DIR = _upload_dir_path() / "product_images"


def _product_images_source_dir() -> Path:
    """Directory that may contain product images (e.g. assets/ or uploads/product_images)."""
    if ASSETS_DIR.exists():
        return ASSETS_DIR
    return PRODUCT_IMAGES_DIR


def _find_image_for_sku(sku: str) -> str | None:
    """Return filename (for image_url) if we have an image for this SKU."""
    target_dir = _product_images_source_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    # Exact filename
    name = PRODUCT_IMAGE_FILES.get(sku, f"{sku}.png")
    if (target_dir / name).exists():
        return name
    # Any file starting with SKU
    for f in target_dir.iterdir():
        if f.suffix.lower() in (".png", ".jpg", ".jpeg") and f.stem.startswith(sku):
            return f.name
    return None


def _copy_product_images() -> dict[str, str]:
    """Copy product images from assets/ to backend uploads/product_images/. Returns sku -> filename for image_url."""
    PRODUCT_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str] = {}
    if not ASSETS_DIR.exists():
        return copied
    for sku in {p["sku"] for p in LANDSCAPE_PRO_PRODUCTS}:
        for path in list(ASSETS_DIR.glob(f"{sku}*.*")) + [ASSETS_DIR / f"{sku}.png"]:
            if path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg"):
                dest = PRODUCT_IMAGES_DIR / path.name
                if dest.resolve() != path.resolve():
                    shutil.copy2(path, dest)
                copied[sku] = path.name
                break
    return copied


def _to_app_product(row: dict, image_filename: str | None) -> dict:
    """Convert LandscapePro row to our Product table fields."""
    cat = row["category"]
    our_cat = CATEGORY_MAP.get(cat, "garden")
    use_case = row.get("description") or ""
    if row.get("use_cases"):
        use_case = f"{use_case}; {row['use_cases']}"
    image_url = f"/files/product_images/{image_filename}" if image_filename else None
    return {
        "name": row["name"],
        "category": our_cat,
        "lumens": row.get("lumens"),
        "beam_angle": float(row["beam_angle"]) if row.get("beam_angle") is not None else None,
        "ip_rating": row.get("ip_rating"),
        "watt": float(row["wattage"]) if row.get("wattage") is not None else None,
        "price": float(row["price"]),
        "image_url": image_url,
        "use_case": use_case.strip() or None,
    }


async def main():
    await init_db()
    copied = _copy_product_images()

    async with AsyncSessionLocal() as session:
        await session.execute(delete(Product))
        await session.commit()

        for row in LANDSCAPE_PRO_PRODUCTS:
            sku = row["sku"]
            image_filename = copied.get(sku) or _find_image_for_sku(sku)
            if not image_filename and PRODUCT_IMAGES_DIR.exists():
                for f in PRODUCT_IMAGES_DIR.glob(f"{sku}*.*"):
                    if f.suffix.lower() in (".png", ".jpg", ".jpeg"):
                        image_filename = f.name
                        break
            data = _to_app_product(row, image_filename)
            session.add(Product(**data))

        await session.commit()
        result = await session.execute(select(Product))
        products = result.scalars().all()
        count = len(products)
        with_image = sum(1 for p in products if p.image_url)
        no_image_skus = [p.name for p in products if not p.image_url]
    print(f"Imported {count} LandscapePro products.")
    print(f"Product images linked: {with_image}/{count}")
    if with_image < count:
        print(f"  No image found for: {', '.join(no_image_skus[:5])}{' ...' if len(no_image_skus) > 5 else ''}")
        print(f"  Put images in: {ASSETS_DIR}")
        print(f"  Or: backend/uploads/product_images/  (names like ACC-100-WW.png, PTH-50-WW.png)")
    print(f"Serve at: /files/product_images/<filename>")


if __name__ == "__main__":
    asyncio.run(main())
