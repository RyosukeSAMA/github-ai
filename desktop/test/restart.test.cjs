'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {UpdateManager,checksum}=require('../updates.cjs');
const {verifyCandidate,installationKind,flushDrafts}=require('../restart.cjs');

test('restart only for a matching installed package',()=>{
  const exe='/Applications/Pantheon.app/Contents/MacOS/Pantheon';
  assert.equal(installationKind('darwin',exe,null,'new.dmg'),'mac');
  assert.equal(installationKind('darwin','/Volumes/Test'+exe,null,'new.dmg'),null);
  assert.equal(installationKind('darwin','/private/var/AppTranslocation/X'+exe,null,'new.dmg'),null);
  assert.equal(installationKind('win32','C:\\Users\\test\\Pantheon.exe',null,'setup.exe'),'nsis');
  assert.equal(installationKind('linux','/tmp/.mount/app','/tmp/a.AppImage','new.AppImage'),'appimage');
  assert.equal(installationKind('linux','/tmp/.mount/app','/tmp/a.AppImage','new.deb'),null);
  assert.equal(installationKind('linux','/opt/Pantheon/pantheon-desktop',null,'new.deb'),'deb');
  assert.equal(installationKind('linux','/usr/bin/electron',null,'new.deb'),null);
});

test('restart rejects stale history, changed cache, rollback and same version', async t=>{
  const directory=await fs.mkdtemp(path.join(os.tmpdir(),'pantheon-verified-'));
  t.after(()=>fs.rm(directory,{recursive:true,force:true}));
  const manager=new UpdateManager({directory,version:'0.5.0-beta.29'});
  const name='Pantheon-mac-arm64.dmg', file=path.join(directory,name);
  await fs.writeFile(file,'real');
  const trusted={name,path:file,id:'ok',size:4,sha256:await checksum(file),version:'v0.5.0-beta.30'};
  const save=record=>fs.writeFile(path.join(directory,'downloads.json'),JSON.stringify([record]));
  await save(trusted);
  await assert.rejects(verifyCandidate(manager,'ok'),/newer verified/);
  manager.pendingInstall=trusted;
  assert.equal(await verifyCandidate(manager,'ok'),trusted);
  await assert.rejects(verifyCandidate(manager,'stale'),/newer verified/);
  manager.pendingInstall={...trusted,rollback:true};
  await assert.rejects(verifyCandidate(manager,'ok'),/newer verified/);
  manager.pendingInstall={...trusted,version:'v0.5.0-beta.29'};
  await assert.rejects(verifyCandidate(manager,'ok'),/newer verified/);
  manager.pendingInstall=trusted;
  await fs.writeFile(file,'fake');
  await save({...trusted,sha256:await checksum(file)});
  await assert.rejects(verifyCandidate(manager,'ok'),/changed/);
});

test('a hung renderer cannot block draft checks forever',async()=>{
  const windowFor=executeJavaScript=>({win:{webContents:{executeJavaScript}}});
  await flushDrafts(windowFor(async()=>true));
  await assert.rejects(flushDrafts(windowFor(()=>new Promise(()=>{})),15),/timed out/);
  await assert.rejects(flushDrafts(windowFor(async()=>{throw new Error('conflict');})),/conflict/);
});
