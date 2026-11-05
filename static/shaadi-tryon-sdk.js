/**
 * ShaadiVastra Couture AI — 1-Line E-Commerce & Showroom Website Embed SDK (`shaadi-tryon-sdk.js`)
 * ================================================================================================
 * Drop this single script onto ANY website (Shopify, WooCommerce, Next.js, React, Custom HTML):
 *
 *   <script src="https://shaadivastra.aarambhax.in/static/shaadi-tryon-sdk.js"></script>
 *   <button onclick="ShaadiTryOn.open({ designId: 'SV-117', packetType: 'folded-saree' })">
 *     ✨ Virtual Try-On (3D Saree / Suit / Sherwani)
 *   </button>
 */
(function (window) {
  const DEFAULT_HOST = 'https://shaadivastra.aarambhax.in';
  let modalEl = null;
  let iframeEl = null;

  function ensureModal(hostUrl) {
    if (modalEl) return;
    modalEl = document.createElement('div');
    modalEl.id = 'shaadi-tryon-sdk-modal';
    modalEl.style.cssText =
      'display:none;position:fixed;inset:0;z-index:999999;background:rgba(15,23,42,0.78);backdrop-filter:blur(4px);align-items:center;justify-content:center;padding:16px;';

    const card = document.createElement('div');
    card.style.cssText =
      'position:relative;width:100%;max-width:1360px;height:92vh;background:#FAF8F5;border-radius:14px;overflow:hidden;box-shadow:0 25px 60px rgba(0,0,0,0.45);border:1px solid rgba(217,119,6,0.35);display:flex;flex-direction:column;';

    const header = document.createElement('div');
    header.style.cssText =
      'display:flex;align-items:center;justify-content:space-between;padding:10px 18px;background:#141413;color:#FDE68A;font-family:system-ui,-apple-system,sans-serif;font-size:14px;font-weight:700;';
    header.innerHTML =
      '<span>✨ ShaadiVastra Couture AI — 16-Bit Virtual Fitting Room (Women • Men • Unstitched Packets)</span>';

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.textContent = '✕ Close Studio';
    closeBtn.style.cssText =
      'background:#7F1D1D;color:#fff;border:none;border-radius:6px;padding:6px 12px;font-size:12px;font-weight:700;cursor:pointer;';
    closeBtn.onclick = function () {
      modalEl.style.display = 'none';
    };

    header.appendChild(closeBtn);
    iframeEl = document.createElement('iframe');
    iframeEl.style.cssText = 'width:100%;flex:1;border:none;background:#FAF8F5;';
    iframeEl.allow = 'camera; microphone; clipboard-write';

    card.appendChild(header);
    card.appendChild(iframeEl);
    modalEl.appendChild(card);
    document.body.appendChild(modalEl);
  }

  window.ShaadiTryOn = {
    open: function (options) {
      const opts = options || {};
      const host = (opts.host || DEFAULT_HOST).replace(/\/$/, '');
      ensureModal(host);
      const params = new URLSearchParams();
      if (opts.designId) params.set('design', opts.designId);
      if (opts.packetType) params.set('packet_type', opts.packetType);
      if (opts.garmentUrl) params.set('garment_url', opts.garmentUrl);
      const qs = params.toString();
      iframeEl.src = host + '/studio' + (qs ? '?' + qs : '');
      modalEl.style.display = 'flex';
    },
    close: function () {
      if (modalEl) modalEl.style.display = 'none';
    },
  };
})(window);
