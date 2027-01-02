'use strict';
// Only the main process chooses a destination. No renderer-supplied paths or commands.
const fs = require('node:fs/promises');
const path = require('node:path');
const {execFile, spawn} = require('node:child_process');
const {promisify} = require('node:util');
const {randomUUID} = require('node:crypto');
const {checksum} = require('./updates.cjs');
const {compareVersions} = require('./releases.cjs');
const exec = promisify(execFile);

function installationKind(platform, executable, image, file) {
  if (platform === 'darwin' && file.endsWith('.dmg') &&
      executable.endsWith('/Pantheon.app/Contents/MacOS/Pantheon') &&
      !executable.startsWith('/Volumes/') && !executable.includes('/AppTranslocation/')) return 'mac';
  if (platform === 'win32' && file.endsWith('.exe') && /[\\/]Pantheon\.exe$/i.test(executable)) return 'nsis';
  if (platform === 'linux' && image?.endsWith('.AppImage') && file.endsWith('.AppImage')) return 'appimage';
  if (platform === 'linux' && !image && file.endsWith('.deb') && executable.startsWith('/opt/Pantheon/')) return 'deb';
  return null;
}

async function verifyCandidate(manager, id) {
  const record = manager.pendingInstall;
  if (!record || record.id !== id || record.rollback || compareVersions(record.version, manager.version) !== 1)
    throw new Error('Download a newer verified release in this session before restarting.');
  const file = await manager.verifiedFile(id);
  if (file !== record.path || await checksum(file) !== record.sha256)
    throw new Error('The download changed. Please download the update again.');
  return record;
}

async function verifyBundle(bundle, version) {
  const read = async key => (await exec('/usr/libexec/PlistBuddy', ['-c','Print :'+key,
    path.join(bundle,'Contents/Info.plist')])).stdout.trim();
  if (!(await fs.lstat(bundle)).isDirectory() || await read('CFBundleIdentifier') !== 'ai.pantheon.desktop' ||
      await read('CFBundleShortVersionString') !== version.replace(/^v/,'') ||
      await read('CFBundleExecutable') !== 'Pantheon') throw new Error('Incorrect Pantheon app or version.');
  await exec('/usr/bin/codesign', ['--verify','--deep','--strict',bundle]);
}

async function stageMac(file, root, version) {
  const mount = path.join(root,'image');
  const staged = path.join(root,'incoming.app');
  await fs.mkdir(mount);
  await exec('/usr/bin/hdiutil',['attach','-readonly','-nobrowse','-noautoopen','-mountpoint',mount,file]);
  try {
    const source = path.join(mount,'Pantheon.app');
    await verifyBundle(source,version);
    await exec('/usr/bin/ditto',[source, staged]);
    await verifyBundle(staged,version);
  } finally {
    await exec('/usr/bin/hdiutil',['detach',mount]);
  }
}

// Positional arguments only. Wait for the actual process to exit, including its instance lock.
const unixHelper = `
set -eu
parent=$1
kind=$2
target=$3
stage=$4
profile=$5
receipt=$6
digest=$7
version=$8
attempt=0
while kill -0 "$parent" 2>/dev/null; do
  attempt=$((attempt+1))
  [ "$attempt" -lt 120 ] || exit 1
  sleep 1
done
launch() {
  if [ "$kind" = mac ]; then
    /usr/bin/open -n --env "PANTHEON_DESKTOP_USER_DATA=$profile" "$target" --args "--pantheon-update=$receipt"
  else
    "$target" "--pantheon-update=$receipt" </dev/null >/dev/null 2>&1 &
  fi
}
if [ "$kind" = deb ]; then
  test "$(sha256sum < "$stage/installer.deb" | cut -d' ' -f1)" = "$digest" || exit 1
  if ! /usr/bin/pkcon -y install-local "$stage/installer.deb"; then
    echo 'Package manager did not install the update.' >&2
  fi
  launch
  exit
fi
if [ "$kind" = mac ]; then
  incoming="$stage/incoming.app"
  /usr/bin/codesign --verify --deep --strict "$incoming" || exit 1
else
  incoming="$stage/incoming.AppImage"
  test "$(sha256sum < "$incoming" | cut -d' ' -f1)" = "$digest" || exit 1
fi
if ! mv "$target" "$stage/previous"; then launch; exit 1; fi
if ! mv "$incoming" "$target"; then
  mv "$stage/previous" "$target"
  launch
  exit 1
fi
if ! launch; then
  mv "$target" "$incoming"
  mv "$stage/previous" "$target"
  launch
  exit 1
fi
# Retain the previous bundle if the new UI never confirms its version.
marker="$profile/pantheon-update=$receipt"
attempt=0
while [ "$attempt" -lt 90 ]; do
  if [ -f "$marker" ] && [ "$(cat "$marker")" = "$version" ]; then
    rm -f "$marker"
    rm -rf "$stage/previous"
    exit 0
  fi
  attempt=$((attempt+1))
  sleep 1
done
echo 'New app did not confirm startup. Previous version retained in staging.' >&2
exit 1
`;

const windowsHelper = `
$ErrorActionPreference = 'Stop'
$p = Get-Process -Id ([int]$env:PANTHEON_PARENT) -ErrorAction SilentlyContinue
if ($p -and !$p.WaitForExit(120000)) { exit 1 }
if ((Get-FileHash -LiteralPath $env:PANTHEON_SETUP -Algorithm SHA256).Hash -ne $env:PANTHEON_SHA) { exit 1 }
$install = Start-Process -FilePath $env:PANTHEON_SETUP -ArgumentList '/S','--updated','--force-run' -Wait -PassThru
if ($install.ExitCode -ne 0) { throw 'Pantheon installer failed' }
`;

async function prepareRestart(record, profile) {
  const file = record.path;
  const kind = installationKind(process.platform, process.execPath, process.env.APPIMAGE, file);
  if (!kind) throw new Error('Choose the package matching your installation, or use Prepare installer in download history.');
  const target = kind === 'mac' ? path.resolve(process.execPath,'../../..') :
    kind === 'appimage' ? process.env.APPIMAGE : process.execPath;
  if (!path.isAbsolute(target) || (await fs.lstat(target)).isSymbolicLink())
    throw new Error('Use the original installation to update.');
  const root = await fs.mkdtemp(path.join(['mac','appimage'].includes(kind) ? path.dirname(target) : profile,'.pantheon-update-'));
  const receipt = randomUUID();
  // Never recursively delete a mounted image.
  const discard = async () => {
    try { await fs.rmdir(path.join(root,'image')); } catch (e) { if (e.code !== 'ENOENT') return; }
    await fs.rm(root,{recursive:true,force:true});
  };
  try {
    if (kind === 'mac') await stageMac(file, root, record.version);
    else if (kind === 'appimage' || kind === 'deb') {
      if (kind === 'deb') await fs.access('/usr/bin/pkcon',fs.constants.X_OK);
      const staged = path.join(root,kind === 'deb'?'installer.deb':'incoming.AppImage');
      await fs.copyFile(file,staged,fs.constants.COPYFILE_EXCL);
      if (await checksum(staged) !== record.sha256) throw new Error('Staged installer verification failed.');
      if (kind === 'appimage') await fs.chmod(staged,0o755);
    }
    return {discard, async start() {
      const log = await fs.open(path.join(root,'install.log'),'wx',0o600);
      try {
        const options = {detached:true,windowsHide:true,stdio:['ignore',log.fd,log.fd],cwd:root};
        const child = kind === 'nsis' ?
          spawn(path.join(process.env.SystemRoot,'System32','WindowsPowerShell','v1.0','powershell.exe'),
            ['-NoProfile','-NonInteractive','-Command',windowsHelper],{...options,env:{...process.env,
              PANTHEON_PARENT:String(process.pid),PANTHEON_SETUP:file,PANTHEON_SHA:record.sha256}}) :
          spawn('/bin/sh',['-c',unixHelper,'pantheon-update',String(process.pid),kind,target,root,profile,receipt,record.sha256,record.version.replace(/^v/,'')],
            {...options,env:{...process.env,PATH:'/usr/bin:/bin:/usr/sbin:/sbin'}});
        await new Promise((resolve,reject)=>{child.once('error',reject);child.once('spawn',resolve);});
        child.unref();
      } finally { await log.close(); }
    }};
  } catch (error) { await discard(); throw error; }
}

async function flushDrafts(context, timeout = 15000) {
  let timer;
  try {
    await Promise.race([
      context.win.webContents.executeJavaScript('typeof flushDrafts === "function" ? flushDrafts() : undefined'),
      new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('Draft save timed out.')),timeout);}),
    ]);
  } finally { clearTimeout(timer); }
}
module.exports = {installationKind, prepareRestart, verifyCandidate, verifyBundle, flushDrafts, unixHelper};
