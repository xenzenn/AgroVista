<img width="2135" height="737" alt="a52fdeea-f640-4d00-b9fe-e32cf7f4d58f" src="https://github.com/user-attachments/assets/d516e4b5-6413-4cde-bc28-751af1d6f58e" />

# 🌱 AgroVista
### Agro-Food Commodity Price Visualisation and Prediction Dashboard

**Turning agro-food commodity data into meaningful insights through Big Data Analytics, Machine Learning and Interactive Visualisation.**

---

## 📌 About the Project

AgroVista is a web-based dashboard developed to visualise and predict agro-food commodity prices in Malaysia.

The project integrates Big Data processing and Machine Learning techniques to analyse historical commodity price records and generate seven-day price forecasts at state and premise levels.

It also provides interactive visualisations, price comparison and grocery basket cost estimation to help users explore market trends and make more informed purchasing decisions.

## 🎯 Project Objectives

1. To identify and analyse relevant agro-food commodity datasets.
2. To develop an interactive dashboard for agro-food commodity price visualisation and prediction using Machine Learning techniques.
3. To evaluate the predictive performance of Machine Learning models and the usability of the developed dashboard.

## ✨ Key Features

### 1. Market Overview
- Explore historical agro-food commodity price information.
- View market reporting coverage and summary indicators.
- Filter market information by Malaysia or individual states.

### 2. Price Analysis & Forecast
- Visualise historical commodity price trends.
- Generate seven-day commodity price forecasts.
- Analyse prices at state and premise levels.
- Compare historical prices with predicted prices.
- Explore supporting information such as weather conditions, Food CPI and selected festival dates.
- View buying timing guidance and estimated potential savings.

### 3. Basket Comparison
- Build grocery baskets using individual commodities or selected menu ingredients.
- Adjust item quantities and select forecast dates.
- Set an optional grocery budget.
- Compare estimated basket costs across eligible retail premises.

### 4. Responsive Dashboard
- Interactive charts and data visualisations.
- Desktop and mobile layouts.
- Easy navigation between analytical pages.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Big Data Processing | Apache Spark (PySpark) |
| Data Manipulation | Pandas |
| Data Storage | DuckDB, Parquet |
| Machine Learning | Scikit-learn, LightGBM |
| Data Visualisation | Plotly |
| Dashboard Framework | Streamlit |
| Data Acquisition | Python Scripts, APIs |
| Version Control | GitHub |
| Workflow Automation | GitHub Actions |
| Deployment | Streamlit Community Cloud |

## 📊 Data Sources

The project integrates multiple datasets to support price analysis, forecasting and basket comparison.

| Dataset | Source |
|---|---|
| PriceCatcher Transactions | Malaysia Open Data Portal (data.gov.my) |
| Item and Premise Lookup | data.gov.my |
| Food Consumer Price Index (Food CPI) | Department of Statistics Malaysia (DOSM) |
| Historical Weather | Open-Meteo Historical Weather API |
| Public Holidays | Python holidays package |
| Menu Catalogue | Manually compiled using recipe references |

## 🏗️ System Architecture

AgroVista adopts a six-layer Big Data architecture.

```mermaid
flowchart TD
    A["Data Sources"] --> B["Data Ingestion"]
    B --> C["Data Processing"]
    C --> D["Data Storage"]
    D --> E["Predictive Analytics"]
    E --> F["Data Visualisation"]

    A1["PriceCatcher, Weather, Food CPI, Holidays"] --> A
    B1["Python Scripts and APIs"] --> B
    C1["Apache Spark (PySpark)"] --> C
    D1["DuckDB and Parquet"] --> D
    E1["Linear Regression, Random Forest, LightGBM"] --> E
    F1["Streamlit and Plotly"] --> F
```

## 🔄 Data Processing Workflow

The project follows the CRISP-DM methodology.

1. **Business Understanding** – Identify the problem, objectives and system requirements.
2. **Data Understanding** – Collect and explore relevant datasets.
3. **Data Preparation** – Clean, integrate, aggregate and transform data using PySpark.
4. **Modelling** – Develop and train Machine Learning forecasting models.
5. **Evaluation** – Assess model performance and dashboard usability.
6. **Deployment** – Develop and deploy the interactive dashboard.

## 🤖 Machine Learning Methodology

Three regression models are implemented and evaluated for agro-food commodity price forecasting.

| Model | Role |
|---|---|
| Linear Regression | Baseline Model |
| Random Forest | Candidate Model |
| LightGBM | Candidate Model |

**Forecasting Approach:**
- Direct multi-horizon forecasting.
- Separate model training for each forecast horizon.
- Seven-day price forecasting at state and premise levels.
- Forecast configuration selection using weighted validation MAE.

**Evaluation Metrics:**
- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Coefficient of Determination (R²)

## 🖥️ Dashboard Preview

The dashboard consists of four main pages.

### Home Page
<img width="1913" height="947" alt="Screenshot 2026-12-12 181045" src="https://github.com/user-attachments/assets/88fc7f43-32b1-433d-8d3f-44213b1b3007" />
### Market Overview
<img width="1620" height="838" alt="Screenshot 2026-12-12 181109" src="https://github.com/user-attachments/assets/57a0a4f2-95e5-4c2a-9bbe-0825edba6a09" />

### Price Analysis & Forecast
<img width="1639" height="908" alt="Screenshot 2026-12-12 181126" src="https://github.com/user-attachments/assets/a49675ee-8098-4b0d-9f3a-c2fd38224725" />

### Basket Comparison
<img width="887" height="753" alt="Screenshot 2026-12-12 181407" src="https://github.com/user-attachments/assets/ce327971-f30d-46f6-b8d4-4b5220d22ac4" />

## 📈 Project Evaluation

AgroVista incorporates two evaluation components:

**Machine Learning Evaluation**

Predictive performance is assessed using MAE, RMSE and R² to compare predicted commodity prices against observed prices.

**Dashboard Usability Evaluation**

The System Usability Scale (SUS) is used to assess users' perceived usability of the developed dashboard.

## 🚀 Deployment

The dashboard is deployed through Streamlit Community Cloud.

GitHub is used for source code management and automated data-update workflows through GitHub Actions.

## 🌐 Live Dashboard

Explore the AgroVista interactive dashboard through the link below:

🚀 [**Launch AgroVista Dashboard**](https://agrovistaa.streamlit.app)

AgroVista is deployed as a web-based application using Streamlit, allowing users to explore agro-food commodity prices, seven-day predictions and grocery basket comparisons through an interactive interface.

## 🎓 Project Information

| Details | Information |
|---|---|
| Project | AgroVista |
| Project Type | Final Year Project |
| Programme | Bachelor of Information Technology (Hons.) |
| Specialisation | Big Data |
| Institution | Universiti Teknologi MARA (UiTM) |
| Project Area | Big Data Analytics, Machine Learning and Data Visualisation |

## 🙌 Acknowledgements

Special appreciation to our project supervisor, expert reviewers and everyone who provided guidance and feedback throughout the development of AgroVista.

We also acknowledge the public data sources and supporting resources used in this project.

---

**AgroVista — Turning Data into Meaningful Insights. 🌱**
