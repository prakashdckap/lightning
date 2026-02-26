# Product images

Place LandscapePro product images here so they are imported and served by the app.

**Naming:** Use filenames that start with the product SKU, e.g.:

- `ACC-100-WW.png` or `ACC-100-WW-<any-suffix>.png`
- `PTH-50-WW.png`, `PTH-100-WW.png`, `PTH-200-WW.png`
- `WWS-50-WW.png`, `WWS-100-WW.png`
- `STP-100-WW.png`, `WTR-100-WW.png`
- `UPL-50-WW.png`, `UPL-100-WW.png`, `UPL-200-WW.png`
- `ACC-50-WW.png`

Then run from the **backend** directory:

```bash
cd backend
python3 scripts/import_products.py
```

Images are copied to `backend/uploads/product_images/` and linked in the database. They are served at `/files/product_images/<filename>`.
