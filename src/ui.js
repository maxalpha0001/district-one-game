// Stencil menu icon, offerings side menu, and the coffee moment overlay.
const NS = 'http://www.w3.org/2000/svg';

// ---------------------------------------------------------------- the hand-drawn, softly vibrating three-line icon
export class StencilIcon {
  constructor(onOpen) {
    const btn = this.el = document.createElement('button');
    btn.id = 'stencil'; btn.setAttribute('aria-label', 'Open the menu'); btn.hidden = true;
    const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 72 60');
    svg.innerHTML = `<defs><filter id="rough" x="-10%" y="-30%" width="120%" height="160%">
        <feTurbulence id="turb" type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="n"/>
        <feDisplacementMap in="SourceGraphic" in2="n" scale="2.2" xChannelSelector="R" yChannelSelector="G"/></filter></defs>`;
    const g = document.createElementNS(NS, 'g'); g.setAttribute('filter', 'url(#rough)'); svg.append(g);
    this.lines = [14, 30, 46].map((y, i) => {
      const p = document.createElementNS(NS, 'path'); p.setAttribute('class', 'sline'); p.dataset.y = y; p.dataset.seed = i * 17.3 + 2; g.append(p); return p;
    });
    btn.append(svg); document.body.append(btn);
    this.turb = svg.querySelector('#turb');
    btn.addEventListener('click', (e) => { e.stopPropagation(); onOpen(); });
    this.t = 0; this.tick = this.tick.bind(this); requestAnimationFrame(this.tick);
  }
  // a line that is never quite straight: low-frequency bow + fine tremble, re-drawn a few times a second ("line boil")
  path(y, seed, t) {
    const n = 9, pts = [];
    for (let i = 0; i <= n; i++) {
      const u = i / n, x = 6 + u * 60;
      const bow = Math.sin(u * Math.PI + seed) * 1.4, tremble = Math.sin(u * 13 + seed * 3 + t * 7.1) * 0.55 + Math.sin(u * 29 + seed + t * 11.3) * 0.3;
      pts.push([x, y + bow + tremble + (i === 0 ? 0.6 : 0)]);
    }
    let d = `M${pts[0][0].toFixed(2)},${pts[0][1].toFixed(2)}`;
    for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; d += ` Q${x0.toFixed(2)},${y0.toFixed(2)} ${((x0 + x1) / 2).toFixed(2)},${((y0 + y1) / 2).toFixed(2)}`; }
    return d + ` L${pts[n][0].toFixed(2)},${pts[n][1].toFixed(2)}`;
  }
  tick(ms) {
    const step = Math.floor(ms / 110);              // stepped like hand-drawn animation, not smooth
    if (step !== this.lastStep) {
      this.lastStep = step; const t = step * 0.11;
      for (const p of this.lines) p.setAttribute('d', this.path(+p.dataset.y, +p.dataset.seed, t));
      this.turb.setAttribute('seed', String(step % 7));
    }
    requestAnimationFrame(this.tick);
  }
  show() {
    if (!this.el.hidden) return;
    this.el.hidden = false;
    this.lines.forEach((p, i) => { p.style.animationDelay = `${0.15 + i * 0.55}s`; p.classList.add('draw'); });
  }
}

// ---------------------------------------------------------------- side menu, built from /offerings.json
export class SideMenu {
  constructor() {
    const el = this.el = document.createElement('aside');
    el.id = 'sidemenu'; el.setAttribute('aria-hidden', 'true');
    el.innerHTML = `<div class="sm-scrim"></div><div class="sm-panel" role="dialog" aria-label="District One menu">
      <button class="sm-close" aria-label="Close menu">×</button>
      <img class="sm-logo" src="${import.meta.env.BASE_URL}ui/logo.png" alt="district one"><div class="sm-body">Loading…</div></div>`;
    document.body.append(el);
    el.querySelector('.sm-close').onclick = () => this.close();
    el.querySelector('.sm-scrim').onclick = () => this.close();
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && this.isOpen) this.close(); });
    this.load();
  }
  async load() {
    const body = this.el.querySelector('.sm-body');
    try {
      const data = await (await fetch(import.meta.env.BASE_URL + 'offerings.json', { cache: 'no-cache' })).json();
      body.innerHTML = '';
      if (data.tagline) { const p = document.createElement('p'); p.className = 'sm-tag'; p.textContent = data.tagline; body.append(p); }
      for (const sec of data.sections || []) {
        const s = document.createElement('section'); s.className = 'sm-sec';
        const h = document.createElement('h3'); h.textContent = sec.title; s.append(h);
        if (sec.note) { const n = document.createElement('p'); n.className = 'sm-note'; n.textContent = sec.note; s.append(n); }
        for (const it of sec.items || []) {
          const row = document.createElement('div'); row.className = 'sm-item';
          const name = document.createElement('span'); name.className = 'sm-name'; name.textContent = it.name;
          const price = document.createElement('span'); price.className = 'sm-price'; price.textContent = it.price != null ? `₹${it.price}` : '';
          row.append(name, price);
          if (it.description) { const d = document.createElement('p'); d.className = 'sm-desc'; d.textContent = it.description; row.append(d); }
          s.append(row);
        }
        if (sec.body) { const p = document.createElement('p'); p.className = 'sm-text'; p.textContent = sec.body; s.append(p); }
        for (const l of sec.links || []) { const a = document.createElement('a'); a.className = 'sm-link'; a.href = l.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = l.label; s.append(a); }
        body.append(s);
      }
    } catch (e) { body.textContent = 'Our menu is being written. Come back soon.'; }
  }
  open() { this.el.classList.add('open'); this.el.setAttribute('aria-hidden', 'false'); this.isOpen = true; document.exitPointerLock?.(); this.onToggle?.(true); }
  close() { this.el.classList.remove('open'); this.el.setAttribute('aria-hidden', 'true'); this.isOpen = false; this.onToggle?.(false); }
}

// ---------------------------------------------------------------- the coffee moment: your film if present, otherwise a 3D shot
export class CoffeeMoment {
  constructor() {
    const el = this.el = document.createElement('div'); el.id = 'coffee'; el.hidden = true;
    el.innerHTML = `<video playsinline preload="auto"></video><div class="cm-logo"><img src="${import.meta.env.BASE_URL}ui/logo.png" alt="district one"></div>
      <button class="cm-continue">Keep exploring</button>`;
    document.body.append(el);
    this.video = el.querySelector('video'); this.logo = el.querySelector('.cm-logo');
    el.querySelector('.cm-continue').onclick = () => this.dismiss();
  }
  async hasFilm(url) {
    try { const r = await fetch(url, { method: 'HEAD' }); return r.ok && /video/.test(r.headers.get('content-type') || ''); } catch (e) { return false; }
  }
  // film: plays full screen, then holds its final frame (the cup stays), the logo fades in
  playFilm(url, onEnd) {
    const v = this.video; v.src = url; this.el.hidden = false; this.el.classList.add('film');
    requestAnimationFrame(() => this.el.classList.add('in'));
    v.currentTime = 0; v.play().catch(() => { v.muted = true; v.play(); });
    v.onended = () => { v.pause(); this.el.querySelector('.cm-continue').classList.add('show'); onEnd?.(); };
  }
  // 3D shot: the overlay is only used for the logo and the button
  overlayOnly() { this.el.hidden = false; this.el.classList.remove('film'); requestAnimationFrame(() => this.el.classList.add('in')); }
  reveal(btnDelay = 2200) { this.logo.classList.add('show'); setTimeout(() => this.el.querySelector('.cm-continue').classList.add('show'), btnDelay); }
  dismiss() { this.el.classList.remove('in'); setTimeout(() => { this.el.hidden = true; }, 900); this.onDismiss?.(); }
}
