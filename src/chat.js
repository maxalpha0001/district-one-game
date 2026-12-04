// The window that opens from an artifact orb (and from the menu card). One shell, a different room inside
// depending on room.type:
//   chat     open chat, random name, no account, text + links only, one message a minute   (tables 1, 6)
//   founder  public board of complaints / suggestions, voted up or down by everyone        (table 4)
//   feed     District DTD posts from public/updates.json: 'upcoming' or 'recaps'           (tables 3, 5)
//   gallery  photo wall: up to 10 photos at a time, each re-encoded under 5 MB             (table 7)
//   music    the District One Spotify playlist                                            (the Marshall, 8)
//   menu     the menu without prices, with a photo / video frame for every drink           (menu card)
import { Backend, compressImage, COOLDOWN, MAX_LEN } from './backend.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
// text only; web links become clickable (http/https only, opened in a new tab, never followed for ranking)
const linkify = (s) => esc(s).replace(/\b((?:https?:\/\/|www\.)[^\s<]+[^\s<.,:;"')\]!?])/gi, (u) => {
  const href = /^https?:/i.test(u) ? u : 'https://' + u;
  return `<a href="${href}" target="_blank" rel="noopener noreferrer nofollow ugc">${u}</a>`;
}).replace(/\n/g, '<br>');
const ago = (iso) => { const s = (Date.now() - new Date(iso)) / 1000; if (s < 60) return 'now'; if (s < 3600) return Math.floor(s / 60) + 'm'; if (s < 86400) return Math.floor(s / 3600) + 'h'; return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' }); };
const fmtDate = (d) => new Date(d + 'T00:00:00').toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric' });
const media = (base, p) => (!p ? '' : /^(https?:|data:|blob:)/.test(p) ? p : base + p.replace(/^\//, ''));
const h = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };

export class ChatWindow {
  constructor({ isTouch, base, sound, onOpen, onClose }) {
    Object.assign(this, { isTouch, base, sound, onOpen, onClose });
    this.isOpen = false; this.room = null; this.cleanup = [];
    this.backend = new Backend(base);
    this.build();
  }
  build() {
    const el = this.el = document.createElement('div'); el.id = 'chat';
    el.innerHTML = `<div class="chat-panel" role="dialog" aria-modal="true" aria-label="Room">
      <header><div class="chat-orb"></div><div class="chat-head"><div class="chat-kind"></div><div class="chat-title"></div><div class="chat-sub"></div></div>
        <div class="chat-actions"></div><button class="chat-x" aria-label="Close">${this.isTouch ? '✕' : '<kbd>Esc</kbd>'}</button></header>
      <div class="room-body"></div><div class="room-foot"></div>
    </div>`;
    document.body.append(el);
    this.body = el.querySelector('.room-body'); this.foot = el.querySelector('.room-foot'); this.actions = el.querySelector('.chat-actions'); this.panel = el.querySelector('.chat-panel');
    el.addEventListener('mousedown', (e) => { if (e.target === el) this.close(); });
    el.querySelector('.chat-x').onclick = () => this.close();
    addEventListener('keydown', (e) => {
      if (!this.isOpen) return;
      if (e.key === 'Escape') { e.preventDefault(); if (this.lightbox) this.closeLightbox(); else this.close(); }
      if (this.lightbox && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) this.stepLightbox(e.key === 'ArrowRight' ? 1 : -1);
    }, true);
  }
  open(room) {
    if (this.isOpen) return;
    this.room = room; this.isOpen = true;
    this.el.querySelector('.chat-kind').textContent = room.kind || 'Room';
    this.el.querySelector('.chat-title').textContent = room.title;
    this.el.querySelector('.chat-sub').textContent = room.subtitle || '';
    this.body.innerHTML = ''; this.foot.innerHTML = ''; this.actions.innerHTML = '';
    this.panel.dataset.type = room.type;
    this.el.classList.add('show'); this.onOpen?.();
    const r = { chat: this.chatRoom, founder: this.founderRoom, feed: this.feedRoom, gallery: this.galleryRoom, music: this.musicRoom, menu: this.menuRoom, socials: this.socialsRoom }[room.type];
    (r || this.feedRoom).call(this, room);
  }
  close() {
    if (!this.isOpen) return;
    this.isOpen = false; this.el.classList.remove('show');
    for (const f of this.cleanup) try { f(); } catch { /* */ } this.cleanup = [];
    this.closeLightbox();
    setTimeout(() => { if (!this.isOpen) { this.body.innerHTML = ''; this.foot.innerHTML = ''; } }, 400);   // stops videos and the Spotify player
    this.onClose?.();
  }
  note(text, cls = '') { return h(`<div class="room-note ${cls}">${text}</div>`); }
  previewBadge() { if (!this.backend.live) this.actions.prepend(h('<span class="room-badge" title="No server connected yet: what you post stays in this browser">Preview</span>')); }

  // ================================================================ open chat (tables 1, 6)
  async chatRoom(room) {
    const be = this.backend; await be.ready; if (room !== this.room) return;
    this.previewBadge();
    const log = h('<div class="chat-log" aria-live="polite"></div>'); this.body.append(log);
    const form = h(`<form class="chat-form"><textarea rows="1" maxlength="${MAX_LEN}" placeholder="Message the table…" aria-label="Message"></textarea><span class="chat-count"></span><button class="chat-send" type="submit" aria-label="Send"><span class="chat-wait"></span></button></form>`);
    const who = h(`<div class="chat-who">You're <b>${esc(be.name)}</b> · text and links only · one message a minute</div>`);
    this.foot.append(form, who);
    const ta = form.querySelector('textarea'), wait = form.querySelector('.chat-wait'), count = form.querySelector('.chat-count');
    const seen = new Set();
    const add = (m, animate) => {
      if (seen.has(m.id)) return; seen.add(m.id);
      const me = m.uid === be.uid;
      const row = h(`<div class="chat-msg ${me ? 'me' : 'bot'}${animate ? ' new' : ''}">${me ? '' : '<i class="chat-dot"></i>'}<div><div class="chat-meta">${me ? 'You' : esc(m.name)} · <time>${ago(m.created_at)}</time></div><div class="chat-bubble"></div></div></div>`);
      row.querySelector('.chat-bubble').innerHTML = linkify(m.body); log.append(row);
    };
    const scroll = () => log.scrollTo({ top: log.scrollHeight });
    try { (await be.messages(room.id)).forEach((m) => add(m, false)); } catch (e) { log.append(this.note('Could not load the conversation. Check your connection.', 'warn')); console.warn(e); }
    if (!seen.size) log.append(this.note(`Nobody has said anything here yet. Say hello, <b>${esc(be.name)}</b>.`, 'empty'));
    scroll();
    this.cleanup.push(be.subscribe(room.id, (m) => { log.querySelector('.room-note.empty')?.remove(); const near = log.scrollHeight - log.scrollTop - log.clientHeight < 80; add(m, true); if (near) scroll(); }));
    const tick = () => {
      const left = be.waitLeft('chat');
      form.classList.toggle('cool', left > 0); wait.textContent = left > 0 ? left + 's' : '';
      const n = ta.value.length; count.textContent = n > MAX_LEN - 80 ? `${MAX_LEN - n}` : '';
    };
    const iv = setInterval(tick, 500); this.cleanup.push(() => clearInterval(iv)); tick();
    const grow = () => { ta.style.height = 'auto'; ta.style.height = Math.min(ta.scrollHeight, 120) + 'px'; };
    ta.addEventListener('input', () => { grow(); tick(); });
    ta.addEventListener('paste', (e) => { if ([...(e.clipboardData?.items || [])].some((i) => i.kind === 'file')) { e.preventDefault(); this.flash(form, 'Only text here: no attachments.'); } });
    ta.addEventListener('drop', (e) => { e.preventDefault(); this.flash(form, 'Only text here: no attachments.'); });
    ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
    form.addEventListener('submit', async (e) => {
      e.preventDefault(); const text = ta.value; if (!text.trim() || form.classList.contains('busy')) return;
      const left = be.waitLeft('chat'); if (left) { this.flash(form, `One message a minute. ${left}s to go.`); return; }
      form.classList.add('busy');
      try { const m = await be.send(room.id, text); ta.value = ''; grow(); log.querySelector('.room-note.empty')?.remove(); add(m, true); scroll(); }
      catch (err) { this.flash(form, /^wait/.test(err.message) ? 'One message a minute. Hang on.' : 'Could not send. Try again.'); }
      form.classList.remove('busy'); tick();
    });
    if (!this.isTouch) setTimeout(() => ta.focus(), 250);
  }
  flash(anchor, text) {
    let t = anchor.parentElement.querySelector('.room-toast'); if (!t) { t = h('<div class="room-toast"></div>'); anchor.parentElement.prepend(t); }
    t.textContent = text; t.classList.add('show'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('show'), 2600);
  }

  // ================================================================ founders' board (table 4)
  // Public complaints and suggestions. Everyone can vote each post up (this is real / I want this too)
  // or down (doesn't ring true / not needed); posts the community votes down hard fold away.
  async founderRoom(room) {
    const be = this.backend; await be.ready; if (room !== this.room) return;
    this.previewBadge();
    const TOPICS = ['Complaint', 'Suggestion', 'Compliment', 'Other'];
    const wrap = h(`<div class="founder board">
      <div class="founder-intro"><div class="founder-names">${esc(room.founders || 'The founders')}</div>
        <p>Complaints and suggestions for District One, out in the open. Vote up what you agree with, vote down what doesn't ring true. The founders read every post.</p></div>
      <button class="board-write" type="button" aria-expanded="false"><span>＋</span> Write a post</button>
      <div class="board-compose" hidden>
        <div class="founder-topics" role="radiogroup" aria-label="Topic">${TOPICS.map((t, i) => `<button type="button" role="radio" aria-checked="${i === 0}" class="${i === 0 ? 'on' : ''}">${t}</button>`).join('')}</div>
        <textarea class="founder-text" maxlength="2000" rows="4" placeholder="What happened, or what would you like to see?"></textarea>
        <input class="founder-contact" maxlength="200" placeholder="Email or phone if you'd like a reply (optional, only the founders see it)" />
        <div class="founder-row"><span class="founder-left">Your post is public as <b>${esc(be.name)}</b>.</span><button class="founder-send" type="button">Post</button></div>
      </div>
      <div class="board-bar">
        <div class="board-filter" role="tablist">${['All', ...TOPICS].map((t, i) => `<button type="button" role="tab" data-t="${t}" class="${i ? '' : 'on'}" aria-selected="${!i}">${t === 'All' ? 'All' : t + 's'}</button>`).join('')}</div>
        <div class="board-sort"><button type="button" data-s="top" class="on">Top</button><button type="button" data-s="new">New</button></div>
      </div>
      <div class="board-list" aria-live="polite"></div></div>`);
    this.body.append(wrap);
    const $ = (s) => wrap.querySelector(s), listEl = $('.board-list');
    let posts = [], votes = new Map(), filter = 'All', sort = 'top', order = null;
    const mine = () => be.myPosts();

    // ---- writing
    const write = $('.board-write'), compose = $('.board-compose'), ta = $('.founder-text'), send = $('.founder-send'), left = $('.founder-left');
    const leftText = left.innerHTML;
    write.onclick = () => { const open = compose.hidden; compose.hidden = !open; write.setAttribute('aria-expanded', open); write.classList.toggle('open', open); if (open && !this.isTouch) ta.focus(); };
    const topics = [...compose.querySelectorAll('.founder-topics button')];
    topics.forEach((b) => b.onclick = () => topics.forEach((x) => { x.classList.toggle('on', x === b); x.setAttribute('aria-checked', x === b); }));
    const tick = () => { const w = be.waitLeft('founder'); send.disabled = w > 0; if (w > 0) left.textContent = `You can post again in ${w}s`; else if (!left.dataset.msg) left.innerHTML = leftText; };
    const iv = setInterval(tick, 500); this.cleanup.push(() => clearInterval(iv)); tick();
    send.onclick = async () => {
      const body = ta.value.trim(); if (!body) { ta.focus(); return; }
      send.disabled = true; send.textContent = 'Posting…';
      try {
        const p = await be.toFounders({ topic: topics.find((b) => b.classList.contains('on')).textContent, body, contact: $('.founder-contact').value });
        ta.value = ''; $('.founder-contact').value = ''; compose.hidden = true; write.classList.remove('open'); write.setAttribute('aria-expanded', false);
        posts.unshift(p); order = null; setSort('new'); listEl.querySelector(`[data-id="${p.id}"]`)?.classList.add('new');
      } catch (e) { left.dataset.msg = 1; left.textContent = /^wait/.test(e.message) ? 'One post a minute.' : 'Could not post. Try again.'; setTimeout(() => { delete left.dataset.msg; tick(); }, 2500); }
      send.textContent = 'Post'; tick();
    };

    // ---- the board
    const tabs = [...wrap.querySelectorAll('.board-filter button')], sorts = [...wrap.querySelectorAll('.board-sort button')];
    tabs.forEach((b) => b.onclick = () => { filter = b.dataset.t; tabs.forEach((x) => { x.classList.toggle('on', x === b); x.setAttribute('aria-selected', x === b); }); render(); });
    const setSort = (s) => { sort = s; order = null; sorts.forEach((x) => x.classList.toggle('on', x.dataset.s === s)); render(); };
    sorts.forEach((b) => b.onclick = () => setSort(b.dataset.s));
    const score = (p) => p.up - p.down;
    const folded = (p) => p.down >= 5 && p.down >= 2 * p.up;
    const card = (p) => {
      const v = votes.get(p.id) || 0, own = mine().has(p.id), total = p.up + p.down;
      const el = h(`<article class="bp${folded(p) ? ' folded' : ''}" data-id="${p.id}">
        <div class="bp-vote">
          <button class="bp-up${v === 1 ? ' on' : ''}" type="button" aria-pressed="${v === 1}" aria-label="Vote up" ${own ? 'disabled title="Your own post"' : 'title="I agree / I want this too"'}><svg viewBox="0 0 20 20"><path d="M10 4l6 8H4z"/></svg></button>
          <span class="bp-score">${score(p)}</span>
          <button class="bp-down${v === -1 ? ' on' : ''}" type="button" aria-pressed="${v === -1}" aria-label="Vote down" ${own ? 'disabled title="Your own post"' : 'title="Doesn\'t ring true / not needed"'}><svg viewBox="0 0 20 20"><path d="M10 16l6-8H4z"/></svg></button>
        </div>
        <div class="bp-main">
          <div class="bp-h"><span class="bp-tag t-${p.topic.toLowerCase()}">${esc(p.topic)}</span><span>${own ? 'You' : esc(p.name || 'Someone')}</span><span>·</span><time>${ago(p.created_at)}</time></div>
          <div class="bp-body"></div>
          <div class="bp-foot">${total ? `${p.up} up · ${p.down} down · ${Math.round(100 * p.up / total)}% agree` : 'No votes yet'}</div>
        </div></article>`);
      const b = el.querySelector('.bp-body');
      if (folded(p)) { b.innerHTML = `<button class="bp-show" type="button">Folded by the community (${p.down} down votes). Show anyway</button>`; b.firstChild.onclick = () => { el.classList.remove('folded'); b.innerHTML = linkify(p.body); }; }
      else b.innerHTML = linkify(p.body);
      const cast = async (want) => {
        if (own || el.dataset.busy) return;
        const prev = votes.get(p.id) || 0, next = prev === want ? 0 : want;
        el.dataset.busy = 1;
        const old = { up: p.up, down: p.down };                  // show it at once, then take the server's count
        if (prev === 1) p.up--; if (prev === -1) p.down--; if (next === 1) p.up++; if (next === -1) p.down++;
        if (next) votes.set(p.id, next); else votes.delete(p.id);
        el.replaceWith(card(p)); this.sound?.tick?.();
        try { Object.assign(p, await be.vote(p.id, next, prev)); }
        catch (e) { Object.assign(p, old); if (prev) votes.set(p.id, prev); else votes.delete(p.id); console.warn(e); }
        listEl.querySelector(`[data-id="${p.id}"]`)?.replaceWith(card(p));
      };
      el.querySelector('.bp-up').onclick = () => cast(1);
      el.querySelector('.bp-down').onclick = () => cast(-1);
      return el;
    };
    const render = () => {
      // keep the order steady while people vote; it is worked out again on a sort / filter change or a refresh
      if (!order) order = posts.slice().sort(sort === 'new' ? (a, b) => b.created_at.localeCompare(a.created_at)
        : (a, b) => (folded(a) - folded(b)) || (score(b) - score(a)) || b.created_at.localeCompare(a.created_at)).map((p) => p.id);
      const known = new Set(order); order = [...posts.filter((p) => !known.has(p.id)).map((p) => p.id), ...order];   // new posts from others go on top
      const byId = new Map(posts.map((p) => [p.id, p]));
      const shown = order.map((id) => byId.get(id)).filter((p) => p && (filter === 'All' || p.topic === filter));
      listEl.innerHTML = '';
      if (!shown.length) { listEl.append(this.note(posts.length ? 'Nothing here yet.' : 'No posts yet. Be the first to tell the founders something.', 'empty')); return; }
      shown.forEach((p) => listEl.append(card(p)));
    };
    const load = async (first) => {
      try {
        const [p, v] = await Promise.all([be.founderPosts(), be.myVotes()]);
        if (room !== this.room || !this.isOpen) return;
        posts = p; votes = v; if (first) order = null; render();
      } catch (e) { if (first) listEl.append(this.note('Could not load the board. Check your connection.', 'warn')); console.warn(e); }
    };
    listEl.append(this.note('Loading…', 'empty'));
    await load(true);
    const poll = setInterval(() => { if (!wrap.querySelector('.bp[data-busy]')) load(false); }, 20000); this.cleanup.push(() => clearInterval(poll));
  }

  // ================================================================ socials (the high table outside)
  socialsRoom(room) {
    const ICON = {
      instagram: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5.5" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17.4" cy="6.6" r="1.2" fill="currentColor"/></svg>',
      link: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    };
    const wrap = h('<div class="socials"><p class="soc-intro">Everything District One posts, in one place. Tap to follow.</p><div class="soc-list"></div></div>');
    const list = wrap.querySelector('.soc-list');
    for (const s of room.socials || []) {
      if (!/^https:\/\//.test(s.url || '')) continue;
      const a = h(`<a class="soc-card" target="_blank" rel="noopener noreferrer">
        <span class="soc-ic">${ICON[(s.name || '').toLowerCase()] || ICON.link}</span>
        <span class="soc-txt"><b>${esc(s.name)}</b><span class="soc-handle">${esc(s.handle || '')}</span>${s.blurb ? `<span class="soc-blurb">${esc(s.blurb)}</span>` : ''}</span>
        <span class="soc-go">Follow <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 4l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></span></a>`);
      a.href = s.url; list.append(a);
    }
    if (!list.children.length) list.append(this.note('No accounts listed yet.', 'empty'));
    this.body.append(wrap);
  }

  // ================================================================ District DTD feeds (tables 3, 5)
  async feedRoom(room) {
    const box = h('<div class="feed"></div>'); this.body.append(box);
    let data = {};
    try { data = await (await fetch(this.base + 'updates.json', { cache: 'no-cache' })).json(); } catch { /* */ }
    if (room !== this.room) return;
    const today = new Date().toISOString().slice(0, 10);
    let posts = (data[room.feed] || []).slice();
    if (room.feed === 'upcoming') posts = posts.filter((p) => !p.date || p.date >= today).sort((a, b) => (a.date || '').localeCompare(b.date || ''));
    else posts.sort((a, b) => (b.date || '').localeCompare(a.date || ''));
    if (!posts.length) { box.append(this.note(esc(room.empty || 'Nothing here yet.'), 'empty')); return; }
    for (const p of posts) {
      const card = h(`<article class="feed-post">
        ${p.image ? `<img class="feed-img" loading="lazy" alt="" src="${esc(media(this.base, p.image))}">` : ''}
        <div class="feed-txt"><div class="feed-meta">${p.tag ? `<span class="feed-tag">${esc(p.tag)}</span>` : ''}${p.date ? `<time>${esc(fmtDate(p.date))}</time>` : ''}</div>
        <h4></h4><p></p>${p.link ? `<a class="feed-link" href="${esc(p.link)}" target="_blank" rel="noopener noreferrer">More</a>` : ''}</div></article>`);
      card.querySelector('h4').textContent = p.title || ''; card.querySelector('p').innerHTML = linkify(p.body || '');
      box.append(card);
    }
  }

  // ================================================================ gallery (table 7)
  async galleryRoom(room) {
    const be = this.backend; await be.ready; if (room !== this.room) return;
    this.previewBadge();
    const add = h('<button class="gal-add" type="button">Add photos</button>'); this.actions.prepend(add);
    const input = h('<input type="file" accept="image/jpeg,image/png,image/webp,image/gif,image/avif" multiple hidden>'); this.panel.append(input); this.cleanup.push(() => input.remove());
    const status = h('<div class="gal-status"></div>'), grid = h('<div class="gal-grid"></div>'); this.body.append(status, grid);
    this.photos = [];
    const tile = (p, front) => {
      const t = h(`<button class="gal-tile" type="button"><img loading="lazy" alt="Photo by ${esc(p.name || 'a visitor')}"><span>${esc(p.name || '')} · ${ago(p.created_at)}</span></button>`);
      t.querySelector('img').src = p.url; t.onclick = () => this.openLightbox(this.photos.indexOf(p));
      if (front) { grid.prepend(t); this.photos.unshift(p); } else { grid.append(t); this.photos.push(p); }
      grid.querySelector('.room-note')?.remove();
    };
    try { (await be.gallery()).forEach((p) => tile(p, false)); } catch (e) { status.textContent = 'Could not load the gallery.'; console.warn(e); }
    if (!this.photos.length) grid.append(this.note('No photos yet. Be the first to post one.', 'empty'));
    this.cleanup.push(be.subscribeGallery((p) => { if (!this.photos.some((x) => x.id === p.id)) tile(p, true); }));
    add.onclick = () => input.click();
    input.onchange = async () => {
      const files = [...input.files]; input.value = '';
      if (!files.length) return;
      if (files.length > 10) { status.textContent = 'You can post up to 10 photos at a time. Pick 10 or fewer.'; return; }
      add.disabled = true; let ok = 0, bad = 0;
      for (let i = 0; i < files.length; i++) {
        status.textContent = `Preparing photo ${i + 1} of ${files.length}…`;
        try { const img = await compressImage(files[i]); status.textContent = `Uploading photo ${i + 1} of ${files.length}…`; tile(await be.upload(img), true); ok++; }
        catch (e) { bad++; console.warn('photo', files[i].name, e); }
      }
      status.textContent = `${ok} photo${ok === 1 ? '' : 's'} posted${bad ? `, ${bad} skipped (not a photo, too large, or the 10-photo limit)` : ''}.`;
      add.disabled = false;
    };
  }
  openLightbox(i) {
    if (!this.photos?.length) return;
    this.closeLightbox();
    const lb = this.lightbox = h('<div class="gal-lb"><button class="gal-lb-x" aria-label="Close">✕</button><button class="gal-lb-p" aria-label="Previous">‹</button><figure><img alt=""><figcaption></figcaption></figure><button class="gal-lb-n" aria-label="Next">›</button></div>');
    this.panel.append(lb); this.lbi = i; this.stepLightbox(0);
    lb.querySelector('.gal-lb-x').onclick = () => this.closeLightbox();
    lb.querySelector('.gal-lb-p').onclick = () => this.stepLightbox(-1); lb.querySelector('.gal-lb-n').onclick = () => this.stepLightbox(1);
    lb.addEventListener('mousedown', (e) => { if (e.target === lb) this.closeLightbox(); });
  }
  stepLightbox(d) {
    if (!this.lightbox) return; const n = this.photos.length; this.lbi = (this.lbi + d + n) % n; const p = this.photos[this.lbi];
    this.lightbox.querySelector('img').src = p.url; this.lightbox.querySelector('figcaption').textContent = `${p.name || ''} · ${ago(p.created_at)} · ${this.lbi + 1}/${n}`;
  }
  closeLightbox() { this.lightbox?.remove(); this.lightbox = null; }

  // ================================================================ the Marshall (8): the playlist
  musicRoom(room) {
    const url = (room.playlist || '').trim(), m = url.match(/open\.spotify\.com\/(?:intl-[a-z]+\/)?(playlist|album|track|artist)\/([A-Za-z0-9]+)/);
    const box = h('<div class="music"></div>'); this.body.append(box);
    if (!m) {
      box.append(h(`<div class="music-empty"><div class="music-disc"></div><h4>The playlist is on its way</h4><p>District One's playlist will live here: open it in Spotify and take the café's music home with you.</p></div>`));
      return;
    }
    this.sound?.duck?.(0.85, 1.2); this.cleanup.push(() => this.sound?.duck?.(0, 1.5));
    box.append(h(`<iframe class="music-embed" title="District One on Spotify" src="https://open.spotify.com/embed/${m[1]}/${m[2]}?utm_source=generator&theme=0" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>`));
    box.append(h(`<a class="music-open" href="${esc(url)}" target="_blank" rel="noopener noreferrer">Open in Spotify</a>`));
  }

  // ================================================================ the menu card
  async menuRoom(room) {
    const box = h('<div class="menu"></div>'); this.body.append(box);
    let data = { sections: [] };
    try { data = await (await fetch(this.base + 'menu.json', { cache: 'no-cache' })).json(); } catch { /* */ }
    if (room !== this.room) return;
    const tabs = h('<nav class="menu-tabs"></nav>'); this.foot.append(tabs);
    data.sections.forEach((s, i) => {
      const sec = h(`<section class="menu-sec" id="menu-s${i}"><h4>${esc(s.title)}${s.note ? ` <em>${esc(s.note)}</em>` : ''}</h4><div class="menu-grid"></div></section>`);
      for (const it of s.items) {
        const v = media(this.base, it.video), im = media(this.base, it.image);
        const card = h(`<div class="menu-item"><div class="menu-media">${v ? `<video src="${esc(v)}" ${im ? `poster="${esc(im)}"` : ''} muted loop playsinline preload="metadata"></video>` : im ? `<img loading="lazy" alt="" src="${esc(im)}">` : '<div class="menu-soon"><i></i><span>Video coming soon</span></div>'}</div><div class="menu-name"></div>${it.desc ? '<div class="menu-desc"></div>' : ''}</div>`);
        card.querySelector('.menu-name').textContent = it.name; if (it.desc) card.querySelector('.menu-desc').textContent = it.desc;
        const vid = card.querySelector('video'); if (vid) { card.onmouseenter = () => vid.play().catch(() => {}); card.onmouseleave = () => vid.pause(); card.onclick = () => (vid.paused ? vid.play() : vid.pause()); }
        sec.querySelector('.menu-grid').append(card);
      }
      box.append(sec);
      const b = h(`<button type="button">${esc(s.title)}</button>`); b.onclick = () => box.scrollTo({ top: sec.offsetTop - box.offsetTop - 6, behavior: 'smooth' }); tabs.append(b);
    });
  }
}
