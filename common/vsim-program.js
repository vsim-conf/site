/*
 * VSIM program downloads, built from the program on the page when clicked:
 *   <a data-vsim-download="txt">  readable text
 *   <a data-vsim-download="csv">  one row per paper: Date, Weekday, Session, Paper title, Authors
 * Papers are the lines of each session's <p> (separated by <br>), written as "Title - Authors".
 */
(function () {
	'use strict';

	var MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];

	function text(el) { return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; }

	function field(name) { return text(document.querySelector('[data-vsim-field="' + name + '"]')); }

	function isoDate(label, year) {
		var m = label.toLowerCase().match(/(\d{1,2})[\s.]+([a-z]+)/);
		if (!m) { return label; }
		var mi = MONTHS.indexOf(m[2]);
		if (mi < 0) { return label; }
		return year + '-' + ('0' + (mi + 1)).slice(-2) + '-' + ('0' + m[1]).slice(-2);
	}

	function splitPaper(line) {
		var m = line.match(/^(.*\S)\s+[-–—]\s+(.+)$/);
		return m ? { title: m[1].trim(), authors: m[2].trim() } : { title: line, authors: '' };
	}

	function collect() {
		var year = field('year') || (document.title.match(/20\d\d/) || [''])[0];
		var tabs = document.querySelectorAll('#program-days .item');
		var dayEls = document.querySelectorAll('[id^="program-day-"]');
		var days = [];
		for (var d = 0; d < dayEls.length; d++) {
			var tab = tabs[d];
			var weekday = tab ? text(tab.querySelector('h4')) : '';
			var dateLabel = tab ? text(tab.querySelector('h5')) : '';
			var day = { weekday: weekday, dateLabel: dateLabel, date: isoDate(dateLabel, year), sessions: [] };
			var events = dayEls[d].querySelectorAll('.event');
			for (var e = 0; e < events.length; e++) {
				var ev = events[e];
				var s = { time: text(ev.querySelector('.time')), title: text(ev.querySelector('h3')), topic: '', room: text(ev.querySelector('.name')), papers: [] };
				var p = ev.querySelector('.description p');
				if (p) {
					var u = p.querySelector('u');
					if (u) { s.topic = text(u); }
					var parts = p.innerHTML.split(/<br\s*\/?>/i);
					for (var k = 0; k < parts.length; k++) {
						var div = document.createElement('div');
						div.innerHTML = parts[k];
						if (div.querySelector('u')) { continue; }
						var line = text(div);
						if (line) { s.papers.push(splitPaper(line)); }
					}
				}
				day.sessions.push(s);
			}
			days.push(day);
		}
		return { year: year, days: days };
	}

	function toTxt(data) {
		var title = text(document.querySelector('#top h1'));
		var out = [title.toUpperCase()];
		var ed = field('edition');
		if (ed) { out.push(ed + ' International & Interdisciplinary Scientific Conference'); }
		var dates = field('dates');
		if (dates) { out.push(dates); }
		out.push('Program as published on ' + location.href.split('#')[0] + ' (downloaded ' + new Date().toISOString().slice(0, 10) + ')', '');
		data.days.forEach(function (day) {
			var head = (day.weekday + ', ' + day.dateLabel + ' ' + data.year).toUpperCase();
			out.push('', head, new Array(head.length + 1).join('='));
			day.sessions.forEach(function (s) {
				out.push('');
				out.push((s.time ? s.time + '  ' : '') + s.title + (s.room ? '  [' + s.room + ']' : ''));
				if (s.topic) { out.push('    ' + s.topic); }
				s.papers.forEach(function (p) {
					out.push('    - ' + p.title + (p.authors ? ' — ' + p.authors : ''));
				});
			});
		});
		return out.join('\r\n') + '\r\n';
	}

	function cap(w) { return w ? w.charAt(0).toUpperCase() + w.slice(1).toLowerCase() : w; }

	function csvCell(v) { v = String(v == null ? '' : v); return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }

	function toCsv(data) {
		var rows = [['Date', 'Weekday', 'Session', 'Paper title', 'Authors']];
		data.days.forEach(function (day) {
			day.sessions.forEach(function (s) {
				var session = s.title + (s.topic ? ' – ' + s.topic.replace(/^Discussion topic:\s*/i, '') : '');
				s.papers.forEach(function (p) {
					rows.push([day.date, cap(day.weekday), session, p.title, p.authors]);
				});
			});
		});
		return '﻿' + rows.map(function (r) { return r.map(csvCell).join(','); }).join('\r\n') + '\r\n';
	}

	function save(content, filename, type) {
		var blob = new Blob([content], { type: type });
		var a = document.createElement('a');
		a.href = URL.createObjectURL(blob);
		a.download = filename;
		document.body.appendChild(a);
		a.click();
		setTimeout(function () { document.body.removeChild(a); URL.revokeObjectURL(a.href); }, 0);
	}

	document.addEventListener('click', function (e) {
		var btn = e.target.closest ? e.target.closest('[data-vsim-download]') : null;
		if (!btn) { return; }
		e.preventDefault();
		var data = collect();
		var kind = btn.getAttribute('data-vsim-download');
		var name = 'vsim-' + data.year + '-program.' + kind;
		if (kind === 'csv') { save(toCsv(data), name, 'text/csv;charset=utf-8'); }
		else { save(toTxt(data), name, 'text/plain;charset=utf-8'); }
	});

	window.VSIM_PROGRAM = { collect: collect, toTxt: toTxt, toCsv: toCsv };
})();
