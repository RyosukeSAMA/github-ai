'use strict';
async function refreshUsage(){
  if(state.offline){$('#usage-summary').textContent='Usage is unavailable offline. Reconnect to refresh recorded usage.';return;}
  const run=latestRun();if(!run?.task_id){$('#usage-summary').textContent='No calls recorded for this task.';return;}
  const selected=state.selected;const value=await api('/api/usage/details?task_id='+encodeURIComponent(run.task_id));if(selected!==state.selected)return;
  const calls=value.groups.reduce((n,item)=>n+item.calls,0),unknown=value.groups.some(item=>item.input_tokens===null||item.output_tokens===null),unpriced=value.groups.some(item=>item.unpriced);
  const tokens=value.groups.reduce((n,item)=>n+(item.input_tokens||0)+(item.output_tokens||0),0),cost=value.groups.reduce((n,item)=>n+(item.estimated_usd||0),0);
  const target=$('#usage-summary');target.replaceChildren();if(!calls){target.textContent='No calls recorded for this task.';return;}
  const metrics=element('div','usage-metrics');for(const [number,label] of [[calls.toLocaleString(),calls===1?'Model call':'Model calls'],[tokens.toLocaleString(),unknown?'Reported tokens · incomplete':'Reported tokens']]){const metric=element('div','usage-metric');metric.append(element('strong','',number),element('small','',label));metrics.append(metric);}target.append(metrics,element('div','usage-cost',unpriced?'Cost unknown · provider price is unavailable':'$'+cost.toFixed(4)+' estimated · not a bill'));
}
async function loadResultArtifacts(){
  if(!state.selected||state.tab!=='result')return;
  const selected=state.selected,epoch=state.epoch,run=latestRun()?.id,request=++journey.request;
  if(journey.artifactSession!==selected||journey.artifactRun!==run||journey.artifactEpoch!==epoch)empty($('#result-artifacts'),'Loading this run’s outputs…');
  try{const value=await api('/api/desktop/artifacts');if(request!==journey.request||state.selected!==selected||state.epoch!==epoch||latestRun()?.id!==run)return;
    journey.artifactSession=selected;journey.artifactRun=run;journey.artifactEpoch=epoch;journey.artifacts=value.artifacts;journey.artifactError='';
    $('#result-artifacts').replaceChildren();for(const item of value.artifacts.filter(item=>item.session_id===selected&&item.run_id===run))$('#result-artifacts').append(artifactCard(item));
    if(!$('#result-artifacts').children.length)empty($('#result-artifacts'),'No separate output artifacts are recorded for this run. The council response is above.');renderDelivery();
  }catch(error){if(request!==journey.request||state.selected!==selected||state.epoch!==epoch||latestRun()?.id!==run)return;journey.artifactError=errorText(error);journey.artifactErrorContext={session:selected,run,epoch};renderDelivery();}
}

function formField(form,label,value='',type='text'){
  const wrapper=element('label','field',label),input=element(type==='textarea'?'textarea':'input');if(type!=='textarea')input.type=type;else input.rows=6;input.value=value;wrapper.append(input);form.append(wrapper);return input;
}
function formSelect(form,label,options,value){const wrapper=element('label','field',label),input=element('select');for(const [id,name] of options){const option=element('option','',name);option.value=id;input.append(option);}input.value=value;wrapper.append(input);form.append(wrapper);return input;}
function formCheck(form,label,value=false){const wrapper=element('label','check-label'),input=element('input');input.type='checkbox';input.checked=value;wrapper.append(input,document.createTextNode(label));form.append(wrapper);return input;}
async function editCapability(name,item={}){
  const form=element('form','feature-form');const title=formField(form,'Name',item.name||'');title.required=true;
  const description=name==='mcp/servers'?null:formField(form,'Description',item.description||'');
  const instructions=name==='mcp/servers'?null:formField(form,'Instructions',item.instructions||'','textarea');if(instructions)instructions.required=true;
  const roles=formField(form,'Roles (comma separated; leave blank for all)',(item.roles||[]).join(', '));
  const enabled=formCheck(form,'Enabled',item.enabled!==false);let transport,command,args,url,credentialName,credentialValue,allowAgent;
  if(name==='mcp/servers'){
    form.append(element('p','','A stdio server executes a local program on the connected host. Only add a server you trust. Agent tool calls retain the shared approval policies.'));
    allowAgent=formCheck(form,'Allow agents to request this server’s tools',item.allow_agent_calls);transport=formSelect(form,'Transport',[['stdio','Local program (stdio)'],['streamable_http','Remote HTTP'] ],item.transport||'stdio');
    command=formField(form,'Program',item.command||'');args=formField(form,'Arguments (JSON array)',JSON.stringify(item.args||[]));url=formField(form,'Server URL',item.url||'');
    credentialName=formField(form,'Credential environment name (optional)',item.bearer_token_env_var||item.credential_env_var||'');credentialValue=formField(form,'Credential value (leave blank to keep saved value)','','password');
    const showTransport=()=>{
      const remote=transport.value==='streamable_http';
      command.parentElement.hidden=args.parentElement.hidden=remote;
      url.parentElement.hidden=!remote;
      command.required=!remote;
      url.required=remote;
    };
    transport.onchange=showTransport;
    showTransport();
  }
  const status=element('p','',''),save=element('button','primary','Save '+(name==='mcp/servers'?'server':name.slice(0,-1)));form.append(status,save);
  form.onsubmit=event=>{event.preventDefault();(async()=>{const body={name:title.value,roles:roles.value.split(',').map(x=>x.trim()).filter(Boolean),enabled:enabled.checked};if(instructions)Object.assign(body,{description:description.value,instructions:instructions.value});else Object.assign(body,{transport:transport.value,command:transport.value==='stdio'?command.value:'',args:transport.value==='stdio'?JSON.parse(args.value||'[]'):[],url:transport.value==='streamable_http'?url.value:'',credential_env_var:credentialName.value,credential_value:credentialValue.value,allow_agent_calls:allowAgent.checked,cwd:item.cwd||'',env:item.env||{},headers_env:item.headers_env||{},bearer_token_env_var:transport.value==='streamable_http'?credentialName.value.trim():'',tool_policies:item.tool_policies||{},startup_timeout_seconds:item.startup_timeout_seconds||15,tool_timeout_seconds:item.tool_timeout_seconds||60});await api('/api/'+name+(item.id?'/'+item.id:''),body,item.id?'PUT':'POST');closeDialog('#info-dialog');await loadCapability(name);})().catch(error=>{status.textContent=errorText(error);});};
  info((item.id?'Edit ':'Add ')+(name==='mcp/servers'?'MCP server':name.slice(0,-1)),form);
}
async function editChannel(item){
  const form=element('form','feature-form');form.append(element('p','','Incoming messages need a reachable HTTPS callback on your server. Saving is local; no test message is sent.'));
  const enabled=formCheck(form,'Enable incoming requests',item.enabled),reply=formCheck(form,'Allow replies to approved users and channels',item.auto_reply);
  const users=formField(form,'Allowed user IDs (comma separated)',(item.users||[]).join(',')),channels=formField(form,'Allowed channel IDs (comma separated)',(item.channels||[]).join(','));
  const account=formField(form,'Team / application ID',item.account_id||''),publicKey=item.id==='discord'?formField(form,'Application Ed25519 public key',item.public_key||''):null;
  const secrets={};for(const key of item.id==='telegram'?['bot_token','secret_token']:item.id==='slack'?['bot_token','signing_secret']:[]){secrets[key]=formField(form,key.replaceAll('_',' ')+' (leave blank to keep saved value)','','password');}
  if(item.id==='webhook'){form.replaceChildren(element('p','','Webhooks receive authenticated requests. Enabling generates a token; keep it private.'));const enable=formCheck(form,'Enable webhook',item.enabled),save=element('button','primary','Save webhook');form.append(save);form.onsubmit=event=>{event.preventDefault();api('/api/channels/webhook/config',{enabled:enable.checked}).then(value=>{const panel=element('div');panel.append(element('p','','Endpoint: '+value.endpoint),element('p','','Token is shown only here. Store it privately.'),element('pre','',value.token||'(unchanged)'));info('Webhook saved',panel);}).catch(error=>toast(errorText(error)));};info('Configure webhook',form);return;}
  const status=element('p'),save=element('button','primary','Save connection');form.append(element('small','','Callback: '+item.endpoint),status,save);
  form.onsubmit=event=>{event.preventDefault();const secretValues=Object.fromEntries(Object.entries(secrets).filter(([,input])=>input.value).map(([key,input])=>[key,input.value]));const ids=input=>input.value.split(',').map(x=>x.trim()).filter(Boolean);api('/api/channels/'+item.id+'/config',{config:{enabled:enabled.checked,auto_reply:reply.checked,users:ids(users),channels:ids(channels),account_id:account.value,public_key:publicKey?.value||'',mode:item.mode||'auto'},secrets:secretValues}).then(async()=>{closeDialog('#info-dialog');await loadCapability('channels');}).catch(error=>{status.textContent=errorText(error);});};info('Configure '+item.name,form);
}
function openIrisSettings(){
  state.cap='media';setView('capabilities');
}
const mediaPanels = {
  image: {title:'Iris · Art studio', save:'Save Iris settings', run:'Generate image', endpoint:'generate',
    detail:'Create one image from a prompt. Gemini uses the aspect ratio.'},
  vision: {title:'Images & PDF', save:'Save image & PDF settings', run:'Test with a file', endpoint:'inspect',
    detail:'Summarize a PNG, JPEG, WebP or PDF without starting a chat. Up to 8 MiB.'},
  audio: {title:'Audio transcription', save:'Save audio settings', run:'Choose audio to transcribe', endpoint:'transcribe',
    detail:'Transcribe one WAV, MP3, M4A, MP4 or WebM file with OpenAI. Up to 24 MiB.'},
};
const mediaProviderNames={gemini:'Google Gemini',openai:'OpenAI',anthropic:'Anthropic'};

async function loadMedia(target){
  const root=element('div','media-studio');
  target.append(root);
  const value=await api('/api/media');
  if(!target.contains(root))return;
  if(!value.health?.vision || !value.health?.image || !value.health?.audio || !value.image_choices || !value.vision_defaults){
    root.append(element('p','','Update the Pantheon host to use separate media settings. Your saved models are unchanged.'));
    return;
  }
  const connect=element('button','','Manage provider connections');
  action(connect,openConnections);
  root.append(element('p','','Save each model separately. Chat and media share provider keys, but each model needs its own test. Saving is free.'),connect);
  for(const kind of Object.keys(mediaPanels))root.append(mediaPanel(kind,value));
}

async function refreshMediaConnections(){
  const root=$('#capability-content .media-studio');
  if(!root)return;
  try{
    const data=await api('/api/media');
    if(root.isConnected)for(const card of root.querySelectorAll('.media-panel')){
      card.dispatchEvent(new CustomEvent('media-health',{detail:data}));
    }
  }catch{toast('Reopen Media to refresh connection status.');}
}

function mediaPanel(kind,value){
  const spec=mediaPanels[kind], card=element('section','media-panel');
  card.dataset.media=kind;
  const header=element('div','media-heading'),badge=element('span','health-badge');
  const fields=element('div','media-fields'), mark=element('span');
  header.append(mark,element('h3','',spec.title),badge);
  const saved=element('small','media-saved'), status=element('div','media-notice');
  status.setAttribute('role','status');
  const save=element('button','primary',spec.save),run=element('button','',spec.run+' · paid');
  const controls=element('div','media-controls');
  card.append(header,saved,fields,save,status,element('p','',spec.detail),controls);
  const key=kind+'_model', source=kind+'_provider';
  let baseline=value.settings, health=value.health[kind], busy=false;
  let provider, model, prompt, size;
  if(kind==='image'){
    provider=formSelect(fields,'Iris · Image provider',[['openai','OpenAI'],['gemini','Google Gemini']],baseline.image_provider);
    const image=formSelect(fields,'Image generation model',[],'');
    const custom=formField(fields,'Custom image model ID');
    model=window.irisModelPicker(provider,image,custom,value);
    prompt=formField(controls,'Image prompt','','textarea');
    prompt.rows=2;prompt.maxLength=12000;
    prompt.placeholder='Describe an image to test Iris…';
    size=formSelect(controls,'Image size',[['1024x1024','Square · 1:1'],['1536x1024','Landscape · 3:2'],['1024x1536','Portrait · 2:3']],'1024x1024');
  }else if(kind==='vision'){
    provider=formSelect(fields,'Images / PDF understanding provider',Object.entries(mediaProviderNames),baseline.vision_provider);
    const vision=formField(fields,'Understanding model',baseline.vision_model);
    const drafts={...value.vision_defaults};
    let previous=provider.value;
    provider.onchange=()=>{
      drafts[previous]=vision.value;
      previous=provider.value;
      vision.value=drafts[previous]||'';
    };
    model=()=>vision.value.trim();
  }else{
    const audio=formField(fields,'Transcription model (OpenAI)',baseline.audio_model);
    model=()=>audio.value.trim();
  }
  controls.append(run);
  const choice=()=>({provider:provider?.value||'openai',model:model()});
  const dirty=()=>model()!==baseline[key] || (provider && provider.value!==baseline[source]);
  function notice(message='',tone=''){
    status.textContent=message;
    status.dataset.tone=tone;
  }
  function render(){
    const changed=dirty(), active=baseline[source]||'openai';
    const labels={missing:'Key needed',disabled:'Disabled',unsupported:'Unsupported endpoint',untested:'Not tested',failed:'Test failed',expired:'Test expired',verified:'Verified'};
    mark.replaceChildren(providerMark(choice().provider));
    badge.dataset.state=changed?'untested':health.state;
    badge.textContent=changed?'Unsaved':labels[health.state]||'Not tested';
    saved.textContent='Saved · '+mediaProviderNames[active]+' · '+baseline[key]+
      (health.checked_at?' · Checked '+new Date(health.checked_at*1000).toLocaleString():'');
    const blocked=['missing','disabled','unsupported'].includes(health.state);
    save.disabled=busy||!changed||!model();
    run.disabled=busy||!!changed||blocked;
    for(const field of card.querySelectorAll('input,select,textarea'))field.disabled=busy||field.parentElement.hidden;
    if(busy)return;
    if(changed)notice(model()?'Save these changes before testing.':'Enter a model ID before saving.');
    else if(blocked)notice(health.state==='unsupported'?'Use the Google Gemini endpoint for file analysis.':'Set up and enable '+mediaProviderNames[active]+' in provider connections to test this model.');
    else notice();
  }
  card.addEventListener('media-health',({detail})=>{
    if(busy)return;
    baseline=detail.settings;
    health=detail.health[kind];
    render();
  });
  fields.addEventListener('input',event=>{if(event.target.tagName!=='SELECT')render();});
  fields.addEventListener('change',render);
  action(save,async()=>{
    if(busy || !dirty() || !model())return;
    const changes={[key]:model()};
    if(provider)changes[source]=provider.value;
    busy=true;render();notice('Saving settings…');
    try{
      const data=await api('/api/media/settings',changes);
      baseline=data.settings;health=data.health[kind];
    }catch(error){
      busy=false;render();notice('Could not save. '+errorText(error),'error');return;
    }
    busy=false;render();
    notice('Saved '+baseline[key]+'. '+(status.textContent||'Other media and chat models are unchanged.'),'success');
    if(kind==='image')await refreshSetup();
  });
  action(run,async()=>{
    if(busy||dirty()||run.disabled)return;
    const body=choice();
    if(prompt && !prompt.value.trim()){
      notice('Describe the image you want to create.','error');prompt.focus();return;
    }
    busy=true;render();
    let result,problem,refreshFailed=false;
    try{
      const file=prompt?null:(await native.pickFiles(kind==='vision'?'inspection':'audio'))[0];
      if(!prompt&&!file)return;
      const content=file?'the file “'+file.name+'”':'your image prompt';
      if(!await confirmChoice(spec.run+'?', 'Send '+content+' to '+mediaProviderNames[body.provider]+' · '+body.model+'? This uses your shared budget and may incur charges. No chat will be started.','Confirm paid request'))return;
      if(!card.isConnected||state.view!=='capabilities')return;
      notice('Testing '+body.model+'…');
      if(file)body.id=(await api('/api/desktop/attachments',file)).id;
      else Object.assign(body,{prompt:prompt.value.trim(),size:size.value});
      result=await api('/api/media/'+spec.endpoint,body);
    }catch(error){
      problem=errorText(error);
    }finally{
      if(result||problem){
        try{
          const data=await api('/api/media');
          baseline=data.settings;health=data.health[kind];
        }catch{refreshFailed=true;health={state:'untested'};}
      }
      busy=false;render();
    }
    if(!card.isConnected||state.view!=='capabilities')return;
    const hint=refreshFailed?' Reopen Media to refresh status.':dirty()?' Settings changed. Review the saved model.':'';
    if(problem){notice(problem+hint,'error');return;}
    notice('Test passed · '+body.model+'.'+hint,'success');
    if(kind==='image')await showMediaOutput(result);
    else showMediaText(kind,result.text);
  });
  render();
  return card;
}

function showMediaText(kind,text){
  const panel=element('div');
  panel.append(element('div','media-output',text));
  if(kind==='audio'){
    const insert=element('button','primary','Use in task draft');
    action(insert,async()=>{
      if(!state.selected)await newTask();
      $('#prompt').value=text;await patchSession({draft:text});
      closeDialog('#info-dialog');setView('work');
    });
    panel.append(insert);
  }
  info(kind==='vision'?'File summary':'Transcription',panel);
}

async function showMediaOutput(item){const panel=element('div');if(item.type.startsWith('image/')){const image=element('img','generated-media');image.alt='Generated image';image.src=await native.mediaFile(item.id,false);panel.append(image);}const save=element('button','primary','Save output…');action(save,()=>native.mediaFile(item.id,true));panel.append(save);info('Generated output',panel);}

async function resolveDraftConflict(id){
  clearTimeout(state.draftTimer);clearTimeout(state.editorTimer);await state.patchQueue;
  const latest=await api('/api/desktop/sessions/'+id);const local=id===state.selected?{draft:$('#prompt').value,editor_draft:state.file?{...state.file,content:$('#file-editor').value}:latest.editor_draft}:{draft:currentSession()?.draft||''};
  const panel=element('div');panel.append(element('p','','Another window changed this task. Review both drafts before choosing.'),element('h3','','Saved draft'),element('pre','',latest.draft||'(empty)'),element('h3','','Your local draft'),element('pre','',local.draft||'(empty)'));
  if(local.editor_draft?.content!==latest.editor_draft?.content)panel.append(element('p','','The editor draft also differs. Keeping your draft will replace the saved editor draft; project files remain unchanged.'));
  const keep=element('button','primary','Keep my draft'),reload=element('button','','Load saved draft');
  action(keep,async()=>{const index=state.sessions.findIndex(item=>item.id===id);if(index>=0)state.sessions[index]=latest;if(id===state.selected)state.detail=latest;await patchSession(local,id);notice('');closeDialog('#info-dialog');});
  action(reload,async()=>{state.dirty.delete(id);if(id===state.selected){state.detail=latest;$('#prompt').value=latest.draft||'';if(latest.editor_draft?.path){state.file={path:latest.editor_draft.path,hash:latest.editor_draft.hash};$('#file-editor').value=latest.editor_draft.content;}}try{localStorage.removeItem('pantheon-draft:'+state.info.workspace.workspace+':'+id);}catch{}notice('');closeDialog('#info-dialog');await refresh();});
  panel.append(keep,reload);info('Resolve draft conflict',panel);
}

async function manageConnection(){
  const provider=providerChoice(),refs=await api('/api/connections/'+provider.id+'/references'),panel=element('div');
  panel.append(element('p','','Saved roles: '+(refs.saved_roles.join(', ')||'none')),element('p','','Conversations using this provider: '+refs.chats.length),element('p','','Media references: '+(refs.media.join(', ')||'none')),element('p','','Assignments are kept. Disabled or removed connections cannot run until configured again.'));
  const erase=formCheck(panel,'Also delete the saved API key when removing',false),toggle=element('button','',provider.enabled?'Disable connection':'Enable connection'),remove=element('button','','Remove saved connection');
  const change=async actionName=>{state.setup=await api('/api/connections/'+provider.id+'/manage',{action:actionName,acknowledge_references:true,delete_saved_key:actionName==='remove'&&erase.checked});closeDialog('#info-dialog');renderConnectionSummary();fillProvider();await refreshMediaConnections();};
  action(toggle,()=>change(provider.enabled?'disable':'enable'));action(remove,()=>change('remove'));panel.append(toggle,remove);info('Manage '+provider.label,panel);
}
async function editToolPolicies(item){
  const panel=element('div');panel.append(element('p','','Choose which tools agents may request. Ask requires a separate approval during execution.'));
  for(const tool of item.tools||[]){const policy=item.tool_policies?.[tool.name]||{},form=element('form','feature-form');form.append(element('strong','',tool.name));const enabled=formCheck(form,'Enabled',policy.enabled!==false),roles=formField(form,'Roles (comma separated)',(policy.roles||item.roles||[]).join(', ')),approval=formSelect(form,'Approval',[['ask','Ask every time'],['auto','Allow automatically']],policy.approval||'ask'),save=element('button','','Save tool policy'),status=element('p');form.append(save,status);form.onsubmit=event=>{event.preventDefault();api('/api/mcp/servers/'+item.id+'/tools/'+encodeURIComponent(tool.name)+'/policy',{enabled:enabled.checked,roles:roles.value.split(',').map(x=>x.trim()).filter(Boolean),approval:approval.value},'PUT').then(()=>{status.textContent='Policy saved.';}).catch(error=>{status.textContent=errorText(error);});};panel.append(form);}
  if(!item.tools?.length)panel.append(element('p','','Inspect the server first to discover tools.'));info('Tool policies',panel);
}
