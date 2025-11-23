
import pandas as pd, os, numpy as np
from dateutil import parser

class DataPipeline:
    def __init__(self, path):
        self.path = path
        self.cleaned_path = os.path.join(os.path.dirname(path),'cleaned_car_sales.csv')
        self.df = None
        if os.path.exists(path):
            self.load_dataset(path)

    def load_dataset(self, path=None):
        if path:
            self.path = path
        if self.path.lower().endswith(('.xls','.xlsx')):
            df = pd.read_excel(self.path)
        else:
            df = pd.read_csv(self.path, low_memory=False)
        self.raw = df.copy()
        # basic sanitization
        self.df = df.copy()
        return self.df

    def detect_date_col(self):
        # common names
        candidates = [c for c in self.df.columns if 'date' in c.lower() or 'month' in c.lower()]
        if candidates:
            return candidates[0]
        # try to find datetime-like by sampling
        for c in self.df.columns:
            try:
                pd.to_datetime(self.df[c].dropna().iloc[:10])
                return c
            except Exception:
                continue
        return None

    def detect_sales_col(self):
        candidates = [c for c in self.df.columns if any(k in c.lower() for k in ['sale','unit','units','quantity','volume','sold'])]
        if candidates:
            return candidates[0]
        # fallback numeric column with largest sum
        numeric = self.df.select_dtypes(include='number').sum().sort_values(ascending=False)
        if not numeric.empty:
            return numeric.index[0]
        return None

    def detect_brand_model(self):
        brand = None; model = None
        for c in self.df.columns:
            if any(k in c.lower() for k in ['brand','make','manufacturer']):
                brand = c
            if any(k in c.lower() for k in ['model','variant']):
                model = c
        return brand, model

    def clean_and_store(self):
        df = self.df.copy()
        # Drop duplicates
        df = df.drop_duplicates().reset_index(drop=True)
        # Detect columns
        date_col = self.detect_date_col()
        sales_col = self.detect_sales_col()
        brand_col, model_col = self.detect_brand_model()
        # parse date
        if date_col:
            try:
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            except Exception:
                df[date_col] = pd.to_datetime(df[date_col].astype(str), errors='coerce')
        # coerce numeric sales
        if sales_col:
            df[sales_col] = pd.to_numeric(df[sales_col], errors='coerce')
        # drop rows missing date or sales (after coercion)
        if date_col and sales_col:
            df = df.dropna(subset=[date_col, sales_col])
        # standardize column names
        mapping = {}
        if date_col: mapping[date_col] = 'date'
        if sales_col: mapping[sales_col] = 'units_sold'
        if brand_col: mapping[brand_col] = 'brand'
        if model_col: mapping[model_col] = 'model'
        df = df.rename(columns=mapping)
        # ensure date is datetime, set day if missing
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        # create year, month
        if 'date' in df.columns:
            df['year'] = df['date'].dt.year
            df['month'] = df['date'].dt.month
            df['month_name'] = df['date'].dt.strftime('%b')
        # fill brand/model missing with unknown
        if 'brand' in df.columns:
            df['brand'] = df['brand'].fillna('Unknown')
        if 'model' in df.columns:
            df['model'] = df['model'].fillna('Unknown')
        self.df = df.reset_index(drop=True)
        # save cleaned csv
        self.df.to_csv(self.cleaned_path, index=False)
        return self.df

    def get_preview(self, n=50):
        if self.df is None:
            self.clean_and_store()
        return self.df.head(n)
