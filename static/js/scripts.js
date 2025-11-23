
document.addEventListener('DOMContentLoaded', function(){
  // preloader
  setTimeout(()=>document.getElementById('preloader').style.display='none', 800);

  // nav
  document.querySelectorAll('.nav-link').forEach(a=>a.addEventListener('click', (e)=>{
    e.preventDefault();
    document.querySelectorAll('.nav-link').forEach(n=>n.classList.remove('active'));
    a.classList.add('active');
    let p = a.getAttribute('data-page');
    document.querySelectorAll('.page').forEach(pg=>pg.classList.remove('page-active'));
    document.getElementById('page-'+p).classList.add('page-active');
    loadPage(p);
  }));

  // theme toggle
  const toggle = document.getElementById('toggleTheme');
  toggle.addEventListener('click', ()=>{
    document.body.classList.toggle('neon-mode');
  });

  // initial load
  loadPage('dashboard');

  document.getElementById('applyFilters').addEventListener('click', ()=>loadPage('dashboard'));

  document.getElementById('runForecast').addEventListener('click', async ()=>{
    const horizon = parseInt(document.getElementById('horizon').value)||12;
    const checked = Array.from(document.querySelectorAll('input[type=checkbox]:checked')).map(i=>i.value);
    showToast('Running forecast...');
    const res = await fetch('/api/forecast', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({horizon, models: checked})});
    const data = await res.json();
    if(data.error){ showToast('Forecast failed: '+data.error); return; }
    renderForecastResults(data);
    showToast('Forecast completed');
  });

  // load preview when upload page opened
  if(document.getElementById('page-upload')) loadPreview();
});

async function loadPage(page){
  if(page==='dashboard'){
    // fetch dashboard data
    const year = document.getElementById('filterYear').value;
    const brand = document.getElementById('filterBrand').value;
    const model = document.getElementById('filterModel').value;
    const res = await fetch(`/api/dashboard?year=${year||''}&brand=${brand||''}&model=${model||''}`);
    const data = await res.json();
    renderDashboard(data);
    populateFilters(data);
  }else if(page==='insights'){
    const res = await fetch('/api/dashboard');
    const data = await res.json();
    document.getElementById('insightsArea').innerHTML = generateInsights(data);
  }else if(page==='upload'){
    loadPreview();
  }
}

function populateFilters(data){
  // fill year, brand, model selectors moderately
  const k = data.kpis || {};
  const yearSelect = document.getElementById('filterYear');
  const brandSelect = document.getElementById('filterBrand');
  const modelSelect = document.getElementById('filterModel');
  // years
  yearSelect.innerHTML = '<option value="">All</option>';
  const years = Object.keys(k.year_sales||{});
  years.forEach(y=> yearSelect.innerHTML += `<option value="${y}">${y}</option>`);
  // brands/models from brand share & top models
  brandSelect.innerHTML = '<option value="">All</option>';
  (data.brand_share.labels||[]).forEach(b=> brandSelect.innerHTML += `<option value="${b}">${b}</option>`);
  modelSelect.innerHTML = '<option value="">All</option>';
  (data.top_models.labels||[]).forEach(m=> modelSelect.innerHTML += `<option value="${m}">${m}</option>`);
}

function renderDashboard(data){
  // KPIs
  const k = data.kpis || {};
  const kpiRoot = document.getElementById('kpis');
  kpiRoot.innerHTML = '';
  const kpis = [
    {title:'Total Sales', value: k.total_sales||0},
    {title:'Highest Selling Brand', value: k.highest_brand||'N/A'},
    {title:'Highest Selling Model', value: k.highest_model||'N/A'},
    {title:'Average Monthly Sales', value: Math.round(k.avg_monthly||0)},
  ];
  kpis.forEach(item=>{
    const div = document.createElement('div'); div.className='kpi';
    div.innerHTML = `<h4>${item.title}</h4><p>${item.value}</p>`;
    kpiRoot.appendChild(div);
  });

  // Monthly trend
  Plotly.newPlot('monthlyTrend', [{x: data.monthly_trend.x, y: data.monthly_trend.y, type:'scatter', mode:'lines+markers', fill:'tozeroy'}], {margin:{t:10}});

  // Brand share pie
  Plotly.newPlot('brandShare', [{labels: data.brand_share.labels, values: data.brand_share.values, type:'pie'}], {margin:{t:10}});

  // Top models
  Plotly.newPlot('topModels', [{labels: data.top_models.labels, values: data.top_models.values, type:'bar'}], {margin:{t:10}});

  // Model compare - multi-line for top5
  const traces = (data.model_trends||[]).map(m=>({x:m.x, y:m.y, name:m.model, mode:'lines+markers'}));
  Plotly.newPlot('modelCompare', traces, {margin:{t:10}});
}

function generateInsights(data){
  let out = '<ul>';
  const k = data.kpis;
  out += `<li>Total sales: ${k.total_sales}</li>`;
  out += `<li>Top brand by sales: ${k.highest_brand}</li>`;
  out += `<li>Top model by sales: ${k.highest_model}</li>`;
  // seasonal pattern detection simple
  const monthly = data.monthly_trend.y || [];
  if(monthly.length>6){
    const maxVal = Math.max(...monthly), minVal = Math.min(...monthly);
    out += `<li>Best month average: ${maxVal}</li>`;
    out += `<li>Lowest month average: ${minVal}</li>`;
  }
  out += '</ul>';
  return out;
}

async function loadPreview(){
  const res = await fetch('/api/preview');
  const data = await res.json();
  const tableRoot = document.getElementById('previewTable');
  tableRoot.innerHTML = '';
  const cols = data.columns;
  const rows = data.data;
  const table = document.createElement('table');
  table.style.width='100%'; table.border=1;
  const thead = document.createElement('thead');
  thead.innerHTML = '<tr>' + cols.map(c=>`<th>${c}</th>`).join('') + '</tr>';
  table.appendChild(thead);
  const tbody = document.createElement('tbody');
  rows.forEach(r=>{
    const tr = document.createElement('tr');
    cols.forEach(c=> tr.innerHTML += `<td>${r[c]===null? '': r[c]}</td>`);
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  tableRoot.appendChild(table);
}

// render forecast results
function renderForecastResults(data){
  const models = data.models || {};
  // plot predictions
  const traces = [];
  Object.keys(models).forEach(mn=>{
    const recs = models[mn].predictions.map(r=>({x:r.date, y:r.predicted_sales}));
    traces.push({x: recs.map(r=>r.x), y: recs.map(r=>r.y), name: mn, mode:'lines+markers'});
  });
  const layout = {margin:{t:10}};
  // build traces properly
  const plt = [];
  Object.keys(models).forEach(mn=>{
    const xs = models[mn].predictions.map(r=>r.date);
    const ys = models[mn].predictions.map(r=>r.predicted_sales);
    plt.push({x: xs, y: ys, name: mn, mode:'lines+markers'});
  });
  Plotly.newPlot('forecastChart', plt, layout);
  // table
  const tableRoot = document.getElementById('forecastTable');
  tableRoot.innerHTML = '';
  const best = data.best_model;
  tableRoot.innerHTML = `<p>Best model: <strong>${best}</strong></p>`;
  Object.keys(models).forEach(mn=>{
    tableRoot.innerHTML += `<h4>${mn} (RMSE: ${models[mn].rmse.toFixed(2)}, MAE: ${models[mn].mae.toFixed(2)})</h4>`;
    const rows = models[mn].predictions;
    const tbl = document.createElement('table'); tbl.style.width='100%'; tbl.border=1;
    const h = rows.length?Object.keys(rows[0]):[];
    tbl.innerHTML = '<thead><tr>' + (h.map(x=>`<th>${x}</th>`).join('')) + '</tr></thead>';
    const tb = document.createElement('tbody');
    rows.forEach(r=>{
      tb.innerHTML += '<tr>' + h.map(c=>`<td>${r[c]}</td>`).join('') + '</tr>';
    });
    tbl.appendChild(tb);
    tableRoot.appendChild(tbl);
    // download button
    const btn = document.createElement('a'); btn.href=`/download/predictions/${mn}`; btn.innerText = 'Download CSV'; btn.style.display='inline-block'; btn.style.margin='8px 0';
    tableRoot.appendChild(btn);
  });
}

function showToast(msg){
  const d = document.createElement('div'); d.className='toast'; d.innerText = msg;
  d.style.position='fixed'; d.style.bottom='20px'; d.style.right='20px'; d.style.padding='12px'; d.style.background='rgba(0,0,0,0.7)'; d.style.color='white'; d.style.borderRadius='8px';
  document.body.appendChild(d);
  setTimeout(()=> d.style.opacity=0, 3000);
  setTimeout(()=> d.remove(), 3600);
}
