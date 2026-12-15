'use strict';
// A loopback OpenAI-compatible provider checks the packaged renderer, IPC and
// runtime together. The fixture has no real API keys and never runs a chat.
const {_electron: electron} = require('playwright');
const {expect} = require('playwright/test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const repo = path.resolve(__dirname, '../..');

async function main() {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'pantheon-media-'));
  const project = path.join(root, 'Test media');
  await fs.mkdir(project);
  const pdf = path.join(root, 'sample.pdf'), wav = path.join(root, 'sample.wav');
  await fs.writeFile(pdf, '%PDF-1.7\nsample\n');
  await fs.writeFile(wav, 'RIFF0000WAVEdata');
  const calls = [];
  const provider = http.createServer((req,res) => {
    req.resume();
    req.on('end', () => {
      calls.push(req.url);
      res.setHeader('Content-Type','application/json');
      if (req.url === '/v1/responses') {
        if (calls.length === 1) {
          res.statusCode = 429;
          res.end(JSON.stringify({error:{message:'hidden-test-body'}}));
        } else res.end(JSON.stringify({id:'resp_fixture',object:'response',status:'completed',output:[
          {type:'message',id:'msg_fixture',role:'assistant',status:'completed',content:[
            {type:'output_text',text:'Sample file summary',annotations:[]}
          ]}
        ]}));
      } else if (req.url === '/v1/audio/transcriptions') res.end(JSON.stringify({text:'Sample transcription'}));
      else if (req.url === '/v1/images/generations') res.end(JSON.stringify({created:1,data:[
        {b64_json:'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='}
      ]}));
      else {res.statusCode=404;res.end('{}');}
    });
  });
  await new Promise(resolve=>provider.listen(0,'127.0.0.1',resolve));
  const url='http://127.0.0.1:'+provider.address().port+'/v1';
  const env={...process.env,PANTHEON_DESKTOP_TEST:'1',PANTHEON_DESKTOP_WORKSPACE:project,
    PANTHEON_DESKTOP_USER_DATA:path.join(root,'profile'),PANTHEON_DATA_DIR:path.join(root,'data'),
    PANTHEON_STATE_MODE:'workspace',PANTHEON_MODEL_DOCS_SYNC:'0'};
  for(const key of ['OPENAI_API_KEY','GEMINI_API_KEY','ANTHROPIC_API_KEY','DEEPSEEK_API_KEY','PANTHEON_CONFIG','PANTHEON_DESKTOP_TOKEN'])delete env[key];
  let app;
  try {
    const exe=process.env.PANTHEON_TEST_EXECUTABLE;
    const loader=path.join(path.dirname(require.resolve('playwright-core/package.json')),'lib','server','electron','loader.js');
    app=await electron.launch({executablePath:exe||require('electron'),args:exe?['-r',loader]:[path.join(repo,'desktop')],env});
    await app.evaluate(({dialog},files)=>{
      dialog.showOpenDialog=async(_win,options)=>{
        if(options.properties.includes('multiSelections'))throw Error('Expected a single file');
        return {canceled:false,filePaths:[files.shift()]};
      };
    },[pdf,pdf,pdf,wav]);
    const page=await app.firstWindow();
    const errors=[];
    page.on('pageerror',error=>errors.push(String(error)));
    page.setDefaultTimeout(10000);
    await expect(page.locator('#connection-state')).toHaveText('Local connected',{timeout:30000});
    if(exe)assert.equal((await page.evaluate(()=>window.pantheonDesktop.info())).packaged,true);
    const sessions=()=>page.evaluate(async()=>(await window.pantheonDesktop.api('/api/desktop/sessions')).sessions.length);
    const before=await sessions();
    await page.locator('[data-view=capabilities]').click();
    await page.locator('[data-cap=media]').click();
    const panel=kind=>page.locator('[data-media='+kind+']');
    const badge=kind=>panel(kind).locator('.health-badge');
    await expect(panel('vision').getByText(/Test with a file/)).toBeDisabled();
    const audio=page.getByLabel('Transcription model (OpenAI)');
    await audio.fill('draft-audio');
    await page.getByText('Manage provider connections',{exact:true}).click();
    await page.locator('#provider').selectOption('openai');
    await page.locator('#base-url').fill(url);
    await page.locator('#api-key').fill('fixture-only-never-send');
    await page.locator('#save-connection').click();
    await expect(page.locator('#connection-message')).toContainText('Connection saved');
    await page.keyboard.press('Escape');
    await expect(badge('vision')).toHaveText('Not tested');
    await expect(audio).toHaveValue('draft-audio');
    await panel('audio').getByText('Save audio settings').click();
    await expect(panel('audio').getByRole('status')).toContainText('Saved draft-audio');
    // Require an explicit loopback connection before consenting to any request.
    await page.getByText('Manage provider connections',{exact:true}).click();
    await page.locator('#provider').selectOption('openai');
    await expect(page.locator('#base-url')).toHaveValue(url);
    await page.keyboard.press('Escape');
    const info=page.locator('#info-dialog');
    // The provider client loads on first use. Wait for the async action, not
    // merely the closing of the confirmation dialog, before checking evidence.
    async function check(kind,confirm=true) {
      await panel(kind).getByRole('button',{name:/· paid/}).click();
      await expect(info).toContainText('shared budget');
      await info.getByRole('button',{name:confirm?'Confirm paid request':'Cancel',exact:true}).click();
      await expect(panel(kind).locator('.media-controls button'))
        .not.toHaveAttribute('aria-busy','true',{timeout:30000});
    }
    await check('vision',false);
    assert.equal(calls.length,0);
    await check('vision');
    assert.deepEqual(calls,['/v1/responses']);
    await expect(badge('vision')).toHaveText('Test failed');
    await expect(panel('vision').getByRole('status')).toContainText('quota');
    await expect(panel('vision').getByRole('status')).not.toContainText('hidden-test-body');
    await check('vision');
    await expect(info).toContainText('Sample file summary');
    await page.keyboard.press('Escape');
    await expect(badge('vision')).toHaveText('Verified');
    await expect(badge('image')).toHaveText('Not tested');
    await check('audio');
    await expect(info).toContainText('Sample transcription');
    await page.keyboard.press('Escape');
    await page.getByLabel('Image prompt').fill('A single iris');
    await check('image');
    await expect(info.locator('img')).toHaveJSProperty('naturalWidth',1);
    await page.keyboard.press('Escape');
    await page.locator('[data-cap=media]').click();
    for(const kind of ['image','vision','audio'])await expect(badge(kind)).toHaveText('Verified');
    assert.deepEqual(calls,['/v1/responses','/v1/responses','/v1/audio/transcriptions','/v1/images/generations']);
    assert.equal(await sessions(),before);
    assert.deepEqual(errors,[]);
    console.log('MEDIA_PASS · connection refresh, separate saves, cancel, 429, PDF, audio and image. No new chat.');
  } finally {
    provider.closeAllConnections();
    provider.close();
    if(app)await app.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
