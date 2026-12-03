# Data sources, licences and citations

Raw data are not redistributed in this repository. Each source has its own terms.

## 1. Environmental and satellite data (via Google Earth Engine)

| Dataset | Earth Engine ID / version | Used for | Licence | 
|---|---|---|---|
| FAO GAUL | `FAO/GAUL/2015/level1`, downloaded `16/10/2026` | State and province boundaries, state labels | CC BY-NC-SA 4.0 | 
| ESA WorldCover | `ESA/WorldCover/v200` (2021) | Cropland fraction used for the grid mask | CC BY 4.0 | 
| CHIRPS | `UCSB-CHG/CHIRPS/PENTAD` | Rainfall features | Public domain / CC0-style waiver | 
| TerraClimate | `IDAHO_EPSCOR/TERRACLIMATE` | Aridity index, temperature, water balance | CC0 / public domain | 
| ERA5-Land | `ECMWF/ERA5_LAND/MONTHLY_AGGR` | Temperature, soil water, precipitation | Copernicus licence | 
| SoilGrids 250 m v2.0 | `projects/soilgrids-isric/*_mean` | Soil properties | CC BY 4.0 | 
| SRTM | `USGS/SRTMGL1_003` | Elevation, slope, aspect | Public domain (NASA) | 
| Global soil salinity maps, 1986 to 2016 | `projects/sat-io/open-datasets/global_soil_salinity` | Salinity indicators | CC BY 4.0 | 
| Sentinel-2 L2A (harmonized) | `COPERNICUS/S2_SR_HARMONIZED`, 2019 to 2023 | NDVI, NDWI, soil index | Copernicus open licence | 
| Cloud Score+ (Sentinel-2) | `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` | Cloud masking | CC BY 4.0 | 
| Sentinel-1 GRD | `COPERNICUS/S1_GRD`, 2019 to 2023 | Radar backscatter | Copernicus open licence | 
| MODIS Vegetation Indices | `MODIS/061/MOD13Q1`, 2001 to 2024 | NDVI trend features | NASA open data | 

## 2. Labels and validation data

| Dataset | Version / reference | Used for | Licence and terms | 
|---|---|---|---|
| SPAM 2020 | v2.2 (files named V2r2), IFPRI, doi:10.7910/DVN/SWPENT | Training labels (harvested area by crop) | CC BY-SA 4.0; adaptations must be shared under the same licence with attribution | 
| CropHarvest | Zenodo version v14 (published 4 Dec 2023), doi:10.5281/zenodo.10251170; accessed `23/10/2026` | Independent validation points | CC BY-SA 4.0; constituent/source datasets may carry additional terms | 
| Nigeria General Household Survey, Panel 2018-2019, Wave 4 | Ref. NGA_2018_GHSP-W4_v03_M | Independent validation (planted crops and household location) | World Bank Microdata Library terms of use ; accept terms before download and do not redistribute raw microdata | 
| Niger Harmonized Survey on Household Living Conditions (EHCVM) 2018-2019 | Ref. NER_2018_EHCVM_v02_M | Independent validation (crops per parcel and village location) | World Bank Microdata Library terms of use; accept terms before download and do not redistribute raw microdata | 


## 3. Crop knowledge (notebook 06)

| Dataset | Version / source | Used for | Licence and terms |
|---|---|---|---|
| FAO ECOCROP (data) | `EcoCrop_DB.csv` (2,568 rows, 55 columns), a snapshot of the FAO database (developed 1999, discontinued around 2015, now served through GAEZ). Retrieved via OpenCLIM/ecocrop v1.0 on 3 November 2026 | Crop limits for temperature, rainfall, soil pH and crop cycle, and soil classes (texture, drainage, fertility, salinity) | CC BY 4.0|
| OpenCLIM/ecocrop | v1.0, Zenodo, doi:10.5281/zenodo.10845193 | Source of the `EcoCrop_DB.csv` file only; its scoring code is not used | OGL-3.0|
| FAO/INFOODS WAFCT 2019 | PDF user guide with condensed table (556 pages) and Excel database (12 sheets); FAO Open Knowledge, handle 20.500.14283/ca7779b; accessed `3/11/2026` | Nutrient values per 100 g edible portion for 14 crops; the PDF is used to test extraction | CC BY-NC-SA 3.0 IGO. Derived nutrition tables carry the same licence and are not redistributed here |


## 4. Files derived by this project

| File | Where | Derived from | Licence and terms |
|---|---|---|---|
| `data/states.geojson` | repository | FAO GAUL (simplified) | CC BY-NC-SA 4.0 |
| `data/training_config.json` | repository | Project settings (feature names, crop list, fold settings) | MIT (contains no source data) |
| `data/reference.json` | repository | Mean crop share and SHAP summary tables from models trained on SPAM | CC BY-SA 4.0, attribute SPAM (IFPRI) |
| `data/ecocrop_flags.json` | repository | FAO EcoCrop limits for 16 crops (sorghum rainfall maximum widened) | CC BY 4.0 source data; GAEZ portal terms apply to portal-derived extracts |
| `lgb_env_models/*.txt` (16 LightGBM models) | GitHub Release | Trained on SPAM labels and environment features | CC BY-SA 4.0, attribute SPAM (IFPRI) |
| `grid_lookup.parquet` | GitHub Release | Feature means per grid cell from CHIRPS, TerraClimate, ERA5-Land, SoilGrids, SRTM and the salinity maps | Each source's own terms (section 1); attribute all of them |
| `knowledge.db` | not distributed | WAFCT 2019 nutrition values and EcoCrop limits | CC BY-NC-SA 3.0 IGO (WAFCT) and FAO terms (EcoCrop); built locally with notebook 06 |

The CC BY-SA 4.0 sources (SPAM, CropHarvest) and the CC BY-NC-SA 3.0 IGO source (WAFCT) are not compatible, so nutrition data are kept out of the files that derive from SPAM.

## 5. Citations

Datasets from the Earth Engine catalog:

- FAO. Global Administrative Unit Layers (GAUL), 2015. 
- Zanaga, D. et al. (2022). ESA WorldCover 10 m 2021 v200. Zenodo. doi:10.5281/zenodo.7254221. 
- Funk, C. et al. (2015). The climate hazards infrared precipitation with stations: a new environmental record for monitoring extremes. Scientific Data, 2, 150066. doi:10.1038/sdata.2015.66.
- Abatzoglou, J. T., Dobrowski, S. Z., Parks, S. A., Hegewisch, K. C. (2018). TerraClimate, a high-resolution global dataset of monthly climate and climatic water balance from 1958 to 2015. Scientific Data, 5, 170191. doi:10.1038/sdata.2017.191. 
- Munoz-Sabater, J. et al. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. Earth System Science Data, 13, 4349-4383. doi:10.5194/essd-13-4349-2021. 
- Poggio, L. et al. (2021). SoilGrids 2.0: producing soil information for the globe with quantified spatial uncertainty. SOIL, 7, 217-240. doi:10.5194/soil-7-217-2021. 
- Farr, T. G. et al. (2007). The Shuttle Radar Topography Mission. Reviews of Geophysics, 45, RG2004. doi:10.1029/2005RG000183. 
- Ivushkin, K. et al. (2019). Global mapping of soil salinity change. Remote Sensing of Environment, 231, 111260. doi:10.1016/j.rse.2019.111260.
- Pasquarella, V. J. et al. (2023). Comprehensive quality assessment of optical satellite imagery using weakly supervised video learning. CVPR Workshops. 
- Didan, K. (2021). MODIS/Terra Vegetation Indices 16-Day L3 Global 250m SIN Grid V061. NASA EOSDIS Land Processes DAAC. doi:10.5067/MODIS/MOD13Q1.061. 

Labels and validation data:

- International Food Policy Research Institute (IFPRI), 2025, "Global Spatially-Disaggregated Crop Production Statistics Data for 2020 Version 2.0.0", https://doi.org/10.7910/DVN/SWPENT, Harvard Dataverse, V2.
- Gabriel Tseng, Ivan Zvonkov, Catherine Nakalembe, & Hannah Kerner. (2023). CropHarvest Dataset (Version v14) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.10251170
- Nigeria National Bureau of Statistics. General Household Survey, Panel (GHS-Panel) 2018-2019. Ref. NGA_2018_GHSP-W4_v03_M. Dataset downloaded from www.microdata.worldbank.org on `27/10/2026`. National Bureau of Statistics (NBS). (2019). General Household Survey, Panel 2018-2019, Wave 4 [Dataset]. World Bank, Development Data Group. https://doi.org/10.48529/1HGW-DQ47
- WAEMU Commission, Harmonized Survey on Households Living Standards, Niger 2018-2019. Ref. NER_2018_EHCVM_v02_M. Dataset downloaded from www.microdata.worldbank.org on `27/10/2026`. Institut National de la Statistique (INS). (2022). Enquête Harmonisée sur le Conditions de Vie des Ménages 2018-2019 [Dataset]. World Bank, Development Data Group. https://doi.org/10.48529/GGAM-AX39

Crop knowledge:

- Food and Agriculture Organization of the United Nations (FAO). (n.d.). ECOCROP: the crop ecological requirements database [Data set]. Rome: FAO. File EcoCrop_DB.csv (2,568 rows) retrieved via OpenCLIM/ecocrop v1.0 (https://doi.org/10.5281/zenodo.10845193) on 3 November 2026.
- Brown, M. J., Redhead, J., Pywell, R., & Price, J. (2024). EcoCrop Climatic Crop Suitability Scoring (Version v1.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.10845193. 
- Vincent, A., Grande, F., Compaoré, E., Amponsah Annor, G., Addy, P.A.,
Aburime, L.C., Ahmed, D., Bih Loh, A.M., Dahdouh Cabia, S., Deflache, N.,
Dembélé, F.M., Dieudonné, B., Edwige, O.B., Ene-Obong, H.N., Fanou Fogny, N.,Ferreira, M., Omaghomi Jemide, J., Kouebou, P.C., Muller, C.,
Nájera Espinosa, S., Ouattara, F., Rittenschober, D., Schönfeldt, H.,
Stadlmayr, B., van Deventer, M., Razikou Yiagnigni, A. &
Charrondière, U.R. 2020. FAO/INFOODS Food Composition Table for Western Africa(2019): User Guide & Condensed Food Composition Table. Rome, FAO.
ISBN 978-92-5-132223-9. Available at https://openknowledge.fao.org/handle/20.500.14283/ca7779b (accessed 03/11/2026).


## 6. Attribution statements

### General project attribution
This project uses public environmental, satellite, soil, administrative-boundary and agricultural datasets.
Raw source data are not redistributed; see data_sources.md for licences, terms and citations.

### FAO GAUL / states.geojson
Source of Administrative boundaries: The Global Administrative Unit Layers (GAUL) dataset, implemented by FAO within the CountrySTAT and Agricultural Market Information System (AMIS) projects. Modified: simplified geometry (about 1 km tolerance) for Senegal, Gambia, Mauritania, Mali, Burkina Faso, Niger, Nigeria, Chad and Cameroon.


Administrative boundaries: © FAO Global Administrative Unit Layers (GAUL) 2015, licensed under CC BY-NC-SA 4.0. This product is a non-commercial derivative work shared under CC BY-NC-SA 4.0.

`data/states.geojson` keeps this licence (CC BY-NC-SA 4.0). It is not covered by the MIT licence that applies to the code.

### ESA WorldCover
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021)
processed by ESA WorldCover consortium.

### Copernicus Sentinel-1 and Sentinel-2
Contains modified Copernicus Sentinel data [2019–2023].

### ERA5-Land
Contains modified Copernicus Climate Change Service information [1991–2020].

### SoilGrids
Soil properties: ISRIC World Soil Information, SoilGrids 250 m v2.0, CC BY 4.0.

### Global soil salinity maps
Soil salinity indicators: Ivushkin et al. (2019), Global Soil Salinity Maps (1986–2016), CC BY 4.0.

### MODIS
MODIS vegetation-index data courtesy of the NASA EOSDIS Land Processes Distributed Active Archive Center (LP DAAC), USGS/Earth Resources Observation and Science (EROS) Center.

### Crop Knowledge 
EcoCrop data: © FAO. Obtained through the OpenCLIM/ecocrop repository
(Brown et al., 2024).
WAFCT: © FAO, 2020. Made available under the Creative Commons Attribution-NonCommercial-ShareAlike 3.0 IGO licence (CC BY-NC-SA 3.0 IGO). Nutrient values were compiled into a database for this project. This is an adaptation of an original work by FAO; its views are the responsibility of the author of the adaptation and are not endorsed by FAO. 

