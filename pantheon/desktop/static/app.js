'use strict';
const $ = selector => document.querySelector(selector);
const native = window.pantheonDesktop;
const state = {info:null, sessions:[], runs:[], artifacts:[], coreTasks:[], setup:null, selected:'', detail:null,
  view:'work', tab:'conversation', eventCache:new Map(), cursors:new Map(), output:new Map(), attachments:new Map(),
  activeReview:null, file:null, fileDirectory:'', patchQueue:Promise.resolve(), draftTimer:null, editorTimer:null,
  epoch:0, selectionGeneration:0, edits:new Map(), dirty:new Set(), mutation:0, polling:false, cap:'skills', approvals:new Map(), seenFinal:new Set(), messageLimit:80, saving:false, sending:false, preparing:false, contextOpen:false, contextBeforeFocus:false, projectOpening:false, projectTarget:'', connectionDirty:false, connectionOperation:null, keyEditing:false, connectionBaseline:null, connectionSavedHealth:null};
const activeStatuses = new Set(['queued','running','stopping']);
state.serviceLost=false;state.connectionPanelRequest=0;
const roleNames = ['hermes','hephaestus','athena','apollo','themis'];
const councilRoles={hermes:{name:'Hermes',purpose:'Plan & coordinate'},hephaestus:{name:'Hephaestus',purpose:'Build & refine'},athena:{name:'Athena',purpose:'Research & reason'},apollo:{name:'Apollo',purpose:'Create & imagine'},iris:{name:'Iris',purpose:'Design & illustrate'},mnemosyne:{name:'Mnemosyne',purpose:'Recall local notes'},themis:{name:'Themis',purpose:'Review & verify'},chronos:{name:'Chronos',purpose:'Schedule & deliver'}};
const councilModes=[['auto','Auto route','Hermes selects the right specialist for your task.','route'],['multi','Multi-role council','Hermes plans a collaboration across several roles.','council'],['role:hephaestus','Hephaestus','Work directly with your coding and engineering specialist.','build'],['role:athena','Athena','Work directly with your research and reasoning specialist.','search'],['role:apollo','Apollo','Work directly with your creative specialist.','capabilities'],['role:iris','Iris','Generate one image per brief. Review the image model in Capabilities → Media.','capabilities'],['role:mnemosyne','Mnemosyne','Search notes, /decisions or /pending locally. Thinking adjusts recall depth.','search'],['role:themis','Themis','Request evidence on separate lines, e.g. git diff or read README.md. Checks go to the review model.','capabilities'],['role:chronos','Chronos','Create a schedule with your local scheduling specialist.','clock']];
const currentSession = () => state.sessions.find(item => item.id === state.selected);
const latestRun = id => state.runs.filter(run => run.session_id === (id || state.selected)).sort((a,b)=>b.created-a.created)[0];
const activeRun = id => state.offline?undefined:state.runs.find(run => run.session_id === (id || state.selected) && activeStatuses.has(run.status));
function element(tag, className, text) {const value=document.createElement(tag);if(className)value.className=className;if(text!==undefined)value.textContent=text;return value;}
function empty(target, text) {target.replaceChildren(element('p','empty-state',text));}
function toast(text) {$('#toast').textContent=text;$('#toast').hidden=false;clearTimeout(toast.timer);toast.timer=setTimeout(()=>{$('#toast').hidden=true;},4200);}
function notice(text='') {$('#global-notice').textContent=text;$('#global-notice').hidden=!text;}
function errorText(error) {return String(error?.message || error || 'Operation failed');}
function showDialog(id) {const dialog=$(id);if(!dialog.open)dialog.showModal();}
function closeDialog(id) {$(id).close();}
function info(title, content) {$('#info-title').textContent=title;$('#info-content').replaceChildren(typeof content==='string'?element('p','',content):content);showDialog('#info-dialog');}
async function api(path, body, method) {if(!native)throw new Error('Open this interface in the Pantheon desktop app.');return native.api(path,{method:method || (body===undefined?'GET':'POST'),...(body===undefined?{}:{body})});}
function action(button, callback) {button.onclick=async event=>{if(button.getAttribute('aria-busy')==='true')return;try{const pending=callback(event);if(pending?.then){button.setAttribute('aria-busy','true');await pending;}}catch(error){toast(errorText(error));}finally{button.removeAttribute('aria-busy');}};}
function showInspector(show) {state.contextOpen=show;$('.app').classList.toggle('no-inspector',!show);$('.app').classList.toggle('show-inspector',show);$('#inspector-toggle').setAttribute('aria-pressed',String(show));setIconButton($('#inspector-toggle'),'context',show?'Hide context':'Show context');}
function showTerminal(show) {$('#terminal-drawer').hidden=!show;$('#terminal-toggle').setAttribute('aria-expanded',String(show));setIconButton($('#terminal-toggle'),'terminal',show?'Close terminal':'Open terminal');}
function applyPreferences(preferences) {
  const wasFocus=$('.app').dataset.layout==='focus';
  $('.app').dataset.theme=preferences.resolvedTheme||(preferences.theme==='system'?'light':preferences.theme);$('.app').dataset.layout=preferences.layout || 'professional';
  $('.app').style.setProperty('--reader-size',preferences.fontSize+'px');$('.app').style.setProperty('--context-width',preferences.panelWidth+'px');
  setIconButton($('#theme-toggle'),$('.app').dataset.theme==='dark'?'sun':'moon',$('.app').dataset.theme==='dark'?'Switch to light theme':'Switch to dark theme');
  const focus=preferences.layout==='focus';
  setIconButton($('#layout-toggle'),focus?'focus':'layout',focus?'Exit Focus layout':'Switch to Focus layout');
  $('#layout-toggle').setAttribute('aria-pressed',String(focus));$('#layout-status').hidden=!focus;
  if(focus&&!wasFocus){state.contextBeforeFocus=state.contextOpen;showInspector(false);}
  else if(wasFocus&&!focus)showInspector(state.contextBeforeFocus);
  else showInspector(state.contextOpen);
  resizeComposer();
}
async function toggleLayout() {
  const button=$('#layout-toggle');if(button.disabled)return;button.disabled=true;
  try{
    const layout=$('.app').dataset.layout==='focus'?'professional':'focus';
    state.info.preferences=await native.preferences({layout});applyPreferences(state.info.preferences);
    hideButtonTooltip();toast(layout==='focus'?'Focus layout on. Sidebar and task context hidden.':'Standard layout restored. Sidebar is available.');
  }finally{button.disabled=false;}
}
function syncToolbar() {
  const connected=!!state.info?.workspace&&!state.serviceLost;
  const status=state.offline?'Offline drafts':state.projectOpening?'Opening project…':state.serviceLost?'Disconnected':connected?(state.info.remote?'Remote connected':'Local connected'):'Not connected';
  $('#connection-state').textContent=status;$('#connection-state').dataset.connected=String(connected);
  $('#connection-state').dataset.tooltip='Connection status · Service and saved API tests';
  setIconButton($('#new-window'),'open',state.info?.workspace?'Open in new window':'New window','⌘ / Ctrl Shift N');
  $('#new-window').dataset.tooltip=state.info?.workspace?'Open in new window · Same project and task; saves your draft first':'New window · Choose a project in the new window';
  renderJourneyReadiness();
}
function closeConnectionPanel() {
  const panel=$('#connection-panel');if(panel.matches(':popover-open'))panel.hidePopover();
}
function renderConnectionPanel(phase,setup=null,error='') {
  const content=$('#connection-panel-content'),connected=!!state.info?.workspace;
  content.replaceChildren();content.setAttribute('aria-busy',String(phase==='checking'));
  const service=element('section','service-health'),heading=element('div','health-heading');
  heading.append(element('strong','',state.info?.remote?'Remote service':'Local service'));
  const badge=element('span','health-badge',phase==='offline'?'Offline cache':phase==='checking'?'Checking…':phase==='connected'?'Connected':connected?'Unavailable':'No project');
  badge.dataset.state=phase==='connected'?'verified':phase==='failed'?'failed':'untested';heading.append(badge);service.append(heading);
  service.append(element('small','',connected?state.info.workspace.workspace_name:'Choose a project to start your workspace.'));
  if(connected)service.append(element('small','',state.info.remote?state.info.remoteOrigin:state.info.workspace.workspace));
  content.append(service);
  const label=element('div','health-section-label');label.append(element('span','','Saved API connections'));content.append(label);
  if(phase==='checking')content.append(element('p','connection-panel-empty','Reading saved connection status…'));
  else if(error)content.append(element('p','connection-panel-empty','Could not refresh saved results. '+error));
  else {
    const providers=setup?.providers.filter(provider=>provider.connection_saved)||[];
    for(const provider of providers){
      const health=provider.api_health||{},status=provider.enabled===false?'disabled':health.state||'untested';
      const row=element('div','connection-health-row'),copy=element('div','connection-health-copy');row.dataset.provider=provider.id;
      copy.append(element('strong','',provider.label||provider.id),element('small','',provider.test_model||'No test model selected'));
      if(health.checked_at)copy.append(element('small','','Last tested · '+new Date(health.checked_at*1000).toLocaleString()));
      const badge=element('span','health-badge',({verified:'API verified',failed:'Test failed',expired:'Test expired',disabled:'Disabled'})[status]||'Not tested');badge.dataset.state=status;
      row.append(providerMark(provider),copy,badge);content.append(row);
    }
    if(!providers.length)content.append(element('p','connection-panel-empty',connected?'No API connections saved yet. Connect one provider to get started.':'Connect a project to see its saved API connections.'));
  }
  $('#connection-configure').hidden=!connected;$('#connection-reconnect').hidden=!connected;$('#connection-choose').hidden=connected;
}
async function openConnectionPanel() {
  const panel=$('#connection-panel');if(panel.matches(':popover-open')){closeConnectionPanel();return;}
  hideButtonTooltip();panel.showPopover();panel.focus({preventScroll:true});
  const epoch=state.epoch,request=++state.connectionPanelRequest;
  if(!state.info?.workspace){renderConnectionPanel('empty');return;}
  renderConnectionPanel('checking');
  try {
    const setup=await api('/api/setup/status');if(epoch!==state.epoch||request!==state.connectionPanelRequest)return;
    state.setup=setup;state.serviceLost=false;syncToolbar();renderRoles();renderOnboarding();renderConnectionPanel(state.offline?'offline':'connected',setup);
  }catch(error){if(epoch!==state.epoch||request!==state.connectionPanelRequest)return;state.serviceLost=true;syncToolbar();renderConnectionPanel('failed',null,errorText(error));}
}
async function reconnectService() {
  await flushDrafts().catch(()=>{});
  state.info=state.info.remote?await native.reconnectRemote():await native.reconnect();state.setup=null;
  await refresh();state.serviceLost=false;notice('');workspaceUI();closeConnectionPanel();closeDialog('#info-dialog');toast('Service reconnected. API tests were not run.');
}
async function openTaskWindow(id=state.selected) {
  await native.newWindow(id);toast(state.info?.workspace?'Opened in a new window. The project and task are shared; layout is independent.':'New window opened. Choose a project there to get started.');
}
function inlineMarkdown(text){
  const fragment=document.createDocumentFragment(),pattern=/(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https:\/\/[^\s)]+\))/g;let last=0;
  for(const match of String(text).matchAll(pattern)){fragment.append(document.createTextNode(text.slice(last,match.index)));const token=match[0];if(token.startsWith('**'))fragment.append(element('strong','',token.slice(2,-2)));else if(token.startsWith('`'))fragment.append(element('code','',token.slice(1,-1)));else{const link=/^\[([^\]]+)\]\((.+)\)$/.exec(token),button=element('button','source-link',link[1]);button.title=link[2];action(button,()=>native.openLink(link[2]));fragment.append(button);}last=match.index+token.length;}fragment.append(document.createTextNode(text.slice(last)));return fragment;
}
function copyControl(text,iconOnly=false) {
  const button=element('button',iconOnly?'message-copy':'code-copy'),label=element('span','','Copy');
  if(iconOnly)setIconButton(button,'copy','Copy response');else{button.setAttribute('aria-label','Copy code');button.append(desktopIcon('copy'),label);}
  action(button,async()=>{await native.copyText(text);button.dataset.copied='true';if(!iconOnly)label.textContent='Copied';toast(iconOnly?'Response copied.':'Code copied.');setTimeout(()=>{if(button.isConnected){button.dataset.copied='false';if(!iconOnly)label.textContent='Copy';}},1800);});return button;
}
function codeBlock(lines,language='') {
  const block=element('div','code-block'),toolbar=element('div','code-toolbar'),text=lines.join('\n'),pre=element('pre'),code=element('code','',text);
  toolbar.append(element('span','',language||'Code'),copyControl(text));pre.append(code);block.append(toolbar,pre);return block;
}
function markdown(text){
  const container=element('div','markdown'),lines=String(text||'').split('\n');let code=null,language='',paragraph=[],list=null;
  const appendText=(tag,text)=>{const node=element(tag);node.append(inlineMarkdown(text));container.append(node);};
  const flush=()=>{if(paragraph.length){appendText('p',paragraph.join('\n'));paragraph=[];}};
  for(let i=0;i<lines.length;i++){
    const line=lines[i];
    if(line.startsWith('```')){flush();list=null;if(code){container.append(codeBlock(code,language));code=null;}else{code=[];language=line.slice(3).trim().match(/^[a-z0-9_+-]{1,24}$/i)?.[0]||'';}continue;}
    if(code){code.push(line);continue;}
    const generated=/^!\[Generated image\]\(\/api\/media\/([a-f0-9]{32})\/file\)$/.exec(line);
    if(generated){
      flush();list=null;
      const image=element('img','generated-media'),save=element('button','','Save image…');
      image.alt='Generated image';
      native.mediaFile(generated[1],false).then(url=>{image.src=url;}).catch(()=>{image.alt='Image preview unavailable';});
      action(save,()=>native.mediaFile(generated[1],true));
      container.append(image,save);
      if(lines[i+1]===''&&lines[i+2]==='[Download image](/api/media/'+generated[1]+'/file?download=true)')i+=2;
      continue;
    }
    if(line.includes('|')&&/^\s*\|?\s*:?-{3,}:?\s*\|/.test(lines[i+1]||'')){flush();list=null;const table=element('table'),head=element('thead'),row=element('tr'),cells=value=>value.trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim());for(const cell of cells(line)){const value=element('th');value.append(inlineMarkdown(cell));row.append(value);}head.append(row);table.append(head);i++;const body=element('tbody');while(i+1<lines.length&&lines[i+1].includes('|')&&lines[i+1].trim()){const row=element('tr');for(const cell of cells(lines[++i])){const value=element('td');value.append(inlineMarkdown(cell));row.append(value);}body.append(row);}table.append(body);const wrapper=element('div','table-scroll');wrapper.append(table);container.append(wrapper);continue;}
    const heading=/^(#{1,3})\s+(.+)$/.exec(line),bullet=/^\s*([-*+]|\d+[.)])\s+(.+)$/.exec(line);
    if(heading){flush();list=null;appendText('h'+heading[1].length,heading[2]);}
    else if(bullet){flush();const tag=/^\d/.test(bullet[1])?'ol':'ul';if(!list||list.localName!==tag){list=element(tag);if(tag==='ol')list.start=parseInt(bullet[1],10);container.append(list);}const item=element('li');item.append(inlineMarkdown(bullet[2]));list.append(item);}
    else if(/^>\s?/.test(line)){flush();list=null;appendText('blockquote',line.replace(/^>\s?/,''));}
    else if(!line.trim()){flush();list=null;}else{list=null;paragraph.push(line);}
  }flush();if(code)container.append(codeBlock(code,language));return container;
}
async function askText(title,label,value='') {
  $('#text-title').textContent=title;$('#text-label').textContent=label;$('#text-input').value=value;showDialog('#text-dialog');$('#text-input').focus();
  return new Promise(resolve=>{const dialog=$('#text-dialog');let result=null;$('#text-form').onsubmit=event=>{event.preventDefault();result=$('#text-input').value;dialog.close();};dialog.addEventListener('close',()=>resolve(result),{once:true});});
}
async function confirmChoice(title,text,button='Continue') {
  const content=element('div');content.append(element('p','',text));const controls=element('div','form-actions');
  const accept=element('button','primary',button),cancel=element('button','','Cancel');controls.append(cancel,accept);content.append(controls);info(title,content);
  return new Promise(resolve=>{let accepted=false;accept.onclick=()=>{accepted=true;closeDialog('#info-dialog');};cancel.onclick=()=>closeDialog('#info-dialog');$('#info-dialog').addEventListener('close',()=>resolve(accepted),{once:true});});
}
async function refreshSetup(){state.setup=await api('/api/setup/status');renderRoles();renderOnboarding();renderJourneyReadiness();}
function projectFeedback(phase,title,path='',detail='') {
  const card=$('#project-feedback');card.hidden=phase==='connected'&&!!state.selected;card.dataset.phase=phase;
  $('#project-feedback-title').textContent=title;
  $('#project-feedback-path').textContent=path;$('#project-feedback-path').hidden=!path;
  $('#project-feedback-detail').textContent=detail;
  $('#project-feedback-mark').textContent=phase==='connected'?'✓':phase==='error'?'!':'';
  $('#project-retry').hidden=phase!=='error';
  $('#project-feedback-close').hidden=['choosing','opening'].includes(phase);
}
function projectFailure(error) {
  const reason=errorText(error);
  const hint=/older Pantheon service|owns this workspace/.test(reason)
    ? 'This folder is already in use by another Pantheon service. Choose a different folder, or close that service yourself before trying again.'
    : /ENOENT|ENOTDIR/.test(reason)
      ? 'This folder is no longer available. Choose an existing project folder and try again.'
      : /EACCES|EPERM|permission/i.test(reason)
        ? 'Pantheon could not access this folder. Check its permissions or choose another folder.'
        : reason;
  projectFeedback('error','Could not open project',state.projectTarget,hint+(state.info?.workspace?' Your current project remains available.':''));
}
function renderOnboarding() {
  const connected=!!state.info?.workspace,ready=connected&&!!state.setup?.setup_ready,verified=!!state.setup?.verified_count;
  $('#welcome-title').textContent=connected?(ready?'Ready for your first task.':'Your project is connected.'):'A clear path from task to outcome.';
  $('#welcome-description').textContent=connected?(ready?'Your project and model settings are saved. Create a task and describe your goal.':'Next, configure a model connection. One provider is enough to get started.'):'Choose a project, connect a provider, and give your council a goal.';
  const step=(id,text,status)=>{const item=$(id);item.textContent=text;item.dataset.state=status;};
  step('#onboarding-project',connected?'Project connected · '+state.info.workspace.workspace_name:'Choose a local project or connect your server.',connected?'complete':'current');
  step('#onboarding-models',ready?'Model defaults configured.':connected?'Configure a provider and choose defaults for new tasks.':'Save a provider connection. One provider is enough to start.',ready?'complete':connected?'current':'upcoming');
  step('#onboarding-test',verified?'API access has been verified.':'Optional: test API access. Provider tests can incur usage.',verified?'complete':'optional');
  step('#onboarding-task','Create a task, review the result, and save your work.',ready?'current':'upcoming');
  $('#welcome-workspace').textContent=connected?'Change project':'Choose project';
  $('#welcome-workspace').classList.toggle('primary',!connected);
  $('#welcome-remote').hidden=connected;
  $('#welcome-connections').disabled=!connected||state.projectOpening;
  $('#welcome-connections').classList.toggle('primary',connected&&!ready);
  $('#welcome-task').hidden=!ready;$('#welcome-task').disabled=state.projectOpening;$('#welcome-task').classList.toggle('primary',ready);
  $('#workspace-card').dataset.connected=String(connected);
  $('#workspace-card-badge').textContent=connected?(state.info.remote?'Remote project · connected':'Local folder · connected'):'No folder selected';
  $('#workspace-folder-name').textContent=connected?state.info.workspace.workspace_name:'Your project';
  $('#workspace-folder-name').title=connected?state.info.workspace.workspace_name:'';
  $('#workspace-folder').setAttribute('aria-label',connected?'Open project files in '+state.info.workspace.workspace_name:'Choose project folder');
  $('#workspace-folder').dataset.tooltip=connected?state.info.workspace.workspace:'Choose project folder';
  $('#workspace-card-name').textContent=connected?state.info.workspace.workspace_name:'A home for your work.';
  $('#workspace-card-path').hidden=!connected;$('#workspace-card-path').textContent=connected?state.info.workspace.workspace:'';
  $('#workspace-card-description').textContent=connected?(ready?'Your project is connected. Create a task whenever you are ready.':'Your project is connected. Configure a model to start your first task.'):'Choose a folder for your tasks, files, and ideas.';
  $('#workspace-card-files').hidden=!connected;$('#workspace-card-files').disabled=state.projectOpening;
  $('#welcome-step-count').textContent=ready?'Ready to start':connected?'Next: model setup':'Start with a folder';
  if($('#project-feedback').dataset.phase==='connected')$('#project-feedback-detail').textContent=ready?'Ready to create a task.':'Next: configure a model connection to start your first task.';
}
function workspaceUI() {
  const connected=!!state.info?.workspace;document.body.dataset.platform=state.info?.platform||'';
  $('#host-label').textContent=connected?(state.info.remote?'Remote · ':'Local · ')+state.info.workspace.workspace_name:'Choose a workspace';
  $('#project-label').textContent=connected?state.info.workspace.workspace_name:'Choose project…';
  $('#project-glyph').replaceChildren(desktopIcon('folder'));
  $('#project-name').setAttribute('aria-label',connected?'Open project files in '+state.info.workspace.workspace_name:'Choose a project');
  $('#project-name').title=connected?state.info.workspace.workspace:'';
  $('#project-name').dataset.tooltip=connected?state.info.workspace.workspace:'Choose a project';
  $('#project-label').title=connected?state.info.workspace.workspace_name:'';
  $('#project-kind').textContent=connected?(state.info.remote?'Remote project':'Local project'):'Local workspace';
  $('#project-path').hidden=!connected;$('#project-path').textContent=connected?state.info.workspace.workspace:'';
  $('#project-path').title=connected?state.info.workspace.workspace:'';
  $('#context-project').textContent=connected?state.info.workspace.workspace_name:'No project selected';
  $('#context-host').textContent=connected?state.info.workspace.workspace:'Choose a project to begin.';
  $('#context-kind').textContent=connected?(state.info.remote?'Remote project':'Local project'):'Not connected';
  $('#context-project').title=connected?state.info.workspace.workspace_name:'';
  $('#context-folder-icon').replaceChildren(desktopIcon('folder'));$('#context-reveal').hidden=!connected||state.info.remote;
  syncToolbar();
  $('#service-status').textContent=connected?(state.info.owned?'Desktop-owned local service':state.info.remote?'Remote service':'Reused local service'):'Choose a workspace';
  $('#terminal-host').textContent=state.info?.remote?'Remote project terminal':'Local project terminal';
  $('#startup-error').textContent='';
  renderOnboarding();renderJourney();refreshProjectOverview();
  if(state.info?.startupError&&!state.projectOpening){projectFailure(state.info.startupError);$('#startup-error').textContent='';}
  if(!connected){showWelcome();}else $('.app').classList.remove('welcome-state');
}
function showWelcome() {
  $('.app').classList.add('welcome-state');$('#welcome').hidden=false;
  syncTaskPresentation();
  ['#task-heading','#council-route','#content-tabs','#composer'].forEach(key=>{$(key).hidden=true;});
  document.querySelectorAll('.pane,.global-pane').forEach(pane=>{pane.hidden=true;});
  $('#breadcrumb').textContent=state.info?.workspace?'Project setup':'Get started';renderOnboarding();
}
async function connectWorkspace() {
  if(state.maintenance){toast('Wait for workspace backup or restore to finish.');return false;}
  if(state.projectOpening)return false;
  state.projectOpening=true;state.projectTarget='';
  const controls=new Map([...document.querySelectorAll('button,input,select,textarea')].map(item=>[item,item.disabled]));
  for(const item of controls.keys())item.disabled=true;
  $('.main').setAttribute('aria-busy','true');
  try {
    await flushDrafts();
    projectFeedback('choosing','Choose a project folder','','Select a folder in the system dialog to continue.');
    const value=await native.chooseWorkspace();
    if(value.canceled){$('#project-feedback').hidden=true;toast(state.info?.workspace?'Project selection canceled. Your current project is unchanged.':'Project selection canceled. Choose a folder when you are ready.');return false;}
    await adoptWorkspace(value.info);return true;
  }catch(error){workspaceUI();projectFailure(error);$('#project-feedback-title').focus();return false;}
  finally {
    state.projectOpening=false;$('.main').removeAttribute('aria-busy');
    for(const [item,disabled] of controls)if(item.isConnected)item.disabled=disabled;
    renderOnboarding();syncToolbar();
  }
}
async function adoptWorkspace(value) {
  const changed=state.info?.workspace?.workspace!==value.workspace.workspace||state.info?.remoteOrigin!==value.remoteOrigin;
  state.info=value;state.serviceLost=false;applySyncStatus(value.sync);if(changed)resetWorkspace();else state.setup=null;
  workspaceUI();await refresh();
  projectFeedback('connected',value.sync?.offline?'Offline workspace opened':value.remote?'Remote project connected':'Project connected',value.workspace.workspace);
  renderOnboarding();toast('Opened '+value.workspace.workspace_name+'.');
}
function resetWorkspace() {
  desktopComposer.reset();
  closeConnectionPanel();state.serviceLost=false;
  hideSetupCompletion();
  state.epoch++;state.selectionGeneration++;state.dirty.clear();
  state.selected='';state.detail=null;state.sessions=[];state.runs=[];state.artifacts=[];state.file=null;state.fileDirectory='';state.setup=null;state.view='work';state.tab='conversation';
  state.eventCache.clear();state.cursors.clear();state.output.clear();state.attachments.clear();state.approvals.clear();
  $('#file-editor').value='';$('#file-editor').disabled=true;notice('');
}
async function selectSession(id, initial=false) {
  desktopComposer.reset();
  if(!initial)await flushDrafts();
  const generation=++state.selectionGeneration,epoch=state.epoch;
  const detail=await api('/api/desktop/sessions/'+id);if(generation!==state.selectionGeneration||epoch!==state.epoch)return;state.selected=id;state.detail=detail;state.messageLimit=80;try{localStorage.setItem('pantheon-selected:'+state.info.workspace.workspace,id);}catch{}
  const localKey='pantheon-draft:'+state.info.workspace.workspace+':'+id;
  try{const saved=JSON.parse(localStorage.getItem(localKey)||'null');if(saved && saved.updated>detail.updatedAt && saved.value!==detail.draft){detail.draft=saved.value;notice('A local draft was recovered. It has not been sent.');}}catch{}
  $('#prompt').value=detail.draft||'';$('#mode').value=detail.mode||'auto';if(!detail.messages?.length&&!latestRun(id))state.tab='conversation';renderCouncilMode();
  if(detail.editor_draft?.path){state.file={path:detail.editor_draft.path,hash:detail.editor_draft.hash};$('#file-editor').value=detail.editor_draft.content;$('#file-editor').disabled=false;$('#editor-label').textContent=state.file.path;}
  else{state.file=null;$('#file-editor').value='';$('#file-editor').disabled=true;$('#editor-label').textContent='Select a UTF-8 text file';}
  state.attachments.set(id,detail.attachments||[]);renderAttachments();renderSidebar();setView('work');renderTask();await pollEvents();await refreshUsage();
}
async function refresh() {
  if(!state.info?.workspace)return;
  const epoch=state.epoch,mutation=state.mutation,selection=state.selectionGeneration;
  const stale=()=>epoch!==state.epoch||mutation!==state.mutation||selection!==state.selectionGeneration||state.saving||state.creatingTask;
  const data=await api('/api/desktop/sessions');if(stale())return;
  const old=new Map(state.sessions.map(item=>[item.id,item]));state.sessions=data.sessions.map(item=>state.dirty.has(item.id)&&old.has(item.id)?{...item,desktop_version:old.get(item.id).desktop_version}:item);state.runs=data.runs;
  if(!state.setup){await refreshSetup();if(stale())return;}
  if(!state.selected && state.sessions.length){let last=state.info.initialSession;try{last=last||localStorage.getItem('pantheon-selected:'+state.info.workspace.workspace);}catch{}if(!state.sessions.some(item=>item.id===last))last=state.sessions.filter(item=>!item.archived).sort((a,b)=>b.updatedAt-a.updatedAt)[0]?.id||state.sessions[0].id;await selectSession(last,true);}
  else if(state.selected){
    const item=currentSession();if(item && !state.saving && !state.dirty.has(state.selected)){
      const selected=state.selected;
      const detail=await api('/api/desktop/sessions/'+selected);
      if(stale()||selected!==state.selected||state.dirty.has(selected))return;
      if(state.detail?.desktop_version!==detail.desktop_version){const localDraft=$('#prompt').value;state.detail=detail;if(document.activeElement!==$('#prompt'))$('#prompt').value=detail.draft||'';else state.detail.draft=localDraft;}
    }
    renderTask();
  }
  renderSidebar();if(state.view==='tasks')renderMissions().catch(error=>toast(errorText(error)));
  if(!state.selected&&state.view==='work')showWelcome();
}
async function newTask() {
  if(state.maintenance){toast('Wait for workspace backup or restore to finish.');return;}
  if(state.projectOpening||state.creatingTask)return;
  if(!state.info?.workspace){if(!await connectWorkspace())return;}
  const epoch=state.epoch;let created=false;state.creatingTask=true;syncControls();
  try{
    await flushDrafts();$('#draft-state').textContent='Creating task…';const item=await api('/api/desktop/sessions',{title:'New task'});if(epoch!==state.epoch)return;
    state.sessions.unshift(item);state.tab='conversation';await selectSession(item.id,true);created=true;
  }finally{state.creatingTask=false;syncControls();if(epoch===state.epoch)$('#draft-state').textContent=created?(state.sync?.pending?'Saved locally':'Saved'):'Task not created';}
  if(created)$('#prompt').focus({preventScroll:true});
}
async function patchSession(changes,id=state.selected) {
  if(!id)return;
  const generation=state.edits.get(id)||0;
  const pending=async()=>{
    state.mutation++;state.saving=true;$('#draft-state').textContent='Saving…';
    const item=state.sessions.find(item=>item.id===id);
    try{
      let saved;const base=state.selected===id?state.detail:item;
      try{saved=await api('/api/desktop/sessions/'+id,{expected_version:item?.desktop_version||0,...changes},'PATCH');}
      catch(error){if(!/another window|changed/i.test(errorText(error)))throw error;const latest=await api('/api/desktop/sessions/'+id);if(!Object.keys(changes).every(key=>JSON.stringify(latest[key])===JSON.stringify(base?.[key])))throw error;saved=await api('/api/desktop/sessions/'+id,{expected_version:latest.desktop_version||0,...changes},'PATCH');if(state.selected===id)state.detail=latest;}
      const index=state.sessions.findIndex(item=>item.id===id);if(index>=0)state.sessions[index]=saved;
      if(state.selected===id)state.detail={...state.detail,...saved,...changes};
      state.mutation++;const settled=(state.edits.get(id)||0)===generation;
      const pendingDraft=state.selected===id&&($('#prompt').value!==(state.detail.draft||'')||(state.file&&$('#file-editor').value!==(state.detail.editor_draft?.content||'')));
      if(settled&&!pendingDraft)state.dirty.delete(id);$('#draft-state').textContent=settled&&!pendingDraft?(state.sync?.pending?'Saved locally':'Saved'):'Unsaved';
      if(settled && 'draft' in changes)try{localStorage.removeItem('pantheon-draft:'+state.info.workspace.workspace+':'+id);}catch{}
      renderSidebar();return saved;
    }catch(error){$('#draft-state').textContent='Not saved';notice(errorText(error)+' Your current local draft is still visible.');if(/another window|changed/i.test(errorText(error))){const reload=element('button','','Resolve draft conflict');action(reload,()=>resolveDraftConflict(id));$('#global-notice').append(document.createTextNode(' '),reload);}throw error;}
    finally{state.saving=false;}
  };
  const result=state.patchQueue.then(pending);state.patchQueue=result.catch(()=>{});return result;
}
async function flushDrafts(){clearTimeout(state.draftTimer);clearTimeout(state.editorTimer);if(state.selected && state.detail){const changes={};if($('#prompt').value!==(state.detail.draft||''))changes.draft=$('#prompt').value;if(state.file && $('#file-editor').value!==(state.detail.editor_draft?.content||''))changes.editor_draft={...state.file,content:$('#file-editor').value};if(Object.keys(changes).length)await patchSession(changes);}await state.patchQueue;}
function renderSidebar() {
  const visible=state.sessions.filter(item=>!item.archived).sort((a,b)=>Number(!!b.pinned)-Number(!!a.pinned)||b.updatedAt-a.updatedAt).slice(0,80),target=$('#task-list'),today=new Date().setHours(0,0,0,0);
  const group=item=>item.pinned?'Pinned':item.updatedAt>=today?'Today':'Earlier';
  $('#running-count').textContent=state.runs.filter(run=>activeStatuses.has(run.status)).length;
  const signature=JSON.stringify([state.selected,visible.map(item=>[item.id,item.title,group(item),latestRun(item.id)?.status])]);if(target.dataset.signature===signature)return;target.dataset.signature=signature;target.replaceChildren();let heading='';
  visible.forEach(item=>{
    if(group(item)!==heading){heading=group(item);target.append(element('div','task-group-title',heading));}
    const row=element('div','task-row'),button=element('button',item.id===state.selected?'selected':'');row.dataset.state=latestRun(item.id)?.status||'ready';button.append(element('span','status-dot'),element('span','',item.title));button.setAttribute('aria-label',item.title);button.setAttribute('aria-current',String(item.id===state.selected));button.dataset.tooltip=item.title;action(button,()=>selectSession(item.id));
    const menu=setIconButton(element('button'),'more','Actions for '+item.title);action(menu,()=>taskActions(item.id));row.append(button,menu);target.append(row);
  });
  if(!visible.length)empty(target,'Your tasks will appear here.');
}
function setView(view) {
  if(view!=='work'){desktopComposer.dismiss();voiceDraft.cancel();}
  hideSetupCompletion();
  if(!state.info?.workspace){showWelcome();return;}
  state.view=view;$('.app').dataset.surface=view;
  document.querySelectorAll('[data-view]').forEach(button=>{button.classList.toggle('selected',button.dataset.view===view);button.setAttribute('aria-current',button.dataset.view===view?'page':'false');});
  const global=view!=='work';$('#welcome').hidden=true;['#task-heading','#content-tabs','#composer'].forEach(key=>{$(key).hidden=global||!state.selected;});$('#council-route').hidden=global||!state.selected;
  document.querySelectorAll('.pane,.global-pane').forEach(pane=>{pane.hidden=true;});
  $('#breadcrumb').textContent=global?({tasks:'Task center',library:'Artifact library',files:'Project files',automation:'Automations',capabilities:'Capabilities'})[view]:currentSession()?.title||'Workbench';
  if(!global){if(state.selected)setTab(state.tab);else showWelcome();}
  else{$('#'+view+'-pane').hidden=false;if(view==='tasks')renderMissions().catch(error=>toast(errorText(error)));if(view==='library')loadArtifacts().catch(error=>toast(errorText(error)));if(view==='files')loadDirectory(state.fileDirectory).catch(error=>toast(errorText(error)));if(view==='automation')loadSchedules().catch(error=>toast(errorText(error)));if(view==='capabilities')loadCapability(state.cap).catch(error=>toast(errorText(error)));}
  syncTaskPresentation();
}
function setTab(tab) {if(tab!=='conversation'){desktopComposer.dismiss();voiceDraft.cancel();}state.tab=tab;if(tab==='result')loadResultArtifacts().catch(error=>toast(errorText(error)));if(state.view!=='work')setView('work');['conversation','result','activity','review'].forEach(name=>{$('#'+name+'-pane').hidden=name!==tab;const button=$('#'+name+'-tab');button.setAttribute('aria-selected',String(name===tab));button.tabIndex=name===tab?0:-1;});syncTaskPresentation();}
function syncTaskPresentation() {
  const workspace=state.view==='work'&&!!state.selected&&$('#welcome').hidden;
  const preparing=workspace&&state.tab==='conversation'&&!latestRun()&&!(state.detail?.messages?.length);
  if(preparing!==state.preparing){
    if(preparing){state.contextBeforeFocus=false;showInspector(false);}
    state.preparing=preparing;
  }
  $('.app').classList.toggle('task-workspace',workspace);$('.app').classList.toggle('task-preparing',preparing);$('#task-intro').hidden=!preparing;$('#task-starters').hidden=!preparing;
  const details=$('#council-summary');details.hidden=!workspace||preparing;
  if(details.dataset.session!==state.selected){details.dataset.session=state.selected;details.open=false;}
  $('#task-attention').hidden=!workspace||preparing||!['approval','failed','partial_failure','stopped','interrupted'].includes($('#task-heading').dataset.state);
  $('#prompt').placeholder=preparing?'What would you like to accomplish? Describe your idea, or start below…':'Message your council · / for commands…';
  if(preparing){$('#task-heading').hidden=true;$('#content-tabs').hidden=true;$('#council-route').hidden=true;}
  else if(state.view==='work'&&state.selected&&$('#welcome').hidden){$('#task-heading').hidden=false;$('#content-tabs').hidden=false;}
  if(state.selected&&$('#project-feedback').dataset.phase==='connected')$('#project-feedback').hidden=true;
  updateComposerState();renderJourneyReadiness();renderJourneyProgress();
}
function updateComposerState() {$('#run').disabled=state.offline||state.syncBusy||state.creatingTask||state.sending||state.projectOpening||(!activeRun()&&!$('#prompt').value.trim());resizeComposer();}
function resizeComposer() {
  const input=$('#prompt');if(!input||$('#composer').hidden)return;
  const minimum=state.preparing?78:50,key=JSON.stringify([input.value,input.clientWidth,innerHeight,getComputedStyle(input).fontSize,minimum]);if(resizeComposer.key===key)return;resizeComposer.key=key;
  const scroll=input.scrollTop;input.style.height='0px';const limit=Math.max(110,Math.min(240,innerHeight*.28));
  input.style.height=Math.min(limit,Math.max(minimum,input.scrollHeight))+'px';input.style.overflowY=input.scrollHeight>limit?'auto':'hidden';input.scrollTop=scroll;
}
function rolePortrait(role) {
  if(['iris','mnemosyne','themis'].includes(role)){
    const image=element('img','role-portrait');
    image.src='role-'+role+'.png';image.alt='';image.width=image.height=34;
    return image;
  }
  const crops={hermes:[364,505,151,151],hephaestus:[593,505,151,151],athena:[821,505,151,151],apollo:[1055,505,151,151],chronos:[1294,505,151,151]};
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),image=document.createElementNS('http://www.w3.org/2000/svg','image');
  svg.classList.add('role-portrait');svg.setAttribute('viewBox',(crops[role]||crops.hermes).join(' '));svg.setAttribute('aria-hidden','true');svg.setAttribute('focusable','false');svg.setAttribute('width','34');svg.setAttribute('height','34');
  image.setAttribute('href','council-watercolor.png');image.setAttribute('width','1586');image.setAttribute('height','992');svg.append(image);return svg;
}
function renderCouncilMode() {
  renderJourneyReadiness();
  const thinking=$('#thinking-level');
  thinking.disabled=!state.info?.workspace?.composer_effort || ['role:iris','role:chronos'].includes($('#mode').value);
  thinking.title=!state.info?.workspace?.composer_effort?'Update this project host to enable thinking controls.':
    thinking.disabled?'Thinking applies to chat roles only.':'Thinking effort · Model setting where supported, otherwise instructions';
  const mode=$('#mode').value,choice=councilModes.find(item=>item[0]===mode)||councilModes[0];
  if($('#mode-trigger').dataset.mode!==choice[0]){$('#mode-trigger').dataset.mode=choice[0];$('#mode-icon').replaceChildren(desktopIcon(choice[3]));$('#mode-label').textContent=choice[1];$('#mode-description').textContent=choice[2];}
  $('#mode-trigger').setAttribute('aria-label','Council mode: '+choice[1]);
  document.querySelectorAll('[data-council]').forEach(button=>{const selected=mode==='multi'?!['chronos','mnemosyne'].includes(button.dataset.council):button.dataset.mode===mode;button.setAttribute('aria-pressed',String(selected));});
  $('#mode-menu').querySelectorAll('[data-mode]').forEach(button=>{button.setAttribute('aria-checked',String(button.dataset.mode===mode));button.tabIndex=button.dataset.mode===mode?0:-1;});
}
async function chooseCouncilMode(mode) {$('#mode').value=mode;renderCouncilMode();$('#mode-menu').hidePopover();await patchSession({mode});}
function openCouncilMenu() {
  const menu=$('#mode-menu');if(menu.matches(':popover-open')){menu.hidePopover();return;}
  menu.showPopover();const bounds=$('#mode-trigger').getBoundingClientRect(),width=menu.getBoundingClientRect().width,height=menu.getBoundingClientRect().height;
  menu.style.left=Math.max(10,Math.min(innerWidth-width-10,bounds.left))+'px';menu.style.top=Math.max(10,bounds.top-height-10)+'px';
  menu.querySelector('[aria-checked=true]')?.focus({preventScroll:true});
}
async function useTaskStarter(id) {return openTaskBrief(id);}

function renderTask() {
  const session=currentSession();if(!session)return;
  if(state.view==='work'){$('#task-heading').hidden=false;$('#content-tabs').hidden=false;$('#composer').hidden=false;$('#welcome').hidden=true;$('.app').classList.remove('welcome-state');}
  const run=latestRun(),approval=!!activeRun()&&(state.eventCache.get(run.id)||[]).some(event=>event.event==='mcp_approval_required'&&state.approvals.has(event.data.approval_id)),status=approval?'approval':run?.status||'ready';
  if(state.view==='work')$('#breadcrumb').textContent=session.title;
  $('#task-heading').dataset.state=status;$('#task-title').textContent=session.title;const label=state.offline?'Cached · '+(run?.status||'Draft'):approval?'Waiting for approval':run?.status||'Ready';if($('#task-state').textContent!==label)$('#task-state').textContent=label;
  $('#task-title').title=session.title;
  $('#task-subtitle').textContent=approval?'A tool needs your approval before work can continue.':status==='stopping'?'Stopping safely. Completed work will be retained.':activeRun()?'Your council is working in '+(state.info.remote?'your remote project.':'your local project.'):status==='completed'?'Your result is ready. Review outputs or continue the conversation.':['failed','partial_failure','stopped','interrupted'].includes(status)?'Review the saved activity before choosing how to continue.':'Describe the goal and expected outcome.';
  $('#task-attention').textContent=$('#task-subtitle').textContent;
  setIconButton($('#run'),activeRun()?'stop':'send',activeRun()?'Stop task':'Run task');
  renderMessages();renderActivity();renderRoles();
  const result=(state.detail?.messages||[]).filter(item=>item.role==='assistant'&&(!run||item.runId===run.id)).at(-1);
  const resultKey=JSON.stringify([state.selected,result?.text]);if($('#result-content').dataset.signature!==resultKey){$('#result-content').dataset.signature=resultKey;$('#result-content').replaceChildren(markdown(result?.text||'Your completed result will appear here.'));}
  $('#export-archive').disabled=!run?.task_id;$('#resume-open').hidden=!run?.task_id || !['failed','partial_failure','stopped','interrupted'].includes(run.status);
  $('#task-recover').hidden=$('#resume-open').hidden;syncTaskPresentation();renderCouncilMode();syncControls();renderJourney();
}
function renderMessages() {
  const target=$('#messages'),detail=state.detail;if(!detail)return;const outputKey=activeRun()?state.output.get(activeRun().id):null;const signature=JSON.stringify([state.selected,detail.messages,activeRun()?.status,outputKey]);if(target.dataset.signature===signature)return;target.dataset.signature=signature;const scroll=$('.content-scroll'),nearEnd=scroll.scrollHeight-scroll.scrollTop-scroll.clientHeight<80,position=scroll.scrollTop;target.replaceChildren();
  $('#older-messages').hidden=!detail.message_start;
  for(const message of detail.messages){const block=element('article','message '+message.role),meta=element('div','message-meta'),avatar=element('span','message-avatar');block.dataset.state=message.status||'';const speaker=message.role==='assistant'&&['themis','mnemosyne'].includes(message.speaker)?message.speaker:'';
    if(speaker) block.dataset.speaker=speaker;
    avatar.append(speaker?rolePortrait(speaker):desktopIcon(message.role==='user'?'user':'council'));meta.append(avatar,element('span','',message.role==='user'?'You':message.status&&message.status!=='completed'?'Pantheon · '+message.status:speaker?councilRoles[speaker].name:'Pantheon'));if(message.role==='assistant')meta.append(copyControl(message.text,true));block.append(meta,markdown(message.text));target.append(block);}
  const run=activeRun(),output=run?state.output.get(run.id):null;
  if(run){const live=element('div','live-output'),meta=element('div','message-meta'),avatar=element('span','message-avatar');meta.append(avatar,element('span','',run.status==='stopping'?'Stopping safely…':'Your council is working…'));live.append(meta,markdown(output?.summary||output?.step||'Connecting to your council…'));target.append(live);}
  if(!detail.messages.length&&!run)empty(target,'What would you like your council to get done?');requestAnimationFrame(()=>{scroll.scrollTop=nearEnd?scroll.scrollHeight:position;});
}
function renderActivity() {
  const run=latestRun(),events=run?state.eventCache.get(run.id)||[]:[],target=$('#activity-list');
  const visible=events.filter(item=>!['step_chunk','summary_chunk','progress'].includes(item.event)).slice(-100),signature=JSON.stringify([state.selected,run?.id,run?.status,visible.map(item=>item.id)]);if(target.dataset.signature===signature)return;target.dataset.signature=signature;target.replaceChildren();
  for(const item of visible){const row=element('li'),data=item.data||{},role=data.role||'hermes';row.dataset.state=data.error||['failed','partial_failure'].includes(data.status)||item.event==='desktop_final'&&['failed','partial_failure'].includes(run?.status)?'error':data.status==='completed'||item.event==='desktop_final'&&run?.status==='completed'?'success':'neutral';row.append(rolePortrait(role));const body=element('div');body.append(element('strong','',councilRoles[role]?.name||role),element('span','event-label',item.event.replaceAll('_',' ')),element('p','',data.description||data.detail||data.summary||data.message||data.error||data.plan||''));row.append(body);target.append(row);}
  if(!visible.length)empty(target,'Execution and tool activity will appear here.');
  const roles=new Set();for(const item of events)if(item.data?.role)roles.add(item.data.role);$('#council-route').replaceChildren();$('#council-faces').replaceChildren();
  for(const role of roles){const block=element('div');block.append(rolePortrait(role),element('strong','',councilRoles[role]?.name||role));$('#council-route').append(block);$('#council-faces').append(rolePortrait(role));}
  $('#council-summary-label').textContent=roles.size?'Council · '+roles.size+' '+(roles.size===1?'role':'roles'):'Council details';
  $('#council-summary-toggle').title=Array.from(roles,role=>councilRoles[role]?.name||role).join(', ')||'View council details';
  $('#council-route').hidden=state.view!=='work'||!roles.size;
}
function renderRoles() {
  const target=$('#role-list'),statuses=state.setup?.role_statuses||[],choices=roleNames.map(role=>currentSession()?.overrides?.[role]||statuses.find(item=>item.role===role));const signature=JSON.stringify(choices);if(target.dataset.signature===signature)return;target.dataset.signature=signature;target.replaceChildren();
  for(const [index,role] of roleNames.entries()){const choice=choices[index],row=element('div','inspector-role');row.append(rolePortrait(role));const body=element('div');body.append(element('strong','',councilRoles[role].name),element('small','role-purpose',councilRoles[role].purpose));const provider=state.setup?.providers.find(item=>item.id===choice?.provider),model=element('button','inspector-model',choice?.model?provider?.label||choice.provider:'No model assigned');model.dataset.tooltip=choice?.model?choice.model+' · Edit assignment':'Assign a model';model.setAttribute('aria-label',councilRoles[role].name+' model: '+(choice?.model||'Not assigned'));if(choice?.model)model.prepend(providerMark(choice.provider));model.dataset.tooltip=choice?.model?'Configured model · '+(provider?.label||choice.provider)+' · '+choice.model+' · Edit assignment':'Assign a model';action(model,openModels);body.append(model);row.append(body);target.append(row);}
}
async function runTask(resume) {
  if(state.offline||state.syncBusy)throw new Error('Reconnect and review sync before running. No task was sent.');
  if(state.maintenance){toast('Wait for workspace backup or restore to finish.');return;}
  if(state.projectOpening||state.sending)return;
  const running=activeRun();if(running){await api('/api/desktop/runs/'+running.id+'/stop',{});toast('Stop requested. Completed work is retained.');await refresh();return;}
  const direct=!resume && $('#prompt').value.trim().match(/^\/(mnemosyne|themis)\s+([\s\S]+)$/i);
  if(direct){
    await chooseCouncilMode('role:'+direct[1].toLowerCase());
    $('#prompt').value=direct[2];
  }
  if(!resume && desktopComposer.intercept())return;
  desktopComposer.dismiss();
  state.sending=true;updateComposerState();
  try{if(!state.selected)await newTask();await flushDrafts();const prompt=resume?.prompt || $('#prompt').value.trim();if(!prompt){$('#prompt').focus();return;}
    if(currentSession().mode==='role:iris'&&!resume){
      await refreshSetup();
      const image=state.setup.image;
      if(!image?.configured)throw new Error('Choose a configured Iris image provider in Capabilities → Media.');
      if(!await confirmChoice('Create one image with Iris?',image.provider+' · '+image.model+' will receive this brief. Charges may apply.','Generate image'))return;
    }
    const session=currentSession();if(session.title==='New task')await patchSession({title:prompt.split(/\r?\n/)[0].trim().slice(0,80)});
    const projectReview=await nativeProject.checkReview(prompt);
    const deliveryContract=await desktopDelivery.prepareRequest();
    const request={prompt,effort:resume?.effort||desktopComposer.effort(),delivery_contract:deliveryContract||undefined,project_review:projectReview||undefined,request_id:crypto.randomUUID(),expected_version:currentSession().desktop_version||0,attachments:(state.attachments.get(state.selected)||[]).map(item=>item.id),...(resume?{resume_task_id:resume.id,acknowledge_effects:resume.ack}: {})};
    const run=await api('/api/desktop/sessions/'+state.selected+'/runs',request);state.runs.unshift(run);nativeProject.clearReview();$('#prompt').value='';state.detail.draft='';state.attachments.set(state.selected,[]);renderAttachments();setTab('conversation');await refresh();}
  catch(error){if(/timeout|fetch|network/i.test(errorText(error)))notice('The send status is uncertain. Refresh task history before trying again; do not resend automatically.');throw error;}
  finally{state.sending=false;updateComposerState();}
}
async function pollEvents() {
  if(state.offline)return;
  const candidates=state.runs.filter(run=>activeStatuses.has(run.status)||run.session_id===state.selected).slice(0,15);
  for(const run of candidates){const response=await api('/api/desktop/runs/'+run.id+'/events?after='+(state.cursors.get(run.id)||0));if(!response.events.length)continue;
    const cache=state.eventCache.get(run.id)||[],output=state.output.get(run.id)||{summary:'',step:''};
    for(const event of response.events){cache.push(event);state.cursors.set(run.id,event.id);
      if(event.event==='step_start')output.step='';
      if(event.event==='step_chunk')output.step+=event.data.text||'';
      if(event.event==='summary_chunk')output.summary+=event.data.text||'';
      if(event.event==='mcp_approval_required'){state.approvals.set(event.data.approval_id,event.data);}
      if(event.event==='mcp_approval_resolved')state.approvals.delete(event.data.approval_id);
      if(event.event==='desktop_final'&&!state.seenFinal.has(run.id)){state.seenFinal.add(run.id);refreshUsage().catch(()=>{});loadResultArtifacts().catch(()=>{});}
    }
    state.eventCache.set(run.id,cache.slice(-6000));state.output.set(run.id,output);
    const index=state.runs.findIndex(item=>item.id===run.id);state.runs[index]={...run,...response.run};
  }
  if(state.selected){renderMessages();renderActivity();renderJourneyProgress();renderDelivery();}
  if(state.approvals.size&&!$('#approval-dialog').open){const pending=[...state.approvals.values()][0];$('#approval-dialog').dataset.approvalId=pending.approval_id;$('#approval-details').textContent=JSON.stringify(pending,null,2);showDialog('#approval-dialog');}
}
async function tick(){if(state.polling||state.projectOpening||state.maintenance||!state.info?.workspace)return;state.polling=true;try{await pollEvents();await refresh();if(state.file && !$('#files-pane').hidden){const disk=await api('/api/desktop/file?path='+encodeURIComponent(state.file.path));if(disk.hash!==state.file.hash){$('#file-change-notice').textContent='This file changed outside the editor. Reload it or review against the new version before saving.';$('#file-change-notice').hidden=false;}}}catch(error){notice(errorText(error));}finally{state.polling=false;}}
async function taskActions(id=state.selected) {
  const session=state.sessions.find(item=>item.id===id);if(!session)return;const content=element('div');content.append(element('p','',session.title));
  for(const [label,callback] of [
    ['Rename',async()=>{const title=await askText('Rename task','Task name',session.title);if(title)await patchSession({title},id);}],
    [session.pinned?'Unpin':'Pin',()=>patchSession({pinned:!session.pinned},id)],
    [session.archived?'Restore task':'Archive task',()=>patchSession({archived:!session.archived},id)],
    ['Open in a new window',()=>openTaskWindow(id)]]){const button=element('button','wide-button',label);action(button,async()=>{closeDialog('#info-dialog');await callback();if(state.view==='tasks')renderMissions().catch(error=>toast(errorText(error)));});content.append(button);}
  info('Task actions',content);
}
async function renderMissions() {
  const query=$('#task-filter').value.trim(),filter=$('#task-status').value,epoch=state.epoch;
  const found=query?new Set((await api('/api/desktop/search?query='+encodeURIComponent(query))).sessions.map(item=>item.id)):null;
  const tasks=await api('/api/tasks');if(epoch!==state.epoch||query!==$('#task-filter').value.trim()||filter!==$('#task-status').value)return;state.coreTasks=tasks.tasks||[];
  const signature=JSON.stringify([query,filter,found?[...found].sort():null,[...state.approvals.keys()].sort(),state.sessions.map(item=>[item.id,item.title,item.pinned,item.archived,item.updatedAt,latestRun(item.id)?.status]),state.coreTasks.map(item=>[item.id,item.status,item.updated])]);const target=$('#mission-list');if(target.dataset.signature===signature)return;target.dataset.signature=signature;target.replaceChildren();
  for(const session of state.sessions.filter(item=>filter==='archived'?item.archived:!item.archived)){
    const run=latestRun(session.id);if(found&&!found.has(session.id))continue;
    if(filter==='running'&&!activeRun(session.id))continue;if(filter==='attention'&&!(['failed','partial_failure','stopped','interrupted'].includes(run?.status)||(state.eventCache.get(run?.id)||[]).some(event=>event.event==='mcp_approval_required'&&state.approvals.has(event.data.approval_id))))continue;
    const row=element('div','mission-row'),title=element('div','mission-title');title.append(element('strong','',(session.pinned?'★ ':'')+session.title),element('small','',new Date(session.updatedAt).toLocaleString()));row.append(title,element('span','mission-state',run?.status||'Ready'));
    const open=setIconButton(element('button'),'open','Open task');action(open,()=>selectSession(session.id));row.append(open);
    if(activeRun(session.id)){const stop=setIconButton(element('button'),'stop','Stop task');action(stop,async()=>{await api('/api/desktop/runs/'+activeRun(session.id).id+'/stop',{});await refresh();});row.append(stop);}
    const menu=setIconButton(element('button'),'edit','Task actions');action(menu,()=>taskActions(session.id));row.append(menu);$('#mission-list').append(row);
  }
  if(!$('#mission-list').children.length)empty($('#mission-list'),'No tasks match this view.');
  const known=new Set(state.runs.map(run=>run.task_id));
  for(const task of state.coreTasks.filter(item=>!known.has(item.id))){const row=element('div','data-card');row.append(element('strong','',task.data?.task||task.id),element('p','',task.status+' · CLI / Web task'));const view=element('button','','View saved result');action(view,async()=>{const data=await api('/api/tasks/'+encodeURIComponent(task.id));info('Saved task',markdown(data.data?.result||JSON.stringify(data,null,2)));});row.append(view);$('#mission-list').append(row);}
}
async function loadArtifacts() {const query=$('#artifact-query').value;state.artifacts=(await api('/api/desktop/artifacts?query='+encodeURIComponent(query))).artifacts;$('#artifact-grid').replaceChildren();for(const item of state.artifacts.filter(value=>$('#artifact-kind').value==='all'||value.kind===$('#artifact-kind').value))$('#artifact-grid').append(artifactCard(item));if(!$('#artifact-grid').children.length)empty($('#artifact-grid'),'Completed tasks will add their outputs here.');}
function artifactCard(item) {
  const card=element('div','artifact-card'),heading=element('div','artifact-heading'),symbol=element('span','artifact-symbol'),title=element('div');symbol.append(desktopIcon(item.kind==='web'?'work':'files'));title.append(element('strong','',item.title),element('small','',item.filename+' · v'+item.version));heading.append(symbol,title);const saved=element('span','artifact-save-state',item.saved_path?'Saved to '+item.saved_path:'Ready to review');saved.dataset.saved=String(!!item.saved_path);card.append(heading,saved,element('p','',new Date(item.created*1000).toLocaleString()));const actions=element('div','artifact-actions');for(const [label,callback] of [['Preview',()=>previewArtifact(item.id)],['Source task',()=>selectSession(item.session_id)],['Review and save',()=>saveArtifact(item.id)],...(item.saved_path?[['Version history',()=>openFileHistory(item.saved_path)]]:[])]){const button=element('button',label==='Review and save'?'primary':'',label);action(button,callback);actions.append(button);}card.append(actions);return card;
}
async function previewArtifact(id) {const item=await api('/api/desktop/artifacts/'+id);const content=element('div');if(item.filename.endsWith('.html')){const frame=element('iframe','artifact-preview');frame.setAttribute('sandbox','');frame.title=item.title;const html='<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;unsafe-inline&#39;; img-src data:; script-src &#39;none&#39;; form-action &#39;none&#39;; base-uri &#39;none&#39;">'+item.content;const url=URL.createObjectURL(new Blob([html],{type:'text/html'}));frame.src=url;content.append(frame);$('#info-dialog').addEventListener('close',()=>URL.revokeObjectURL(url),{once:true});}else content.append(markdown(item.content));info(item.title,content);}
async function saveArtifact(id) {const item=await api('/api/desktop/artifacts/'+id);const path=await askText('Save artifact','Project-relative file path',item.filename);if(path)await prepareReview({path,content:item.content,artifact_id:id});}
async function loadDirectory(path='') {const value=await api('/api/workspace/files?path='+encodeURIComponent(path));state.fileDirectory=value.cwd;$('#file-directory').textContent=value.cwd||'Project root';$('#file-tree').replaceChildren();if(value.parent!==null){const parent=element('button','','← Parent folder');action(parent,()=>loadDirectory(value.parent));$('#file-tree').append(parent);}for(const item of value.items.filter(item=>!item.name.startsWith('.')&&!/\.(pem|key)$/.test(item.name))){const button=element('button','',(item.kind==='directory'?'▸ ':'')+item.name);action(button,()=>item.kind==='directory'?loadDirectory(item.path):openFile(item.path));$('#file-tree').append(button);}}
async function openFile(path) {if(!state.selected)await newTask();await flushDrafts();const value=await api('/api/desktop/file?path='+encodeURIComponent(path));state.file={path:value.path,hash:value.hash};$('#editor-label').textContent=value.path;$('#file-editor').disabled=false;$('#file-editor').value=value.content;$('#file-change-notice').hidden=true;await patchSession({editor_draft:{...state.file,content:value.content}});}
function renderDiff(text){$('#review-diff').replaceChildren();for(const line of text.split('\n')){const style=line.startsWith('@@')?'hunk':line.startsWith('+')&&!line.startsWith('+++')?'added':line.startsWith('-')&&!line.startsWith('---')?'removed':'';$('#review-diff').append(element('span','diff-line '+style,line+'\n'));}}
async function prepareReview(value) {showPreparedReview(await api('/api/desktop/reviews',value));}
async function loadSchedules() {const value=await api('/api/chronos/jobs');$('#schedule-list').replaceChildren();for(const item of value.jobs){const card=element('div','data-card');card.append(element('strong','',item.task||item.name||item.id),element('p','',(item.enabled===false?'Paused':'Enabled')+' · '+(item.cron||item.schedule||JSON.stringify(item.schedule_spec||{}))));for(const operation of [item.enabled===false?'resume':'pause','run']){const button=element('button','',operation==='run'?'Run once':operation==='pause'?'Pause':'Enable');action(button,async()=>{if(operation==='run'&&!await confirmChoice('Run scheduled task now?','This can call your configured providers and execute approved tools.','Run once'))return;await api('/api/chronos/jobs/'+item.id+'/'+operation,{});await loadSchedules();});card.append(button);}$('#schedule-list').append(card);}if(!value.jobs.length)empty($('#schedule-list'),'No schedules configured.');}
async function memoryPanel(target) {
  const scopes = ['global', ...roleNames, 'chronos', 'mnemosyne'];
  function scopeSelect(label, placeholder) {
    const select = element('select');
    select.setAttribute('aria-label', label);
    if (placeholder) select.add(new Option(placeholder, ''));
    for (const role of scopes) select.add(new Option(councilRoles[role]?.name || 'Global', role));
    return select;
  }
  const create = element('div', 'filter-row');
  const add = element('button', 'primary', 'Add memory');
  const newRole = scopeSelect('New memory scope', 'Auto (detect role)');
  create.append(newRole, add);
  const filters = element('div', 'filter-row');
  const query = element('input');
  query.type = 'search';
  query.placeholder = 'Search memories';
  query.setAttribute('aria-label', 'Search memories');
  const role = scopeSelect('Filter by role', 'All roles');
  const source = element('select');
  source.setAttribute('aria-label', 'Filter by source');
  for (const [id, name] of Object.entries({'':'All sources', auto:'Task summaries', detected:'Remember requests', manual:'Manual notes', suggested:'Saved suggestions'})) {
    source.add(new Option(name, id));
  }
  const search = element('button', '', 'Search');
  filters.append(query, role, source, search);
  const list = element('div');
  target.append(create, element('p', '', 'Global memories can be used by every role.'), filters, list);
  let request = 0;
  async function refresh(offset = 0) {
    const current = ++request;
    const params = new URLSearchParams({query:query.value.trim(), role:role.value, source:source.value, offset:String(offset)});
    const page = await api('/api/memory?' + params);
    if (current !== request || !list.isConnected) return;
    if (!page.items.length && offset) return refresh();
    list.replaceChildren();
    if (!page.items.length) empty(list, 'No matching memories.');
    for (const item of page.items) {
      const card = element('div', 'data-card');
      const select = scopeSelect('New role for ' + item.id);
      const original = item.role || 'global';
      select.value = original;
      const move = element('button', '', 'Change scope');
      move.disabled = true;
      select.onchange = () => { move.disabled = select.value === original; };
      action(move, async () => {
        const next = select.value;
        if (next === 'global' && !await confirmChoice('Change scope', 'Make this memory available to all roles?', 'Make global')) return;
        await api('/api/memory/' + encodeURIComponent(item.id) + '/role', {role:next, expected_role:original});
        toast('Memory scope updated');
        await refresh(offset);
      });
      card.append(element('strong', '', item.source + ' · ' + original), element('p', '', item.content), select, move);
      list.append(card);
    }
    for (const [visible, label, start] of [[offset > 0, 'Previous', offset - 50], [page.has_more, 'Next', offset + 50]]) {
      if (!visible) continue;
      const button = element('button', '', label);
      action(button, () => refresh(start));
      list.append(button);
    }
  }
  action(add, async () => {
    const text = await askText('Project memory', 'Content');
    if (!text?.trim()) return;
    await api('/api/memory', {content:text, role:newRole.value});
    query.value = role.value = source.value = '';
    await refresh();
  });
  action(search, () => refresh());
  query.onkeydown = event => { if (event.key === 'Enter') search.click(); };
  role.onchange = source.onchange = () => search.click();
  await refresh();
}

async function loadCapability(name) {
  state.cap=name;document.querySelectorAll('[data-cap]').forEach(button=>{button.classList.toggle('selected',button.dataset.cap===name);button.setAttribute('aria-pressed',String(button.dataset.cap===name));});const target=$('#capability-content');target.replaceChildren();
  if(name==='git'){const value=await api('/api/desktop/git');if(!value.available){empty(target,value.message);return;}const card=element('div','data-card');card.append(element('strong','',value.branch||'Detached HEAD'),element('pre','',value.status||'Working tree is clean'),element('pre','',value.diff||'No unstaged diff'));const create=element('button','','Create isolated worktree');action(create,async()=>{const base=await askText('Create isolated worktree','Starting branch or commit','HEAD');if(!base)return;const tree=await api('/api/desktop/git/worktrees',{base});const panel=element('div');panel.append(element('p','',tree.note),element('pre','',tree.path+'\n'+tree.branch));const open=element('button','primary','Open isolated project');action(open,async()=>{const opened=await native.openWorktree(tree.path);if(opened.workspace){closeDialog('#info-dialog');await adoptWorkspace(opened);}});panel.append(open);info('Worktree created',panel);});card.append(create);target.append(card,element('pre','',value.worktrees));return;}
  if(name==='memory')return memoryPanel(target);
  if(name==='media'){await loadMedia(target);return;}const value=await api('/api/'+name);const items=value.items||value.servers||value.channels||[];
  const list=Array.isArray(items)?items:Object.entries(items).map(([id,data])=>({id,...data}));
  for(const item of list){const card=element('div','data-card');card.append(element('strong','',item.name||item.title||item.platform||item.id),element('p','',item.description||item.content||item.summary||''),element('small','',item.enabled===false?'Disabled':item.status||'Configured'));
    if(['skills','plugins'].includes(name)){const toggle=element('button','',item.enabled===false?'Enable':'Disable');action(toggle,async()=>{await api('/api/'+name+'/'+item.id+'/toggle',{enabled:item.enabled===false});await loadCapability(name);});card.append(toggle);}
    if(['skills','plugins','mcp/servers'].includes(name)&&item.source!=='builtin'){const edit=element('button','','Edit');action(edit,()=>editCapability(name,item));card.append(edit);}if(name==='mcp/servers'){const inspect=element('button','','Inspect tools');action(inspect,async()=>{if(!await confirmChoice('Connect to this MCP server?',item.transport==='stdio'?'This starts the configured program on the connected host.':'This connects to the configured MCP endpoint.','Connect and inspect'))return;await api('/api/mcp/servers/'+item.id+'/test',{});await loadCapability(name);});const policies=element('button','','Tool policies');action(policies,()=>editToolPolicies(item));card.append(inspect,policies);}const details=element('button','','View details');action(details,()=>info('Capability details',element('pre','',JSON.stringify(item,null,2))));card.append(details);target.append(card);
  }
  if(!list.length)empty(target,'No '+name+' configured.');
  if(name==='channels'){for(const item of list){const button=element('button','','Configure '+item.name);action(button,()=>editChannel(item));target.append(button);}}
  else if(['skills','plugins','mcp/servers'].includes(name)){const button=element('button','','Add '+(name==='mcp/servers'?'MCP server':name.slice(0,-1)));action(button,()=>editCapability(name));target.append(button);}
}
async function openConnections() {hideSetupCompletion();await refreshSetup();const selected=$('#provider').value;prepareProviderSelect($('#provider'));for(const provider of state.setup.providers)providerOption($('#provider'),provider);if(selected&&state.setup.providers.some(item=>item.id===selected))$('#provider').value=selected;fillProvider();renderConnectionSummary();showDialog('#connections-dialog');}
function providerChoice(){return state.setup?.providers.find(item=>item.id===$('#provider').value);}
function hideSetupCompletion() {$('#setup-complete').hidden=true;}
function finishSetup(title,description,details) {
  closeDialog('#connections-dialog');closeDialog('#models-dialog');
  $('#setup-complete-title').textContent=title;$('#setup-complete-description').textContent=description;$('#setup-complete-details').textContent=details;
  const card=$('#setup-complete');card.hidden=false;card.scrollIntoView({block:'nearest'});card.focus({preventScroll:true});
}
function renderSavedKey() {
  const stored=!!providerChoice()?.key_configured,masked=stored&&!state.keyEditing;
  $('#saved-api-key').hidden=!masked;$('#api-key').hidden=masked;$('#api-key').required=stored&&state.keyEditing;
  $('#cancel-key-change').hidden=!stored||!state.keyEditing;
  $('#api-key').placeholder=stored?'Enter a replacement API key':'Enter your API key';
  $('#api-key-hint').textContent=masked?'A key is saved for this provider. Choose Change to replace it.':stored?'Enter a replacement, or cancel to keep the saved key.':'Your key is saved only when you choose Save connection.';
}
function rememberSavedConnection() {state.connectionBaseline=JSON.stringify(connectionBody());state.connectionSavedHealth=providerChoice()?.api_health;}
function restoreSavedConnectionFeedback() {
  for(const id of ['#api-feedback','#connection-message','#defaults-feedback'])$(id).hidden=true;
  const health=state.connectionSavedHealth,checked=health?.checked_at;
  if(health?.state==='verified')connectionStatus('#api-feedback','success','API verified','The saved connection passed its most recent API test.',[connectionCaption(connectionBody()),...(checked?['Last checked '+new Date(checked*1000).toLocaleString()]:[])],false);
  if(health?.state==='failed')connectionStatus('#api-feedback','error','Last API test failed','Check the saved settings, then use Test API to try again.',[connectionCaption(connectionBody())],false);
  if(connectionIsDefault())defaultStatus(connectionBody(),false,false);
}
function connectionStatus(id,status,title,text,details=[],reveal=true) {
  const card=$(id);card.hidden=false;card.dataset.state=status;card.setAttribute('aria-busy',String(status==='pending'));
  const mark=element('span','operation-status-mark',status==='success'?'✓':status==='error'?'!':status==='attention'?'!':status==='pending'?'':'i');mark.setAttribute('aria-hidden','true');
  const content=element('div','operation-status-content'),heading=element('h3','',title);heading.id=card.id+'-title';
  content.append(heading,element('p','',text));
  for(const detail of details)content.append(element('small','operation-status-detail',detail));
  card.replaceChildren(mark,content);
  if(reveal&&$('#connections-dialog').open)card.scrollIntoView({block:'nearest'});
}
function connectionCaption(body) {return (state.setup?.providers.find(item=>item.id===body.provider)?.label||body.provider)+' · '+body.model;}
function defaultDetails(body) {return [connectionCaption(body),'Hermes · Hephaestus · Athena · Apollo','Chronos is unchanged.'];}
function defaultStatus(body,updated=false,reveal=true) {
  connectionStatus('#defaults-feedback','success',updated?'New-task defaults saved':'Default for new tasks','Applies to future tasks in this project. Existing tasks keep their saved models.',defaultDetails(body),reveal);
}
function connectionIsDefault(body=connectionBody()) {return providerChoice()?.connection_saved&&state.setup?.setup_ready&&roleNames.every(role=>{const saved=state.setup.role_statuses.find(item=>item.role===role);return saved?.provider===body.provider&&saved?.model===body.model;});}
function syncConnectionFlow() {
  const provider=providerChoice(),replacing=!!provider?.key_configured&&state.keyEditing,saved=!!provider?.connection_saved&&!state.connectionDirty&&!replacing,busy=!!state.connectionOperation,usable=saved&&provider.enabled!==false,applied=saved&&connectionIsDefault();
  $('#connection-save-step').dataset.state=saved?'complete':'current';$('#connection-use-step').dataset.state=applied?'complete':saved?'current':'locked';
  $('#connection-step-save-status').textContent=saved?'Saved':'Enter details, optionally test, then save';
  $('#connection-step-use-status').textContent=applied?'Defaults set for new tasks':saved?'Choose defaults or this task':'Available after saving';
  $('#connection-usage-help').textContent=!saved?'Save connection to unlock these choices. Saving alone does not change any role models.':provider.enabled===false?'This connection is disabled. Enable it below before using it.':'Choose defaults for future tasks, or assign models to the current task. Existing tasks are kept when you update defaults.';
  $('#use-provider').disabled=busy||!usable;$('#assign-open').disabled=busy||!usable;$('#manage-connection').disabled=busy||!saved;
  $('#save-connection').disabled=busy||saved;$('#test-api').disabled=busy||provider?.enabled===false;$('#refresh-models').disabled=busy||provider?.enabled===false;
  $('#change-api-key').disabled=busy;$('#cancel-key-change').disabled=busy;$('#finish-connection').hidden=!saved;$('#finish-connection').disabled=busy||!saved;
  if(!busy)$('#save-connection').textContent=saved?'Connection saved':'Save connection';
  $('#connection-footer-hint').textContent=replacing?'Enter a replacement key, or cancel to keep the saved key.':applied?'Defaults are set. Choose Done, or apply models to the current task.':saved?'Choose an option in step 2, add another provider, or choose Done.':'Optional: Test API. Then save your connection to continue.';
}
function populateConnectionModels() {$('#model-options').replaceChildren();for(const model of providerChoice()?.models||[]){const option=element('option');option.value=model.id;option.label=model.label||model.id;$('#model-options').append(option);}}
function fillProvider() {
  const provider=providerChoice();if(!provider)return;
  $('#base-url').value=provider.base_url||'';$('#test-model').value=provider.test_model||provider.default_model||provider.models?.[0]?.id||'';$('#api-key').value='';
  state.keyEditing=!provider.key_configured;renderSavedKey();
  $('#credential-storage').value=provider.credential_storage||'env';$('#streaming').checked=provider.streaming!==false;
  state.connectionDirty=false;rememberSavedConnection();populateConnectionModels();refreshModelPicker($('#test-model'));$('#provider-endpoint-note').textContent=providerEndpointNote(provider,$('#base-url').value);restoreSavedConnectionFeedback();
  syncConnectionFlow();
}
function connectionEdited(identityChanged) {
  $('#provider-endpoint-note').textContent=providerEndpointNote(providerChoice(),$('#base-url').value);
  state.connectionDirty=JSON.stringify(connectionBody())!==state.connectionBaseline;
  if(!state.connectionDirty){restoreSavedConnectionFeedback();syncConnectionFlow();return;}
  connectionStatus('#connection-message','neutral','Connection not saved yet','Save connection to keep these settings and unlock step 2. Role assignments have not changed.',[],false);
  if(identityChanged&&!$('#api-feedback').hidden)connectionStatus('#api-feedback','neutral','API settings changed','The previous test result does not verify these edited settings. Use Test API to check them.',[],false);
  if(!$('#defaults-feedback').hidden)connectionStatus('#defaults-feedback','neutral','Defaults have not been updated','Save connection, then choose Use this provider for new tasks to apply these changes.',[],false);
  syncConnectionFlow();
}
async function connectionAction({button,target,pending,label,request,complete,failure}) {
  if(state.connectionOperation)return;
  const body=connectionBody(),operation={epoch:state.epoch};state.connectionOperation=operation;
  const trigger=$(button),originalText=trigger.textContent;
  const controls=new Map([...$('#connections-dialog').querySelectorAll('input,select,button:not([data-close])')].map(item=>[item,item.disabled]));
  for(const item of controls.keys())item.disabled=true;trigger.textContent=label;
  connectionStatus(target,'pending',pending,'Please wait for the result.',[connectionCaption(body)]);
  try {
    const value=await request(body);if(operation.epoch!==state.epoch)return;
    await complete(value,body);return true;
  }catch(error){if(operation.epoch===state.epoch)connectionStatus(target,'error',failure,errorText(error),[connectionCaption(body)]);}
  finally {trigger.textContent=originalText;for(const [item,disabled] of controls)if(item.isConnected)item.disabled=disabled;if(state.connectionOperation===operation)state.connectionOperation=null;syncConnectionFlow();}
}
async function saveConnection() {
  if(!$('#connection-form').reportValidity())return;
  await connectionAction({button:'#save-connection',target:'#connection-message',pending:'Saving connection…',label:'Saving…',failure:'Connection could not be saved',request:body=>api('/api/connections/save',body),complete:async(value,body)=>{
    state.setup=value;state.connectionDirty=false;$('#api-key').value='';state.keyEditing=!providerChoice()?.key_configured;renderSavedKey();rememberSavedConnection();renderConnectionSummary();
    $('#defaults-feedback').hidden=true;if(connectionIsDefault(body))defaultStatus(body,false,false);
    if($('#api-feedback').dataset.state==='success')$('#api-feedback .operation-status-content p').textContent='The saved connection responded successfully.';
    connectionStatus('#connection-message','success','Connection saved','Next, choose how to use this connection in step 2. Saving did not change existing role assignments.',[connectionCaption(body),body.credential_storage==='system'?'System credential storage':'Private local .env']);
    await refreshMediaConnections();
  }});
}
async function testConnection() {
  if(state.connectionOperation||!$('#connection-form').reportValidity())return;
  if(!await confirmChoice('Test provider access?','This sends a small request to the selected provider and can incur usage.','Test API'))return;
  await connectionAction({button:'#test-api',target:'#api-feedback',pending:'Testing API…',label:'Testing…',failure:'API test could not complete',request:body=>api('/api/setup/test',body),complete:(value,body)=>{
    state.setup=value;if(!state.connectionDirty)state.connectionSavedHealth=providerChoice()?.api_health;renderConnectionSummary();
    connectionStatus('#api-feedback',value.ok?'success':value.tested?'error':'attention',value.ok?'API verified':value.tested?'API test failed':'API test did not run',value.ok?(state.connectionDirty||!providerChoice()?.connection_saved?'The selected model responded successfully. Next, save your connection to unlock step 2.':'The saved connection responded successfully. Choose how to use it in step 2.'):value.problem||'Check the API key, model and base URL, then try again.',[connectionCaption({...body,provider:value.tested_provider||body.provider,model:value.tested_model||body.model}),...(value.ok&&body.provider==='gemini'?['Chat verified. Check Iris and image/PDF access separately in Capabilities → Media.']:[]),...(value.ok&&Number.isFinite(value.duration_ms)?['Response time · '+value.duration_ms+' ms']:[])]);
  }});
}
async function refreshConnectionModels() {
  if(!$('#connection-form').reportValidity())return;
  await connectionAction({button:'#refresh-models',target:'#connection-message',pending:'Refreshing models…',label:'Refreshing…',failure:'Models could not be refreshed',request:async body=>{const result=await api('/api/setup/models',{...body,current_model:body.model});return {result,setup:await api('/api/setup/status')};},complete:({result,setup})=>{
    state.setup=setup;populateConnectionModels();renderConnectionSummary();
    connectionStatus('#connection-message',result.ok?'success':'error',result.ok?'Models refreshed':'Models could not be refreshed',result.ok?result.message:result.problem||result.message,['Your entered connection settings and model assignments are kept.']);
  }});
}
async function useProviderDefaults() {
  if(state.connectionOperation)return;
  const provider=providerChoice();
  if(state.connectionDirty||!provider?.connection_saved){connectionStatus('#defaults-feedback','attention','Save connection first','Save the connection above, then apply it to future tasks. No default models were changed.');return;}
  if(provider.enabled===false){connectionStatus('#defaults-feedback','attention','Enable this connection first','Use Enable / disable connection, then try again. No default models were changed.');return;}
  if(!await confirmChoice('Update defaults for new tasks?',connectionCaption(connectionBody())+' will be used by Hermes, Hephaestus, Athena, Apollo and Themis for future tasks. Existing tasks keep their saved models.','Update defaults'))return;
  const updated=await connectionAction({button:'#use-provider',target:'#defaults-feedback',pending:'Updating new-task defaults…',label:'Updating defaults…',failure:'Defaults could not be updated',request:body=>api('/api/models/defaults',{models:Object.fromEntries(roleNames.map(role=>[role,{provider:body.provider,model:body.model}]))}),complete:(value,body)=>{state.setup=value;renderOnboarding();defaultStatus(body,true);}});
  if(updated)finishSetup('New-task models saved','Future tasks in this project will use this provider. Existing tasks keep their saved models.',connectionCaption(connectionBody())+' · Hermes, Hephaestus, Athena, Apollo and Themis');
}
function renderConnectionSummary() {renderOnboarding();$('#connection-summary').replaceChildren();for(const provider of state.setup.providers.filter(item=>item.connection_saved)){const status=provider.enabled===false?'disabled':provider.api_health?.state||'untested',row=element('div','connection-pill');row.dataset.state=status;const copy=element('span');copy.append(element('strong','',provider.label||provider.id),element('small','',status==='verified'?'API verified':status==='failed'?'Test failed':status==='disabled'?'Disabled':'Not tested'));row.append(providerMark(provider),copy);$('#connection-summary').append(row);}}
function connectionBody(){return {provider:$('#provider').value,model:$('#test-model').value.trim(),base_url:$('#base-url').value.trim(),api_key:state.keyEditing?$('#api-key').value.trim()||undefined:undefined,credential_storage:$('#credential-storage').value,streaming:$('#streaming').checked};}
async function openModels(){$('#model-plan-note').hidden=true;hideSetupCompletion();if(!state.selected)await newTask();await refreshSetup();const choices=roleNames.map(role=>currentSession()?.overrides?.[role]||state.setup.role_statuses.find(item=>item.role===role)||{});const mixed=new Set(choices.map(item=>item.provider+'/'+item.model)).size>1;$('[name="model-mode"][value="'+(mixed?'mixed':'single')+'"]').checked=true;renderModels();showDialog('#models-dialog');}
function renderModels() {
  const mixed=$('[name="model-mode"]:checked')?.value==='mixed';$('#model-rows').replaceChildren();
  for(const [index,role] of roleNames.entries()) {
    const row=element('div','model-row'),label=element('div','model-role'),copy=element('span','model-role-copy');
    copy.append(element('span','',councilRoles[role].name),element('small','',councilRoles[role].purpose));label.append(rolePortrait(role),copy);
    const provider=element('select'),model=element('input');model.setAttribute('aria-label',role+' model');provider.setAttribute('aria-label',role+' provider');
    prepareProviderSelect(provider);for(const choice of state.setup.providers.filter(item=>item.enabled))providerOption(provider,choice);
    const saved=currentSession()?.overrides?.[role]||state.setup.role_statuses.find(item=>item.role===role)||{};
    provider.value=saved.provider||state.setup.provider;model.value=saved.model||providerChoice()?.test_model||'';
    provider.onchange=()=>{
      const choice=state.setup.providers.find(item=>item.id===provider.value);model.value=choice?.test_model||choice?.models?.[0]?.id||'';
      if(!mixed)$('#model-rows').querySelectorAll('.model-row').forEach(other=>{other.querySelector('select').value=provider.value;other.querySelector('input').value=model.value;refreshModelPicker(other.querySelector('input'));});
      else refreshModelPicker(model);
    };
    model.oninput=()=>{if(!mixed)$('#model-rows').querySelectorAll('input').forEach(other=>{if(other!==model){other.value=model.value;refreshModelPicker(other);}});};
    row.dataset.role=role;row.append(label,provider,model);$('#model-rows').append(row);
    if(!mixed&&index>0){provider.value=$('#model-rows select').value;model.value=$('#model-rows input').value;}
    attachModelPicker(model,()=>state.setup.providers.find(item=>item.id===provider.value));
  }
}
async function recoverTask(){const run=latestRun();if(!run?.task_id)return;const core=await api('/api/tasks/'+encodeURIComponent(run.task_id));const accepted=await confirmChoice('Review before resuming','Completed steps are retained. Inspect any external actions before retrying. Resume uses the current saved configuration.','I checked the effects — resume');if(accepted)await runTask({id:run.task_id,prompt:core.data?.task||run.data.prompt,effort:run.data.effort||'auto',ack:true});}
async function addAttachments(items){if(!state.selected)await newTask();const list=state.attachments.get(state.selected)||[];for(const item of items){if(list.length>=5)throw new Error('Use up to five attachments per message.');const uploaded=await api('/api/desktop/attachments',item);if(uploaded.type.startsWith('audio/')){toast('Transcribe audio in Capabilities → Media, then use the text in your task.');continue;}list.push(uploaded);}state.attachments.set(state.selected,list);await patchSession({attachment_draft:list.map(item=>item.id)});renderAttachments();}
function renderAttachments(){$('#attachment-list').replaceChildren();for(const item of state.attachments.get(state.selected)||[]){const chip=element('span','attachment-chip',item.name),remove=element('button','','×');remove.setAttribute('aria-label','Remove '+item.name);action(remove,async()=>{const list=state.attachments.get(state.selected).filter(value=>value.id!==item.id);state.attachments.set(state.selected,list);await patchSession({attachment_draft:list.map(value=>value.id)});renderAttachments();});chip.append(remove);$('#attachment-list').append(chip);}}
function bind() {
  bindSystem();bindNavigation();bindSync();bindOperations();bindJourney();bindProjectOverview();bindDeliveryChecks();
  action($('#connection-state'),openConnectionPanel);action($('#connection-panel-close'),closeConnectionPanel);
  $('#connection-panel').addEventListener('toggle',event=>{$('#connection-state').setAttribute('aria-expanded',String(event.newState==='open'));});
  action($('#connection-configure'),async()=>{closeConnectionPanel();await openConnections();});
  action($('#connection-choose'),async()=>{closeConnectionPanel();await connectWorkspace();});
  action($('#connection-reconnect'),async()=>{try{await reconnectService();}catch(error){state.serviceLost=true;syncToolbar();renderConnectionPanel('failed',null,errorText(error));}});
  document.querySelectorAll('[data-close]').forEach(button=>{button.onclick=()=>button.closest('dialog').close();});
  document.querySelectorAll('[data-view]').forEach(button=>{const mark=button.querySelector('[data-nav-icon]');if(mark)mark.replaceChildren(desktopIcon(mark.dataset.navIcon));button.dataset.tooltip=button.textContent.trim();action(button,()=>setView(button.dataset.view));});
  document.querySelectorAll('[data-tab]').forEach(button=>{button.onclick=()=>setTab(button.dataset.tab);});
  $('.council-chevron').replaceChildren(desktopIcon('chevron'));
  action($('#council-activity'),()=>{setTab('activity');$('#activity-tab').focus();});
  const openProjectFiles=()=>state.info?.workspace?setView('files'):connectWorkspace();
  action($('#new-task'),newTask);action($('#project-open'),connectWorkspace);action($('#project-name'),openProjectFiles);action($('#welcome-workspace'),connectWorkspace);
  action($('#workspace-folder'),openProjectFiles);action($('#workspace-card-files'),openProjectFiles);
  action($('#project-retry'),connectWorkspace);action($('#project-feedback-close'),()=>{$('#project-feedback').hidden=true;});action($('#welcome-task'),newTask);
  native.onWorkspaceStatus?.(value=>{state.projectTarget=value.path;if(value.phase==='opening'){projectFeedback('opening','Opening project…',value.path,'Opening your folder and loading saved tasks. This can take a few seconds.');$('#connection-state').textContent='Opening project…';}if(value.phase==='error'){workspaceUI();projectFailure(value.message);}});
  attachModelPicker($('#test-model'),providerChoice);
  action($('#welcome-connections'),openConnections);action($('#connections-open'),openConnections);action($('#welcome-remote'),()=>showDialog('#remote-dialog'));
  action($('#run'),()=>runTask());$('#mode').onchange=()=>{renderCouncilMode();patchSession({mode:$('#mode').value}).catch(error=>toast(errorText(error)));};
  action($('#mode-trigger'),openCouncilMenu);$('#mode-trigger .mode-chevron').append(desktopIcon('chevron'));
  for(const [mode,name,description,icon] of councilModes){const button=element('button','mode-option');button.dataset.mode=mode;button.setAttribute('role','menuitemradio');button.append(desktopIcon(icon));const text=element('span');text.append(element('strong','',name),element('small','',description));button.append(text);action(button,async()=>{await chooseCouncilMode(mode);$('#mode-trigger').focus({preventScroll:true});});$('#mode-menu').append(button);}
  $('#mode-menu').addEventListener('toggle',event=>{$('#mode-trigger').setAttribute('aria-expanded',String(event.newState==='open'));});
  $('#mode-menu').onkeydown=event=>{const items=[...$('#mode-menu').querySelectorAll('[data-mode]')],current=items.indexOf(document.activeElement);let next;if(event.key==='ArrowDown')next=(current+1)%items.length;if(event.key==='ArrowUp')next=(current-1+items.length)%items.length;if(event.key==='Home')next=0;if(event.key==='End')next=items.length-1;if(next!==undefined){event.preventDefault();items[next].focus();}};
  document.querySelectorAll('[data-council]').forEach(button=>{button.dataset.tooltip=button.getAttribute('aria-label');button.querySelector('img').replaceWith(rolePortrait(button.dataset.council));button.append(element('small','council-purpose',councilRoles[button.dataset.council].purpose));action(button,()=>chooseCouncilMode(button.dataset.mode));});
  document.querySelectorAll('[data-starter-icon]').forEach(mark=>mark.append(desktopIcon(mark.dataset.starterIcon)));
  document.querySelectorAll('[data-starter]').forEach(button=>action(button,()=>useTaskStarter(button.dataset.starter)));renderCouncilMode();
  desktopComposer.bind();
  $('#prompt').oninput=()=>{updateComposerState();const id=state.selected;state.edits.set(id,(state.edits.get(id)||0)+1);state.dirty.add(id);try{localStorage.setItem('pantheon-draft:'+state.info.workspace.workspace+':'+id,JSON.stringify({value:$('#prompt').value,updated:Date.now()}));}catch{}$('#draft-state').textContent='Unsaved';clearTimeout(state.draftTimer);const draft=$('#prompt').value;state.draftTimer=setTimeout(()=>patchSession({draft},id).catch(error=>toast(errorText(error))),450);};
  $('#file-editor').oninput=()=>{state.edits.set(state.selected,(state.edits.get(state.selected)||0)+1);state.dirty.add(state.selected);clearTimeout(state.editorTimer);const id=state.selected,draft={...state.file,content:$('#file-editor').value};state.editorTimer=setTimeout(()=>patchSession({editor_draft:draft},id).catch(error=>toast(errorText(error))),600);};
  action($('#older-messages'),async()=>{const older=await api('/api/desktop/sessions/'+state.selected+'?before='+state.detail.message_start);state.detail.messages=[...older.messages,...state.detail.messages];state.detail.message_start=older.message_start;renderMessages();});
  action($('#models-open'),()=>$('#mode').value==='role:iris'?openIrisSettings():openModels());action($('#models-edit'),openModels);action($('#assign-open'),async()=>{closeDialog('#connections-dialog');await openModels();});
  document.querySelectorAll('[name="model-mode"]').forEach(input=>{input.onchange=renderModels;});
  action($('#model-plans-open'),openModelPlans);
  action($('#save-models'),async()=>{const overrides={};$('#model-rows').querySelectorAll('.model-row').forEach(row=>{overrides[row.dataset.role]={provider:row.querySelector('select').value,model:row.querySelector('input').value.trim()};});await patchSession({overrides});closeDialog('#models-dialog');renderRoles();finishSetup('Task models saved','These model assignments apply to this conversation only. Other tasks and future-task defaults are unchanged.',currentSession()?.title||'Current task');});
  action($('#change-api-key'),()=>{state.keyEditing=true;$('#api-key').value='';renderSavedKey();syncConnectionFlow();$('#api-key').focus();});
  action($('#cancel-key-change'),()=>{$('#api-key').value='';state.keyEditing=false;renderSavedKey();connectionEdited(true);$('#change-api-key').focus();});
  action($('#finish-connection'),()=>{if(!state.connectionDirty&&!state.connectionOperation)finishSetup('Connection saved','Your connection is stored. You can change it later in Models & connections. Role assignments are unchanged.',connectionCaption(connectionBody()));});
  action($('#setup-complete-dismiss'),hideSetupCompletion);
  action($('#setup-complete-another'),async()=>{await openConnections();const next=state.setup.providers.find(provider=>!provider.connection_saved);if(next){$('#provider').value=next.id;fillProvider();}$('#provider').focus();});
  $('#provider').onchange=fillProvider;
  for(const id of ['#base-url','#test-model','#api-key'])$(id).oninput=()=>connectionEdited(true);
  for(const id of ['#credential-storage','#streaming'])$(id).onchange=()=>connectionEdited(false);
  $('#connection-form').onsubmit=event=>{event.preventDefault();saveConnection().catch(error=>connectionStatus('#connection-message','error','Connection could not be saved',errorText(error)));};
  action($('#test-api'),testConnection);
  action($('#refresh-models'),refreshConnectionModels);
  action($('#use-provider'),useProviderDefaults);
  action($('#manage-connection'),manageConnection);
  action($('#task-menu'),()=>taskActions());action($('#new-window'),()=>openTaskWindow());
  action($('#inspector-toggle'),()=>showInspector($('#inspector-toggle').getAttribute('aria-pressed')!=='true'));action($('#inspector-close'),()=>showInspector(false));
  action($('#theme-toggle'),async()=>{state.info.preferences=await native.preferences({theme:$('.app').dataset.theme==='light'?'dark':'light'});applyPreferences(state.info.preferences);});
  action($('#layout-toggle'),toggleLayout);
  action($('#terminal-toggle'),()=>showTerminal($('#terminal-drawer').hidden));action($('#terminal-close'),()=>showTerminal(false));action($('#terminal-stop'),()=>native.stopTerminal());
  let terminalBuffer='';native.onTerminal(value=>{if(value.text){terminalBuffer+=value.text;while(terminalBuffer.includes('\n\n')){const i=terminalBuffer.indexOf('\n\n'),block=terminalBuffer.slice(0,i);terminalBuffer=terminalBuffer.slice(i+2);const line=block.split('\n').find(line=>line.startsWith('data: '));if(line){try{const data=JSON.parse(line.slice(6));$('#terminal-output').textContent+=(data.text||data.output||data.message||data.error||JSON.stringify(data))+'\n';}catch{}}}}if(value.error)$('#terminal-output').textContent+=value.error+'\n';if($('#terminal-output').textContent.length>200000)$('#terminal-output').textContent=$('#terminal-output').textContent.slice(-200000);$('#terminal-output').scrollTop=$('#terminal-output').scrollHeight;});
  $('#terminal-form').onsubmit=event=>{event.preventDefault();native.terminal({command:$('#terminal-command').value}).catch(error=>toast(errorText(error)));};
  action($('#attach'),async()=>addAttachments(await native.pickFiles()));
  action($('#reveal-project'),()=>native.reveal(''));action($('#context-reveal'),()=>native.reveal(''));action($('#reload-file'),()=>state.file?openFile(state.file.path):Promise.resolve());
  action($('#file-history'),()=>state.file?openFileHistory(state.file.path):toast('Choose a text file first.'));
  action($('#prepare-file'),async()=>{if(state.file)await prepareReview({path:state.file.path,content:$('#file-editor').value,expected_hash:state.file.hash});});
  action($('#review-accept'),async()=>{if(!state.activeReview)return;const review=state.activeReview,value=await api('/api/desktop/reviews/'+review.id+'/accept',{});$('#review-state').textContent='Saved to '+value.path;$('#review-state').dataset.state='success';state.activeReview=null;$('#review-accept').disabled=true;if(state.file?.path===value.path){const fresh=await api('/api/desktop/file?path='+encodeURIComponent(value.path));state.file.hash=fresh.hash;if($('#file-editor').value===review.editor_content_before)$('#file-editor').value=fresh.content;await patchSession({editor_draft:{...state.file,content:$('#file-editor').value}});}toast(value.project_state_warning?'File saved. '+value.project_state_warning:'Reviewed changes saved and registered in Project overview.');refreshProjectOverview();});
  action($('#review-reject'),async()=>{if(state.activeReview)await api('/api/desktop/reviews/'+state.activeReview.id+'/reject',{});state.activeReview=null;$('#review-state').textContent='Changes not applied.';$('#review-state').dataset.state='neutral';$('#review-accept').disabled=true;});
  action($('#export-archive'),async()=>{if(latestRun()?.task_id)await native.exportArchive(latestRun().task_id);});action($('#usage-open'),openUsage);action($('#resume-open'),recoverTask);action($('#task-recover'),recoverTask);
  for(const [id,approved] of [['allow-approval',true],['deny-approval',false]])action($('#'+id),async()=>{const id=$('#approval-dialog').dataset.approvalId;try{await api('/api/mcp/approvals/'+id,{approved});}finally{state.approvals.delete(id);closeDialog('#approval-dialog');}});
  $('#schedule-form').onsubmit=event=>{event.preventDefault();(async()=>{await api('/api/chronos/jobs',{text:$('#schedule-text').value});$('#schedule-text').value='';await loadSchedules();})().catch(error=>toast(errorText(error)));};
  document.querySelectorAll('[data-cap]').forEach(button=>action(button,()=>loadCapability(button.dataset.cap)));
  $('#task-filter').oninput=()=>renderMissions().catch(error=>toast(errorText(error)));$('#task-status').onchange=()=>renderMissions().catch(error=>toast(errorText(error)));
  $('#artifact-query').oninput=()=>loadArtifacts().catch(error=>toast(errorText(error)));$('#artifact-kind').onchange=()=>loadArtifacts().catch(error=>toast(errorText(error)));
  const syncRanges=()=>{$('#font-size-value').textContent=$('#font-size').value+' px';$('#panel-width-value').textContent=$('#panel-width').value+' px';};$('#font-size').oninput=syncRanges;$('#panel-width').oninput=syncRanges;
  action($('#palette-open'),openPalette);action($('#search-tasks'),openPalette);  action($('#settings-open'),async()=>{const preferences=await native.preferences();$('#theme-preference').value=preferences.theme;$('#font-size').value=preferences.fontSize;$('#panel-width').value=preferences.panelWidth;for(const id of ['notifications','background','global-shortcut'])$('#'+id).checked=preferences[id==='global-shortcut'?'globalShortcut':id];syncRanges();$('#preferences-feedback').hidden=true;showDialog('#settings-dialog');});
  $('#preferences-form').onsubmit=event=>{event.preventDefault();const button=$('#preferences-form button.primary');if(button.disabled)return;button.disabled=true;button.textContent='Saving…';(async()=>{try{const value=await native.preferences({theme:$('#theme-preference').value,fontSize:Number($('#font-size').value),panelWidth:Number($('#panel-width').value),notifications:$('#notifications').checked,background:$('#background').checked,globalShortcut:$('#global-shortcut').checked});state.info.preferences=value;applyPreferences(value);closeDialog('#settings-dialog');toast('Preferences saved.');}catch(error){$('#preferences-feedback').textContent=errorText(error);$('#preferences-feedback').hidden=false;}finally{button.disabled=false;button.textContent='Save preferences';}})();};
  action($('#service-open'),showService);
  $('#remote-form').onsubmit=event=>{event.preventDefault();(async()=>{await flushDrafts();const value=await native.connectRemote({url:$('#remote-url').value,username:$('#remote-user').value,password:$('#remote-password').value,remember:$('#remote-remember').checked});$('#remote-password').value='';closeDialog('#remote-dialog');await adoptWorkspace(value);})().catch(error=>{$('#remote-error').textContent=errorText(error);$('#remote-password').value='';});};
  native.onCommand(command=>{(async()=>{if(command==='connection-lost'){state.serviceLost=true;syncToolbar();if($('#connection-panel').matches(':popover-open'))renderConnectionPanel('failed',null,'The service connection was lost. Reconnect to refresh saved results.');notice('The core is unavailable. Saved tasks will not be resent. Open Service and updates to reconnect.');}if(command==='new')await newTask();if(command==='new-window')await openTaskWindow();if(command==='workspace')await connectWorkspace();if(command==='palette')openPalette();if(command==='help')openHelp();if(command==='focus')$('#prompt').focus();if(command==='sync-ready'){state.info=await native.info();applySyncStatus(state.info.sync);await refresh();if(state.selected&&!currentSession()&&!state.dirty.has(state.selected)){state.selected='';state.detail=null;$('#prompt').value='';await refresh();}}if(command==='maintenance-ready'){state.info=await native.info();state.setup=null;state.serviceLost=false;workspaceUI();await refresh();}if(command==='workspace-ready')await adoptWorkspace(await native.info());if(command==='workspace-restored'){for(const id of ['#connections-dialog','#models-dialog','#info-dialog','#text-dialog','#approval-dialog','#palette'])closeDialog(id);state.info=await native.info();resetWorkspace();workspaceUI();await refresh();notice('Workspace restored. Pending tasks, messages and approvals remain stopped.');}if(command==='preferences'){state.info.preferences=await native.preferences();applyPreferences(state.info.preferences);}if(command==='updates')await showService();})().catch(error=>toast(errorText(error)));});
  window.addEventListener('resize',resizeComposer);
  document.addEventListener('keydown',event=>{if(event.isComposing||event.keyCode===229)return;const mod=event.metaKey||event.ctrlKey;if(mod&&event.key.toLowerCase()==='k'){event.preventDefault();openPalette();}if(mod&&event.key.toLowerCase()==='n'){event.preventDefault();newTask().catch(error=>toast(errorText(error)));}if(mod&&event.key==='Enter'&&event.target===$('#prompt')){event.preventDefault();runTask().catch(error=>toast(errorText(error)));}});
  $('#content-tabs').addEventListener('keydown',event=>{const tabs=[...$('#content-tabs').querySelectorAll('[role=tab]')],index=tabs.indexOf(event.target);if(index<0||!['ArrowLeft','ArrowRight'].includes(event.key))return;event.preventDefault();const button=tabs[(index+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length];setTab(button.dataset.tab);button.focus();});
  document.addEventListener('dragover',event=>{if(event.dataTransfer.types.includes('Files')){event.preventDefault();$('.app').classList.add('drag-target');}});document.addEventListener('dragleave',event=>{if(!event.relatedTarget)$('.app').classList.remove('drag-target');});
  document.addEventListener('drop',async event=>{if(native.onDrop)return;event.preventDefault();$('.app').classList.remove('drag-target');try{const items=[];for(const file of [...event.dataTransfer.files].slice(0,5)){if(!file.size)continue;if(file.size>20*1024*1024)throw new Error('File exceeds 20 MB');const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,i+32768));items.push({name:file.name,data:btoa(binary)});}if(items.length)await addAttachments(items);}catch(error){toast(errorText(error));}});
}
async function showService(){await openSystemDialog();}
async function boot(){if(!native){showWelcome();$('#startup-error').textContent='This interface needs the native Pantheon app. The browser prototype remains in docs/desktop.';return;}state.info=await native.info();applySyncStatus(state.info.sync);applyPreferences(state.info.preferences);workspaceUI();bind();native.onDrop?.(value=>{(async()=>{if(value.error)throw new Error(value.error);if(value.info)await adoptWorkspace(value.info);if(value.files?.length)await addAttachments(value.files);})().catch(error=>{if($('#project-feedback').dataset.phase==='opening')projectFailure(error);else toast(errorText(error));});});native.onUpdate?.(value=>{if(value.available&&(!value.phase||value.phase==='available')){notice('Pantheon '+value.latest+' is available. Open Service and updates to download it.');$('#service-open').dataset.tooltip='Update available: '+value.latest;}});if(state.info.workspace)await adoptWorkspace(state.info);setInterval(tick,1800);setInterval(async()=>{if(!state.info?.workspace&&!state.projectOpening){state.info=await native.info();workspaceUI();if(state.info.workspace)await adoptWorkspace(state.info);}},1500);}
const desktopComposer = createDesktopComposer();
boot().catch(error=>{$('#startup-error').textContent=errorText(error);showWelcome();});
