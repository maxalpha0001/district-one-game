// The shared server behind the open chats, the founders' inbox and the gallery.
// Live mode: Supabase (public/server.json holds the project URL and anon key; supabase/schema.sql sets it up).
//   Visitors are signed in anonymously and invisibly: no account, no email. The database itself enforces
//   the one-message-a-minute rule, text-only messages up to 500 characters, and image-only uploads under 5 MB.
// Preview mode (no server configured): everything is kept in this browser and shared between its tabs, so
//   the rooms can be tried before the server exists. Nothing leaves the device.
export const COOLDOWN = 60;          // seconds between messages, per visitor
export const MAX_LEN = 500;
export const MAX_IMG = 5 * 1024 * 1024;

const ADJ = ['Velvet', 'Amber', 'Smoky', 'Golden', 'Quiet', 'Midnight', 'Honey', 'Copper', 'Silky', 'Roasted', 'Iced', 'Toasted', 'Hazel', 'Misty', 'Saffron', 'Cocoa', 'Mellow', 'Bold', 'Dusky', 'Sunny'];
const NOUN = ['Cortado', 'Crema', 'Latte', 'Bean', 'Mocha', 'Ristretto', 'Matcha', 'Brew', 'Macchiato', 'Pour-over', 'Espresso', 'Foam', 'Kalita', 'Affogato', 'Yuzu', 'Cardamom', 'Roast', 'Drip', 'Tonic', 'Grinder'];
function randomName() { const r = (a) => a[Math.floor(Math.random() * a.length)]; return `${r(ADJ)} ${r(NOUN)} ${10 + Math.floor(Math.random() * 90)}`; }

export class Backend {
  constructor(base) { this.base = base; this.mode = 'preview'; this.ready = this.init(); }
  async init() {
    this.name = localStorage.getItem('d1-name') || randomName(); localStorage.setItem('d1-name', this.name);
    this.uid = localStorage.getItem('d1-uid') || crypto.randomUUID(); localStorage.setItem('d1-uid', this.uid);
    let cfg = {};
    try { cfg = await (await fetch(this.base + 'server.json', { cache: 'no-cache' })).json(); } catch { /* preview */ }
    if (cfg.supabaseUrl && cfg.supabaseAnonKey) {
      try {
        const { createClient } = await import('@supabase/supabase-js');
        this.sb = createClient(cfg.supabaseUrl, cfg.supabaseAnonKey, { auth: { persistSession: true, storageKey: 'd1-auth' } });
        let { data: { session } } = await this.sb.auth.getSession();
        if (!session) { const r = await this.sb.auth.signInAnonymously(); if (r.error) throw r.error; session = r.data.session; }
        this.uid = session.user.id; this.mode = 'live';
      } catch (e) { console.warn('server unavailable, preview mode', e); this.sb = null; }
    }
    if (this.mode === 'preview') { this.bc = new BroadcastChannel('d1-preview'); this.mem = { gallery: [] }; }
    return this;
  }
  get live() { return this.mode === 'live'; }
  // ---------------------------------------------------------------- cooldown (the server enforces it too)
  waitLeft(key) { const t = +localStorage.getItem('d1-last-' + key) || 0; return Math.max(0, Math.ceil(COOLDOWN - (Date.now() - t) / 1000)); }
  stamp(key) { localStorage.setItem('d1-last-' + key, Date.now()); }
  // ---------------------------------------------------------------- open chat
  async messages(room) {
    await this.ready;
    if (this.live) {
      const { data, error } = await this.sb.from('messages').select('id, room, name, body, created_at, uid').eq('room', room).order('created_at', { ascending: false }).limit(100);
      if (error) throw error; return data.reverse();
    }
    return JSON.parse(localStorage.getItem('d1-pv-' + room) || '[]');
  }
  subscribe(room, cb) {
    if (this.live) {
      const ch = this.sb.channel('room-' + room).on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'messages', filter: `room=eq.${room}` }, (p) => cb(p.new)).subscribe();
      return () => this.sb.removeChannel(ch);
    }
    const h = (e) => { if (e.data.room === room && e.data.kind === 'msg') cb(e.data.msg); };
    this.bc.addEventListener('message', h); return () => this.bc.removeEventListener('message', h);
  }
  async send(room, body) {
    await this.ready;
    body = body.replace(/\s+$/g, '').slice(0, MAX_LEN);
    if (!body.trim()) throw new Error('empty');
    const left = this.waitLeft('chat'); if (left) throw new Error(`wait ${left}`);
    let msg;
    if (this.live) {
      const { data, error } = await this.sb.from('messages').insert({ room, name: this.name, body }).select().single();
      if (error) throw new Error(/cooldown/i.test(error.message) ? 'wait 60' : error.message); msg = data;
    } else {
      msg = { id: crypto.randomUUID(), room, name: this.name, body, created_at: new Date().toISOString(), uid: this.uid };
      const all = JSON.parse(localStorage.getItem('d1-pv-' + room) || '[]'); all.push(msg); localStorage.setItem('d1-pv-' + room, JSON.stringify(all.slice(-100)));
      this.bc.postMessage({ kind: 'msg', room, msg });
    }
    this.stamp('chat'); return msg;
  }
  // ---------------------------------------------------------------- founders' board (table 4)
  // Posts are public; the optional contact detail is readable only by the founders (dashboard).
  // Everyone gets one vote per post, up or down; the database keeps the counts.
  async founderPosts() {
    await this.ready;
    if (this.live) {
      const { data, error } = await this.sb.from('founder_messages').select('id, name, topic, body, created_at, up, down').order('created_at', { ascending: false }).limit(300);
      if (error) throw error; return data;
    }
    return JSON.parse(localStorage.getItem('d1-pv-board') || '[]');
  }
  async myVotes() {
    await this.ready;
    if (this.live) {
      const { data, error } = await this.sb.from('founder_votes').select('post_id, value');
      if (error) throw error; return new Map(data.map((v) => [v.post_id, v.value]));
    }
    return new Map(Object.entries(JSON.parse(localStorage.getItem('d1-pv-votes') || '{}')));
  }
  // value: 1, -1, or 0 to take the vote back. prev: the vote this visitor had before.
  async vote(postId, value, prev) {
    await this.ready;
    if (this.live) {
      const t = this.sb.from('founder_votes');
      const { error } = !value ? await t.delete().eq('post_id', postId)
        : prev ? await t.update({ value }).eq('post_id', postId)
        : await t.insert({ post_id: postId, value });
      if (error) throw error;
      const r = await this.sb.from('founder_messages').select('up, down').eq('id', postId).single();
      if (r.error) throw r.error; return r.data;
    }
    const votes = JSON.parse(localStorage.getItem('d1-pv-votes') || '{}'), posts = JSON.parse(localStorage.getItem('d1-pv-board') || '[]');
    if (value) votes[postId] = value; else delete votes[postId];
    const p = posts.find((x) => x.id === postId);
    if (p) { if (prev === 1) p.up--; if (prev === -1) p.down--; if (value === 1) p.up++; if (value === -1) p.down++; }
    localStorage.setItem('d1-pv-votes', JSON.stringify(votes)); localStorage.setItem('d1-pv-board', JSON.stringify(posts));
    return p ? { up: p.up, down: p.down } : { up: 0, down: 0 };
  }
  async toFounders({ topic, body, contact }) {
    await this.ready;
    const left = this.waitLeft('founder'); if (left) throw new Error(`wait ${left}`);
    const row = { topic, body: body.trim().slice(0, 2000), contact: (contact || '').trim().slice(0, 200) || null, name: this.name };
    let post;
    if (this.live) {
      const { data, error } = await this.sb.from('founder_messages').insert(row).select('id, name, topic, body, created_at, up, down').single();
      if (error) throw new Error(/cooldown/i.test(error.message) ? 'wait 60' : error.message); post = data;
    } else {
      post = { id: crypto.randomUUID(), name: row.name, topic, body: row.body, created_at: new Date().toISOString(), up: 0, down: 0 };
      const all = JSON.parse(localStorage.getItem('d1-pv-board') || '[]'); all.unshift(post); localStorage.setItem('d1-pv-board', JSON.stringify(all.slice(0, 100)));
    }
    this.stamp('founder');
    const mine = JSON.parse(localStorage.getItem('d1-mine-board') || '[]'); mine.push(post.id); localStorage.setItem('d1-mine-board', JSON.stringify(mine.slice(-50)));
    return post;
  }
  myPosts() { return new Set(JSON.parse(localStorage.getItem('d1-mine-board') || '[]')); }
  // ---------------------------------------------------------------- gallery
  async gallery() {
    await this.ready;
    if (this.live) {
      const { data, error } = await this.sb.from('gallery').select('id, path, name, created_at, w, h').order('created_at', { ascending: false }).limit(120);
      if (error) throw error;
      return data.map((r) => ({ ...r, url: this.sb.storage.from('gallery').getPublicUrl(r.path).data.publicUrl }));
    }
    return this.mem.gallery;
  }
  subscribeGallery(cb) {
    if (!this.live) return () => {};
    const ch = this.sb.channel('gallery').on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'gallery' }, (p) => cb({ ...p.new, url: this.sb.storage.from('gallery').getPublicUrl(p.new.path).data.publicUrl })).subscribe();
    return () => this.sb.removeChannel(ch);
  }
  async upload(img) {              // img: { blob, w, h } already re-encoded by compressImage()
    await this.ready;
    if (img.blob.size > MAX_IMG || !/^image\/(webp|jpeg)$/.test(img.blob.type)) throw new Error('bad image');
    if (this.live) {
      const ext = img.blob.type === 'image/webp' ? 'webp' : 'jpg', path = `${this.uid}/${crypto.randomUUID()}.${ext}`;
      const up = await this.sb.storage.from('gallery').upload(path, img.blob, { contentType: img.blob.type, upsert: false });
      if (up.error) throw up.error;
      const { data, error } = await this.sb.from('gallery').insert({ path, name: this.name, w: img.w, h: img.h }).select().single();
      if (error) throw error;
      return { ...data, url: this.sb.storage.from('gallery').getPublicUrl(path).data.publicUrl };
    }
    const row = { id: crypto.randomUUID(), url: URL.createObjectURL(img.blob), name: this.name, created_at: new Date().toISOString(), w: img.w, h: img.h };
    this.mem.gallery.unshift(row); return row;
  }
}

// Decode the picture and draw it again onto a fresh canvas: only the pixels survive, so anything hidden in the
// file (a zip appended to a JPEG, metadata, scripts) is dropped. Then shrink it until it is under 5 MB.
export async function compressImage(file) {
  if (!/^image\//.test(file.type)) throw new Error('not an image');
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });   // throws if it is not really an image
  let max = 2560, q = 0.86, blob = null, w = 0, h = 0;
  const webp = document.createElement('canvas').toDataURL('image/webp').startsWith('data:image/webp');
  for (let i = 0; i < 8; i++) {
    const s = Math.min(1, max / Math.max(bmp.width, bmp.height)); w = Math.round(bmp.width * s); h = Math.round(bmp.height * s);
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.drawImage(bmp, 0, 0, w, h);
    blob = await new Promise((r) => c.toBlob(r, webp ? 'image/webp' : 'image/jpeg', q));
    if (blob && blob.size < MAX_IMG * 0.95) break;
    if (q > 0.6) q -= 0.1; else max = Math.round(max * 0.8);
  }
  bmp.close?.();
  if (!blob || blob.size >= MAX_IMG) throw new Error('too large');
  return { blob, w, h };
}
