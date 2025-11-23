
# Car Sales Forecasting & Analysis Web Application

This project is a self-contained Flask web app that allows users to upload a car sales CSV/Excel file, automatically cleans and processes it, provides interactive Plotly visualizations, generates KPIs & insights, and trains multiple ML models (Linear Regression & Random Forest) to forecast the next 6-12 months of sales.

**How to run**:
1. Create a virtual environment and install requirements:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   python app.py
   ```
3. Open http://127.0.0.1:5000 in your browser.

The app will by default use the dataset you upload. A pre-uploaded dataset (the file you provided) is copied into the `data/` folder so the app can start with it if you want.

Files of interest:
- `app.py` — Flask application entrypoint (run this file).
- `backend/` — helper modules for cleaning, forecasting and plotting.
- `templates/` and `static/` — frontend files (HTML/CSS/JS).

Notes: The app uses heuristic column detection (looks for date, sales/units, brand, model columns). It will work for many common car-sales datasets. If your dataset has unusual column names, open `backend/column_mapper.py` to adjust mappings.
