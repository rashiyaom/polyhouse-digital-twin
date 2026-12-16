# Data Directory (`data/`)

Structured storage for raw, reference, processed, and small sample datasets.

## Immutability & Reproducibility Rules

1. **`raw/`** (`weather/`, `sensor_readings/`, `experimental/`):
   - **Read-only.** Never manually edit or overwrite raw datasets.
   - Excluded from Git (except `.gitkeep`) to keep repository lightweight and respect dataset licensing/size.
2. **`reference/`** (`crop_properties/`, `material_properties/`, `literature/`):
   - Curated literature tables, ASHRAE/FAO property references, and optical/thermal material sheets with explicit citations in `research/references.bib`.
3. **`processed/`**:
   - Cleaned, SI-normalized datasets generated exclusively by reproducible scripts in `scripts/data_processing/`. Excluded from Git.
4. **`samples/`**:
   - Small, version-controlled synthetic or public sample snippets used only for schema/parser smoke tests (never presented as validation evidence).
