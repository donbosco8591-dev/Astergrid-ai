# Astergrid AI | Data Intelligence

### Transform raw data into actionable intelligence.

Astergrid AI is a local-first, AI-powered data analytics platform that combines data preparation, interactive visualization, natural language analytics, predictive machine learning, and explainable AI in a unified workspace.

## Why Astergrid AI?

Traditional analytics workflows often require multiple tools and technical expertise. Astergrid AI brings these capabilities together through an accessible interface, allowing users to explore datasets, ask business questions, train predictive models, and understand their results.

- Local AI processing without paid cloud AI APIs.
- Hybrid natural language query engine.
- Integrated data cleaning and interactive analytics.
- Automated machine learning model comparison.
- Explainable predictions and feature importance.
- Persistent datasets and locally saved models.

## Core Features

| Module | Capabilities |
|---|---|
| Dashboard | Dataset overview and quality indicators |
| Dataset Management | CSV and Excel upload, preview and persistence |
| Data Cleaning | Missing values, duplicates and outlier treatment |
| Data Analytics | Statistics, correlations, distributions, trends and filters |
| AI Assistant | Natural language questions and SQL-backed answers |
| Predictive Analytics | Regression, classification and model comparison |
| Explainable AI | Global feature importance and individual prediction explanations |
| Insights and Reports | Automated insights and downloadable PDF reports |
| Saved Models | Local model persistence and reuse |
| Settings | Custom accent colors, light and dark themes |

## System Architecture

```mermaid
flowchart TD
    A[React User Interface] --> B[FastAPI Backend]
    B --> C[Dataset Management]
    B --> D[Analytics and Cleaning]
    B --> E[Hybrid AI Engine]
    B --> F[Predictive ML Engine]
    B --> G[Insights and Reports]
    C --> H[Local Dataset Storage]
    E --> I[Deterministic Query Router]
    E --> J[Ollama Qwen 2.5]
    I --> K[Restricted SQLite Execution]
    J --> K
    F --> L[Scikit-learn Models]
    L --> M[Explainable AI]
    L --> N[Local Model Registry]
```

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Recharts, Lucide |
| Backend | Python, FastAPI, Uvicorn |
| Data Processing | Pandas, NumPy, SciPy |
| Local AI | Ollama, Qwen2.5:3b |
| Query Execution | SQLite |
| Machine Learning | Scikit-learn |
| Explainable AI | Permutation Importance, Reference-Based Sensitivity |
| Reporting | ReportLab, Matplotlib |
| Storage | Local filesystem and SQLite |
| Version Control | Git |

## Hybrid AI Architecture

The AI assistant uses deterministic query routing for supported analytical questions and a local language model for additional SQL generation.

Supported analytical operations include:

- Aggregations and record counts
- Category-based analysis
- Numeric comparisons
- Date-based analysis
- Ranking and mathematical queries

Generated SQL is executed through a restricted, read-only SQLite layer with execution limits.

AI-generated queries may require human verification.

## Machine Learning Methodology

The predictive analytics engine supports regression and classification.

- 80% development data and 20% held-out test data.
- Five-fold cross-validation within the development dataset.
- Preprocessing through machine learning pipelines.
- Model selection using cross-validation performance.
- Comparison against baseline estimators.
- Final evaluation on held-out test data.

Regression metrics include R-squared, MAE and RMSE.

Classification metrics include accuracy, precision, recall, macro F1 and confusion matrices.

Model performance depends on the dataset and problem being evaluated.

## Explainable AI

Astergrid AI provides two complementary explanation methods:

- Global explanations using permutation feature importance.
- Local explanations using reference-based feature sensitivity.

These explanations describe model behavior and should not be interpreted as causal relationships.

## Getting Started

### Prerequisites

- Python 3.12
- Node.js and npm
- Ollama
- Git

### Backend Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Local AI Setup

Install Ollama from https://ollama.com and download the model:

```bash
ollama pull qwen2.5:3b
```

Ensure the Ollama service is running.

### Start Backend

```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

### Start Frontend

Open another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL displayed by Vite.

### API Documentation

http://127.0.0.1:8000/docs

## Demo Datasets

Synthetic datasets are included for exploring platform capabilities:

- sample_sales_trend.csv
- sample_ml_sales.csv
- sample_ml_churn.csv

## Privacy and Security

Astergrid AI is designed for local execution. Uploaded datasets, generated model files and local security keys are excluded from version control.

The AI query engine uses restricted SQL execution. The platform is not currently intended for unauthenticated public deployment.

## Current Limitations

- Local AI performance depends on available hardware.
- Natural language queries are not guaranteed to be correct.
- Large datasets may require significant memory.
- Machine learning results depend on data quality.
- Time-series and group-aware validation require further development.
- Public multi-user deployment requires additional security controls.

## Future Scope

- Automated feature engineering
- Advanced forecasting
- Dataset comparison
- Enhanced natural language query verification
- Collaborative analytics workspaces
- Secure multi-user deployment

## Project Status

Version 2.0 — Local-first data intelligence platform.

Core functionality implemented. Release verification in progress.

## About

Developed as an independent AI, machine learning and full-stack data analytics project.
