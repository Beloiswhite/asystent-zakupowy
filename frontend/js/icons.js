/*
 * Ikony i ilustracje SVG. Wszystko jest rysowane lokalnie, bez zewnętrznych obrazów.
 * Ilustracja produktu jest używana wtedy, gdy backend nie zwróci pola `image`.
 */
(function () {
  'use strict';

  // Logo: torba zakupowa z przerwami w obrysie (oko „domyka” kształt) i trzema kropkami rozmowy.
  const logo = `
    <svg viewBox="0 0 32 32" width="32" height="32" fill="none" stroke="currentColor"
         stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12.8 11V9.6a3.2 3.2 0 0 1 6.4 0V11"/>
      <path d="M10.4 11h11.2"/>
      <path d="M7.4 13.4 6.2 26.2q-.1 1.8 1.7 1.8h4.3"/>
      <path d="M19.8 28h4.3q1.8 0 1.7-1.8L24.6 13.4"/>
      <circle cx="12.4" cy="20" r="1.35" fill="currentColor" stroke="none"/>
      <circle cx="16" cy="20" r="1.35" fill="currentColor" stroke="none"/>
      <circle cx="19.6" cy="20" r="1.35" fill="currentColor" stroke="none"/>
    </svg>`;

  const mic = `
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <rect x="9" y="3" width="6" height="11" rx="3"/>
      <path d="M5.5 11a6.5 6.5 0 0 0 13 0"/>
      <path d="M12 17.5V21"/>
    </svg>`;

  const alert = `
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 3.5 2.8 19.5h18.4z"/>
      <path d="M12 10v4.2"/>
      <circle cx="12" cy="17" r=".6" fill="currentColor"/>
    </svg>`;

  const info = `
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="12" cy="12" r="9"/>
      <path d="M12 11v5.5"/>
      <circle cx="12" cy="7.8" r=".6" fill="currentColor"/>
    </svg>`;

  const check = `
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
         stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
      <path d="m5 12.5 4.5 4.5L19 7.5"/>
    </svg>`;

  const stop = `
    <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
      <rect x="6.5" y="6.5" width="11" height="11" rx="2"/>
    </svg>`;

  const speaker = `
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor"
         stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/>
      <path d="M15.5 9a4.2 4.2 0 0 1 0 6"/>
      <path d="M18.3 6.5a8 8 0 0 1 0 11"/>
    </svg>`;

  const ICONS = { logo, mic, stop, speaker, alert, info, check };

  // Kolory produktów używane w ilustracjach.
  const COLORS = {
    czarny: '#2B2F36',
    'biały': '#F4F5F7',
    szary: '#8B94A3',
    srebrny: '#C5CBD3',
    niebieski: '#2F6FDB',
    czerwony: '#D23B3B',
    zielony: '#2E9E6A',
    'różowy': '#E58BB0',
  };

  function darker(hex, amount) {
    const n = parseInt(hex.slice(1), 16);
    const ch = (shift) => Math.max(0, Math.round(((n >> shift) & 255) * (1 - amount)));
    return `rgb(${ch(16)}, ${ch(8)}, ${ch(0)})`;
  }

  function overEar(c, s) {
    return `
      <path d="M31 54V45a29 29 0 0 1 58 0v9" fill="none" stroke="${s}" stroke-width="6" stroke-linecap="round"/>
      <rect x="20" y="46" width="19" height="29" rx="8" fill="${c}" stroke="${s}" stroke-width="2"/>
      <rect x="81" y="46" width="19" height="29" rx="8" fill="${c}" stroke="${s}" stroke-width="2"/>`;
  }

  function inEar(c, s) {
    const bud = (x, flip) => `
      <g transform="translate(${x} 28) scale(${flip ? -1 : 1} 1)">
        <circle cx="0" cy="10" r="11" fill="${c}" stroke="${s}" stroke-width="2"/>
        <rect x="-4.5" y="16" width="9" height="30" rx="4.5" fill="${c}" stroke="${s}" stroke-width="2"/>
      </g>`;
    return bud(46, false) + bud(74, true);
  }

  function shoe(c, s) {
    return `
      <path d="M17 63c0-10 4-18 11-20l17-4c6-2 10-7 12-12l9 2c2 8 8 13 18 16l14 6c6 2 8 6 8 12z"
            fill="${c}" stroke="${s}" stroke-width="2" stroke-linejoin="round"/>
      <path d="M50 37l6 4M46 42l6 4M42 47l6 4" stroke="${s}" stroke-width="2" stroke-linecap="round"/>
      <rect x="14" y="62" width="94" height="10" rx="5" fill="#FFFFFF" stroke="${s}" stroke-width="2"/>`;
  }

  function laptop(c, s) {
    return `
      <rect x="27" y="20" width="66" height="42" rx="3" fill="${c}" stroke="${s}" stroke-width="2"/>
      <rect x="32" y="25" width="56" height="32" rx="1.5" fill="#1C2333" opacity=".88"/>
      <path d="M18 64h84l-6 7H24z" fill="${c}" stroke="${s}" stroke-width="2" stroke-linejoin="round"/>`;
  }

  function productIllustration(product) {
    const attrs = product.attributes || {};
    const color = COLORS[attrs.kolor] || '#8B94A3';
    const stroke = darker(color.startsWith('#') ? color : '#8B94A3', 0.45);
    let body;
    if (product.category === 'buty') body = shoe(color, stroke);
    else if (product.category === 'laptopy') body = laptop(color, stroke);
    else if (attrs.typ === 'douszne') body = inEar(color, stroke);
    else body = overEar(color, stroke);

    return `
      <svg viewBox="0 0 120 90" role="img" aria-label="Ilustracja: ${product.name}">
        <ellipse class="ill-ground" cx="60" cy="50" rx="46" ry="36"/>
        ${body}
      </svg>`;
  }

  function hydrate(root) {
    (root || document).querySelectorAll('[data-icon]').forEach((node) => {
      const svg = ICONS[node.dataset.icon];
      if (svg && !node.firstElementChild) node.innerHTML = svg;
    });
  }

  window.AppIcons = { ICONS, productIllustration, hydrate };
})();
