/* PurifyLog 0.3/0.4 interface layer.
 *
 * Loaded after the original script in index.html. Function declarations here
 * replace earlier ones with the same name (layout, render, toast, pages), and
 * the original forms (constructs, expressions, FPLC operations…) are reused.
 *
 * Key behaviours
 *  - The page and the modal render separately: re-rendering the page never
 *    wipes what someone is typing in a form, and save errors keep the form.
 *  - EXPERT (Supplementary Sheet S2) fields are edited from the record they
 *    belong to, filtered by expression system, with importance shown.
 */
const UI = {alnOpen:{}, attemptsOpen:{}, history:{}, historyLoading:{}, historyAll:{}, lastModal:null, lastPageKey:null, labTab:'instruments', labQuery:'', inv:null, invFile:null,
            search:'', searchIdx:0, xOpen:null, xFilter:'all', defs:null, modalSnapshot:'',
            userUid:'', userPrompted:false, dataVersion:0, similar:{}, similarLoading:{}, seqQuery:'', seqResult:null, mlMode:'confidential',
            pageLimit:{}, pageSig:{}, purQuery:''};

const ICON = {
  search:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  excel:'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 8l8 8M16 8l-8 8"/></svg>',
  down:'<svg class="ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v12M6 10l6 6 6-6M5 20h14"/></svg>',
  up:'<svg class="ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20V8M6 14l6-6 6 6M5 4h14"/></svg>',
  chev:'<svg class="chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6"/></svg>',
};
const SYSTEM_LABEL = {bacterial:'E. coli / bacterial', insect:'Insect cells', mammalian:'Mammalian cells', cell_free:'Cell-free', yeast:'Yeast', plant:'Plant', other:'Other'};
const TEMPLATE_OF = s => ({bacterial:'bacterial',insect:'insect',mammalian:'mammalian',cell_free:'cell_free'}[s]||'bacterial');
const IMP_LABEL = {critical:'Critical', highly_enabling:'Highly enabling', optional:'Optional'};
const NEGATIVE = new Set(['failure','no_expression','low_yield','insoluble','precipitated','aggregated','degraded']);
const pretty = v => String(v ?? '').replaceAll('_',' ');
const bucketOf = level => String(level||'').startsWith('critical') ? 'critical' : String(level||'').startsWith('highly') ? 'highly_enabling' : 'optional';

// ------------------------------------------------------------------ helpers
function metaOf(entity, id){
  const r=(state.report?.records||[]).find(x=>x.entity_type===entity&&x.record_id===id);
  return r ? {fields:r.fields||{}, revision:r.revision} : {fields:{}, revision:0};
}
function xRecords(){ return state.report?.expert_records||[]; }
function systemOfExpression(eid){ return metaOf('expressions',eid).fields.expression_system||''; }
function outcomePill(o){
  if(!o||o==='not_assessed') return `<span class="pill">not assessed</span>`;
  const cls = o==='success'?'ok':NEGATIVE.has(o)?'bad':'warn';
  return `<span class="pill dot ${cls}">${esc(pretty(o))}</span>`;
}
function meter(level, pair, compact=false){
  const [a,b]=pair||[0,0]; const pct=b?Math.round(100*a/b):100;
  return `<div class="meter ${level} ${a===b?'done':''}" title="${esc(IMP_LABEL[level])}: ${a} of ${b} fields">
    <div class="lbl"><span>${compact?'':esc(IMP_LABEL[level])}</span><span>${b?`${a}/${b}`:'–'}</span></div><div class="bar"><span style="width:${pct}%"></span></div></div>`;
}
function scoreBadge(rec){
  const s=rec.score??rec.suggested_score; if(s==null) return '–';
  const cls=s>=8?'s-hi':s>=5?'s-mid':'s-lo';
  return `<span class="score ${cls} ${rec.score==null?'suggested':''}" title="${rec.score!=null?'Entered EXPERT score (O2)':'Suggested score (dashed). Enter the agreed score in the expression\'s EXPERT details.'}">${s}</span>`;
}
function aggregateTotals(recs){
  const t={critical:[0,0],highly_enabling:[0,0],optional:[0,0]};
  recs.forEach(r=>Object.entries(r.totals||{}).forEach(([k,[a,b]])=>{t[k][0]+=a;t[k][1]+=b;}));
  return t;
}
// Long lists show PAGE_SIZE rows at a time, so a lab with thousands of tubes still gets a quick, scrollable page.
// The limit resets whenever the filter changes (sig).
const PAGE_SIZE=200;
const plural=(n,word)=>`${n} ${word}${n===1?'':'s'}`;
function paged(key,rows,sig=''){
  if(UI.pageSig[key]!==sig){ UI.pageSig[key]=sig; UI.pageLimit[key]=PAGE_SIZE; }
  const limit=UI.pageLimit[key]||PAGE_SIZE;
  if(rows.length<=limit) return {rows,footer:''};
  const left=rows.length-limit;
  return {rows:rows.slice(0,limit),footer:`<div class="pager"><span class="muted">Showing ${limit} of ${rows.length}. Filter to narrow the list, or</span>
    <button class="btn small" data-ui="page-more" data-key="${key}">Show ${Math.min(PAGE_SIZE,left)} more</button>
    <button class="btn small ghost" data-ui="page-all" data-key="${key}">Show all ${rows.length}</button></div>`};
}
function dlist(pairs){ return `<dl class="definition">${pairs.filter(([,v])=>v!==undefined).map(([k,v])=>`<dt>${esc(k)}</dt><dd>${v===null||v===''?'—':v}</dd>`).join('')}</dl>`; }
function fmtDate(s){ return s?esc(String(s).slice(0,10)):'—'; }
function daysUntil(iso){ if(!iso) return null; const d=new Date(iso+'T00:00:00'); if(isNaN(d)) return null; return Math.round((d-new Date(new Date().toDateString()))/86400000); }
function download(path, filename){
  return fetch(path).then(async r=>{ if(!r.ok) throw new Error((await r.text())||'Download failed');
    const url=URL.createObjectURL(await r.blob()); const a=document.createElement('a'); a.href=url; a.download=filename; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1500); });
}
function pickFile(accept){
  return new Promise(resolve=>{ const i=document.createElement('input'); i.type='file'; i.accept=accept; i.onchange=()=>resolve(i.files?.[0]||null); i.click(); });
}

// ------------------------------------------------------------------ toast (no page re-render)
function toast(message, error=false){
  let root=document.getElementById('toast-root');
  if(!root){ root=document.createElement('div'); root.id='toast-root'; root.setAttribute('role','status'); root.setAttribute('aria-live','polite'); document.body.appendChild(root); }
  const el=document.createElement('div'); el.className=`toast ${error?'error':''}`; el.textContent=message;
  root.appendChild(el); setTimeout(()=>el.remove(), error?7000:3200);
}

// ------------------------------------------------------------------ edition: which modules this package has (editions.py)
function HAS(m){ const mods=state.data?.edition?.modules; return !mods || mods.includes(m); }
function editionName(){ return state.data?.edition?.name||'PurifyLog'; }
// Modules with their own interface file (lab.js, loaded before this one) register pages, forms, actions and hooks here.
const EXT=window.PL_EXT||(window.PL_EXT={pages:{},modals:{},actions:{},hooks:{},passive:[]});
function hook(name,...args){ const f=EXT.hooks[name]; return f?f(...args):''; }
function dataChecksOn(){ return HAS('science')||HAS('lab'); }

// ------------------------------------------------------------------ shell
function navButton(page,label,count){
  return `<button class="${state.page===page?'active':''}" data-page="${page}"><span>${label}</span>${count!=null?`<span class="count">${count}</span>`:''}</button>`;
}
function layout(content,title,actions=''){
  const s=state.data?.stats||{};
  return `<div class="shell">
    <aside class="sidebar">
      <div class="brand"><div class="brandmark">PL</div><div><h1>PurifyLog</h1><small>expression &amp; purification</small></div></div>
      <nav class="nav" aria-label="Main">
        <div class="nav-group">Workflow</div>
        ${navButton('dashboard','Dashboard')}
        ${navButton('constructs','Constructs',s.constructs)}
        ${navButton('plates','Plates',s.plates)}
        ${navButton('expressions','Expression',s.expressions)}
        ${navButton('purifications','Purification',s.purifications)}
        ${navButton('inventory','Sample inventory',s.samples)}
        ${Object.entries(EXT.pages).filter(([,pg])=>pg.group==='workflow').map(([k,pg])=>navButton(k,pg.label,pg.count?.())).join('')}
        ${HAS('science')?`<div class="nav-group">Reporting &amp; analysis</div>
        ${navButton('reporting','EXPERT reporting')}
        ${navButton('seqsearch','Sequence search')}
        ${navButton('quality','Data checks',(state.report?.quality||[]).length||null)}`:''}
        <div class="nav-group">Lab</div>
        ${navButton('people','People',(state.data?.people||[]).filter(p=>p.active).length)}
        ${navButton('labsetup','Lab setup')}
        ${Object.entries(EXT.pages).filter(([,pg])=>pg.group!=='workflow').map(([k,pg])=>navButton(k,pg.label,pg.count?.())).join('')}
        ${!HAS('science')&&HAS('lab')?navButton('quality','Data checks',(state.report?.quality||[]).length||null):''}
        ${navButton('backup','Backup & data')}
        ${navButton('help','Help')}
      </nav>
      <div class="sidebar-footer">${esc(editionName())} ${esc(state.data?.app_version||'')}<br>${HAS('server')?'Shared database':'Local database'} (not an ELN)${HAS('science')?' · EXPERT S2':''}</div>
    </aside>
    <main class="main">
      <header class="topbar">
        <h2>${esc(title)}</h2>
        <div class="top-actions">
          <div class="global-search" role="search">${ICON.search}<input id="globalSearch" placeholder="Find any ID, persistent ID or target…" autocomplete="off" value="${esc(UI.search)}" aria-label="Find a record"><kbd>/</kbd>${UI.search?searchResultsHTML():''}</div>
          ${actions}
          ${userChipHTML()}
        </div>
      </header>
      <section class="content">${serverMode()&&me()?.role==='readonly'?'<div class="notice"><strong>Read-only access.</strong> You can look and export; ask an administrator to change anything.</div>':''}${content}</section>
    </main>
  </div>`;
}

function searchIndex(){
  const d=state.data; const out=[];
  d.constructs.forEach(c=>out.push({kind:'Construct',code:c.internal_id,text:c.target_name,uid:c.uid,go:{page:'constructs',selectedConstruct:c.id}}));
  d.expressions.forEach(e=>out.push({kind:'Expression',code:e.expression_id,text:`${e.construct_target||''} · ${e.host||''}`,uid:e.uid,go:{page:'expressions',selectedExpression:e.id}}));
  d.purifications.forEach(p=>out.push({kind:'Purification',code:p.purification_id,text:p.construct_target||'',uid:p.uid,go:{page:'purifications',selectedPurification:p.id}}));
  d.pools.forEach(p=>out.push({kind:'Pool',code:p.pool_id,text:p.label||'',uid:p.uid,go:{page:'purifications',selectedPurification:p.purification_id}}));
  d.operations.forEach(o=>out.push({kind:'Operation',code:`${o.purification_code} · step ${o.operation_no}`,text:operationDisplayName(o),uid:o.uid,go:{page:'purifications',selectedPurification:o.purification_id},hidden:true}));
  d.plates.forEach(p=>out.push({kind:'Plate',code:p.plate_id,text:p.construct_target||'',uid:p.uid,go:{page:'plates'}}));
  (d.physical_samples||[]).forEach(s=>out.push({kind:'Sample',code:s.sample_code,text:locationSummary(s.location||{}),uid:s.uid,go:{page:'inventory',invQuery:s.sample_code}}));
  (d.equipment_instances||[]).forEach(i=>out.push({kind:'Instrument',code:i.asset_tag||i.display_name||`#${i.id}`,text:`${i.manufacturer} ${i.model_name}`,uid:i.uid,go:{page:'labsetup',labTab:'instruments'}}));
  (d.people||[]).forEach(p=>out.push({kind:'Person',code:p.orcid||'',text:p.display_name,uid:p.uid,go:{page:'people'}}));
  return out;
}
function searchMatches(){
  const q=UI.search.trim().toLowerCase().replace(/^urn:uuid:/,''); if(!q) return [];
  const byPid=q.length>=8&&/^[0-9a-f-]+$/.test(q);
  const found=searchIndex().filter(x=>(!x.hidden&&`${x.code} ${x.text}`.toLowerCase().includes(q))||(byPid&&String(x.uid||'').startsWith(q))).slice(0,12);
  if(!found.length&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(q)) return [{kind:'Persistent ID',code:q,text:'Look up, including deleted records',resolve:q}];
  return found;
}
function searchResultsHTML(){
  const m=searchMatches();
  return `<div class="search-results">${m.length?m.map((x,i)=>`<button data-ui="search-go" data-i="${i}" class="${i===UI.searchIdx?'active':''}"><div class="kind">${esc(x.kind)}</div><span class="code">${esc(x.code)}</span> <span class="muted">${esc(x.text)}</span></button>`).join(''):'<div class="empty">No match</div>'}</div>`;
}
function goTo(go){
  if(go?.resolve){ resolvePid(go.resolve); return; }
  document.activeElement?.blur();
  state.page=go.page; state.selectedConstruct=go.selectedConstruct||null; state.selectedPurification=go.selectedPurification||null;
  state.selectedExpression=go.selectedExpression||null; if(go.labTab) UI.labTab=go.labTab;
  if(go.invQuery!==undefined){ UI.invQuery=go.invQuery; UI.invType=''; UI.invView='tubes'; }
  UI.search=''; render();
}

// ------------------------------------------------------------------ shared server: sign-in and accounts (module "server", see auth.py)
function serverMode(){ return UI.session?.mode==='server'; }
function me(){ return UI.session?.account||null; }
function isAdmin(){ return !serverMode() || me()?.role==='admin'; }
function signInHTML(message=''){
  const S=UI.session||{}; const name=esc(S.edition?.name||'PurifyLog');
  const info=/signed out|session ended/i.test(message);
  const err=message?`<p class="${info?'signin-info':'signin-error'}" role="${info?'status':'alert'}">${esc(message)}</p>`:'';
  let body;
  if(S.needs_setup&&S.setup_allowed){
    body=`<h2>Create the first administrator</h2><p class="muted">This PurifyLog has no accounts yet. The first person becomes its administrator and can then add everyone else.</p>${err}
      <form id="setupForm" class="signin-form">
        <label>Full name<input name="display_name" required autocomplete="name"></label>
        <label>ORCID iD <span class="muted">(or a Google Scholar profile below)</span><input name="orcid" placeholder="0000-0002-1825-0097"></label>
        <label>Google Scholar profile <span class="muted">(only without ORCID iD)</span><input name="google_scholar_id" placeholder="https://scholar.google.com/citations?user=…"></label>
        <label>Email<input name="email" type="email" autocomplete="email"></label>
        <label>Username<input name="username" required autocomplete="username"></label>
        <label>Password <span class="muted">(at least ${S.min_password_length||10} characters)</span><input name="password" type="password" required autocomplete="new-password"></label>
        <label>Repeat the password<input name="password2" type="password" required autocomplete="new-password"></label>
        <button class="btn primary" type="submit">Create administrator and sign in</button></form>`;
  } else if(S.needs_setup){
    body=`<h2>Not set up yet</h2><p>This PurifyLog has no accounts yet. Open it on the server computer itself to create the first administrator, or run <code>python app.py --create-admin</code> there.</p>`;
  } else {
    body=`<h2>Sign in</h2>${err}
      <form id="signinForm" class="signin-form">
        <label>Username<input name="username" required autocomplete="username" autofocus></label>
        <label>Password<input name="password" type="password" required autocomplete="current-password"></label>
        <button class="btn primary" type="submit">Sign in</button></form>
      ${S.orcid||S.institution?`<div class="signin-or"><span>or</span></div>`:''}
      ${S.orcid?`<a class="btn signin-alt" href="/auth/orcid"><span class="orcid-dot">iD</span> Sign in with ORCID</a>`:''}
      ${S.institution?`<a class="btn signin-alt" href="/auth/institution">${esc(S.institution_label||'Sign in with your institution')}</a>`:''}
      <p class="muted-note">Forgotten password or no account? Ask a PurifyLog administrator in your lab.</p>`;
  }
  return `<div class="signin-page"><div class="signin-card"><div class="brand signin-brand"><div class="brandmark">PL</div><div><h1>${name}</h1><small>expression &amp; purification</small></div></div>${body}</div></div>`;
}
function renderSignIn(message=''){
  state.modal=null; renderModal();
  app.innerHTML=signInHTML(message);
  const f=document.getElementById('signinForm');
  if(f) f.onsubmit=async e=>{ e.preventDefault(); const d=Object.fromEntries(new FormData(f));
    try{ const r=await api('/api/login',{method:'POST',body:JSON.stringify(d)}); UI.session.account=r.account; await startApp(); }
    catch(err){ renderSignIn(err.message); } };
  const g=document.getElementById('setupForm');
  if(g) g.onsubmit=async e=>{ e.preventDefault(); const d=Object.fromEntries(new FormData(g));
    if(d.password!==d.password2){ renderSignIn('The two passwords differ.'); return; }
    try{ await api('/api/setup',{method:'POST',body:JSON.stringify({person:{display_name:d.display_name,orcid:d.orcid||null,google_scholar_id:d.google_scholar_id||null,email:d.email||null},username:d.username,password:d.password})});
      UI.session=await api('/api/session'); const r=await api('/api/login',{method:'POST',body:JSON.stringify({username:d.username,password:d.password})}); UI.session.account=r.account; await startApp(); }
    catch(err){ renderSignIn(err.message); } };
  (document.querySelector('.signin-form input'))?.focus();
}
async function signOut(){ try{ await api('/api/logout',{method:'POST',body:'{}'}); }catch{} UI.session.account=null; state.data=null; renderSignIn('You are signed out.'); }
function accountChipHTML(){
  const a=me(); if(!a) return '';
  return `<button class="user-chip" data-ui="account-menu" title="Signed in as ${esc(a.display_name)} (${esc(a.role)})"><span class="avatar">${esc(initials(a.display_name))}</span><span class="nm">${esc(a.display_name)}</span><span class="pill role-pill">${esc(a.role)}</span></button>`;
}
function accountMenuHTML(){
  const a=me(); const forced=a?.must_change_password;
  return `<form id="modalForm" class="form-grid">
    ${forced?'<div class="notice full"><strong>Choose your own password.</strong> Your account has a temporary one.</div>':''}
    <div class="field full"><label>Signed in as</label><div><strong>${esc(a.display_name)}</strong>${a.orcid?` · ${idLinks('orcid',a.orcid)}`:''} · <span class="pill role-pill">${esc(a.role)}</span>${a.username?` · username <code>${esc(a.username)}</code>`:''}</div><div class="help">${esc(UI.session.roles?.[a.role]||'')}</div></div>
    ${a.has_password||forced?`<div class="field"><label>Current password</label><input name="current" type="password" autocomplete="current-password"></div>`:'<input type="hidden" name="current" value="">'}
    <div class="field"><label>New password</label><input name="new" type="password" autocomplete="new-password"><div class="help">At least ${UI.session.min_password_length||10} characters; a short sentence is easiest to remember.</div></div>
    ${forced?'':`<div class="field full"><button type="button" class="btn" data-ui="sign-out">Sign out</button></div>`}
  </form>`;
}
async function saveAccountMenu(){
  const f=document.getElementById('modalForm'); const d=Object.fromEntries(new FormData(f));
  if(!d.new){ state.modal=null; renderModal(); return; }
  await api('/api/password',{method:'POST',body:JSON.stringify({current:d.current,new:d.new})});
  UI.session=await api('/api/session'); state.modal=null; renderModal(); render(); toast('Password changed.');
}
async function loadAccounts(){ try{ const r=await api('/api/accounts'); UI.accounts=r.accounts; render(); }catch(e){ UI.accounts=[]; } }
function accountsPanelHTML(){
  if(!serverMode()||!isAdmin()) return '';
  if(!UI.accounts){ loadAccounts(); return '<div class="panel"><div class="empty">Loading accounts…</div></div>'; }
  const rows=UI.accounts.map(a=>`<tr><td><strong>${esc(a.display_name)}</strong>${a.orcid?`<div class="muted">${esc(a.orcid)}</div>`:''}</td><td>${a.username?`<code>${esc(a.username)}</code>`:'<span class="muted">ORCID / institution only</span>'}</td>
    <td><span class="pill role-pill">${esc(a.role)}</span></td><td>${a.active?'<span class="pill ok dot">Active</span>':'<span class="pill">Disabled</span>'}${a.locked_until?' <span class="pill warn">locked</span>':''}${a.must_change_password?' <span class="pill">temporary password</span>':''}</td>
    <td class="muted">${a.last_login_at?fmtDate(a.last_login_at):'never'}</td><td><button class="btn small" data-ui="account-edit" data-id="${a.id}">Edit</button></td></tr>`).join('');
  return `<div class="section-head"><div><h3>Accounts</h3><p>Who can sign in, and what they may do.</p></div><span><button class="btn primary" data-ui="account-new">Create account</button></span></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Person</th><th>Username</th><th>Role</th><th>Status</th><th>Last sign-in</th><th></th></tr></thead><tbody>${rows||'<tr><td colspan="6"><div class="empty">No accounts</div></td></tr>'}</tbody></table></div></div>`;
}
function roleSelectHTML(value){
  const roles=UI.session?.roles||{}; return `<div class="field"><label>Role</label><select name="role">${Object.keys(roles).map(r=>`<option value="${r}" ${r===value?'selected':''}>${r}</option>`).join('')}</select><div class="help">${Object.entries(roles).map(([r,t])=>`<b>${esc(r)}</b>: ${esc(t)}`).join('<br>')}</div></div>`;
}
function accountNewHTML(){
  const taken=new Set((UI.accounts||[]).map(a=>a.person_id)); const free=people().filter(p=>p.active&&!taken.has(p.id));
  const alt=UI.session.orcid||UI.session.institution;
  return `<form id="modalForm" class="form-grid">
    <div class="field full"><label>Person</label><select name="person_id">${free.map(p=>`<option value="${p.id}">${esc(p.display_name)}${p.orcid?` · ${esc(p.orcid)}`:''}</option>`).join('')}</select><div class="help">${free.length?'People come from the People page; add the person there first if they are missing.':'Everyone active already has an account. Add the person on the People page first.'}</div></div>
    <div class="field"><label>Username</label><input name="username" autocomplete="off"><div class="help">${alt?'Leave blank for someone who will only sign in with ORCID or the institution account.':'Used to sign in.'}</div></div>
    <div class="field"><label>Temporary password</label><input name="password" type="text" autocomplete="off"><div class="help">They choose their own at first sign-in. At least ${UI.session.min_password_length||10} characters.</div></div>
    ${roleSelectHTML('member')}
  </form>`;
}
function accountEditHTML(a){
  return `<form id="modalForm" class="form-grid">
    <div class="field full"><label>Person</label><div><strong>${esc(a.display_name)}</strong>${a.orcid?` · ${esc(a.orcid)}`:''}</div></div>
    <div class="field"><label>Username</label><input name="username" value="${esc(a.username||'')}" autocomplete="off"></div>
    ${roleSelectHTML(a.role)}
    <div class="field"><label>New temporary password</label><input name="password" type="text" autocomplete="off"><div class="help">Leave blank to keep the current one. Setting one signs them out everywhere.</div></div>
    <div class="field"><label class="toggle"><input type="checkbox" name="active" ${a.active?'checked':''}> Account active</label><div class="help">Untick when someone leaves: they can no longer sign in, and their records keep their name.</div></div>
    ${a.locked_until?'<div class="field"><label class="toggle"><input type="checkbox" name="unlock" checked> Unlock (too many wrong passwords)</label></div>':''}
  </form>`;
}
async function saveAccountNew(){
  const d=Object.fromEntries(new FormData(document.getElementById('modalForm')));
  await api('/api/accounts',{method:'POST',body:JSON.stringify({person_id:Number(d.person_id),username:d.username,password:d.password,role:d.role})});
  state.modal=null; renderModal(); UI.accounts=null; render(); toast('Account created. Give them the temporary password in person.');
}
async function saveAccountEdit(m){
  const f=document.getElementById('modalForm'); const d=Object.fromEntries(new FormData(f));
  const body={username:d.username,role:d.role,active:f.elements.active.checked,unlock:!!f.elements.unlock?.checked};
  if(d.password) body.password=d.password;
  await api(`/api/accounts/${m.record.id}`,{method:'PUT',body:JSON.stringify(body)});
  state.modal=null; renderModal(); UI.accounts=null; render(); toast('Account saved.');
}
async function startApp(){
  await Promise.all([UI.help?Promise.resolve():loadHelp(), refresh()]);
  render(); watchHelp(); const mr=document.getElementById('modal-root'); if(mr) helpPass(mr);
  if(me()?.must_change_password){ state.modal={type:'account',title:'Choose your password',narrow:true}; renderModal(); }
}

// ------------------------------------------------------------------ in-app help: texts from /api/help (help_texts.py)
// Every field gets a line of help under it and every list a "How to choose" with the meaning of each option.
const LOC_PARTS=['site','storage_unit','compartment','shelf_rack','box','position'];
const LOC_PREFIXES=['plate_location','pool_location','move_location','instance_location','column_instance_location','stock','aliquot','pellet_loc','dest'];
function helpKey(name){
  let n=String(name||'').replace(/_\d+(?=_|$)/g,'');
  for(const p of LOC_PREFIXES){
    for(const part of LOC_PARTS) if(n===`${p}_${part}`) return `location_${part}`;
    if(n===`${p}_notes`&&/(location|loc)$/.test(p)) return 'location_notes';
  }
  n=n.replace(/^_+|_+$/g,'');
  return LOC_PARTS.includes(n)?`location_${n}`:n;
}
function helpEntry(name,contexts){
  const F=UI.help?.fields; if(!F) return null; const k=helpKey(name);
  for(const c of contexts) if(F[`${c}/${k}`]) return F[`${c}/${k}`];
  return F[k]||null;
}
function helpContexts(root){
  const m=state.modal; const inModal=!!(root.closest&&root.closest('#modal-root'))||root.id==='modal-root';
  if(!m||!inModal) return [`page:${state.page}`];
  const form=document.getElementById('modalForm');
  if(m.type==='operation'||m.type==='protocol-step'){
    const op=form?.elements?.operation_type?.value||m.prefill?.operation_type||''; const tech=form?.elements?.fplc_technique?.value||'';
    return [...(op==='FPLC chromatography'?[`fplc:${tech}`,'fplc']:[]),`operation:${op}`,'operation'];
  }
  if(m.type==='expert') return [`expert:${m.entity}`,'expert'];
  if(m.type==='pool-edit') return ['pool'];
  return [m.type];
}
let helpSeq=0;
function choiceText(entry,opt){ const c=entry?.choices||{}; return c[opt.value]??c[opt.textContent.trim()]??null; }
function helpPass(root){
  if(!UI.help||!root) return;
  const ctx=helpContexts(root);
  root.querySelectorAll('input[name],select[name],textarea[name]').forEach(el=>{
    if(el.type==='hidden'||el.dataset.help==='done') return;
    el.dataset.help='done';
    const e=helpEntry(el.name,ctx); if(!e) return;
    const box=el.closest('.field,.xfield')||el.parentElement; if(!box||box.dataset.helpBox) return;
    box.dataset.helpBox='1';
    const expertBox=box.classList.contains('xfield');
    let line=box.querySelector(':scope > .xhelp, :scope > .help');
    if(!line){ line=document.createElement(expertBox?'span':'div'); line.className=expertBox?'xh xhelp':'help'; line.textContent=e.help; (box.querySelector(':scope > .xh[data-dna-count]')||null)?box.insertBefore(line,box.querySelector(':scope > .xh[data-dna-count]')):box.appendChild(line); }
    else if(!expertBox) line.textContent=e.help;          // the help texts are the single source outside EXPERT details
    if(!line.id) line.id=`h${++helpSeq}`;
    el.setAttribute('aria-describedby',[el.getAttribute('aria-describedby'),line.id].filter(Boolean).join(' '));
    if(el.tagName==='SELECT'&&e.choices){
      const opts=[...el.options].filter(o=>o.value!==''&&choiceText(e,o));
      if(opts.length){
        const note=document.createElement('div'); note.className='choice-note'; note.setAttribute('aria-live','polite'); note.dataset.choiceFor=el.name;
        const d=document.createElement('details'); d.className='choose';
        d.innerHTML=`<summary>How to choose</summary><dl>${opts.map(o=>`<dt>${esc(o.textContent.trim())}</dt><dd>${esc(choiceText(e,o))}</dd>`).join('')}</dl>`;
        line.after(note); note.after(d);
        el._helpEntry=e; updateChoiceNote(el);
      }
    }
  });
}
function updateChoiceNote(el){
  const note=el.closest('.field,.xfield,div')?.querySelector(`.choice-note[data-choice-for="${CSS.escape(el.name)}"]`); if(!note) return;
  const o=el.selectedOptions?.[0]; const t=o&&o.value!==''?choiceText(el._helpEntry,o):null;
  note.textContent=t?`${o.textContent.trim()}: ${t}`:''; note.hidden=!t;
}
document.addEventListener('change', e=>{ if(e.target instanceof HTMLSelectElement&&e.target._helpEntry) updateChoiceNote(e.target); });
// Forms add fields as you choose (operation type, FPLC technique, starter rows…): explain those too.
let helpQueued=false;
const helpObserver=new MutationObserver(()=>{ if(helpQueued) return; helpQueued=true; requestAnimationFrame(()=>{ helpQueued=false; const r=document.getElementById('modal-root'); if(r) helpPass(r); }); });
function watchHelp(){ const r=document.getElementById('modal-root'); if(r&&!r.dataset.helpWatched){ r.dataset.helpWatched='1'; helpObserver.observe(r,{childList:true,subtree:true}); } }
async function loadHelp(){ try{ UI.help=await api('/api/help'); }catch{ UI.help=null; } }

// ------------------------------------------------------------------ Help page
function helpPageHTML(){
  const H=UI.help; if(!H) return layout('<div class="panel"><div class="empty">Loading help…</div></div>','Help');
  const q=(UI.helpQuery||'').trim().toLowerCase(); const hit=t=>!q||String(t||'').toLowerCase().includes(q);
  const labels=H.labels||{}; const labelOf=k=>labels[k.split('/').pop()]||k.split('/').pop().replace(/_/g,' ');
  const steps=H.getting_started.map((s,i)=>`<li class="gs-step"><div><strong>${i+1}. ${esc(s.title)}</strong><p>${esc(s.text)}</p></div>${s.button?`<button class="btn small" ${s.action?`data-action="${esc(s.action)}"`:s.ui?`data-ui="${esc(s.ui)}"`:`data-page="${esc(s.go)}"`}>${esc(s.button)}</button>`:''}</li>`).join('');
  const decisions=H.decisions.map(d=>`<div class="panel"><div class="panel-header"><h3>${esc(d.title)}</h3></div><div class="panel-body"><p>${esc(d.text)}</p>
    ${d.fields.map(k=>{const e=H.fields[k]; return `<h4 class="help-h4">${esc(labelOf(k))}</h4><dl class="help-dl">${Object.entries(e.choices||{}).map(([v,t])=>`<dt>${esc(v.replace(/_/g,' '))}</dt><dd>${esc(t)}</dd>`).join('')}</dl>`;}).join('')}</div></div>`).join('');
  const forms=H.forms.map(f=>{const rows=f.fields.filter(k=>H.fields[k]&&(hit(labelOf(k))||hit(H.fields[k].help)||hit(JSON.stringify(H.fields[k].choices||{})))); if(!rows.length) return '';
    return `<details class="panel help-form" ${q?'open':''}><summary class="panel-header"><h3>${esc(f.title)}</h3><span class="muted">${rows.length} field${rows.length===1?'':'s'}</span></summary><div class="panel-body"><dl class="help-dl">${rows.map(k=>{const e=H.fields[k];
      return `<dt>${esc(labelOf(k))}</dt><dd>${esc(e.help)}${e.choices?`<ul class="help-choices">${Object.entries(e.choices).map(([v,t])=>`<li><b>${esc(v.replace(/_/g,' '))}</b>: ${esc(t)}</li>`).join('')}</ul>`:''}</dd>`;}).join('')}</dl></div></details>`;}).join('');
  const gloss=Object.entries(H.glossary).filter(([t,d])=>hit(t)||hit(d)).map(([t,d])=>`<dt>${esc(t)}</dt><dd>${esc(d)}</dd>`).join('');
  const content=`<div class="table-tools"><input type="search" data-ui="help-search" data-keep-focus="help" placeholder="Search the help: a field, an option or a term…" value="${esc(UI.helpQuery||'')}"><span class="muted">Every field in the forms also shows its help underneath, and every list has “How to choose”.</span></div>
    ${q?'':`<div class="panel"><div class="panel-header"><h3>Getting started</h3></div><div class="panel-body"><ol class="gs-list">${steps}</ol></div></div>
    <h3 class="help-section">How to choose</h3><div class="help-grid">${decisions}</div>`}
    <h3 class="help-section">Field reference</h3>${forms||'<p class="muted-note">No field matches.</p>'}
    <h3 class="help-section">Glossary</h3><div class="panel"><div class="panel-body"><dl class="help-dl">${gloss||'<dd class="muted">No term matches.</dd>'}</dl></div></div>
    ${q?'':`<h3 class="help-section">Keyboard</h3><div class="panel"><div class="panel-body"><dl class="help-dl">${H.shortcuts.map(([k,t])=>`<dt><kbd>${esc(k)}</kbd></dt><dd>${esc(t)}</dd>`).join('')}</dl></div></div>
    <h3 class="help-section">Your data</h3><div class="panel"><div class="panel-body"><p>Everything is stored on this computer in the <code>data</code> folder next to PurifyLog. It makes a safety copy every day and before every update; download a full backup from <button class="link-btn" data-page="backup">Backup &amp; data</button> and keep it on another drive. PurifyLog is a database: records stay editable and every change is kept in the history. When a purification is finished, <b>Conclude &amp; write report</b> (on the purification page) freezes an experiment report written from its records; print it or save it as PDF for your notebook or ELN. The README and the docs folder have the full manual.</p></div></div>`}`;
  return layout(content,'Help');
}

// Keyboard and screen-reader access, applied after every render:
// clickable rows/cards become focusable (Enter/Space opens them) and each form label is tied to its control.
let a11ySeq=0;
function a11yPass(root=document){
  root.querySelectorAll('[data-ui^="open-"],[data-action^="open-"],.row-link').forEach(el=>{
    if(['BUTTON','A','INPUT','SELECT','TEXTAREA','SUMMARY'].includes(el.tagName)||el.hasAttribute('tabindex')) return;
    el.tabIndex=0; if(el.tagName!=='TR') el.setAttribute('role','link');
  });
  root.querySelectorAll('.field').forEach(f=>{
    const label=f.querySelector(':scope > label'); if(!label||label.htmlFor||label.querySelector('input,select,textarea')) return;
    const ctl=f.querySelector(':scope > input:not([type=hidden]), :scope > select, :scope > textarea, :scope > .input-with-unit > input, :scope > div > input:not([type=hidden]), :scope > div > select');
    if(!ctl||ctl.closest('label')) return;
    if(!ctl.id) ctl.id=`f${++a11ySeq}`;
    label.htmlFor=ctl.id;
  });
  root.querySelectorAll('label:not([for])').forEach(label=>{ // <label>Unit</label><select> pairs in repeated rows
    const ctl=label.nextElementSibling;
    if(label.querySelector('input,select,textarea')||!ctl||!['INPUT','SELECT','TEXTAREA'].includes(ctl.tagName)||ctl.type==='hidden') return;
    if(!ctl.id) ctl.id=`f${++a11ySeq}`;
    label.htmlFor=ctl.id;
  });
}
// After a form closes, focus goes back to the button that opened it (found again if the page was redrawn).
function openerSelector(el){
  for(const k of ['action','ui']){ const v=el.dataset?.[k]; if(v) return `[data-${k}="${CSS.escape(v)}"]${el.dataset.id?`[data-id="${CSS.escape(el.dataset.id)}"]`:''}`; }
  return el.id?`#${CSS.escape(el.id)}`:'';
}
document.addEventListener('focusin', e=>{ const t=e.target; if(t instanceof HTMLElement&&!t.closest('#modal-root')) UI.lastFocus={el:t,sel:openerSelector(t)}; });
function returnFocus(o){
  if(!o) return; const el=document.contains(o.el)?o.el:(o.sel?document.querySelector(o.sel):null);
  el?.focus({preventScroll:true});
}
document.addEventListener('keydown', e=>{
  if(e.key!=='Enter'&&e.key!==' ') return;
  const el=e.target; if(!(el instanceof HTMLElement)||el.tabIndex!==0||!el.matches('[data-ui],[data-action],.row-link')) return;
  if(['BUTTON','A','INPUT','SELECT','TEXTAREA','SUMMARY'].includes(el.tagName)) return;
  e.preventDefault(); el.click();
});

// ------------------------------------------------------------------ render
function render(){
  if(!state.data){ app.innerHTML='<div style="padding:40px;font-family:system-ui">Loading PurifyLog…</div>'; return; }
  let html;
  if((['reporting','seqsearch'].includes(state.page)&&!HAS('science'))||(state.page==='quality'&&!dataChecksOn())) state.page='dashboard';
  const p=state.page;
  if(p!==UI.lastPage){ UI.pageLimit={}; UI.lastPage=p; } // a long list starts short again after leaving its page
  if(p==='dashboard') html=dashboardHTML();
  else if(p==='constructs') html=state.selectedConstruct?constructDetailHTML():constructsHTML();
  else if(p==='plates') html=platesHTML();
  else if(p==='expressions') html=state.selectedExpression?expressionDetailHTML():expressionsHTML();
  else if(p==='purifications') html=state.selectedPurification?purificationDetailHTML():purificationsHTML();
  else if(p==='inventory') html=inventoryHTML();
  else if(p==='labsetup') html=labSetupHTML();
  else if(p==='reporting') html=reportingHTML();
  else if(p==='backup') html=backupHTML();
  else if(p==='people') html=peopleHTML();
  else if(p==='seqsearch') html=seqSearchHTML();
  else if(p==='quality') html=qualityHTML();
  else if(p==='help') html=helpPageHTML();
  else if(EXT.pages[p]) html=EXT.pages[p].html();
  else { state.page='dashboard'; html=dashboardHTML(); }
  const key=`${p}|${state.selectedConstruct}|${state.selectedExpression}|${state.selectedPurification}`;
  const keepScroll=key===UI.lastPageKey; const y=window.scrollY;
  const searchFocused=document.activeElement?.id==='globalSearch'; const localSearch=document.activeElement?.dataset?.keepFocus;
  const caret=document.activeElement?.selectionStart;
  app.innerHTML=html;
  UI.lastPageKey=key;
  window.scrollTo(0, keepScroll?y:0);
  renderModal();
  bindEvents();
  bindUI();
  a11yPass(app); helpPass(app);
  if(p==='reporting') bindReporting();
  if(p==='seqsearch'){ const q=document.getElementById('seqQuery'); if(q) q.oninput=()=>{ UI.seqQuery=q.value; }; }
  if(searchFocused){ const s=document.getElementById('globalSearch'); s?.focus(); try{s.setSelectionRange(caret,caret);}catch{} }
  if(localSearch){ const s=document.querySelector(`[data-keep-focus="${localSearch}"]`); s?.focus(); try{s.setSelectionRange(caret,caret);}catch{} }
}

function renderModal(){
  let root=document.getElementById('modal-root');
  if(!root){ root=document.createElement('div'); root.id='modal-root'; document.body.appendChild(root); }
  if(!state.modal){ if(UI.lastModal||root.innerHTML){ root.innerHTML=''; UI.lastModal=null; document.body.style.overflow='';
      const back=UI.modalOpener; UI.modalOpener=null; returnFocus(back); }
    if(UI.renderAfterModal){ UI.renderAfterModal=false; setTimeout(render,0); } // something finished loading while the form was open
    return; }
  if(state.modal===UI.lastModal) return;
  if(!UI.lastModal) UI.modalOpener=UI.lastFocus||null;
  UI.lastModal=state.modal;
  root.innerHTML=modalHTML();
  document.body.style.overflow='hidden';
  bindOperationFormEvents(); bindExpressionFormEvents(); bindConstructFormEvents(); bindPlateFormEvents(); bindPoolFormEvents(); bindExpertForm();
  bindEvents();
  a11yPass(root); watchHelp(); helpPass(root);
  EXT.modals[state.modal.type]?.opened?.();
  const first=root.querySelector('.modal-body input:not([type=hidden]):not([readonly]),.modal-body select,.modal-body textarea');
  if(state.modal?.focusKey){ const f=root.querySelector(`[data-xkey="${state.modal.focusKey}"]`); if(f){ f.closest('details')?.setAttribute('open',''); f.focus(); f.scrollIntoView({block:'center'}); } }
  else first?.focus({preventScroll:true});
  UI.modalSnapshot=formSnapshot();
}
// Re-draw the page after a background load; if a form is open, wait until it closes so nothing typed is lost.
function renderWhenFree(){ if(state.modal) UI.renderAfterModal=true; else render(); }
function formSnapshot(){
  const f=document.querySelector('#modal-root form'); if(!f) return '';
  return JSON.stringify([...new FormData(f).entries()]);
}
function modalDirty(){ return !!state.modal && formSnapshot()!==UI.modalSnapshot; }
function closeModal(force=false){
  if(!force && modalDirty() && !confirm('Discard the changes in this form?')) return false;
  state.modal=null; renderModal(); return true;
}

function modalHTML(){
  const m=state.modal; let body=''; let wide=false;
  if(m.type==='construct') body=constructForm(m.record||{});
  if(m.type==='plate') body=plateForm(m.prefill||m.record||{});
  if(m.type==='expression'){ body=expressionForm(m.prefill||{}); wide=true; }
  if(m.type==='purification') body=purificationForm(m.prefill||{});
  if(m.type==='operation'){ body=operationForm(m.prefill||{}); wide=true; }
  if(m.type==='pool') body=poolForm(m.prefill||{});
  if(m.type==='pool-edit') body=poolEditForm(m.record);
  if(m.type==='library') body=libraryForm(m.prefill||{});
  if(m.type==='manufacturer') body=manufacturerForm();
  if(m.type==='equipment-model') body=equipmentModelForm();
  if(m.type==='equipment-instance') body=equipmentInstanceForm();
  if(m.type==='rotor-model') body=rotorModelForm();
  if(m.type==='column-model') body=columnModelForm();
  if(m.type==='column-instance') body=columnInstanceForm();
  if(m.type==='sample-move') body=sampleMoveForm(m.prefill||{});
  if(m.type==='expert'){ body=expertFormHTML(m); wide=true; }
  if(m.type==='person') body=personForm(m.record||{});
  if(m.type==='settings') body=settingsForm();
  if(m.type==='choose-user') body=chooseUserHTML();
  if(m.type==='account') body=accountMenuHTML();
  if(m.type==='account-new') body=accountNewHTML();
  if(m.type==='account-edit') body=accountEditHTML(m.record);
  const ext=EXT.modals[m.type]; if(ext){ body=ext.body(m); wide=!!ext.wide; }
  // Expression and purification forms: lock lineage when editing, add EXPERT set-up fields.
  if(m.type==='expression'){
    const f=metaOf('expressions',m.record?.id).fields;
    const sys=`<div class="section-title">EXPERT template</div>
      ${rawSelect('expression_system','Expression system',Object.entries(SYSTEM_LABEL).map(([value,label])=>({value,label})),f.expression_system||m.prefill?.expression_system||'',{help:'Chooses which EXPERT fields apply (E. coli, insect, mammalian or cell-free).'})}
      ${rawSelect('scale','Scale',[{value:'small_scale_screen',label:'Small-scale screen'},{value:'scale_up',label:'Scale-up'},{value:'other',label:'Other'}],f.scale||'',{help:'Negative results are defined separately for screens and scale-up.'})}`;
    body=body.replace('<div class="section-title">Culture lineage</div>', sys+'<div class="section-title">Culture lineage</div>');
    if(m.record) body=body.replace('name="construct_id"','name="construct_id" disabled');
  }
  if(m.type==='purification'&&m.record){ body=body.replace('name="expression_batch_id"','name="expression_batch_id" disabled').replace('name="source_pool_id"','name="source_pool_id" disabled'); }
  if(m.type==='plate'&&m.record){ body=body.replace('name="construct_id"','name="construct_id" disabled'); }
  const left = m.type==='expert' ? `<span class="left">Missing fields never block saving · Ctrl+Enter saves</span>` : `<span class="left">${ext?.hint||(ext?.readOnly?'Esc closes':'Ctrl+Enter saves · Esc closes')}</span>`;
  return `<div class="modal-backdrop" data-ui="backdrop"><div class="modal ${m.narrow?'narrow':''} ${wide?'wide':''}" role="dialog" aria-modal="true" aria-label="${esc(m.title)}">
    <div class="modal-header"><h3>${esc(m.title)}</h3><button class="btn ghost" data-action="close-modal" aria-label="Close">×</button></div>
    <div class="modal-body">${body}</div>
    <div class="modal-footer">${m.type==='choose-user'?`<span class="left">You can change this at any time (top right).</span><button class="btn" data-action="close-modal">Continue without choosing</button>`:ext?.readOnly?`${left}<button class="btn" data-action="close-modal">Close</button>`:`${left}<button class="btn" data-action="close-modal">Cancel</button><button class="btn primary" data-action="save-modal">${esc(ext?.saveLabel?.(m)||'Save')}</button>`}</div>
  </div></div>`;
}

function poolEditForm(p){
  const f=metaOf('pools',p.id).fields;
  return `<form id="modalForm"><div class="form-grid">
    ${input('label','Pool label',p.label||'')}
    ${rawSelect('sample_role','Reporting role',[{value:'intermediate',label:'Intermediate'},{value:'final',label:'Final product'},{value:'qc',label:'QC sample'},{value:'discarded',label:'Discarded'}],f.sample_role||'',{help:'Final pools count towards yield and EXPERT quality fields.'})}
    ${input('volume_ml','Volume (mL)',p.volume_ml??'',{type:'number',step:'any',min:'0'})}
    ${input('concentration_mg_ml','Concentration (mg/mL)',p.concentration_mg_ml??'',{type:'number',step:'any',min:'0'})}
    ${input('buffer','Buffer',p.buffer||'',{list:'buffers',full:true})}
    ${input('status','Status',p.status||'')}
    ${input('destination','Destination / use',p.destination||'')}
    ${(p.aliquots||[]).length<=1?locationFieldsHTML('pool_location',p.location||{},'Location (a change is recorded as a move)'):`<div class="smart-note">This pool has ${(p.aliquots||[]).length} tubes. Move them individually in Sample inventory.</div>`}
    ${textarea('notes','Notes',p.notes||'',{full:true})}
    ${datalist('buffers','Buffers')}${datalist('storage-units','Storage units')}
  </div></form>`;
}

// ------------------------------------------------------------------ save
async function saveModal(){
  const m=state.modal; if(!m||EXT.modals[m.type]?.readOnly) return;
  const btn=document.querySelector('#modal-root [data-action="save-modal"]'); if(btn) btn.disabled=true;
  try{
    if(m.type==='account'){ await saveAccountMenu(); }
    else if(m.type==='account-new'){ await saveAccountNew(); }
    else if(m.type==='account-edit'){ await saveAccountEdit(m); }
    else if(m.type==='expert'){ await saveExpertForm(m); }
    else if(EXT.modals[m.type]){ await EXT.modals[m.type].save(m); }
    else if(m.type==='person'){ await savePersonForm(m); }
    else if(m.type==='settings'){ const data=formObject(document.getElementById('modalForm')); await api('/api/settings',{method:'POST',body:JSON.stringify(data)}); state.modal=null; await refresh(); toast('Lab profile saved.'); }
    else if(m.type==='choose-user'){ state.modal=null; renderModal(); }
    else if(m.type==='pool-edit'){
      const form=document.getElementById('modalForm'); const data=formObject(form);
      data.location=locationObjectFromFields(data,'pool_location'); for(const k of Object.keys(data)) if(k.startsWith('pool_location_')) delete data[k];
      const role=data.sample_role; delete data.sample_role;
      await api(`/api/pools/${m.record.id}`,{method:'PUT',body:JSON.stringify(data)});
      const meta=metaOf('pools',m.record.id);
      if((meta.fields.sample_role||'')!==(role||'')) await saveMeta('pools',m.record.id,{...meta.fields,sample_role:role||undefined},meta.revision);
      state.modal=null; await refresh(); toast('Pool saved.');
    } else {
      const form=document.getElementById('modalForm');
      const extra = m.type==='expression' ? {expression_system:form.elements.expression_system?.value||'', scale:form.elements.scale?.value||''} : null;
      const createdBefore = new Set((state.data.expressions||[]).map(e=>e.id));
      const ok = await legacySaveModal();
      if(ok===false) return;
      if(extra){
        const target = m.record?.id || (state.data.expressions||[]).map(e=>e.id).find(id=>!createdBefore.has(id));
        if(target){ const meta=metaOf('expressions',target); const fields={...meta.fields};
          const changed = (fields.expression_system||'')!==extra.expression_system || (fields.scale||'')!==extra.scale;
          if(extra.expression_system) fields.expression_system=extra.expression_system; else delete fields.expression_system;
          if(extra.scale) fields.scale=extra.scale; else delete fields.scale;
          if(changed){ await saveMeta('expressions',target,fields,meta.revision); await refresh(); } }
      }
    }
  } catch(e){ toast(e.message,true); }
  finally { const b=document.querySelector('#modal-root [data-action="save-modal"]'); if(b) b.disabled=false; }
}
async function saveMeta(entity,id,fields,revision){
  const clean={}; Object.entries(fields).forEach(([k,v])=>{ if(v!==undefined&&v!==null&&v!=='') clean[k]=v; });
  return api('/api/reporting',{method:'POST',body:JSON.stringify({entity_type:entity,record_id:id,expected_revision:revision,fields:clean})});
}

// ------------------------------------------------------------------ EXPERT metadata form
function templateForEntity(entity,id){
  if(entity==='expressions') return TEMPLATE_OF(UI.draftSystem ?? systemOfExpression(id));
  const recs=xRecords();
  let r;
  if(entity==='constructs') r=recs.find(x=>x.construct_id===id);
  else if(entity==='purifications') r=recs.find(x=>x.purification_id===id);
  else if(entity==='operations'){ const op=state.data.operations.find(o=>o.id===id); r=recs.find(x=>x.purification_id===op?.purification_id); }
  else if(entity==='pools'){ const po=state.data.pools.find(o=>o.id===id); r=recs.find(x=>x.purification_id===po?.purification_id); }
  return r?.template||'bacterial';
}
function systemForEntity(entity,id){
  if(entity==='expressions') return UI.draftSystem ?? systemOfExpression(id);
  const t=templateForEntity(entity,id); return t;
}
function s2Index(template){ const out={}; (state.report?.s2?.[template]||[]).forEach(f=>out[f.id]=f); return out; }
function fieldExpertIds(f,template){
  if(!f.expert) return [];
  const idx=s2Index(template);
  const ids=f.expert.split('/');
  const inTemplate=ids.filter(i=>idx[i]);
  return inTemplate.length?inTemplate:ids;
}
function fieldImportance(f,template){
  const idx=s2Index(template); const ids=fieldExpertIds(f,template).filter(i=>idx[i]);
  if(!ids.length) return null;
  const order=['critical','highly_enabling','optional'];
  return ids.map(i=>bucketOf(idx[i].importance)).sort((a,b)=>order.indexOf(a)-order.indexOf(b))[0];
}
function expertFormHTML(m){
  const rep=state.report; const entity=m.entity, id=m.id;
  const meta=metaOf(entity,id); const draft=m.draft||(m.draft={...meta.fields});
  if(entity==='expressions'&&UI.draftSystem===undefined) UI.draftSystem=draft.expression_system||'';
  const system=systemForEntity(entity,id); const template=TEMPLATE_OF(system);
  const fields=[...(rep.entity_fields[entity]||[]), ...rep.common_fields.filter(f=>!(entity==='constructs'&&['outcome','failure_reason','outcome_threshold','replicate_group','replicate_number'].includes(f.key)))];
  const visible=fields.filter(f=>!f.systems||!system||f.systems.includes(system)||(m.showAll));
  const hidden=fields.length-visible.length;
  const groups={}; visible.forEach(f=>(groups[f.group||'Other']=groups[f.group||'Other']||[]).push(f));
  const order=Object.keys(groups);
  if(groups['Outcome']){ order.splice(order.indexOf('Outcome'),1); if(entity!=='constructs') order.unshift('Outcome'); }
  if(groups['Documentation']){ order.splice(order.indexOf('Documentation'),1); order.push('Documentation'); }
  const defs=(rep.outcome_definitions||[]);
  const html=order.map((g,gi)=>{
    const list=groups[g];
    const missingCount=list.filter(f=>{const imp=fieldImportance(f,template);return imp&&imp!=='optional'&&!present(draft[f.key]);}).length;
    const open = gi<2 || missingCount>0 || m.focusKey && list.some(f=>f.key===m.focusKey);
    return `<details class="xform-group" ${open?'open':''}><summary><span>${esc(g)}</span><span style="display:flex;gap:8px;align-items:center">${missingCount?`<span class="pill warn">${missingCount} to fill</span>`:''}${ICON.chev}</span></summary>
      <div class="xform-body">${list.map(f=>expertFieldHTML(f,draft[f.key],template,defs)).join('')}</div></details>`;
  }).join('');
  const rec=m.code?`<span class="code">${esc(m.code)}</span>`:'';
  return `<form id="modalForm" class="xform-stack" autocomplete="off">
    <div class="xform-top"><div>${rec} · EXPERT template: <strong>${esc({bacterial:'E. coli',insect:'Insect cells',mammalian:'Mammalian cells',cell_free:'Cell-free'}[template])}</strong>${entity!=='expressions'&&!system?'':''}</div>
      ${hidden?`<label class="toggle"><input type="checkbox" data-ui="x-showall" ${m.showAll?'checked':''}> Show ${hidden} field${hidden===1?'':'s'} for other expression systems</label>`:''}</div>
    ${html}
  </form>`;
}
function present(v){ return v!==undefined&&v!==null&&v!==''; }
function expertFieldHTML(f,v,template,defs){
  const imp=fieldImportance(f,template); const ids=fieldExpertIds(f,template);
  const idx=s2Index(template);
  const help=f.help || (ids.length&&idx[ids[0]]?idx[ids[0]].what:'');
  const unit=f.unit?`<span class="unit">(${esc(f.unit)})</span>`:'';
  const attrs=`name="${esc(f.key)}" data-xkey="${esc(f.key)}" id="x_${esc(f.key)}"`;
  const missing = imp && imp!=='optional' && !present(v);
  let w;
  if(f.kind==='select'){
    w=`<select ${attrs}><option value="">Not recorded</option>${f.options.map(o=>`<option value="${esc(o)}" ${String(v)===String(o)?'selected':''}>${esc(f.key==='expression_system'?(SYSTEM_LABEL[o]||o):pretty(o))}</option>`).join('')}</select>`;
  } else if(['textarea','dna','buffer'].includes(f.kind)){
    w=`<textarea ${attrs} class="${f.kind!=='textarea'?'mono':''}" rows="${f.kind==='dna'?4:2}" spellcheck="${f.kind==='textarea'}">${esc(v??'')}</textarea>`;
    if(f.kind==='buffer') w+=`<div style="display:flex;gap:8px;align-items:center"><button type="button" class="btn small" data-ui="x-buffer" data-key="${esc(f.key)}">Build buffer…</button><span class="xh">pH first; BUFF, SALT, GLY, DET, RED, OTHER with mM, % (w/v) or % (v/v)</span></div>`;
    if(f.kind==='dna') w+=`<span class="xh" data-dna-count="${esc(f.key)}">${v?`${String(v).replace(/\s/g,'').length} nt`:''}</span>`;
  } else {
    const type=f.kind==='date'?'date':['number','integer'].includes(f.kind)?'number':'text';
    const list=f.key==='recorded_by'?' list="people-names"':'';
    const ph=f.key==='recorded_by'&&currentUser()?` placeholder="${esc(currentUser().display_name)}"`:f.id_type&&state.report?.identifier_types?.[f.id_type]?` placeholder="e.g. ${esc(state.report.identifier_types[f.id_type].example)}"`:'';
    w=`<input ${attrs} type="${type}" value="${esc(v??'')}" ${f.kind==='integer'?'step="1"':f.kind==='number'?'step="any"':''} ${f.minimum!=null?`min="${f.minimum}"`:''} ${f.maximum!=null?`max="${f.maximum}"`:''}${list}${ph}>`;
    if(f.key==='recorded_by') w+=`<datalist id="people-names">${people().filter(p=>p.active).map(p=>`<option value="${esc(p.display_name)}">${esc(p.orcid||'')}</option>`).join('')}</datalist>`;
    if(f.id_type&&v) w+=`<span class="xh">${idLinks(f.id_type,v)}</span>`;
  }
  let extra='';
  if(f.key==='outcome_threshold'&&defs.length){
    extra=`<span class="xh">Lab definitions: ${defs.slice(0,3).map(d=>`${esc(pretty(d.stage))} / ${esc(pretty(d.outcome))}`).join('; ')}${defs.length>3?'…':''} <button type="button" class="link-btn" data-ui="x-usedef">Insert matching definition</button></span>`;
  }
  const full=['textarea','dna','buffer'].includes(f.kind);
  return `<div class="xfield ${full?'full':''} ${missing?'is-missing':''}">
    <label class="xl" for="x_${esc(f.key)}">${esc(f.label)} ${unit} ${ids.map(i=>`<span class="eid">${esc(i)}</span>`).join('')} ${imp?`<span class="imp ${imp}">${esc(IMP_LABEL[imp])}</span>`:''}</label>
    ${w}${help?`<span class="xh xhelp">${esc(help)}</span>`:''}${extra}</div>`;
}
function readExpertDraft(){
  const m=state.modal; const form=document.querySelector('#modal-root #modalForm'); if(!m||!form) return;
  form.querySelectorAll('[data-xkey]').forEach(el=>{ m.draft[el.dataset.xkey]=el.value; });
}
function bindExpertForm(){
  const m=state.modal; if(!m||m.type!=='expert') return;
  const root=document.getElementById('modal-root');
  root.querySelectorAll('[data-xkey]').forEach(el=>{
    el.addEventListener('input',()=>{ m.draft[el.dataset.xkey]=el.value;
      const c=root.querySelector(`[data-dna-count="${el.dataset.xkey}"]`); if(c) c.textContent=el.value?`${el.value.replace(/\s/g,'').length} nt`:'';
      el.closest('.xfield')?.classList.toggle('is-missing', el.closest('.xfield').querySelector('.imp.critical,.imp.highly_enabling')!==null && !el.value);
    });
    if(el.dataset.xkey==='expression_system') el.addEventListener('change',()=>{ readExpertDraft(); UI.draftSystem=el.value; rebuildModal(); });
  });
  root.querySelector('[data-ui="x-showall"]')?.addEventListener('change',e=>{ readExpertDraft(); m.showAll=e.target.checked; rebuildModal(); });
  root.querySelectorAll('[data-ui="x-buffer"]').forEach(b=>b.onclick=()=>{ const key=b.dataset.key; const el=root.querySelector(`[data-xkey="${key}"]`);
    openBufferDialog(el.value, text=>{ el.value=text; m.draft[key]=text; el.dispatchEvent(new Event('input')); }); });
  root.querySelector('[data-ui="x-usedef"]')?.addEventListener('click',()=>{
    const outcome=root.querySelector('[data-xkey="outcome"]')?.value; const scale=metaOf('expressions',m.entity==='expressions'?m.id:0).fields.scale;
    const stage = m.entity==='expressions' ? (scale==='scale_up'?'scale_up':'small_scale_screen') : m.entity==='pools'?'quality_control':'purification';
    const d=(state.report.outcome_definitions||[]).find(x=>x.outcome===outcome&&x.stage===stage)||(state.report.outcome_definitions||[]).find(x=>x.outcome===outcome);
    if(!d){ toast(outcome?`No lab definition for "${pretty(outcome)}" yet. Add one under EXPERT reporting → Outcome definitions.`:'Choose the outcome first.',true); return; }
    const el=root.querySelector('[data-xkey="outcome_threshold"]'); el.value=`${d.readout?d.readout+': ':''}${d.definition}`; m.draft.outcome_threshold=el.value;
  });
}
function rebuildModal(){ const m=state.modal; UI.lastModal=null; const snap=UI.modalSnapshot; renderModal(); UI.modalSnapshot=snap; bindEvents(); }
async function saveExpertForm(m){
  readExpertDraft();
  const meta=metaOf(m.entity,m.id);
  const fields={...meta.fields,...m.draft};
  Object.keys(fields).forEach(k=>{ if(fields[k]===''||fields[k]===null||fields[k]===undefined) delete fields[k]; });
  const known=new Set([...(state.report.entity_fields[m.entity]||[]),...state.report.common_fields].map(f=>f.key));
  Object.keys(fields).forEach(k=>{ if(!known.has(k)) delete fields[k]; });
  await api('/api/reporting',{method:'POST',body:JSON.stringify({entity_type:m.entity,record_id:m.id,expected_revision:meta.revision,fields})});
  UI.draftSystem=undefined; state.modal=null; await refresh(); toast('EXPERT details saved.');
}
function openExpert(entity,id,focusKey){
  const labels={constructs:'construct',expressions:'expression batch',purifications:'purification run',operations:'operation',pools:'pool'};
  let code='';
  if(entity==='constructs') code=state.data.constructs.find(x=>x.id===id)?.internal_id;
  if(entity==='expressions') code=state.data.expressions.find(x=>x.id===id)?.expression_id;
  if(entity==='purifications') code=state.data.purifications.find(x=>x.id===id)?.purification_id;
  if(entity==='pools') code=state.data.pools.find(x=>x.id===id)?.pool_id;
  if(entity==='operations'){ const o=state.data.operations.find(x=>x.id===id); code=o?`${o.purification_code} · step ${o.operation_no} ${operationDisplayName(o)}`:''; }
  UI.draftSystem=undefined;
  state.modal={type:'expert',entity,id,code,title:`EXPERT details · ${labels[entity]} ${code||''}`,focusKey}; renderModal();
}
function openBufferDialog(initial, onUse){
  const dialog=document.createElement('dialog'); dialog.className='buffer-dialog';
  dialog.innerHTML=`<form><h3>Build buffer</h3><p class="muted">EXPERT notation: pH first, then each component with its role and concentration.</p><label class="field">pH<input id="bufferPh" type="number" min="0" max="14" step="any" required></label><div id="bufferComponents"></div><div class="report-actions"><button class="btn" type="button" id="bufferAdd">Add component</button><button class="btn" type="button" id="bufferCancel">Cancel</button><button class="btn primary">Use buffer</button></div><p class="report-error" id="bufferError"></p></form>`;
  document.body.appendChild(dialog);
  const list=dialog.querySelector('#bufferComponents');
  const add=(c={})=>{const row=document.createElement('div');row.className='buffer-component';row.innerHTML=`<label>Role<select class="bc-cat">${['BUFF','SALT','GLY','DET','RED','OTHER'].map(t=>`<option ${c.category===t?'selected':''}>${t}</option>`).join('')}</select></label><label>Identity<input class="bc-name" value="${esc(c.identity||'')}" placeholder="e.g. HEPES"></label><label>Concentration<input class="bc-value" type="number" min="0" step="any" required value="${esc(c.concentration??'')}"></label><label>Unit<select class="bc-unit">${['mM','% (w/v)','% (v/v)'].map(t=>`<option ${c.unit===t?'selected':''}>${t}</option>`).join('')}</select></label><button class="btn small" type="button" aria-label="Remove component">Remove</button>`;row.querySelector('button').onclick=()=>row.remove();list.appendChild(row);};
  // <dialog> needs Safari 15.4 or newer; older browsers get the same box shown as a plain overlay.
  const modalOK=typeof dialog.showModal==='function';
  const close=()=>{ if(modalOK&&dialog.open) dialog.close(); dialog.remove(); };
  dialog.querySelector('#bufferAdd').onclick=()=>add(); dialog.querySelector('#bufferCancel').onclick=close; dialog.addEventListener('cancel',()=>dialog.remove());
  (initial?api('/api/buffer-parse',{method:'POST',body:JSON.stringify({text:initial})}):Promise.resolve({ph:'',components:[]})).catch(()=>({ph:'',components:[]})).then(b=>{ dialog.querySelector('#bufferPh').value=b.ph??''; (b.components||[]).forEach(add); if(!(b.components||[]).length) add(); });
  dialog.querySelector('form').onsubmit=async e=>{ e.preventDefault();
    let text=`pH ${dialog.querySelector('#bufferPh').value}`;
    for(const row of list.children){ const cat=row.querySelector('.bc-cat').value,name=row.querySelector('.bc-name').value.trim()||(cat==='GLY'?'Glycerol':''),v=row.querySelector('.bc-value').value,unit=row.querySelector('.bc-unit').value; text+=`; ${cat} ${name}, ${v}${unit==='mM'?' mM':unit}`; }
    try{ const r=await api('/api/buffer-parse',{method:'POST',body:JSON.stringify({text})}); onUse(r.canonical); close(); }catch(err){ dialog.querySelector('#bufferError').textContent=err.message; } };
  if(modalOK) dialog.showModal(); else { dialog.setAttribute('open',''); dialog.classList.add('dialog-fallback'); }
}

// ------------------------------------------------------------------ EXPERT panel used on detail pages
function expertPanelHTML(recs, opts={}){
  if(!recs.length) return `<div class="panel expert-panel"><div class="panel-header"><h3>EXPERT readiness</h3></div><div class="panel-body"><p class="muted-note">An EXPERT record appears once this construct has an expression batch.</p></div></div>`;
  const t=aggregateTotals(recs);
  const missing=[]; const seen=new Set();
  recs.forEach(r=>r.missing.forEach(x=>{ if(x.importance==='optional') return; const k=`${x.id}|${x.entity}`; if(seen.has(k)) return; seen.add(k); missing.push({...x, rec:r}); }));
  missing.sort((a,b)=>(a.importance==='critical'?0:1)-(b.importance==='critical'?0:1));
  const show=missing.slice(0,opts.limit||8);
  return `<div class="panel expert-panel"><div class="panel-header"><h3>EXPERT readiness</h3>${opts.button||''}</div><div class="panel-body">
    <div class="expert-meters">${meter('critical',t.critical)}${meter('highly_enabling',t.highly_enabling)}${meter('optional',t.optional)}</div>
    ${show.length?`<ul class="missing-list">${show.map(x=>`<li><span class="eid">${esc(x.id)}</span><span class="lab">${esc(x.label)}<small>${esc(x.hint||'')}</small></span><span class="imp ${x.importance}">${esc(IMP_LABEL[x.importance])}</span><button class="btn small" data-ui="xfill" data-x="${esc(x.id)}" data-entity="${esc(x.entity||'')}" data-key="${esc(x.key||'')}" data-rec="${esc(x.rec.record_code)}">Fill</button></li>`).join('')}</ul>${missing.length>show.length?`<div class="missing-more">+ ${missing.length-show.length} more · see EXPERT reporting</div>`:''}`
      :`<p class="muted-note">All critical and highly enabling EXPERT fields are filled for ${recs.length===1?'this record':`these ${recs.length} records`}.</p>`}
    ${recs.some(r=>r.notes?.length)?`<p class="muted-note">${esc(recs.find(r=>r.notes?.length).notes[0])}</p>`:''}
  </div></div>`;
}
function fillMissing(btn){
  const rec=xRecords().find(r=>r.record_code===btn.dataset.rec); const entity=btn.dataset.entity, key=btn.dataset.key||undefined;
  if(!rec) return;
  if(entity==='constructs'){ if(key) return openExpert('constructs',rec.construct_id,key); const c=state.data.constructs.find(x=>x.id===rec.construct_id); state.modal={type:'construct',title:`Edit ${c.internal_id}`,record:c}; return renderModal(); }
  if(entity==='expressions'){ if(key) return openExpert('expressions',rec.expression_id,key); return openExpressionEdit(rec.expression_id); }
  if(entity==='purifications'){ if(rec.purification_id) return openExpert('purifications',rec.purification_id,key); return startPurification(rec.expression_id); }
  if(entity==='operations'){
    if(!rec.purification_id) return startPurification(rec.expression_id);
    const step = btn.dataset.x==='P2' ? rec.step_operation_ids?.[0] : null;
    if(step && key) return openExpert('operations',step,key);
    state.modal={type:'operation',title:'Add purification operation',prefill:{purification_id:rec.purification_id}}; return renderModal();
  }
  if(entity==='pools'){
    if(!rec.purification_id) return startPurification(rec.expression_id);
    const pid=rec.final_pool_ids?.[0];
    if(pid) return openExpert('pools',pid,key);
    if(rec.pool_ids?.length){ toast('Mark the final product pool first: open the pool and set Reporting role to "Final product".'); const p=state.data.pools.find(x=>x.id===rec.pool_ids[rec.pool_ids.length-1]); state.modal={type:'pool-edit',title:`Edit ${p.pool_id}`,record:p}; return renderModal(); }
    state.modal={type:'pool',title:'Add pool / branch',prefill:{purification_id:rec.purification_id}}; return renderModal();
  }
}
function startPurification(eid){ state.modal={type:'purification',title:'New purification',prefill:{expression_batch_id:eid}}; renderModal(); }
function openExpressionEdit(id){ const e=state.data.expressions.find(x=>x.id===id); state.modal={type:'expression',title:`Edit ${e.expression_id}`,prefill:{...e},record:e}; renderModal(); }

// ------------------------------------------------------------------ dashboard
function dashboardHTML(){
  const d=state.data; const recs=xRecords();
  if(!d.constructs.length){
    const steps=(UI.help?.getting_started||[]).map((s,i)=>`<li class="gs-step"><div><strong>${i+1}. ${esc(s.title)}</strong><p>${esc(s.text)}</p></div>${s.button?`<button class="btn small" ${s.action?`data-action="${esc(s.action)}"`:s.ui?`data-ui="${esc(s.ui)}"`:`data-page="${esc(s.go)}"`}>${esc(s.button)}</button>`:''}</li>`).join('');
    return layout(`<div class="panel"><div class="empty-cta">
      <h3>Welcome to PurifyLog</h3>
      <p>Record constructs, expression and purification with full lineage, and capture the EXPERT reporting fields as you go. Every field explains itself underneath; the Help page has the rest.</p>
      <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap"><button class="btn" data-action="demo">Load demo data</button>${(state.data.people||[]).length?'':'<button class="btn" data-ui="add-person">Add yourself (ORCID iD)</button>'}<button class="btn" data-page="labsetup">Set up equipment</button><button class="btn" data-page="help">Help</button><button class="btn primary" data-action="new-construct">New construct</button></div>
    </div>${steps?`<div class="panel-body"><h3 style="margin:0 0 10px">Getting started</h3><ol class="gs-list">${steps}</ol></div>`:''}</div>`,'Dashboard');
  }
  const crit=recs.filter(r=>!r.missing.some(m=>m.importance==='critical')).length;
  const finals=(state.report?.records||[]).filter(r=>r.entity_type==='pools'&&r.fields.sample_role==='final').length;
  const negatives=recs.filter(r=>NEGATIVE.has(r.outcome)).length;
  const attention=[...recs].sort((a,b)=>b.missing.filter(m=>m.importance==='critical').length-a.missing.filter(m=>m.importance==='critical').length).slice(0,6);
  const insts=d.equipment_instances||[];
  const service=insts.map(i=>({...i,due:daysUntil(i.next_service_due)})).filter(i=>(i.due!=null&&i.due<=30)||['In repair','Out of service'].includes(i.status)).sort((a,b)=>(a.due??999)-(b.due??999)).slice(0,6);
  const recent=[...d.expressions.map(e=>({kind:'Expression',code:e.expression_id,text:e.construct_target,date:e.harvest_date||e.created_at,go:`data-ui="open-expression" data-id="${e.id}"`})),
                ...d.purifications.map(p=>({kind:'Purification',code:p.purification_id,text:p.workflow_summary||p.construct_target,date:p.purification_date||p.created_at,go:`data-action="open-purification" data-id="${p.id}"`}))]
               .sort((a,b)=>String(b.date).localeCompare(String(a.date))).slice(0,7);
  const problems=dataChecksOn()?(state.report?.quality||[]).filter(i=>i.level==='problem').length:0;
  const content=`${backupReminderHTML()}${problems?`<div class="notice backup-reminder"><div><strong>${problems} data problem${problems===1?'':'s'} to fix.</strong> Values that contradict each other, or that cannot be right (for example more protein than the cell pellet could contain).</div><button class="btn small" data-page="quality">Open Data checks</button></div>`:''}
    <div class="kpis">
      <div class="kpi"><div class="label">Constructs</div><div class="value">${d.stats.constructs}</div><div class="hint">${plural(d.stats.plates||0,'plate')}</div></div>
      <div class="kpi"><div class="label">Expression batches</div><div class="value">${d.stats.expressions}</div><div class="hint">${HAS('science')?`${negatives} negative result${negatives===1?'':'s'} kept`:plural(new Set(d.expressions.map(e=>e.construct_id)).size,'construct')}</div></div>
      <div class="kpi"><div class="label">Purifications</div><div class="value">${d.stats.purifications}</div><div class="hint">${finals} final pool${finals===1?'':'s'} marked</div></div>
      ${hook('dashboardKpis')}
      ${HAS('science')?`<div class="kpi"><div class="label">EXPERT critical complete</div><div class="value">${crit}<small> / ${recs.length}</small></div><div class="hint">expression × purification records</div></div>`:''}
    </div>
    <div class="grid-2">
      ${HAS('science')?`<div class="panel"><div class="panel-header"><h3>EXPERT: records needing attention</h3><button class="btn small" data-page="reporting">Open EXPERT reporting</button></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Record</th><th>Template</th><th>Critical</th><th>Highly enabling</th><th>Score</th></tr></thead><tbody>
        ${attention.map(r=>`<tr class="row-link" data-ui="open-expression" data-id="${r.expression_id}"><td><span class="code">${esc(r.record_code)}</span><div class="muted">${esc(r.target||'')}</div></td><td>${esc({bacterial:'E. coli',insect:'Insect',mammalian:'Mammalian',cell_free:'Cell-free'}[r.template])}${r.system?'':' <span class="pill warn" title="Expression system not set">?</span>'}</td><td>${meter('critical',r.totals.critical,true)}</td><td>${meter('highly_enabling',r.totals.highly_enabling,true)}</td><td>${scoreBadge(r)}</td></tr>`).join('')}
        </tbody></table></div></div>`:''}
      <div class="stack" ${HAS('science')?'':'style="display:contents"'}>
        <div class="panel"><div class="panel-header"><h3>Recent work</h3></div><div class="panel-body"><div class="mini-list">
          ${recent.map(x=>`<div class="mini-item row-link" ${x.go}><div><div class="kind muted" style="font-size:11px">${esc(x.kind)}</div><span class="code">${esc(x.code)}</span> <span class="muted">${esc(x.text||'')}</span></div><span class="muted">${fmtDate(x.date)}</span></div>`).join('')||'<p class="muted-note">Nothing yet.</p>'}
        </div></div></div>
        <div class="panel"><div class="panel-header"><h3>Equipment</h3><button class="btn small" data-page="${EXT.pages.maintenance?'maintenance':'labsetup'}">${EXT.pages.maintenance?'Maintenance':'Lab setup'}</button></div><div class="panel-body">
          ${service.length?`<div class="mini-list">${service.map(i=>`<div class="mini-item"><div><strong>${esc(i.asset_tag||i.display_name||'')}</strong> <span class="muted">${esc(i.manufacturer)} ${esc(i.model_name)}</span></div>${i.status!=='Active'?`<span class="pill bad">${esc(i.status)}</span>`:i.due<0?`<span class="pill bad">service overdue ${-i.due} d</span>`:`<span class="pill warn">service in ${i.due} d</span>`}</div>`).join('')}</div>`
            :`<p class="muted-note">${insts.length?`${insts.length} instrument${insts.length===1?'':'s'} registered; none due for service in the next 30 days.`:'No physical instruments registered yet. Add them in Lab setup or import them from Excel.'}</p>`}
        </div></div>
      </div>
    </div>`;
  return layout(content,'Dashboard',`${hook('dashboardActions')}<button class="btn primary" data-action="new-construct">New construct</button>`);
}

// ------------------------------------------------------------------ constructs
function constructDetailHTML(){
  const c=state.data.constructs.find(x=>x.id===state.selectedConstruct);
  if(!c){ state.selectedConstruct=null; return constructsHTML(); }
  const expressions=state.data.expressions.filter(e=>e.construct_id===c.id);
  const f=metaOf('constructs',c.id).fields;
  const recs=xRecords().filter(r=>r.construct_id===c.id);
  const rr=(state.report?.records||[]).find(r=>r.entity_type==='constructs'&&r.record_id===c.id);
  const bad=rr?.invalid_identifiers||[];
  const def=[['Persistent ID',pidHTML(c.uid)],['Description',val(c.description)],['Boundaries',val(c.domain_boundaries)],['Source organism',`${val(c.source_organism)}${f.ncbi_taxonomy_id?` · ${idLinks('taxonomy',f.ncbi_taxonomy_id)}`:''}`],['Gene (HGNC)',val(f.gene_name)],['UniProt',idLinks('uniprot',f.uniprot_accession)],['PDB',idLinks('pdb',f.pdb_ids)],
    ...(f.addgene_id?[['Addgene',idLinks('addgene',f.addgene_id)]]:[]),...(f.sequence_accession?[['Sequence accession',idLinks('sequence',f.sequence_accession)]]:[]),
    ['Plasmid',val(c.plasmid_name)],['Vector backbone',val(c.vector_backbone)],['Tag / fusion',val(c.tag_fusion)],['Cleavage',val([c.cleavage_protease,c.cleavage_site].filter(Boolean).join(' · '))],
    ['Resistance',val(c.antibiotic_resistance)],['Length',c.sequence_length?`${c.sequence_length} aa`:'—'],['MW',c.molecular_weight_kda?`${fmt(c.molecular_weight_kda)} kDa`:'—'],['ε280',val(c.extinction_coefficient)],['pI',val(c.theoretical_pi)],
    ['Client / project',val([c.client,c.project].filter(Boolean).join(' · '))],['Notes',val(c.notes)]];
  const content=`<div class="detail-head"><div><span class="code">${esc(c.internal_id)}</span><h3>${esc(c.target_name)}</h3>
      <div class="chips">${f.confidential==='yes'?'<span class="pill warn">Confidential</span>':''}${f.sequence_verified==='yes'?'<span class="pill ok">Sequence verified</span>':''}${f.localisation?`<span class="pill">${esc(f.localisation)}</span>`:''}</div>
      <div class="attrib">${attributionHTML(c)}</div></div>
    <div class="detail-actions">${HAS('science')?`<button class="btn" data-ui="expert" data-entity="constructs" data-id="${c.id}">EXPERT details</button>`:''}<button class="btn" data-action="edit-construct" data-id="${c.id}">Edit</button><button class="btn danger" data-action="delete-construct" data-id="${c.id}">Delete</button></div></div>
    ${bad.length?`<div class="notice"><strong>Check ${bad.length===1?'this identifier':'these identifiers'}:</strong> ${bad.map(b=>`${esc(b.label)} “${esc(b.values.join(', '))}” — ${esc(b.message)}`).join('; ')}. Correct ${bad.length===1?'it':'them'} in <button class="link-btn" data-ui="expert" data-entity="constructs" data-id="${c.id}">EXPERT details</button>.</div>`:''}
    <div class="detail-layout">
      <div class="stack">
        <div class="panel detail-card">${dlist(def)}
          ${c.sequence?`<h4 style="margin:20px 0 8px">Expressed sequence <span class="muted" style="font-weight:600">${f.sequence_scope==='full_expressed'?'(full expressed, incl. tags)':f.sequence_scope==='mature'?'(mature form)':'(scope not stated)'}</span></h4><div class="sequence-box">${esc(c.sequence)}</div>`:''}
          ${f.coding_dna_sequence?`<h4 style="margin:16px 0 8px">Coding DNA (C1)</h4><div class="sequence-box">${esc(f.coding_dna_sequence)}</div>`:''}
        </div>
        ${HAS('science')?calculatedPanelHTML(c):''}
        ${(c.physical_stocks||[]).length?`<div class="panel"><div class="panel-header"><h3>Physical stocks</h3>${hook('labelsButton','con',c.id)}</div><div class="panel-body"><div class="mini-list">${c.physical_stocks.map(s=>`<div class="mini-item"><div><strong>${esc(s.stock_type)}</strong> <span class="muted">${esc(s.label||'')} ${esc(s.amount||'')}</span></div><span class="muted">${esc(locationSummary(s.location||{}))}</span></div>`).join('')}</div></div></div>`:''}
        ${historyPanelHTML('constructs',c.id)}
      </div>
      <div class="stack">
        ${HAS('science')?expertPanelHTML(recs):''}
        ${HAS('science')?similarPanelHTML(c):''}
        <div class="panel"><div class="panel-header"><h3>Expression batches</h3><button class="btn small primary" data-action="new-expression" data-construct-id="${c.id}">Add batch</button></div><div class="panel-body">
          ${expressions.length?`<div class="mini-list">${expressions.map(e=>{const ef=metaOf('expressions',e.id).fields;return `<div class="mini-item row-link" data-ui="open-expression" data-id="${e.id}"><div><span class="code">${esc(e.expression_id)}</span><div class="muted">${esc(e.host||'host?')} · ${fmt(e.culture_volume_l)} L · ${e.temperature_c!=null?fmt(e.temperature_c)+' °C':'—'}</div></div>${outcomePill(ef.outcome)}</div>`;}).join('')}</div>`:'<div class="empty"><strong>No expression batches</strong>Add the first batch for this construct.</div>'}
        </div></div>
      </div>
    </div>`;
  return layout(content,`${c.internal_id} · ${c.target_name}`,`<button class="btn" data-action="back-constructs">← Constructs</button>`);
}


// ------------------------------------------------------------------ constructs list & sample inventory
function constructsHTML(){
  const q=(state.search||'').trim().toLowerCase();
  const rows=state.data.constructs.filter(c=>!q||[c.internal_id,c.target_name,c.source_organism,c.project,c.client,c.tag_fusion,c.vector_backbone].some(v=>String(v||'').toLowerCase().includes(q)));
  const byC={}; xRecords().forEach(r=>(byC[r.construct_id]=byC[r.construct_id]||[]).push(r));
  const nExpr={}; state.data.expressions.forEach(e=>{nExpr[e.construct_id]=(nExpr[e.construct_id]||0)+1;});
  const pg=paged('constructs',rows,q);
  const content=`<div class="table-tools"><input type="search" id="searchBox" data-keep-focus="constructs" value="${esc(state.search||'')}" placeholder="Filter by ID, target, organism, vector, project…"><span class="muted">${rows.length} of ${state.data.constructs.length}</span></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Construct</th><th>Target</th><th>Organism</th><th>Vector · tag</th><th class="num">Batches</th>${HAS('science')?'<th>EXPERT critical</th>':''}</tr></thead><tbody>
    ${rows.length?pg.rows.map(c=>{const f=metaOf('constructs',c.id).fields;const n=nExpr[c.id]||0;return `<tr class="row-link" data-ui="open-construct" data-id="${c.id}">
      <td><span class="code">${esc(c.internal_id)}</span>${f.confidential==='yes'?' <span class="pill warn">confidential</span>':''}</td>
      <td><strong>${esc(c.target_name)}</strong><div class="muted">${esc(c.domain_boundaries||c.description||'')}</div></td>
      <td>${val(c.source_organism)}</td><td>${val(c.vector_backbone)}<div class="muted">${esc(c.tag_fusion||'')}</div></td>
      <td class="num">${n}</td>${HAS('science')?`<td>${byC[c.id]?meter('critical',aggregateTotals(byC[c.id]).critical,true):'<span class="muted">no batch yet</span>'}</td>`:''}</tr>`;}).join('')
    :`<tr><td colspan="6"><div class="empty"><strong>No constructs found</strong>${state.data.constructs.length?'Change the filter.':'Create the first construct.'}</div></td></tr>`}
    </tbody></table></div>${pg.footer}</div>`;
  return layout(content,'Constructs',`<button class="btn primary" data-action="new-construct">New construct</button>`);
}
function inventoryHTML(){
  const alt=hook('inventoryView'); if(alt) return alt;
  const all=state.data.physical_samples||[]; const q=(UI.invQuery||'').toLowerCase(); const type=UI.invType||'';
  const types=[...new Set(all.map(s=>s.sample_type))].sort();
  const rows=all.filter(s=>(!type||s.sample_type===type)&&(!q||[s.sample_code,s.label,s.construct_internal_id,s.expression_id,s.pool_code,locationSummary(s.location||{})].some(v=>String(v||'').toLowerCase().includes(q))));
  const unplaced=all.filter(s=>!Object.keys(s.location||{}).length).length;
  const pg=paged('inv',rows,q+'|'+type); UI.invRows=rows;
  const content=`<div class="table-tools"><span style="display:flex;gap:8px;flex-wrap:wrap"><input type="search" data-ui="inv-search" data-keep-focus="inv" placeholder="Find a tube, box or freezer…" value="${esc(UI.invQuery||'')}">
      <select data-ui="inv-type" aria-label="Sample type"><option value="">All types (${all.length})</option>${types.map(t=>`<option ${t===type?'selected':''}>${esc(t)}</option>`).join('')}</select></span>
      <span style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">${hook('inventoryTools',rows)}<span class="muted">${rows.length===all.length?`${all.length} samples`:`${rows.length} of ${all.length}`}${unplaced?` · <span class="due-soon">${unplaced} without a location</span>`:''}</span></span></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Sample</th><th>Type</th><th>From</th><th class="num">Amount</th><th>Location</th><th class="num">Moves</th><th></th></tr></thead><tbody>
    ${pg.rows.map(s=>{const lineage=[s.construct_internal_id,s.expression_id,s.pool_code].filter(Boolean).pop()||s.plate_code||'—';const loc=Object.keys(s.location||{}).length?esc(locationSummary(s.location)):'<span class="pill warn">not recorded</span>';
      return `<tr><td><span class="code">${esc(s.sample_code)}</span>${s.label&&s.label!==s.sample_code?`<div class="muted">${esc(s.label)}</div>`:''}</td><td>${esc(s.sample_type)}</td><td class="muted">${esc(lineage)}</td>
      <td class="num">${s.amount_value!=null?`${fmt(s.amount_value)} ${esc(s.amount_unit||'')}`:'—'}</td><td>${loc}</td><td class="num">${Math.max(0,(s.location_history||[]).length-1)}</td>
      <td style="white-space:nowrap"><button class="btn small" data-action="move-sample" data-id="${s.id}">Move</button></td></tr>`;}).join('')||`<tr><td colspan="7"><div class="empty"><strong>No samples</strong>${all.length?'Change the filter.':'Construct stocks, plates, pellet tubes and pools appear here.'}</div></td></tr>`}
    </tbody></table></div>${pg.footer}</div>
    <p class="muted-note" style="margin-top:8px">Moving a sample keeps its previous locations as history.</p>`;
  return layout(content,'Sample inventory',hook('inventoryActions'));
}

// ------------------------------------------------------------------ expressions
function expressionsHTML(){
  const rows=state.data.expressions; const q=(UI.exprQuery||'').toLowerCase();
  const list=rows.filter(e=>!q||[e.expression_id,e.construct_target,e.construct_internal_id,e.host,e.medium].some(v=>String(v||'').toLowerCase().includes(q)));
  const recByExpr={}; xRecords().forEach(r=>{(recByExpr[r.expression_id]=recByExpr[r.expression_id]||[]).push(r);});
  const pg=paged('expr',list,q);
  const content=`<div class="table-tools"><input type="search" data-ui="expr-search" data-keep-focus="expr" placeholder="Filter by ID, construct, host…" value="${esc(UI.exprQuery||'')}"><span class="muted">${list.length} of ${rows.length}</span></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Expression</th><th>Construct</th><th>System</th><th>Host · culture</th><th>Outcome</th>${HAS('science')?'<th>EXPERT critical</th>':''}<th></th></tr></thead><tbody>
    ${list.length?pg.rows.map(e=>{const f=metaOf('expressions',e.id).fields;const t=aggregateTotals(recByExpr[e.id]||[]);return `<tr class="row-link" data-ui="open-expression" data-id="${e.id}">
      <td><span class="code">${esc(e.expression_id)}</span><div class="muted">${fmtDate(e.harvest_date)}</div></td>
      <td><strong>${esc(e.construct_target)}</strong><div class="muted">${esc(e.construct_internal_id)}</div></td>
      <td>${f.expression_system?`<span class="pill info">${esc(SYSTEM_LABEL[f.expression_system]||f.expression_system)}</span>`:'<span class="pill warn">not set</span>'}${f.scale?`<div class="muted" style="margin-top:4px">${esc(pretty(f.scale))}</div>`:''}</td>
      <td>${val(e.host)}<div class="muted">${fmt(e.culture_volume_l)} L ${esc(e.medium||'')}${e.temperature_c!=null?` · ${fmt(e.temperature_c)} °C`:''}</div></td>
      <td>${outcomePill(f.outcome)}</td>
      ${HAS('science')?`<td>${meter('critical',t.critical,true)}</td>`:''}
      <td><button class="btn small primary" data-action="new-purification" data-expression-id="${e.id}">Purify</button></td></tr>`;}).join('')
    :`<tr><td colspan="7"><div class="empty"><strong>No expression batches</strong>${rows.length?'Change the filter.':'Create a construct first, then an expression batch.'}</div></td></tr>`}
    </tbody></table></div>${pg.footer}</div>`;
  return layout(content,'Expression batches',`<button class="btn primary" data-action="new-expression">New expression batch</button>`);
}
function expressionDetailHTML(){
  const e=state.data.expressions.find(x=>x.id===state.selectedExpression);
  if(!e){ state.selectedExpression=null; return expressionsHTML(); }
  const f=metaOf('expressions',e.id).fields;
  const recs=xRecords().filter(r=>r.expression_id===e.id);
  const purs=state.data.purifications.filter(p=>p.expression_batch_id===e.id);
  const induction=e.induction||[f.inducer,f.inducer_concentration!=null?`${f.inducer_concentration} ${f.inducer_unit||''}`:''].filter(Boolean).join(' ');
  const culture=[['Persistent ID',pidHTML(e.uid)],['Construct',`<button class="link-btn" data-ui="open-construct" data-id="${e.construct_id}">${esc(e.construct_internal_id)}</button> · ${esc(e.construct_target)}`],
    ['Source',val([e.source_type,e.source_plate_code].filter(Boolean).join(' · '))],['Host',`${val(e.host)}${hostIdsHTML(e.host)}`],['Medium',val([e.medium,f.medium_composition].filter(Boolean).join(' — '))],
    ['Culture volume',e.culture_volume_l!=null?`${fmt(e.culture_volume_l)} L`:'—'],['Temperature',e.temperature_c!=null?`${fmt(e.temperature_c)} °C${f.pre_induction_temperature_c!=null?` (before induction ${fmt(f.pre_induction_temperature_c)} °C)`:''}`:'—'],
    ['Induction',val(induction)],['OD600 at induction',val(f.induction_od600)],['Shaking',f.agitation_rpm!=null?`${fmt(f.agitation_rpm)} rpm`:'—'],['Container',val(f.vessel_type)],
    ['Expression time',f.post_induction_h!=null?`${fmt(f.post_induction_h)} h`:'—'],['Antibiotics',formatAntibiotics(e)],['Harvest',fmtDate(e.harvest_date)],['Notes',val(e.notes)]];
  const pellets=(e.pellet_masses_g||[]).map((m,i)=>({m,loc:(e.pellet_locations||[])[i]||{}}));
  const content=`<div class="detail-head"><div><span class="code">${esc(e.expression_id)}</span><h3>${esc(e.construct_target)}</h3>
      <div class="chips">${f.expression_system?`<span class="pill info">${esc(SYSTEM_LABEL[f.expression_system])}</span>`:'<span class="pill warn">Expression system not set</span>'}${f.scale?`<span class="pill">${esc(pretty(f.scale))}</span>`:''}${outcomePill(f.outcome)}${f.total_expression?`<span class="pill">soluble expression: ${esc(f.total_expression)}</span>`:''}</div>
      <div class="attrib">${attributionHTML(e)}</div></div>
    <div class="detail-actions">${HAS('science')?`<button class="btn" data-ui="expert" data-entity="expressions" data-id="${e.id}">EXPERT details</button>`:''}<button class="btn" data-ui="edit-expression" data-id="${e.id}">Edit</button><button class="btn danger" data-action="delete-expression" data-id="${e.id}">Delete</button></div></div>
    ${f.failure_reason?`<div class="notice"><strong>${esc(pretty(f.outcome||'Outcome'))}:</strong> ${esc(f.failure_reason)}</div>`:''}
    <div class="detail-layout">
      <div class="stack">
        <div class="panel detail-card">${dlist(culture)}</div>
        ${(e.starter_cultures||[]).length?`<div class="panel"><div class="panel-header"><h3>Starter cultures</h3></div><div class="panel-body"><div class="mini-list">${e.starter_cultures.map((s,i)=>`<div class="mini-item"><div><strong>Starter ${i+1}</strong> <span class="muted">${esc(s.host||'')} · ${esc(s.medium||'')} · ${fmt(s.volume_ml)} mL, ${fmt(s.inoculum_used_ml)} mL used</span></div><span class="muted">${s.temperature_c!=null?fmt(s.temperature_c)+' °C':''} ${s.growth_time_h!=null?fmt(s.growth_time_h)+' h':''}</span></div>`).join('')}</div></div></div>`:''}
        <div class="panel"><div class="panel-header"><h3>Pellet tubes</h3><span style="display:flex;gap:8px;align-items:center"><span class="muted">${e.pellet_mass_total_g!=null?`${fmt(e.pellet_mass_total_g)} g total`:''}</span>${pellets.length?hook('labelsButton','expr',e.id):''}</span></div><div class="panel-body">
          ${pellets.length?`<div class="mini-list">${pellets.map((p,i)=>`<div class="mini-item"><div><span class="code">${esc(e.expression_id)}-PEL${String(i+1).padStart(2,'0')}</span> <span class="muted">${p.m!=null?fmt(p.m)+' g':'mass not recorded'}</span></div><span class="muted">${esc(locationSummary(p.loc))}</span></div>`).join('')}</div>`:'<p class="muted-note">No pellet tubes recorded.</p>'}
        </div></div>
        ${historyPanelHTML('expressions',e.id)}
      </div>
      <div class="stack">
        ${HAS('science')?expertPanelHTML(recs):''}
        <div class="panel"><div class="panel-header"><h3>Purifications</h3><button class="btn small primary" data-action="new-purification" data-expression-id="${e.id}">New purification</button></div><div class="panel-body">
          ${purs.length?`<div class="mini-list">${purs.map(p=>{const pf=metaOf('purifications',p.id).fields;return `<div class="mini-item row-link" data-action="open-purification" data-id="${p.id}"><div><span class="code">${esc(p.purification_id)}</span><div class="muted">${esc(p.workflow_summary||'')}</div></div>${outcomePill(pf.outcome)}</div>`;}).join('')}</div>`:`<p class="muted-note">${NEGATIVE.has(f.outcome)?'Not purified. The negative expression result is still part of the EXPERT export.':'No purification yet.'}</p>`}
        </div></div>
      </div>
    </div>`;
  return layout(content,`${e.expression_id}`,`<button class="btn" data-ui="back-expressions">← Expression</button>`);
}

// ------------------------------------------------------------------ plates (edit added)
function platesHTML(){
  const rows=state.data.plates; const pg=paged('plates',rows);
  const content=`<div class="panel"><div class="table-wrap"><table class="data-table">
    <thead><tr><th>Plate</th><th>Construct</th><th>Host</th><th>Medium</th><th>Selection</th><th>Location</th><th>Date</th><th></th></tr></thead>
    <tbody>${rows.length?pg.rows.map(p=>`<tr>
      <td><span class="code">${esc(p.plate_id)}</span></td><td><strong>${esc(p.construct_internal_id)}</strong><div class="muted">${esc(p.construct_target)}</div></td>
      <td>${val(p.host)}</td><td>${val(p.medium)}</td><td>${esc((p.antibiotics||[]).map(a=>a.name).filter(Boolean).join(' + ')||'—')}</td>
      <td>${esc(locationSummary(p.location||{}))}</td><td>${val(p.prepared_date)}</td>
      <td style="white-space:nowrap"><button class="btn small" data-ui="edit-plate" data-id="${p.id}">Edit</button> <button class="btn small danger" data-action="delete-plate" data-id="${p.id}">Delete</button></td></tr>`).join('')
    :`<tr><td colspan="8"><div class="empty"><strong>No plates recorded</strong>Plate / transformation records are optional between construct and expression.</div></td></tr>`}</tbody></table></div>${pg.footer}</div>`;
  return layout(content,'Plates / transformation',`<button class="btn primary" data-action="new-plate">New plate</button>`);
}

// ------------------------------------------------------------------ purification list (filter, paging)
function purificationsHTML(){
  const runs=state.data.purifications; const q=(UI.purQuery||'').trim().toLowerCase();
  const list=runs.filter(p=>!q||[p.purification_id,p.construct_target,p.expression_id,p.workflow_summary,p.starting_material].some(v=>String(v||'').toLowerCase().includes(q)));
  const nOps={}, nPools={};
  state.data.operations.forEach(o=>{nOps[o.purification_id]=(nOps[o.purification_id]||0)+1;});
  state.data.pools.forEach(o=>{nPools[o.purification_id]=(nPools[o.purification_id]||0)+1;});
  const pg=paged('pur',list,q);
  const content=`<div class="table-tools"><input type="search" data-ui="pur-search" data-keep-focus="pur" placeholder="Filter by ID, protein, expression batch, workflow…" value="${esc(UI.purQuery||'')}"><span class="muted">${list.length===runs.length?`${runs.length} runs`:`${list.length} of ${runs.length}`}</span>${hook('purificationsActions')}</div>
    <div class="purification-list">
    ${list.length?pg.rows.map(p=>{const pf=metaOf('purifications',p.id).fields;return `<div class="pur-card">
        <div class="pur-head"><div><span class="code">${esc(p.purification_id)}</span><h4>${esc(p.construct_target)}</h4><div class="pur-meta">${esc(p.expression_id)} · ${esc(p.purification_date||'Date not set')}${p.source_pool_code?` · source ${esc(p.source_pool_code)}`:''}</div></div>
        <div>${pf.outcome?outcomePill(pf.outcome)+' ':''}<span class="badge gray">${plural(nOps[p.id]||0,'operation')}</span> <span class="badge">${plural(nPools[p.id]||0,'pool')}</span> <button class="btn small" data-action="open-purification" data-id="${p.id}">Open</button></div></div>
        <div class="pur-meta" style="margin-top:10px">${esc(p.workflow_summary||p.starting_material||'No workflow summary')}</div>
      </div>`;}).join('')
    :`<div class="panel"><div class="empty"><strong>No purification runs</strong>${runs.length?'Change the filter.':'Create one from an expression batch.'}</div></div>`}
    </div>${pg.footer?`<div class="panel" style="margin-top:12px">${pg.footer}</div>`:''}`;
  return layout(content,'Purification runs',`<button class="btn primary" data-action="new-purification">New purification</button>`);
}

// ------------------------------------------------------------------ purification detail
function purificationDetailHTML(){
  const p=state.data.purifications.find(x=>x.id===state.selectedPurification);
  if(!p){ state.selectedPurification=null; return purificationsHTML(); }
  const pf=metaOf('purifications',p.id).fields;
  const ops=state.data.operations.filter(o=>o.purification_id===p.id).sort((a,b)=>a.operation_no-b.operation_no);
  const pools=state.data.pools.filter(po=>po.purification_id===p.id);
  const recs=xRecords().filter(r=>r.purification_id===p.id);
  const steps=recs[0]?.step_operation_ids||[];
  const y=(state.report?.yields||[]).find(x=>x.purification_id===p.id);
  const poolHTML=po=>{ const children=pools.filter(c=>c.parent_pool_id===po.id); const mf=metaOf('pools',po.id).fields;
    return `<div class="pool ${po.parent_pool_id?'child':''}"><div class="pool-title"><span><span class="code">${esc(po.pool_id)}</span> ${esc(po.label||'Pool')}</span>${mf.sample_role==='final'?'<span class="pill ok">Final</span>':mf.sample_role?`<span class="pill">${esc(mf.sample_role)}</span>`:''}</div>
      <div class="pool-meta">${fmt(po.volume_ml)} mL · ${fmt(po.concentration_mg_ml)} mg/mL · ${fmt(po.yield_mg)} mg${mf.purity_percent!=null?` · ${fmt(mf.purity_percent)}% pure`:''}${po.status?` · ${esc(po.status)}`:''}</div>
      ${po.buffer?`<div class="pool-meta">${esc(po.buffer)}</div>`:''}<div class="pool-meta">${(po.aliquots||[]).length>1?`${po.aliquots.length} tubes`:esc(locationSummary(po.location||{}))}</div>
      <div style="margin-top:6px;display:flex;gap:4px;flex-wrap:wrap"><button class="btn ghost small" data-ui="edit-pool" data-id="${po.id}">Edit</button>${HAS('science')?`<button class="btn ghost small" data-ui="expert" data-entity="pools" data-id="${po.id}">Quality / EXPERT</button>`:''}<button class="btn ghost small" data-action="delete-pool" data-id="${po.id}">Delete</button></div></div>${children.map(poolHTML).join('')}`; };
  const opRow=o=>{ const of=metaOf('operations',o.id).fields; const si=steps.indexOf(o.id);
    return `<div class="operation"><div class="op-num">${o.operation_no}</div><div><strong>${esc(operationDisplayName(o))}</strong><div class="muted">${esc(o.operation_type==='FPLC chromatography'?[o.fplc_system,o.column_name].filter(Boolean).join(' · '):(o.column_name||o.centrifuge_name||o.method||''))}</div>${si>=0?`<span class="pill info" style="margin-top:6px">EXPERT step ${si+1}</span>`:''}</div>
      <div>${operationSummaryHTML(o)}${of.buffer_composition?`<div class="pool-meta" style="margin-top:6px">${esc(of.buffer_composition)}</div>`:''}${of.output_target_mass_mg!=null?`<div class="pool-meta">Output ${fmt(of.output_target_mass_mg)} mg</div>`:''}
      <div style="margin-top:7px"><button class="btn ghost small" data-action="edit-operation" data-id="${o.id}">Edit</button> ${HAS('science')?`<button class="btn ghost small" data-ui="expert" data-entity="operations" data-id="${o.id}">Buffer / yield</button>`:''} <button class="btn ghost small" data-action="delete-operation" data-id="${o.id}">Delete</button></div></div></div>`; };
  const content=`<div class="detail-head"><div><span class="code">${esc(p.purification_id)}</span><h3>${esc(p.construct_target)}</h3>
      <div class="chips">${outcomePill(pf.outcome)}${pf.purified?`<span class="pill ${pf.purified==='yes'?'ok':'bad'}">purified: ${esc(pf.purified)}</span>`:''}${y?.mg_per_l!=null?`<span class="pill info">${fmt(y.mg_per_l)} mg/L final</span>`:''}</div>
      <div class="attrib">${attributionHTML(p)}</div></div>
    <div class="detail-actions">${HAS('science')?`<button class="btn" data-ui="expert" data-entity="purifications" data-id="${p.id}">EXPERT details</button>`:''}${hook('purificationActions',p)}<button class="btn" data-ui="edit-purification" data-id="${p.id}">Edit</button><button class="btn danger" data-action="delete-purification" data-id="${p.id}">Delete</button></div></div>
    <div class="detail-layout">
      <div class="stack">
        <div class="panel detail-card">${dlist([['Persistent ID',pidHTML(p.uid)],['Expression',`<button class="link-btn" data-ui="open-expression" data-id="${p.expression_batch_id}">${esc(p.expression_id)}</button>${p.source_pool_code?` · from ${esc(p.source_pool_code)}`:''}`],['Date',fmtDate(p.purification_date)],['Starting material',val(p.starting_material)],['Workflow',val(p.workflow_summary)],['Final buffer',val(pf.final_buffer_composition)],['Tag removal',val(pf.tag_removal)],['Working material',esc(locationSummary(p.location||{}))],['Notes',val(p.notes)]])}</div>
        ${hook('planPanel',p)}
        <div class="panel"><div class="panel-header"><h3>Operations</h3><button class="btn small primary" data-action="new-operation" data-purification-id="${p.id}">Add operation</button></div><div class="panel-body">
          ${ops.length?ops.map(opRow).join(''):'<div class="empty"><strong>No operations yet</strong>Add the steps in the order they were performed.</div>'}</div></div>
        ${hook('reportPanel',p)}
        ${historyPanelHTML('purifications',p.id)}
      </div>
      <div class="stack">
        ${HAS('science')?expertPanelHTML(recs):''}
        <div class="panel"><div class="panel-header"><h3>Pools &amp; branches</h3><span style="display:flex;gap:8px">${pools.length?hook('labelsButton','pur',p.id):''}<button class="btn small primary" data-action="new-pool" data-purification-id="${p.id}">Add pool</button></span></div><div class="panel-body">
          ${pools.length?`<div class="pool-tree">${pools.filter(po=>!po.parent_pool_id).map(poolHTML).join('')}</div>`:'<div class="empty"><strong>No pools recorded</strong>Create P01, then branch P02/P03 as needed.</div>'}
          ${y?.issue&&pools.length?`<p class="muted-note" style="margin-top:10px">${esc(y.issue)}</p>`:''}
        </div></div>
      </div>
    </div>`;
  return layout(content,p.purification_id,`<button class="btn" data-action="back-purifications">← Purification</button>`);
}

// ------------------------------------------------------------------ lab setup (equipment + lists, Excel)
const LAB_TABS=[['instruments','Instruments'],['centrifuges','Centrifuges & rotors'],['columns','Columns'],['biology','Strains, media & antibiotics'],['chemicals','Chemicals'],['models','Models & manufacturers'],['lists','Lists']];
function labSetupHTML(){
  const d=state.data; const q=UI.labQuery.toLowerCase(); const has=(...v)=>!q||v.some(x=>String(x??'').toLowerCase().includes(q));
  const counts={chemicals:(d.chemicals||[]).length,instruments:(d.equipment_instances||[]).length,centrifuges:(d.rotor_models||[]).length,columns:(d.column_instances||[]).length+(d.column_models||[]).length,biology:null,models:(d.equipment_models||[]).length,lists:null};
  let body='';
  const statusPill=s=>!s||s==='Active'?'<span class="pill ok dot">Active</span>':s==='Retired'?'<span class="pill">Retired</span>':`<span class="pill bad dot">${esc(s)}</span>`;
  const due=iso=>{const n=daysUntil(iso);if(n==null)return '—';return `<span class="${n<0?'overdue':n<=30?'due-soon':''}">${esc(iso)}${n<0?` · ${-n} d overdue`:n<=30?` · in ${n} d`:''}</span>`;};
  if(UI.labTab==='instruments'){
    const rows=(d.equipment_instances||[]).filter(i=>has(i.asset_tag,i.display_name,i.manufacturer,i.model_name,i.category,i.serial_number));
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter instruments…" value="${esc(UI.labQuery)}"><button class="btn small" data-action="new-equipment-instance">Add instrument</button></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Asset tag</th><th>Instrument</th><th>Category</th><th>Status</th><th>Next service</th><th>Location</th></tr></thead><tbody>
      ${rows.map(i=>`<tr><td><span class="code">${esc(i.asset_tag||'—')}</span></td><td><strong>${esc(i.display_name||i.model_name)}</strong><div class="muted">${esc(i.manufacturer)} ${esc(i.model_name)}${i.serial_number?` · SN ${esc(i.serial_number)}`:''}</div></td><td>${esc(i.category)}</td><td>${statusPill(i.status)}</td><td>${due(i.next_service_due)}</td><td class="muted">${esc(locationSummary(i.location||{}))}</td></tr>`).join('')||`<tr><td colspan="6"><div class="empty"><strong>No instruments yet</strong>Add your centrifuges, ÄKTAs, sonicators… one by one, or fill the Instruments tab of the Excel workbook and import it.</div></td></tr>`}
      </tbody></table></div></div>`;
  } else if(UI.labTab==='centrifuges'){
    const cents=(d.equipment_models||[]).filter(m=>m.category==='Centrifuge');
    const rotors=(d.rotor_models||[]).filter(r=>has(r.name,r.manufacturer,r.rotor_type,r.capacity));
    const compat=d.equipment_rotor_compatibility||[];
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter rotors…" value="${esc(UI.labQuery)}"><span><button class="btn small" data-action="new-equipment-model">Add centrifuge model</button> <button class="btn small" data-action="new-rotor-model">Add rotor</button></span></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Rotor</th><th>Type</th><th class="num">Max rpm</th><th class="num">Max RCF (× g)</th><th>Capacity</th><th>Fits</th></tr></thead><tbody>
      ${rotors.map(r=>`<tr><td><strong>${esc(r.name)}</strong><div class="muted">${esc(r.manufacturer)}</div></td><td>${val(r.rotor_type)}</td><td class="num">${r.max_rpm!=null?fmt(r.max_rpm,0):'—'}</td><td class="num">${r.max_rcf_xg!=null?fmt(r.max_rcf_xg,0):'—'}</td><td>${val(r.capacity)}</td><td>${esc(compat.filter(c=>c.rotor_model_id===r.id).map(c=>cents.find(m=>m.id===c.equipment_model_id)?.model_name).filter(Boolean).join(', ')||'—')}</td></tr>`).join('')||'<tr><td colspan="6"><div class="empty">No rotors match.</div></td></tr>'}
      </tbody></table></div></div>
      <p class="muted-note" style="margin-top:10px">Centrifuge models: ${cents.map(m=>esc(`${m.manufacturer} ${m.model_name}`)).join(', ')||'none'}.</p>`;
  } else if(UI.labTab==='columns'){
    const inst=(d.column_instances||[]).filter(c=>has(c.asset_tag,c.model_name,c.manufacturer,c.serial_number));
    const models=(d.column_models||[]).filter(c=>has(c.name,c.manufacturer,c.technique,c.product_code,c.media_name));
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter columns…" value="${esc(UI.labQuery)}"><span><button class="btn small" data-action="new-column-model">Add column model</button> <button class="btn small" data-action="new-column-instance">Register physical column</button></span></div>
      <div class="section-head" style="margin-top:0"><div><h3>Your columns</h3><p>Physical columns, with run count and cleaning.</p></div></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Asset tag</th><th>Model</th><th>Status</th><th class="num">Runs</th><th>Last cleaned</th><th>Location</th></tr></thead><tbody>
      ${inst.map(c=>`<tr><td><span class="code">${esc(c.asset_tag||'—')}</span></td><td><strong>${esc(c.model_name)}</strong><div class="muted">${esc(c.manufacturer)}${c.serial_number?` · SN ${esc(c.serial_number)}`:''}</div></td><td>${statusPill(c.status)}</td><td class="num">${c.run_count??0}</td><td>${fmtDate(c.last_cleaned_date)}</td><td class="muted">${esc(locationSummary(c.location||{}))}</td></tr>`).join('')||'<tr><td colspan="6"><div class="empty">No physical columns registered.</div></td></tr>'}
      </tbody></table></div></div>
      <div class="section-head"><div><h3>Column catalogue</h3><p>${models.length} models</p></div></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Column</th><th>Technique</th><th class="num">CV (mL)</th><th class="num">Flow (mL/min)</th><th class="num">Pressure (MPa)</th><th>Code</th></tr></thead><tbody>
      ${models.map(c=>`<tr><td><strong>${esc(c.name)}</strong><div class="muted">${esc(c.manufacturer)}${c.media_name?` · ${esc(c.media_name)}`:''}</div></td><td>${val(c.technique)}</td><td class="num">${fmt(c.volume)}</td><td class="num">${c.rec_flow!=null?`${fmt(c.rec_flow)}${c.max_flow!=null?` (max ${fmt(c.max_flow)})`:''}`:'—'}</td><td class="num">${fmt(c.pressure_limit_mpa)}</td><td class="muted">${esc(c.product_code||'')}</td></tr>`).join('')}
      </tbody></table></div></div>`;
  } else if(UI.labTab==='biology'){
    const lib=cat=>d.libraries.filter(i=>i.category===cat&&has(i.value));
    const card=(title,cat)=>`<div class="library-card"><h4>${esc(title)} <button class="btn small" style="float:right" data-action="new-library" data-category="${esc(cat)}">Add</button></h4>${lib(cat).map(i=>`<div class="library-item"><span>${esc(i.value)}</span><button class="btn ghost small" data-action="delete-library" data-id="${i.id}" aria-label="Remove ${esc(i.value)}">×</button></div>`).join('')||'<div class="empty">None</div>'}</div>`;
    const hosts=(d.host_strains||[]).filter(h=>has(h.name,h.organism,h.genotype,h.ncbi_taxonomy_id,h.cellosaurus_id));
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter…" value="${esc(UI.labQuery)}"><span class="muted">Organism, genotype, NCBI Taxonomy and Cellosaurus IDs are edited in the Excel workbook (Host strains tab).</span></div>
      <div class="panel" style="margin-bottom:16px"><div class="table-wrap"><table class="data-table"><thead><tr><th>Host strain / cell line</th><th>Organism</th><th>NCBI Taxonomy</th><th>Cellosaurus</th><th>Genotype</th></tr></thead><tbody>
      ${hosts.map(h=>`<tr><td><strong>${esc(h.name)}</strong></td><td>${val(h.organism)}</td><td>${h.ncbi_taxonomy_id?idLinks('taxonomy',h.ncbi_taxonomy_id):'—'}</td><td>${h.cellosaurus_id?idLinks('cellosaurus',h.cellosaurus_id):'—'}</td><td class="muted">${esc(h.genotype||'')}</td></tr>`).join('')||'<tr><td colspan="5"><div class="empty">No hosts match.</div></td></tr>'}
      </tbody></table></div></div>
      <div class="library-grid">${card('Host suggestions while typing','Hosts')}${card('Media','Media')}${card('Antibiotics','Antibiotics')}</div>`;
  } else if(UI.labTab==='chemicals'){
    const chems=(d.chemicals||[]).filter(c=>has(c.name,c.synonyms,c.chebi_id,c.pubchem_cid));
    const linked=(d.chemicals||[]).filter(c=>c.chebi_id||c.pubchem_cid).length;
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter chemicals…" value="${esc(UI.labQuery)}"><span class="muted">${linked} of ${(d.chemicals||[]).length} linked to ChEBI or PubChem · edit in the Excel workbook (Chemicals tab)</span></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Chemical</th><th>Other names</th><th>ChEBI</th><th>PubChem</th><th>Notes</th></tr></thead><tbody>
      ${chems.map(c=>`<tr><td><strong>${esc(c.name)}</strong></td><td class="muted">${esc(c.synonyms||'')}</td><td>${c.chebi_id?idLinks('chebi',c.chebi_id):'—'}</td><td>${c.pubchem_cid?idLinks('pubchem',c.pubchem_cid):'—'}</td><td class="muted">${esc(c.notes||'')}</td></tr>`).join('')||'<tr><td colspan="5"><div class="empty">No chemicals match.</div></td></tr>'}
      </tbody></table></div></div>
      <p class="muted-note" style="margin-top:8px">Buffer components (e.g. “BUFF HEPES, 50 mM”) are matched to this list by name or other name, and the ML export adds their ChEBI and PubChem IDs. IDs are checked for format only; confirm them on ChEBI or PubChem when you enter them.</p>`;
  } else if(UI.labTab==='models'){
    const models=(d.equipment_models||[]).filter(m=>has(m.manufacturer,m.model_name,m.category));
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter models…" value="${esc(UI.labQuery)}"><span><button class="btn small" data-action="new-manufacturer">Add manufacturer</button> <button class="btn small" data-action="new-equipment-model">Add model</button></span></div>
      <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Model</th><th>Manufacturer</th><th>Category</th><th class="num">Units owned</th></tr></thead><tbody>
      ${models.map(m=>`<tr><td><strong>${esc(m.model_name)}</strong>${m.legacy_brand?`<div class="muted">formerly ${esc(m.legacy_brand)}</div>`:''}</td><td>${esc(m.manufacturer)}</td><td>${esc(m.category)}</td><td class="num">${(d.equipment_instances||[]).filter(i=>i.equipment_model_id===m.id).length}</td></tr>`).join('')}
      </tbody></table></div></div>`;
  } else {
    const cats=['Storage units','Buffers','Clients','Projects','Operation types'];
    body=`<div class="table-tools"><input type="search" data-ui="lab-search" data-keep-focus="lab" placeholder="Filter…" value="${esc(UI.labQuery)}"><span class="muted">Suggestions offered while typing in forms.</span></div><div class="library-grid">${cats.map(cat=>`<div class="library-card"><h4>${esc(cat)} <button class="btn small" style="float:right" data-action="new-library" data-category="${esc(cat)}">Add</button></h4>${d.libraries.filter(i=>i.category===cat&&has(i.value)).map(i=>`<div class="library-item"><span>${esc(i.value)}</span><button class="btn ghost small" data-action="delete-library" data-id="${i.id}" aria-label="Remove ${esc(i.value)}">×</button></div>`).join('')||'<div class="empty">None</div>'}</div>`).join('')}</div>`;
  }
  const content=`
    <div class="panel excel-card"><div class="xl-ico">${ICON.excel}</div>
      <div><h3>Keep your lab lists in Excel</h3><p>Download the lab inventory workbook (people, instruments, centrifuges and rotors, columns, strains, chemicals, media, antibiotics, lists), add or edit rows in Excel, then import it. You'll see every change before it is saved. Blank cells keep existing values; nothing is deleted.</p></div>
      <div class="acts"><button class="btn" data-ui="inv-export">${ICON.down}Download workbook</button><button class="btn primary" data-ui="inv-import">${ICON.up}Import from Excel</button></div></div>
    ${UI.inv?inventoryPreviewHTML():''}
    <div class="tabs" role="tablist" style="margin-top:20px">${LAB_TABS.map(([k,l])=>`<button role="tab" aria-selected="${UI.labTab===k}" class="${UI.labTab===k?'active':''}" data-ui="lab-tab" data-tab="${k}">${l}${counts[k]!=null?`<span class="count">${counts[k]}</span>`:''}</button>`).join('')}</div>
    ${body}`;
  return layout(content,'Lab setup');
}
function inventoryPreviewHTML(){
  const p=UI.inv; const by={}; p.changes.forEach(c=>(by[c.sheet]=by[c.sheet]||[]).push(c));
  const total=p.changes.length;
  return `<div class="panel" style="margin-top:16px" id="invPreview"><div class="panel-header"><h3>Import preview · ${esc(UI.invFile?.name||'workbook')}</h3>
    <div style="display:flex;gap:8px"><button class="btn" data-ui="inv-cancel">Cancel</button><button class="btn primary" data-ui="inv-apply" ${!p.can_apply||!total?'disabled':''}>${total?`Apply ${total} change${total===1?'':'s'}`:'Nothing to apply'}</button></div></div>
    <div class="panel-body">
      ${p.errors.length?`<div class="notice"><strong>${p.errors.length} problem${p.errors.length===1?'':'s'} to fix in the workbook before importing.</strong> Nothing has been saved.</div>${p.errors.map(e=>`<p class="report-error">${esc(e.sheet)}, row ${e.row}: ${esc(e.error)}</p>`).join('')}`:''}
      ${!total&&!p.errors.length?`<p class="muted-note">The workbook matches PurifyLog. Tabs read: ${esc(p.sheets_read.join(', '))}.</p>`:''}
      ${Object.entries(by).map(([sheet,list])=>`<div class="preview-sheet"><h4>${esc(sheet)} · ${list.filter(c=>c.action==='new').length} new, ${list.filter(c=>c.action==='update').length} updated</h4>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Row</th><th>Record</th><th>Change</th></tr></thead><tbody>
        ${list.map(c=>`<tr><td class="muted">${c.row}</td><td><strong>${esc(c.key)}</strong></td><td>${c.action==='new'?'<span class="pill ok">new</span> '+esc(Object.entries(c.record).filter(([k])=>!['asset_tag','name','value'].includes(k)).slice(0,5).map(([k,v])=>`${pretty(k)}: ${v}`).join(' · ')):Object.entries(c.changes).map(([k,v])=>`${esc(pretty(k))}: <span class="diff-old">${esc(v.before??'—')}</span> → <span class="diff-new">${esc(v.after)}</span>`).join('<br>')}</td></tr>`).join('')}
        </tbody></table></div></div>`).join('')}
    </div></div>`;
}

// ------------------------------------------------------------------ backup & data
function backupHTML(){
  const d=state.data;
  const content=`<div class="card-grid">
    <div class="action-card"><h4>Complete backup</h4><p>Database snapshot plus the original instrument files (UNICORN) and a manifest with checksums. Keep this one.</p><button class="btn primary" data-ui="backup-now">${ICON.down}Download full backup (.zip)</button>${lastBackupLine()}</div>
    <div class="action-card"><h4>Database only</h4><p>A consistent SQLite snapshot, safe to take while PurifyLog is running.</p><button class="btn" data-action="backup-db">${ICON.down}Download SQLite</button></div>
    ${HAS('science')?`<div class="action-card"><h4>EXPERT deposition</h4><p>Workbook laid out like EXPERT Supplementary Sheet S2, one tab per expression system. Confidential targets are anonymised.</p><button class="btn" data-ui="expert-export">${ICON.down}EXPERT workbook</button></div>
    <div class="action-card"><h4>ML dataset</h4><p>Tidy tables (one row per expression × purification, negative results included), sequences, a data dictionary, SHA-256 checksums and RO-Crate metadata with authors' ORCID iDs. Rows keep their persistent IDs, so exports can be merged.</p>
      <label class="field" style="margin:0"><span class="muted" style="font-size:12px">Targets</span><select data-ui-select="ml-mode">${[['confidential','Anonymise confidential targets'],['all','Anonymise all targets'],['none','Do not anonymise (lab use only)']].map(([v,l])=>`<option value="${v}" ${UI.mlMode===v?'selected':''}>${l}</option>`).join('')}</select></label>
      <button class="btn" data-ui="ml-export">${ICON.down}Download ML dataset (.zip)</button></div>`:''}
    <div class="action-card"><h4>Lab inventory</h4><p>Equipment and reference lists as an editable Excel workbook.</p><button class="btn" data-ui="inv-export">${ICON.down}Inventory workbook</button></div>
    <div class="action-card"><h4>JSON export</h4><p>All records and reporting metadata for exchange with another PurifyLog. Does not include instrument files.</p><button class="btn" data-action="export-json">${ICON.down}Export JSON</button></div>
    <div class="action-card"><h4>JSON import</h4><p>Load a PurifyLog JSON export into this database. Only works on an empty database.</p><button class="btn" data-action="import-json" ${d.constructs.length?'disabled title="The database is not empty"':''}>${ICON.up}Import JSON</button></div>
    ${!d.constructs.length?`<div class="action-card"><h4>Demo data</h4><p>Load synthetic records that show every part of the workflow, including a negative result and a mammalian expression.</p><button class="btn" data-action="demo">Load demo data</button></div>`:''}
  </div>
  ${snapshotsHTML()}
  <div class="section-head"><div><h3>Where your data lives</h3><p>This database file is the source of your data. Pages, forms and exports are views of it. Back up this folder, or use the buttons above. To restore, run <code>python restore_backup.py backup.zip --destination data_restored</code>.</p></div></div>
  <div class="path-box">${esc(d.database_path||'')}</div>
  <div class="notice" style="margin-top:16px"><strong>Database with frozen experiment reports, not a validated electronic lab notebook.</strong> Records stay editable, and every change is kept in the history with the person who made it. When a purification is finished, <b>Conclude &amp; write report</b> freezes a report written from its records: it cannot be changed or deleted, corrections become new versions with a reason, and its SHA-256 fingerprint shows any change made outside PurifyLog. ${HAS('server')&&serverMode()?'The author is the signed-in account, and a second person can review the report.':'On this computer the author is the person chosen at the top right (attribution, not a sign-in).'} Whether a report counts as your official record is for your institution to decide: file its PDF in your ELN or notebook, cite PurifyLog IDs there (e.g. ${esc(d.purifications?.[0]?.purification_id||'C0001-E001-PUR01')}), and attach a full backup when you need a fixed copy of everything. See docs/DATABASE_VS_ELN.md.</div>`;
  return layout(content,'Backup & data');
}


// ------------------------------------------------------------------ v0.4: people (ORCID), persistent IDs, identifiers, sequences, ML export
const USER_KEY='purifylog.currentUser';
function storedUser(){ try{ return localStorage.getItem(USER_KEY)||''; }catch{ return ''; } }
function storeUser(uid){ try{ if(uid) localStorage.setItem(USER_KEY,uid); else localStorage.removeItem(USER_KEY); }catch{} }

// Every request names the person working (attribution, not authentication).
async function api(path, options={}){
  const headers={'X-PurifyLog-Client':'1',...(options.headers||{})};
  if(UI.userUid) headers['X-PurifyLog-User']=UI.userUid;
  const opts={method:options.method||'GET',headers};
  if(opts.method!=='GET'&&!headers['Content-Type']) headers['Content-Type']='application/json';
  if(options.body!==undefined) opts.body=options.body;
  const r=await fetch(path,opts);
  const ct=r.headers.get('content-type')||'';
  const payload=ct.includes('application/json')?await r.json():await r.text();
  if(r.status===401&&payload&&payload.signin&&serverMode()&&!/^\/api\/(login|setup|password)$/.test(path)){
    UI.session.account=null; renderSignIn('Please sign in again (your session ended).'); throw new Error('Please sign in.');
  }
  if(!r.ok){
    const msg=(payload&&payload.error)||payload||`HTTP ${r.status}`;
    if(/current user/.test(String(msg))){ UI.userUid=''; storeUser(''); }
    throw new Error(msg);
  }
  return payload;
}
async function refresh(){
  const both=await api('/api/bootstrap');
  state.data=both.state; state.report=both.report; UI.dataVersion++;
  if(UI.userUid && !people().some(p=>p.uid===UI.userUid&&p.active)){ UI.userUid=''; storeUser(''); }
  render();
  if(!serverMode() && !UI.userUid && !UI.userPrompted && !state.modal && people().some(p=>p.active)){ UI.userPrompted=true; openChooseUser(); }
}
function people(){ return state.data?.people||[]; }
function personById(id){ return id==null?null:people().find(p=>p.id===id)||null; }
function currentUser(){ return people().find(p=>p.uid===UI.userUid&&p.active)||null; }
function initials(name){ return String(name||'?').replace(/\(.*?\)/g,'').split(/\s+/).filter(Boolean).slice(0,2).map(w=>w[0]).join('').toUpperCase()||'?'; }
function openChooseUser(){ state.modal={type:'choose-user',title:'Who is working?',narrow:true}; renderModal(); }
function userChipHTML(){
  if(!state.data) return '';
  if(serverMode()) return accountChipHTML();
  if(!people().length) return `<button class="user-chip ghosty" data-ui="add-person" title="Identify lab members by ORCID iD so changes are attributed">Add people</button>`;
  const me=currentUser();
  return me?`<button class="user-chip" data-ui="user-menu" title="Changes are attributed to ${esc(me.display_name)}. Click to switch."><span class="avatar">${esc(initials(me.display_name))}</span><span class="nm">${esc(me.display_name)}</span></button>`
           :`<button class="user-chip warn" data-ui="user-menu" title="Choose who you are so changes are attributed">Who is working?</button>`;
}
function chooseUserHTML(){
  const ps=people().filter(p=>p.active);
  return `<form id="modalForm"><p class="muted" style="margin-top:0">Records you create or change will show your name and ORCID iD.</p>
    <div class="choose-list">${ps.map(p=>`<button type="button" class="choose-person ${p.uid===UI.userUid?'active':''}" data-ui="choose-user" data-uid="${esc(p.uid)}"><span class="avatar">${esc(initials(p.display_name))}</span><span><strong>${esc(p.display_name)}</strong><small>${esc(p.orcid||(p.google_scholar_id?'Google Scholar profile':''))}</small></span></button>`).join('')}</div>
    <p class="muted-note" style="margin-bottom:0">Not listed? <button type="button" class="link-btn" data-ui="add-person">Add yourself</button>. This is not a login: anyone at this computer can choose any name.</p></form>`;
}
function personLink(id){
  const p=personById(id); if(!p) return null;
  const link=p.orcid_url||p.google_scholar_url;
  return `${esc(p.display_name)}${link?` <a class="id-link" href="${esc(link)}" target="_blank" rel="noopener" title="${p.orcid_url?'ORCID iD':'Google Scholar profile'}">${p.orcid_url?esc(p.orcid):'Scholar'}</a>`:''}`;
}
function attributionHTML(rec){
  if(!rec) return '';
  const parts=[];
  const by=personLink(rec.created_by);
  parts.push(`Created ${fmtDate(rec.created_at)}${by?` by ${by}`:''}`);
  if(rec.last_edited_at && rec.last_edited_at!==rec.created_logged_at){
    const ed=personLink(rec.last_edited_by);
    parts.push(`last change ${fmtDate(rec.last_edited_at)}${ed?` by ${ed}`:''}`);
  }
  return parts.join(' · ');
}
function pidHTML(uid){
  if(!uid) return '—';
  return `<span class="pid"><code title="Persistent ID: ${esc(uid)}">${esc(uid.slice(0,8))}…</code><button type="button" class="btn ghost small" data-ui="copy" data-copy="${esc(uid)}" title="Copy the full persistent ID">Copy</button></span>`;
}
async function copyText(text){
  try{ await navigator.clipboard.writeText(text); return; }catch{}
  const t=document.createElement('textarea'); t.value=text; t.setAttribute('readonly',''); t.style.position='fixed'; t.style.opacity='0';
  document.body.appendChild(t); t.select(); try{ document.execCommand('copy'); } finally{ t.remove(); }
}
function idURL(kind,id){
  const t=state.report?.identifier_types?.[kind]; if(!t) return null;
  if(kind==='sequence'){ const db=/^(AP|NP|XP|YP|WP)_/.test(id)||/^[A-Z]{3}\d{5,7}(\.\d+)?$/.test(id)?'protein':'nuccore'; return t.url.replace('{db}',db).replace('{id}',encodeURI(id)); }
  return t.url.replace('{id}',encodeURI(id));
}
function idLinks(kind,value){
  if(value===null||value===undefined||value==='') return '—';
  const items=String(value).split(/[,;\s]+/).filter(Boolean);
  return items.map(v=>{ const u=idURL(kind,v); return u?`<a class="id-link" href="${esc(u)}" target="_blank" rel="noopener">${esc(v)}</a>`:esc(v); }).join(', ');
}
function hostIdsHTML(name){
  const h=(state.data.host_strains||[]).find(x=>String(x.name).toLowerCase()===String(name||'').toLowerCase());
  if(!h) return '';
  const bits=[h.ncbi_taxonomy_id?`NCBI Taxonomy ${idLinks('taxonomy',h.ncbi_taxonomy_id)}`:'',h.cellosaurus_id?idLinks('cellosaurus',h.cellosaurus_id):''].filter(Boolean);
  return bits.length?` · ${bits.join(' · ')}`:'';
}
async function resolvePid(uid){
  document.activeElement?.blur(); UI.search='';
  const r=await api(`/api/resolve?id=${encodeURIComponent(uid)}`);
  if(!r.found){ render(); toast('No record with this persistent ID in this database.',true); return; }
  if(r.status==='deleted'){ render(); toast(`Deleted record ${r.code||''} (${pretty(r.table)}), removed ${fmtDate(r.retired_at)}. Its ID stays retired.`); return; }
  const go={page:r.page};
  if(r.table==='constructs') go.selectedConstruct=r.record_id;
  if(r.table==='expression_batches') go.selectedExpression=r.record_id;
  if(r.table==='purifications') go.selectedPurification=r.record_id;
  if(['operations','pools'].includes(r.table)) go.selectedPurification=r.purification_id;
  if(r.table==='physical_samples') go.invQuery=r.code||'';
  if(r.table==='column_instances') go.labTab='columns';
  if(r.table==='equipment_instances') go.labTab='instruments';
  goTo(go);
}

// ---------------- people page
function personForm(p={}){
  return `<form id="modalForm" autocomplete="off"><div class="form-grid">
    <div class="field full"><label>ORCID iD <span class="muted">(preferred)</span></label>
      <div class="inline-input"><input name="orcid" value="${esc(p.orcid||'')}" placeholder="0000-0002-1825-0097 or https://orcid.org/…"><button type="button" class="btn" data-ui="orcid-lookup">Look up on ORCID</button></div>
      <div class="help" id="orcidHelp">A free, permanent researcher identifier, used by journals, funders and databases such as PDB and BioStudies. No ORCID iD yet? <a href="https://orcid.org/register" target="_blank" rel="noopener">Register at orcid.org</a>.</div></div>
    ${input('display_name','Name',p.display_name||'',{required:true})}
    ${input('role','Role',p.role||'',{help:'e.g. Postdoc, Technician, PI'})}
    ${input('google_scholar_id','Google Scholar profile',p.google_scholar_url||'',{full:true,help:'Profile link (…citations?user=…). Accepted when someone has no ORCID iD; Scholar IDs are not permanent identifiers.'})}
    ${input('email','Email',p.email||'',{type:'email'})}
    ${input('affiliation','Affiliation',p.affiliation||'')}
    ${input('ror_id','Institution ROR ID',p.ror_id||'',{help:'e.g. 05gq02987; look it up at ror.org'})}
    <div class="field full"><label class="toggle"><input type="checkbox" name="share_in_exports" ${p.share_in_exports===false?'':'checked'}> Name and ORCID iD may appear in EXPERT and ML exports of records this person created</label>
      <label class="toggle" style="margin-top:6px"><input type="checkbox" name="active" ${p.active===false?'':'checked'}> Active lab member (can be chosen as the person working)</label></div>
    ${textarea('notes','Notes',p.notes||'',{full:true})}
  </div></form>`;
}
async function orcidLookupInModal(btn){
  const form=document.getElementById('modalForm'); const help=document.getElementById('orcidHelp');
  const value=form.elements.orcid.value.trim(); if(!value){ toast('Type the ORCID iD first.',true); return; }
  btn.disabled=true; help.textContent='Looking up the public ORCID record…';
  try{
    const r=await api('/api/orcid-lookup',{method:'POST',body:JSON.stringify({orcid:value})});
    form.elements.orcid.value=r.orcid;
    const fill=(name,v)=>{ if(v&&!form.elements[name].value.trim()) form.elements[name].value=v; };
    fill('display_name',r.name); fill('affiliation',r.affiliation); fill('ror_id',r.ror_id);
    if(r.google_scholar_id) fill('google_scholar_id',`https://scholar.google.com/citations?user=${r.google_scholar_id}`);
    state.modal.lookedUp=true;
    help.innerHTML=`Found on ORCID: <strong>${esc(r.name||'(no public name)')}</strong>${r.affiliation?` · ${esc(r.affiliation)}`:''}. Empty fields were filled in; check them before saving.`;
  }catch(e){ help.textContent=e.message; }
  finally{ btn.disabled=false; }
}
async function savePersonForm(m){
  const form=document.getElementById('modalForm'); const data=formObject(form);
  data.share_in_exports=form.elements.share_in_exports.checked; data.active=form.elements.active.checked; data.check_orcid=!!m.lookedUp;
  const r=m.record?await api(`/api/people/${m.record.id}`,{method:'PUT',body:JSON.stringify(data)}):await api('/api/people',{method:'POST',body:JSON.stringify(data)});
  let note='Person saved.';
  if(!m.record && !UI.userUid && data.active){ UI.userUid=r.uid; storeUser(r.uid); note=`${r.display_name} added and chosen as the person working.`; }
  state.modal=null; await refresh();
  if(r.orcid_check&&!r.orcid_check.ok) toast(`Saved. ${r.orcid_check.message}`,true); else toast(note);
}
function settingsForm(){
  const s=state.data.settings||{};
  return `<form id="modalForm" autocomplete="off"><div class="form-grid">
    ${input('lab_name','Lab or group name',s.lab_name||'',{full:true})}
    ${input('institution','Institution',s.institution||'')}
    ${input('institution_ror','Institution ROR ID',s.institution_ror||'',{help:'Find it at ror.org, e.g. 05gq02987'})}
    ${input('export_license','Licence for exported data',s.export_license||'',{full:true,help:'An SPDX identifier such as CC-BY-4.0 or CC0-1.0, or a URL. Leave blank to decide later.'})}
  </div></form>`;
}
function peopleHTML(){
  const ps=people(); const s=state.data.settings||{};
  const statusPill=p=>p.orcid_status==='found_on_orcid'
    ?`<span class="pill ok" title="Public record found ${esc(fmtDate(p.orcid_checked_at))}${p.orcid_public_name?`: ${esc(p.orcid_public_name)}`:''}">found on ORCID</span>`
    :'<span class="pill" title="Check digit valid; not yet looked up on orcid.org">format checked</span>';
  const content=`
  <div class="grid-2 people-top">
    <div class="panel"><div class="panel-header"><h3>Lab profile</h3><button class="btn small" data-ui="edit-settings">Edit</button></div><div class="panel-body">
      ${dlist([['Lab / group',val(s.lab_name)],['Institution',val(s.institution)],['Institution ROR',s.institution_ror?idLinks('ror',s.institution_ror):'—'],['Licence for exports',val(s.export_license)],['Database ID',pidHTML(s.database_uid)]])}
      <p class="muted-note">Used in exports (ML dataset manifest and RO-Crate metadata). The database ID tells merged exports from different labs apart.</p></div></div>
    <div class="panel"><div class="panel-header"><h3>How people are identified</h3></div><div class="panel-body">
      <p class="muted-note" style="margin-top:0">Each person has an <strong>ORCID iD</strong> (preferred) or a Google Scholar profile. PurifyLog checks the ORCID check digit, and “Check on ORCID” confirms the public record. ${serverMode()?'Each change is attributed to the person signed in, and appears with their iD in exports.':'Choose who is working at the top right: new records and changes are attributed to that person and appear with their iD in exports.'}</p>
      <p class="muted-note">${serverMode()?'Everyone signs in, so each change carries the name of the person who was signed in. Accounts are managed below.':'There are no passwords, so this is attribution, not proof of identity. Signing in with ORCID needs a hosted HTTPS PurifyLog (see docs/IDENTIFIERS_AND_ML.md).'}</p>
      <p class="muted-note" style="margin-bottom:0">For many people at once, use the <strong>People</strong> tab of the lab inventory workbook (Lab setup → Download workbook).</p></div></div>
  </div>
  <div class="section-head"><div><h3>People</h3><p>${ps.filter(p=>p.active).length} active · ${ps.filter(p=>!p.active).length} left</p></div><span><button class="btn" data-ui="inv-export">${ICON.down}Excel workbook</button></span></div>
  <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Name</th><th>ORCID iD</th><th>Google Scholar</th><th>Affiliation</th><th>Status</th><th></th></tr></thead><tbody>
  ${ps.length?ps.map(p=>`<tr><td><div class="person-cell"><span class="avatar">${esc(initials(p.display_name))}</span><div><strong>${esc(p.display_name)}</strong>${p.uid===UI.userUid?' <span class="pill info">working now</span>':''}<div class="muted">${esc([p.role,p.email].filter(Boolean).join(' · '))}</div></div></div></td>
    <td>${p.orcid?`${idLinks('orcid',p.orcid)}<div style="margin-top:4px">${statusPill(p)}</div>`:'<span class="pill warn">no ORCID iD</span>'}</td>
    <td>${p.google_scholar_url?`<a class="id-link" href="${esc(p.google_scholar_url)}" target="_blank" rel="noopener">profile</a>`:'—'}</td>
    <td>${val(p.affiliation)}${p.ror_id?`<div>${idLinks('ror',p.ror_id)}</div>`:''}</td>
    <td>${p.active?'<span class="pill ok dot">Active</span>':'<span class="pill">Left</span>'}${p.share_in_exports?'':'<div class="muted">not named in exports</div>'}</td>
    <td style="white-space:nowrap">${isAdmin()?`${p.orcid?`<button class="btn small" data-ui="check-orcid" data-id="${p.id}">Check on ORCID</button> `:''}<button class="btn small" data-ui="edit-person" data-id="${p.id}">Edit</button>`:''}</td></tr>`).join('')
  :`<tr><td colspan="6"><div class="empty"><strong>No people yet</strong>Add yourself and your colleagues with their ORCID iDs, or fill the People tab of the lab inventory workbook.</div></td></tr>`}
  </tbody></table></div></div>${accountsPanelHTML()}`;
  return layout(content,'People',isAdmin()?`<button class="btn primary" data-ui="add-person">Add person</button>`:'');
}

// ---------------- sequences
function calculatedPanelHTML(c){
  const k=c.calculated; if(!k) return '';
  const differs=(stored,calc,tol)=>stored!==null&&stored!==undefined&&stored!==''&&calc&&Math.abs(Number(stored)-calc)/calc>tol;
  const warn=[];
  if(differs(c.molecular_weight_kda,k.molecular_weight_kda,0.02)) warn.push(`Recorded MW (${fmt(c.molecular_weight_kda)} kDa) differs from the sequence (${fmt(k.molecular_weight_kda,2)} kDa).`);
  if(k.extinction_coefficient_reduced&&differs(c.extinction_coefficient,k.extinction_coefficient_reduced,0.03)&&differs(c.extinction_coefficient,k.extinction_coefficient_cystines,0.03)) warn.push(`Recorded ε280 (${Number(c.extinction_coefficient).toLocaleString()}) matches neither calculated value.`);
  if(c.theoretical_pi!==null&&c.theoretical_pi!==undefined&&c.theoretical_pi!==''&&Math.abs(Number(c.theoretical_pi)-k.theoretical_pi)>0.2) warn.push(`Recorded pI (${fmt(c.theoretical_pi)}) differs from the sequence (${k.theoretical_pi}).`);
  const missing=[c.molecular_weight_kda,c.extinction_coefficient,c.theoretical_pi].some(v=>v===null||v===undefined||v==='');
  const cell=(l,v)=>`<div><span>${l}</span><strong>${v}</strong></div>`;
  return `<div class="panel"><div class="panel-header"><h3>Calculated from the sequence</h3>${missing||warn.length?`<button class="btn small" data-ui="use-calculated" data-id="${c.id}">Use these values</button>`:''}</div><div class="panel-body">
    <div class="calc-grid">
      ${cell('Length',`${k.length} aa`)}${cell('Mass',`${Number(k.molecular_weight_da).toLocaleString(undefined,{maximumFractionDigits:2})} Da`)}${cell('pI',k.theoretical_pi)}
      ${cell('ε280, Cys reduced',`${k.extinction_coefficient_reduced.toLocaleString()} M⁻¹cm⁻¹`)}${cell('ε280, cystines',`${k.extinction_coefficient_cystines.toLocaleString()} M⁻¹cm⁻¹`)}
      ${cell('A280 of 1 mg/mL',k.abs_0_1_percent_reduced??'—')}${cell('GRAVY',k.gravy??'—')}${cell('Charge, pH 7.4',k.charge_ph7_4)}
    </div>
    ${[...warn,...(k.notes||[])].map(n=>`<p class="muted-note" style="margin:10px 0 0">${esc(n)}</p>`).join('')}
    <p class="muted-note" style="margin:10px 0 0">ProtParam conventions: average masses, Bjellqvist pK values, ε280 from Pace et al. (1995). For the sequence as entered, without PTMs.</p>
  </div></div>`;
}
async function useCalculated(id){
  const c=state.data.constructs.find(x=>x.id===id); const k=c?.calculated; if(!k) return;
  const f=metaOf('constructs',id).fields;
  const oxidised=k.cysteines>=2&&['secreted','membrane-bound','periplasmic'].includes(f.localisation);
  const eps=oxidised?k.extinction_coefficient_cystines:k.extinction_coefficient_reduced;
  await api(`/api/constructs/${id}`,{method:'PUT',body:JSON.stringify({molecular_weight_kda:k.molecular_weight_kda,extinction_coefficient:eps,theoretical_pi:k.theoretical_pi})});
  await refresh();
  toast(`Saved MW ${k.molecular_weight_kda} kDa, pI ${k.theoretical_pi} and ε280 ${eps.toLocaleString()} (${oxidised?'cystines formed: secreted/membrane/periplasmic target':'Cys reduced'}).`);
}
function attemptLine(a){
  const cond=[SYSTEM_LABEL[a.system]&&a.system!=='bacterial'?SYSTEM_LABEL[a.system]:null,a.host,a.temperature,a.induction,a.medium?String(a.medium).split(';')[0]:null,a.expression_time,a.scale?pretty(a.scale):null].filter(Boolean).map(esc).join(' · ');
  const result=[a.soluble_expression?`soluble: ${esc(a.soluble_expression)}`:null,a.purified==='yes'?`purified${a.steps?.length?` (${esc(a.steps.join(' → '))})`:''}`:null,a.yield_mg_per_l!=null?`<strong>${fmt(a.yield_mg_per_l)} mg/L</strong>`:null].filter(Boolean).join(' · ');
  return `${outcomePill(a.outcome)} <span>${cond||'<span class="muted">conditions not recorded</span>'}</span>${result?` <span class="muted">→</span> ${result}`:''}`;
}
function historySummary(h,expandKey){
  if(!h||!h.records) return '<span class="muted">no expression recorded</span>';
  const best=h.best_attempt?`<div class="best-attempt"><span class="muted">Best:</span> ${attemptLine(h.best_attempt)}</div>`:'';
  const all=expandKey&&h.attempts?.length>1?(UI.attemptsOpen?.[expandKey]
      ?`<ul class="attempt-list">${h.attempts.map(a=>`<li>${attemptLine(a)}</li>`).join('')}</ul>`
      :`<button class="link-btn attempts-toggle" data-ui="attempts-open" data-key="${esc(expandKey)}">Show all ${h.attempts.length} attempts</button>`):'';
  return summaryCore(h)+best+all;
}
function summaryCore(h){
  const outs=Object.entries(h.outcomes||{}).map(([o,n])=>`${outcomePill(o)}${n>1?`<span class="muted"> ×${n}</span>`:''}`).join(' ');
  return `<div class="hist">${h.records} attempt${h.records===1?'':'s'}${h.systems?.length?` · ${esc(h.systems.map(x=>SYSTEM_LABEL[x]||x).join(', '))}`:''}${h.best_yield_mg_per_l!=null?` · best <strong>${fmt(h.best_yield_mg_per_l)} mg/L</strong>`:''}</div><div class="hist-pills">${outs}</div>`;
}
function similarPanelHTML(c){
  if(!c.sequence) return '';
  const key=`${c.id}|${UI.dataVersion}`; const cached=UI.similar[c.id];
  if(!cached||cached.key!==key){ if(!UI.similarLoading[c.id]) loadSimilar(c,key); }
  const r=cached?.r;
  const body=!cached?'<p class="muted-note">Searching this database…</p>':cached.error?`<p class="report-error">${esc(cached.error)}</p>`
    :!r.hits.length?'<p class="muted-note">No other construct in this database shares a significant stretch of sequence.</p>'
    :`<div class="mini-list">${r.hits.slice(0,5).map(h=>`<div class="mini-item row-link" data-ui="open-construct" data-id="${h.id}"><div><span class="code">${esc(h.code)}</span> <span class="muted">${esc(h.target||'')}</span>${historySummary(h.history)}</div><div class="num" style="text-align:right;white-space:nowrap"><strong>${h.identity_percent}% identical</strong><div class="muted" style="font-size:11px">over ${Math.round(h.query_coverage_percent)}% of ${esc(c.internal_id)}</div></div></div>`).join('')}</div>`;
  return `<div class="panel"><div class="panel-header"><h3>Similar constructs</h3><button class="btn small" data-ui="seq-from-construct" data-id="${c.id}">Sequence search</button></div><div class="panel-body">${body}</div></div>`;
}
async function loadSimilar(c,key){
  UI.similarLoading[c.id]=true;
  try{ UI.similar[c.id]={key,r:await api('/api/sequence-search',{method:'POST',body:JSON.stringify({construct_id:c.id,limit:5})})}; }
  catch(e){ UI.similar[c.id]={key,error:e.message}; }
  finally{ UI.similarLoading[c.id]=false; }
  if(state.page==='constructs'&&state.selectedConstruct===c.id&&!state.modal) render();
}
async function runSequenceSearch(){
  const q=(document.getElementById('seqQuery')?.value??UI.seqQuery).trim(); UI.seqQuery=q;
  if(!q){ toast('Paste a protein sequence first.',true); return; }
  try{ UI.seqResult=await api('/api/sequence-search',{method:'POST',body:JSON.stringify({sequence:q,limit:25})}); }
  catch(e){ UI.seqResult={error:e.message}; }
  render();
}
function seqSearchHTML(){
  const r=UI.seqResult; const n=state.data.constructs.filter(c=>c.sequence).length;
  const results=!r?'':r.error?`<div class="notice" style="margin-top:16px">${esc(r.error)}</div>`:`
    <div class="section-head"><div><h3>${r.hits.length?`${r.hits.length} similar construct${r.hits.length===1?'':'s'}`:'No similar constructs'}</h3><p>Query ${r.query_length} aa${r.translated?' (translated from DNA, frame 1)':''} · ${r.searched} construct sequence${r.searched===1?'':'s'} searched · identity = identical positions ÷ aligned columns · matches with E-value above 0.001 are not shown.</p></div></div>
    ${r.hits.length?`<div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Construct</th><th class="num">Identity</th><th class="num">Query covered</th><th class="num">Construct covered</th><th class="num">E-value</th><th>What happened to it</th></tr></thead><tbody>
    ${r.hits.map(h=>`<tr class="row-link" data-ui="open-construct" data-id="${h.id}"><td><span class="code">${esc(h.code)}</span><div class="muted">${esc(h.target||'')}</div>${h.alignment?`<button class="btn small aln-btn" data-ui="aln-toggle" data-id="${h.id}">${UI.alnOpen[h.id]?'Hide alignment':'Alignment'}</button>`:''}</td>
      <td class="num"><strong>${h.identity_percent}%</strong><div class="muted">${h.aligned_length} columns</div></td>
      <td class="num">${h.query_coverage_percent}%<div class="muted">${h.query_range.join('–')}</div></td>
      <td class="num">${h.target_coverage_percent}%<div class="muted">${h.target_range.join('–')} of ${h.target_length}</div></td>
      <td class="num" style="white-space:nowrap">${h.evalue?Number(h.evalue).toExponential(1):'0'}<div class="muted">${h.bits} bits</div></td>
      <td>${historySummary(h.history,`seq:${h.id}`)}</td></tr>${UI.alnOpen[h.id]&&h.alignment?`<tr class="aln-row"><td colspan="6">${alignmentHTML(h)}</td></tr>`:''}`).join('')}</tbody></table></div></div>`:''}`;
  const content=`<div class="panel"><div class="panel-body seq-form">
      <label for="seqQuery"><strong>Protein sequence</strong> <span class="muted">one-letter code or FASTA; DNA is translated in frame 1</span></label>
      <textarea id="seqQuery" rows="6" spellcheck="false" placeholder=">my construct&#10;MGSSHHHHHHSSGENLYFQGS…">${esc(UI.seqQuery||'')}</textarea>
      <div class="seq-actions"><button class="btn primary" data-ui="seq-run">Search ${n} construct sequence${n===1?'':'s'}</button><span class="muted-note">Finds earlier constructs of the same or related proteins and shows what happened to them: expression systems, outcomes, best yield. Smith–Waterman alignment with BLOSUM62; nothing leaves this computer.</span></div>
    </div></div>${results}`;
  return layout(content,'Sequence search');
}


// ---------------- backups and automatic snapshots (v0.4.1)
function daysSince(iso){ if(!iso) return null; const t=Date.parse(iso); return isNaN(t)?null:Math.floor((Date.now()-t)/86400000); }
function lastBackupLine(){
  const d=daysSince(state.data.settings?.last_full_backup_at);
  return `<p class="muted-note" style="margin:0">${d===null?'No full backup downloaded from this database yet.':`Last downloaded ${d===0?'today':d===1?'yesterday':`${d} days ago`} (${fmtDate(state.data.settings.last_full_backup_at)}).`}</p>`;
}
function backupReminderHTML(){
  const d=daysSince(state.data.settings?.last_full_backup_at);
  if(!state.data.constructs.length||(d!==null&&d<14)) return '';
  return `<div class="notice backup-reminder"><div><strong>${d===null?'No full backup yet.':`Last full backup ${d} days ago.`}</strong> PurifyLog keeps daily safety copies on this computer, but they don't survive a broken disk or a lost laptop. Download a full backup and keep it elsewhere (network drive, institutional storage).</div><button class="btn primary small" data-ui="backup-now">${ICON.down}Download full backup</button></div>`;
}
function snapshotsHTML(){
  const snaps=state.data.snapshots||[];
  const size=b=>b>=1048576?`${(b/1048576).toFixed(1)} MB`:`${Math.max(1,Math.round(b/1024))} kB`;
  return `<div class="section-head"><div><h3>Automatic safety copies</h3><p>PurifyLog copies the database into <code>snapshots</code> inside the data folder once a day while it is used (the last 10 are kept) and before any upgrade (kept). They protect against mistakes and failed upgrades, not against losing this computer.</p></div></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th>Copy</th><th>Type</th><th>Made</th><th class="num">Size</th></tr></thead><tbody>
    ${snaps.length?snaps.map(x=>`<tr><td><span class="code">${esc(x.name)}</span></td><td>${x.kind==='before upgrade'?'<span class="pill info">before upgrade</span>':`<span class="pill">${esc(x.kind)}</span>`}</td><td>${esc(String(x.created_at).replace('T',' ').replace('Z',' UTC'))}</td><td class="num">${size(x.bytes)}</td></tr>`).join('')
      :'<tr><td colspan="4"><div class="empty">No safety copies yet. The first one is made the next time PurifyLog starts with records in it.</div></td></tr>'}
    </tbody></table></div></div>
    <p class="muted-note" style="margin-top:8px">To go back to a copy: close PurifyLog, then run <code>python restore_backup.py data/snapshots/NAME.sqlite --destination data_restored</code> and start PurifyLog with that folder (see docs/DATA_AND_BACKUPS.md).</p>`;
}


// ---------------- deletes say what else goes (v0.4.1)
async function del(endpoint,id,label){
  let extra='';
  try{
    const r=await api(`/api/delete-impact?entity=${encodeURIComponent(endpoint)}&id=${id}`);
    if(r.also_deleted.length) extra=`\n\nThis also deletes:\n${r.also_deleted.map(x=>`  • ${x.count} ${x.label}`).join('\n')}`;
    if(r.reports_kept) extra+=`\n\n${r.reports_kept} frozen experiment report${r.reports_kept===1?' is':'s are'} kept: reports are never deleted, and stay in exports and backups.`;
  }catch(e){ toast(e.message,true); return; }
  const snaps=(state.data.snapshots||[]); const safety=snaps.length?`\n\nThe latest safety copy is from ${String(snaps[0].created_at).slice(0,10)}; changes since then cannot be recovered.`:'\n\nThere is no safety copy or recent backup to recover it from.';
  const d=state.data; const find=(list,key)=>(list||[]).find(x=>x.id===id)?.[key];
  const code={constructs:find(d.constructs,'internal_id'),expressions:find(d.expressions,'expression_id'),purifications:find(d.purifications,'purification_id'),
              pools:find(d.pools,'pool_id'),plates:find(d.plates,'plate_id'),libraries:find(d.libraries,'value')}[endpoint]
           ||(endpoint==='operations'?(o=>o?`step ${o.operation_no} of ${o.purification_code}`:'')(d.operations.find(x=>x.id===id)):'');
  if(!confirm(`Delete ${label}${code?` ${code}`:''}?${extra}${safety}`)) return;
  try{ await api(`/api/${endpoint}/${id}`,{method:'DELETE'}); await refresh(); toast('Deleted.'); }
  catch(e){ toast(e.message,true); }
}


// ---------------- change history of one record (v0.4.1)
function historyPanelHTML(entity,id){
  const key=`${entity}:${id}`; const cached=UI.history[key];
  if(!cached||cached.version!==UI.dataVersion){ if(!UI.historyLoading[key]) loadHistory(entity,id); }
  const events=cached?.events;
  const who=e=>e.actor_name?`${esc(e.actor_name)}${e.actor_orcid?` <span class="muted mono-small">${esc(e.actor_orcid)}</span>`:''}`:'<span class="muted">unattributed</span>';
  const val=v=>v===null||v===undefined?'<span class="muted">empty</span>':`<span class="hist-val">${esc(v)}</span>`;
  const item=e=>`<li><div class="hist-head"><strong>${e.action==='insert'?(e.part==='record'?'Created':'EXPERT details added'):e.part==='record'?'Edited':'EXPERT details edited'}</strong> · ${who(e)} <span class="muted">${esc(String(e.event_at).slice(0,16).replace('T',' '))} UTC</span></div>
      ${e.changes.length?`<ul class="hist-changes">${e.changes.slice(0,12).map(c=>`<li><span class="hist-field">${esc(c.label||c.field)}</span> ${e.action==='insert'?val(c.after):`${val(c.before)} → ${val(c.after)}`}</li>`).join('')}${e.changes.length>12?`<li class="muted">+ ${e.changes.length-12} more fields</li>`:''}</ul>`:''}</li>`;
  const body=!cached?'<p class="muted-note">Loading…</p>':cached.error?`<p class="report-error">${esc(cached.error)}</p>`:!events.length?'<p class="muted-note">No changes recorded (records created before the change history existed have none).</p>'
    :`<ol class="hist-list">${(UI.historyAll[key]?events:events.slice(0,6)).map(item).join('')}</ol>${events.length>6&&!UI.historyAll[key]?`<button class="btn small" data-ui="history-all" data-key="${esc(key)}">Show all ${events.length} changes</button>`:''}`;
  return `<div class="panel"><div class="panel-header"><h3>Change history</h3><span class="muted" style="font-size:12px">${events?`${events.length} change${events.length===1?'':'s'}`:''}</span></div><div class="panel-body">${body}</div></div>`;
}
async function loadHistory(entity,id){
  const key=`${entity}:${id}`; UI.historyLoading[key]=true; const version=UI.dataVersion;
  try{ UI.history[key]={version,events:await api(`/api/history?entity=${entity}&id=${id}`)}; }
  catch(e){ UI.history[key]={version,error:e.message}; }
  finally{ UI.historyLoading[key]=false; }
  renderWhenFree();
}


// ---------------- pairwise alignment view (v0.4.1)
function alignmentHTML(h){
  const a=h.alignment, width=60; let qi=h.query_range[0], ti=h.target_range[0]; const lines=[];
  const label=String(h.code||'Construct'); const pad=Math.max(5,label.length);
  for(let k=0;k<a.query.length;k+=width){
    const q=a.query.slice(k,k+width), m=a.match.slice(k,k+width), t=a.target.slice(k,k+width);
    const qn=q.replace(/-/g,'').length, tn=t.replace(/-/g,'').length;
    const qs=String(qi).padStart(5), ts=String(ti).padStart(5);
    lines.push(`${'Query'.padEnd(pad)} ${qs} ${q} ${qi+qn-1}`);
    lines.push(`${''.padEnd(pad)} ${''.padStart(5)} ${m}`);
    lines.push(`${label.padEnd(pad)} ${ts} ${t} ${ti+tn-1}`);
    lines.push('');
    qi+=qn; ti+=tn;
  }
  return `<div class="aln-box"><div class="muted-note" style="margin:0 0 6px">${h.identity_percent}% identical over ${h.aligned_length} columns · | identical, + similar (BLOSUM62 > 0), - gap</div><pre>${esc(lines.join('\n'))}</pre></div>`;
}


// ---------------- data checks (v0.4.1)
function openIssue(entity,id){
  if(entity==='constructs') return goTo({page:'constructs',selectedConstruct:id});
  if(entity==='expressions') return goTo({page:'expressions',selectedExpression:id});
  if(entity==='purifications') return goTo({page:'purifications',selectedPurification:id});
  if(entity==='pools'){ const p=state.data.pools.find(x=>x.id===id); return goTo({page:'purifications',selectedPurification:p?.purification_id}); }
  if(entity==='operations'){ const o=state.data.operations.find(x=>x.id===id); return goTo({page:'purifications',selectedPurification:o?.purification_id}); }
  if(entity==='physical_samples'){ const s=(state.data.physical_samples||[]).find(x=>x.id===id); return goTo({page:'inventory',invQuery:s?.sample_code||''}); }
}
function qualityHTML(){
  const issues=state.report?.quality||[]; const order={problem:0,check:1};
  const sorted=[...issues].sort((a,b)=>order[a.level]-order[b.level]||String(a.code).localeCompare(String(b.code)));
  const kinds={constructs:'Construct',expressions:'Expression',purifications:'Purification',pools:'Pool',operations:'Operation',physical_samples:'Tube'};
  const content=`<div class="section-head" style="margin-top:0"><div><h3>${issues.length?`${issues.filter(i=>i.level==='problem').length} problems · ${issues.filter(i=>i.level==='check').length} to check`:'No data problems found'}</h3>
      <p><strong>Problems</strong> are values that contradict each other or cannot be right. <strong>Checks</strong> are unusual values, often a unit mix-up, that may still be correct. Missing EXPERT fields are listed separately under EXPERT reporting.</p></div></div>
    <div class="panel"><div class="table-wrap"><table class="data-table"><thead><tr><th></th><th>Record</th><th>What to look at</th><th></th></tr></thead><tbody>
    ${sorted.length?sorted.map(i=>`<tr><td>${i.level==='problem'?'<span class="pill bad">problem</span>':'<span class="pill warn">check</span>'}</td><td><span class="code">${esc(i.code)}</span><div class="muted">${esc(kinds[i.entity]||i.entity)}</div></td><td>${esc(i.message)}</td><td><button class="btn small" data-ui="open-issue" data-entity="${esc(i.entity)}" data-id="${i.record_id}">Open</button></td></tr>`).join('')
      :'<tr><td colspan="4"><div class="empty"><strong>All clear</strong>Nothing contradictory or implausible in the recorded values.</div></td></tr>'}
    </tbody></table></div></div>`;
  return layout(content,'Data checks');
}

// ------------------------------------------------------------------ events
function bindUI(){
  const gs=document.getElementById('globalSearch');
  if(gs){
    gs.oninput=()=>{ UI.search=gs.value; UI.searchIdx=0; render(); };
    gs.onkeydown=e=>{ const m=searchMatches();
      if(e.key==='ArrowDown'){ e.preventDefault(); UI.searchIdx=Math.min(m.length-1,UI.searchIdx+1); render(); }
      else if(e.key==='ArrowUp'){ e.preventDefault(); UI.searchIdx=Math.max(0,UI.searchIdx-1); render(); }
      else if(e.key==='Enter'&&m[UI.searchIdx]){ goTo(m[UI.searchIdx].resolve?{resolve:m[UI.searchIdx].resolve}:m[UI.searchIdx].go); }
      else if(e.key==='Escape'){ UI.search=''; render(); } };
  }
  document.querySelectorAll('[data-ui="lab-search"]').forEach(el=>el.oninput=()=>{ UI.labQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="expr-search"]').forEach(el=>el.oninput=()=>{ UI.exprQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="inv-search"]').forEach(el=>el.oninput=()=>{ UI.invQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="inv-type"]').forEach(el=>el.onchange=()=>{ UI.invType=el.value; render(); });
  document.querySelectorAll('[data-ui="pur-search"]').forEach(el=>el.oninput=()=>{ UI.purQuery=el.value; render(); });
  document.querySelectorAll('[data-ui="help-search"]').forEach(el=>el.oninput=()=>{ UI.helpQuery=el.value; render(); });
  hook('bindUI');
}
document.addEventListener('click', async e=>{
  const t=e.target.closest('[data-ui]'); if(!t) return;
  const a=t.dataset.ui; const id=Number(t.dataset.id||0);
  if(a==='backdrop'){ if(e.target===t) closeModal(); return; }
  if(['x-showall','x-buffer','x-usedef','inv-type','inv-search','lab-search','expr-search','pur-search','help-search',...EXT.passive].includes(a)) return; // handled elsewhere
  if(e.target.closest('a[href]')) return; // identifier links (UniProt, ORCID…) open normally
  e.preventDefault();
  try{
    if(a==='search-go'){ const m=searchMatches()[Number(t.dataset.i)]; if(m) goTo(m.resolve?{resolve:m.resolve}:m.go); }
    else if(a==='open-expression'){ goTo({page:'expressions',selectedExpression:id}); }
    else if(a==='open-construct'){ goTo({page:'constructs',selectedConstruct:id}); }
    else if(a==='back-expressions'){ state.selectedExpression=null; render(); }
    else if(a==='expert'){ openExpert(t.dataset.entity,id); }
    else if(a==='xfill'){ fillMissing(t); }
    else if(a==='edit-expression'){ openExpressionEdit(id); }
    else if(a==='edit-plate'){ const p=state.data.plates.find(x=>x.id===id); state.modal={type:'plate',title:`Edit ${p.plate_id}`,prefill:{...p},record:p}; renderModal(); }
    else if(a==='edit-purification'){ const p=state.data.purifications.find(x=>x.id===id); state.modal={type:'purification',title:`Edit ${p.purification_id}`,prefill:{...p},record:p}; renderModal(); }
    else if(a==='edit-pool'){ const p=state.data.pools.find(x=>x.id===id); state.modal={type:'pool-edit',title:`Edit ${p.pool_id}`,record:p}; renderModal(); }
    else if(a==='lab-tab'){ UI.labTab=t.dataset.tab; UI.labQuery=''; render(); }
    else if(a==='inv-export'){ await download('/api/lab-inventory','PurifyLog_lab_inventory.xlsx'); toast('Inventory workbook downloaded. Edit it in Excel, then use Import from Excel.'); }
    else if(a==='expert-export'){ await download('/api/expert-export','PurifyLog_EXPERT_deposition.xlsx'); toast('EXPERT workbook downloaded.'); }
    else if(a==='inv-import'){ const f=await pickFile('.xlsx,.ods'); if(!f) return; if(f.size>25*1024*1024) throw new Error('Workbook exceeds 25 MiB.');
      const base64=await fileToBase64(f); UI.inv=await api('/api/lab-inventory/preview',{method:'POST',body:JSON.stringify({base64})}); UI.invFile={name:f.name,base64}; render(); document.getElementById('invPreview')?.scrollIntoView({behavior:'smooth',block:'start'}); }
    else if(a==='inv-cancel'){ UI.inv=null; UI.invFile=null; render(); }
    else if(a==='user-menu'){ openChooseUser(); }
    else if(a==='account-menu'){ state.modal={type:'account',title:'Your account',narrow:true}; renderModal(); }
    else if(a==='sign-out'){ await signOut(); }
    else if(a==='account-new'){ state.modal={type:'account-new',title:'Create account',narrow:true}; renderModal(); }
    else if(a==='account-edit'){ const acc=(UI.accounts||[]).find(x=>x.id===id); state.modal={type:'account-edit',title:`Account · ${acc.display_name}`,narrow:true,record:acc}; renderModal(); }
    else if(a==='page-more'){ UI.pageLimit[t.dataset.key]=(UI.pageLimit[t.dataset.key]||PAGE_SIZE)+PAGE_SIZE; render(); }
    else if(a==='page-all'){ UI.pageLimit[t.dataset.key]=Infinity; render(); }
    else if(a==='history-all'){ UI.historyAll[t.dataset.key]=true; render(); }
    else if(a==='attempts-open'){ UI.attemptsOpen[t.dataset.key]=true; render(); }
    else if(a==='aln-toggle'){ UI.alnOpen[id]=!UI.alnOpen[id]; render(); }
    else if(a==='open-issue'){ openIssue(t.dataset.entity,id); }
    else if(a==='backup-now'){ t.disabled=true; try{ await downloadFullBackup(); await refresh(); toast('Complete data backup downloaded. Keep it somewhere other than this computer.'); } finally{ t.disabled=false; } }
    else if(a==='choose-user'){ UI.userUid=t.dataset.uid; storeUser(UI.userUid); state.modal=null; renderModal(); render(); toast(`Changes are now attributed to ${currentUser()?.display_name||'you'}.`); }
    else if(a==='add-person'){ state.modal={type:'person',title:'Add person',narrow:true}; renderModal(); }
    else if(a==='edit-person'){ const p=people().find(x=>x.id===id); state.modal={type:'person',title:`Edit ${p.display_name}`,record:p,narrow:true}; renderModal(); }
    else if(a==='orcid-lookup'){ await orcidLookupInModal(t); }
    else if(a==='check-orcid'){ t.disabled=true; try{ const r=await api(`/api/people/${id}/orcid-check`,{method:'POST',body:'{}'}); await refresh(); toast(`Found on ORCID: ${r.name||'public record without a public name'}${r.affiliation?` (${r.affiliation})`:''}.`); } finally{ t.disabled=false; } }
    else if(a==='edit-settings'){ state.modal={type:'settings',title:'Lab profile',narrow:true}; renderModal(); }
    else if(a==='copy'){ await copyText(t.dataset.copy); toast('Persistent ID copied.'); }
    else if(a==='seq-run'){ await runSequenceSearch(); }
    else if(a==='seq-from-construct'){ const c=state.data.constructs.find(x=>x.id===id); UI.seqQuery=`>${c.internal_id} ${c.target_name}\n${c.sequence}`; state.page='seqsearch'; state.selectedConstruct=null; render(); await runSequenceSearch(); }
    else if(a==='use-calculated'){ await useCalculated(id); }
    else if(a==='ml-export'){ const mode=document.querySelector('[data-ui-select="ml-mode"]')?.value||UI.mlMode; UI.mlMode=mode; t.disabled=true; try{ await download(`/api/ml-export?anonymise=${encodeURIComponent(mode)}`,`PurifyLog_ML_export_${mode}.zip`); toast('ML dataset downloaded.'); } finally{ t.disabled=false; } }
    else if(EXT.actions[a]){ await EXT.actions[a](t,id,e); }
    else if(a==='inv-apply'){ t.disabled=true; const r=await api('/api/lab-inventory/apply',{method:'POST',body:JSON.stringify({base64:UI.invFile.base64,preview_sha256:UI.inv.file_sha256})}); UI.inv=null; UI.invFile=null; await refresh(); toast(`${r.applied} inventory change${r.applied===1?'':'s'} saved.`); }
  }catch(err){ toast(err.message,true); }
});
// Close the modal only after a dirty check; runs before the original button handlers.
document.addEventListener('click', e=>{
  const c=e.target.closest('#modal-root [data-action="close-modal"]'); if(!c) return;
  e.stopPropagation(); e.preventDefault(); closeModal();
}, true);
document.addEventListener('keydown', e=>{
  if(state.modal){
    if(e.key==='Escape' && !document.querySelector('dialog[open]')){ e.preventDefault(); closeModal(); }
    else if(e.key==='Tab'){ // keep keyboard focus inside the open form
      const box=document.querySelector('#modal-root .modal'); if(!box) return;
      const f=[...box.querySelectorAll('a[href],button:not([disabled]),input:not([type=hidden]):not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex="0"]')].filter(x=>x.offsetWidth||x.offsetHeight||x.getClientRects().length);
      if(!f.length) return; const first=f[0], last=f[f.length-1];
      if(!box.contains(document.activeElement)){ e.preventDefault(); first.focus(); }
      else if(e.shiftKey&&document.activeElement===first){ e.preventDefault(); last.focus(); }
      else if(!e.shiftKey&&document.activeElement===last){ e.preventDefault(); first.focus(); }
    }
    else if(e.key==='Enter' && (e.ctrlKey||e.metaKey)){ e.preventDefault(); saveModal(); }
    return;
  }
  if(e.key==='/' && !['INPUT','TEXTAREA','SELECT'].includes(document.activeElement?.tagName)){ e.preventDefault(); document.getElementById('globalSearch')?.focus(); }
});
window.addEventListener('beforeunload', e=>{ if(modalDirty()){ e.preventDefault(); e.returnValue=''; } });

(async function init(){
  UI.userUid=storedUser();
  try{
    UI.session=await api('/api/session');
    const q=new URLSearchParams(location.search); const err=q.get('signin_error');
    if(err||q.has('signin')) history.replaceState(null,'',location.pathname);
    if(serverMode()&&!me()){ await loadHelp(); renderSignIn(err||''); return; }
    await startApp();
  }
  catch(e){ app.innerHTML=`<div style="padding:40px;font-family:system-ui"><h2>PurifyLog could not start</h2><pre>${esc(e.message)}</pre></div>`; }
})();
