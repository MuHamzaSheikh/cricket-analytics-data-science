# 🏏 Elite Cricket Analytics & Production Machine Learning System

An end-to-end, production-grade Cricket Analytics, Machine Learning & Live Scoring System built with Python, FastAPI, Scikit-Learn, PyArrow, and React.

---

## 🏗️ End-to-End Machine Learning Workflow

```
Historical Cricket Data (ODI, T20I, Test)
        ↓
Data Cleaning & Preprocessing
        ↓
Recent Form & Dynamic Feature Engineering (Zero Data-Leakage)
        ↓
Chronological Train / Validation / Test Splitting
        ↓
Automated Model Comparison (Logistic Regression, Random Forest, Gradient Boosting, HistGB)
        ↓
Probability Calibration (Platt Scaling / Sigmoid)
        ↓
Explainable AI (SHAP & Feature Importance Attributions)
        ↓
Match Outcome Prediction & Live In-Game Win Probability
        ↓
Model Monitoring, Data Drift Detection & Experiment Tracking
```

---

## ✨ System Features

### 1. 📈 Recent Form & Dynamic Feature Engineering
- **Player Recent Form**: Rolling averages (last 5, 10, 20 innings), strike rates, EWMA (Exponentially Weighted Moving Average), consistency scores, boundary percentages, and bowling economy.
- **Team Recent Form**: Win percentages over last 5/10 matches, winning & losing streaks, home vs away win rates.
- **Zero Data Leakage**: Enforces strict chronological filtering (`date < current_match_date`).

### 2. 🧪 Temporal Evaluation & Chronological Splitting
- Evaluated on **3,159 unseen chronological test matches**.
- Strict temporal sequence sorting prevents future data leakage into historical predictions.

### 3. 🤖 Automated Model Comparison Suite
Multiple machine learning algorithms are trained and evaluated side-by-side using fixed random seeds:

| Model Name | Accuracy | Precision | Recall | F1-Score | ROC-AUC | Brier Score |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Random Forest** ⭐ | **77.05%** | **74.95%** | **78.46%** | **0.7667** | **0.8586** | **0.1652** |
| **Hist Gradient Boosting** | 76.83% | 74.32% | 79.12% | 0.7664 | 0.8729 | 0.1450 |
| **Gradient Boosting** | 76.57% | 75.42% | 76.02% | 0.7572 | 0.8678 | 0.1477 |
| **Logistic Regression** | 75.82% | 69.64% | 88.08% | 0.7778 | 0.8745 | 0.1552 |

### 4. 🎯 Probability Calibration (Platt Scaling)
- Calibrates raw output probabilities using Sigmoid regression.
- Improved **Brier Score** from `0.1652` to `0.1571` and **Log Loss** from `0.508` to `0.4811`.

### 5. 🧠 Explainable AI (SHAP Analysis)
- **Global Feature Importance**: Identifies top predictors (`head_to_head_win_rate`: 24.43%, `year`: 10.57%, `team_win_pct_last_5`: 7.74%).
- **Individual Match Attribution**: Provides positive/negative feature impacts and natural language reasoning.

### 6. 🛡️ Model Monitoring & Data Drift Detection
- Performs Kolmogorov-Smirnov statistical two-sample tests across 22 feature distributions between reference (training) and production datasets.

### 7. ⚡ Live In-Game Win Probability & Live Scoreboard
- Real-time in-game win probability calculator based on target, current score, wickets, and required run rate (RRR).
- Interactive ball-by-ball scorer for outdoor/local cricket matches with persistent scorecard storage.

---

## 📁 Repository Structure

```
cricket-analytics-data-science/
├── data/                       # Dataset sources & processed outputs
├── models/                     # Trained ML models & experiment runs
├── src/
│   ├── data_processing/        # Data loader & cleaning utilities
│   ├── features/               # Recent form & feature engineering
│   ├── training/               # Model comparison, evaluation, calibration
│   ├── explainability/         # SHAP analysis & natural language explanations
│   ├── monitoring/             # KS-test data drift detection
│   ├── experiments/            # Experiment tracker & artifact registry
│   └── prediction/             # Pre-match & Live in-game prediction engines
├── tests/                      # Automated unit test suite (8 tests)
├── frontend/                   # React + Vite Web UI
├── api.py                      # FastAPI Web Server
├── cricket.py                  # Core Analytics Engine
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

---

## 🚀 Running the Project

### 1. Install Dependencies
```bash
pip install -r requirements.txt fastapi uvicorn
```

### 2. Run Complete ML Pipeline Training & Evaluation
```bash
python src/training/train.py
```

### 3. Run Automated Unit Test Suite
```bash
python -m unittest discover -s tests
```

### 4. Launch Full Application (Backend + Web UI)
```bash
# Option A: One-click launcher (Windows)
start_app.bat

# Option B: Manual launcher
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload
cd frontend && npm install && npm run dev
```

- **Frontend Application**: `http://localhost:5173`
- **FastAPI Documentation**: `http://127.0.0.1:8000/docs`
