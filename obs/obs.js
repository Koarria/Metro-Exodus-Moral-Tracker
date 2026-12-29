'use strict';
const counter = document.getElementById('counter');
let last = '', busy = false;
function render(data) {
  if (!data || !Array.isArray(data.parts) || !data.parts.length) {
    counter.hidden = true; last = ''; return;
  }
  const key = JSON.stringify(data);
  if (key === last) return;
  const s = data.style;
  const fragment = document.createDocumentFragment();
  for (const text of data.parts) {
    const node = document.createElement('span');
    node.textContent = text;
    fragment.append(node);
  }
  counter.replaceChildren(fragment);
  Object.assign(counter.style, {
    color: s.color, fontSize: s.size + 'px', fontFamily: s.font + ', sans-serif',
    fontWeight: s.bold ? '700' : '400', gap: s.gap + 'px',
    justifyContent: ({left:'flex-start',center:'center',right:'flex-end'})[s.align] || 'flex-start',
    webkitTextStroke: (s.outline ? s.outline_width : 0) + 'px ' + s.outline_color,
    textShadow: s.shadow ? '0 2px 6px rgba(0,0,0,.9)' : 'none'
  });
  counter.hidden = false; last = key;
}
async function poll() {
  if (busy) return;
  busy = true;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 2000);
  try {
    const result = await fetch('/state', {cache:'no-store',signal:controller.signal});
    if (!result.ok) throw new Error('HTTP '+result.status);
    render(await result.json());
  } catch { render(null); }
  finally { clearTimeout(timer); busy = false; }
}
poll();
setInterval(poll, 350);
