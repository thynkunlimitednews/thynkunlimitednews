// Thynk Unlimited - narrate every story as MP3 (woman's North American voice)
// Usage (needs Node 18+):  OPENAI_API_KEY=sk-... node gen_audio.js
// Run it in the folder that contains index.html. It creates audio/<story-id>.mp3 and skips ones that exist.
// Optional: VOICE=nova|shimmer|alloy|coral|sage  (default nova)  MODEL=tts-1-hd
const fs = require('fs');
const key = process.env.OPENAI_API_KEY;
if (!key) { console.error('Set OPENAI_API_KEY first.'); process.exit(1); }
const VOICE = process.env.VOICE || 'nova', MODEL = process.env.MODEL || 'tts-1-hd';
const s = fs.readFileSync('index.html', 'utf8');
const i = s.indexOf('var STORIES = ['), j = s.indexOf('\n];', i) + 3;
const arr = eval('(' + s.slice(i + 'var STORIES = '.length, j - 1) + ')');
fs.mkdirSync('audio', { recursive: true });
function chunks(t) { const out = []; let cur = '';
  for (const p of t.match(/[^.!?]+[.!?]+["')\]]*\s*|[^.!?]+$/g) || [t]) {
    if ((cur + p).length > 3500 && cur) { out.push(cur); cur = p; } else cur += p; }
  if (cur) out.push(cur); return out; }
(async () => {
  for (const st of arr) {
    const f = `audio/${st.id}.mp3`;
    if (fs.existsSync(f)) continue;
    const text = [st.title + '.', st.dek, ...st.body].join('\n\n');
    const bufs = [];
    for (const c of chunks(text)) {
      const r = await fetch('https://api.openai.com/v1/audio/speech', { method: 'POST',
        headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: MODEL, voice: VOICE, input: c, response_format: 'mp3',
          instructions: 'Warm, clear North American female news reader, natural pace.' }) });
      if (!r.ok) { console.error(st.id, r.status, await r.text()); process.exit(1); }
      bufs.push(Buffer.from(await r.arrayBuffer()));
    }
    fs.writeFileSync(f, Buffer.concat(bufs));
    console.log('done', st.id);
  }
})();
