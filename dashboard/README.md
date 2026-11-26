# Egypt's housing market, decoded

An interactive dashboard over ~19,000 cleaned PropertyFinder listings: market
overview, filters by city / property type / payment method, the most expensive
compounds, a searchable compound explorer, a price estimator, and how prices
moved into 2026.

Part of the [egypt-real-estate-analysis](https://github.com/men3eeem/egypt-real-estate-analysis) project.

## Run it

It is plain HTML/CSS/JS with no build step and no dependencies.

Open `dashboard/index.html` directly in a browser, or serve the repo folder:

```
python -m http.server 8000
# then open http://localhost:8000/dashboard/
```

## Deploy on GitHub Pages

1. Push this folder to the repo (`main` branch).
2. In the repo on GitHub: Settings -> Pages -> Source: "Deploy from a branch" -> `main` / `(root)` -> Save.
3. The dashboard goes live at `https://men3eeem.github.io/egypt-real-estate-analysis/dashboard/`.

## Regenerate the data

The charts read aggregated stats from `js/data.js` (same content as
`data/dashboard.json`), not the raw 25 MB CSV. To rebuild them from the
cleaned listings, run from the repo root:

```
python dashboard/scripts/build_data.py
```

It reads `data/processed/cleaned_pf.csv` and the September 2026 comparison
dataset (downloaded from Hugging Face for the drift section) and rewrites
`js/data.js` and `data/dashboard.json`.

## Files

- `index.html` - page structure
- `css/style.css` - theme and layout
- `js/app.js` - rendering and interactivity
- `js/data.js` - aggregated stats (generated)
- `data/dashboard.json` - the same stats as JSON, for reuse elsewhere
- `scripts/build_data.py` - regenerates the two data files from the cleaned CSV

Built by Abdlmonem Gad.
