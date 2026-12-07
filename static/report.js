// PurifyLog experiment reports (core, every edition): conclude a purification and freeze a report written from
// its records (experiment_report.py). Loaded before ui.js: it only registers a panel, two forms and actions in
// PL_EXT; ui.js calls them.
/* global state, UI, esc, api, toast, refresh, render, renderModal, renderWhenFree, me, serverMode, textarea */
window.PL_EXT=window.PL_EXT||{pages:{},modals:{},actions:{},hooks:{},passive:[]};
(function(){
const X=window.PL_EXT;
const cache={}, loading={};

async function load(pid){
  loading[pid]=true; const version=UI.dataVersion;
  try{ cache[pid]={version,data:await api(`/api/reports?purification_id=${pid}`)}; }
  catch(err){ cache[pid]={version,error:err.message}; }
  finally{ loading[pid]=false; }
  renderWhenFree();
}
function when(ts){ return String(ts||'').slice(0,16).replace('T',' ')+' UTC'; }
function short(h){ return String(h||'').slice(0,12); }
function canWrite(){ return !serverMode()||(me()&&me().role!=='readonly'); }

X.hooks.reportPanel=function(p){
  const c=cache[p.id];
  if((!c||c.version!==UI.dataVersion)&&!loading[p.id]) load(p.id);
  const d=c?.data; let body;
  if(!c) body='<p class="muted-note">Loading…</p>';
  else if(c.error) body=`<p class="report-error">${esc(c.error)}</p>`;
  else if(!d.reports.length){
    body=`<p class="muted-note">Not concluded yet. When the experiment is finished, PurifyLog writes the report from these records (construct, expression, every step, chromatograms, pools, tubes, yield and quality) and freezes it, with your name and the date. You can print it or save it as PDF for your notebook or ELN.</p>
      ${canWrite()?`<button class="btn primary small" data-ui="report-new" data-id="${p.id}">Conclude &amp; write report</button>`:''}`;
  } else {
    const latest=d.reports[0];
    const note=d.changed?`<div class="smart-note warn">The records have changed since version ${latest.version} was frozen. Version ${latest.version} stays as it was; write version ${d.next_version} to record the changes.</div>`
      :d.moved_only?`<p class="muted-note">Since version ${latest.version}, only tube locations or pool status changed (not part of the experiment).</p>`
      :`<p class="muted-note">The records match version ${latest.version}.</p>`;
    const row=r=>{
      const ok=r.integrity?.intact;
      const reviewed=r.reviewed_at?`<div class="muted">Reviewed by ${esc(r.reviewed_by_name)} · ${esc(when(r.reviewed_at))}</div>`:'';
      const canReview=serverMode()&&!r.reviewed_at&&ok&&canWrite()&&me()?.person_uid&&me().person_uid!==r.author_uid;
      return `<li class="report-version"><div><strong>Version ${r.version}</strong> · ${esc(when(r.created_at))} · ${esc(r.author_name)}${r.author_orcid?` <span class="muted mono-small">${esc(r.author_orcid)}</span>`:''}
        <div class="muted">Fingerprint <span class="mono-small" title="${esc(r.record_sha256)}">${esc(short(r.record_sha256))}…</span> · ${ok?'<span class="pill ok">intact</span>':`<span class="pill bad" title="${esc((r.integrity?.problems||[]).join('; '))}">altered</span>`}${r.authenticated?' · signed in':''}</div>
        ${r.reason?`<div class="muted">Why: ${esc(r.reason)}</div>`:''}${reviewed}</div>
        <div class="report-actions-row"><button class="btn small" data-ui="report-open" data-id="${r.id}">Open</button>${canReview?`<button class="btn small" data-ui="report-review" data-id="${r.id}">Review</button>`:''}</div></li>`;
    };
    body=`${note}${d.changed&&canWrite()?`<button class="btn primary small" data-ui="report-new" data-id="${p.id}">Write version ${d.next_version}</button>`:''}
      <ol class="report-versions">${d.reports.map(row).join('')}</ol>`;
  }
  const head=d?.reports?.length?`<span class="pill ok">Concluded · v${d.reports[0].version}</span>`:'';
  return `<div class="panel" id="experiment-report"><div class="panel-header"><h3>Experiment report</h3>${head}</div><div class="panel-body">${body}</div></div>`;
};

// ------------------------------------------------------------------ conclude: preview, confirm, freeze
X.modals['report-freeze']={
  wide:true,
  body:m=>`<form id="modalForm" class="form-grid">
    <div class="field full"><div class="report-preview-box"><iframe id="reportPreview" title="Report preview" sandbox="" style="width:100%;height:52vh;border:1px solid var(--line);border-radius:8px;background:#fff"></iframe></div>
      <p class="muted-note" id="reportPreviewNote">Writing the preview…</p></div>
    ${m.version>1?textarea('report_reason',`Why version ${m.version}: what changed`,'',{full:true}):''}
    <div class="field full"><label class="toggle"><input type="checkbox" name="report_confirm"> I confirm this report describes the experiment as it was done.</label></div>
    <p class="muted-note full">Freezing keeps this version unchanged, with ${serverMode()?'your account':'the name chosen at the top right'} as author and today's date. Later changes to the records do not change it; you can write a new version.</p>
  </form>`,
  opened:async()=>{
    const m=state.modal;
    try{
      const r=await api('/api/reports/preview',{method:'POST',body:JSON.stringify({purification_id:m.purificationId})});
      if(state.modal!==m) return;
      const f=document.getElementById('reportPreview'); if(f) f.srcdoc=r.html;
      const n=document.getElementById('reportPreviewNote');
      if(n) n.textContent=r.author?`Version ${r.version}, author ${r.author.display_name}. This is how it will be frozen.`:'Choose who you are (top right) before freezing: the report carries the author\'s name.';
    }catch(err){ const n=document.getElementById('reportPreviewNote'); if(n) n.textContent=err.message; }
  },
  save:async m=>{
    const f=document.getElementById('modalForm');
    const r=await api('/api/reports',{method:'POST',body:JSON.stringify({purification_id:m.purificationId,confirm:!!f.elements.report_confirm?.checked,reason:f.elements.report_reason?.value||''})});
    state.modal=null; await refresh(); toast(`Report version ${r.version} frozen.`);
  },
  hint:'Nothing is frozen until you press the button',
  saveLabel:m=>`Freeze version ${m.version}`
};
X.actions['report-new']=async(t,id)=>{
  const d=cache[id]?.data; const version=d?.next_version||1;
  state.modal={type:'report-freeze',title:`Conclude & write report · version ${version}`,purificationId:id,version}; renderModal();
};
X.actions['report-open']=async(t,id)=>{ window.open(`/api/reports/${id}/page`,'_blank','noopener'); };

// ------------------------------------------------------------------ review (shared server: a second person)
X.modals['report-review']={
  body:m=>`<form id="modalForm" class="form-grid">
    <p class="full">You review version ${esc(m.version)} of ${esc(m.code)}, frozen by ${esc(m.author)}. Open it and read it first.</p>
    ${textarea('review_note','Review note (optional)','',{full:true})}
    <div class="field full"><label class="toggle"><input type="checkbox" name="review_confirm"> I have read this report.</label></div>
  </form>`,
  save:async m=>{
    const f=document.getElementById('modalForm');
    await api(`/api/reports/${m.reportId}/review`,{method:'POST',body:JSON.stringify({note:f.elements.review_note?.value||'',confirm:!!f.elements.review_confirm?.checked})});
    state.modal=null; await refresh(); toast('Review saved.');
  },
  narrow:true,
  saveLabel:()=>'Save review'
};
X.actions['report-review']=async(t,id)=>{
  const r=Object.values(cache).flatMap(c=>c.data?.reports||[]).find(x=>x.id===id); if(!r) return;
  state.modal={type:'report-review',title:'Review report',reportId:id,version:r.version,code:r.purification_code,author:r.author_name,narrow:true}; renderModal();
};
})();
