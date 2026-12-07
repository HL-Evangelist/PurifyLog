// PurifyLog protocols and plans (core, every edition; server side: protocols.py).
// Protocols page (library and editor), "Plan a purification" (overview, then commit), the Plan panel on the
// purification page (steps, results still missing, changes from the plan) and the printable bench sheet.
// Loaded before ui.js: it only registers pages, forms, hooks and actions in PL_EXT; ui.js calls them.
/* global state, UI, esc, api, toast, refresh, render, renderModal, goTo, input, textarea, rawSelect, operationForm,
   formObject, plural, fmtDate, me, serverMode, renderWhenFree, layout */
window.PL_EXT=window.PL_EXT||{pages:{},modals:{},actions:{},hooks:{},passive:[]};
(function(){
const X=window.PL_EXT;
const P={protocols:null,meta:null,loading:false,plans:{},planLoading:{}};
const STATUS_LABEL={draft:'Draft',established:'Established',retired:'Retired'};
const canWrite=()=>!serverMode()||(me()&&me().role!=='readonly');

async function loadProtocols(force){
  if(P.loading||(P.protocols&&!force)) return;
  P.loading=true;
  try{ const r=await api('/api/protocols'); P.protocols=r.protocols; P.meta=r.meta; }
  catch(err){ toast(err.message,true); P.protocols=P.protocols||[]; }
  finally{ P.loading=false; }
  renderWhenFree();
}
function stepName(s){ return s.name||s.type; }
function stepType(s){ return s.type&&s.type!==stepName(s)?` <span class="muted">${esc(s.type)}</span>`:''; } // the kind of step, when the name does not already say it
function versionText(p){ return p.fixed?`Version ${esc(p.version)}, fixed`:`Version ${esc(p.version)}${p.fixed_versions?', changes not fixed yet':''}`; }
function statusPill(st){ return `<span class="pill ${st==='established'?'ok':st==='retired'?'':'info'}">${esc(STATUS_LABEL[st]||st)}</span>`; }
function suggestedFor(type){ return (P.meta?.suggested||{})[type]||(P.meta?.suggested||{})['Other / free text']||[]; }

// ------------------------------------------------------------------ Protocols page
function protocolsHTML(){
  if(!P.protocols){ loadProtocols(); return layout('<div class="panel"><div class="panel-body"><p class="muted-note">Loading…</p></div></div>','Protocols'); }
  if(UI.protoEdit) return layout(editorHTML(UI.protoEdit),UI.protoEdit.uid?'Edit protocol':'New protocol');
  const rows=P.protocols.map(p=>`<div class="proto-card">
      <div class="proto-head"><div><h4>${esc(p.name)}</h4><div class="muted">${versionText(p)} · ${plural(p.steps.length,'step')} · used in ${plural(p.used||0,'plan')}</div></div>${statusPill(p.status)}</div>
      <div class="proto-steps">${p.steps.map((s,i)=>`<span>${i+1}. ${esc(stepName(s))}</span>`).join('<span class="muted"> → </span>')||'<span class="muted">No steps yet</span>'}</div>
      ${p.purpose?`<p class="muted-note">${esc(p.purpose)}</p>`:''}
      <div class="proto-actions">${canWrite()&&p.status!=='retired'?`<button class="btn small primary" data-ui="plan-new" data-uid="${esc(p.uid)}">Plan a purification</button>`:''}
        ${canWrite()?`<button class="btn small" data-ui="proto-edit" data-uid="${esc(p.uid)}">Edit</button>`:''}
        ${p.fixed_versions?`<button class="btn small" data-ui="proto-versions" data-uid="${esc(p.uid)}">Versions</button>`:''}
        <button class="btn small" data-ui="proto-print" data-uid="${esc(p.uid)}">Print</button>
        ${canWrite()&&!p.used?`<button class="btn small ghost" data-ui="proto-delete" data-uid="${esc(p.uid)}">Delete</button>`:''}</div>
    </div>`).join('');
  const actions=canWrite()?'<button class="btn" data-ui="plan-new">Plan a purification</button><button class="btn primary" data-ui="proto-new">New protocol</button>':'';
  return layout(`<div class="panel"><div class="panel-body"><p class="muted-note">A protocol is a recipe you can reuse: the steps, the settings each starts from, the results to record at each step, what to prepare and what the final product must have. Plan a purification from one, follow it step by step, and see what is still missing. To turn a purification you have already done into a protocol, or into the next version of the protocol it followed, open it and use <b>Save as protocol</b>.</p>
    <p class="muted-note">A version is <b>fixed</b> when the protocol becomes established or is first used by a plan: it never changes afterwards, and each plan names the version it followed. Changing a fixed protocol writes the next version, with a note saying what changed.</p>
    ${P.protocols.length?`<div class="proto-list">${rows}</div>`:'<div class="empty"><strong>No protocols yet</strong>Write one with New protocol, or save a finished purification as a protocol.</div>'}</div></div>`,'Protocols',actions);
}

function editorHTML(d){
  const finals=(P.meta?.final||[]).map(f=>`<label class="toggle"><input type="checkbox" name="proto_final" value="${esc(f.key)}" data-ui="proto-final" ${d.final.includes(f.key)?'checked':''}> ${esc(f.label)}</label>`).join('');
  const steps=d.steps.map((s,i)=>`<div class="proto-step"><div class="op-num">${i+1}</div><div class="proto-step-body">
      <strong>${esc(stepName(s))}</strong>${stepType(s)}
      <div class="muted">${Object.entries(s.defaults||{}).slice(0,6).map(([k,v])=>`${esc((P.meta?.labels||{})[k]||k.replace(/_/g,' '))}: ${esc(v)}`).join(' · ')||'No settings'}</div>
      <div class="muted">Record: ${(s.record||[]).map(r=>esc(r.label)).join(', ')||'nothing'}${(s.materials||[]).length?` · Prepare: ${s.materials.map(esc).join(', ')}`:''}</div></div>
      <div class="proto-step-tools"><button class="btn small" data-ui="proto-step-edit" data-id="${i}">Edit</button><button class="btn small ghost" data-ui="proto-step-move" data-id="${i}" data-dir="-1" aria-label="Move up">↑</button><button class="btn small ghost" data-ui="proto-step-move" data-id="${i}" data-dir="1" aria-label="Move down">↓</button><button class="btn small ghost" data-ui="proto-step-remove" data-id="${i}" aria-label="Remove step">×</button></div></div>`).join('');
  return `<div class="panel"><div class="panel-header"><h3>${d.uid?'Edit protocol':'New protocol'}</h3><span style="display:flex;gap:6px"><button class="btn small" data-ui="proto-cancel">Cancel</button><button class="btn small primary" data-ui="proto-save">Save protocol</button></span></div>
    <div class="panel-body"><div class="form-grid" id="protoForm">
      ${input('proto_name','Name',d.name||'',{full:true})}
      ${rawSelect('proto_status','Status',[{value:'draft',label:'Draft'},{value:'established',label:'Established'},{value:'retired',label:'Retired'}],d.status||'draft')}
      ${input('proto_reference','Reference (SOP, DOI, ELN page)',d.reference||'')}
      ${textarea('proto_purpose','What it is for',d.purpose||'',{full:true})}
      ${d.uid?`<div class="full proto-version-note">${d.fixed?`<b>Version ${esc(d.version)} is fixed</b> (${d.status==='established'?'established':'used by a plan'}). If you change the steps, settings, results to record, purpose or reference, saving writes <b>version ${esc(d.version+1)}</b>; the plans already made keep version ${esc(d.version)}.`
        :`Version ${esc(d.version)}, not fixed yet: it is fixed when the protocol becomes established or is first used by a plan.`}</div>
      ${textarea('change_note',d.fixed?`What changed in version ${d.version+1}, and why`:`What changed in version ${d.version}`,d.change_note||'',{full:true})}`:''}
    </div>
    <div class="section-title">Steps</div>
    ${steps||'<p class="muted-note">No steps yet.</p>'}
    <button class="btn small primary" data-ui="proto-step-add" style="margin-top:8px">Add step</button>
    <div class="section-title">The final product must have</div><div class="proto-finals">${finals}</div></div></div>`;
}

function readEditor(){
  const d=UI.protoEdit; const f=document.getElementById('protoForm'); if(!d||!f) return d;
  d.name=f.querySelector('[name="proto_name"]').value; d.status=f.querySelector('[name="proto_status"]').value||'draft';
  d.reference=f.querySelector('[name="proto_reference"]').value; d.purpose=f.querySelector('[name="proto_purpose"]').value;
  const note=f.querySelector('[name="change_note"]'); if(note) d.change_note=note.value;
  d.final=[...document.querySelectorAll('input[name="proto_final"]:checked')].map(x=>x.value);
  return d;
}

X.pages.protocols={label:'Protocols',group:'workflow',html:protocolsHTML};
X.passive.push('proto-final');
X.actions['proto-new']=async()=>{ await loadProtocols(); UI.protoEdit={name:'',status:'draft',purpose:'',reference:'',steps:[],final:[...(P.meta?.default_final||[])]}; render(); };
X.actions['proto-edit']=async t=>{ const p=P.protocols.find(x=>x.uid===t.dataset.uid); if(p){ UI.protoEdit=JSON.parse(JSON.stringify(p)); render(); } };
X.actions['proto-cancel']=async()=>{ UI.protoEdit=null; render(); };
X.actions['proto-delete']=async t=>{
  const p=P.protocols.find(x=>x.uid===t.dataset.uid); if(!p) return;
  if(!confirm(`Delete the protocol "${p.name}"${p.fixed_versions?' and its fixed versions':''}? Nobody has used it in a plan.`)) return;
  await api('/api/protocols/delete',{method:'POST',body:JSON.stringify({uid:p.uid})}); await loadProtocols(true); toast('Protocol deleted.');
};
X.actions['proto-save']=async()=>{
  const d=readEditor(); if(!d.name.trim()){ toast('Give the protocol a name.',true); return; }
  const saved=await api('/api/protocols',{method:'POST',body:JSON.stringify(d)});
  UI.protoEdit=null; await loadProtocols(true);
  toast(`Protocol "${saved.name}" saved: version ${saved.version}${saved.fixed?', fixed':''}.`);
};
X.actions['proto-step-add']=async()=>{ readEditor(); openStepModal({target:'protocol',index:-1}); };
X.actions['proto-step-edit']=async(t,id)=>{ readEditor(); openStepModal({target:'protocol',index:id,step:UI.protoEdit.steps[id]}); };
X.actions['proto-step-move']=async(t,id)=>{ readEditor(); const s=UI.protoEdit.steps, j=id+Number(t.dataset.dir); if(j<0||j>=s.length) return; [s[id],s[j]]=[s[j],s[id]]; render(); };
X.actions['proto-step-remove']=async(t,id)=>{ readEditor(); UI.protoEdit.steps.splice(id,1); render(); };
X.actions['proto-from-pur']=async(t,id)=>{
  const r=await api(`/api/protocols/from-purification?purification_id=${id}`); await loadProtocols();
  state.modal={type:'proto-from-run',title:'Save as protocol',run:r}; renderModal();
};
function fromRunVariant(){
  const f=document.getElementById('modalForm'); const keep=f?.querySelector('[name="keep_not_done"]');
  return keep&&keep.checked?'kept':'run';
}
function fromRunRefresh(){
  const f=document.getElementById('modalForm'); if(!f) return;
  const asVersion=(f.querySelector('[name="from_run_as"]:checked')||{}).value==='version';
  f.querySelectorAll('[data-variant]').forEach(x=>{ x.hidden=!asVersion||x.dataset.variant!==fromRunVariant(); });
  const k=f.querySelector('.from-run-keep'); if(k) k.hidden=!asVersion;
}
X.modals['proto-from-run']={
  body:m=>{
    const r=m.run, src=r.source;
    const usable=src&&src.status!=='retired';
    const lists=usable?Object.entries(src.variants).map(([key,v])=>`<div class="full" data-variant="${key}"><h4>What would change in “${esc(src.name)}”</h4><ul>${v.changes.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></div>`).join(''):'';
    const choice=usable?`<div class="field full"><label>Save these steps as</label>
        <label class="toggle"><input type="radio" name="from_run_as" value="version" checked> Version ${esc(src.next_version)} of “${esc(src.name)}”, the protocol this purification followed</label>
        <label class="toggle"><input type="radio" name="from_run_as" value="new"> A new protocol</label></div>
        ${src.variants.kept?`<div class="field full from-run-keep"><label class="toggle"><input type="checkbox" name="keep_not_done" checked> Keep the protocol's steps that this run did not do (${esc(r.not_done.join(', '))})</label></div>`:''}
        ${lists}`
      :`<input type="hidden" name="from_run_as" value="new">`;
    return `<form id="modalForm" class="form-grid">
      <p class="muted-note full">The steps of ${esc(r.purification_code)} as they were done, in order, with the settings recorded at each step${src||r.not_done.length?' and the results the plan asked to record':''}. Nothing is saved yet: the protocol opens in the editor to check before saving.</p>
      ${choice}
      ${r.not_done.length&&!usable?`<p class="full report-error">Planned but not done in this run, so left out: ${esc(r.not_done.join(', '))}. Add them in the editor if they belong in the protocol.</p>`:''}
      ${r.draft.steps.length?'':'<p class="full report-error">This purification has no recorded steps yet.</p>'}</form>`;
  },
  opened:()=>{ const f=document.getElementById('modalForm'); f?.addEventListener('change',fromRunRefresh); fromRunRefresh(); },
  save:async m=>{
    const r=m.run; const f=document.getElementById('modalForm');
    const as=(f.querySelector('[name="from_run_as"]:checked')||f.querySelector('[name="from_run_as"]')).value;
    if(as==='version'){
      const cur=P.protocols.find(p=>p.uid===r.source.uid); if(!cur) throw new Error('The protocol is no longer there.');
      const v=r.source.variants[fromRunVariant()];
      UI.protoEdit={...JSON.parse(JSON.stringify(cur)),steps:v.steps,final:r.draft.final,change_note:v.note};
    } else UI.protoEdit=JSON.parse(JSON.stringify(r.draft));
    state.modal=null; renderModal(); goTo({page:'protocols'});
    toast('Check the steps, what to record and the note, then save the protocol.');
  },
  saveLabel:()=>'Open in the editor',
  hint:'Nothing is saved until you save the protocol'
};
X.actions['proto-print']=async t=>{ window.open(`/api/protocols/${encodeURIComponent(t.dataset.uid)}/page`,'_blank','noopener'); };
X.actions['proto-versions']=async t=>{
  const r=await api(`/api/protocols/${encodeURIComponent(t.dataset.uid)}/versions`);
  state.modal={type:'proto-versions',title:`Versions · ${r.protocol.name}`,data:r}; renderModal();
};
X.actions['proto-version-open']=async t=>{ window.open(`/api/protocols/${encodeURIComponent(t.dataset.uid)}/page?version=${encodeURIComponent(t.dataset.version)}`,'_blank','noopener'); };
X.modals['proto-versions']={
  wide:true, readOnly:true,
  body:m=>{
    const r=m.data, uid=r.protocol.uid;
    const item=v=>`<div class="proto-version"><div class="proto-version-head"><b>Version ${esc(v.version)}</b>
        <span class="muted">fixed ${fmtDate(v.fixed_at)}${v.fixed_by_name?` by ${esc(v.fixed_by_name)}`:''} · used in ${plural(v.used,'plan')} · fingerprint <span class="mono">${esc(v.content_sha256.slice(0,12))}</span></span>
        ${v.intact?'':'<span class="pill bad">Altered outside PurifyLog</span>'}
        <button class="btn small" data-ui="proto-version-open" data-uid="${esc(uid)}" data-version="${esc(v.version)}">Open</button></div>
      ${v.change_note?`<p>${esc(v.change_note)}</p>`:''}
      <ul class="proto-changes">${v.changes.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></div>`;
    const w=r.working?`<div class="proto-version working"><div class="proto-version-head"><b>Version ${esc(r.working.version)}</b> <span class="pill info">not fixed yet</span>
        <span class="muted">fixed when the protocol becomes established or is used by a plan</span></div>
      ${r.working.change_note?`<p>${esc(r.working.change_note)}</p>`:''}<ul class="proto-changes">${r.working.changes.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></div>`:'';
    return `<p class="muted-note">A fixed version never changes. Its fingerprint (SHA-256 of the steps, settings, results to record and final product) shows that it is the version a plan followed.</p>${w}${r.versions.map(item).join('')}`;
  }
};

// ------------------------------------------------------------------ step form (operation form + what to record)
function recordListHTML(type,step){
  const chosen=new Set((step?.record||[]).filter(r=>r.kind!=='custom').map(r=>`${r.kind}:${r.key}`));
  const fresh=!step||step.type!==type;
  return suggestedFor(type).map(r=>{ const v=`${r.kind}:${r.key}`; return `<label class="toggle"><input type="checkbox" name="step_record" value="${esc(v)}" data-label="${esc(r.label)}" ${fresh||chosen.has(v)?'checked':''}> ${esc(r.label)}</label>`; }).join('');
}
function openStepModal(m){
  const s=m.step||{};
  const prefill={...(s.defaults||{}),operation_type:s.type||'',custom_operation_name:s.type==='Other / free text'?s.name:''};
  state.modal={type:'protocol-step',title:m.target==='plan'?'Add a step to the plan':(m.index>=0?`Step ${m.index+1}`:'New step'),...m,prefill}; renderModal();
}
X.modals['protocol-step']={
  wide:true,
  body:m=>{
    const s=m.step||{}; const custom=(s.record||[]).filter(r=>r.kind==='custom').map(r=>r.label).join('\n');
    const extra=`<div class="section-title full">Plan for this step</div>
      ${input('step_name','Step name',s.name||'',{full:true})}
      <div class="field full"><label>Results to record</label><div class="step-record-list" id="stepRecordList">${recordListHTML(s.type||'',s)}</div></div>
      ${textarea('step_custom','Other results to record (one per line)',custom,{full:true})}
      ${textarea('step_materials','Materials to prepare (one per line)',(s.materials||[]).join('\n'),{full:true})}
      ${textarea('step_notes','Notes for this step',s.notes||'',{full:true})}`;
    const form=operationForm(m.prefill||{});
    return `<div class="protocol-step-form"><p class="muted-note">The settings below are what the step starts from; the results ticked are what must be recorded when it is done.</p>${form.replace(/<\/form>\s*$/,`${extra}</form>`)}</div>`;
  },
  opened:()=>{
    const sel=document.getElementById('operationTypeSelect');
    if(sel) sel.addEventListener('change',()=>{ const l=document.getElementById('stepRecordList'); if(l) l.innerHTML=recordListHTML(sel.value,null); });
  },
  save:async m=>{
    const form=document.getElementById('modalForm'); const data=formObject(form);
    if(!data.operation_type){ throw new Error('Choose the kind of step.'); }
    const record=[...form.querySelectorAll('input[name="step_record"]:checked')].map(x=>{ const [kind,key]=x.value.split(':'); return {kind,key,label:x.dataset.label}; });
    (data.step_custom||'').split('\n').map(x=>x.trim()).filter(Boolean).forEach(label=>record.push({kind:'custom',key:'',label}));
    const defaults={};
    for(const [k,v] of Object.entries(data)){
      if(['step_name','step_record','step_custom','step_materials','step_notes','purification_id','plan_step_uid','operation_type','notes'].includes(k)) continue;
      if(/^(phase_|run_)/.test(k)||v===null||v==='') continue;
      defaults[k]=v;
    }
    const name=(data.step_name||'').trim()||(data.operation_type==='FPLC chromatography'?(data.fplc_technique||'Chromatography'):data.operation_type==='Other / free text'?(data.custom_operation_name||'Step'):data.operation_type);
    const step={uid:m.step?.uid,type:data.operation_type,name,defaults,record,
                materials:(data.step_materials||'').split('\n').map(x=>x.trim()).filter(Boolean),notes:(data.step_notes||'').trim()};
    if(m.target==='plan'){
      await api('/api/plan/add-step',{method:'POST',body:JSON.stringify({purification_id:m.purificationId,step})});
      state.modal=null; await refresh(); toast('Step added to the plan.'); return;
    }
    if(m.index>=0) UI.protoEdit.steps[m.index]=step; else UI.protoEdit.steps.push(step);
    state.modal=null; renderModal(); render();
  },
  saveLabel:m=>m.target==='plan'?'Add to plan':'Keep step'
};

// ------------------------------------------------------------------ plan a purification: overview, then commit
function overviewHTML(o){
  if(!o) return '';
  const steps=o.steps.map(s=>`<li><strong>${esc(stepName(s))}</strong>${stepType(s)}
      ${s.settings.length?`<div class="muted">${s.settings.slice(0,6).map(x=>`${esc(x.label)}: ${esc(x.value)}`).join(' · ')}</div>`:''}
      ${s.record.length?`<div>Record: ${s.record.map(r=>esc(r.label)).join(', ')}</div>`:''}</li>`).join('');
  const prep=o.prepare.map(x=>`<li>${esc(x.what)} <span class="muted">(${esc(x.steps.join(', '))})</span></li>`).join('');
  const eq=o.equipment.map(x=>`<li>${esc(x.what)} <span class="muted">(${esc(x.steps.join(', '))})</span>${x.warning?` <span class="pill bad">${esc(x.warning)}</span>`:''}</li>`).join('');
  return `<div class="plan-overview">
    <div class="plan-ov-head">${o.mode==='protocol'?`Protocol <b>${esc(o.protocol.name)}</b> · version ${esc(o.protocol.version)} · ${esc(STATUS_LABEL[o.protocol.status]||o.protocol.status)}`:'<b>Exploratory</b>: no protocol; add steps to the plan as you go.'} · ${plural(o.results_to_record,'result')} to record</div>
    ${steps?`<h4>Steps</h4><ol class="plan-ov-steps">${steps}</ol>`:''}
    ${prep?`<h4>Prepare</h4><ul>${prep}</ul>`:''}
    ${eq?`<h4>Equipment</h4><ul>${eq}</ul>`:''}
    ${o.final.length?`<h4>The final product must have</h4><ul>${o.final.map(f=>`<li>${esc(f.label)}</li>`).join('')}</ul>`:''}</div>`;
}
async function refreshPreview(){
  const f=document.getElementById('modalForm'); const box=document.getElementById('planPreview'); if(!f||!box) return;
  const proto=f.elements.plan_protocol.value;
  try{ const o=await api('/api/plan/preview',{method:'POST',body:JSON.stringify(proto&&proto!=='exploratory'?{protocol_uid:proto}:{steps:[]})}); box.innerHTML=overviewHTML(o); }
  catch(err){ box.innerHTML=`<p class="report-error">${esc(err.message)}</p>`; }
}
X.modals['plan-new']={
  wide:true,
  body:m=>{
    const ex=(state.data.expressions||[]).map(e=>({value:String(e.id),label:`${e.expression_id} · ${e.construct_target||''}`}));
    const protos=(P.protocols||[]).filter(p=>p.status!=='retired').map(p=>({value:p.uid,label:`${p.name} · v${p.version} · ${STATUS_LABEL[p.status]}`}));
    return `<form id="modalForm" class="form-grid">
      ${rawSelect('plan_expression','Expression batch',ex,String(m.expressionId||''),{full:true})}
      ${rawSelect('plan_protocol','Protocol',[{value:'exploratory',label:'Exploratory: no protocol, add steps as you go'},...protos],m.protocolUid||'exploratory',{full:true})}
      ${input('plan_date','Planned date',new Date().toISOString().slice(0,10),{type:'date'})}
      ${input('plan_starting_material','Starting material','')}
      ${textarea('plan_notes','Notes','',{full:true})}
      <div class="full" id="planPreview"><p class="muted-note">Writing the overview…</p></div></form>`;
  },
  opened:()=>{ const f=document.getElementById('modalForm'); f?.elements.plan_protocol?.addEventListener('change',refreshPreview); refreshPreview(); },
  save:async()=>{
    const f=document.getElementById('modalForm'); const proto=f.elements.plan_protocol.value;
    if(!f.elements.plan_expression.value) throw new Error('Choose the expression batch.');
    const r=await api('/api/plan',{method:'POST',body:JSON.stringify({expression_batch_id:Number(f.elements.plan_expression.value),
      protocol_uid:proto&&proto!=='exploratory'?proto:null,purification_date:f.elements.plan_date.value||null,
      starting_material:f.elements.plan_starting_material.value||null,notes:f.elements.plan_notes.value||null})});
    state.modal=null; renderModal(); await refresh(); goTo({page:'purifications',selectedPurification:r.purification_id});
    toast(`Plan committed: ${r.purification_code}. Record each step as you do it.`);
  },
  hint:'Nothing is created until you commit',
  saveLabel:()=>'Commit plan'
};
X.actions['plan-new']=async t=>{
  await loadProtocols(true);
  state.modal={type:'plan-new',title:'Plan a purification',protocolUid:t.dataset.uid||'',expressionId:t.dataset.expression||''}; renderModal();
};

// ------------------------------------------------------------------ the plan on the purification page
async function loadPlan(pid){
  P.planLoading[pid]=true; const version=UI.dataVersion;
  try{ P.plans[pid]={version,plan:(await api(`/api/plan?purification_id=${pid}`)).plan}; }
  catch(err){ P.plans[pid]={version,error:err.message}; }
  finally{ P.planLoading[pid]=false; }
  renderWhenFree();
}
X.hooks.planPanel=function(p){
  const c=P.plans[p.id];
  if((!c||c.version!==UI.dataVersion)&&!P.planLoading[p.id]) loadPlan(p.id);
  if(!c) return '';
  if(c.error) return `<div class="panel"><div class="panel-body"><p class="report-error">${esc(c.error)}</p></div></div>`;
  const plan=c.plan; if(!plan) return '';
  const tick=ok=>ok?'<span class="plan-ok" aria-label="recorded">✓</span>':'<span class="plan-miss" aria-label="missing">○</span>';
  const step=s=>{
    const custom=s.results.filter(r=>r.kind==='custom');
    return `<div class="plan-step ${s.operation_id?'done':''}"><div class="op-num">${s.no}</div><div class="plan-step-body">
      <div><strong>${esc(stepName(s))}</strong>${stepType(s)} ${s.operation_id?`<span class="pill ok">recorded as step ${esc(s.operation_no)}</span>`:'<span class="pill">to do</span>'}${s.added_after_commit?' <span class="pill info">added after commit</span>':''}</div>
      <ul class="plan-results">${s.results.map(r=>`<li>${tick(r.recorded)} ${esc(r.label)}</li>`).join('')}</ul>
      ${custom.length?`<div class="plan-custom">${custom.map(r=>`<label class="field"><span>${esc(r.label)}</span><input name="custom_result" data-step="${esc(s.uid)}" data-label="${esc(r.label)}" value="${esc(r.value||'')}"></label>`).join('')}</div>`:''}
      ${s.deviations.length?`<div class="plan-dev"><b>Changes from the plan:</b> ${s.deviations.map(d=>`${esc(d.label)} ${esc(d.planned)} → ${esc(d.recorded??'empty')}`).join('; ')}
        <label class="field"><span>Why</span><textarea name="deviation_note" data-step="${esc(s.uid)}" rows="2">${esc(s.deviation_note||'')}</textarea></label></div>`:''}
      <div class="plan-step-tools">${canWrite()?(s.operation_id?`<button class="btn small" data-action="edit-operation" data-id="${s.operation_id}">Open step</button>`:`<button class="btn small primary" data-ui="plan-record" data-step="${esc(s.uid)}" data-id="${p.id}">Record this step</button>`):''}
        ${canWrite()&&(custom.length||s.deviations.length)?`<button class="btn small" data-ui="plan-step-save" data-step="${esc(s.uid)}" data-id="${p.id}">Save notes</button>`:''}</div></div></div>`;
  };
  const now=plan.protocol_now;
  const head=plan.mode==='protocol'?`Protocol <b>${esc(plan.protocol_name)}</b> version ${esc(plan.protocol_version)} (${esc(STATUS_LABEL[plan.protocol_status]||plan.protocol_status||'')}${plan.protocol_sha256?`, fingerprint <span class="mono">${esc(plan.protocol_sha256.slice(0,12))}</span>`:''})${now&&now.version>plan.protocol_version?`; the protocol is now at version ${esc(now.version)}`:''}`
    :'<b>Exploratory</b> plan. When it works, <b>Save as protocol</b> (top of the page) turns the steps into a protocol';
  return `<div class="panel" id="purification-plan"><div class="panel-header"><h3>Plan</h3><span style="display:flex;gap:6px;align-items:center">
      <span class="pill ${plan.complete?'ok':'info'}">${plan.results_done} of ${plan.results_total} results</span>
      <button class="btn small" data-ui="plan-sheet" data-id="${p.id}">Bench sheet</button>${canWrite()?`<button class="btn small" data-ui="plan-add-step" data-id="${p.id}">Add step</button>`:''}</span></div>
    <div class="panel-body"><p class="muted-note">${head}. ${plan.complete?'Everything the plan asks for is recorded.':'Record each step as you do it; the circles are results still missing.'}</p>
      ${plan.steps.map(step).join('')||'<p class="muted-note">No steps yet: add the first one.</p>'}
      ${plan.final_status.length?`<div class="section-title">Final product</div><ul class="plan-results">${plan.final_status.map(f=>`<li>${tick(f.recorded)} ${esc(f.label)}</li>`).join('')}</ul>`:''}
      ${plan.unplanned.length?`<p class="muted-note">Not in the plan: ${plan.unplanned.map(u=>`step ${esc(u.operation_no)} (${esc(u.type)})`).join(', ')}.</p>`:''}</div></div>`;
};
X.hooks.purificationActions=p=>canWrite()?`<button class="btn" data-ui="proto-from-pur" data-id="${p.id}">Save as protocol</button>`:'';
X.hooks.purificationsActions=()=>canWrite()?'<button class="btn small primary" data-ui="plan-new">Plan a purification</button>':'';
X.actions['plan-record']=async(t,id)=>{
  const plan=P.plans[id]?.plan; const s=plan?.steps.find(x=>x.uid===t.dataset.step); if(!s) return;
  state.modal={type:'operation',title:`Record step ${s.no} · ${s.name}`,prefill:{...s.defaults,operation_type:s.type,
    custom_operation_name:s.type==='Other / free text'?s.name:'',purification_id:id,plan_step_uid:s.uid}}; renderModal();
};
X.actions['plan-step-save']=async(t,id)=>{
  const uid=t.dataset.step; const custom={};
  document.querySelectorAll(`input[name="custom_result"][data-step="${CSS.escape(uid)}"]`).forEach(x=>{ custom[x.dataset.label]=x.value; });
  const note=document.querySelector(`textarea[name="deviation_note"][data-step="${CSS.escape(uid)}"]`);
  await api('/api/plan/step',{method:'POST',body:JSON.stringify({purification_id:id,step_uid:uid,custom_results:custom,...(note?{deviation_note:note.value}:{})})});
  await refresh(); toast('Saved.');
};
X.actions['plan-add-step']=async(t,id)=>{ await loadProtocols(); openStepModal({target:'plan',index:-1,purificationId:id}); };
X.actions['plan-sheet']=async(t,id)=>{ window.open(`/api/plan/${id}/bench-sheet`,'_blank','noopener'); };
})();
