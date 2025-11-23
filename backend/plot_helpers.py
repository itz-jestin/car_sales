
import pandas as pd, numpy as np
def prepare_dashboard_json(pipeline, year=None, brand=None, model=None):
    df = pipeline.df.copy()
    # apply filters
    if year:
        try:
            y = int(year)
            df = df[df['year']==y]
        except:
            pass
    if brand:
        df = df[df['brand']==brand]
    if model:
        df = df[df['model']==model]
    # KPIs
    total_sales = float(df['units_sold'].sum())
    highest_brand = df.groupby('brand')['units_sold'].sum().idxmax() if not df.empty else None
    highest_model = df.groupby('model')['units_sold'].sum().idxmax() if not df.empty else None
    year_sales = df.groupby('year')['units_sold'].sum().to_dict()
    avg_monthly = float(df.set_index('date').resample('M')['units_sold'].sum().mean()) if 'date' in df.columns else 0.0
    # monthly trend (last 36 months)
    monthly = df.set_index('date').resample('M')['units_sold'].sum().reset_index()
    monthly['month_str'] = monthly['date'].dt.strftime('%Y-%m')
    monthly_trend = {'x': monthly['month_str'].tolist(), 'y': monthly['units_sold'].tolist()}
    # brand market share
    brand_share = df.groupby('brand')['units_sold'].sum().reset_index().sort_values('units_sold', ascending=False)
    brand_share_data = {'labels': brand_share['brand'].tolist(), 'values': brand_share['units_sold'].tolist()}
    # top models
    top_models = df.groupby('model')['units_sold'].sum().reset_index().sort_values('units_sold', ascending=False).head(10)
    top_models_data = {'labels': top_models['model'].tolist(), 'values': top_models['units_sold'].tolist()}
    # model-wise trend: sum by model-month for top 5 models
    top5 = top_models['model'].tolist()[:5]
    model_trends = []
    for m in top5:
        tmp = df[df['model']==m].set_index('date').resample('M')['units_sold'].sum().reset_index()
        model_trends.append({'model': m, 'x': tmp['date'].dt.strftime('%Y-%m').tolist(), 'y': tmp['units_sold'].tolist()})
    return {
        'kpis': {
            'total_sales': total_sales,
            'highest_brand': highest_brand,
            'highest_model': highest_model,
            'avg_monthly': avg_monthly,
            'year_sales': year_sales
        },
        'monthly_trend': monthly_trend,
        'brand_share': brand_share_data,
        'top_models': top_models_data,
        'model_trends': model_trends
    }
