"""
LandscapePro product data (from provided table).
Category mapping to app zones: pathway, wall, garden, tree, entrance.
"""
# Map manufacturer category/subcategory -> our zone
CATEGORY_MAP = {
    "path_light": "pathway",
    "wall_wash": "wall",
    "uplight": "tree",  # tree_uplighting, shrub_lighting
    "accent": "garden",
    "step_light": "entrance",
    "water_feature": "garden",
}

# Raw rows from your table (id, sku, name, category, subcategory, wattage, lumens, beam_angle, ip_rating, price, description, use_cases)
LANDSCAPE_PRO_PRODUCTS = [
    {"sku": "ACC-100-WW", "name": "Accent Spotlight", "category": "accent", "subcategory": "spotlight", "wattage": 5, "lumens": 350, "beam_angle": 15, "ip_rating": "IP65", "price": 79.99, "description": "Focused accent spotlight", "use_cases": "accent_lighting, sculpture_lighting"},
    {"sku": "PTH-50-WW", "name": "Mini Path Light", "category": "path_light", "subcategory": "mini", "wattage": 2, "lumens": 100, "beam_angle": 120, "ip_rating": "IP65", "price": 34.99, "description": "Compact path light for tight spaces", "use_cases": "path_lighting, step_lighting"},
    {"sku": "UPL-100-WW", "name": "Professional Uplight 100", "category": "uplight", "subcategory": "tree_uplight", "wattage": 6, "lumens": 450, "beam_angle": 36, "ip_rating": "IP65", "price": 89.99, "description": "Professional grade LED uplight for trees and shrubs", "use_cases": "tree_uplighting, shrub_lighting"},
    {"sku": "PTH-100-WW", "name": "Classic Path Light", "category": "path_light", "subcategory": "traditional", "wattage": 3, "lumens": 150, "beam_angle": 120, "ip_rating": "IP65", "price": 49.99, "description": "Traditional mushroom-style path light", "use_cases": "path_lighting, garden_lighting"},
    {"sku": "PTH-200-WW", "name": "Modern Path Light", "category": "path_light", "subcategory": "contemporary", "wattage": 4, "lumens": 200, "beam_angle": 90, "ip_rating": "IP65", "price": 69.99, "description": "Contemporary bollard-style path light", "use_cases": "path_lighting, driveway_lighting"},
    {"sku": "WWS-100-WW", "name": "Wall Wash Light", "category": "wall_wash", "subcategory": "linear", "wattage": 10, "lumens": 800, "beam_angle": 60, "ip_rating": "IP65", "price": 149.99, "description": "Linear LED wall wash light", "use_cases": "wall_washing, facade_lighting"},
    {"sku": "STP-100-WW", "name": "Recessed Step Light", "category": "step_light", "subcategory": "recessed", "wattage": 2, "lumens": 100, "beam_angle": 120, "ip_rating": "IP65", "price": 39.99, "description": "Recessed LED step light", "use_cases": "step_lighting, deck_lighting"},
    {"sku": "UPL-50-WW", "name": "Compact Uplight 50", "category": "uplight", "subcategory": "accent_uplight", "wattage": 3, "lumens": 200, "beam_angle": 45, "ip_rating": "IP65", "price": 59.99, "description": "Compact uplight for small features", "use_cases": "shrub_lighting, accent_lighting"},
    {"sku": "WTR-100-WW", "name": "Submersible Light", "category": "water_feature", "subcategory": "submersible", "wattage": 8, "lumens": 500, "beam_angle": 45, "ip_rating": "IP68", "price": 119.99, "description": "Fully submersible LED light", "use_cases": "water_feature, pond_lighting"},
    {"sku": "UPL-200-WW", "name": "Heavy Duty Uplight 200", "category": "uplight", "subcategory": "tree_uplight", "wattage": 9, "lumens": 750, "beam_angle": 24, "ip_rating": "IP65", "price": 129.99, "description": "High output uplight for large trees", "use_cases": "tree_uplighting"},
    {"sku": "WWS-50-WW", "name": "Compact Wall Wash", "category": "wall_wash", "subcategory": "spot", "wattage": 6, "lumens": 450, "beam_angle": 45, "ip_rating": "IP65", "price": 99.99, "description": "Compact wall wash for smaller areas", "use_cases": "wall_washing, accent_lighting"},
    {"sku": "ACC-50-WW", "name": "Mini Accent Light", "category": "accent", "subcategory": "mini", "wattage": 2.5, "lumens": 150, "beam_angle": 30, "ip_rating": "IP65", "price": 44.99, "description": "Compact accent light for subtle highlights", "use_cases": "accent_lighting, garden_lighting"},
]

# SKU -> filename (without path) for product images you provide (e.g. in assets/ or product_images/)
# Add files named like ACC-100-WW.png or keep UUID suffix and list here
PRODUCT_IMAGE_FILES = {
    "ACC-100-WW": "ACC-100-WW.png",
    "PTH-50-WW": "PTH-50-WW.png",
    "PTH-200-WW": "PTH-200-WW.png",
    "WWS-50-WW": "WWS-50-WW.png",
    "WWS-100-WW": "WWS-100-WW.png",
    "STP-100-WW": "STP-100-WW.png",
    "WTR-100-WW": "WTR-100-WW.png",
}
