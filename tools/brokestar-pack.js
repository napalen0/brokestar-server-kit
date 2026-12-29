// Pictures and sounds the build kept out of the page (its `file:` references). The page opens at once with empty pictures; the game
// hands ui/<page>.pack over right behind it. Every <img> already shown and every object given to fill() then gets the real file.
// Pictures of many pages (cars, weapons) are in ui/pictures.lib, and a page asks for one by name: picture(), show(), img().
const BrokestarPack = (() => {
  const mark = '#bs:', parts = [], waiting = [];
  // The launcher keeps the bag and the phone ready with their files inside, checked against the page's own checksum.
  let files = window.BrokestarReadyPack, got = 0, finish;
  const ready = new Promise(done => { finish = done; });
  const real = value => {
    const at = typeof value === 'string' ? value.indexOf(mark) : -1;
    return at < 0 ? value : files[value.slice(at + mark.length)] ?? value;
  };
  const put = object => { for (const key of Object.keys(object)) object[key] = real(object[key]); };
  const arrived = () => {
    waiting.forEach(put);
    for (const img of document.querySelectorAll('img[src*="' + mark + '"]')) img.src = real(img.src);
    finish();
  };
  if (files) document.addEventListener('DOMContentLoaded', arrived);
  window.Brokestar?.on?.('bs:pack:1', text => {
    const at = text.indexOf(':'), [i, count] = text.slice(0, at).split('/').map(Number);
    if (files || !(i >= 1 && i <= count) || parts[i] !== undefined) return;
    parts[i] = text.slice(at + 1);
    if (++got < count) return;
    files = JSON.parse(parts.join(''));
    parts.length = 0;
    arrived();
  });
  const asked = new Map();
  window.Brokestar?.on?.('bs:picture:1', text => {
    const [, name, i, count, part] = /^(\S+) (\d+)\/(\d+):([^]*)$/.exec(text) ?? [], job = asked.get(name);
    if (!job?.done) return;
    job.parts[i] = part;
    if (job.parts.filter(p => p !== undefined).length < +count) return;
    job.done(job.parts.join(''));
    job.done = job.parts = null;
  });
  // The address of a picture of the library; '' if it has none of this name. Asked for once per opening.
  const picture = name => {
    if (!asked.has(name)) {
      const job = {parts: []};
      asked.set(name, job);
      job.src = new Promise(done => {
        job.done = done;
        const lost = () => { if (job.done === done) { asked.delete(name); done(''); } };
        if (window.Brokestar?.send?.('bs:picture:1', String(name))) setTimeout(lost, 8000); else lost();
      }).then(src => job.now = src);
    }
    return asked.get(name).src;
  };
  const show = (img, name) => {
    img.dataset.picture = name;
    img.removeAttribute('src');
    picture(name).then(src => { if (src && img.dataset.picture === name) img.src = src; });
  };
  return Object.freeze({
    picture, show,
    // The same for a page that writes its HTML as text.
    img(name) {
      const now = asked.get(name)?.now;
      if (!now) picture(name).then(src => {
        if (src) for (const img of document.querySelectorAll('img[data-picture]')) if (img.dataset.picture === name) img.src = src;
      });
      return `<img data-picture="${name}"${now ? ` src="${now}"` : ''} alt="">`;
    },
    // One file of the page's own pack, for what is not a picture on screen.
    file: name => ready.then(() => files[name]),
    fill(object) { if (files) put(object); else waiting.push(object); return object; },
    // For the first picture on screen: when the files are in, or after `ms` whatever happens.
    soon: ms => Promise.race([ready, new Promise(done => setTimeout(done, ms))])
  });
})();
