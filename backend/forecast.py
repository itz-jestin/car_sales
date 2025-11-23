
import pandas as pd, numpy as np, os
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error
from joblib import dump, load
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class ForecastEngine:
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.models = {}
        self.last_predictions = {}
        # load cleaned df if available
        if self.pipeline.df is None:
            self.pipeline.clean_and_store()
        self.monthly = None
        self.prepare_monthly_series()

    def prepare_monthly_series(self):
        df = self.pipeline.df.copy()
        if 'date' not in df.columns or 'units_sold' not in df.columns:
            # attempt to aggregate heuristically
            numeric_cols = df.select_dtypes(include='number').columns.tolist()
            if numeric_cols:
                df = df.rename(columns={numeric_cols[0]:'units_sold'})
            else:
                raise Exception('No numeric sales column found.')
        # ensure date
        df['date'] = pd.to_datetime(df['date'])
        # aggregate monthly
        monthly = df.set_index('date').resample('MS').sum(numeric_only=True)['units_sold'].fillna(0).to_frame()
        monthly = monthly.rename(columns={'units_sold':'sales'})
        monthly = monthly.reset_index()
        monthly['ds'] = monthly['date']
        monthly['y'] = monthly['sales']
        self.monthly = monthly

    def feature_engineer(self, df):
        # simple temporal features
        X = pd.DataFrame()
        X['month'] = df['ds'].dt.month
        X['year'] = df['ds'].dt.year
        X['month_sin'] = np.sin(2*np.pi*X['month']/12)
        X['month_cos'] = np.cos(2*np.pi*X['month']/12)
        return X

    def run_forecast(self, horizon=12, models=['linear','rf']):
        monthly = self.monthly.copy()
        # baseline train on all available months
        X = self.feature_engineer(monthly)
        y = monthly['y'].values
        results = {}
        for m in models:
            if m == 'linear':
                mod = LinearRegression()
            elif m == 'rf':
                mod = RandomForestRegressor(n_estimators=200, random_state=42)
            else:
                continue
            mod.fit(X, y)
            self.models[m] = mod
            # create future dataframe
            last = monthly['ds'].max()
            future = pd.date_range(start=last + pd.offsets.MonthBegin(1), periods=horizon, freq='MS')
            fdf = pd.DataFrame({'ds': future})
            Xf = self.feature_engineer(fdf)
            preds = mod.predict(Xf)
            out = pd.DataFrame({'date': future, 'predicted_sales': preds})
            # store predictions
            self.last_predictions[m] = out
            # compute simple backtest metric on training set (train predictions)
            train_pred = mod.predict(X)
            rmse = mean_squared_error(y, train_pred, squared=False)
            mae = mean_absolute_error(y, train_pred)
            results[m] = {'rmse': float(rmse), 'mae': float(mae), 'predictions': out.to_dict(orient='records')}
        # best model by RMSE
        best = sorted(results.items(), key=lambda kv: kv[1]['rmse'])[0][0] if results else None
        return {'models': results, 'best_model': best}
