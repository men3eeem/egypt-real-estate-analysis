# Egypt Real Estate Market Analysis

End-to-end data analysis of ~19,000 property listings in Egypt: cleaning, EDA, SQL analytics, price prediction, and a year-over-year price comparison.
**Live dashboard:** https://men3eeem.github.io/egypt-real-estate-analysis/dashboard/

## Data
- **PropertyFinder listings (Aug 2025):** 19,924 raw rows, 18,997 after cleaning (388 outliers removed).
- **Hugging Face listings (Sep 2026):** 1,000 listings, used only for the price-drift comparison.

## What I did
1. **Cleaning:** parsed prices, sizes and payment terms, extracted city and compound, removed outliers.
2. **EDA:** price distribution, price by city and type, area vs price, correlations, cash vs installments.
3. **SQL (DuckDB):** top compounds by price per sqm, top 3 compounds per city (window functions), property type share, cash vs installments.
4. **Modeling:** Linear Regression vs Random Forest predicting log(price). Adding the compound feature gave R² = 0.74 and a median error of about 22%.
5. **Price drift:** median price per sqm in shared compounds rose about 10% between Aug 2025 and Sep 2026, with large differences between compounds.

## Key findings
- Apartments are 43% of listings, chalets 21%, villas 17%.
- North Coast compounds are the most expensive (Kamaran about 179K EGP/sqm, Marassi about 154K).
- Installment listings cost about 32% more per sqm than cash (78,965 vs 59,524 EGP).
- Area is the strongest price driver (about 56% of feature importance).

## Limitations
The data has no floor, finishing or exact location, which caps model accuracy. The two datasets come from different sources, and some compounds have few listings, so the drift results are indicative only.

## Tech
Python, pandas, NumPy, scikit-learn, DuckDB, Matplotlib, Jupyter.

## Structure
`notebooks/` (01 explore, 02 cleaning, 03 EDA + SQL, 04 model, 05 price drift), `data/`, `reports/figures/`
