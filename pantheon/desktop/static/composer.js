'use strict';

// Reuse only the current conversation. Never search another task or the memory store.
function localDraftSuffix(draft, messages) {
  const prefix = draft.trimStart().toLowerCase();
  if (prefix.trim().length < 2 || prefix.length > 160) return '';
  const recent = messages.slice(-12).reverse();
  for (const role of ['user','assistant']) {
    for (const message of recent) {
      if (message.role !== role) continue;
      const lines = message.text.slice(-2400).split(/[\r\n]+/);
      for (const line of lines) {
        const text = line.trim();
        const index = text.toLowerCase().indexOf(prefix);
        if (index < 0 || (index && /[a-z0-9_]/i.test(text[index-1]))) continue;
        const rest = text.slice(index + prefix.length).split(/(?<=[。！？]|[.!?] )/)[0].slice(0,100);
        if (rest.trim()) return rest;
      }
    }
  }
  return '';
}

function createDesktopComposer() {
  let choices = [], index = 0, composing = false, timer, revision = 0, prediction;
  let preference = 'local', selection, busy = false, lastCall = 0;
  const input = () => $('#prompt');
  const list = () => $('#slash-list');
  const path = () => '/api/desktop/sessions/' + encodeURIComponent(state.selected) + '/completion';
  const capability = name => {state.cap = name; setView('capabilities');};
  const inTask = () => state.selected && !$('#composer').hidden && !state.projectOpening;
  const atEnd = () => input().selectionStart === input().value.length && input().selectionEnd === input().value.length;
  const effort = () => $('#thinking-level').disabled ? 'auto' : $('#thinking-level').value;
  const commandPattern = /^\/[a-z-]*$/i;
  function dismiss() {
    revision++;
    clearTimeout(timer);
    choices = [];
    prediction = null;
    if (list().matches(':popover-open')) list().hidePopover();
    input().removeAttribute('aria-activedescendant');
    $('#slash-open').setAttribute('aria-expanded','false');
    for (const id of ['#completion-ghost','#completion-hint']) {
      $(id).hidden = true;
      $(id).replaceChildren();
    }
  }
  function reset() {
    dismiss();
    voiceDraft.cancel();
    composing=false;
    preference = 'local';
    selection = null;
    $('#thinking-level').value = 'auto';
    $('#slash-open').classList.remove('predicting');
  }
  async function plugins() {
    if (state.offline) throw new Error('Reconnect to manage plugins.');
    const session = state.selected, epoch = state.epoch;
    const [tools, prompts] = await Promise.all([api('/api/mcp/servers'),api('/api/plugins')]);
    if (state.selected !== session || epoch !== state.epoch) return;
    const body = element('div','composer-plugins');
    function link(label,callback) {
      const button = element('button','',label);
      action(button,async()=>{
        // Let the previous close event finish before opening a confirmation in this dialog.
        await new Promise(resolve=>{
          $('#info-dialog').addEventListener('close',resolve,{once:true});
          closeDialog('#info-dialog');
        });
        if (state.epoch===epoch && state.selected===session) return callback();
      });
      return button;
    }
    for (const [title,name,data] of [['MCP connections','mcp/servers',tools],['Prompt plugins','plugins',prompts]]) {
      const mcp = name === 'mcp/servers';
      const panel = element('section');
      panel.append(element('strong','',title),element('p','',mcp ?
        'Connect a trusted local program or remote HTTP server. Inspect its tools and review permissions before use.' :
        'Add reusable instructions for selected roles. These plugins do not run programs.'));
      if (mcp && !data.available) panel.append(element('small','','MCP runtime unavailable on this host.'));
      for (const item of data.items || []) {
        const row = element('div','plugin-row');
        const status = item.enabled === false ? 'Disabled' : !mcp ? 'Enabled' :
          !item.credentials_ready ? 'Check credentials' : item.tools?.length ? item.tools.length+' tools · '+(item.allow_agent_calls?'Requests allowed':'Agent access off') : 'Not inspected';
        row.append(element('span','',item.name),element('small','',status));
        if (mcp) row.append(link('Inspect',async()=>{
          if (!await confirmChoice('Inspect '+item.name+'?', item.transport==='stdio' ?
              'This runs '+item.command+' on the connected host. Only proceed if you trust this program.' :
              'Connect to '+item.url+' using the configured credentials?', 'Connect and inspect')) return;
          if (state.epoch !== epoch) return;
          await api('/api/mcp/servers/'+encodeURIComponent(item.id)+'/test',{});
          if (state.epoch === epoch) capability(name);
        }));
        if (mcp) row.append(link('Remove',async()=>{
          if (!await confirmChoice('Remove '+item.name+'?',
            'Remove this server and its tool permissions from the workspace? Stored credentials and the server program will remain.', 'Remove server')) return;
          if (state.epoch !== epoch) return;
          await api('/api/mcp/servers/'+encodeURIComponent(item.id),undefined,'DELETE');
          if (state.epoch === epoch) await plugins();
        }));
        panel.append(row);
      }
      const actions = element('div','form-actions');
      actions.append(link('Manage',()=>capability(name)),link(mcp?'Connect server':'Add plugin',()=>{
        capability(name);
        return editCapability(name);
      }));
      panel.append(actions);
      body.append(panel);
    }
    info('Plugins & connections',body);
  }
  function suggestions() {
    const panel = element('div','composer-settings');
    const session = state.selected, epoch = state.epoch;
    panel.append(element('p','','Tab accepts a suggestion. Esc dismisses it. Suggestions never send a message.'));
    for (const [id,label,detail] of [
      ['local','Local','Reuse matching phrases from this conversation on this device.'],
      ['model','Hermes','Predict new wording after you pause. Sends draft text and recent context. Charges may apply.'],
      ['off','Off','Keep Tab for keyboard navigation.']
    ]) {
      const button = element('button','suggestion-choice');
      button.append(element('strong','',label),element('span','',detail));
      button.setAttribute('aria-pressed',String(preference===id));
      action(button,async()=>{
        let model;
        if (id==='model') {
          if (state.offline) throw new Error('Reconnect before enabling predictions.');
          model = await api(path());
          if (!panel.isConnected || !$('#info-dialog').open) return;
          if (!await confirmChoice('Enable predictions in this conversation?',
            model.provider+' · '+model.model+' ('+model.host+') will receive your unsent draft and up to four recent messages after typing pauses. Each prediction can incur charges. Switching tasks turns this off.',
            'Enable predictions')) return;
        } else closeDialog('#info-dialog');
        if (state.selected!==session || epoch!==state.epoch) return;
        preference = id;
        selection = model?.selection;
        $('#slash-open').classList.toggle('predicting',id==='model');
        input().focus();
        update();
      });
      panel.append(button);
    }
    info('Tab suggestions',panel);
  }
  function thinking() {
    const field=$('#thinking-level');
    if (field.disabled) return toast(field.title);
    const body=element('div','composer-settings');
    body.append(element('p','','Auto keeps provider defaults. DeepSeek V4 supports switching thinking off. OpenAI Responses and Gemini use effort levels. Other settings guide the model with instructions. Higher effort may increase cost and time.'));
    const controls=element('div','form-actions');
    for(const option of field.options){
      const button=element('button',option.selected?'primary':'',option.value.toUpperCase());
      action(button,()=>{
        field.value=option.value;
        closeDialog('#info-dialog');
        input().focus();
      });
      controls.append(button);
    }
    body.append(controls);
    info('Thinking effort',body);
  }
  const commands = [
    ['suggest','Tab suggestions · Local, Hermes or off',suggestions],
    ['plugins','Connect plugins and tools',plugins],
    ['think','Choose thinking effort',thinking],
    ['voice','Dictate a draft',voiceDraft.toggle],
    ['read','Read or stop the last reply locally',voiceDraft.readReply],
    ['model','Assign models',openModels],
    ['mcp','Inspect tools and permissions',()=>capability('mcp/servers')],
    ['memory','Review saved memory',()=>capability('memory')],
    ['skills','Manage skills',()=>capability('skills')],
    ['media','Audio, images and file analysis',()=>capability('media')],
    ['connect','Model provider connections',openConnections],
    ['usage','Usage and budgets',()=>$('#usage-open').click()],
    ['new','Start a new task',newTask],
    ['brief','Prepare a task brief',()=>openTaskBrief('build')],
    ...councilModes.map(([mode,label])=>[mode.replace('role:',''),label,()=>chooseCouncilMode(mode)])
  ];
  function highlight(next) {
    index = (next+choices.length)%choices.length;
    Array.from(list().children).forEach((option,i)=>option.setAttribute('aria-selected',String(index===i)));
    const selected = list().children[index];
    input().setAttribute('aria-activedescendant',selected.id);
    selected.scrollIntoView({block:'nearest'});
  }
  function place() {
    if (!list().matches(':popover-open')) return;
    const box = input().getBoundingClientRect();
    const top = box.top > innerHeight - box.bottom;
    Object.assign(list().style,{left:box.left+'px',width:Math.min(box.width,415)+'px',
      maxHeight:Math.min(300,(top?box.top:innerHeight-box.bottom)-16)+'px',
      top:top?'auto':box.bottom+5+'px',bottom:top?innerHeight-box.top+5+'px':'auto'});
  }
  async function choose(entry) {
    const wasCommand = commandPattern.test(input().value);
    dismiss();
    if (wasCommand) {
      input().value='';
      input().dispatchEvent(new Event('input',{bubbles:true}));
    }
    await entry[2]();
  }
  function menu(query='') {
    dismiss();
    choices = commands.filter(([name])=>name.startsWith(query.toLowerCase()));
    if (!choices.length) return;
    list().replaceChildren();
    for (const [i,entry] of choices.entries()) {
      const option = element('button','slash-command');
      option.type='button';
      option.tabIndex=-1;
      option.id='slash-option-'+i;
      option.setAttribute('role','option');
      option.append(element('strong','','/'+entry[0]),element('span','',entry[1]));
      option.onmousedown=event=>event.preventDefault();
      action(option,()=>choose(entry));
      list().append(option);
    }
    list().showPopover();
    $('#slash-open').setAttribute('aria-expanded','true');
    place();
    highlight(0);
  }
  function suggest(draft,suffix,version) {
    if (!suffix || revision!==version || input().value!==draft || !atEnd() ||
        !inTask() || input()!==document.activeElement || composing) return;
    prediction = {draft,suffix};
    const ghost = $('#completion-ghost'), style = getComputedStyle(input());
    for (const key of ['font','lineHeight','letterSpacing','padding','borderWidth','textIndent','tabSize'])
      ghost.style[key] = style[key];
    Object.assign(ghost.style,{width:input().clientWidth+'px',height:input().clientHeight+'px',
      left:input().offsetLeft+'px',top:input().offsetTop+'px'});
    ghost.replaceChildren(element('span','ghost-prefix',draft),document.createTextNode(suffix));
    ghost.hidden=false;
    ghost.scrollTop=input().scrollTop;
    const hint=$('#completion-hint');
    hint.textContent='Tab to accept · Esc to dismiss';
    hint.hidden=false;
    if (ghost.scrollHeight>ghost.clientHeight+input().scrollTop+2) hint.textContent=suffix+' · Tab';
  }
  function update() {
    dismiss();
    if (!inTask() || composing || !atEnd() || input()!==document.activeElement) return;
    const draft = input().value;
    if (voiceDraft.busy()) return;
    if (commandPattern.test(draft)) return menu(draft.slice(1));
    if (preference==='off' || draft.startsWith('/') || draft.trim().length<2 || draft.length>1500) return;
    const version = revision;
    const suffix = localDraftSuffix(draft,state.detail?.messages||[]);
    if (suffix) return suggest(draft,suffix,version);
    if (['role:mnemosyne','role:themis'].includes($('#mode').value) || preference!=='model' || state.offline || state.sending) return;
    timer = setTimeout(async()=>{
      if (revision!==version || !selection || state.offline || !inTask() || input().value!==draft || input()!==document.activeElement) return;
      if (busy) {timer=setTimeout(update,500);return;}
      lastCall = Date.now();
      busy=true;
      try {
        const result=await api(path(),{draft,selection});
        const space=/[a-z0-9]$/i.test(draft)&&/^[a-z0-9]/i.test(result.suffix)?' ':'';
        suggest(draft,space+result.suffix,version);
      } catch(error) {
        if (version===revision) {
          preference='local';
          $('#slash-open').classList.remove('predicting');
          toast(errorText(error)+' Switched to local suggestions.');
        }
      } finally {busy=false;}
    },Math.max(900,lastCall+4000-Date.now()));
  }
  function intercept() {
    if (voiceDraft.busy()) {toast('Finish dictation before sending.');return true;}
    if ($('#mode').value==='role:mnemosyne' && /^\/(notes|index|pending|extract|decisions|duplicates|archived)$/.test(input().value)) return false;
    if (!commandPattern.test(input().value)) return false;
    const name = input().value.slice(1).toLowerCase();
    const item = commands.find(([key])=>key===name);
    if (item) choose(item).catch(error=>toast(errorText(error)));
    else {input().focus();menu(name);if(!choices.length) toast('Unknown command. Type / for commands.');}
    return true;
  }
  function bind() {
    voiceDraft.bind();
    const field=input();
    field.setAttribute('aria-controls','slash-list');

    action($('#plugins-open'),plugins);
    action($('#slash-open'),()=>{field.focus();menu();});
    field.addEventListener('input',()=>queueMicrotask(update));
    field.addEventListener('compositionstart',()=>{composing=true;dismiss();});
    field.addEventListener('compositionend',()=>{composing=false;update();});
    field.addEventListener('scroll',()=>{$('#completion-ghost').scrollTop=field.scrollTop;});
    field.addEventListener('blur',dismiss);
    field.addEventListener('keydown',event=>{
      if (event.isComposing || composing || event.keyCode===229 || event.altKey || event.shiftKey || event.metaKey || event.ctrlKey) return;
      if (event.key==='Escape') {dismiss();return;}
      if (choices.length && ['ArrowUp','ArrowDown','Tab','Enter'].includes(event.key)) {
        event.preventDefault();
        if (event.key.startsWith('Arrow')) highlight(index+(event.key==='ArrowUp'?-1:1));
        else choose(choices[index]).catch(error=>toast(errorText(error)));
      } else if (prediction && event.key==='Tab' && atEnd() && field.value===prediction.draft) {
        event.preventDefault();
        field.setRangeText(prediction.suffix,field.value.length,field.value.length,'end');
        field.dispatchEvent(new Event('input',{bubbles:true}));
      }
    });
    document.addEventListener('selectionchange',()=>{if(!atEnd())dismiss();});
    window.addEventListener('resize',dismiss);
    window.addEventListener('scroll',place,true);
  }
  return {bind,reset,dismiss,intercept,effort,suggestions,menu,plugins,thinking};
}
