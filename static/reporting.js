/* EXPERT reporting page: readiness of every record against Supplementary Sheet S2,
 * lab outcome definitions, deposition export and the metadata Excel round trip. */
const reportUi = {preview:null, workbook:null, audit:null, refTemplate:'bacterial', defsDraft:null};
const TEMPLATE_LABEL = {bacterial:'E. coli', insect:'Insect cells', mammalian:'Mammalian cells', cell_free:'Cell-free'};

function reportingHTML(){
  const p=state.report;
  if(!p) return layout('<div class="empty">Loading reporting data…</div>','EXPERT reporting');
  const recs=p.expert_records||[];
  const filt=UI.xFilter;
  const list=recs.filter(r=> filt==='all' ? true : filt==='critical' ? r.missing.some(m=>m.importance==='critical')
    : filt==='negative' ? NEGATIVE.has(r.outcome) : filt==='unset' ? !r.system : r.template===filt);
  const critDone=recs.filter(r=>!r.missing.some(m=>m.importance==='critical')).length;
  const t=aggregateTotals(recs);
  const scores=recs.map(r=>r.score??r.suggested_score).filter(x=>x!=null);
  const avg=scores.length?(scores.reduce((a,b)=>a+b,0)/scores.length).toFixed(1):'–';
  const chip=(k,l,n)=>`<button class="btn small ${filt===k?'primary':''}" data-rep="filter" data-f="${k}">${l}${n!=null?` · ${n}`:''}</button>`;
  const content=`
    <div class="report-intro"><div><p style="margin:0">Each row is one expression batch × purification attempt, scored against the EXPERT template for its expression system. Failed attempts stay in the export. Missing fields never block saving.</p></div>
      <a href="${esc(p.expert.url)}" target="_blank" rel="noopener">EXPERT article ↗</a></div>
    <div class="kpis">
      <div class="kpi"><div class="label">EXPERT records</div><div class="value">${recs.length}</div><div class="hint">${recs.filter(r=>NEGATIVE.has(r.outcome)).length} negative outcomes included</div></div>
      <div class="kpi"><div class="label">Critical fields complete</div><div class="value">${critDone}<small> / ${recs.length}</small></div><div class="hint">records with every critical field</div></div>
      <div class="kpi"><div class="label">Fields filled</div><div class="value">${t.critical[1]+t.highly_enabling[1]?Math.round(100*(t.critical[0]+t.highly_enabling[0])/(t.critical[1]+t.highly_enabling[1])):0}<small>%</small></div><div class="hint">critical + highly enabling</div></div>
      <div class="kpi"><div class="label">Average score (O2)</div><div class="value">${avg}<small> / 10</small></div><div class="hint">entered, or suggested where blank</div></div>
    </div>
    <div class="panel excel-card"><div class="xl-ico">${ICON.excel}</div>
      <div><h3>EXPERT deposition workbook</h3><p>Laid out like Supplementary Sheet S2: one tab per expression system with the six S2 header rows, plus readiness, your outcome definitions and the buffer format. Targets marked confidential are anonymised.</p></div>
      <div class="acts"><button class="btn primary" data-rep="expert-export">${ICON.down}Export EXPERT workbook</button><button class="btn" data-rep="expert-export-anon">${ICON.down}Fully anonymised</button></div></div>

    <div class="section-head"><div><h3>Records</h3><p>Click a row to see what is missing and fill it in.</p></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap">${chip('all','All',recs.length)}${chip('critical','Missing critical',recs.filter(r=>r.missing.some(m=>m.importance==='critical')).length)}${chip('negative','Negative',null)}${Object.entries(TEMPLATE_LABEL).filter(([k])=>recs.some(r=>r.template===k)).map(([k,l])=>chip(k,l,recs.filter(r=>r.template===k).length)).join('')}${recs.some(r=>!r.system)?chip('unset','System not set',recs.filter(r=>!r.system).length):''}</div></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Record</th><th>Template</th><th>Outcome</th><th>Critical</th><th>Highly enabling</th><th>Optional</th><th>Score</th></tr></thead><tbody>
    ${list.length?list.map(r=>{const open=UI.xOpen===r.record_code;return `<tr class="row-link" data-rep="toggle" data-code="${esc(r.record_code)}" aria-expanded="${open}">
        <td><span class="code">${esc(r.record_code)}</span><div class="muted">${esc(r.target||'')}${r.confidential?' · <span class="pill warn">confidential</span>':''}</div></td>
        <td>${esc(TEMPLATE_LABEL[r.template])}${r.system?'':' <span class="pill warn" title="Set the expression system on the expression batch">not set</span>'}${r.scale?`<div class="muted">${esc(pretty(r.scale))}</div>`:''}</td>
        <td>${outcomePill(r.outcome)}</td><td>${meter('critical',r.totals.critical,true)}</td><td>${meter('highly_enabling',r.totals.highly_enabling,true)}</td><td>${meter('optional',r.totals.optional,true)}</td><td>${scoreBadge(r)}</td></tr>
        ${open?`<tr class="xrec-detail"><td colspan="7">${recordDetailHTML(r)}</td></tr>`:''}`;}).join('')
      :`<tr><td colspan="7"><div class="empty">${recs.length?'No records match this filter.':'<strong>No EXPERT records yet</strong>Create an expression batch to start.'}</div></td></tr>`}
    </tbody></table></div></div>
    <p class="muted-note" style="margin-top:8px">Dashed circles are suggested scores: PurifyLog weights critical fields ×3, highly enabling ×2 and optional ×1. EXPERT asks depositor and curator to agree the score (field O2); enter it under the expression's EXPERT details.</p>

    ${outcomeDefinitionsHTML(p)}

    <div class="section-head"><div><h3>Final output by purification</h3><p>Only pools marked as final product are counted.</p></div></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Purification</th><th class="num">Final mass (mg)</th><th class="num">Yield (mg/L)</th><th>Status</th></tr></thead><tbody>${p.yields.length?p.yields.map(y=>`<tr class="row-link" data-action="open-purification" data-id="${y.purification_id}"><td class="code">${esc(y.record_code)}</td><td class="num">${fmt(y.mass_mg)}</td><td class="num">${fmt(y.mg_per_l)}</td><td class="muted">${esc(y.issue||'Calculated from the final pool(s).')}</td></tr>`).join(''):'<tr><td colspan="4" class="muted">No purification records yet.</td></tr>'}</tbody></table></div></div>

    ${fieldReferenceHTML(p)}

    <div class="section-head"><div><h3>Edit metadata in Excel</h3><p>Export every reporting field, edit the Reporting sheet, then import. All rows are checked and shown before saving; a blank cell clears that field.</p></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn" id="reportExport">${ICON.down}Metadata XLSX</button><button class="btn" id="reportCsv">${ICON.down}CSV</button><button class="btn" id="reportImport">${ICON.up}Import XLSX</button><button class="btn" id="reportAudit">Change history</button></div></div>
    ${reportUi.preview?reportPreviewHTML():''}
    ${reportUi.audit?`<div class="panel" style="margin-top:12px"><div class="panel-header"><h3>Latest ${reportUi.audit.length} changes</h3><button class="btn small" id="reportCloseAudit">Close</button></div><div class="report-history">${reportUi.audit.map(a=>`<details><summary>${esc(a.event_at)} · ${esc(a.table_name)} #${a.record_id} · ${esc(a.action)} · ${a.actor_name?`${esc(a.actor_name)}${a.actor_orcid?` (${esc(a.actor_orcid)})`:''}`:'<span class="muted">unattributed</span>'}</summary><div class="report-history-grid"><div><strong>Before</strong><pre>${esc(prettyAudit(a.old_json))}</pre></div><div><strong>After</strong><pre>${esc(prettyAudit(a.new_json))}</pre></div></div></details>`).join('')||'<p>No changes recorded yet.</p>'}</div></div>`:''}
    <p class="muted report-source">${esc(p.expert.note)}</p>`;
  return layout(content,'EXPERT reporting');
}

function recordDetailHTML(r){
  const groups={constructs:'Construct',expressions:'Expression',purifications:'Purification',operations:'Purification steps',pools:'Final pool / quality'};
  const by={}; r.missing.forEach(m=>(by[m.entity||'other']=by[m.entity||'other']||[]).push(m));
  const v=r.values;
  const shown=['T1','E1','E3','E4','E13','P1','P7','P8','P10','Q1','Q2'].filter(k=>v[k]!=null&&v[k]!=='');
  return `<div class="inner">
    <div><h5>Recorded</h5>${shown.length?`<table class="def-table">${shown.map(k=>`<tr><td><span class="eid">${k}</span></td><td>${esc(v[k])}</td></tr>`).join('')}</table>`:'<p class="muted-note">Nothing yet.</p>'}
      <div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap"><button class="btn small" data-ui="open-expression" data-id="${r.expression_id}">Open expression</button>${r.purification_id?`<button class="btn small" data-action="open-purification" data-id="${r.purification_id}">Open purification</button>`:''}</div></div>
    <div style="grid-column:span 2"><h5>Missing (${r.missing.length})</h5>
      ${r.missing.length?Object.entries(by).map(([ent,list])=>`<div style="margin-bottom:10px"><div class="muted" style="font-size:11.5px;font-weight:800;margin-bottom:5px">${esc(groups[ent]||ent)}</div><ul class="missing-list">${list.map(m=>`<li><span class="eid">${esc(m.id)}</span><span class="lab">${esc(m.label)}${m.hint?`<small>${esc(m.hint)}</small>`:''}</span><span class="imp ${m.importance}">${esc(IMP_LABEL[m.importance])}</span><button class="btn small" data-ui="xfill" data-x="${esc(m.id)}" data-entity="${esc(m.entity||'')}" data-key="${esc(m.key||'')}" data-rec="${esc(r.record_code)}">Fill</button></li>`).join('')}</ul></div>`).join('')
        :'<p class="muted-note">Every applicable field is filled.</p>'}
      ${r.not_applicable.length>1?`<p class="muted-note">Not applicable to this record: ${esc(r.not_applicable.filter(x=>x!=='O2').join(', '))}.</p>`:''}
      ${(r.notes||[]).map(n=>`<p class="muted-note">${esc(n)}</p>`).join('')}
    </div></div>`;
}

function outcomeDefinitionsHTML(p){
  const draft=reportUi.defsDraft||(reportUi.defsDraft=(p.outcome_definitions||[]).map(d=>({...d})));
  const stageOpt=v=>p.stages.map(s=>`<option value="${s}" ${v===s?'selected':''}>${esc(pretty(s))}</option>`).join('');
  const outOpt=v=>p.outcomes.map(s=>`<option value="${s}" ${v===s?'selected':''}>${esc(pretty(s))}</option>`).join('');
  return `<div class="section-head"><div><h3>Outcome definitions</h3><p>EXPERT asks each lab to state what counts as success or failure at each stage (small-scale screen, scale-up, purification, quality control). These are exported with your deposition and can be inserted into a record's outcome threshold.</p></div>
      <div style="display:flex;gap:8px"><button class="btn small" data-rep="def-add">Add definition</button><button class="btn small primary" data-rep="def-save">Save definitions</button></div></div>
    <div class="panel"><div class="table-wrap"><table class="def-table" id="defTable"><thead><tr><th style="width:18%">Stage</th><th style="width:16%">Outcome</th><th style="width:22%">Readout</th><th>Definition / threshold</th><th></th></tr></thead><tbody>
      ${draft.map((d,i)=>`<tr data-def="${i}"><td><select data-defk="stage" aria-label="Stage">${stageOpt(d.stage)}</select></td><td><select data-defk="outcome" aria-label="Outcome">${outOpt(d.outcome)}</select></td><td><input data-defk="readout" value="${esc(d.readout||'')}" placeholder="e.g. SDS-PAGE" aria-label="Readout"></td><td><textarea data-defk="definition" rows="1" aria-label="Definition">${esc(d.definition||'')}</textarea></td><td><button class="btn ghost small" data-rep="def-del" data-i="${i}" aria-label="Remove definition">×</button></td></tr>`).join('')||'<tr><td colspan="5" class="muted">No definitions yet.</td></tr>'}
    </tbody></table></div></div>`;
}

function fieldReferenceHTML(p){
  const t=reportUi.refTemplate; const fields=p.s2[t]||[];
  return `<details class="panel" style="margin-top:26px"><summary class="panel-header" style="cursor:pointer;list-style:none"><h3>EXPERT field reference (Supplementary Sheet S2)</h3><span class="muted">${fields.length} fields · click to expand</span></summary>
    <div class="panel-body"><div class="tabs">${Object.entries(TEMPLATE_LABEL).map(([k,l])=>`<button class="${t===k?'active':''}" data-rep="ref" data-t="${k}">${l}</button>`).join('')}</div>
    <div class="table-wrap"><table class="data-table"><thead><tr><th>ID</th><th>Field</th><th>Importance</th><th>What to capture</th><th>Format</th></tr></thead><tbody>
    ${fields.map(f=>`<tr><td><span class="eid">${esc(f.id)}</span></td><td><strong>${esc(f.label)}</strong><div class="muted">${esc(f.group)}</div></td><td><span class="imp ${bucketOf(f.importance)}">${esc(f.importance_text)}</span></td><td class="muted">${esc(f.what)}</td><td class="muted">${esc(f.format)}</td></tr>`).join('')}
    </tbody></table></div></div></details>`;
}

function prettyAudit(s){if(!s)return '—';try{return JSON.stringify(JSON.parse(s),null,2);}catch{return s;}}

function reportPreviewHTML(){
  const p=reportUi.preview;
  return `<div class="panel report-preview"><div class="panel-header"><h3>Import preview · ${p.changes.length} changed records</h3><div><button class="btn" id="reportCancelImport">Cancel</button> <button class="btn primary" id="reportApplyImport" ${!p.can_apply||!p.changes.length?'disabled':''}>Apply changes</button></div></div><div class="panel-body">
    ${p.errors.map(e=>`<p class="report-error">Row ${e.row}: ${esc(e.error)}</p>`).join('')}
    ${p.changes.map(c=>{const keys=[...new Set([...Object.keys(c.before),...Object.keys(c.fields)])].filter(k=>c.before[k]!==c.fields[k]);return `<details><summary>Row ${c.row} · ${esc(c.record_code)} · ${keys.length} fields</summary><table><thead><tr><th>Field</th><th>Before</th><th>After</th></tr></thead><tbody>${keys.map(k=>`<tr><td>${esc(k)}</td><td>${val(c.before[k])}</td><td>${val(c.fields[k])}</td></tr>`).join('')}</tbody></table></details>`;}).join('')}
    ${!p.changes.length&&!p.errors.length?'<p>No metadata changes detected.</p>':''}
    <p class="muted">All rows are validated before saving. If a record changes meanwhile, re-export and preview again.</p></div></div>`;
}

function readDefs(){
  document.querySelectorAll('#defTable [data-def]').forEach(row=>{ const d=reportUi.defsDraft[Number(row.dataset.def)]; if(!d) return;
    row.querySelectorAll('[data-defk]').forEach(el=>{ d[el.dataset.defk]=el.value; }); });
}

function bindReporting(){
  document.querySelectorAll('[data-rep]').forEach(el=>el.onclick=async e=>{
    const a=el.dataset.rep;
    try{
      if(a==='filter'){ UI.xFilter=el.dataset.f; UI.xOpen=null; render(); }
      else if(a==='toggle'){ if(e.target.closest('button')) return; UI.xOpen=UI.xOpen===el.dataset.code?null:el.dataset.code; render(); }
      else if(a==='expert-export'){ await download('/api/expert-export','PurifyLog_EXPERT_deposition.xlsx'); toast('EXPERT workbook downloaded.'); }
      else if(a==='expert-export-anon'){ await download('/api/expert-export?anonymise=1','PurifyLog_EXPERT_deposition_anonymised.xlsx'); toast('Anonymised EXPERT workbook downloaded.'); }
      else if(a==='ref'){ reportUi.refTemplate=el.dataset.t; render(); document.querySelector('details.panel:last-of-type')?.setAttribute('open',''); }
      else if(a==='def-add'){ readDefs(); reportUi.defsDraft.push({stage:'small_scale_screen',outcome:'no_expression',readout:'',definition:''}); render(); }
      else if(a==='def-del'){ readDefs(); reportUi.defsDraft.splice(Number(el.dataset.i),1); render(); }
      else if(a==='def-save'){ readDefs(); el.disabled=true; await api('/api/outcome-definitions',{method:'POST',body:JSON.stringify({items:reportUi.defsDraft})}); reportUi.defsDraft=null; await refresh(); toast('Outcome definitions saved.'); }
    }catch(err){ toast(err.message,true); el.disabled=false; }
  });
  document.querySelectorAll('#defTable [data-defk]').forEach(el=>el.oninput=()=>readDefs());
  const exp=document.getElementById('reportExport');if(exp)exp.onclick=()=>download('/api/excel-export','PurifyLog_metadata.xlsx').catch(e=>toast(e.message,true));
  const csv=document.getElementById('reportCsv');if(csv)csv.onclick=()=>download('/api/reporting-csv','PurifyLog_reporting.csv').catch(e=>toast(e.message,true));
  const imp=document.getElementById('reportImport');if(imp)imp.onclick=async()=>{const file=await pickFile('.xlsx,.ods');if(!file)return;try{if(file.size>25*1024*1024)throw new Error('Workbook exceeds 25 MiB.');const base64=await fileToBase64(file);const preview=await api('/api/excel-import/preview',{method:'POST',body:JSON.stringify({base64})});reportUi.workbook=base64;reportUi.preview=preview;render();document.querySelector('.report-preview')?.scrollIntoView({behavior:'smooth'});}catch(e){toast(e.message,true);}};
  const apply=document.getElementById('reportApplyImport');if(apply)apply.onclick=async()=>{apply.disabled=true;try{const r=await api('/api/excel-import/apply',{method:'POST',body:JSON.stringify({base64:reportUi.workbook,preview_sha256:reportUi.preview.file_sha256})});reportUi.preview=null;reportUi.workbook=null;await refresh();toast(`${r.updated} records updated.`);}catch(e){toast(e.message,true);apply.disabled=false;}};
  const cancel=document.getElementById('reportCancelImport');if(cancel)cancel.onclick=()=>{reportUi.preview=null;reportUi.workbook=null;render();};
  const audit=document.getElementById('reportAudit');if(audit)audit.onclick=async()=>{try{reportUi.audit=await api('/api/audit');render();}catch(e){toast(e.message,true);}};
  const close=document.getElementById('reportCloseAudit');if(close)close.onclick=()=>{reportUi.audit=null;render();};
}
