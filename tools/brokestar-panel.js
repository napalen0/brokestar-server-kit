// Include once, after the launcher has installed window.Brokestar.
(() => {
  'use strict';
  if (window.BrokestarPanel || !window.Brokestar?.on) return;
  const bridge = window.Brokestar, prefix = 'bs:panel:1:';
  const pending = new Map(), listeners = new Map();
  const encoder = new TextEncoder(), decoder = new TextDecoder('utf-8', {fatal:true, ignoreBOM:true});
  let seq = 0, closed = false;
  const valid = name => typeof name === 'string' && /^[A-Za-z0-9_.:-]{1,64}$/.test(name) && !name.startsWith(prefix);
  const numeric = v => Number.isFinite(v) && Math.abs(v) <= Number.MAX_SAFE_INTEGER;

  function encode(value) {
    let budget = 256, bytes = 4096;
    const string = s => {
      if (s.length > 4096 || s.includes('\0')) throw Error('invalid_string');
      const n = encoder.encode(s).length;
      if ((bytes -= n) < 0) throw Error('too_large');
      return n + ':' + s;
    };
    function pack(v, depth) {
      if (--budget < 0 || depth > 10) throw Error('too_complex');
      if (v === null) return 'N';
      if (typeof v === 'string') return 'S' + string(v);
      if (typeof v === 'boolean') return v ? 'T' : 'F';
      if (numeric(v)) return 'D' + v + ':';
      if (Array.isArray(v)) {
        if (v.length > budget || Object.keys(v).length !== v.length) throw Error('invalid_array');
        return 'A' + v.length + ':' + Array.from(v, item => pack(item, depth + 1)).join('');
      }
      if (typeof v !== 'object' || ![Object.prototype, null].includes(Object.getPrototypeOf(v))) throw Error('invalid_value');
      const fields = Object.keys(v);
      if (fields.length > budget) throw Error('too_complex');
      return 'O' + fields.length + ':' + fields.map(key => string(key) + pack(v[key], depth + 1)).join('');
    }
    return pack(value, 0);
  }

  function decode(text) {
    const bytes = encoder.encode(text);
    let pos = 0, budget = 256;
    function number() {
      const end = bytes.indexOf(58, pos);
      if (end <= pos) throw Error('bad_number');
      const n = Number(decoder.decode(bytes.subarray(pos, end)));
      pos = end + 1;
      if (!numeric(n)) throw Error('bad_number');
      return n;
    }
    function count(max) {
      const n = number();
      if (!Number.isInteger(n) || n < 0 || n > max) throw Error('bad_length');
      return n;
    }
    function string() {
      const n = count(bytes.length - pos);
      if (pos + n > bytes.length) throw Error('bad_string');
      const s = decoder.decode(bytes.subarray(pos, pos + n));
      pos += n;
      return s;
    }
    function unpack(depth) {
      if (--budget < 0 || depth > 10) throw Error('too_complex');
      switch (String.fromCharCode(bytes[pos++])) {
        case 'N': return null;
        case 'T': return true;
        case 'F': return false;
        case 'S': return string();
        case 'D': return number();
        case 'A': return Array.from({length:count(budget)}, () => unpack(depth + 1));
        case 'O': {
          const n = count(budget), obj = Object.create(null);
          for (let i=0; i<n; i++) obj[string()] = unpack(depth + 1);
          return obj;
        }
        default: throw Error('bad_type');
      }
    }
    const result = unpack(0);
    if (pos !== bytes.length) throw Error('trailing_data');
    return result;
  }

  function finish(id, ok, value) {
    const job = pending.get(id);
    if (!job) return;
    pending.delete(id);
    clearTimeout(job.timer);
    if (ok) job.resolve(value);
    else job.reject(Error(value));
  }
  bridge.on(prefix + 'reply', text => {
    const m = /^([1-9]\d*)\n(ok|error)\n([\s\S]*)$/.exec(text);
    if (!m || !pending.has(m[1])) return;
    if (m[2] === 'error') return finish(m[1], false, m[3]);
    try { finish(m[1], true, decode(m[3])); }
    catch { finish(m[1], false, 'invalid_reply'); }
  });
  bridge.on(prefix + 'event', text => {
    const split = text.indexOf('\n'), handlers = listeners.get(text.slice(0, split));
    if (!handlers || split < 1) return;
    const payload = decode(text.slice(split + 1));
    for (const fn of [...handlers]) {
      try { fn(payload); } catch (e) { console.error(e); }
    }
  });
  function dispose() {
    closed = true;
    for (const id of pending.keys()) finish(id, false, 'closed');
    listeners.clear();
  }
  window.addEventListener('pagehide', dispose, {once:true});
  window.BrokestarPanel = Object.freeze({
    request(name, data = null, timeoutMs = 3000) {
      return new Promise((resolve, reject) => {
        if (closed) throw Error('closed');
        if (!valid(name) || !Number.isInteger(timeoutMs) || timeoutMs < 100 || timeoutMs > 30000) throw Error('invalid_request');
        if (pending.size >= 12) throw Error('busy');
        const id = String(++seq), body = id + '\n' + name + '\n' + encode(data);
        if (encoder.encode(body).length > 4096) throw Error('too_large');
        const timer = setTimeout(() => finish(id, false, 'timeout'), timeoutMs);
        pending.set(id, {resolve, reject, timer});
        try {
          if (!bridge.send(prefix + 'request', body)) finish(id, false, 'not_sent');
        } catch { finish(id, false, 'not_sent'); }
      });
    },
    on(name, fn) {
      if (closed || !valid(name) || typeof fn !== 'function') throw Error('invalid_subscription');
      if (!listeners.has(name)) listeners.set(name, new Set());
      const set = listeners.get(name);
      set.add(fn);
      return () => { set.delete(fn); if (!set.size && listeners.get(name) === set) listeners.delete(name); };
    },
    close(value) { dispose(); bridge.close(value); }
  });
})();
