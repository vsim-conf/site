/*
 * VSIM shared page components. Fills these placeholders on any page:
 *   <div data-vsim="archive"></div>   strip of all conference years (current one highlighted)
 *   <div data-vsim="playlist"></div>  YouTube playlist button, only if the year has a playlist
 *   <div data-vsim="map"></div>       Google map of the venue (same place every year)
 * Optional data-label="..." on a placeholder overrides its text (e.g. for Bulgarian pages).
 * Data comes from /common/vsim-years.js.
 */
(function () {
  'use strict';

  var VENUE = { lat: 42.643418, lng: 27.679839 };

  function pageYear(years) {
    var m = window.location.pathname.match(/\/(20\d\d)\//);
    if (m) { return parseInt(m[1], 10); }
    for (var i = 0; i < years.length; i++) {
      if (years[i].url === '/') { return years[i].year; }
    }
    return null;
  }

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs) { if (attrs.hasOwnProperty(k)) { e.setAttribute(k, attrs[k]); } }
    if (text) { e.appendChild(document.createTextNode(text)); }
    return e;
  }

  function each(selector, fn) {
    var nodes = document.querySelectorAll(selector);
    for (var i = 0; i < nodes.length; i++) { fn(nodes[i]); }
  }

  function render() {
    var years = window.VSIM_YEARS || [];
    var current = pageYear(years);
    var entry = null;
    for (var i = 0; i < years.length; i++) { if (years[i].year === current) { entry = years[i]; } }

    each('[data-vsim="archive"]', function (box) {
      box.innerHTML = '';
      var h = el('h4', { 'class': 'uppercase vsim-archive' }, (box.getAttribute('data-label') || 'Archive:') + ' ');
      years.forEach(function (y) {
        var item;
        if (y.year === current) {
          item = el('span', { 'class': 'vsim-archive-current', title: y.edition + ' VSIM conference' }, String(y.year));
        } else {
          item = el('a', { href: y.url, title: y.edition + ' VSIM conference' }, String(y.year));
        }
        h.appendChild(item);
        h.appendChild(document.createTextNode(' '));
      });
      box.appendChild(h);
    });

    each('[data-vsim="playlist"]', function (box) {
      box.innerHTML = '';
      if (!entry || !entry.playlist) { box.style.display = 'none'; return; }
      var a = el('a', { 'class': 'vsim-playlist-btn', href: entry.playlist, target: '_blank', rel: 'noopener' },
        box.getAttribute('data-label') || '▶ Recordings on YouTube');
      box.appendChild(a);
    });

    each('[data-vsim="map"]', function (box) {
      box.innerHTML = '';
      box.appendChild(el('iframe', {
        'class': 'vsim-map',
        src: 'https://maps.google.com/maps?q=' + VENUE.lat + ',' + VENUE.lng + '&z=16&output=embed',
        title: 'Conference venue map',
        loading: 'lazy',
        allowfullscreen: '',
        referrerpolicy: 'no-referrer-when-downgrade'
      }));
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', render);
  } else {
    render();
  }
})();
