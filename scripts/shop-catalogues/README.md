# Shop catalogues

Twelve Asetheria shop catalogues (player and DM PDF editions, codex entries, Foundry data).

- `base.json` — Tier I stock parsed from the *D&D Shop Catalog v1.1* by jrobharing (r/DnD) with `parse_source.py`.
- `content.py` — tiers, commissions, house exclusives, legendary artisans, empire-locked equipment, services.
- `build.py <out>` — writes `html/player`, `html/dm`, `codex-shops.json` and `foundry-shops.json`.
- `pdf.mjs <out>` — renders the HTML to PDF with Playwright.

```
python scripts/shop-catalogues/build.py <out>
node scripts/shop-catalogues/pdf.mjs <out>
cp <out>/pdf/player/*.pdf public/books/catalogues/ ; cp <out>/pdf/dm/*.pdf public/books/dm-catalogues/
npx tsx scripts/import-codex-file.ts <out>/codex-shops.json
```

`/books/dm-catalogues/` is DM-only (the `/books/dm-` rule in `src/proxy.ts`).
Foundry: copy the PDFs and `foundry-shops.json` to `<FoundryData>/asetheria-shared/catalogues/` and run `setup-shop-catalogues.js` there as a macro.
