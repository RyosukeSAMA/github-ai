'use strict';
// Run explicitly with an old packaged .app and a newer DMG. Only a disposable copy is replaced.
const { _electron:electron }=require('playwright');
const {expect}=require('playwright/test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const http=require('node:http');
const {execFileSync}=require('node:child_process');
const {checksum}=require('../updates.cjs');
const {verifyBundle}=require('../restart.cjs');
const {createReadStream}=require('node:fs');

async function main(){
  assert.equal(process.platform,'darwin');
  const [old,dmg]=process.argv.slice(2).map(v=>path.resolve(v));
  const name=path.basename(dmg);
  const version=/^Pantheon-([0-9.]+-beta\.\d+)-mac-arm64\.dmg$/.exec(name)[1];
  const root=await fs.mkdtemp(path.resolve(__dirname,'../../build/upgrade-smoke-'));
  const target=path.join(root,'Pantheon.app'),profile=path.join(root,'profile'),project=path.join(root,'project');
  await fs.mkdir(profile);await fs.mkdir(project);
  execFileSync('/usr/bin/ditto',[old,target]);
  const executablePath=path.join(target,'Contents/MacOS/Pantheon');
  const release={tag_name:'v'+version,prerelease:true,draft:false,assets:[{
    id:77,name,size:(await fs.stat(dmg)).size,digest:'sha256:'+await checksum(dmg),
    browser_download_url:'https://github.com/RyosukeSAMA/github-ai/releases/download/v'+version+'/'+name,
  }]};
  // Substitute transport and user consent in this test driver only.
  const fixture=http.createServer((req,res)=>{
    if(req.url==='/releases')res.end(JSON.stringify([release]));
    else createReadStream(dmg).pipe(res);
  });
  await new Promise(resolve=>fixture.listen(0,'127.0.0.1',resolve));
  let app,child;
  try {
    const loader=path.join(path.dirname(require.resolve('playwright-core/package.json')),'lib/server/electron/loader.js');
    app=await electron.launch({executablePath,args:['-r',loader],env:{...process.env,
      PANTHEON_DESKTOP_TEST:'1',PANTHEON_DESKTOP_USER_DATA:profile,PANTHEON_DESKTOP_WORKSPACE:project,
      PANTHEON_STATE_MODE:'workspace',PANTHEON_DATA_DIR:path.join(root,'data'),PANTHEON_MODEL_DOCS_SYNC:'0'}});
    child=app.process();
    const page=await app.firstWindow();
    await expect(page.locator('#connection-state')).toHaveText('Local connected',{timeout:45000});
    await app.evaluate(({app,dialog},origin)=>{
      const load=process.getBuiltinModule('module').createRequire(app.getAppPath()+'/package.json');
      const {UpdateManager}=load(app.getAppPath()+'/updates.cjs');
      const check=UpdateManager.prototype.check;
      UpdateManager.prototype.check=function(...args){
        this.fetchImpl=(url,options)=>fetch(origin+(url.startsWith('https://api.github.com/')?'/releases':'/installer'),options);
        return check.apply(this,args);
      };
      dialog.showMessageBox=async(_window,options)=>({response:options?.buttons?.includes('Update and restart')?1:0});
      delete process.env.PANTHEON_DESKTOP_TEST;
    },'http://127.0.0.1:'+fixture.address().port);
    await page.locator('#service-open').click();
    await page.locator('#update-check').click();
    await expect(page.locator('#update-download')).toBeVisible({timeout:10000});
    await page.locator('#update-download').click();
    const button=page.locator('#update-open');
    await expect(button).toHaveText('Update and restart',{timeout:60000});
    console.log('Downloaded verified DMG. Temporary copy:',root);
    await button.click();
    await expect.poll(async()=>{
      if(child.exitCode!==null)return child.exitCode;
      const title=await page.locator('#update-title').textContent({timeout:1000}).catch(()=>'');
      if(/attention|paused/i.test(title))throw new Error(await page.locator('#update-message').textContent());
      return null;
    },{timeout:120000}).toBe(0);
    console.log('Old process exited normally.');
    const stage=path.join(root,(await fs.readdir(root)).find(v=>v.startsWith('.pantheon-update-')));
    await expect.poll(async()=> (await fs.readdir(stage)).includes('previous') || (await fs.readdir(stage)).includes('incoming.app'),
      {timeout:95000}).toBe(false);
    await verifyBundle(target,version);
    const copies=JSON.parse(await fs.readFile(path.join(profile,'backups/backups.json'),'utf8'));
    assert(copies.length>0 && copies[0].reason==='before update');
    const pid=execFileSync('/bin/ps',['-axo','pid=,command='],{encoding:'utf8'}).split('\n')
      .find(line=>line.trim().replace(/^\d+\s+/,'').startsWith(executablePath+' --pantheon-update='));
    assert(pid,'New application did not stay running');
    console.log('MAC_UPDATE_PASS: automatic backup, exit, swap, verified launch and renderer acknowledgement',version);
    process.kill(Number(pid.trim().split(/\s+/)[0]),'SIGTERM');
  } finally {
    fixture.closeAllConnections();fixture.close();
    if(app && child?.exitCode===null)await app.close().catch(()=>{});
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
