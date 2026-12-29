'use strict';

// Keep raw audio in memory until a separate, explicit transcription confirmation.
const voiceDraft = (() => {
  let current = null;
  function button(label, recording = false) {
    setIconButton($('#dictate'), recording ? 'stop' : 'microphone', label);
    $('#dictate').setAttribute('aria-pressed', String(recording));
    const status = $('#voice-status');
    status.hidden = !current;
    status.textContent = recording ? 'Recording · Stop to review · Esc to discard · 2 min limit' : label;
  }
  function release(job) {
    clearTimeout(job.timer);
    job.stream?.getTracks().forEach(track => track.stop());
  }
  function cancel() {
    window.speechSynthesis?.cancel();
    const job = current;
    current = null;
    if (!job) return;
    if (job.recorder?.state === 'recording') job.recorder.stop();
    release(job);
    button('Dictate a draft');
  }
  async function transcribe(job, audio) {
    if (!audio.size || audio.size > 24 * 1024 * 1024) throw new Error('No audio or recording exceeds 24 MiB.');
    button('Review recording');
    const host = state.info.remote ? 'the remote project' : 'this project';
    const consent = await confirmChoice('Transcribe this recording?',
      'Send audio to OpenAI · ' + job.model + ' for transcription? Audio and transcript are saved in ' + host +
      '. Charges may apply. Only the draft will change.', 'Transcribe');
    if (!consent || current !== job) return;
    button('Transcribing…');
    const data = await new Promise((resolve,reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(audio);
    });
    if (current !== job) return;
    const file = await api('/api/desktop/attachments', {name:'dictation.webm',data});
    if (current !== job) return;
    const result = await api('/api/media/transcribe', {id:file.id,provider:'openai',model:job.model});
    if (current !== job) return;
    const input = $('#prompt');
    if (job.draft !== input.value || job.edit !== state.edits.get(state.selected) || state.sending) {
      info('Transcript · draft changed', element('pre','',result.text));
      return;
    }
    input.setRangeText(result.text,job.start,job.end,'end');
    input.focus();
    input.dispatchEvent(new Event('input',{bubbles:true}));
  }
  async function toggle() {
    if (current) {
      if (current.recorder?.state === 'recording') {
        current.recorder.stop();
        release(current);
      }
      return;
    }
    if (state.offline || state.sending || !state.selected) throw new Error('Open a connected conversation first.');
    window.speechSynthesis?.cancel();
    const input = $('#prompt');
    const job = current = {draft:input.value,edit:state.edits.get(state.selected),
      start:input.selectionStart,end:input.selectionEnd};
    button('Preparing microphone…');
    try {
      const config = await api('/api/media');
      if (current !== job) return;
      job.model = config.settings?.audio_model;
      if (!job.model || !config.health?.audio || ['missing','disabled','unsupported'].includes(config.health.audio.state)) {
        if (await confirmChoice('Set up dictation','Configure OpenAI audio transcription in Media first.','Open Media') && current === job)
          openIrisSettings();
        cancel();
        return;
      }
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder?.isTypeSupported('audio/webm'))
        throw new Error('Microphone recording is unavailable. Use /media to transcribe a file.');
      await native.prepareMicrophone();
      if (current !== job) return;
      job.stream = await navigator.mediaDevices.getUserMedia({audio:true,video:false});
      if (current !== job) return release(job);
      const chunks = [];
      const recorder = job.recorder = new MediaRecorder(job.stream,{mimeType:'audio/webm'});
      recorder.ondataavailable = event => chunks.push(event.data);
      recorder.onerror = () => { if (current === job) {cancel();toast('Recording failed.');} };
      recorder.onstop = async () => {
        release(job);
        if (current !== job) return;
        try { await transcribe(job,new Blob(chunks,{type:'audio/webm'})); }
        catch(error) { if (current === job) toast(errorText(error)); }
        finally { if (current === job) cancel(); }
      };
      recorder.start();
      job.timer = setTimeout(() => { if (current === job) toggle(); },120000);
      button('Stop dictation',true);

    } catch(error) {
      if (current === job) {cancel();throw error;}
    }
  }
  function readReply() {
    const speech = window.speechSynthesis;
    if (speech?.speaking) {speech.cancel();return;}
    const reply = state.detail?.messages?.filter(m=>m.role==='assistant').at(-1)?.text;
    if (!reply) return toast('There is no reply to read yet.');
    const chinese = /[\u4e00-\u9fff]/.test(reply);
    const voices = speech?.getVoices().filter(voice=>voice.localService) || [];
    const voice = voices.find(item=>item.lang.toLowerCase().startsWith(chinese?'zh':'en')) ||
      (!chinese && voices.find(item=>item.default));
    if (!voice) return toast('No compatible local voice found. Check your system speech settings.');
    const utterance = new SpeechSynthesisUtterance(reply);
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.onerror = event => {
      if (!['canceled','interrupted'].includes(event.error)) toast('Speech playback unavailable.');
    };
    speech.speak(utterance);
    toast('Reading the last reply · Esc to stop');
  }
  function bind() {
    window.speechSynthesis?.getVoices();
    action($('#dictate'),toggle);
    document.addEventListener('keydown',event=>{
      if (event.key === 'Escape') window.speechSynthesis?.cancel();
      if (event.key === 'Escape' && current?.recorder?.state === 'recording') cancel();
    });
    document.addEventListener('visibilitychange',()=>{if(document.hidden) cancel();});
    window.addEventListener('pagehide',cancel);
  }
  return {bind,toggle,cancel,readReply,busy:()=>!!current};
})();
