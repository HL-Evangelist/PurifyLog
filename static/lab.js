// PurifyLog lab management (module "lab"): tube labels with QR codes, scanning tubes into boxes, box maps,
// the tube list and the equipment maintenance log. Part of the Lab Manager edition (and of Organisation with lab
// management). Loaded before ui.js: it only registers pages, forms and actions in PL_EXT; ui.js calls them.
/* global state, UI, esc, api, toast, refresh, render, renderModal, layout, locationSummary, plural, fmt, fmtDate,
   download, daysUntil, a11yPass, helpPass, rawSelect, input, textarea, val */
window.PL_EXT=window.PL_EXT||{pages:{},modals:{},actions:{},hooks:{},passive:[]};
(function(){
const LAB=window.PL_EXT;

// ------------------------------------------------------------------ tube labels (QR code = persistent ID)
const LABEL_FORMATS=[['sheet-38x21','A4 sheet, 65 labels 38.1 × 21.2 mm (Avery L7651 / J8651)'],['roll-38x13','Label printer, 38 × 13 mm (1.5–2 mL tubes, cryovials)'],['roll-50x25','Label printer, 50 × 25 mm (boxes, bags, 15–50 mL tubes)']];
function storedLabelFormat(){ try{ return localStorage.getItem('purifylog.labelFormat')||''; }catch{ return ''; } }
function openLabelDialog(samples,title){
  if(!samples.length){ toast('No tubes to label.',true); return; }
  state.modal={type:'labels',title:title||'Print labels',ids:samples.map(s=>s.id),codes:samples.map(s=>s.sample_code),narrow:true}; renderModal();
}
function labelsForm(m){
  const f=storedLabelFormat()||'sheet-38x21'; const n=m.ids.length;
  const shown=m.codes.slice(0,6).map(c=>`<span class="code">${esc(c)}</span>`).join(', ')+(n>6?` and ${n-6} more`:'');
  return `<form id="modalForm" class="form-grid">
    <div class="field full"><label>Tubes</label><div>${n} label${n===1?'':'s'}: ${shown}</div>${n>1000?'<div class="help due-soon">At most 1000 at a time: filter the inventory first.</div>':''}</div>
    <div class="field full"><label>Label size</label><select name="format">${LABEL_FORMATS.map(([v,l])=>`<option value="${v}" ${v===f?'selected':''}>${esc(l)}</option>`).join('')}</select></div>
    <div class="field" data-sheet-only ${f.startsWith('sheet')?'':'hidden'}><label>Skip labels already used on the sheet</label><input name="skip" type="number" min="0" max="64" value="0"></div>
    <p class="muted-note full">The QR code holds the tube's persistent ID. Scanning it with a 2D barcode scanner into the search box (press <kbd>/</kbd>) opens the tube. Code, protein, amount and date are printed as text. Labels open in a new tab: print at 100% (actual size).</p>
  </form>`;
}
document.addEventListener('change', e=>{
  if(state.modal?.type==='labels'&&e.target.name==='format'){ const f=document.querySelector('#modal-root [data-sheet-only]'); if(f) f.hidden=!e.target.value.startsWith('sheet'); }
});
async function openLabels(m){
  const form=document.getElementById('modalForm'); const format=form.elements.format.value; const skip=Number(form.elements.skip?.value||0);
  try{ localStorage.setItem('purifylog.labelFormat',format); }catch{}
  const w=window.open('','_blank'); // opened before the request so the browser treats it as a click, not a pop-up
  try{
    const r=await api('/api/labels',{method:'POST',body:JSON.stringify({ids:m.ids,format,skip})});
    if(w){ w.document.open(); w.document.write(r.html); w.document.close(); const b=w.document.getElementById('print'); if(b) b.onclick=()=>w.print(); }
    else { const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([r.html],{type:'text/html'})); a.download='PurifyLog_labels.html'; document.body.appendChild(a); a.click(); a.remove(); toast('Pop-ups are blocked, so the labels were downloaded as a page: open it and print.'); }
    state.modal=null; renderModal(); if(w) toast(`${r.count} label${r.count===1?'':'s'} opened in a new tab (${r.pages} page${r.pages===1?'':'s'}).`);
  }catch(err){ w?.close(); throw err; }
}
LAB.modals.labels={body:labelsForm,save:openLabels,hint:'Ctrl+Enter opens · Esc closes',saveLabel:()=>'Open labels'};

// ------------------------------------------------------------------ scan tubes into a box (barcode scanner or typing)
const BOX_LAYOUTS={'9x9':[9,9],'10x10':[10,10],'8x12':[8,12],'none':[0,0]};
const DEST_KEYS=[['site','Site / lab'],['storage_unit','Storage unit'],['compartment','Compartment'],['shelf_rack','Shelf / rack'],['box','Box']];
function boxPositions(layoutKey,start){
  const [rows,cols]=BOX_LAYOUTS[layoutKey]||[0,0]; if(!rows) return null;
  const all=[]; for(let r=0;r<rows;r++) for(let c=1;c<=cols;c++) all.push(String.fromCharCode(65+r)+c);
  const i=all.indexOf(String(start||'A1').trim().toUpperCase());
  return i<0?false:all.slice(i);
}
function findTube(text){
  const t=String(text||'').trim(); if(!t) return null; const low=t.toLowerCase().replace(/^urn:uuid:/,'');
  return (state.data.physical_samples||[]).find(s=>s.uid===low||String(s.sample_code).toLowerCase()===low)||null;
}
function scanDest(form){ const d={}; DEST_KEYS.forEach(([k])=>{ const v=(form.elements[`dest_${k}`]?.value||'').trim(); if(v) d[k]=v; }); return d; }
function scanPlan(m,form){
  const dest=scanDest(form); const pos=boxPositions(form.elements.layout.value,form.elements.start.value);
  const sameBox=s=>DEST_KEYS.every(([k])=>(s.location?.[k]||'')===(dest[k]||''));
  const scanned=new Set(m.items.map(i=>i.id));
  const occupied={}; (state.data.physical_samples||[]).forEach(s=>{ if(!scanned.has(s.id)&&s.location?.position&&sameBox(s)) occupied[String(s.location.position).toUpperCase()]=s.sample_code; });
  return m.items.map((it,i)=>{ const p=pos===null?'':(pos&&pos[i])||null; return {...it, position:p, clash:p?occupied[p]:null}; });
}
function scanBoxForm(m){
  const vals=k=>[...new Set((state.data.physical_samples||[]).map(s=>s.location?.[k]).filter(Boolean))].sort();
  const sites=vals('site'); const last=m.dest||(sites.length===1?{site:sites[0]}:{}); // one-site labs: keep the site
  const lay=m.layout||'9x9';
  return `<form id="modalForm" class="form-grid">
    <div class="section-title">Destination</div>
    ${DEST_KEYS.map(([k,l])=>{const name=`dest_${k}`; return `<div class="field"><label>${esc(l)}</label><input name="${name}" list="dl_${k}" value="${esc(last[k]||'')}" autocomplete="off"><datalist id="dl_${k}">${vals(k).map(v=>`<option value="${esc(v)}">`).join('')}</datalist></div>`;}).join('')}
    <div class="field"><label>Box layout</label><select name="layout">${[{value:'9x9',label:'9 × 9 (A1–I9)'},{value:'10x10',label:'10 × 10 (A1–J10)'},{value:'8x12',label:'8 × 12 (A1–H12)'},{value:'none',label:'No positions'}].map(o=>`<option value="${o.value}" ${o.value===lay?'selected':''}>${esc(o.label)}</option>`).join('')}</select></div>
    <div class="field"><label>First free position</label><input name="start" value="A1" autocomplete="off" data-start></div>
    <input type="hidden" name="scanned" value="">
    <div class="section-title">Tubes</div>
    <div class="field full"><label>Scan a label or type a tube code, then Enter</label><input name="scan" data-scan autocomplete="off" placeholder="Scan or type, e.g. DEMO001-E002-PEL01"><div class="help" data-scan-msg aria-live="polite">Tubes go into the box in the order scanned: A1, A2, … row by row.</div></div>
    <div class="full" style="grid-column:1/-1" data-scan-list>${scanListHTML(m,null)}</div>
  </form>`;
}
function scanListHTML(m,form){
  if(!m.items.length) return '<p class="muted-note">No tubes scanned yet.</p>';
  const plan=form?scanPlan(m,form):m.items.map(i=>({...i,position:''}));
  return `<div class="table-wrap"><table class="data-table"><thead><tr><th>#</th><th>Tube</th><th>Now</th><th>New position</th><th></th></tr></thead><tbody>${plan.map((it,i)=>`<tr>
    <td class="num">${i+1}</td><td><span class="code">${esc(it.code)}</span></td><td class="muted">${esc(it.from||'—')}</td>
    <td>${it.position===null?'<span class="pill bad">box full</span>':it.position?`<strong>${esc(it.position)}</strong>${it.clash?` <span class="pill warn">holds ${esc(it.clash)}</span>`:''}`:'<span class="muted">box only</span>'}</td>
    <td><button type="button" class="btn ghost small" data-scan-remove="${i}" aria-label="Remove ${esc(it.code)}">×</button></td></tr>`).join('')}</tbody></table></div>`;
}
function firstFreePosition(form){
  const dest=scanDest(form); const pos=boxPositions(form.elements.layout.value,'A1'); if(!pos||!dest.box) return 'A1';
  const scanned=new Set((state.modal?.items||[]).map(i=>i.id));
  const used=new Set((state.data.physical_samples||[]).filter(s=>!scanned.has(s.id)&&s.location?.position&&DEST_KEYS.every(([k])=>(s.location?.[k]||'')===(dest[k]||''))).map(s=>String(s.location.position).toUpperCase()));
  return pos.find(p=>!used.has(p))||'A1';
}
function refreshScanList(){
  const m=state.modal; const form=document.getElementById('modalForm'); if(!m||m.type!=='scan-box'||!form) return;
  if(!m.startEdited) form.elements.start.value=firstFreePosition(form);
  form.elements.scanned.value=m.items.map(i=>i.id).join(',');
  const box=form.querySelector('[data-scan-list]'); box.innerHTML=scanListHTML(m,form); a11yPass(box);
  const save=document.querySelector('#modal-root [data-action="save-modal"]'); if(save) save.textContent=scanSaveLabel(m);
}
function scanSaveLabel(m){ return m.items.length?`Save ${m.items.length} move${m.items.length===1?'':'s'}`:'Save moves'; }
document.addEventListener('keydown', e=>{
  const inp=e.target; if(!(inp instanceof HTMLInputElement)||!inp.hasAttribute('data-scan')||e.key!=='Enter'||e.ctrlKey||e.metaKey) return;
  e.preventDefault(); e.stopPropagation();
  const m=state.modal; const msg=document.querySelector('[data-scan-msg]'); const value=inp.value; inp.value='';
  if(!value.trim()) return;
  const s=findTube(value);
  if(!s){ msg.textContent=`Not found: “${value.trim()}”. Scan a PurifyLog label or type a tube code.`; msg.classList.add('due-soon'); return; }
  if(m.items.some(i=>i.id===s.id)){ msg.textContent=`${s.sample_code} is already in the list.`; msg.classList.add('due-soon'); return; }
  m.items.push({id:s.id,code:s.sample_code,from:Object.keys(s.location||{}).length?locationSummary(s.location):''});
  msg.textContent=`Added ${s.sample_code} (${m.items.length}).`; msg.classList.remove('due-soon');
  refreshScanList();
}, true);
document.addEventListener('click', e=>{
  const b=e.target.closest('[data-scan-remove]'); if(!b||state.modal?.type!=='scan-box') return;
  e.preventDefault(); state.modal.items.splice(Number(b.dataset.scanRemove),1); refreshScanList(); document.querySelector('[data-scan]')?.focus();
});
document.addEventListener('input', e=>{ if(state.modal?.type!=='scan-box'||!e.target.closest?.('#modalForm')||e.target.hasAttribute('data-scan')) return;
  if(e.target.hasAttribute('data-start')) state.modal.startEdited=true;
  refreshScanList(); });
document.addEventListener('change', e=>{ if(state.modal?.type==='scan-box'&&e.target.name==='layout') refreshScanList(); });
async function saveScanBox(m){
  const form=document.getElementById('modalForm'); const dest=scanDest(form);
  if(!m.items.length) throw new Error('Scan at least one tube.');
  if(!Object.keys(dest).length) throw new Error('Enter where the tubes are going (at least a storage unit or box).');
  if(boxPositions(form.elements.layout.value,form.elements.start.value)===false) throw new Error('First free position must look like A1 and fit the box layout.');
  const plan=scanPlan(m,form);
  if(plan.some(p=>p.position===null)) throw new Error('More tubes than free positions in this box: remove some or start a second box.');
  const r=await api('/api/sample-moves/batch',{method:'POST',body:JSON.stringify({note:`Scanned into ${dest.box||dest.storage_unit||'box'}`,moves:plan.map(p=>({physical_sample_id:p.id,location:p.position?{...dest,position:p.position}:dest}))})});
  state.modal=null; await refresh(); toast(`${r.moved} tube${r.moved===1?'':'s'} moved.`);
}
LAB.modals['scan-box']={body:scanBoxForm,save:saveScanBox,wide:true,saveLabel:scanSaveLabel,opened:refreshScanList};
function openScanBox(dest,layoutKey){
  state.modal={type:'scan-box',title:'Scan tubes into a box',items:[],dest,layout:layoutKey}; renderModal();
  document.querySelector('#modal-root [data-scan]')?.focus();
}

// ------------------------------------------------------------------ boxes: which tube is in which position
const BOX_KEYS=['site','storage_unit','compartment','shelf_rack','box'];
function boxKey(loc){ return BOX_KEYS.map(k=>loc?.[k]||'').join('\u001f'); }
function parsePos(p){ const m=/^([A-Za-z])\s*0*(\d{1,2})$/.exec(String(p||'').trim()); return m?{r:m[1].toUpperCase().charCodeAt(0)-65,c:Number(m[2])}:null; }
function allBoxes(){
  const map=new Map();
  (state.data.physical_samples||[]).forEach(s=>{ if(!s.location?.box) return; const k=boxKey(s.location);
    if(!map.has(k)) map.set(k,{key:k,loc:Object.fromEntries(BOX_KEYS.map(x=>[x,s.location[x]||''])),tubes:[]});
    map.get(k).tubes.push(s); });
  return [...map.values()].sort((a,b)=>locationSummary(a.loc).localeCompare(locationSummary(b.loc)));
}
function boxShape(tubes){
  const ps=tubes.map(t=>parsePos(t.location?.position)).filter(Boolean);
  const R=Math.max(0,...ps.map(p=>p.r+1)), C=Math.max(0,...ps.map(p=>p.c));
  for(const [r,c] of [[9,9],[8,12],[10,10]]) if(R<=r&&C<=c) return [r,c];
  return [R,C];
}
function boxClashes(b){ const seen={}; b.tubes.forEach(t=>{ const p=parsePos(t.location?.position); if(p){ const k=`${p.r}:${p.c}`; seen[k]=(seen[k]||0)+1; } }); return Object.values(seen).filter(n=>n>1).length; }
function boxesHTML(){
  const boxes=allBoxes(); const q=(UI.boxQuery||'').toLowerCase();
  const list=boxes.filter(b=>!q||locationSummary(b.loc).toLowerCase().includes(q));
  const open=UI.openBox&&boxes.find(b=>b.key===UI.openBox);
  const unboxed=(state.data.physical_samples||[]).filter(s=>!s.location?.box).length;
  const content=`<div class="table-tools"><input type="search" data-ui="box-search" data-keep-focus="box" placeholder="Find a box, freezer or rack…" value="${esc(UI.boxQuery||'')}">
      <span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><button class="btn small" data-ui="scan-box">Scan into box</button><button class="btn small ghost" data-ui="tube-list" title="Every tube with its place, as an Excel file">Download list</button><span class="muted">${boxes.length} box${boxes.length===1?'':'es'}${unboxed?` · ${unboxed} tube${unboxed===1?'':'s'} not in a box`:''}</span></span></div>
    <div class="box-layout">
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Box</th><th class="num">Tubes</th><th class="num">Free</th></tr></thead><tbody>
      ${list.map(b=>{const [r,c]=boxShape(b.tubes); const placed=new Set(b.tubes.map(t=>{const p=parsePos(t.location.position); return p?`${p.r}:${p.c}`:null;}).filter(Boolean)).size; const x=boxClashes(b);
        return `<tr class="row-link ${open&&open.key===b.key?'selected':''}" data-ui="open-box" data-key="${esc(b.key)}"><td><strong>${esc(b.loc.box)}</strong>${x?` <span class="pill bad" title="Positions holding more than one tube">${x} clash${x===1?'':'es'}</span>`:''}<div class="muted">${esc(locationSummary({...b.loc,box:''}))}</div></td><td class="num">${b.tubes.length}</td><td class="num">${r*c?r*c-placed:'—'}</td></tr>`;}).join('')
        ||`<tr><td colspan="3"><div class="empty"><strong>No boxes</strong>${boxes.length?'Change the filter.':'Tubes with a box in their location appear here. Use Scan into box to fill one.'}</div></td></tr>`}
      </tbody></table></div></div>
      <div>${open?boxMapHTML(open):`<div class="panel"><div class="empty"><strong>Choose a box</strong>Its map shows which tube is in each position.</div></div>`}</div>
    </div>`;
  return layout(content,'Sample inventory',invViewToggle());
}
// A sheet for the freezer door: full codes, protein and amount in each position.
function boxPrintPage(b){
  const [R,C]=boxShape(b.tubes); const cells={}; const loose=[];
  b.tubes.forEach(t=>{ const p=parsePos(t.location.position); if(p) (cells[`${p.r}:${p.c}`]=cells[`${p.r}:${p.c}`]||[]).push(t); else loose.push(t); });
  const target=t=>(state.data.constructs.find(c=>c.id===t.construct_id)||{}).target_name||'';
  const cell=t=>`<div class="c">${esc(t.sample_code)}</div><div class="t">${esc(target(t))}</div><div class="a">${t.amount_value!=null?esc(`${fmt(t.amount_value)} ${t.amount_unit||''}`):''}</div>`;
  const rows=Array.from({length:R},(_,r)=>`<tr><th>${String.fromCharCode(65+r)}</th>${Array.from({length:C},(_,c)=>{const here=cells[`${r}:${c+1}`]||[]; return `<td class="${here.length>1?'x':''}">${here.map(cell).join('<hr>')}</td>`;}).join('')}</tr>`).join('');
  const where=locationSummary({...b.loc,box:''});
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${esc(b.loc.box)} — box map</title><style>
    @page{size:A4 landscape;margin:10mm}*{box-sizing:border-box}body{font:11px Arial,Helvetica,sans-serif;margin:0;color:#000}
    .bar{background:#13232c;color:#fff;padding:10px 14px;font:14px system-ui,sans-serif}.bar button{font:inherit;font-weight:700;border:0;border-radius:8px;padding:7px 12px;background:#1d7a70;color:#fff;cursor:pointer;margin-right:10px}
    main{padding:8mm}h1{font-size:18px;margin:0 0 2px}p{margin:0 0 8px;color:#333}
    table{border-collapse:collapse;width:100%;table-layout:fixed}th{font-size:12px}thead th{height:6mm}
    td{border:1px solid #777;height:${Math.max(12,Math.min(20,170/Math.max(R,1))).toFixed(1)}mm;vertical-align:top;padding:1mm;overflow:hidden}td.x{background:#f6d5cf}
    .c{font:bold 8.5px 'DejaVu Sans Mono',Consolas,monospace;word-break:break-all}.t{font-size:8px}.a{font-size:8px;color:#333}hr{border:0;border-top:1px dashed #999;margin:1px 0}
    @media print{.bar{display:none}main{padding:0}}</style></head><body>
    <div class="bar"><button id="print" type="button">Print</button>A4 landscape</div>
    <main><h1>${esc(b.loc.box)}</h1><p>${esc(where)} · ${b.tubes.length} tube${b.tubes.length===1?'':'s'} · printed ${new Date().toISOString().slice(0,10)} from PurifyLog</p>
    <table><colgroup><col style="width:8mm">${Array.from({length:C},()=>'<col>').join('')}</colgroup><thead><tr><th></th>${Array.from({length:C},(_,c)=>`<th>${c+1}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>
    ${loose.length?`<p style="margin-top:6px">Without a position: ${loose.map(t=>esc(t.sample_code)).join(', ')}</p>`:''}</main></body></html>`;
}
function boxMapHTML(b){
  const [R,C]=boxShape(b.tubes); const cells={}; const loose=[];
  b.tubes.forEach(t=>{ const p=parsePos(t.location.position); if(p){ const k=`${p.r}:${p.c}`; (cells[k]=cells[k]||[]).push(t); } else loose.push(t); });
  const short=code=>{ const parts=String(code).split('-'); return parts.length>2?parts.slice(-2).join('-'):code; };
  let grid='';
  if(R*C){
    grid=`<div class="box-grid" style="grid-template-columns:22px repeat(${C},minmax(0,1fr))" role="grid" aria-label="Box map, ${R} rows by ${C} columns">
      <div></div>${Array.from({length:C},(_,c)=>`<div class="bg-h">${c+1}</div>`).join('')}
      ${Array.from({length:R},(_,r)=>`<div class="bg-h">${String.fromCharCode(65+r)}</div>${Array.from({length:C},(_,c)=>{const here=cells[`${r}:${c+1}`]||[]; const pos=String.fromCharCode(65+r)+(c+1);
        if(!here.length) return `<div class="bg-cell free" title="${pos}: free"><span class="sr">${pos} free</span></div>`;
        const t=here[0];
        return `<button class="bg-cell ${here.length>1?'clash':''}" data-ui="box-tube" data-code="${esc(t.sample_code)}" title="${esc(pos+': '+here.map(x=>x.sample_code).join(', '))}"><span class="sr">${pos}: </span>${esc(short(t.sample_code))}${here.length>1?` <b>+${here.length-1}</b>`:''}</button>`;}).join('')}`).join('')}
    </div>`;
  }
  const clashes=Object.values(cells).filter(x=>x.length>1).length;
  return `<div class="panel"><div class="panel-header"><div><h3>${esc(b.loc.box)}</h3><div class="muted">${esc(locationSummary({...b.loc,box:''}))}</div></div>
      <span style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn small" data-ui="print-box">Print map</button><button class="btn small" data-ui="labels-box">Labels</button><button class="btn small primary" data-ui="scan-into-open-box">Scan into this box</button></span></div>
    <div class="panel-body">${grid}
      ${clashes?`<p class="notice" style="margin-top:12px"><strong>${plural(clashes,'position')} hold${clashes===1?'s':''} more than one tube.</strong> Move one of them.</p>`:''}
      ${loose.length?`<p class="muted-note" style="margin-top:12px">Without a position: ${loose.map(t=>`<button class="link-btn" data-ui="box-tube" data-code="${esc(t.sample_code)}">${esc(t.sample_code)}</button>`).join(', ')}</p>`:''}
      <p class="muted-note" style="margin-top:8px">${plural(b.tubes.length,'tube')} · click a tube to see it in the list.</p>
    </div></div>`;
}
function invViewToggle(){
  const v=UI.invView||'tubes';
  return `<div class="seg" role="group" aria-label="Inventory view">${[['tubes','Tubes'],['boxes','Boxes']].map(([k,l])=>`<button class="${v===k?'active':''}" aria-pressed="${v===k}" data-ui="inv-view" data-view="${k}">${l}</button>`).join('')}</div>`;
}

// ------------------------------------------------------------------ equipment maintenance log
const KIND_PILL={Repair:'bad',Calibration:'ok','Performance check':'ok',Service:'ok','Safety inspection':'ok'};
function maintTargets(){
  const d=state.data; const ev=d.maintenance_events||[];
  const lastOf=(key,id)=>ev.find(e=>e[key]===id)||null;          // newest first
  const nextOf=(key,id)=>(ev.find(e=>e[key]===id&&e.next_due)||{}).next_due||null;
  const ins=(d.equipment_instances||[]).map(i=>({kind:'eq',id:i.id,tag:i.asset_tag,name:i.display_name||i.model_name,sub:`${i.manufacturer||''} ${i.model_name||''}`.trim(),
    category:i.category,status:i.status||'Active',last:i.last_service_date,next:i.next_service_due,entry:lastOf('equipment_instance_id',i.id),location:i.location}));
  const cols=(d.column_instances||[]).map(c=>({kind:'col',id:c.id,tag:c.asset_tag,name:c.model_name,sub:`${c.manufacturer||''}${c.serial_number?` · SN ${c.serial_number}`:''}`,
    category:'Column',status:c.status||'Active',last:c.last_cleaned_date,next:nextOf('column_instance_id',c.id),runs:c.run_count,entry:lastOf('column_instance_id',c.id),location:c.location}));
  return [...ins,...cols].map(t=>{ const days=daysUntil(t.next);
    const flag=t.status==='Retired'?'retired':days!=null&&days<0?'overdue':['In repair','Out of service'].includes(t.status)?'unusable':days!=null&&days<=30?'soon':'ok';
    return {...t,days,flag}; });
}
function maintAttention(){ return maintTargets().filter(t=>['overdue','unusable','soon'].includes(t.flag)).length; }
function dueHTML(t){
  if(!t.next) return '<span class="muted">—</span>';
  return `<span class="${t.days<0?'overdue':t.days<=30?'due-soon':''}">${esc(t.next)}${t.days<0?` · ${-t.days} d overdue`:t.days<=30?` · in ${t.days} d`:''}</span>`;
}
function statusPillLab(s){ return !s||s==='Active'?'<span class="pill ok dot">Active</span>':s==='Retired'?'<span class="pill">Retired</span>':`<span class="pill bad dot">${esc(s)}</span>`; }
function maintenanceHTML(){
  const all=maintTargets(); const q=(UI.maintQuery||'').toLowerCase(); const show=UI.maintShow||'attention';
  const order={overdue:0,unusable:1,soon:2,ok:3,retired:4};
  const match=t=>!q||[t.tag,t.name,t.sub,t.category,locationSummary(t.location||{})].some(v=>String(v||'').toLowerCase().includes(q));
  const pick=t=>show==='all'?t.flag!=='retired':show==='retired'?t.flag==='retired':show==='columns'?t.kind==='col'&&t.flag!=='retired':['overdue','unusable','soon'].includes(t.flag);
  const rows=all.filter(t=>match(t)&&pick(t)).sort((a,b)=>order[a.flag]-order[b.flag]||(a.days??1e6)-(b.days??1e6)||String(a.tag||a.name).localeCompare(String(b.tag||b.name)));
  const counts={overdue:all.filter(t=>t.flag==='overdue').length,unusable:all.filter(t=>t.flag==='unusable').length,soon:all.filter(t=>t.flag==='soon').length};
  const ev=state.data.maintenance_events||[]; const evQ=(UI.maintQuery||'').toLowerCase();
  const nameOf=e=>{ const t=all.find(x=>x.kind===(e.equipment_instance_id?'eq':'col')&&x.id===(e.equipment_instance_id||e.column_instance_id)); return t?`${t.tag||''} ${t.name||''}`.trim():'—'; };
  const log=ev.filter(e=>!evQ||[nameOf(e),e.kind,e.done_by,e.notes,e.result].some(v=>String(v||'').toLowerCase().includes(evQ)));
  const shownLog=UI.maintAll?log:log.slice(0,25);
  const person=id=>(state.data.people||[]).find(p=>p.id===id)?.display_name||'';
  const content=`<div class="kpis">
      <div class="kpi"><div class="label">Overdue</div><div class="value ${counts.overdue?'overdue':''}">${counts.overdue}</div><div class="hint">next service date passed</div></div>
      <div class="kpi"><div class="label">Due in 30 days</div><div class="value">${counts.soon}</div><div class="hint">plan the visit now</div></div>
      <div class="kpi"><div class="label">Not usable</div><div class="value">${counts.unusable}</div><div class="hint">in repair or out of service</div></div>
      <div class="kpi"><div class="label">Log entries</div><div class="value">${ev.length}</div><div class="hint">service, calibration, repair, cleaning</div></div>
    </div>
    <div class="table-tools"><span style="display:flex;gap:8px;flex-wrap:wrap"><input type="search" data-ui="maint-search" data-keep-focus="maint" placeholder="Find an instrument, column or entry…" value="${esc(UI.maintQuery||'')}">
      <select data-ui="maint-show" aria-label="Show">${[['attention','Needs attention'],['all','All in use'],['columns','Columns'],['retired','Retired']].map(([v,l])=>`<option value="${v}" ${v===show?'selected':''}>${l}</option>`).join('')}</select></span>
      <span class="muted">${rows.length} shown</span></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Asset tag</th><th>Instrument or column</th><th>Status</th><th>Last service / cleaning</th><th>Next due</th><th>Last entry</th><th></th></tr></thead><tbody>
    ${rows.map(t=>`<tr><td><span class="code">${esc(t.tag||'—')}</span></td><td><strong>${esc(t.name||'')}</strong><div class="muted">${esc(t.category||'')}${t.sub?` · ${esc(t.sub)}`:''}${t.kind==='col'&&t.runs!=null?` · ${t.runs} runs`:''}</div></td>
      <td>${statusPillLab(t.status)}</td><td>${fmtDate(t.last)}</td><td>${dueHTML(t)}</td>
      <td>${t.entry?`${esc(t.entry.kind)} <span class="muted">${fmtDate(t.entry.done_on)}</span>${t.entry.result?`<div class="muted">${esc(t.entry.result)}</div>`:''}`:'<span class="muted">none yet</span>'}</td>
      <td><button class="btn small" data-ui="log-maintenance" data-target="${t.kind}:${t.id}">Log</button></td></tr>`).join('')
      ||`<tr><td colspan="7"><div class="empty"><strong>${show==='attention'?'Nothing needs attention':'Nothing here'}</strong>${show==='attention'?'No instrument is overdue, due in the next 30 days, in repair or out of service.':all.length?'Change the filter.':'Register instruments and columns in Lab setup (or import them from Excel), then log their maintenance here.'}</div></td></tr>`}
    </tbody></table></div></div>
    <div class="section-head"><div><h3>Maintenance log</h3><p>Newest first. Each entry keeps who recorded it.</p></div></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Date</th><th>What</th><th>Instrument or column</th><th>Result</th><th>Done by</th><th>Next due</th><th>Notes</th><th></th></tr></thead><tbody>
    ${shownLog.map(e=>`<tr><td>${fmtDate(e.done_on)}</td><td><span class="pill ${KIND_PILL[e.kind]||''}">${esc(e.kind)}</span>${e.status_after?`<div class="muted">→ ${esc(e.status_after)}</div>`:''}</td><td>${esc(nameOf(e))}</td>
      <td>${e.result?esc(e.result):'<span class="muted">—</span>'}</td><td>${esc(e.done_by||'')}${e.created_by?`<div class="muted">recorded by ${esc(person(e.created_by))}</div>`:''}</td><td>${fmtDate(e.next_due)}</td>
      <td class="muted" style="max-width:280px">${esc(e.notes||'')}</td><td><button class="btn ghost small" data-ui="delete-maintenance" data-id="${e.id}" aria-label="Delete entry of ${esc(fmtDate(e.done_on))}">×</button></td></tr>`).join('')
      ||'<tr><td colspan="8"><div class="empty"><strong>No entries yet</strong>Use Log on an instrument or column.</div></td></tr>'}
    </tbody></table></div>${log.length>shownLog.length?`<div class="pager"><span class="muted">Showing the latest ${shownLog.length} of ${log.length}.</span><button class="btn small" data-ui="maint-all">Show all ${log.length}</button></div>`:''}</div>`;
  return layout(content,'Maintenance',`<button class="btn primary" data-ui="log-maintenance">Log maintenance</button>`);
}
function maintenanceForm(m){
  const t=maintTargets().filter(x=>x.flag!=='retired'||`${x.kind}:${x.id}`===m.target);
  const opt=x=>`<option value="${x.kind}:${x.id}" ${`${x.kind}:${x.id}`===m.target?'selected':''}>${esc([x.tag,x.name].filter(Boolean).join(' · '))}</option>`;
  const today=new Date().toISOString().slice(0,10);
  return `<form id="modalForm"><div class="form-grid">
    <div class="field full"><label>Instrument or column</label><select name="target"><option value="">Choose…</option>
      <optgroup label="Instruments">${t.filter(x=>x.kind==='eq').map(opt).join('')}</optgroup><optgroup label="Columns">${t.filter(x=>x.kind==='col').map(opt).join('')}</optgroup></select></div>
    ${rawSelect('kind','What was done',['Service','Calibration','Performance check','Repair','Cleaning','Safety inspection','Other'],m.kind||'')}
    ${input('done_on','Date done',today,{type:'date'})}
    ${input('done_by','Done by','')}
    ${rawSelect('result','Result',['Passed','Passed after adjustment','Failed'],'',{placeholder:'Not applicable'})}
    ${rawSelect('status_after','Status after this',['Active','In repair','Out of service','Retired'],'',{placeholder:'Unchanged'})}
    ${input('next_due','Next due','',{type:'date'})}
    ${textarea('notes','Notes','',{full:true})}
  </div></form>`;
}
async function saveMaintenance(){
  const form=document.getElementById('modalForm'); const data=Object.fromEntries(new FormData(form).entries());
  const [kind,id]=String(data.target||'').split(':'); delete data.target;
  if(!id) throw new Error('Choose the instrument or column.');
  data[kind==='eq'?'equipment_instance_id':'column_instance_id']=Number(id);
  const r=await api('/api/maintenance',{method:'POST',body:JSON.stringify(data)});
  state.modal=null; await refresh();
  toast(`Logged.${r.updated?.length?` Updated ${r.updated.map(x=>({last_service_date:'last service',next_service_due:'next service',last_cleaned_date:'last cleaned',status:'status'}[x]||x)).join(', ')}.`:''}`);
}
LAB.modals.maintenance={body:maintenanceForm,save:saveMaintenance,narrow:true};
LAB.pages.maintenance={label:'Maintenance',count:()=>maintAttention()||null,html:maintenanceHTML};

// ------------------------------------------------------------------ hooks called by ui.js
LAB.passive.push('box-search','maint-search','maint-show');
LAB.hooks.bindUI=()=>{
  document.querySelectorAll('[data-ui="box-search"]').forEach(el=>el.oninput=()=>{ UI.boxQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="maint-search"]').forEach(el=>el.oninput=()=>{ UI.maintQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="maint-show"]').forEach(el=>el.onchange=()=>{ UI.maintShow=el.value; render(); });
};
LAB.hooks.inventoryView=()=>UI.invView==='boxes'?boxesHTML():'';
LAB.hooks.inventoryActions=()=>invViewToggle();
LAB.hooks.inventoryTools=rows=>`<button class="btn small" data-ui="scan-box">Scan into box</button><button class="btn small" data-ui="labels-inv" ${rows.length?'':'disabled'}>Print labels (${rows.length})</button><button class="btn small ghost" data-ui="tube-list" title="Every tube with its place, as an Excel file">Download list</button>`;
LAB.hooks.labelsButton=(kind,id)=>`<button class="btn small" data-ui="labels-${kind}" data-id="${id}">Labels</button>`;
LAB.hooks.dashboardKpis=()=>{
  const all=state.data.physical_samples||[]; const unplaced=all.filter(s=>!Object.keys(s.location||{}).length).length;
  const boxes=allBoxes().length; const n=maintAttention();
  return `<div class="kpi row-link" data-page="inventory"><div class="label">Tubes</div><div class="value">${all.length}</div><div class="hint">${boxes} box${boxes===1?'':'es'}${unplaced?` · <span class="due-soon">${unplaced} without a location</span>`:''}</div></div>
    <div class="kpi row-link" data-page="maintenance"><div class="label">Equipment needing attention</div><div class="value ${n?'overdue':''}">${n}</div><div class="hint">overdue, due in 30 days, or not usable</div></div>`;
};
LAB.hooks.dashboardActions=()=>`<button class="btn" data-ui="scan-box">Scan into box</button>`;
const samples=()=>state.data.physical_samples||[];
Object.assign(LAB.actions,{
  'inv-view':t=>{ UI.invView=t.dataset.view; render(); },
  'open-box':t=>{ UI.openBox=t.dataset.key; render(); },
  'box-tube':t=>{ UI.invView='tubes'; UI.invQuery=t.dataset.code; UI.invType=''; render(); },
  'print-box':()=>{ const b=allBoxes().find(x=>x.key===UI.openBox); if(!b) return; const w=window.open('','_blank');
    if(!w){ toast('Allow pop-ups for PurifyLog to print the box map.',true); return; }
    w.document.open(); w.document.write(boxPrintPage(b)); w.document.close(); const pb=w.document.getElementById('print'); if(pb) pb.onclick=()=>w.print(); },
  'labels-box':()=>{ const b=allBoxes().find(x=>x.key===UI.openBox); if(!b) return;
    const key=t=>{ const p=parsePos(t.location?.position); return p?p.r*100+p.c:1e6; };
    openLabelDialog([...b.tubes].sort((x,y)=>key(x)-key(y)),`Labels for ${b.loc.box}`); },
  'scan-into-open-box':()=>{ const b=allBoxes().find(x=>x.key===UI.openBox); const [r,c]=b?boxShape(b.tubes):[9,9];
    openScanBox(b?{...b.loc}:undefined,{'9,9':'9x9','8,12':'8x12','10,10':'10x10'}[`${r},${c}`]||'9x9'); },
  'scan-box':()=>openScanBox(),
  'tube-list':async()=>{ await download('/api/tube-list',`PurifyLog_tubes_${new Date().toISOString().slice(0,10)}.xlsx`); toast('Tube list downloaded (Excel): one row per tube, sorted by box and position.'); },
  'labels-inv':()=>openLabelDialog([...(UI.invRows||[])].reverse(),'Print labels'),
  'labels-expr':(t,id)=>{ const e=state.data.expressions.find(x=>x.id===id); openLabelDialog(samples().filter(s=>s.expression_batch_id===id&&!s.pool_id).reverse(),`Labels for ${e?.expression_id||'pellets'}`); },
  'labels-pur':(t,id)=>{ const p=state.data.purifications.find(x=>x.id===id); const ids=new Set(state.data.pools.filter(o=>o.purification_id===id).map(o=>o.id)); openLabelDialog(samples().filter(s=>ids.has(s.pool_id)).reverse(),`Labels for ${p?.purification_id||'pools'}`); },
  'labels-con':(t,id)=>{ const c=state.data.constructs.find(x=>x.id===id); openLabelDialog(samples().filter(s=>s.construct_id===id&&!s.expression_batch_id&&!s.pool_id&&!s.plate_id).reverse(),`Labels for ${c?.internal_id||'stocks'}`); },
  'log-maintenance':t=>{ state.modal={type:'maintenance',title:'Log maintenance',target:t.dataset.target||'',narrow:true}; renderModal(); },
  'maint-all':()=>{ UI.maintAll=true; render(); },
  'delete-maintenance':async(t,id)=>{ const e=(state.data.maintenance_events||[]).find(x=>x.id===id);
    if(!confirm(`Delete the ${e?.kind||''} entry of ${e?.done_on||''}? Dates already copied to the instrument stay as they are.`)) return;
    await api(`/api/maintenance/${id}`,{method:'DELETE'}); await refresh(); toast('Entry deleted.'); },
});
})();
