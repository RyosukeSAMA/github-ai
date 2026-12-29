'use strict';
const {_electron:electron}=require('playwright');
const {expect}=require('playwright/test');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs/promises');
const os=require('node:os');

async function main(){
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'pantheon-composer-'));
  const project=path.join(root,'sample');
  await fs.mkdir(project);
  const env={...process.env,PANTHEON_DESKTOP_TEST:'1',PANTHEON_DESKTOP_WORKSPACE:project,
    PANTHEON_DESKTOP_USER_DATA:path.join(root,'profile'),PANTHEON_DATA_DIR:path.join(root,'data'),
    PANTHEON_STATE_MODE:'workspace',PANTHEON_MODEL_DOCS_SYNC:'0'};
  for(const name of ['OPENAI_API_KEY','GEMINI_API_KEY','ANTHROPIC_API_KEY','DEEPSEEK_API_KEY','PANTHEON_CONFIG','PANTHEON_DESKTOP_TOKEN'])delete env[name];
  const exe=process.env.PANTHEON_TEST_EXECUTABLE;
  const loader=path.join(path.dirname(require.resolve('playwright-core/package.json')),'lib','server','electron','loader.js');
  const app=await electron.launch({executablePath:exe||require('electron'),args:exe?['-r',loader]:[path.join(__dirname,'..')],env});
  try {
    const page=await app.firstWindow();
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    page.setDefaultTimeout(7000);
    await expect(page.locator('#connection-state')).toHaveText('Local connected',{timeout:30000});
    await page.locator('#new-task').click();
    const prompt=page.locator('#prompt'), menu=page.locator('#slash-list');
    await expect(prompt).toBeVisible();
    await page.locator('#whats-new-open').click();
    await page.getByRole('button',{name:'Show commands',exact:true}).click();
    await expect(menu).toBeVisible();
    await prompt.press('Escape');
    await prompt.fill('/th');
    await expect(menu).toBeVisible();
    await prompt.press('Escape');
    await expect(menu).toBeHidden();
    await prompt.fill('/ath');
    await prompt.press('Enter');
    await expect(page.locator('#mode')).toHaveValue('role:athena');
    await expect(prompt).toHaveValue('');
    await prompt.fill('/think');
    await prompt.press('Enter');
    await page.locator('#info-dialog').getByRole('button',{name:'HIGH',exact:true}).click();
    await expect(page.locator('#thinking-level')).toHaveValue('high');
    await page.evaluate(()=>state.detail.messages.push({role:'user',text:'请帮我检查这个项目的安装步骤。'}));
    await prompt.fill('请帮我');
    await expect(page.locator('#completion-ghost')).toBeVisible();
    if (process.env.PANTHEON_COMPOSER_PREVIEW) await page.screenshot({scale:'css',path:path.join(process.env.PANTHEON_COMPOSER_PREVIEW,'tab.png')});
    await prompt.press('Tab');
    await expect(prompt).toHaveValue('请帮我检查这个项目的安装步骤。');
    await prompt.fill('/pl');
    await prompt.press('Tab');
    await expect(page.locator('#info-title')).toHaveText('Plugins & connections');
    await page.getByRole('button',{name:'Connect server'}).click();
    await expect(page.locator('#info-title')).toHaveText('Add MCP server');
    const dialog=page.locator('#info-dialog');
    await dialog.getByLabel('Name',{exact:true}).fill('Fixture MCP');
    await dialog.getByLabel('Transport').selectOption('streamable_http');
    await dialog.getByLabel('Server URL').fill('http://127.0.0.1:1/mcp');
    await dialog.getByRole('button',{name:'Save server'}).click();
    await expect(page.locator('#capability-content')).toContainText('Fixture MCP');
    await page.locator('[data-view=work]').click();
    await prompt.fill('/suggest');
    await prompt.press('Enter');
    await page.locator('.suggestion-choice').last().click();
    await prompt.fill('请帮我');
    await expect(page.locator('#completion-ghost')).toBeHidden();
    await prompt.fill('/memo');
    await prompt.dispatchEvent('keydown',{key:'Enter',isComposing:true});
    await expect(prompt).toHaveValue('/memo');
    await prompt.press('Escape');
    await prompt.fill('Keep this draft');
    await page.locator('#slash-open').click();
    await expect(menu).toBeVisible();
    await prompt.press('Escape');
    await expect(prompt).toHaveValue('Keep this draft');
    await page.locator('#plugins-open').click();
    await expect(dialog).toContainText('Fixture MCP');
    await dialog.getByRole('button',{name:'Remove',exact:true}).click();
    await dialog.getByRole('button',{name:'Remove server'}).click();
    await expect(page.locator('#info-title')).toHaveText('Plugins & connections');
    await expect(dialog).not.toContainText('Fixture MCP');
    await page.keyboard.press('Escape');
    // Replace IPC and the audio source before any test recording. No device or provider access.
    await app.evaluate(({ipcMain})=>{
      ipcMain.removeHandler('desktop:microphone');
      ipcMain.handle('desktop:microphone',()=>true);
    });
    await page.evaluate(()=>{
      window.received=[];
      const original=api;
      api=async (target,body,method)=>{
        if(target.endsWith('/completion')){
          if(!body)return {selection:'fixture',provider:'demo',model:'test',host:'local'};
          window.received.push('prediction');
          return new Promise(resolve=>{window.resolvePrediction=resolve;});
        }
        if(target==='/api/media')return {settings:{audio_model:'test'},health:{audio:{state:'verified'}}};
        if(target==='/api/desktop/attachments'){window.received.push('upload');return {id:'fixture'};}
        if(target==='/api/media/transcribe'){window.received.push('transcribe');return {text:'听写测试'};}
        return original(target,body,method);
      };
      Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>({
        getTracks:()=>[{stop(){window.trackStopped=true;}}]
      })}});
      window.MediaRecorder=class {
        static isTypeSupported(){return true;}
        start(){this.state='recording';}
        stop(){this.state='inactive';this.ondataavailable({data:new Blob(['test'])});queueMicrotask(()=>this.onstop());}
      };
    });
    const mic=page.locator('#dictate');
    await prompt.fill('');
    await mic.click();
    await expect(mic).toHaveAttribute('aria-pressed','true');
    await page.keyboard.press('Escape');
    await expect(mic).toHaveAttribute('aria-pressed','false');
    assert.equal(await page.evaluate(()=>window.trackStopped),true);
    await mic.click();
    await mic.click();
    await dialog.getByRole('button',{name:'Cancel'}).click();
    assert.deepEqual(await page.evaluate(()=>window.received),[]);
    await mic.click();
    await mic.click();
    await dialog.getByRole('button',{name:'Transcribe',exact:true}).click();
    await expect(prompt).toHaveValue('听写测试');
    await prompt.fill('/suggest');
    await prompt.press('Enter');
    await page.locator('.suggestion-choice').nth(1).click();
    await dialog.getByRole('button',{name:'Enable predictions'}).click();
    await prompt.fill('Test prediction');
    await page.waitForFunction(()=>!!window.resolvePrediction);
    await prompt.fill('Changed draft');
    await page.evaluate(()=>{window.resolvePrediction({suffix:'outdated'});window.resolvePrediction=null;});
    await expect(page.locator('#completion-ghost')).toBeHidden();
    await expect(prompt).toHaveValue('Changed draft');
    await page.waitForFunction(()=>!!window.resolvePrediction);
    await page.evaluate(()=>window.resolvePrediction({suffix:'continuation'}));
    await expect(page.locator('#completion-ghost')).toBeVisible();
    await prompt.press('Tab');
    await expect(prompt).toHaveValue('Changed draft continuation');
    await page.evaluate(()=>{
      const voice={lang:'zh-CN',localService:true};
      Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{
        getVoices:()=>[voice],speak:msg=>{window.spoken=msg.text;},cancel:()=>{window.spoken=null;}
      }});
      window.SpeechSynthesisUtterance=class {constructor(text){this.text=text;}};
      state.detail.messages.push({role:'assistant',text:'请检查安装步骤。'});
    });
    await prompt.fill('/read');
    await prompt.press('Enter');
    assert.equal(await page.evaluate(()=>window.spoken),'请检查安装步骤。');
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(()=>window.spoken),null);
    await prompt.fill('/');
    await expect(menu).toBeVisible();
    if(process.env.PANTHEON_COMPOSER_PREVIEW){
      await expect(page.locator('#toast')).toBeHidden({timeout:6000});
      await page.screenshot({scale:'css',path:path.join(process.env.PANTHEON_COMPOSER_PREVIEW,'commands.png')});
    }
    await prompt.press('Escape');
    await app.evaluate(({BrowserWindow})=>BrowserWindow.getAllWindows()[0].setSize(820,700));
    await page.waitForFunction(()=>innerWidth<=830);
    const bounds=await page.locator('.composer-tools').evaluate(el=>[el.scrollWidth,el.clientWidth]);
    assert.ok(bounds[0]<=bounds[1]+1,'Composer tools must fit the smallest window');
    if(process.env.PANTHEON_COMPOSER_PREVIEW)await page.screenshot({scale:'css',path:path.join(process.env.PANTHEON_COMPOSER_PREVIEW,'compact.png')});
    assert.equal(await page.evaluate(()=>state.runs.length),0);
    assert.deepEqual(errors,[]);
    console.log('Composer keyboard, bilingual suggestions, role, plugin and draft checks passed');
  }finally{await app.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
