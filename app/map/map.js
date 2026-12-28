const $ = id => document.getElementById(id);
fetch('holidays.json').then(r=>r.json()).then(calendar=>{
  const day=$('day');
  function showHoliday(){
    const name=calendar[day.value];
    $('holiday').textContent=!day.value ? 'Select a date.' :
      !day.validity.valid ? 'The calendar covers 2000–2050.' :
      name ? 'New York holiday · '+name : 'No holiday in New York.';
  }
  day.addEventListener('input',showHoliday);
  showHoliday();
}).catch(()=>{$('holiday').textContent='Unable to load the holiday calendar.'});
const inputs = [$('origin'), $('destination')];
let points = [
  {lat:40.758, lon:-73.98513, label:'Times Square'},
  {lat:40.7356, lon:-73.9906, label:'Union Square'}
];
const map = L.map('map',{zoomControl:false,preferCanvas:true}).setView([40.747,-73.99],13);
L.control.zoom({position:'topright'}).addTo(map);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
  maxZoom:19, attribution:'© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a> · NYC TLC'
}).addTo(map);
map.createPane('trips').style.zIndex=430;
let areas, route, active=0, markers=[], ids=[], pending, pendingType, timer, ready=false, last;
const style = f => ({weight:2.4,color:'#00665e',opacity:.96,
  fillColor: +f.id===ids[0]?'#f2ba12':'#128978',fillOpacity:ids.includes(+f.id) ? .24 : .035});
const zoneData=fetch('zones.json').then(r=>r.json());
zoneData.then(data=>{
  areas=L.geoJSON(data,{style,onEachFeature:(f,l)=>l.bindTooltip(f.id+' · '+f.properties.zone,{sticky:true})});
  if($('zones').checked) areas.addTo(map);
}).catch(()=> $('status').textContent='Unable to load taxi zones.');
$('zones').onchange=()=>{if(areas) $('zones').checked?areas.addTo(map):areas.remove()};
function send(type,data={}){
  parent.postMessage({isStreamlitMessage:true,type:'streamlit:'+type,...data},'*');
}
function request(payload){
  pendingType=payload.type;
  pending=crypto.randomUUID();
  send('setComponentValue',{dataType:'json',value:{id:pending,...payload}});
}
function hint(){
  $('hint').textContent='Click to set '+(active?'B · drop-off':'A · pickup')+' or drag a marker';
}
function markPending(){
  if(!$('result').hidden) $('title').textContent='Previous estimate';
}
function reset(){
  markPending();
  clearTimeout(timer);
  pending=null;
  $('places').hidden=true;
  $('status').textContent='';
  if(route) route.remove();
  route=null;
  $('terminals').replaceChildren();
  ids=[]; areas?.setStyle(style);
}
function draw(){
  markers.forEach(m=>m.remove()); markers=[];
  points.forEach((p,i)=>{
    inputs[i].value=p?.label||'';
    if(!p)return;
    const icon=L.divIcon({className:'pin'+(i?' end':''),html:i?'B':'A',iconSize:[34,34],iconAnchor:[17,17]});
    const m=L.marker([p.lat,p.lon],{icon,draggable:true,title:p.label}).addTo(map);
    m.on('dragend',()=>pick(i,m.getLatLng()));
    markers.push(m);
  });
  hint();
}
function pick(i,p){
  reset();
  points[i]={lat:p.lat,lon:p.lng??p.lon,label:p.label||[p.lat,p.lng].map(n=>n.toFixed(5)).join(', ')};
  active=1-i;
  draw();
  preview();
}
map.on('click',e=>pick(active,e.latlng));
function preview(){
  if(points.some(Boolean)) request({type:'preview',points});
}
function calculate(){
  if(!$('day').reportValidity())return;
  clearTimeout(timer);
  $('places').hidden=true;
  if(!points.every(Boolean)||!$('day').value||!$('clock').value){
    $('status').textContent='Select both addresses, a date and a time.';return;
  }
  $('status').textContent='Calculating estimate…';
  request({type:'estimate',points,when:$('day').value+'T'+$('clock').value});
}
function fit(){
  if(route) map.fitBounds(route.getBounds(),{padding:[75,85],maxZoom:16,animate:false});
  else if(markers.length) map.fitBounds(L.latLngBounds(markers.map(m=>m.getLatLng())),{maxZoom:15});
}
$('fit').onclick=fit;
$('clear').onclick=()=>{reset();$('result').hidden=true;points=[null,null];active=0;draw()};
$('swap').onclick=()=>{reset();points.reverse();draw();preview()};
$('go').onclick=calculate;
for(const id of ['day','clock']) $(id).oninput=()=>{
  markPending();
  if(pendingType==='estimate'){
    pending=null;
    $('status').textContent='';
  }
};
inputs.forEach((input,i)=>{
  $(i?'b':'a').onclick=()=>{active=i;hint()};
  input.onfocus=()=>{active=i;input.select();hint();$('places').hidden=true};
  const find=()=>{
    clearTimeout(timer);
    const query=input.value.trim();
    if(query.length>=3)request({type:'search',query,i});
  };
  input.oninput=()=>{
    reset();points[i]=null;
    const text=input.value;
    draw();input.value=text;
    timer=setTimeout(find,380);
  };
  input.onkeydown=e=>{if(e.key==='Enter')find();if(e.key==='Escape')$('places').hidden=true};
});
function renderRoute(trip){
  ids=trip.zones.map(z=>z?.id);areas?.setStyle(style);
  if(route)route.remove();
  const panel=$('terminals');
  panel.replaceChildren();
  trip.zones.forEach((z,i)=>{
    if(!z)return;
    if(z.dock){
      const offer=document.createElement('aside');
      offer.textContent=z.name+' requires a ferry. The estimate covers only the taxi ride '+
        (i?'to':'from')+' the Manhattan ferry terminal.';
      const accept=document.createElement('button');
      accept.textContent=(i?'Arrive at ':'Leave from ')+z.dock.label;
      accept.onclick=()=>pick(i,z.dock);
      offer.append(accept);
      panel.append(offer);
      return;
    }
    if(!z.terminals.length)return;
    const row=document.createElement('div');
    row.textContent=(i?'Drop-off':'Pickup')+' · '+z.terminals[0].label.split(' ')[0]+' · Terminal';
    for(const p of z.terminals){
      const btn=document.createElement('button');
      btn.textContent=p.terminal;
      btn.title=p.label;
      btn.setAttribute('aria-label',p.label);
      btn.setAttribute('aria-pressed',points[i].lat===p.lat && points[i].lon===p.lon);
      btn.onclick=()=>pick(i,p);
      row.append(btn);
    }
    panel.append(row);
  });
  if(!trip.geometry){
    route=null;
    if(trip.warning) $('status').textContent=trip.warning+(panel.childElementCount?' Try another terminal.':'');
    fit();
    return;
  }
  route=L.geoJSON(trip.geometry,{pane:'trips',interactive:false,color:'#1457ce',weight:5,opacity:.94}).addTo(map);
  fit();
}
function renderEstimate(trip){
  $('title').textContent='Estimate';
  $('km').textContent=trip.km.toFixed(2)+' km by road';
  $('fare').textContent='$'+trip.fare.toFixed(2);
  $('minutes').textContent=trip.minutes.toFixed(1)+' min';
  $('fareError').textContent=trip.flat?'Flat fare':trip.fare_margin==null?'':'± $'+trip.fare_margin.toFixed(2);
  $('timeError').textContent=trip.minutes_margin==null?'':'± '+trip.minutes_margin.toFixed(1)+' min';
  $('margin').textContent=trip.minutes_margin==null?'Error margin unavailable.':
    '± reflects historical percentage error. Actual errors with OSRM may vary.';
  $('note').textContent=trip.zones.map(z=>z.name+' ('+z.id+')').join(' → ')+
    (ids.includes(1)?' · Newark · Standard fare estimate only. Special rates excluded.':
     trip.flat?' · Flat fare JFK–Manhattan':trip.reference?' · Historical median $'+trip.reference.toFixed(2):'');
  $('result').hidden=false;
}
window.addEventListener('message',e=>{
  if(e.source!==parent||e.data.type!=='streamlit:render')return;
  const reply=e.data.args.reply;
  if(!ready){ready=true;draw();preview();return}
  if(!reply||reply.id!==pending||reply.id===last)return;
  last=reply.id;
  $('status').textContent=reply.error||'';
  if(reply.trip){
    renderRoute(reply.trip);
    if(reply.type==='estimate'){
      if(reply.trip.km==null) $('result').hidden=true;
      else renderEstimate(reply.trip);
    }
  }
  if(reply.places){
    const list=$('places');list.replaceChildren();list.hidden=false;
    if(!reply.places.length){list.hidden=true;$('status').textContent='No results. Pick a point on the map.'}
    const i=reply.i;
    for(const p of reply.places){
      const b=document.createElement('button');b.textContent=p.label;
      b.onclick=()=>pick(i,p);list.append(b);
    }
  }
});
send('componentReady',{apiVersion:1});
