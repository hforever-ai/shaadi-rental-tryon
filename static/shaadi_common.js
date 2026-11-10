// Shared Multi-Page State, Uncluttered Cards, Navigation & Modals
window.SVState = {
  catalog: [],
  models: [],
  wishlistIds: [],
  savedLooksCount: 0,
  bookingsCount: 0,
};

const SVG_BOOKMARK_OUTLINE = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`;
const SVG_BOOKMARK_SOLID = `<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.8"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`;

function renderTopNavbar(activePage) {
  const headerEl = document.getElementById('svGlobalHeader');
  if (!headerEl) return;

  headerEl.innerHTML = `
    <dialog class="Drawer" id="drawer" aria-label="Navigation drawer">
      <div class="Drawer-scroller">
        <nav class="Drawer-sheet" aria-label="Mobile Drawer Menu">
          <div style="display:flex; align-items:center; justify-content:space-between; padding:18px 20px; border-bottom:1px solid rgba(255,255,255,0.12);">
            <div>
              <div style="font-family:var(--font-serif); font-size:1.35rem; color:#FAF7F0; font-weight:500;">ShaadiVastra</div>
              <div style="font-size:0.72rem; color:#D6C7B2; letter-spacing:0.04em; text-transform:uppercase;">Royal Couture &amp; 3D Studio</div>
            </div>
            <button type="button" id="drawer-close" aria-label="Close menu" autofocus
              style="width:40px; height:40px; border-radius:999px; border:1px solid rgba(255,255,255,0.2); background:rgba(255,255,255,0.08); color:#FAF7F0; font-size:1.1rem; cursor:pointer;">✕</button>
          </div>
          <ul style="list-style:none; padding:16px 14px; display:flex; flex-direction:column; gap:6px; margin:0;">
            <li><a href="/" class="sv-drawer-link ${activePage === 'home' ? 'active' : ''}">🏛️ Royal Editorial Home</a></li>
            <li><a href="/catalog" class="sv-drawer-link ${activePage === 'catalog' ? 'active' : ''}">👗 Full-Body Catalog (28 Outfits)</a></li>
            <li><a href="/studio" class="sv-drawer-link ${activePage === 'studio' ? 'active' : ''}">👰 Wedding Couture Studio</a></li>
            <li><a href="/daily" class="sv-drawer-link ${activePage === 'daily' ? 'active' : ''}">🧵 Daily &amp; Custom Tailor (365-Day)</a></li>
            <li><a href="/demos" class="sv-drawer-link ${activePage === 'demos' ? 'active' : ''}">💎 Deep 3D-BRDF Model Demos</a></li>
            <li><a href="/wardrobe" class="sv-drawer-link ${activePage === 'wardrobe' ? 'active' : ''}">🛍️ Saved Looks &amp; Hygiene Bookings</a></li>
            <li style="margin-top:12px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.12);">
              <button type="button" class="btn-primary" style="width:100%; background:#D97706; border-color:#D97706; color:#fff;"
                onclick="document.getElementById('drawer-close').click(); openGlobalAddDesignModal();">+ Upload Counter Saree / Dress</button>
            </li>
          </ul>
        </nav>
      </div>
    </dialog>

    <header class="navbar top-bar">
      <div style="display:flex; align-items:center; gap:10px;">
        <button type="button" id="drawer-open" class="sv-hamburger-btn" aria-label="Menu" aria-expanded="false" aria-controls="drawer">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
            <path d="M3 6h18M3 12h18M3 18h18" stroke-linecap="round"/>
          </svg>
        </button>
        <a href="/" class="brand">
          <img src="/static/brand/opentryon-mark-light.svg" alt="" class="brand-mark" />
          <div class="brand-title">ShaadiVastra</div>
        </a>
      </div>

      <nav class="nav-links" aria-label="Primary Navigation">
        <a href="/" class="nav-link ${activePage === 'home' ? 'active' : ''}">
          Home
        </a>
        <a href="/catalog" class="nav-link ${activePage === 'catalog' ? 'active' : ''}">
          All Dresses <span class="nav-badge" id="navBadgeCatalog">28</span>
        </a>
        <a href="/studio" class="nav-link ${activePage === 'studio' ? 'active' : ''}">
          Wedding Studio
        </a>
        <a href="/daily" class="nav-link ${activePage === 'daily' ? 'active' : ''}">
          Daily &amp; Tailor
        </a>
        <a href="/demos" class="nav-link ${activePage === 'demos' ? 'active' : ''}">
          Model Demos
        </a>
        <a href="/wardrobe" class="nav-link ${activePage === 'wardrobe' ? 'active' : ''}">
          Saved &amp; Bookings <span class="nav-badge" id="navBadgeWardrobe">0</span>
        </a>
      </nav>

      <div class="nav-actions">
        <button type="button" class="btn-secondary sv-desktop-only-btn" style="padding:10px 16px;" onclick="openGlobalAddDesignModal()">
          + Add Dress
        </button>
        <a href="/studio" class="btn-primary sv-header-cta" style="padding:10px 18px;">
          Try On Now
        </a>
      </div>
    </header>
    <style>
      html { container-type: scroll-state; }
      :target { scroll-margin-top: 4.5rem; }
      .top-bar { transition: transform 0.22s ease; }
      @container scroll-state((scrolled: bottom) and (scrollable: top)) {
        .top-bar { transform: translateY(-100%); }
      }
      .top-bar:focus-within { transform: none; }
      .top-bar.is-hidden:not(:focus-within) { transform: translateY(-100%); }

      .sv-hamburger-btn {
        display: none;
        width: 44px;
        height: 44px;
        border-radius: 10px;
        border: 1px solid var(--border-hairline);
        background: var(--bg-page);
        color: var(--ink);
        align-items: center;
        justify-content: center;
        cursor: pointer;
      }

      /* Off-Canvas Swipeable Top-Layer Navigation Drawer (modern-web-guidance: navigation-drawer) */
      .Drawer {
        --drawer-width: min(20em, 80dvw, 100dvw - 24px);
        --drawer-backdrop: 0;
        inset: 0;
        width: auto;
        height: auto;
        max-width: none;
        max-height: none;
        margin: 0;
        padding: 0;
        background: transparent;
        border: 0;
        overflow: visible;
      }
      .Drawer::backdrop {
        background: #0F0A0C;
        opacity: calc(var(--drawer-backdrop) * 0.55);
      }
      .Drawer-scroller {
        position: relative;
        display: grid;
        grid-template-columns: var(--drawer-width) 100%;
        overflow-x: scroll;
        overscroll-behavior: none;
        scrollbar-width: none;
        scroll-snap-type: x mandatory;
      }
      @media (prefers-reduced-motion: no-preference) {
        .Drawer-scroller { scroll-behavior: smooth; }
      }
      .Drawer-scroller::after {
        content: '';
        scroll-snap-align: end;
        scroll-initial-target: nearest;
      }
      .Drawer-sheet {
        display: grid;
        grid-template-rows: auto 1fr;
        height: 100svh;
        background: #231118;
        color: #FAF7F0;
        overflow-y: auto;
        scroll-snap-align: start;
        scrollbar-width: none;
        box-shadow: 12px 0 36px rgba(0, 0, 0, 0.35);
      }
      .sv-drawer-link {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 12px 14px;
        border-radius: 10px;
        color: #EFECE6;
        text-decoration: none;
        font-weight: 600;
        font-size: 0.94rem;
      }
      .sv-drawer-link.active, .sv-drawer-link:hover {
        background: rgba(250, 224, 132, 0.14);
        color: #FDE68A;
      }
      @supports (animation-timeline: scroll()) {
        .Drawer {
          timeline-scope: --drawer-fade;
          animation: fade-drawer-backdrop linear both;
          animation-timeline: --drawer-fade;
        }
        .Drawer-scroller { scroll-timeline: --drawer-fade x; }
        @property --drawer-backdrop {
          syntax: '<number>';
          inherits: true;
          initial-value: 0;
        }
        @keyframes fade-drawer-backdrop {
          0% { --drawer-backdrop: 1; }
          100% { --drawer-backdrop: 0; }
        }
      }

      .sv-mobile-bottom-nav { display: none; }
      @media (max-width: 767px) {
        input, select, textarea { font-size: max(16px, 1rem) !important; }
        body {
          padding-bottom: calc(68px + env(safe-area-inset-bottom, 0px));
          overscroll-behavior-y: none;
        }
        .navbar {
          height: calc(56px + env(safe-area-inset-top, 0px));
          padding: env(safe-area-inset-top, 0px) 14px 0;
          flex-wrap: nowrap;
        }
        .nav-links, .sv-desktop-only-btn { display: none !important; }
        .sv-hamburger-btn { display: inline-flex; }
        .brand-title { font-size: 1.28rem; }
        .sv-header-cta { padding: 8px 13px !important; font-size: 0.8rem !important; border-radius: 999px !important; }
        .sv-mobile-bottom-nav {
          display: flex;
          position: fixed;
          left: 0;
          right: 0;
          bottom: 0;
          z-index: 999;
          background: rgba(250, 247, 240, 0.98);
          backdrop-filter: blur(14px);
          border-top: 1px solid rgba(127, 29, 29, 0.14);
          padding-bottom: env(safe-area-inset-bottom, 0px);
          justify-content: space-around;
          align-items: center;
          box-shadow: 0 -4px 20px rgba(17, 17, 17, 0.06);
        }
        .sv-mobile-bottom-nav a {
          min-height: 54px;
          min-width: 60px;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 3px;
          font-size: 0.68rem;
          font-weight: 700;
          color: #57534E;
          text-decoration: none;
          padding: 5px 8px;
          border-radius: 10px;
        }
        .sv-mobile-bottom-nav a.active {
          color: #7F1D1D;
          font-weight: 800;
        }
        .sv-mobile-bottom-nav a.active svg {
          stroke: #7F1D1D;
          background: rgba(127, 29, 29, 0.10);
          border-radius: 999px;
          padding: 2px 10px;
          width: 38px;
          height: 22px;
        }
      }
    </style>
    <nav class="sv-mobile-bottom-nav" aria-label="Mobile Bottom Navigation">
      <a href="/" class="${activePage === 'home' ? 'active' : ''}">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 10.5L12 3l9 7.5V21a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1v-10.5z"/></svg>
        <span>Home</span>
      </a>
      <a href="/catalog" class="${activePage === 'catalog' ? 'active' : ''}">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
        <span>Catalog</span>
      </a>
      <a href="/studio" class="${activePage === 'studio' ? 'active' : ''}">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 2l2.4 7.2H22l-6 4.8 2.4 7.2L12 16.4 5.6 21.2 8 14 2 9.2h7.6L12 2z"/></svg>
        <span>Wedding</span>
      </a>
      <a href="/daily" class="${activePage === 'daily' ? 'active' : ''}">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/><line x1="8.12" y1="8.12" x2="12" y2="12"/></svg>
        <span>Daily</span>
      </a>
      <a href="/wardrobe" class="${activePage === 'wardrobe' ? 'active' : ''}">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
        <span>Wardrobe</span>
      </a>
    </nav>
  `;

  _setupMobileDrawerAndScrollBar();
  _injectSpeculationRules();

  if (!document.querySelector('link[rel="manifest"]')) {
    const mf = document.createElement('link');
    mf.rel = 'manifest';
    mf.href = '/manifest.webmanifest';
    document.head.appendChild(mf);
  }
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').catch(() => { });
  }
}

function _setupMobileDrawerAndScrollBar() {
  if (!CSS.supports('container-type', 'scroll-state')) {
    const bar = document.querySelector('.top-bar');
    let lastY = window.scrollY;
    window.addEventListener('scroll', () => {
      const y = Math.max(0, Math.min(window.scrollY, document.documentElement.scrollHeight - window.innerHeight));
      if (y === lastY) return;
      if (bar) bar.classList.toggle('is-hidden', y > lastY && y > bar.offsetHeight);
      lastY = y;
    }, { passive: true });
  }

  const drawer = document.getElementById('drawer');
  const openBtn = document.getElementById('drawer-open');
  if (!drawer || !openBtn) return;
  const scroller = drawer.querySelector('.Drawer-scroller');
  const sheet = drawer.querySelector('.Drawer-sheet');
  const closeBtn = document.getElementById('drawer-close');

  async function openDrawer() {
    drawer.showModal();
    if (!CSS.supports('scroll-initial-target', 'nearest')) {
      scroller.scrollTo({ left: scroller.offsetWidth, behavior: 'instant' });
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    }
    scroller.scrollTo({ left: 0, behavior: 'auto' });
  }

  function closeDrawer() {
    scroller.scrollTo({ left: scroller.offsetWidth, behavior: 'auto' });
  }

  const visibleThreshold = 1 / Math.max(320, window.innerWidth);
  const observer = new IntersectionObserver(
    (entries) => {
      const entry = entries.at(-1);
      if (!entry) return;
      if (entry.intersectionRatio < visibleThreshold && drawer.open) {
        drawer.close();
        openBtn.setAttribute('aria-expanded', 'false');
      }
      if (entry.intersectionRatio === 1) {
        openBtn.setAttribute('aria-expanded', 'true');
      }
    },
    { root: drawer, threshold: [visibleThreshold, 1] }
  );
  observer.observe(sheet);

  if (!CSS.supports('animation-timeline: scroll()')) {
    scroller.addEventListener('scroll', () => {
      const ratio = 1 - scroller.scrollLeft / Math.max(1, sheet.offsetWidth);
      drawer.style.setProperty('--drawer-backdrop', String(Math.max(0, Math.min(1, ratio))));
    }, { passive: true });
  }

  openBtn.addEventListener('click', openDrawer);
  if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
  drawer.addEventListener('click', (event) => {
    if (!sheet.contains(event.target)) closeDrawer();
  });
  drawer.addEventListener('cancel', (event) => {
    if (event.cancelable) {
      event.preventDefault();
      closeDrawer();
    }
  });
}

function _injectSpeculationRules() {
  if (document.querySelector('script[type="speculationrules"]')) return;
  const spec = document.createElement('script');
  spec.type = 'speculationrules';
  spec.textContent = JSON.stringify({
    prefetch: [{
      tag: 'sv-prefetch-mpa',
      where: {
        and: [
          { href_matches: '/*' },
          { not: { href_matches: '/api/*' } },
          { not: { href_matches: '/outputs/*' } },
          { not: { selector_matches: '.do-not-prerender' } },
        ],
      },
      eagerness: 'eager',
    }],
    prerender: [{
      tag: 'sv-prerender-mpa',
      where: {
        and: [
          { href_matches: '/*' },
          { not: { href_matches: '/api/*' } },
          { not: { href_matches: '/outputs/*' } },
          { not: { selector_matches: '.do-not-prerender' } },
        ],
      },
      eagerness: 'moderate',
    }],
  });
  document.head.appendChild(spec);
}

function renderGlobalFooter() {
  const footerEl = document.getElementById('svGlobalFooter');
  if (!footerEl) return;
  footerEl.innerHTML = `
    <footer class="site-footer">
      <div class="footer-inner">
        <div>
          <strong style="color:var(--ink); font-family:var(--font-serif); font-size:1.3rem;">ShaadiVastra</strong>
          <span style="margin-left:12px;">Luxury Wedding Clothing Rental &amp; AI Virtual Try-On</span>
        </div>
        <div class="footer-links">
          <a href="/">Home</a>
          <a href="/catalog">All Dresses</a>
          <a href="/studio">Wedding Studio</a>
          <a href="/daily">Daily &amp; Tailor</a>
          <a href="/demos">Model Demos</a>
          <a href="/wardrobe">Saved &amp; Bookings</a>
        </div>
      </div>
    </footer>

    <div id="svToast" class="sv-toast" role="status" aria-live="polite"></div>

    <!-- Global Modal 1: Full Dress Details & 3-Day Rental Booking -->
    <dialog id="svInspectModal" closedby="any" aria-label="Dress Details and Rental Booking">
      <div class="modal-inner" id="svInspectModalBody"></div>
    </dialog>

    <!-- Global Modal 2: Add New Dress to Catalog -->
    <dialog id="svAddDesignModal" closedby="any" aria-labelledby="svAddModalTitle">
      <div class="modal-inner">
        <div class="modal-header">
          <div>
            <span class="eyebrow-label">Store Inventory</span>
            <h3 id="svAddModalTitle" class="section-title" style="font-size:1.75rem;">Add New Dress to Catalog</h3>
          </div>
          <button type="button" class="modal-close" aria-label="Close modal" onclick="closeSVDialog('svAddDesignModal')">✕</button>
        </div>

        <form id="svAddDesignForm" onsubmit="submitGlobalNewDesign(event)">
          <div class="two-col control-group">
            <div>
              <label class="control-label">Dress Title *</label>
              <input type="text" name="title" class="text-input" required placeholder="e.g. Royal Kanjeevaram Bridal Saree" />
            </div>
            <div>
              <label class="control-label">Designer / Brand</label>
              <input type="text" name="designer" class="text-input" value="ShaadiVastra Archive" />
            </div>
          </div>

          <div class="two-col control-group">
            <div>
              <label class="control-label">Category</label>
              <select name="collection" class="select-input">
                <option value="Bridal & Sangeet Lehengas">Bridal &amp; Sangeet Lehengas</option>
                <option value="Groom Sherwani & Bandhgala">Groom Sherwani &amp; Bandhgala</option>
                <option value="Gowns & Indo-Western">Gowns &amp; Indo-Western</option>
                <option value="Haldi & Mehendi Festive">Haldi &amp; Mehendi Festive</option>
              </select>
            </div>
            <div>
              <label class="control-label">Fit Mode</label>
              <select name="vton_category" class="select-input" onchange="this.form.gender.value = this.value === 'tops' ? 'Groom' : 'Bride'">
                <option value="one-pieces">Full Outfit (Lehenga / Gown / Saree)</option>
                <option value="tops">Upper Wear (Sherwani / Bandhgala / Jacket)</option>
              </select>
              <input type="hidden" name="gender" value="Bride" />
            </div>
          </div>

          <div class="two-col control-group">
            <div>
              <label class="control-label">3-Day Rent Price (₹)</label>
              <input type="number" name="rent_price" class="text-input" value="3999" required />
            </div>
            <div>
              <label class="control-label">Retail MRP (₹)</label>
              <input type="number" name="mrp" class="text-input" value="65000" required />
            </div>
          </div>

          <div class="two-col control-group">
            <div>
              <label class="control-label">Fabric</label>
              <input type="text" name="fabric" class="text-input" value="Pure Raw Silk" />
            </div>
            <div>
              <label class="control-label">Embroidery / Work</label>
              <input type="text" name="embroidery" class="text-input" value="Handcrafted Zardosi" />
            </div>
          </div>

          <div class="control-group">
            <label class="control-label">Upload Dress Photo *</label>
            <input type="file" name="garment_image" accept="image/*" required class="text-input" />
          </div>

          <div id="svAddDesignError" style="display:none; margin-top:12px; padding:12px; background:#FEE2E2; border:1px solid #FCA5A5; color:#7F1D1D; border-radius:8px; font-size:0.88rem;"></div>

          <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:24px;">
            <button type="button" class="btn-secondary" onclick="closeSVDialog('svAddDesignModal')">Cancel</button>
            <button type="submit" class="btn-primary" id="svAddDesignSubmitBtn">Save to Catalog</button>
          </div>
        </form>
      </div>
    </dialog>
  `;

  setupDialogLightDismissFallback();
}

function setupDialogLightDismissFallback() {
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    document.querySelectorAll('dialog[closedby="any"]').forEach((dlg) => {
      if (dlg.dataset.fallbackBound) return;
      dlg.dataset.fallbackBound = '1';
      dlg.addEventListener('click', (event) => {
        if (event.target !== dlg) return;
        const rect = dlg.getBoundingClientRect();
        const isDialogContent = (
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width
        );
        if (!isDialogContent) dlg.close();
      });
    });
  }
}

function openSVDialog(id) {
  const dlg = document.getElementById(id);
  if (!dlg) return;
  dlg.returnValue = '';
  dlg.showModal();
}

function closeSVDialog(id) {
  const dlg = document.getElementById(id);
  if (dlg && dlg.open) dlg.close();
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function showSVToast(message) {
  const toast = document.getElementById('svToast');
  if (!toast) return;
  toast.textContent = String(message ?? '');
  toast.style.display = 'inline-flex';
  clearTimeout(window._svToastTimer);
  window._svToastTimer = setTimeout(() => {
    toast.style.display = 'none';
  }, 3400);
}

function _applyBootstrapData(data) {
  if (!data || !data.success) return;
  window.SVState.catalog = data.all_designs || data.designs || window.SVState.catalog;
  window.SVState.models = data.all_models || data.models || [];
  window.SVState.wishlistIds = data.wishlist_ids || [];
  window.SVState.savedLooksCount = data.saved_looks_count || 0;
  window.SVState.bookingsCount = data.bookings_count || 0;

  const catBadge = document.getElementById('navBadgeCatalog');
  if (catBadge) catBadge.textContent = data.all_catalog_count || data.catalog_count || window.SVState.catalog.length;

  const wardBadge = document.getElementById('navBadgeWardrobe');
  if (wardBadge) {
    const totalSaved = (data.wishlist_count || 0) + (data.saved_looks_count || 0) + (data.bookings_count || 0);
    wardBadge.textContent = totalSaved;
  }
}

async function refreshGlobalStateSummary(forceNetwork = false) {
  try {
    if (!forceNetwork) {
      const cached = sessionStorage.getItem('sv_bootstrap_v8');
      if (cached) {
        try {
          const parsed = JSON.parse(cached);
          if (parsed && Array.isArray(parsed.models) && parsed.models.length > 0) {
            _applyBootstrapData(parsed);
            // Revalidate silently in background (Stale-While-Revalidate)
            fetch('/api/v1/bootstrap')
              .then((r) => r.json())
              .then((fresh) => {
                if (fresh && fresh.success) {
                  const freshStr = JSON.stringify(fresh);
                  const changed = freshStr !== cached;
                  sessionStorage.setItem('sv_bootstrap_v8', freshStr);
                  _applyBootstrapData(fresh);
                  if (changed && typeof window.onCatalogUpdated === 'function') {
                    window.onCatalogUpdated();
                  }
                }
              })
              .catch(() => { });
            return window.SVState;
          }
        } catch (_) { }
      }
    }

    const res = await fetch('/api/v1/bootstrap');
    const data = await res.json();
    if (data && data.success) {
      sessionStorage.setItem('sv_bootstrap_v8', JSON.stringify(data));
      _applyBootstrapData(data);
    }
    return window.SVState;
  } catch (err) {
    if (typeof window.showSVToast === 'function') window.showSVToast('Offline cache mode active');
    return window.SVState;
  }
}

async function toggleWishlistDesign(designId, btnEl) {
  try {
    const res = await fetch('/api/v1/wishlist/toggle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ design_id: designId }),
    });
    const data = await res.json();
    if (data.success) {
      window.SVState.wishlistIds = data.wishlist_ids || [];
      if (btnEl) {
        btnEl.classList.toggle('saved', data.saved);
        btnEl.innerHTML = data.saved ? SVG_BOOKMARK_SOLID : SVG_BOOKMARK_OUTLINE;
      }
      const d = window.SVState.catalog.find((x) => x.id === designId);
      const name = d ? d.title : designId;
      showSVToast(
        data.saved
          ? `Saved <strong>${name}</strong> to <a href="/wardrobe" style="color:#fff; text-decoration:underline; margin-left:4px;">Saved &amp; Bookings</a>`
          : `Removed ${name} from Saved`
      );
      refreshGlobalStateSummary(true);
      if (typeof window.onWishlistUpdated === 'function') {
        window.onWishlistUpdated();
      }
    }
  } catch (err) {
    if (typeof window.showSVToast === 'function') window.showSVToast('Could not update wishlist');
  }
}

// Ultra-clean, high-visibility card: Large photo + Designer + Title + Bold Price + 2 Buttons
function renderDressCardHTML(d, options = {}) {
  const isSaved = window.SVState.wishlistIds.includes(d.id);
  const isSelected = options.selectedId === d.id;
  const targetStudioPage = d.studio_page || (d.shopping_segment === 'daily_wear' ? '/daily' : '/studio');
  const tryOnAction = options.onSelectStudio
    ? `onclick="${options.onSelectStudio}('${d.id}')"`
    : `onclick="window.location.href='${targetStudioPage}?design=${encodeURIComponent(d.id)}'"`;

  return `
    <article class="dress-card ${isSelected ? 'selected-for-tryon' : ''}" data-id="${d.id}">
      <img src="${d.image_url}" alt="${d.title}" width="600" height="800" loading="lazy" decoding="async" />
      <div class="card-floating-badges">
        <span class="badge-tag">${d.occasion}</span>
        <button
          type="button"
          class="btn-wishlist-heart ${isSaved ? 'saved' : ''}"
          title="${isSaved ? 'Saved' : 'Save Dress'}"
          aria-label="Save ${d.title}"
          onclick="toggleWishlistDesign('${d.id}', this)"
        >${isSaved ? SVG_BOOKMARK_SOLID : SVG_BOOKMARK_OUTLINE}</button>
      </div>
      <header>
        <div class="dress-designer">${d.designer}</div>
        <h3 class="dress-title">${d.title}</h3>
      </header>
      <div class="card-body">
        <div class="price-row">
          ${d.shopping_segment === 'daily_wear'
            ? `<span class="rent-price">₹${(d.buy_price || d.mrp).toLocaleString('en-IN')} <small>Buy · +₹${(d.stitching_price || 399).toLocaleString('en-IN')} Stitch</small></span>`
            : `<span class="rent-price">₹${d.rent_price.toLocaleString('en-IN')} <small>/ 3 Days Rent</small></span>`
          }
          <span class="mrp-strike">MRP ₹${d.mrp.toLocaleString('en-IN')}</span>
        </div>
      </div>
      <footer>
        <button type="button" class="btn-card-tryon" ${tryOnAction}>
          ${isSelected ? 'Selected' : 'Try On Dress'}
        </button>
        <button type="button" class="btn-card-inspect" onclick="openGlobalInspectModal('${d.id}')">
          Details &amp; Rent
        </button>
      </footer>
    </article>
  `;
}

function openGlobalInspectModal(designId) {
  const d = window.SVState.catalog.find((item) => item.id === designId) || window.SVState.catalog[0];
  if (!d) return;
  const savings = d.mrp - d.rent_price;
  const isSaved = window.SVState.wishlistIds.includes(d.id);
  const body = document.getElementById('svInspectModalBody');
  if (!body) return;

  body.innerHTML = `
    <div class="modal-header">
      <div>
        <span class="eyebrow-label">${d.designer} · ${d.id}</span>
        <h3 class="section-title" style="font-size:1.85rem;">${d.title}</h3>
      </div>
      <button type="button" class="modal-close" aria-label="Close modal" onclick="closeSVDialog('svInspectModal')">✕</button>
    </div>

    <div class="inspect-grid">
      <div>
        <img src="${d.image_url}" alt="${d.title}" class="inspect-img" />
        <button
          type="button"
          class="btn-secondary"
          style="width:100%; margin-top:12px;"
          onclick="toggleWishlistDesign('${d.id}', null); closeSVDialog('svInspectModal');"
        >
          ${isSaved ? 'Remove from Saved List' : 'Save Dress to Shortlist'}
        </button>
      </div>
      <div>
        <div class="price-row" style="margin-bottom:6px;">
          <span class="rent-price" style="font-size:1.65rem;">₹${d.rent_price.toLocaleString('en-IN')} <small>/ 3-Day Rental</small></span>
          <span class="mrp-strike">MRP ₹${d.mrp.toLocaleString('en-IN')}</span>
        </div>
        <p style="font-size:0.9rem; color:var(--accent-bronze); font-weight:700; margin-bottom:16px;">
          Save ₹${savings.toLocaleString('en-IN')} · Includes Free Custom Alteration &amp; Dry-Cleaning
        </p>

        <div class="spec-table">
          <div class="spec-item">
            <strong>Fabric</strong>
            ${d.fabric}
          </div>
          <div class="spec-item">
            <strong>Embroidery / Work</strong>
            ${d.embroidery}
          </div>
          <div class="spec-item">
            <strong>Occasion</strong>
            ${d.occasion}
          </div>
          <div class="spec-item">
            <strong>Refundable Deposit</strong>
            ₹${d.deposit.toLocaleString('en-IN')} (100% Refundable)
          </div>
        </div>

        <form id="svBookingForm" onsubmit="submitGlobalBooking(event, '${d.id}')" style="margin-top:16px; padding-top:16px; border-top:1px solid var(--border-hairline);">
          <div class="two-col">
            <div>
              <label class="control-label">Your Name *</label>
              <input type="text" name="customer_name" class="text-input" required placeholder="e.g. Aarav / Priya Sharma" />
            </div>
            <div>
              <label class="control-label">WhatsApp Number *</label>
              <input type="tel" name="phone" class="text-input" required placeholder="+91 98765 43210" />
            </div>
          </div>

          <div class="two-col control-group">
            <div>
              <label class="control-label">Select Size</label>
              <select name="size" id="svModalSizeSelect" class="select-input" onchange="refreshModalRentalTimelineQuote('${d.id}')">
                ${(d.sizes || []).map((s) => `<option value="${s}">${s}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="control-label">Event / Wedding Date *</label>
              <input type="date" name="event_date" id="svModalEventDateInput" class="text-input" required value="2026-11-28" onchange="refreshModalRentalTimelineQuote('${d.id}')" />
            </div>
          </div>

          <div class="two-col control-group">
            <div>
              <label class="control-label">${d.gender === 'Groom' ? 'Footwear / Mojari Lift (Length Fit)' : 'Footwear Heel Height (Hem Fit)'}</label>
              <select id="svModalHeelSelect" class="select-input" onchange="refreshModalRentalTimelineQuote('${d.id}')">
                ${d.gender === 'Groom' ? `
                  <option value="0.0">0.0&quot; Barefoot / Flat Jutti</option>
                  <option value="0.5" selected>0.5&quot; Royal Mojari / Jutti</option>
                  <option value="1.0">1.0&quot; Jodhpuri Formal Oxford Shoe</option>
                  <option value="1.5">1.5&quot; Elevated Groom Loafer</option>
                ` : `
                  <option value="0.0">0.0&quot; Flat Mojari / Jutti</option>
                  <option value="2.0">2.0&quot; Comfort Block Heel</option>
                  <option value="3.0" selected>3.0&quot; Bridal Wedge Heel</option>
                  <option value="4.0">4.0&quot; High Stiletto Heel</option>
                `}
              </select>
            </div>
            <div>
              <label class="control-label">Alteration Measurements (Optional)</label>
              <input type="text" name="measurements" id="svModalMeasurementsInput" class="text-input" placeholder="${d.gender === 'Groom' ? 'e.g. Chest 40 in, Collar 16 in, +0.5 in Mojari' : 'e.g. Bust 36 in, Waist 30 in, +3 in Heel'}" />
            </div>
          </div>

          <div style="margin-top:10px; padding:11px 13px; background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px;">
            <label style="display:flex; align-items:flex-start; gap:8px; cursor:pointer; font-size:0.82rem; font-weight:700; color:#78350F;">
              <input type="checkbox" id="svWaiverToggle" checked onchange="refreshModalRentalTimelineQuote('${d.id}')" style="margin-top:3px;" />
              <span>🛡️ <strong>₹299 Zari, Sequin &amp; Haldi/Mehendi Stain Protection Waiver</strong> — Slashes refundable security deposit by <strong>70%</strong> &amp; covers up to ₹15,000 accidental wedding wear-and-tear.</span>
            </label>
          </div>

          <div id="svTimelineQuoteBanner" style="margin-top:10px; padding:11px 13px; background:#F0FDF4; border:1px solid #BBF7D0; border-radius:12px; font-size:0.78rem; color:#14532D;">
            🚚 Calculating 3-Day Advance Trial Delivery Timeline &amp; Deposit Shield...
          </div>

          <div id="svBookingConfirmMsg" style="display:none; margin-top:14px; padding:12px 16px; background:#DCFCE7; border:1px solid #86EFAC; color:#14532D; border-radius:8px; font-size:0.9rem;"></div>

          <div style="display:flex; gap:12px; margin-top:20px; flex-wrap:wrap;">
            <a href="${d.studio_page || (d.shopping_segment === 'daily_wear' ? '/daily' : '/studio')}?design=${encodeURIComponent(d.id)}" class="btn-secondary">
              ${d.shopping_segment === 'daily_wear' ? '🧵 Try On in Daily &amp; Tailor Studio' : '👰 Try On in Wedding Studio'}
            </a>
            <a href="/studio?usecase=jodi&${d.gender === 'Groom' ? 'groom=' + encodeURIComponent(d.id) : 'bride=' + encodeURIComponent(d.id)}" class="btn-secondary" style="background:#FDF2F8; border-color:#BE185D; color:#9D174D;">
              💑 Pair in Bride + Groom Jodi
            </a>
            <button type="submit" class="btn-primary" id="svConfirmBookingBtn">
              Book for 3 Days (₹${d.rent_price.toLocaleString('en-IN')})
            </button>
          </div>
        </form>
      </div>
    </div>
  `;
  openSVDialog('svInspectModal');
  refreshModalRentalTimelineQuote(d.id);
}

async function refreshModalRentalTimelineQuote(designId) {
  const banner = document.getElementById('svTimelineQuoteBanner');
  const sizeEl = document.getElementById('svModalSizeSelect');
  const dateEl = document.getElementById('svModalEventDateInput');
  const heelEl = document.getElementById('svModalHeelSelect');
  const waiverEl = document.getElementById('svWaiverToggle');
  const btn = document.getElementById('svConfirmBookingBtn');
  if (!banner || !sizeEl || !dateEl) return;
  const d = (window.SVState.catalog || []).find((item) => item.id === designId) || {};
  const rentInr = d.rent_price || 4499;
  const baseDepInr = d.deposit || 8000;
  try {
    const resp = await fetch('/api/v1/lifecycle/rental-timeline-quote', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        design_id: designId,
        size: sizeEl.value,
        event_date: dateEl.value,
        rent_price_inr: rentInr,
        base_deposit_inr: baseDepInr,
        opt_in_stain_protection_waiver: Boolean(waiverEl && waiverEl.checked),
        heel_inches: parseFloat(heelEl ? heelEl.value : '3.0') || 3.0,
      }),
    });
    const q = await resp.json();
    if (!resp.ok || q.status !== 'success') return;
    if (!q.is_available) {
      banner.style.background = '#FEF2F2';
      banner.style.borderColor = '#FECACA';
      banner.style.color = '#7F1D1D';
      banner.innerHTML = `<strong>📅 Date Conflict:</strong> ${escapeHtml(q.conflict_reason)}`;
      return;
    }
    banner.style.background = '#F0FDF4';
    banner.style.borderColor = '#BBF7D0';
    banner.style.color = '#14532D';
    banner.innerHTML = `
      <div style="font-weight:800; margin-bottom:4px;">✅ 3-Day Advance Trial Delivery Guaranteed • Deposit Reduced to ₹${q.effective_refundable_deposit_inr.toLocaleString('en-IN')} (Save ₹${q.deposit_saved_inr.toLocaleString('en-IN')} / was ₹${q.base_deposit_inr.toLocaleString('en-IN')})</div>
      <div style="display:flex; flex-wrap:wrap; gap:10px; font-size:0.74rem; color:#166534;">
        <span>📦 <strong>Doorstep Trial:</strong> ${escapeHtml(q.doorstep_trial_delivery_date)} (-3d)</span>
        <span>🪡 <strong>Free Alteration Buffer:</strong> ${escapeHtml(q.free_alteration_buffer_date)} (-2d)</span>
        <span>🎉 <strong>Wedding Day:</strong> ${escapeHtml(q.event_date)}</span>
        <span>🔄 <strong>Return Pickup:</strong> ${escapeHtml(q.return_pickup_date)} (+2d)</span>
      </div>
    `;
    if (btn) {
      const totalNow = rentInr + q.waiver_fee_inr + q.effective_refundable_deposit_inr;
      btn.textContent = `Book Outfit (₹${rentInr.toLocaleString('en-IN')} Rent • Total w/ Deposit ₹${totalNow.toLocaleString('en-IN')})`;
    }
  } catch (_) {}
}

async function submitGlobalBooking(event, designId) {
  event.preventDefault();
  const form = event.target;
  const btn = document.getElementById('svConfirmBookingBtn');
  const msg = document.getElementById('svBookingConfirmMsg');
  btn.disabled = true;
  btn.textContent = 'Saving Booking...';

  try {
    const fd = new FormData(form);
    const payload = {
      design_id: designId,
      customer_name: fd.get('customer_name'),
      phone: fd.get('phone'),
      size: fd.get('size'),
      event_date: fd.get('event_date'),
      measurements: fd.get('measurements'),
    };
    const res = await fetch('/api/v1/bookings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      msg.style.display = 'block';
      msg.style.background = '#FEE2E2';
      msg.style.borderColor = '#FCA5A5';
      msg.style.color = '#7F1D1D';
      msg.innerHTML = `<strong>📅 7-Day Rental Date-Collision Lock:</strong><br/>${escapeHtml(data.message || data.detail || 'Date unavailable due to ±3-day sanitization buffer.')}`;
      return;
    }
    if (data.success) {
      msg.style.display = 'block';
      msg.style.background = '#DCFCE7';
      msg.style.borderColor = '#86EFAC';
      msg.style.color = '#14532D';
      const hyg = data.booking.hygiene_passport || {};
      const hygBadge = hyg.certificate_id
        ? `<div style="margin-top:6px; font-size:0.8rem; color:#065F46;">🛡️ <strong>Hygiene Passport:</strong> ${escapeHtml(hyg.certificate_id)} · Seal <code>${escapeHtml(hyg.tamper_seal_code || '')}</code> (135°C Steam + 254nm UV-C)</div>`
        : '';
      msg.innerHTML = `Booking <strong>${data.booking.booking_id}</strong> confirmed! View in <a href="/wardrobe" style="color:#14532D; font-weight:700; text-decoration:underline;">Saved &amp; Bookings</a>.${hygBadge}`;
      showSVToast(`Booking ${data.booking.booking_id} confirmed!`);
      refreshGlobalStateSummary(true);
      if (typeof window.onBookingCreated === 'function') {
        window.onBookingCreated(data.booking);
      }
    }
  } catch (err) {
    alert('Booking error: ' + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Book for 3 Days';
  }
}

function openGlobalAddDesignModal() {
  const errBox = document.getElementById('svAddDesignError');
  if (errBox) errBox.style.display = 'none';
  openSVDialog('svAddDesignModal');
}

async function submitGlobalNewDesign(event) {
  event.preventDefault();
  const form = event.target;
  const btn = document.getElementById('svAddDesignSubmitBtn');
  const errBox = document.getElementById('svAddDesignError');
  errBox.style.display = 'none';
  btn.disabled = true;
  btn.textContent = 'Saving...';

  try {
    const fd = new FormData(form);
    const res = await fetch('/api/v1/catalog', { method: 'POST', body: fd });
    const data = await res.json();
    if (!res.ok) {
      const detail = data.detail || {};
      errBox.style.display = 'block';
      errBox.innerHTML = `<strong>${escapeHtml(detail.title || 'Invalid Dress Photo')}</strong><br/>${escapeHtml(detail.reason || JSON.stringify(detail))}`;
      return;
    }
    window.SVState.catalog.unshift(data.design);
    showSVToast(`Added ${data.design.title} to Catalog`);
    form.reset();
    closeSVDialog('svAddDesignModal');
    await refreshGlobalStateSummary();
    if (typeof window.onCatalogUpdated === 'function') {
      window.onCatalogUpdated(data.design);
    }
  } catch (err) {
    errBox.style.display = 'block';
    errBox.textContent = 'Error uploading design: ' + err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Save to Catalog';
  }
}
