
from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify, flash
import os, pandas as pd, json, io, traceback
from backend.data_pipeline import DataPipeline
from backend.forecast import ForecastEngine
from backend.plot_helpers import prepare_dashboard_json
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = 'data'
ALLOWED_EXT = {'csv','xlsx','xls'}

app = Flask(__name__)
app.secret_key = 'dev-key-please-change'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Keep loaded pipeline and forecast engine in-memory per run
pipeline = DataPipeline(os.path.join(UPLOAD_FOLDER, 'uploaded_car_sales.csv'))
fe = ForecastEngine(pipeline)

@app.route('/')
def index():
    # show dashboard
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    try:
        f = request.files.get('file')
        if not f:
            flash('No file provided', 'error')
            return redirect(url_for('index'))
        filename = secure_filename(f.filename)
        ext = filename.rsplit('.',1)[-1].lower()
        if ext not in ALLOWED_EXT:
            flash('Unsupported file type', 'error')
            return redirect(url_for('index'))
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], 'uploaded_car_sales.'+ext)
        f.save(save_path)
        # re-init pipeline with new file
        pipeline.load_dataset(save_path)
        pipeline.clean_and_store()
        # rebuild forecast engine
        global fe
        fe = ForecastEngine(pipeline)
        flash('Dataset uploaded and cleaned successfully', 'success')
    except Exception as e:
        traceback.print_exc()
        flash('Upload failed: '+str(e), 'error')
    return redirect(url_for('index'))

@app.route('/api/preview')
def preview():
    df = pipeline.get_preview(50)
    return jsonify({'columns': list(df.columns),'data': df.to_dict(orient='records')})

@app.route('/api/dashboard')
def api_dashboard():
    # returns all charts and KPI data in JSON for JS to render with Plotly
    year = request.args.get('year')
    brand = request.args.get('brand')
    model = request.args.get('model')
    data = prepare_dashboard_json(pipeline, year, brand, model)
    return jsonify(data)

@app.route('/api/forecast', methods=['POST'])
def api_forecast():
    payload = request.get_json() or {}
    horizon = int(payload.get('horizon', 12))
    models = payload.get('models', ['linear','rf'])
    try:
        result = fe.run_forecast(horizon=horizon, models=models)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/cleaned')
def download_cleaned():
    path = pipeline.cleaned_path
    return send_file(path, as_attachment=True, download_name='cleaned_dataset.csv')

@app.route('/download/predictions/<model_name>')
def download_predictions(model_name):
    df = fe.last_predictions.get(model_name)
    if df is None:
        return ('No predictions for model', 404)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return send_file(io.BytesIO(buf.getvalue().encode('utf-8')), as_attachment=True, download_name=f'predictions_{model_name}.csv', mimetype='text/csv')

if __name__ == '__main__':
    # Ensure data folder exists and initial cleaning executed
    try:
        pipeline.clean_and_store()
    except Exception as e:
        print('Initial pipeline cleaning failed:', e)
    app.run(debug=True)
