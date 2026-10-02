(opts) => {
  // Runs inside one frame. Returns raw facts only (classification happens in Python).
  const t0 = performance.now();
  const MAX = opts.maxElements || 3000;
  const vw = window.innerWidth, vh = window.innerHeight;

  const SEL_CORE = [
    'a[href]', 'button', 'input:not([type="hidden"])', 'select', 'textarea', 'summary',
    '[contenteditable]:not([contenteditable="false"])',
    '[role="button"]', '[role="link"]', '[role="textbox"]', '[role="searchbox"]', '[role="combobox"]',
    '[role="menuitem"]', '[role="menuitemcheckbox"]', '[role="menuitemradio"]', '[role="tab"]',
    '[role="checkbox"]', '[role="switch"]', '[role="radio"]', '[role="spinbutton"]', '[role="slider"]', '[onclick]'
  ].join(',');
  const SEL_TAB = '[tabindex]:not([tabindex="-1"])';
  const SEL_ANY = SEL_CORE + ',' + SEL_TAB;
  const DIALOG_SEL = '[role="dialog"],[role="alertdialog"],[aria-modal="true"],dialog[open]';
  const SKIP = new Set(['HTML', 'HEAD', 'BODY', 'SCRIPT', 'STYLE', 'META', 'LINK', 'NOSCRIPT', 'TEMPLATE', 'IFRAME']);
  const COOKIE_RE = /cookie|consent|gdpr|ccpa|privacy|کوکی|حریم خصوصی|ملفات تعريف|çerez/i;
  const CHATW_RE = /chat|messenger|intercom|crisp|tawk|drift|zendesk|tidio|livechat|freshchat/i;

  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const idMap = new WeakMap();
  let idc = 0;
  const gid = n => { if (!n) return null; if (!idMap.has(n)) idMap.set(n, ++idc); return idMap.get(n); };
  const esc = s => (window.CSS && CSS.escape) ? CSS.escape(s) : String(s).replace(/[^a-zA-Z0-9_-]/g, '\\$&');
  const q = s => String(s).replace(/\\/g, '\\\\').replace(/"/g, '\\"');
  const uniq = (scope, sel) => { try { return scope.querySelectorAll(sel).length === 1; } catch (e) { return false; } };
  const looksGenerated = s => /\d{3,}|:|^(radix|headlessui|react-aria|ember|mui|ng)-|[A-Za-z0-9]{20,}/i.test(s);
  const composedContains = (a, b) => { for (let n = b; n; n = n.parentNode || n.host) if (n === a) return true; return false; };

  const ATTRS = ['data-testid', 'data-test', 'data-qa', 'data-cy', 'name', 'aria-label', 'placeholder', 'href', 'title'];
  const cnt = new Map();
  const bump = k => cnt.set(k, (cnt.get(k) || 0) + 1);
  const rootId = new WeakMap();
  const all = [];
  (function walk(root) {
    const rid = gid(root);
    for (const el of root.querySelectorAll('*')) {
      rootId.set(el, rid);
      all.push(el);
      if (el.id) bump(rid + '#' + el.id);
      const tag = el.localName;
      for (const a of ATTRS) { const v = el.getAttribute(a); if (v && v.length < 80) bump(rid + '|' + tag + '|' + a + '|' + v); }
      if (el.shadowRoot) walk(el.shadowRoot);
      if (all.length > 40000) return;
    }
  })(document);

  function localSelector(el) {
    const rid = rootId.get(el), tag = el.localName, scope = el.getRootNode();
    if (el.id && !looksGenerated(el.id) && cnt.get(rid + '#' + el.id) === 1) return { sel: '#' + esc(el.id), stable: true };
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v && v.length < 80 && cnt.get(rid + '|' + tag + '|' + a + '|' + v) === 1) return { sel: tag + '[' + a + '="' + q(v) + '"]', stable: true };
    }
    const parts = [];
    for (let cur = el; cur && cur.nodeType === 1; cur = cur.parentElement) {
      if (cur !== el && cur.id && !looksGenerated(cur.id) && cnt.get(rootId.get(cur) + '#' + cur.id) === 1) { parts.unshift('#' + esc(cur.id)); break; }
      let part = cur.localName;
      const p = cur.parentNode;
      if (p && p.children) {
        let same = 0, idx = 0;
        for (const c of p.children) if (c.localName === cur.localName) { same++; if (c === cur) idx = same; }
        if (same > 1) part += ':nth-of-type(' + idx + ')';
      }
      parts.unshift(part);
    }
    let sel = parts.join(' > ');
    for (let k = 2; k < parts.length && k <= 4; k++) {
      const cand = parts.slice(-k).join(' > ');
      if (uniq(scope, cand)) { sel = cand; break; }
    }
    return { sel, stable: false };
  }
  const hostChains = new WeakMap();
  function chainFor(el) {
    const root = el.getRootNode(), loc = localSelector(el);
    if (root instanceof ShadowRoot && root.host) {
      let h = hostChains.get(root.host);
      if (!h) { h = chainFor(root.host); hostChains.set(root.host, h); }
      return { chain: h.chain.concat([loc.sel]), stable: loc.stable && h.stable };
    }
    return { chain: [loc.sel], stable: loc.stable };
  }
  function resolveChain(chain) {
    let scope = document;
    for (let i = 0; i < chain.length - 1; i++) {
      let h; try { h = scope.querySelector(chain[i]); } catch (e) { return null; }
      if (!h || !h.shadowRoot) return null;
      scope = h.shadowRoot;
    }
    try { const m = scope.querySelectorAll(chain[chain.length - 1]); return m.length === 1 ? m[0] : null; } catch (e) { return null; }
  }

  const hiddenAX = n => n.nodeType === 1 && (n.hasAttribute('hidden') || n.getAttribute('aria-hidden') === 'true' || (n.style && n.style.display === 'none'));
  function textFrom(n, depth, isRoot) {
    if (depth > 7) return '';
    if (n.nodeType === 3) return n.nodeValue;
    if (n.nodeType !== 1 || hiddenAX(n)) return '';
    const tag = n.localName;
    if (tag === 'script' || tag === 'style' || tag === 'noscript' || tag === 'input' || tag === 'textarea' || tag === 'select') return '';
    if (!isRoot) { const al = clean(n.getAttribute('aria-label')); if (al) return ' ' + al + ' '; }
    if (tag === 'img') return ' ' + (n.getAttribute('alt') || n.getAttribute('title') || '') + ' ';
    if (tag === 'svg') {
      const al = clean(n.getAttribute('aria-label')); if (al) return ' ' + al + ' ';
      const t = n.querySelector('title'); if (t && clean(t.textContent)) return ' ' + t.textContent + ' ';
    }
    let out = '';
    const kids = n.shadowRoot ? n.shadowRoot.childNodes : n.childNodes;
    for (const c of kids) out += ' ' + textFrom(c, depth + 1, false);
    return out;
  }
  function axRole(el) {
    const r = (el.getAttribute('role') || '').trim().split(/\s+/)[0].toLowerCase();
    if (r) return r;
    const t = el.localName;
    if (t === 'a' && el.hasAttribute('href')) return 'link';
    if (t === 'button' || t === 'summary') return 'button';
    if (t === 'select') return (el.multiple || el.size > 1) ? 'listbox' : 'combobox';
    if (t === 'textarea') return 'textbox';
    if (t === 'input') {
      const ty = (el.type || 'text').toLowerCase();
      if (['button', 'submit', 'reset', 'image'].includes(ty)) return 'button';
      if (ty === 'checkbox' || ty === 'radio') return ty;
      if (ty === 'range') return 'slider';
      if (ty === 'number') return 'spinbutton';
      if (ty === 'search') return 'searchbox';
      return 'textbox';
    }
    if (el.isContentEditable) return 'textbox';
    return '';
  }
  const NAME_FROM_CONTENT = new Set(['button', 'link', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'tab', 'checkbox', 'radio', 'switch', 'option']);
  function axName(el, role) {
    const root = el.getRootNode();
    const lb = el.getAttribute('aria-labelledby');
    if (lb) {
      const s = clean(lb.split(/\s+/).map(i => { const n = root.getElementById ? root.getElementById(i) : null; return n ? textFrom(n, 0, true) : ''; }).join(' '));
      if (s) return s;
    }
    let v = clean(el.getAttribute('aria-label')); if (v) return v;
    const tag = el.localName, ty = (el.type || '').toLowerCase();
    if (tag === 'input' && ty === 'image') { v = clean(el.getAttribute('alt')); if (v) return v; }
    if (tag === 'input' && ['submit', 'button', 'reset'].includes(ty)) { v = clean(el.value); if (v) return v; }
    if (tag === 'input' || tag === 'textarea' || tag === 'select') {
      try { if (el.labels && el.labels.length) { v = clean(Array.from(el.labels).map(l => textFrom(l, 0, true)).join(' ')); if (v) return v; } } catch (e) {}
    }
    if (tag === 'img') { v = clean(el.getAttribute('alt')); if (v) return v; }
    if (NAME_FROM_CONTENT.has(role)) { v = clean(textFrom(el, 0, true)); if (v) return v.slice(0, 150); }
    v = clean(el.getAttribute('title')); if (v) return v;
    v = clean(el.getAttribute('placeholder')); if (v) return v;
    return '';
  }

  const overlays = [];
  const overlayEls = [];
  function considerOverlay(n) {
    if (overlayEls.some(o => composedContains(o, n))) return;
    let cs; try { cs = getComputedStyle(n); } catch (e) { return; }
    const isDialog = n.matches(DIALOG_SEL);
    if (!isDialog && cs.position !== 'fixed') return;
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return;
    const r = n.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return;
    const cover = (Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0))) / (vw * vh);
    if (cover < 0.02) return;
    const idCls = (n.id || '') + ' ' + ((typeof n.className === 'string' ? n.className : '') || '');
    const text = clean(n.innerText || n.textContent).slice(0, 400);
    if (!n.querySelector(SEL_CORE)) return;
    const z = parseInt(cs.zIndex, 10) || 0;
    let kind = null;
    if (COOKIE_RE.test(idCls + ' ' + text) && (isDialog || r.width >= 0.5 * vw)) kind = 'cookie_banner';
    else if (CHATW_RE.test(idCls) && cover < 0.6) kind = null;
    else if (isDialog || (cs.position === 'fixed' && z >= 100 && cover >= 0.2)) kind = 'modal';
    if (!kind) return;
    overlayEls.push(n);
    overlays.push({ idx: overlays.length, kind, selector: chainFor(n).chain.join(' '), text: text.slice(0, 200),
      rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }, cover: Math.round(cover * 100) / 100 });
  }
  if (document.body) {
    (function scan(n, d) { for (const c of n.children) { considerOverlay(c); if (d < 2) scan(c, d + 1); } })(document.body, 0);
  }
  for (const el of all) if (el.matches(DIALOG_SEL)) considerOverlay(el);
  const overlayOf = n => { for (let i = 0; i < overlayEls.length; i++) if (composedContains(overlayEls[i], n)) return i; return null; };

  const curMemo = new WeakMap();
  const cursorOf = n => { let v = curMemo.get(n); if (v === undefined) { v = getComputedStyle(n).cursor; curMemo.set(n, v); } return v; };
  const budget = opts.pointerBudgetMs || 500;
  const out = [];
  const forms = {};

  for (const el of all) {
    if (out.length >= MAX) break;
    const TAG = el.tagName.toUpperCase();
    if (SKIP.has(TAG)) continue;
    let source = null;
    if (el.matches(SEL_CORE)) source = 'semantic';
    else if (el.matches(SEL_TAB) && !el.querySelector(SEL_ANY)) source = 'tabindex';
    else if (opts.detectPointer !== false && performance.now() - t0 < budget &&
             !(el instanceof SVGElement && el.localName !== 'svg') && el.children.length <= 30) {
      if (cursorOf(el) === 'pointer') {
        const p = el.parentElement;
        if ((!p || cursorOf(p) !== 'pointer') && !el.closest(SEL_ANY) && !el.querySelector(SEL_ANY)) source = 'pointer';
      }
    }
    if (!source) continue;
    const rect = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    let visible = rect.width > 0 && rect.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.01;
    if (visible && el.checkVisibility) visible = el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
    if (!visible && !opts.includeHidden) continue;
    if (source === 'pointer' && rect.width * rect.height > 0.6 * vw * vh) continue;
    const tag = el.localName;
    const isFormCtl = ['input', 'button', 'select', 'textarea'].includes(tag);
    const type = isFormCtl ? (el.type || '') : (el.getAttribute('type') || '');
    const role = axRole(el);
    const axn = axName(el, role).slice(0, 150);
    let text = clean(el.innerText || el.textContent);
    if (!text && tag === 'input' && ['submit', 'button', 'reset'].includes(type)) text = clean(el.value);
    text = text.slice(0, 150);
    let label = '';
    try { if (el.labels && el.labels[0]) label = clean(el.labels[0].innerText); } catch (e) {}
    const iconBits = [];
    const kids = Array.from(el.querySelectorAll('svg,img,i,use,[class*="icon"]')).slice(0, 6);
    for (const n of kids) {
      const c = (typeof n.className === 'string' ? n.className : n.getAttribute('class')) || '';
      if (c) iconBits.push(c);
      const t = n.localName;
      if (t === 'img') iconBits.push(n.getAttribute('alt') || '', (n.getAttribute('src') || '').split('/').pop().split('?')[0]);
      if (t === 'use') iconBits.push(n.getAttribute('href') || n.getAttribute('xlink:href') || '');
      if (t === 'svg') { const ti = n.querySelector('title'); if (ti) iconBits.push(ti.textContent); iconBits.push(n.getAttribute('aria-label') || ''); }
    }
    const anc = [], ctx = [];
    let floating = cs.position === 'fixed';
    let p = el.parentElement;
    for (let i = 0; p && i < 6; i++, p = p.parentElement) {
      if (i < 5) anc.push(gid(p));
      ctx.push((p.id || '') + ' ' + ((typeof p.className === 'string' ? p.className : '') || ''));
      const pos = getComputedStyle(p).position;
      if (pos === 'fixed' || pos === 'sticky') floating = true;
    }
    const regionEl = el.closest('header,nav,footer,main,aside,dialog,form,[role=dialog],[role=navigation],[role=banner],[role=contentinfo],[role=search],[aria-modal=true]');
    const region = regionEl ? (regionEl.getAttribute('role') || regionEl.localName) : null;
    let form_id = null;
    const f = el.form || el.closest('form');
    if (f) {
      form_id = gid(f);
      if (!forms[form_id]) forms[form_id] = { action: f.getAttribute('action') || '', method: (f.getAttribute('method') || 'get').toLowerCase(), id: f.id || '', name: f.getAttribute('name') || '', selector: chainFor(f).chain.join(' ') };
    }
    let href = null;
    if (tag === 'a') { try { href = el.href; } catch (e) { href = el.getAttribute('href'); } }
    const ch = chainFor(el);
    const selector = ch.chain.join(' ');
    const selector_unique = resolveChain(ch.chain) === el;
    const locators = [];
    for (const a of ['data-testid', 'data-test', 'data-qa', 'data-cy']) {
      const v = el.getAttribute(a);
      if (v && cnt.get(rootId.get(el) + '|' + tag + '|' + a + '|' + v) === 1) { locators.push({ type: 'css', value: '[' + a + '="' + q(v) + '"]', stable: true }); break; }
    }
    if (el.id && !looksGenerated(el.id) && cnt.get(rootId.get(el) + '#' + el.id) === 1 && ch.chain.length === 1)
      locators.push({ type: 'css', value: '#' + esc(el.id), stable: true });
    if (role && axn && axn.length <= 80 && type !== 'password') locators.push({ type: 'role', role, name: axn, stable: true });
    const ph = clean(el.getAttribute('placeholder'));
    if (ph && ph.length <= 80) locators.push({ type: 'placeholder', value: ph, stable: true });
    if (!isFormCtl && text && text.length <= 40) locators.push({ type: 'text', value: text, stable: true });
    locators.push({ type: 'css', value: selector, stable: ch.stable });
    const inViewport = rect.bottom > 0 && rect.right > 0 && rect.top < vh && rect.left < vw;
    let clickable = null, blocked_by = null, blocked_by_overlay = null;
    const skipHit = tag === 'input' && ['checkbox', 'radio', 'file'].includes(type);
    if (visible && inViewport && !skipHit) {
      const cx = Math.min(vw - 1, Math.max(0, rect.x + rect.width / 2)), cy = Math.min(vh - 1, Math.max(0, rect.y + rect.height / 2));
      const rn = el.getRootNode();
      const hit = (rn.elementFromPoint ? rn : document).elementFromPoint(cx, cy);
      if (hit) {
        clickable = composedContains(el, hit) || composedContains(hit, el);
        if (!clickable) {
          blocked_by_overlay = overlayOf(hit);
          const hc = (typeof hit.className === 'string' ? hit.className : '') || '';
          blocked_by = hit.localName + (hit.id ? '#' + hit.id : '') + (hc ? '.' + hc.trim().split(/\s+/)[0] : '');
        }
      }
    }
    out.push({
      source, tag, type, role: el.getAttribute('role') || '', ax_role: role, ax_name: axn,
      editable: !!el.isContentEditable && tag !== 'input' && tag !== 'textarea',
      text, aria_label: clean(el.getAttribute('aria-label')), label,
      title: clean(el.getAttribute('title')), placeholder: clean(el.getAttribute('placeholder')),
      name: el.getAttribute('name') || '', dom_id: el.id || '',
      cls: ((typeof el.className === 'string' ? el.className : el.getAttribute('class')) || '').slice(0, 200),
      autocomplete: el.getAttribute('autocomplete') || '',
      testid: el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-qa') || '',
      href, icon: iconBits.join(' ').slice(0, 300), has_icon: kids.length > 0,
      disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true',
      visible, in_viewport: inViewport,
      rect: { x: Math.round(rect.x + scrollX), y: Math.round(rect.y + scrollY), w: Math.round(rect.width), h: Math.round(rect.height) },
      region, floating, in_shadow: el.getRootNode() instanceof ShadowRoot,
      anc, ctx: ctx.join(' ').slice(0, 400), form_id,
      selector, selector_unique, selector_stable: ch.stable, locators,
      clickable, blocked_by, blocked_by_overlay, in_overlay: overlayOf(el),
    });
  }

  return {
    meta: { title: document.title, lang: document.documentElement.lang || '',
            dir: document.documentElement.dir || (document.body ? getComputedStyle(document.body).direction : ''),
            url: location.href, viewport: { w: vw, h: vh }, extract_ms: Math.round(performance.now() - t0) },
    elements: out, forms, overlays,
  };
}