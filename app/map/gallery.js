const gallery = Promise.all([fetch('gallery.json').then(r=>r.json()),zoneData]);
let testing=false, graphs=false, page='pairs', index=0, metric='fare';
let data, polygons, names, sample, sampleLayers, heat;
const number=n=>n.toLocaleString('en-US');
const fmt=(n,key)=>key==='fare'?'$'+n.toFixed(2):n.toFixed(2)+' min';
const colors=['var(--amber)','var(--teal)'];
const legend=(a,b)=>`<div class="legend"><span><i style="background:var(--amber)"></i>${a}</span><span><i style="background:var(--teal)"></i>${b}</span></div>`;
function theme(dark){
  document.body.classList.toggle('dark',dark);
  $('theme').textContent=dark?'☀':'☾';
  $('theme').setAttribute('aria-pressed',dark);
  $('theme').title=dark?'Light mode':'Dark mode';
  if(sample && !graphs) drawCase();
}
try{theme(localStorage.getItem('taxi-theme')==='dark')}catch{theme(false)}
$('theme').onclick=()=>{
  const dark=!document.body.classList.contains('dark');
  theme(dark);
  try{localStorage.setItem('taxi-theme',dark?'dark':'light')}catch{}
};
function baseMap(id){
  const view=L.map(id,{preferCanvas:true,scrollWheelZoom:false});
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
    maxZoom:19,attribution:'© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a> · NYC TLC'
  }).addTo(view);
  return view;
}
function drawCase(){
  if(!sample){
    sample=baseMap('sampleMap');
    sampleLayers=L.layerGroup().addTo(sample);
  }
  sample.invalidateSize();
  sampleLayers.clearLayers();
  const t=data.cases[index];
  const dark=document.body.classList.contains('dark');
  L.geoJSON(polygons,{style:f=>{
    const pos=t.ids.indexOf(+f.id);
    return {color:dark?'#60d6c5':'#00665e',weight:pos<0?1.3:2.6,opacity:pos<0?.65:1,
      fillColor:pos===0?'#ffca32':'#0ba993',fillOpacity:pos<0?.025:.42};
  },onEachFeature:(f,l)=>l.bindTooltip(f.properties.zone,{sticky:true})}).addTo(sampleLayers);
  L.polyline(t.points,{color:dark?'#ffda71':'#1649ad',dashArray:'7 7',weight:4}).addTo(sampleLayers);
  t.points.forEach((p,i)=>L.marker(p,{title:names[t.ids[i]],icon:L.divIcon({
    className:'pin'+(i?' end':''),html:i?'B':'A',iconSize:[34,34],iconAnchor:[17,17]
  })}).addTo(sampleLayers));
  sample.fitBounds(t.points,{padding:[56,70],maxZoom:15,animate:false});
}
function selectCase(i){
  index=i;
  const t=data.cases[i];
  $('numbers').querySelectorAll('button').forEach((b,j)=>b.classList.toggle('selected',j===i));
  $('detail').innerHTML=`<div class="caseHead"><b>Trip ${i+1} · ${t.km.toFixed(2)} km</b>${t.date}</div>`+
    `<small>${t.kind==='best'?'Low error':'Near-average error'}${t.holiday?' · '+t.holiday:''}</small>`+
    t.ids.map((id,j)=>`<div class="stop"><span class="letter ${j?'end':''}">${j?'B':'A'}</span>${names[id]}</div>`).join('')+
    '<div class="gridHead"><span></span><span>Actual</span><span>Predicted</span></div>'+
    ['fare','minutes'].map(k=>`<div class="comparison"><b>${k==='fare'?'Fare':'Duration'}</b><span>${fmt(t[k][0],k)}</span><strong>${fmt(t[k][1],k)}</strong></div>`).join('')+
    `<p>Absolute error · $${Math.abs(t.fare[1]-t.fare[0]).toFixed(3)} and ${(60*Math.abs(t.minutes[1]-t.minutes[0])).toFixed(2)} s</p>`;
  if(!graphs) drawCase();
  else if(page==='pairs') pairCharts();
}
function controls(){
  $('numbers').innerHTML=['Short · up to 3 km','Long · 15 km or more'].map((label,j)=>
    `<b>${label}</b><div>${data.cases.slice(j*10,j*10+10).map((t,i)=>
      `<button title="${t.ids.map(id=>names[id]).join(' → ')}">${i+1+j*10}</button>`).join('')}</div>`).join('');
  $('numbers').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>selectCase(i));
}
function pairCharts(){
  $('charts').innerHTML=legend('Actual','LightGBM V3')+
    ['fare','minutes'].map(k=>{
      const max=Math.ceil(Math.max(...data.cases.flatMap(t=>t[k]))/10)*10;
      return `<div class="card"><h3>${k==='fare'?'Fare · USD':'Duration · minutes'} <small>Scale from 0 to ${max}</small></h3>
        <div class="pairs">${data.cases.map((t,i)=>{
          const hint='Trip '+(i+1)+' · Actual '+fmt(t[k][0],k)+' · V3 '+fmt(t[k][1],k);
          return `<button title="${hint}" aria-label="${hint}" class="${i===index?'current':''}" data-case="${i}">${t[k].map((v,j)=>`<i style="height:${100*v/max}%;background:${colors[j]}"></i>`).join('')}<span>${i+1}</span></button>`;
        }).join('')}</div><div class="chartNote">1–10 short &nbsp; · &nbsp; 11–20 long</div></div>`;
    }).join('')+'<p>Select a pair of bars to view the trip. Similar values may round to the same number.</p>';
  $('charts').querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>selectCase(+b.dataset.case));
}
function heatMap(){
  const field=metric==='fare'?'median_fare':'median_duration_min';
  const values=Object.values(data.zones).map(z=>z[field]).sort((a,b)=>a-b);
  const palette=['#fff1af','#fed36c','#f5a343','#eb6946','#bc3860','#712958'];
  const limits=palette.slice(1).map((_,i)=>values[Math.floor((i+1)*values.length/palette.length)]);
  $('cityView').innerHTML=`<div class="card"><h3>Median by pickup zone</h3>
    <div id="heatMap"></div><div class="legend">${fmt(values[0],metric)}
    <span class="swatch" style="background:linear-gradient(to right,${palette.join(',')})"></span>${fmt(values.at(-1),metric)}</div>
    <p>Six quantiles. Gray zones have fewer than 30 trips. Select a zone to see its median.</p></div>`;
  heat=baseMap('heatMap');
  const layer=L.geoJSON(polygons,{style:f=>{
    const z=data.zones[f.id];
    return {color:'#435560',weight:.7,fillColor:z?palette[limits.filter(n=>z[field]>=n).length]:'#9aabb6',fillOpacity:z?.83:.35};
  },onEachFeature:(f,l)=>{
    const z=data.zones[f.id];
    const label=f.properties.zone+' · '+(z?fmt(z[field],metric)+' · '+number(z.trip_count)+' trips':'Insufficient data');
    l.bindTooltip(label,{sticky:true}).bindPopup(label);
  }}).addTo(heat);
  heat.fitBounds(layer.getBounds(),{padding:[6,6],animate:false});
}
function bars(title,rows){
  const max=Math.max(...rows.map(r=>r[1]));
  return `<div class="card"><h3>${title}</h3>`+rows.map(([name,n,label])=>
    `<div class="barRow"><span title="${name}">${name}</span><i style="width:${100*n/max}%"></i><b>${label}</b></div>`).join('')+'</div>';
}
function city(){
  const col=metric==='fare'?0:1, key=col?'mean_duration_min':'mean_fare';
  const title=col?'Mean duration (min)':'Mean fare (USD)';
  const series=data.hours.map(rows=>rows.map(row=>row[col]));
  const max=Math.ceil(Math.max(...series.flat())/5)*5;
  const x=h=>31+h*13, y=v=>126-v*110/max;
  let svg='<svg viewBox="0 0 350 150" role="img" aria-label="Average by pickup hour">';
  for(const v of [0,max/2,max]){
    svg+=`<path d="M30 ${y(v)}h303" stroke="var(--line)"/><text x="25" text-anchor="end" y="${y(v)+4}" fill="currentColor" font-size="11">${v}</text>`;
  }
  for(const h of [0,4,8,12,16,20,23]) svg+=`<text x="${x(h)}" y="143" fill="currentColor" text-anchor="middle" font-size="11">${h}h</text>`;
  series.forEach((line,j)=>{
    svg+=`<polyline fill="none" stroke="${colors[j]}" stroke-width="2.5" points="${line.map((v,h)=>x(h)+','+y(v)).join(' ')}"/>`;
    line.forEach((v,h)=>svg+=`<circle cx="${x(h)}" cy="${y(v)}" r="3" fill="${colors[j]}"><title>${h}h · ${fmt(v,metric)}</title></circle>`);
  });
  const ranking=(field)=>Object.entries(data.zones).sort((a,b)=>b[1][field]-a[1][field]).slice(0,8)
    .map(([id,z])=>[names[id],z[field],field==='trip_count'?number(z[field]):fmt(z[field],metric)]);
  const districts=Object.entries(data.boroughs).sort((a,b)=>b[1][metric]-a[1][metric])
    .map(([name,z])=>[name,z[metric],fmt(z[metric],metric)]);
  $('cityView').innerHTML=`<div class="cityGrid"><div class="card"><h3>${title} by hour</h3>${legend('Weekdays','Weekends')}${svg}</svg></div>`+
    bars(title+' by borough',districts)+bars('Top zones · '+title,ranking(key))+bars('Busiest pickup zones',ranking('trip_count'))+'</div>';
}
function dashboard(){
  if(heat){heat.remove();heat=null}
  $('tabs').querySelectorAll('button').forEach(b=>b.classList.toggle('selected',b.dataset.page===page));
  if(page==='pairs'){pairCharts();return}
  $('charts').innerHTML=`<div class="switch"><button data-key="fare">Fare</button><button data-key="minutes">Duration</button></div>
    <p>${data.period} · ${number(data.total)} trips · By pickup location</p><div id="cityView"></div>`;
  $('charts').querySelectorAll('[data-key]').forEach(b=>{
    b.classList.toggle('selected',metric===b.dataset.key);
    b.onclick=()=>{metric=b.dataset.key;dashboard()};
  });
  if(page==='heat')heatMap();else city();
}
$('tabs').querySelectorAll('button').forEach(b=>b.onclick=()=>{page=b.dataset.page;dashboard()});
async function switchView(test,showCharts){
  if(test && !data){
    try{
      [data,polygons]=await gallery;
      names=Object.fromEntries(polygons.features.map(f=>[f.id,f.properties.zone]));
      controls();
    }catch{
      $('status').textContent='Unable to load test trips.';
      return;
    }
  }
  testing=test;
  graphs=showCharts;
  $('planner').hidden=$('live').hidden=test;
  $('examples').hidden=$('analysis').hidden=!test;
  $('dashboard').hidden=!graphs;
  $('sampleMap').hidden=$('mapCaption').hidden=graphs;
  $('mode').querySelector('span').textContent=test?'Plan trip':'Test mode';
  $('mode').setAttribute('aria-pressed',test);
  $('graphs').hidden=!test;
  $('graphs').textContent=graphs?'View map':'View charts';
  $('graphs').setAttribute('aria-pressed',graphs);
  if(test){
    selectCase(index);
    if(graphs)dashboard();
  }else map.invalidateSize();
  $('analysis').scrollTop=0;
  document.querySelector('main').scrollTop=0;
}
$('mode').onclick=()=>switchView(!testing,false);
$('graphs').onclick=()=>switchView(true,!graphs);
