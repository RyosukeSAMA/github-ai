'use strict';
const {app, systemPreferences, BrowserWindow, ipcMain, dialog, protocol, net, Menu, Tray, nativeImage, Notification, globalShortcut, shell, safeStorage, clipboard, nativeTheme} = require('electron');
const fs = require('node:fs/promises');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {Backend,remoteURL:remoteURLForCache} = require('./backend.cjs');
const {randomUUID} = require('node:crypto');
const {UpdateManager} = require('./updates.cjs');
const {prepareRestart, verifyCandidate, flushDrafts, installationKind} = require('./restart.cjs');
const {MaintenanceManager} = require('./maintenance.cjs');
const {diagnosticSummary}=require('./diagnostics.cjs');
const {OfflineWorkspace,identityKey,offlineList}=require('./offline.cjs');
const {Operations}=require('./operations.cjs');
if (process.env.PANTHEON_DESKTOP_USER_DATA) app.setPath('userData', path.resolve(process.env.PANTHEON_DESKTOP_USER_DATA));
protocol.registerSchemesAsPrivileged([{scheme:'pantheon', privileges:{standard:true,secure:true,supportFetchAPI:true}}]);
const windows = new Map(), backends = new Map();
let preferences = {theme:'system', layout:'professional', fontSize:14, panelWidth:300, notifications:false, background:false, globalShortcut:false,updateChannel:app.getVersion().includes('-')?'beta':'stable'}, recent = [], savedRemote = null, tray, quitting = false;
let updates,maintenance,installerPreparing=false,restartPlan=null;const restoreTickets=new Map();
const uiRoot = app.isPackaged ? path.join(process.resourcesPath,'ui') : path.join(__dirname,'..','pantheon','desktop','static');
const preferenceFile = () => path.join(app.getPath('userData'),'desktop.json');
async function savePreferences() {
  await fs.mkdir(app.getPath('userData'),{recursive:true});
  const temp = preferenceFile()+'.'+randomUUID()+'.tmp';
  await fs.writeFile(temp,JSON.stringify({preferences,recent,savedRemote}),{mode:0o600}); await fs.rename(temp,preferenceFile());
}
function coreCommand() {
  if (app.isPackaged) return {executable:path.join(process.resourcesPath,'runtime','pantheon-runtime'+(process.platform==='win32'?'.exe':'')),args:[]};
  return {executable:process.env.PANTHEON_DESKTOP_PYTHON || 'python3', args:['-m','pantheon.desktop.runner']};
}
function senderContext(event, requireBackend = true) {
  const context = windows.get(event.sender.id);
  if (!context || event.senderFrame !== event.sender.mainFrame || !event.senderFrame.url.startsWith('pantheon://app/')) throw new Error('Untrusted desktop message');
  if (requireBackend && !context.backend) throw new Error('Choose a project folder or connect a remote server first.');
  if(requireBackend&&context.backend?.maintenance)throw new Error('Workspace backup or restore is in progress. Wait for it to finish.');
  return context;
}
function publicInfo(context) {
  return {version:app.getVersion(),platform:process.platform,workspace:context.backend?.info || null,
          remote:!!context.backend?.remote,remoteOrigin:context.backend?.remote?context.backend.base:'', owned:!!context.backend?.owned, preferences:windowPreferences(context),recent,
          savedRemote: savedRemote ? {url:savedRemote.url,username:savedRemote.username} : null,
          sync:context.backend?.offlineStore?.status()||null,initialSession:context.initialSession || '', startupError:context.startupError || '', packaged:app.isPackaged,updateKind:app.isPackaged ?
            ['.dmg','.exe','.AppImage','.deb'].map(ext=>installationKind(process.platform,process.execPath,process.env.APPIMAGE,ext)).find(Boolean)||null : null};
}
const offlineRoot=()=>path.join(app.getPath('userData'),'offline');
const offlineStores=new Map();
async function offlineFor(backend){
  if(!backend?.remote)return null;
  if(!backend.offlineStore){const identity={origin:backend.base,username:backend.username,workspace:backend.workspace},key=identityKey(identity);
    if(!offlineStores.has(key)){let store;store=new OfflineWorkspace({directory:path.join(offlineRoot(),key),identity,onChange:value=>{for(const context of windows.values())if(context.backend?.offlineStore===store&&!context.win.isDestroyed())context.win.webContents.send('desktop:sync-status',value);}});offlineStores.set(key,store.load().catch(error=>{offlineStores.delete(key);throw error;}));}
    backend.offlineStore=await offlineStores.get(key);
  }return backend.offlineStore;
}
async function desktopRequest(context,target,options){const store=await offlineFor(context.backend);if(store?.data.enabled){if(store.busy&&options?.method&&options.method!=='GET')throw new Error('Draft sync is in progress. Wait before editing.');return store.request(context.backend,target,options);}if(context.backend.offlineOnly)throw new Error('Sign in to the remote host before using this action.');return context.backend.request(target,options);}
async function operationsFor(context){
  const workspace=(context.backend?.remote?context.backend.base:'local')+'|'+(context.backend?.workspace||'');
  if(context.operations&&context.operations.workspace!==workspace){await context.operations.stop();context.operations=null;}
  if(!context.operations)context.operations=new Operations({parent:context.win,workspace,onChange:value=>{if(!context.win.isDestroyed())context.win.webContents.send('desktop:operation-status',value);}});
  return context.operations;
}
function windowPreferences(context) { return {...preferences, layout:context.layout,resolvedTheme:preferences.theme==='system'?(nativeTheme.shouldUseDarkColors?'dark':'light'):preferences.theme}; }
async function attachLocal(context, target) {
  if(!context.win.isDestroyed())context.win.webContents.send('desktop:workspace-status',{phase:'opening',path:target});
  try {
  const root = await fs.realpath(target);
  if(context.operations&&(context.backend?.remote||context.backend?.workspace!==root)){await context.operations.stop();context.operations=null;}
  const key = 'local:'+root;
  if (!backends.has(key)) backends.set(key, new Backend({...coreCommand(),env:{...process.env,PYTHONPATH:app.isPackaged?'':path.join(__dirname,'..')}}).local(root));
  try { context.backend = await backends.get(key);context.lost=false;context.startupError=''; } catch(error) { backends.delete(key); throw error; }
  recent = [root,...recent.filter(item=>item!==root)].slice(0,12); await savePreferences();
  return publicInfo(context);
  } catch(error) {
    if(!context.win.isDestroyed())context.win.webContents.send('desktop:workspace-status',{phase:'error',path:target,message:error.message});
    throw error;
  }
}
function createWindow(backend = null, initialSession = '') {
  const win = new BrowserWindow({width:1440,height:1000,minWidth:820,minHeight:680,backgroundColor:'#ffffff',
    show:process.env.PANTHEON_DESKTOP_TEST!=='1',title:'Pantheon',icon:path.join(__dirname,'assets','icon.png'),
    ...(process.platform==='darwin'?{titleBarStyle:'hiddenInset',trafficLightPosition:{x:18,y:17}}:{}),
    webPreferences:{preload:path.join(__dirname,'preload.cjs'),contextIsolation:true,sandbox:true,nodeIntegration:false,webSecurity:true,spellcheck:true,backgroundThrottling:process.env.PANTHEON_DESKTOP_TEST!=='1'}});
  const context = {win,backend,initialSession,terminal:null,layout:windows.size?'professional':preferences.layout},windowId=win.webContents.id; windows.set(windowId,context);
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.on('will-navigate',(event,url)=>{if(!url.startsWith('pantheon://app/'))event.preventDefault();});
  // A short-lived, per-window grant is only issued by the dictation button.
  const armed = contents => {
    const owner = windows.get(contents?.id);
    return !!owner && owner.micUntil > Date.now() && owner.win.isFocused()
      && contents.getURL() === 'pantheon://app/index.html';
  };
  win.webContents.session.setPermissionCheckHandler((contents,permission,origin,details) =>
    permission === 'media' && details.mediaType === 'audio' && /^pantheon:\/\/app\/?$/.test(origin) && armed(contents));
  win.webContents.session.setPermissionRequestHandler((contents,permission,callback,details)=>{
    const allowed = permission === 'media' && details.isMainFrame === true &&
      details.mediaTypes?.length === 1 && details.mediaTypes[0] === 'audio' && armed(contents);
    if (allowed) windows.get(contents.id).micUntil = 0;
    callback(allowed);
  });
  win.on('close',event=>{
    if (quitting || windows.size > 1) return;
    event.preventDefault();
    if(preferences.background && tray) win.hide(); else app.quit();
  });
  win.on('closed',()=>{context.terminal?.abort();context.operations?.stop().catch(()=>{}); windows.delete(windowId);});
  win.loadURL('pantheon://app/index.html');
  return context;
}
function sendCommand(command) { BrowserWindow.getFocusedWindow()?.webContents.send('desktop:command',command); }
function configureNative() {
  if(process.env.PANTHEON_DESKTOP_TEST==='1')return;
  if (!tray) {
    const icon = nativeImage.createFromPath(path.join(__dirname,'assets','icon.png')).resize({width:18,height:18});
    tray = new Tray(icon); tray.setToolTip('Pantheon');
    tray.setContextMenu(Menu.buildFromTemplate([{label:'Open Pantheon',click:()=>{ const item=[...windows.values()][0]; item?item.win.show():createWindow(); }},{label:'New window',click:()=>createWindow([...windows.values()][0]?.backend || null)},{type:'separator'},{label:'Quit Pantheon',click:()=>app.quit()}]));
    tray.on('click',()=>[...windows.values()][0]?.win.show());
  }
  globalShortcut.unregisterAll();
  if(preferences.globalShortcut) globalShortcut.register('CommandOrControl+Shift+Space',()=>{ const context=[...windows.values()][0] || createWindow();context.win.show();context.win.focus();context.win.webContents.send('desktop:command','focus'); });
}
async function checkUpdates(){
  if(installerPreparing)return updates.snapshot();
  if(process.env.PANTHEON_DESKTOP_TEST==='1')return {version:app.getVersion(),available:false,reason:'Update checks are disabled in isolated tests.'};
  return updates.check(preferences.updateChannel);
}
function initializeSystem(){
  updates=new UpdateManager({directory:path.join(app.getPath('userData'),'updates'),version:app.getVersion(),onChange:value=>{for(const context of windows.values())if(!context.win.isDestroyed())context.win.webContents.send('desktop:update',value);}});
  maintenance=new MaintenanceManager({directory:path.join(app.getPath('userData'),'backups'),command:coreCommand(),flush:async backend=>{
    const drafts=await Promise.allSettled([...windows.values()].filter(context=>context.backend===backend).map(context=>flushDrafts(context)));
    if(drafts.some(item=>item.status==='rejected'))throw new Error('Resolve unsaved draft conflicts in this workspace before continuing.');
  },reconnect:async(backend,{restored})=>{
    const replacement=new Backend({...coreCommand(),env:backend.env}).local(backend.workspace);backends.set('local:'+backend.workspace,replacement);
    const ready=await replacement;for(const context of windows.values())if(context.backend===backend){context.backend=ready;context.lost=false;context.win.webContents.send('desktop:command',restored?'workspace-restored':'maintenance-ready');}
  },onChange:(backend,value)=>{for(const context of windows.values())if(context.backend?.workspace===backend.workspace&&!context.backend.remote&&!context.win.isDestroyed())context.win.webContents.send('desktop:maintenance',{...value,workspace:backend.workspace});}});
}
function notifyTask(backend,body){if(!preferences.notifications||!Notification.isSupported())return;const note=new Notification({title:'Pantheon',body});note.on('click',()=>{const context=[...windows.values()].find(item=>item.backend===backend)||createWindow(backend);context.win.show();context.win.focus();});note.show();}
let monitoring=false;const observed=new WeakMap();
async function monitorTasks(){
  if(monitoring||quitting||app.quitPending)return;monitoring=true;
  try{for(const result of await Promise.allSettled([...backends.values()])){if(result.status!=='fulfilled')continue;const backend=result.value;if(backend.maintenance||backend.offlineStore?.offline||backend.offlineOnly)continue;try{
    const value=await backend.request('/api/desktop/sessions');let seen=observed.get(backend);if(!seen){seen=new Map();observed.set(backend,seen);}
    for(const run of value.runs){const previous=seen.get(run.id);if(previous&&['queued','running','stopping'].includes(previous.status)&&!['queued','running','stopping'].includes(run.status))notifyTask(backend,run.status==='completed'?'A task has completed.':'A task needs your attention.');
      const record={status:run.status,cursor:previous?.cursor||0};
      if(['queued','running','stopping'].includes(run.status)){const events=await backend.request('/api/desktop/runs/'+run.id+'/events?after='+record.cursor);for(const event of events.events){record.cursor=event.id;if(event.event==='mcp_approval_required')notifyTask(backend,'A task needs tool approval. Open Pantheon to review it.');}}
      seen.set(run.id,record);
    }const ids=new Set(value.runs.map(run=>run.id));for(const id of seen.keys())if(!ids.has(id))seen.delete(id);
  }catch{for(const context of windows.values())if(context.backend===backend&&!context.lost){context.lost=true;context.win.webContents.send('desktop:command','connection-lost');}}}}finally{monitoring=false;}
}
function installIPC() {
  ipcMain.handle('desktop:microphone',async event=>{
    const owner = senderContext(event);
    if (!owner.win.isFocused()) throw new Error('Focus this window to dictate.');
    if (process.platform === 'darwin' && !await systemPreferences.askForMediaAccess('microphone'))
      throw new Error('Allow microphone access in System Settings → Privacy & Security.');
    senderContext(event).micUntil = Date.now() + 10000;
  });
  ipcMain.handle('desktop:info',event=>publicInfo(senderContext(event,false)));
  ipcMain.handle('desktop:workspace',async event=>{const context=senderContext(event,false);const result=await dialog.showOpenDialog(context.win,{title:'Choose a Pantheon project',properties:['openDirectory','createDirectory']});return result.canceled?{canceled:true,info:publicInfo(context)}:{canceled:false,info:await attachLocal(context,result.filePaths[0])};});
  ipcMain.handle('desktop:reconnect',async event=>{const context=senderContext(event),old=context.backend;if(old.remote)throw new Error('Sign in to the remote host again.');try{await old.identity();context.lost=false;return publicInfo(context);}catch{}if(old.owned&&old.child?.exitCode===null&&old.child?.signalCode===null)throw new Error('The core process is still running. Wait for it to recover before reconnecting.');backends.delete('local:'+old.workspace);const value=await attachLocal(context,old.workspace);for(const target of windows.values())if(target!==context&&target.backend===old){target.backend=context.backend;target.lost=false;target.win.webContents.send('desktop:command','workspace-ready');}return value;});
  ipcMain.handle('desktop:api',async(event,target,options)=>desktopRequest(senderContext(event),target,options));
  ipcMain.handle('desktop:remote',async(event,value)=>{
    const context=senderContext(event,false);
    if(value?.remember && (!safeStorage.isEncryptionAvailable() || (process.platform==='linux' && safeStorage.getSelectedStorageBackend()==='basic_text')))throw new Error('Secure storage is unavailable. Connect without remembering the password.');
    if(!value || typeof value.url!=='string' || typeof value.username!=='string' || typeof value.password!=='string')throw new Error('Server, username and password are required.');
    const backend=await new Backend(coreCommand()).connectRemote(value);await context.operations?.stop();context.operations=null;backends.set('remote:'+backend.base+':'+value.username,Promise.resolve(backend));context.backend=backend;
    if(value.remember){
      if(!safeStorage.isEncryptionAvailable() || (process.platform==='linux' && safeStorage.getSelectedStorageBackend()==='basic_text'))throw new Error('Secure storage is unavailable. Connect without remembering the password.');
      savedRemote={url:backend.base,username:value.username,password:safeStorage.encryptString(value.password).toString('base64')};await savePreferences();
    }else if(savedRemote?.url===backend.base&&savedRemote.username===value.username){savedRemote=null;await savePreferences();}
    await offlineFor(backend);return publicInfo(context);
  });
  ipcMain.handle('desktop:remote-reconnect',async event=>{
    const context=senderContext(event,false);if(!savedRemote || !safeStorage.isEncryptionAvailable() || context.backend?.remote&&(context.backend.base!==savedRemote.url||context.backend.username!==savedRemote.username))throw new Error('Sign in to the current remote server again. Saved credentials belong to a different server or account.');
    context.backend=await new Backend(coreCommand()).connectRemote({...savedRemote,password:safeStorage.decryptString(Buffer.from(savedRemote.password,'base64'))});
    backends.set('remote:'+context.backend.base+':'+savedRemote.username,Promise.resolve(context.backend));await offlineFor(context.backend);return publicInfo(context);
  });
  ipcMain.handle('desktop:operations-status',async event=>(await operationsFor(senderContext(event,false))).available());
  ipcMain.handle('desktop:operations-start',async(event,value)=>{const context=senderContext(event);return (await operationsFor(context)).start(value);});
  ipcMain.handle('desktop:operations-run',async(event,value)=>(await operationsFor(senderContext(event))).run(value));
  ipcMain.handle('desktop:operations-stop',async event=>{const context=senderContext(event,false);return context.operations?context.operations.stop():{active:false,busy:false,audit:[],has_capture:false};});
  ipcMain.handle('desktop:operations-accessibility',async event=>(await operationsFor(senderContext(event,false))).requestAccess());
  ipcMain.handle('desktop:operations-capture',async(event,save)=>{const context=senderContext(event),operation=await operationsFor(context);if(typeof save!=='boolean'||!operation.capture)throw new Error('Run a browser capture step first.');if(!save)return {data:'data:image/png;base64,'+operation.capture.toString('base64')};const selected=await dialog.showSaveDialog(context.win,{title:'Save this operation capture',defaultPath:'Pantheon-browser-capture.png',filters:[{name:'PNG image',extensions:['png']}]});if(selected.canceled)return {saved:false};await fs.writeFile(selected.filePath,operation.capture,{mode:0o600});return {saved:true};});
  ipcMain.handle('desktop:sync-status',async event=>{const context=senderContext(event,false),store=await offlineFor(context.backend);return {...(store?.status()||{enabled:false,offline:false,busy:false,pending:0,conflicts:[],recovered:[]}),remote:!!context.backend?.remote,workspaces:await offlineList(offlineRoot())};});
  ipcMain.handle('desktop:sync-enable',async event=>{
    const context=senderContext(event);if(!context.backend.remote)throw new Error('Offline drafts use an authenticated remote host. Local projects already save on this computer.');
    const choice=await dialog.showMessageBox(context.win,{type:'question',message:'Keep private offline drafts on this computer?',detail:'This saves the workspace task list/drafts and viewed conversation/artifact details in your private app profile. Credentials and project files are not copied. Offline edits sync only when you choose Sync drafts. Conflicts require review. Tasks, messages and file writes are never replayed.',buttons:['Cancel','Enable offline drafts'],defaultId:0,cancelId:0});if(choice.response!==1)return {cancelled:true};
    const store=await offlineFor(context.backend);await store.enable(context.backend);for(const target of ['/api/desktop/sessions','/api/setup/status','/api/roles','/api/tasks','/api/budgets'])await store.request(context.backend,target).catch(()=>{});return store.status();
  });
  ipcMain.handle('desktop:sync-disable',async event=>{const context=senderContext(event),store=await offlineFor(context.backend);if(!store)throw new Error('No remote cache selected.');if(store.status().pending)throw new Error('Sync or resolve pending drafts before removing the offline cache.');const choice=await dialog.showMessageBox(context.win,{type:'warning',message:'Remove this offline cache?',detail:'Cached conversations and recovered draft copies on this computer will be removed. Remote data is kept.',buttons:['Cancel','Remove cache'],defaultId:0,cancelId:0});if(choice.response!==1)return {cancelled:true};await store.disable();return store.status();});
  ipcMain.handle('desktop:sync',async event=>{const context=senderContext(event),store=await offlineFor(context.backend);if(!store?.data.enabled)throw new Error('Enable offline drafts first.');await Promise.all([...windows.values()].filter(item=>item.backend===context.backend).map(item=>item.win.webContents.executeJavaScript('flushDrafts()')));const result=await store.sync(context.backend);for(const item of windows.values())if(item.backend===context.backend)item.win.webContents.send('desktop:command','sync-ready');return {...result,...store.status()};});
  ipcMain.handle('desktop:sync-resolve',async(event,value)=>{const context=senderContext(event),store=await offlineFor(context.backend);if(!store?.data.enabled||!value||!['local','remote'].includes(value.choice)||typeof value.id!=='string')throw new Error('Choose a pending draft conflict.');const result=await store.resolve(value.id,value.choice);if(value.choice==='remote')for(const item of windows.values())if(item.backend===context.backend)item.win.webContents.send('desktop:command','sync-ready');return result;});
  ipcMain.handle('desktop:sync-export',async event=>{const context=senderContext(event),store=await offlineFor(context.backend);if(!store?.data.enabled)throw new Error('No offline drafts selected.');const notes=Object.values(store.data.queue).map(item=>({title:item.local.title,draft:item.local.draft||'',updated:item.local.updatedAt}));const report={format:1,kind:'pantheon-offline-draft-text',created_at:new Date().toISOString(),workspace:context.backend.info.workspace_name,notes,recovered:store.data.recovered};const result=await dialog.showSaveDialog(context.win,{title:'Export private local draft text',defaultPath:'Pantheon-local-drafts.json',filters:[{name:'Private draft text',extensions:['json']}]});if(result.canceled)return {saved:false};await fs.writeFile(result.filePath,JSON.stringify(report,null,2),{mode:0o600});return {saved:true};});
  ipcMain.handle('desktop:sync-open',async(event,id)=>{
    const context=senderContext(event,false),items=await offlineList(offlineRoot()),selected=items.find(item=>item.id===id);if(!selected)throw new Error('Choose a cached remote workspace.');await context.win.webContents.executeJavaScript('flushDrafts()');
    const temporary=new OfflineWorkspace({directory:path.join(offlineRoot(),id),identity:{origin:selected.origin,username:selected.username,workspace:''}});const saved=JSON.parse(await fs.readFile(path.join(temporary.directory,'workspace.json'),'utf8'));if(saved.info?.workspace!==saved.identity.workspace)throw new Error('Offline workspace identity does not match.');
    const backend=new Backend(coreCommand());Object.assign(backend,{remote:true,owned:false,offlineOnly:true,base:remoteURLForCache(saved.identity.origin),username:saved.identity.username,workspace:saved.identity.workspace,info:saved.info});context.backend=backend;const store=await offlineFor(backend);store.offline=true;store.changed();return publicInfo(context);
  });
  ipcMain.handle('desktop:files',async(event,kind='vision')=>{if(!['vision','inspection','audio'].includes(kind))throw new Error('Choose images/PDF or audio.');
    const context=senderContext(event);
    const result=await dialog.showOpenDialog(context.win,{properties:kind==='vision'?['openFile','multiSelections']:['openFile'],filters:[{name:kind==='audio'?'Audio':'Images and PDF',extensions:kind==='audio'?['mp3','wav','m4a','mp4','webm']:['png','jpg','jpeg','webp','pdf']} ]});
    const items=[];
    for(const file of result.filePaths.slice(0,5)){
      const limit=kind==='audio'?24:8;
      const stat=await fs.stat(file);if(stat.size>limit*1024*1024)throw new Error('Choose a file of '+limit+' MiB or less.');
      items.push({name:path.basename(file),data:(await fs.readFile(file)).toString('base64')});
    }
    return items;
  });
  ipcMain.handle('desktop:drop',async(event,paths)=>{
    const context=senderContext(event,false);if(!Array.isArray(paths)||paths.length>5||paths.some(item=>typeof item!=='string'||!path.isAbsolute(item)))throw new Error('Drop up to five files or one folder.');
    const items=await Promise.all(paths.map(async file=>({file,stat:await fs.stat(file)})));const folder=items.find(item=>item.stat.isDirectory());
    if(folder){if(items.length!==1)throw new Error('Drop one project folder at a time.');const choice=await dialog.showMessageBox(context.win,{type:'question',message:'Open this folder as a Pantheon project?',detail:folder.file,buttons:['Cancel','Open project'],defaultId:0,cancelId:0});if(choice.response!==1)return {};await context.win.webContents.executeJavaScript('flushDrafts()');return {info:await attachLocal(context,folder.file)};}
    senderContext(event);const files=[];for(const {file,stat} of items){if(!stat.isFile()||stat.size>20*1024*1024||!/[.](png|jpe?g|webp|pdf|mp3|wav|m4a|ogg)$/i.test(file))throw new Error('Use images, PDFs or audio up to 20 MB.');files.push({name:path.basename(file),data:(await fs.readFile(file)).toString('base64')});}return {files};
  });
  ipcMain.handle('desktop:media-file',async(event,id,save)=>{
    const context=senderContext(event);if(typeof id!=='string'||! /^[a-f0-9]{32}$/.test(id)||typeof save!=='boolean')throw new Error('Invalid media selection');
    const response=await context.backend.response('/api/media/'+id+'/file');if(!response.ok)throw new Error('Media file is unavailable.');const type=response.headers.get('content-type')?.split(';')[0];if(!['image/png','image/jpeg','image/webp','audio/mpeg','audio/wav','audio/mp4','audio/ogg','application/pdf','text/plain'].includes(type))throw new Error('Unsupported media output');
    const chunks=[];let size=0;for await(const chunk of response.body){size+=chunk.length;if(size>30*1024*1024)throw new Error('Media output exceeds 30 MB');chunks.push(chunk);}const buffer=Buffer.concat(chunks);
    if(!save){if(!type.startsWith('image/'))throw new Error('Only images can be previewed inline.');return 'data:'+type+';base64,'+buffer.toString('base64');}
    const ext={'image/png':'png','image/jpeg':'jpg','image/webp':'webp','application/pdf':'pdf','text/plain':'txt'}[type]||'audio';const result=await dialog.showSaveDialog(context.win,{defaultPath:'pantheon-output.'+ext});if(result.canceled)return {saved:false};await fs.writeFile(result.filePath,buffer);return {saved:true};
  });
  ipcMain.handle('desktop:reveal',async(event,relative='')=>{
    const context=senderContext(event);if(context.backend.remote)throw new Error('Remote paths cannot be opened on this computer.');
    if(typeof relative!=='string'||path.isAbsolute(relative))throw new Error('Use a project-relative path.');
    const root=context.backend.workspace,target=await fs.realpath(path.join(root,relative));
    if(target!==root && !target.startsWith(root+path.sep))throw new Error('Path is outside the current project.');
    if(relative)shell.showItemInFolder(target);else {const error=await shell.openPath(root);if(error)throw new Error(error);}
    return {opened:true};
  });
  ipcMain.handle('desktop:window',async(event,sessionId='')=>{const context=senderContext(event,false);if(typeof sessionId!=='string'||!/^[-a-zA-Z0-9_]{0,100}$/.test(sessionId))throw new Error('Invalid session');if(sessionId&&!context.backend)throw new Error('Choose a project before opening a task.');await context.win.webContents.executeJavaScript('flushDrafts()');createWindow(context.backend,sessionId);return {opened:true};});
  ipcMain.handle('desktop:worktree',async(event,target)=>{
    const context=senderContext(event);if(context.backend.remote)throw new Error('Open this worktree on its remote host.');
    const status=await context.backend.request('/api/desktop/git');
    if(typeof target!=='string'||!status.worktrees?.split('\n').some(line=>line==='worktree '+target))throw new Error('Choose a registered worktree.');
    const result=await dialog.showMessageBox(context.win,{type:'question',message:'Open this isolated project?',detail:target,buttons:['Cancel','Open project'],defaultId:1,cancelId:0});
    if(result.response!==1)return {opened:false};
    await context.win.webContents.executeJavaScript('flushDrafts()');return attachLocal(context,target);
  });
  ipcMain.handle('desktop:preferences',async(event,value)=>{
    const context=senderContext(event,false);if(value){
      const allowed=['layout','theme','fontSize','panelWidth','notifications','background','globalShortcut'];
      if(Object.keys(value).some(key=>!allowed.includes(key)))throw new Error('Unsupported preference');
      if(value.layout && !['professional','focus'].includes(value.layout))throw new Error('Invalid layout');
      if(value.theme && !['system','light','dark'].includes(value.theme))throw new Error('Invalid theme');
      if(value.fontSize!==undefined && (!Number.isInteger(value.fontSize)||value.fontSize<13||value.fontSize>20))throw new Error('Choose a font size from 13 to 20');
      if(value.panelWidth!==undefined && (!Number.isInteger(value.panelWidth)||value.panelWidth<260||value.panelWidth>460))throw new Error('Choose a context width from 260 to 460');
      for(const key of ['notifications','background','globalShortcut'])if(value[key]!==undefined && typeof value[key]!=='boolean')throw new Error('Invalid preference');
      const {layout,...shared}=value;
      if(layout){context.layout=layout;if(windows.values().next().value===context)preferences.layout=layout;}
      preferences={...preferences,...shared};await savePreferences();
      if(Object.keys(shared).length){configureNative();for(const target of windows.values())target.win.webContents.send('desktop:command','preferences');}
    }return windowPreferences(context);
  });
  ipcMain.handle('desktop:diagnostics',async event=>{
    const context=senderContext(event,false);let data={},reachable=false;
    if(context.backend&&!context.backend.maintenance)try{data=await context.backend.request('/api/desktop/sessions');reachable=true;}catch{}
    const report=diagnosticSummary({version:app.getVersion(),versions:process.versions,platform:process.platform,arch:process.arch,osRelease:require('node:os').release(),backend:context.backend,reachable,sessions:data.sessions||[],runs:data.runs||[]});
    const result=await dialog.showSaveDialog(context.win,{title:'Save private diagnostic summary',defaultPath:'Pantheon-diagnostics-'+new Date().toISOString().slice(0,10)+'.json',filters:[{name:'Diagnostic summary',extensions:['json']}]});
    if(result.canceled)return {saved:false};await fs.writeFile(result.filePath,JSON.stringify(report,null,2),{mode:0o600});return {saved:true};
  });
  ipcMain.handle('desktop:notify',(event,value)=>{const context=senderContext(event);if(preferences.notifications && Notification.isSupported()){
    const notification=new Notification({title:'Pantheon',body:String(value?.body||'Task updated').slice(0,160)});notification.on('click',()=>{context.win.show();context.win.focus();});notification.show();
  }return {enabled:preferences.notifications};});
  ipcMain.handle('desktop:updates',async event=>{senderContext(event,false);return checkUpdates();});
  ipcMain.handle('desktop:update-status',async event=>{senderContext(event,false);return {...updates.snapshot(),channel:preferences.updateChannel,history:(await updates.history()).map(({id,name,version,size,downloaded_at,rollback})=>({id,name,version,size,downloaded_at,rollback})),recovery:updates.recoveryVersions()};});
  ipcMain.handle('desktop:update-channel',async(event,channel)=>{senderContext(event,false);if(!['stable','beta'].includes(channel))throw new Error('Choose Stable or Beta.');if(updates.controller)throw new Error('Finish or cancel the download first.');preferences.updateChannel=channel;await savePreferences();return checkUpdates();});
  ipcMain.handle('desktop:update-download',async(event,value)=>{senderContext(event,false);if(!Number.isSafeInteger(value?.id)||typeof value.rollback!=='boolean')throw new Error('Choose a listed installer.');return updates.download(value.id,{rollback:value.rollback});});
  ipcMain.handle('desktop:update-cancel',event=>{senderContext(event,false);updates.cancel();return {cancelled:true};});
  ipcMain.handle('desktop:update-reveal',async(event,id)=>{senderContext(event,false);shell.showItemInFolder(await updates.verifiedFile(id));return {opened:true};});
  ipcMain.handle('desktop:update-install',async(event,id,restart=false)=>{
    if (restart && (!app.isPackaged || restart !== true)) throw new Error('Use the installed app to restart.');
    if (app.quitPending || restartPlan || maintenance.busy.size) throw new Error('Wait for workspace operations to finish.');
    if(installerPreparing)throw new Error('Another installer preparation is already running.');installerPreparing=true;
    try{
    const context=senderContext(event,false),file=await updates.verifiedFile(id);
    const candidate=restart ? await verifyCandidate(updates,id) : null;
    const choice=restart ? await dialog.showMessageBox(context.win,{
      type:'question',message:'Install Pantheon '+candidate.version+' and restart?',
      detail:'Pantheon will save drafts, back up idle local projects, close all Pantheon windows and reopen the updated app. Your system may request permission. Remote services stay running.',
      buttons:['Cancel','Update and restart'],defaultId:0,cancelId:0
    }) : await dialog.showMessageBox(context.win,{type:'question',message:'Prepare this verified installer?',detail:path.basename(file)+'\n\nDesktop will back up each idle local workspace it owns before opening the installer. Remote and reused services are not stopped. Quit Pantheon before replacing the app; your existing data stays outside the app bundle.',buttons:['Cancel','Back up and open installer'],defaultId:0,cancelId:0});
    if(choice.response!==1)return {opened:false};
    const owned=(await Promise.all([...backends.values()])).filter(backend=>backend.owned&&!backend.remote);
    const backups=[];for(const backend of new Set(owned))backups.push(await maintenance.automaticBackup(backend));
    // Protect against a changed cache file during the backup operation.
    if (restart) {
      await verifyCandidate(updates,id);
      const plan=await prepareRestart(candidate,app.getPath('userData'));
      try {
        await verifyCandidate(updates,id);
        if (updates.controller || maintenance.busy.size || app.quitPending) throw new Error('Another operation is still running.');
        restartPlan=plan;
        setImmediate(()=>app.quit());
        return {opened:true,restarting:true,backups:backups.length};
      } catch(error) { await plan.discard();throw error; }
    }
    await updates.verifiedFile(id);const error=await shell.openPath(file);if(error)throw new Error(error);
    return {opened:true,backups:backups.length,manual_steps:process.platform==='darwin'?'Quit Pantheon, drag the app into Applications, then reopen it.':process.platform==='win32'?'Quit Pantheon and finish the installer, then reopen it.':'Quit Pantheon and install the downloaded package for your Linux distribution.'};
    }finally{installerPreparing=false;}
  });
  ipcMain.handle('desktop:backups',async event=>{const context=senderContext(event);return {owned:context.backend.owned&&!context.backend.remote,items:await maintenance.list(context.backend.workspace)};});
  ipcMain.handle('desktop:backup',async(event,options)=>{
    const context=senderContext(event);if(typeof options?.includeSecrets!=='boolean')throw new Error('Choose whether to include credentials.');
    if(options.includeSecrets){const answer=await dialog.showMessageBox(context.win,{type:'warning',message:'Include saved API credentials?',detail:'This private archive may contain API keys and configuration. Keep it private and do not send it to other users.',buttons:['Cancel','Include credentials'],defaultId:0,cancelId:0});if(answer.response!==1)return {cancelled:true};}
    const selected=await dialog.showSaveDialog(context.win,{title:'Back up workspace data',defaultPath:'Pantheon-backup-'+new Date().toISOString().replace(/[:.]/g,'-')+'.zip',filters:[{name:'Pantheon backup',extensions:['zip']}]});
    if(selected.canceled)return {cancelled:true};return maintenance.perform(context.backend,'backup',selected.filePath,{includeSecrets:options.includeSecrets});
  });
  ipcMain.handle('desktop:backup-reveal',async(event,id)=>{const context=senderContext(event);shell.showItemInFolder(await maintenance.revealFile(id,context.backend.workspace));return {opened:true};});
  ipcMain.handle('desktop:restore-inspect',async event=>{
    const context=senderContext(event);if(!context.backend.owned||context.backend.remote)throw new Error('Restore is available only for a local workspace owned by Desktop.');
    const picked=await dialog.showOpenDialog(context.win,{title:'Choose a Pantheon backup',properties:['openFile'],filters:[{name:'Pantheon backup',extensions:['zip']}]});if(picked.canceled)return {cancelled:true};
    const file=picked.filePaths[0],stat=await fs.stat(file);if(!stat.isFile()||stat.size<=0||stat.size>512*1024*1024)throw new Error('Choose a regular backup file within the restore size limit.');
    const directory=path.join(app.getPath('userData'),'restore-staging');await fs.mkdir(directory,{recursive:true,mode:0o700});
    const ticket=randomUUID(),snapshot=path.join(directory,ticket+'.zip');await fs.copyFile(file,snapshot);await fs.chmod(snapshot,0o600);
    try{const summary=await maintenance.inspect(context.backend,snapshot);restoreTickets.set(ticket,{workspace:context.backend.workspace,path:snapshot,includes_secrets:summary.includes_secrets,created:Date.now()});return {ticket,name:path.basename(file),...summary};}catch(error){await fs.rm(snapshot,{force:true});throw error;}
  });
  ipcMain.handle('desktop:restore',async(event,ticket)=>{
    const context=senderContext(event),entry=restoreTickets.get(ticket);if(!entry||entry.workspace!==context.backend.workspace||Date.now()-entry.created>15*60*1000)throw new Error('Choose and review the backup again.');
    const answer=await dialog.showMessageBox(context.win,{type:'warning',message:'Restore the selected workspace backup?',detail:(entry.includes_secrets?'This archive includes API credentials and local configuration.\n\n':'')+'Saved workspace data will be replaced or merged. Project files are unchanged. Current files are kept in a recovery directory; pending tasks, messages and approvals are not replayed.',buttons:['Cancel','Restore backup'],defaultId:0,cancelId:0});
    if(answer.response!==1)return {cancelled:true};
    try{return await maintenance.perform(context.backend,'restore',entry.path);}finally{restoreTickets.delete(ticket);await fs.rm(entry.path,{force:true});}
  });
  ipcMain.handle('desktop:restore-cancel',async(event,ticket)=>{const context=senderContext(event,false),entry=restoreTickets.get(ticket);if(entry&&entry.workspace===context.backend?.workspace){restoreTickets.delete(ticket);await fs.rm(entry.path,{force:true});}return {cancelled:true};});
  ipcMain.handle('desktop:quit',event=>{senderContext(event,false);app.quit();return {requested:true};});
  ipcMain.handle('desktop:open-link',async(event,value)=>{senderContext(event,false);if(typeof value!=='string'||value.length>3000)throw new Error('Invalid link');const url=new URL(value);if(url.protocol!=='https:'||url.username||url.password)throw new Error('Only HTTPS links without credentials can be opened.');return shell.openExternal(url.href);});
  ipcMain.handle('desktop:copy-text',(event,value)=>{senderContext(event,false);if(typeof value!=='string'||value.length>1000000)throw new Error('Copy up to one million characters of text.');clipboard.writeText(value);return {copied:true};});
  ipcMain.handle('desktop:archive',async(event,id)=>{const context=senderContext(event);if(typeof id!=='string'||!/^[-A-Za-z0-9_]{1,100}$/.test(id))throw new Error('Invalid task');const archive=await context.backend.request('/api/tasks/'+id+'/archive');const selected=await dialog.showSaveDialog(context.win,{defaultPath:'pantheon-task-'+id+'.json',filters:[{name:'Task archive',extensions:['json']}]});if(selected.canceled)return {saved:false};await fs.writeFile(selected.filePath,JSON.stringify(archive,null,2),{mode:0o600});return {saved:true};});
  ipcMain.handle('desktop:release',event=>{senderContext(event,false);return shell.openExternal('https://github.com/RyosukeSAMA/github-ai/releases');});
  ipcMain.handle('desktop:terminal-stop',event=>{senderContext(event).terminal?.abort();return {stopped:true};});
  ipcMain.handle('desktop:terminal',async(event,value)=>{
    const context=senderContext(event);if(context.terminal)throw new Error('Stop the current command first.');
    if(typeof value?.command!=='string'||value.command.length>4000)throw new Error('Enter a command up to 4000 characters.');
    const consent=await dialog.showMessageBox(context.win,{type:'question',message:context.backend.remote?'Run this command on the remote host?':'Run this command in your project?',detail:context.backend.workspace+'\n\n'+value.command,buttons:['Cancel','Run once'],cancelId:0,defaultId:0});if(consent.response!==1)return {started:false};
    const controller=new AbortController();context.terminal=controller;
    (async()=>{try{
      const response=await context.backend.response('/api/workspace/terminal/stream',{method:'POST',body:{command:value.command,cwd:value.cwd||'',timeout_seconds:120}},controller.signal,true);
      if(!response.ok)throw new Error('Terminal request failed ('+response.status+')');
      for await(const chunk of response.body){if(!context.win.isDestroyed())context.win.webContents.send('desktop:terminal-data',{text:Buffer.from(chunk).toString('utf8')});}
    }catch(error){if(!context.win.isDestroyed())context.win.webContents.send('desktop:terminal-data',{error:error.name==='AbortError'?'Command stopped.':error.message});}
    finally{context.terminal=null;if(!context.win.isDestroyed())context.win.webContents.send('desktop:terminal-data',{done:true});}})();
    return {started:true};
  });
}
app.on('before-quit',event=>{
  if(installerPreparing && !restartPlan){event.preventDefault();return;}
  if(maintenance?.busy.size && !restartPlan){event.preventDefault();dialog.showMessageBox({type:'info',message:'Backup or restore is still running.',detail:'Wait for workspace maintenance to finish before quitting Pantheon.',buttons:['OK']});return;}
  if(quitting)return;event.preventDefault();if(app.quitPending)return;app.quitPending=true;
  (async()=>{
    if(restartPlan && maintenance.busy.size)throw new Error('Wait for workspace maintenance to finish.');
    await updates.shutdown();await Promise.allSettled([...windows.values()].map(context=>context.operations?.stop()));
    const drafts=await Promise.allSettled([...windows.values()].map(context=>flushDrafts(context)));
    if(restartPlan && drafts.some(item=>item.status==='rejected')) throw new Error('Resolve draft conflicts before restarting.');
    if(drafts.some(item=>item.status==='rejected')){const choice=await dialog.showMessageBox({type:'warning',message:'Some drafts could not be saved.',detail:'Keep the app open to resolve the conflict, or quit while keeping the local recovery draft.',buttons:['Keep open','Quit'],cancelId:0,defaultId:0});if(choice.response!==1){app.quitPending=false;return;}}
    const values=await Promise.allSettled([...backends.values()]);
    if(restartPlan && values.some(item=>item.status==='rejected'))throw new Error('Reconnect the local service before restarting.');
    const local=values.filter(item=>item.status==='fulfilled').map(item=>item.value).filter(item=>item.owned);
    let active=0;for(const backend of local){try{active+=(await backend.request('/api/desktop/sessions')).runs.filter(run=>['queued','running','stopping'].includes(run.status)).length;}catch(error){if(restartPlan)throw error;}}
    if(restartPlan && active)throw new Error('Wait for active tasks to finish before restarting.');
    if(active){const answer=await dialog.showMessageBox({type:'question',message:'Quit with '+active+' active task(s)?',detail:'Owned local services will stop. Saved results remain, but unfinished work may need recovery. Reused and remote services will keep running.',buttons:['Keep running','Quit'],cancelId:0,defaultId:0});if(answer.response!==1){app.quitPending=false;return;}}
    await Promise.allSettled([...restoreTickets.values()].map(entry=>fs.rm(entry.path,{force:true})));restoreTickets.clear();
    if(restartPlan) await restartPlan.start();
    quitting=true;globalShortcut.unregisterAll();for(const context of windows.values())context.terminal?.abort();await Promise.allSettled(local.map(backend=>backend.stop()));tray?.destroy();for(const context of windows.values())context.win.destroy();app.exit(0);
  })().catch(async error=>{
    console.error('Desktop cleanup failed:',error.message);
    const plan=restartPlan;restartPlan=null;quitting=false;app.quitPending=false;
    if(plan){
      await plan.discard().catch(()=>{});
      updates.change({phase:'failed',error:'Update paused. '+error.message,available:true});
      dialog.showErrorBox('Pantheon stayed open',error.message);
    }
  });
});
app.whenReady().then(async()=>{
  if(!app.requestSingleInstanceLock()){app.exit();return;}
  app.on('second-instance',()=>{const context=[...windows.values()][0];context?.win.show();context?.win.focus();});
  try{const saved=JSON.parse(await fs.readFile(preferenceFile(),'utf8'));preferences={...preferences,...saved.preferences};recent=(saved.recent||[]).filter(item=>typeof item==='string');savedRemote=saved.savedRemote||null;}catch{}
  protocol.handle('pantheon',async request=>{
    const url=new URL(request.url);if(url.hostname!=='app')return new Response('Not found',{status:404});
    const relative=decodeURIComponent(url.pathname).replace(/^\//,'')||'index.html';
    if(!/^[a-zA-Z0-9_.-]+$/.test(relative))return new Response('Not found',{status:404});
    const response=await net.fetch(pathToFileURL(path.join(!app.isPackaged&&['project-overview.js','project-overview.css','delivery-checks.js','delivery-checks.css','iris-models.js'].includes(relative)?path.join(__dirname,'../pantheon/project_ui'):uiRoot,relative)).toString());
    const headers=new Headers(response.headers);headers.set('Cache-Control','no-store');headers.set('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; frame-src blob:; object-src 'none'; base-uri 'none'; form-action 'none'");
    return new Response(response.body,{status:response.status,headers});
  });
  nativeTheme.on('updated',()=>{if(preferences.theme==='system')for(const context of windows.values())if(!context.win.isDestroyed())context.win.webContents.send('desktop:command','preferences');});
  initializeSystem();await updates.cleanIncomplete();installIPC();configureNative();setInterval(monitorTasks,3000).unref();setTimeout(()=>checkUpdates().catch(()=>{}),6000).unref();setInterval(()=>checkUpdates().catch(()=>{}),6*60*60*1000).unref();
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    ...(process.platform==='darwin'?[{role:'appMenu'}]:[]),
    {label:'File',submenu:[{label:'New task',accelerator:'CommandOrControl+N',click:()=>sendCommand('new')},{label:'Open project…',accelerator:'CommandOrControl+O',click:()=>sendCommand('workspace')},{label:'Open in new window',accelerator:'CommandOrControl+Shift+N',click:()=>{if(BrowserWindow.getFocusedWindow())sendCommand('new-window');else createWindow();}}, {type:'separator'},{role:'quit'}]},
    {role:'editMenu'}, {label:'View',submenu:[{label:'Command palette',accelerator:'CommandOrControl+K',click:()=>sendCommand('palette')},{role:'reload'},{role:'togglefullscreen'},...(!app.isPackaged?[{role:'toggleDevTools'}]:[])]},
    {role:'windowMenu'}, {label:'Help',submenu:[{label:'Help and diagnostics',click:()=>sendCommand('help')},{label:'Check for updates',click:()=>sendCommand('updates')}]}]));
  const context=createWindow();
  const ack=process.argv.find(arg=>/^--pantheon-update=[a-f0-9-]{36}$/.test(arg));
  if(ack)context.win.webContents.once('did-finish-load',()=>{
    fs.writeFile(path.join(app.getPath('userData'),ack.slice(2)),app.getVersion(),{flag:'wx',mode:0o600}).catch(()=>{});
  });
  const initial=process.env.PANTHEON_DESKTOP_WORKSPACE || recent[0];
  if(initial){try{await attachLocal(context,initial);context.win.webContents.send('desktop:command','workspace-ready');}catch(error){context.startupError=error.message;}}
});
app.on('activate',()=>{if(!windows.size)createWindow();else [...windows.values()][0].win.show();});
