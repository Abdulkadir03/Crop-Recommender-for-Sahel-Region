# Sahel Crop Recommender

Crop suitability for dryland farming areas of the Sahel, built from satellite, climate and soil data. For a location, the project ranks the crops best suited to it, explains the ranking in plain English (SHAP), warns when conditions fall outside published crop limits, and shows the nutritional value of each crop.


## Why this project

An earlier version of this project trained a random forest on tabular agronomic, climate and satellite data. The model was too large to run locally, and its recommendations circled around the same six or so crops even when the inputs were pushed to extremes. This version starts again with:

- a wider, documented data pipeline (climate, soil, terrain, salinity, and Sentinel and MODIS vegetation features);
- crop labels expressed as shares of harvested area, instead of a single "best crop";
- spatial cross-validation and independent field-level validation data;
- agronomic limits from public sources (FAO EcoCrop), used as warnings, and a nutrition table (FAO/INFOODS WAFCT 2019), with LLM-assisted extraction tested against known answers;
- LightGBM models small enough to ship (7.8 MB for 16 crops), per-location SHAP explanations in plain English, and a `recommend()` function with a command-line interface.

There is no app. The release is open source only: the code, the notebooks, the models and a Colab demo.


## Using it

```bash
git clone https://github.com/Abdulkadir03/Crop-Recommender-for-Sahel-Region.git
cd Crop-Recommender-for-Sahel-Region
pip install -e ".[test]"
```

Download grid_lookup.parquet and lgb_env_models.zip from the GitHub Release and place them in models/ (this folder is not tracked by Git). Unzip lgb_env_models.zip inside models/ so you have models/lgb_env_models/. Optionally add a `knowledge.db` built by notebook 06 to get nutrition cards. Then:

```bash
sahel-recommend --lon 7.1 --lat 13.5                                  # a location near Maradi, Niger
sahel-recommend --lon 7.1 --lat 13.5 --override chirps_annual_mean=700   # a what-if: 700 mm of rain
sahel-recommend --lon -4.3 --lat 11.2 --water-access                  # rice rule: irrigation or floodplain water available
sahel-recommend --lon 7.1 --lat 13.5 --json                           # full result as JSON
```

From Python: `from sahel_crop_recommender import recommend; recommend(location=(7.1, 13.5))`.

For Maradi the first lines of the output rank sorghum (predicted share 0.32), pearl millet (0.22), cowpea (0.20) and groundnut (0.10). Each crop is followed by its warnings, a "Why here" explanation, an "In general" explanation and its nutrition values, and the output ends with a "How to read this" guide that defines every term.

How to read the output:

- **Predicted share:** the model's estimate of the fraction of farmed area that the crop usually occupies in places with similar conditions. It is not a yield, a profit or a chance of success. Crops are ranked by it, and crops below 0.02 are not listed.
- **Warnings:** checks against FAO EcoCrop limits for temperature, rainfall and soil pH. They never change the ranking.
- **Why here:** what pushed the crop's score up or down at this location, compared with an average place in the region, in words (strongly, moderately, slightly). These are patterns the model learned, not proven causes.
- **In general:** how the crop's model works across the whole region. It is the same for every location.
- **Also well suited:** rarer crops whose predicted share is at least twice their typical regional share. Not validated, and shown apart from the ranking.

A location inside the study grid carries a caveat: the shipped models were fitted on it, so the ranking partly reflects the training data. Validated skill refers to out-of-fold predictions. Overrides remove the caveat, but they are what-ifs: the five rainfall totals move together and other correlated features (soil moisture, water deficit) stay fixed.


## Study area and grid

Nine countries: Senegal, Gambia, Mauritania, Mali, Burkina Faso, Niger, Nigeria, Chad and Cameroon. The study grid has about 301,000 cells of roughly 2 km. A cell is kept if at least 5% of it is cropland (ESA WorldCover) and its aridity index (precipitation divided by potential evapotranspiration, 1991 to 2020) is below 0.65, so the grid covers dryland cropland and not the full territory of each country. Grid cells lie between about 7.6 and 18.0 degrees north and between 17.5 degrees west and 23.0 degrees east.

## Pipeline

Each notebook has a header listing its inputs, method and outputs. Run them in order in Google Colab.

| Notebook | Content | Output | 
|---|---|---|
| `01_study_area_grid` | Boundaries, cropland and aridity masks, 2 km grid | grid, state boundaries | 
| `02_climate_features` | CHIRPS, TerraClimate, ERA5-Land | 22 climate features | 
| `03_soil_terrain_features` | SoilGrids, SRTM, global soil salinity maps | 23 soil and terrain features, 5 salinity features | 
| `04_sentinel_features` | Sentinel-1, Sentinel-2, MODIS | 30 vegetation and radar features | 
| `05_labels` | SPAM 2020 crop labels | pixel labels, grid-to-pixel map | 
| `05b_ground_truth_cropharvest` | CropHarvest field points | validation points | 
| `05c_ground_truth_surveys` | Niger and Nigeria household surveys | validation sites | 
| `06_knowledge_extraction` | Crop requirement limits (FAO EcoCrop) and nutrition values (WAFCT 2019); extraction of the PDF tested against the Excel | requirement and nutrition tables, `knowledge.db` (SQLite) |
| `07_training_table` | Joins, pixel weights, spatial folds | training table | 
| `08_rf_baseline` | Multi-output random forest baseline with spatial cross-validation | out-of-fold predictions | 
| `09_lightgbm` | One LightGBM model per crop (environment features) | out-of-fold predictions, models | 
| `09b_field_validation` | Validation of both models against CropHarvest and the household surveys | results tables | 
| `10_suitability_scores` | FAO EcoCrop limits compared with SPAM and field data; widened sorghum rainfall maximum; EcoCrop used as warnings, not as a score | `ecocrop_flags.json` |
| `11_shap_explanability` | All-feature LightGBM test; SHAP by crop and feature family | SHAP tables, figures |
| `12_ranking_&_recommend` | Ranking rule, EcoCrop flags, SHAP reasons, nutrition card, `recommend()` | `grid_lookup.parquet`, ranking-rule results |

The `src/sahel_crop_recommender/` package contains the code behind notebook 12 as separate modules (flags, SHAP wording, nutrition query, ranking, overrides, the `Recommender` class and the command line), with tests in `tests/`.

Run `sahel-build-db` to rebuild `knowledge.db` from the notebook 06 outputs.

## Data

All inputs are public. Raw data are not included in this repository; see [docs/data_sources.md](docs/data_sources.md) for versions, licences, citations and how to obtain each source.

| Role | Sources |
|---|---|
| Features | CHIRPS, TerraClimate, ERA5-Land, SoilGrids 2.0, SRTM, global soil salinity maps (1986 to 2016), Sentinel-1, Sentinel-2, MODIS NDVI |
| Training labels | SPAM 2020 v2.2 (harvested area by crop, 5 arc-minute pixels) |
| Independent validation | CropHarvest field points; Nigeria GHS-Panel 2018-2019 and Niger EHCVM 2018-2019 household surveys |
| Crop knowledge | FAO EcoCrop (via the OpenCLIM/ecocrop v1.0 archive); FAO/INFOODS WAFCT 2019 (non-commercial share-alike licence) |

## Design decisions and findings

- **Labels are shares, not a single best crop.** In the SPAM pixels covered by the grid (about 21,000), six crops (sorghum, pearl millet, maize, cowpea, groundnut, rice) are the dominant crop in 82.8% of pixels. Sorghum and pearl millet each make up at least 5% of the harvested area in most pixels (82% and 69%). Training on "the dominant crop" would reproduce the six-crop problem, so each of 16 crops is labelled by its share of harvested area. Sugarcane, soybean, tomato and sweet potato are rare (fewer than about 520 pixels each).
- **Labels are coarser than the grid.** SPAM pixels are about 9 km and grid cells 2 km, so about 14 grid cells share each label. Rows are weighted by 1 divided by the number of cells in their pixel, and every cell of a pixel stays in the same cross-validation fold. For the same reason `recommend()` uses the mean of the features over the cell's SPAM pixel.
- **Spatial cross-validation.** Climate sources are 4 to 11 km resolution, so folds use blocks of 100 km, which are much larger than the coarsest source.
- **Vegetation features add nothing.** Sentinel and MODIS features partly reflect what is already grown (for example irrigated rice), so models were compared with and without them. Rank correlation changed by +0.002 on average, so the 51 environment features (climate, soil, terrain, salinity) are the main set.
- **Sentinel features are computed at 250 m.** A 10 m version exceeded Earth Engine's memory limits. The 250 m version was compared with a 100 m version on a 0.3 degree test square (289 grid cells), with correlations of 0.977 to 0.999 across the 20 features.
- **Independent validation data.** Field points from CropHarvest cover Burkina Faso, Senegal and Mali (5,972 usable points in 93 SPAM pixels). Household surveys add Niger (340 village clusters in 297 pixels) and Nigeria (1,183 households in 135 pixels). Statistics are computed per SPAM pixel, not per point.
- **Compute.** Earth Engine use for the whole feature pipeline was about 69 EECU-hours on the free non-commercial tier. 
- **Crop limits are priors, not filters.** FAO EcoCrop gives expert ranges for each crop. Several are clearly too narrow for the data (sorghum's absolute maximum rainfall of 700 mm is exceeded in parts of its SPAM distribution), so they were tested against observed distributions before use, not applied as hard cut-offs.
- **EcoCrop limits do not improve the models.** As multipliers of LightGBM or as scores on their own, EcoCrop reduced agreement with SPAM (0.675 to 0.58 to 0.61) and field AUC (0.66 to 0.64). The limits are therefore used only as feasibility flags with a stated reason, not as a ranking term. Rice in dry areas is the exception: the flag depends on irrigation, which the user supplies.
- **The ranking is the raw predicted share.** A relative score (predicted share divided by the crop's mean share) was tested and rejected as the ranking rule. On the household surveys, every step toward the relative score lowered the within-pixel AUC (Nigeria 0.862 to 0.519, with intervals below zero). On CropHarvest it helped rare crops (top-5 hit rate 0.195 to 0.437) but hurt common ones (0.951 to 0.737). The rule was fixed and not re-tuned on the same field data. Rarer crops at two or more times their typical share appear on a separate "also well suited" line, at most two, clearly marked as not validated.
- **Explanations are per location, in plain English.** The "Why here" line is built from the model's exact SHAP contributions at the chosen location (LightGBM's built-in contributions, so no extra dependency), grouped by feature family, and described in words relative to an average place in the region. The "In general" line gives the region-wide picture from notebook 11. Both are model associations, not causes.
- **Nutrition is kept separate from suitability.** Nutritional values are shown with each recommendation and never change the environmental ranking.
- **LLM extraction is measured, not trusted.** On 14 foods (560 values) scored against the official Excel, the rule-based parser was correct on 99.4% of the values it handled; the Gemini model was correct on 94.7% of the 19 values the parser declined. The nutrition values in the database come from the Excel.
- **Model blending was considered and not done.** Stacking the random forest and LightGBM was considered and not done: the models are indistinguishable on field data, and a blend would require shipping the 53.9 MB forest.
- **No app.** The release is the code, the notebooks, the models (GitHub Release), a command-line tool and a Colab demo.

## Results

### Data and knowledge base

| Component | Result |
|---|---|
| Grid | 301,142 cells of about 2 km in nine countries (cropland at least 5%, aridity index below 0.65) |
| Features | 81 in six groups: climate 23, soil 18, terrain 5, salinity 5, Sentinel 26, MODIS 4. The 51 environment features are used for the models |
| Labels | SPAM 2020 v2.2: 21,128 pixels, 16 crops. Six crops dominate 82.8% of pixels, so labels are shares, not a single best crop |
| Sentinel resolution check | 250 m features agree with a 100 m version (correlation 0.977 to 0.999 across 20 features) |
| Field validation data | CropHarvest 93 pixels (Burkina Faso, Mali, Senegal); Niger 297 pixels; Nigeria 135 pixels |
| EcoCrop | 16 of 16 crops matched by exact species name; temperature, rainfall and pH limits in order for every crop |
| Nutrition (WAFCT 2019) | 14 crops mapped to raw-commodity entries; cotton and sugarcane have no food entry |
| PDF extraction test (560 values) | Rule-based parser handled 96.6% and was correct on 99.4% of those; Gemini was correct on 94.7% of the 19 values the parser declined; hybrid 99.3%. Database values come from the Excel |
| Compute | About 69 EECU-hours of Earth Engine for the whole feature pipeline (free non-commercial tier) |

### Models and validation

All scores are out of fold under spatial cross-validation (100 km blocks, 5 folds). Agreement with SPAM is a weak test, because SPAM is itself modelled. The field checks are the independent ones.

| Method | Mean rank correlation | Top-5 overlap | Top-1 match |
|---|---|---|---|
| Global mean share | -0.054 | 0.733 | 0.311 |
| Country mean share | 0.454 | 0.718 | 0.364 |
| Random forest, environment only | 0.644 | 0.789 | 0.591 |
| LightGBM per crop, environment only | 0.675 | 0.794 | 0.590 |
| LightGBM per crop, all 81 features | 0.677 | 0.795 | 0.591 |

- **LightGBM beats the baselines on rank correlation** (0.675 against 0.454 for the country mean) and is better than the random forest for 12 of 16 crops. Top-5 overlap barely separates the methods: a constant guess of the five most common crops already scores 0.73. The models are also much smaller (7.8 MB against 53.9 MB).
- **Sentinel and MODIS features add nothing.** Rank correlation changes by +0.002 on average, so the 51 environment features are used.

**Field validation.** Presence AUC against household surveys (Niger 297 pixels, Nigeria 135) is 0.674 for the random forest and 0.658 for LightGBM, with the bootstrap interval above 0.5 for 13 and 12 of 18 crop-countries. The two models are statistically indistinguishable. Skill is clear for sorghum, cowpea, groundnut, cassava and sesame in Niger and for pearl millet, soybean, maize, groundnut and rice in Nigeria. Skill is not demonstrated for Niger maize and onion, or Nigeria cassava, sesame and onion. Yams, cotton, tomato, sweet potato and sugarcane have too few or no sites. Survey AUC by crop, with bootstrap intervals: see [docs/figures/](docs/figures/README.md).

**CropHarvest (Burkina Faso, Mali, Senegal).** The observed crop is in the model's top 5 for 76.5% of pixel-crop pairs (chance 31%), but the country mean scores 79.9%, so the models add nothing beyond country patterns there. Rice is poorly placed by every model. Hit rates by model and group: see [docs/figures/](docs/figures/README.md).

**Negative result: EcoCrop limits.** Used as a score or multiplier, they lowered agreement with SPAM (0.675 to 0.58-0.61) and survey AUC (0.658 to about 0.64). They are therefore used only as feasibility flags. Sorghum's rainfall maximum is widened to 1,170 mm, and rice carries an irrigation-dependence warning.

**Ranking rule (notebook 12).** The ranking uses the raw predicted share. Moving toward the relative score lowered within-pixel presence AUC on the Nigerian survey from 0.862 to 0.519, and on CropHarvest raised the top-5 hit rate for less common crops (0.195 to 0.437) while lowering it for the five most common (0.951 to 0.737). The relative score is used only for the unvalidated "also well suited" line.

**In-grid behaviour.** Inside the study grid the shipped models, fitted on all pixels, partly reproduce SPAM. At Bobo-Dioulasso, SPAM gives sesame a share of 1.0, the out-of-fold prediction is 0.05 and the final model gives 0.41. Every in-grid recommendation therefore carries a caveat, and the validated skill figures above refer to out-of-fold predictions.

**Explanations (SHAP).** Across the region, climate carries the largest share of mean |SHAP| for every crop (37% to 77%), then soil (15% to 47%), terrain (4% to 14%) and salinity (under 4% for 15 of 16 crops). The sign of solar radiation flips between crops, which shows it acts as a north-south gradient and not as a crop requirement, so the per-location explanation adds a note whenever sunshine or elevation is named. Explanations are model associations, not causes. Feature-family heatmap: see [docs/figures/](docs/figures/README.md). Reliability per crop is in the [model card](docs/MODEL_CARD.md).


## Limitations

- SPAM is a modelled product that downscales subnational statistics, using Global Agro-Ecological Zones (version 4) among its inputs, so part of the label signal may reflect that suitability model. The field validation data are the independent check.
- Validation coverage is uneven. Burkina Faso, Mali and Senegal are validated only with CropHarvest points; Niger and Nigeria only with surveys; Chad, Cameroon, Mauritania and Gambia have none. Yams cannot be validated because the households growing them are 43 km or more from the dryland grid. Cotton, tomato, sweet potato and sugarcane have few sites.
- Observation years differ: Niger crops are from the 2017/18 campaign, Nigeria from 2018, CropHarvest points from 2017 to 2022, SPAM from 2019 to 2021.
- Survey locations are anonymised (Niger village points) or offset (Nigeria household coordinates), so observed crops are compared with model output near a site, not at an exact cell.
- The global soil salinity maps are modelled, with a reported accuracy of 67 to 70%, and show little salinity in most of the Sahel.
- Date palm is not a SPAM crop and is not covered by the labels.
- About 0.26% of grid cells fall in a SPAM pixel with no data and have no label.
- Recommendations are model outputs and not a substitute for local agronomic advice.
- Inside the study grid the shipped models partly reproduce SPAM, so in-grid output is not an independent prediction (see Results).
- Overrides are what-ifs. The five rainfall totals move together, but soil moisture, water deficit and other correlated features stay fixed, so the model sees a combination it was never trained on.
- EcoCrop assumes rain-fed cultivation, so crops grown under irrigation or in floodplains (notably rice, onion and tomato) are under-represented by its rainfall limits.
- The nutrition table covers 14 crops; cotton and sugarcane have no food entry in WAFCT, and some components are missing for yams and soybean. Missing values are shown as "no data", never as zero.
- WAFCT values are for the raw or dry product, not as eaten. Three rows disagree between the PDF and the Excel for alpha-linolenic acid; the Excel is used.
- EcoCrop ranges are global expert priors. Several are too narrow for the Sahel (sorghum rainfall maximum, rice rainfall minimum), and the flags inherit that. Rice flags depend on a water-access input that the training data do not measure.

## Reproducing the pipeline

1. Open the notebooks in Google Colab, in order (see the table above).
2. Create a Google Earth Engine account for non-commercial use and a Cloud project, and set `PROJECT_ID` at the top of the notebooks that use Earth Engine (01 to 04). Add a Gemini API key as a Colab secret (notebook 06 only).
3. Keep intermediate files in Google Drive under `crop_project/`. Raw downloads go in `crop_project/raw/`, in the folders named in notebooks 05, 05b and 05c.
4. Download the SPAM, CropHarvest and survey files yourself (see [docs/data_sources.md](docs/data_sources.md)). The household surveys require a free World Bank Microdata Library account and acceptance of their terms of use.
5. Run notebook 06 to build `knowledge.db` (SQLite). The schema is in `docs/schema.sql`. The database itself is not committed: the FAO sources carry licences that restrict redistribution.
6. Run notebooks 07 to 12. Then run `scripts/export_reference_data.py` to write the small reference files in `data/` (`reference.json`, `training_config.json`, `ecocrop_flags.json`). The lookup file and the model files are published as GitHub Release assets and are not committed.

Intermediate files produced: `grid`, `climate`, `soil_terrain`, `salinity`, `sentinel`, `labels_pixel`, `grid_pixel_map` and `training_table` (all parquet).

Tests: `pytest` runs without any Drive data, using small fixtures and fake models.

## Repository layout

```
crop-recommender-sahel/
├── .github/workflows
├── data/        small reference files: states.geojson, training_config.json, ecocrop_flags.json, reference.json
├── docs/        data sources and licences, schema.sql, model card, figures
├── models/      Release downloads (grid_lookup.parquet, lgb_env_models/, optional knowledge.db); not tracked by Git
├── notebooks/   01 to 12, run in order
├── scripts/     export_reference_data.py
├── src/         sahel_crop_recommender package and the sahel-recommend command
├── tests/       pytest checks
├── .gitignore
├── LICENSE
├── README.md
├── pyproject.toml
└── requirements.txt
```

## Licence, citation and acknowledgements

- **Code:** released under the MIT licence (see [LICENSE](LICENSE)).
- **Data:** not included in this repository. Each data source keeps its own licence and terms, which may restrict reuse, sharing or commercial use (for example, the FAO/INFOODS WAFCT tables are CC BY-NC-SA 3.0 IGO, and CropHarvest is CC BY-SA 4.0). Anyone using derived data must follow those terms. The sources, versions, citations and licences are listed in [docs/data_sources.md](docs/data_sources.md).
- **Models and derived files:** the models, the lookup file and `reference.json` are derived from SPAM and CropHarvest and are released under CC BY-SA 4.0. `data/states.geojson` is derived from FAO GAUL and stays under CC BY-NC-SA 4.0. Nutrition data (WAFCT) and `knowledge.db` are not redistributed. Details are in [docs/data_sources.md](docs/data_sources.md).
- **Citing this work:** Abdulkadir Omobolarin Yusuf, *Sahel Crop Recommender*, GitHub, 2026, https://github.com/Abdulkadir03/Crop-Recommender-for-Sahel-Region.git.

Contains modified Copernicus Sentinel data (2019 to 2023).


## Author: **Abdulkadir Omobolarin Yusuf**

