// Shared Multi-Page State, Uncluttered Cards, Navigation & Modals
window.SVState = {
  catalog: [],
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
    <header class="navbar">
      <a href="/" class="brand">
        <img src="/static/brand/opentryon-mark-light.svg" alt="" class="brand-mark" />
        <div class="brand-title">ShaadiVastra</div>
      </a>

      <nav class="nav-links" aria-label="Primary Navigation">
        <a href="/" class="nav-link ${activePage === 'home' ? 'active' : ''}">
          Home
        </a>
        <a href="/catalog" class="nav-link ${activePage === 'catalog' ? 'active' : ''}">
          All Dresses <span class="nav-badge" id="navBadgeCatalog">12</span>
        </a>
        <a href="/studio" class="nav-link ${activePage === 'studio' ? 'active' : ''}">
          Virtual Try-On
        </a>
        <a href="/demos" class="nav-link ${activePage === 'demos' ? 'active' : ''}">
          Model Demos
        </a>
        <a href="/wardrobe" class="nav-link ${activePage === 'wardrobe' ? 'active' : ''}">
          Saved &amp; Bookings <span class="nav-badge" id="navBadgeWardrobe">0</span>
        </a>
      </nav>

      <div class="nav-actions">
        <button type="button" class="btn-secondary" style="padding:10px 16px;" onclick="openGlobalAddDesignModal()">
          + Add Dress
        </button>
        <a href="/studio" class="btn-primary" style="padding:10px 18px;">
          Try On Now
        </a>
      </div>
    </header>
    <style>
      .sv-mobile-bottom-nav { display: none; }
      @media (max-width: 767px) {
        input, select, textarea { font-size: max(16px, 1rem) !important; }
        body { padding-bottom: calc(68px + env(safe-area-inset-bottom, 0px)); }
        .sv-mobile-bottom-nav {
          display: flex;
          position: fixed;
          left: 0;
          right: 0;
          bottom: 0;
          z-index: 999;
          background: rgba(250, 247, 240, 0.96);
          backdrop-filter: blur(12px);
          border-top: 1px solid rgba(31, 30, 27, 0.12);
          padding-bottom: env(safe-area-inset-bottom, 0px);
          justify-content: space-around;
          align-items: center;
        }
        .sv-mobile-bottom-nav a {
          min-height: 52px;
          min-width: 56px;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          font-size: 0.72rem;
          font-weight: 600;
          color: #57534E;
          text-decoration: none;
          padding: 6px 8px;
        }
        .sv-mobile-bottom-nav a.active { color: #9A3412; font-weight: 700; }
      }
    </style>
    <nav class="sv-mobile-bottom-nav" aria-label="Mobile Bottom Navigation">
      <a href="/" class="${activePage === 'home' ? 'active' : ''}"><span>Home</span></a>
      <a href="/catalog" class="${activePage === 'catalog' ? 'active' : ''}"><span>Catalog</span></a>
      <a href="/studio" class="${activePage === 'studio' ? 'active' : ''}"><span>Try-On</span></a>
      <a href="/demos" class="${activePage === 'demos' ? 'active' : ''}"><span>Demos</span></a>
      <a href="/wardrobe" class="${activePage === 'wardrobe' ? 'active' : ''}"><span>Wardrobe</span></a>
    </nav>
  `;
  if (!document.querySelector('link[rel="manifest"]')) {
    const mf = document.createElement('link');
    mf.rel = 'manifest';
    mf.href = '/manifest.webmanifest';
    document.head.appendChild(mf);
  }
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  }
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
          <a href="/studio">Virtual Try-On</a>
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
  window.SVState.catalog = data.designs || window.SVState.catalog;
  window.SVState.wishlistIds = data.wishlist_ids || [];
  window.SVState.savedLooksCount = data.saved_looks_count || 0;
  window.SVState.bookingsCount = data.bookings_count || 0;

  const catBadge = document.getElementById('navBadgeCatalog');
  if (catBadge) catBadge.textContent = data.catalog_count || window.SVState.catalog.length;

  const wardBadge = document.getElementById('navBadgeWardrobe');
  if (wardBadge) {
    const totalSaved = (data.wishlist_count || 0) + (data.saved_looks_count || 0) + (data.bookings_count || 0);
    wardBadge.textContent = totalSaved;
  }
}

async function refreshGlobalStateSummary(forceNetwork = false) {
  try {
    if (!forceNetwork) {
      const cached = sessionStorage.getItem('sv_bootstrap_v5');
      if (cached) {
        try {
          const parsed = JSON.parse(cached);
          _applyBootstrapData(parsed);
          // Revalidate silently in background (Stale-While-Revalidate)
          fetch('/api/v1/bootstrap')
            .then((r) => r.json())
            .then((fresh) => {
              if (fresh && fresh.success) {
                const freshStr = JSON.stringify(fresh);
                const changed = freshStr !== cached;
                sessionStorage.setItem('sv_bootstrap_v5', freshStr);
                _applyBootstrapData(fresh);
                if (changed && typeof window.onCatalogUpdated === 'function') {
                  window.onCatalogUpdated();
                }
              }
            })
            .catch(() => {});
          return window.SVState;
        } catch (_) {}
      }
    }

    const res = await fetch('/api/v1/bootstrap');
    const data = await res.json();
    if (data && data.success) {
      sessionStorage.setItem('sv_bootstrap_v5', JSON.stringify(data));
      _applyBootstrapData(data);
    }
    return window.SVState;
  } catch (err) {
    console.error('Error loading global state:', err);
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
    console.error('Failed to toggle wishlist:', err);
  }
}

// Ultra-clean, high-visibility card: Large photo + Designer + Title + Bold Price + 2 Buttons
function renderDressCardHTML(d, options = {}) {
  const isSaved = window.SVState.wishlistIds.includes(d.id);
  const isSelected = options.selectedId === d.id;
  const tryOnAction = options.onSelectStudio
    ? `onclick="${options.onSelectStudio}('${d.id}')"`
    : `onclick="window.location.href='/studio?design=${encodeURIComponent(d.id)}'"`;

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
          <span class="rent-price">₹${d.rent_price.toLocaleString('en-IN')} <small>/ 3 Days Rent</small></span>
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
              <select name="size" class="select-input">
                ${(d.sizes || []).map((s) => `<option value="${s}">${s}</option>`).join('')}
              </select>
            </div>
            <div>
              <label class="control-label">Delivery Date *</label>
              <input type="date" name="event_date" class="text-input" required value="2026-11-28" />
            </div>
          </div>

          <div class="control-group">
            <label class="control-label">Alteration Measurements (Optional)</label>
            <input type="text" name="measurements" class="text-input" placeholder="e.g. Chest 40 in, Waist 34 in, Height 5ft 9in" />
          </div>

          <div id="svBookingConfirmMsg" style="display:none; margin-top:14px; padding:12px 16px; background:#DCFCE7; border:1px solid #86EFAC; color:#14532D; border-radius:8px; font-size:0.9rem;"></div>

          <div style="display:flex; gap:12px; margin-top:20px; flex-wrap:wrap;">
            <a href="/studio?design=${encodeURIComponent(d.id)}" class="btn-secondary">
              Try On First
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
