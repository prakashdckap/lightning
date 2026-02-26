"""Seed product table with sample lighting products."""
import asyncio
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.models.database import AsyncSessionLocal, init_db
from app.models.database_models import Product


PRODUCTS = [
    {
        "name": "Pathway LED Bollard",
        "category": "pathway",
        "lumens": 800,
        "beam_angle": 60.0,
        "ip_rating": "IP65",
        "watt": 8.0,
        "price": 89.99,
        "image_url": None,
        "use_case": "Pathway, walkway, driveway lighting",
    },
    {
        "name": "Garden Spike Light",
        "category": "pathway",
        "lumens": 600,
        "beam_angle": 45.0,
        "ip_rating": "IP65",
        "watt": 6.0,
        "price": 49.99,
        "image_url": None,
        "use_case": "Pathway, garden border",
    },
    {
        "name": "Wall Wash LED Fixture",
        "category": "wall",
        "lumens": 1200,
        "beam_angle": 90.0,
        "ip_rating": "IP65",
        "watt": 15.0,
        "price": 129.99,
        "image_url": None,
        "use_case": "Wall washing, facade lighting",
    },
    {
        "name": "Wall Grazer",
        "category": "wall",
        "lumens": 900,
        "beam_angle": 60.0,
        "ip_rating": "IP44",
        "watt": 12.0,
        "price": 99.99,
        "image_url": None,
        "use_case": "Wall grazing, texture emphasis",
    },
    {
        "name": "Tree Uplight",
        "category": "tree",
        "lumens": 700,
        "beam_angle": 25.0,
        "ip_rating": "IP65",
        "watt": 10.0,
        "price": 119.99,
        "image_url": None,
        "use_case": "Tree uplighting, accent",
    },
    {
        "name": "Garden Spotlight",
        "category": "garden",
        "lumens": 400,
        "beam_angle": 40.0,
        "ip_rating": "IP65",
        "watt": 5.0,
        "price": 59.99,
        "image_url": None,
        "use_case": "Garden, shrub, flower accent",
    },
    {
        "name": "Entrance Sconce",
        "category": "entrance",
        "lumens": 600,
        "beam_angle": 120.0,
        "ip_rating": "IP44",
        "watt": 8.0,
        "price": 149.99,
        "image_url": None,
        "use_case": "Entrance, porch, doorway",
    },
    {
        "name": "Premium Pathway Light",
        "category": "pathway",
        "lumens": 1000,
        "beam_angle": 75.0,
        "ip_rating": "IP67",
        "watt": 10.0,
        "price": 159.99,
        "image_url": None,
        "use_case": "Pathway, driveway, commercial",
    },
    {
        "name": "Deck & Step Light",
        "category": "entrance",
        "lumens": 350,
        "beam_angle": 80.0,
        "ip_rating": "IP65",
        "watt": 4.0,
        "price": 39.99,
        "image_url": None,
        "use_case": "Steps, deck, entrance safety",
    },
]


async def main():
    await init_db()
    async with AsyncSessionLocal() as session:
        r = await session.execute(select(Product).limit(1))
        if r.scalars().first():
            print("Products already seeded. Skipping.")
            return
        for p in PRODUCTS:
            session.add(Product(**p))
        await session.commit()
        print(f"Seeded {len(PRODUCTS)} products.")


if __name__ == "__main__":
    asyncio.run(main())
