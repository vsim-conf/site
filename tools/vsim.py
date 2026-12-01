#!/usr/bin/env python3
"""VSIM site tool - used by the GitHub Actions in .github/workflows/ (and runnable locally).

  python3 tools/vsim.py new-year          archive the current year, start the next one from config/new-year.yml
  python3 tools/vsim.py publish-program   rebuild the program block of index.html from config/program.csv (+ program.yml)
  python3 tools/vsim.py logo 27 '#3498db' img/logo.png      generate a "VSIM:27" logo

Requirements: Python 3.9+, PyYAML, Pillow.
"""
import argparse, csv, datetime as dt, html, io, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / 'config'
THEMES = {  # main color of each ready-made theme (common/colors/*.css)
    'green': '#00a99d', 'blue': '#3498db', 'darkblue': '#34495e',
    'purple': '#9b59b6', 'red': '#e74c3c', 'yellow': '#ffaa33',
}
ARCHIVE_ITEMS = ['index.html', 'posters.html', 'posters', 'css', 'img']   # copied into <year>/ ; shared files stay in common/
WEEKDAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
GENERIC_SESSION = 'Working session of the conference'


def fail(msg):
    sys.exit('ERROR: ' + msg)


def read(p):
    with open(p, encoding='utf-8', newline='') as f:
        return f.read()


def write(p, s):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)


def roman(n):
    out = ''
    for v, r in [(1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'), (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')]:
        while n >= v:
            out += r; n -= v
    return out


def edition_of(year):
    return roman(year - 2007)   # 2008 = I


def esc(s):
    return html.escape(str(s), quote=False)


# ---------------------------------------------------------------- index.html helpers

def set_field(s, name, value, required=True):
    """Replace the content of every element carrying data-vsim-field="name"."""
    pat = re.compile(r'(<(\w+)[^>]*\bdata-vsim-field="%s"[^>]*>)(.*?)(</\2>)' % re.escape(name), re.S)
    s2, n = pat.subn(lambda m: m.group(1) + value + m.group(4), s)
    if required and not n:
        fail('field data-vsim-field="%s" not found in index.html' % name)
    return s2


def get_field(s, name):
    m = re.search(r'<(\w+)[^>]*\bdata-vsim-field="%s"[^>]*>(.*?)</\1>' % re.escape(name), s, re.S)
    return re.sub(r'<[^>]+>', '', m.group(2)).strip() if m else None


def set_block(s, name, content):
    """Replace what is between <!-- vsim:name ... --> and <!-- /vsim:name -->."""
    pat = re.compile(r'(<!-- vsim:%s\b[^>]*-->)(.*?)(<!-- /vsim:%s -->)' % (re.escape(name), re.escape(name)), re.S)
    s2, n = pat.subn(lambda m: m.group(1) + content + m.group(3), s)
    if not n:
        fail('block <!-- vsim:%s --> not found in index.html' % name)
    return s2


def get_block(s, name):
    m = re.search(r'<!-- vsim:%s\b[^>]*-->(.*?)<!-- /vsim:%s -->' % (re.escape(name), re.escape(name)), s, re.S)
    return m.group(1) if m else None


def parse_date(v, what):
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v).strip())
    except ValueError:
        fail('%s must be a date like 2027-09-07, got %r' % (what, v))


def human_date(d, year=True):
    return '%02d %s%s' % (d.day, MONTHS[d.month - 1], ' %d' % d.year if year else '')


# ---------------------------------------------------------------- program html

def event_html(time, title, room, icon, lines):
    body = ''.join('\n\t\t\t\t\t\t\t\t\t\t\t\t%s<br>' % l for l in lines)
    p = '<p>%s\n\t\t\t\t\t\t\t\t\t\t\t</p>' % body if lines else '<p></p>'
    return '''
                                <div class="event">
                                    <div class="event-inner">
                                        <div class="icon">
                                            <i class="fa fa-2x %s"></i>
                                            <span class="time">%s</span>
                                        </div>
                                        <div class="description">
                                            <h3>%s</h3>
                                            %s
                                            <span class="name">%s</span>
                                        </div>
                                    </div>
                                </div>
''' % (icon, esc(time), esc(title), p, esc(room))


def program_html(days):
    """days: [(date, [ {time,title,room,icon,lines} ])] -> content of the vsim:program block."""
    tabs = ''.join('''
                            <div class="item uppercase">
                            	<h4 class="uppercase hidden-xs">%s</h4>
                            	<h5>%s</h5>
                            </div>
''' % (WEEKDAYS[d.weekday()], human_date(d, year=False)) for d, _ in days)
    slides = ''
    for i, (d, events) in enumerate(days, 1):
        slides += '\n                            <!-- DAY %d: %s -->\n                            <div id="program-day-%d" class="item">\n' % (i, d.isoformat(), i)
        slides += ''.join(event_html(e['time'], e['title'], e['room'], e['icon'], e['lines']) for e in events)
        slides += '                            </div>\n'
    return ('\n                        <div id="program-days" class="owl-carousel">\n%s                        </div>\n'
            '\n                        <div id="program-timetable" class="owl-carousel owl-theme">\n%s                        </div>\n                        ') % (tabs, slides)


def parse_program_block(block):
    """Read the current program structure: [[{time,title,room,icon,has_papers}]] per day."""
    days = []
    for day in re.split(r'<div id="program-day-\d+"[^>]*>', block)[1:]:
        events = []
        for ev in re.findall(r'<div class="event">(.*?)<span class="name">(.*?)</span>', day, re.S):
            inner, room = ev
            icon = re.search(r'fa-2x (fa-[\w-]+)', inner)
            time = re.search(r'<span class="time">(.*?)</span>', inner, re.S)
            title = re.search(r'<h3>(.*?)</h3>', inner, re.S)
            p = re.search(r'<p>(.*?)</p>', inner, re.S)
            text = lambda x: html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()) if x else ''
            events.append(dict(icon=icon.group(1) if icon else 'fa-clock-o', time=text(time.group(1) if time else ''),
                               title=text(title.group(1) if title else ''), room=text(room),
                               has_papers=bool(p and text(p.group(1)))))
        days.append(events)
    return days


# ---------------------------------------------------------------- images

def logo(yy, color, out):
    from PIL import Image, ImageDraw, ImageFont
    W, H, S = 150, 50, 4   # draw at 4x, downscale for smooth edges
    img = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    text = 'VSIM:%s' % yy
    font_path = ROOT / 'tools' / 'fonts' / 'DejaVuSans-Bold.ttf'
    size = 40 * S
    while True:
        font = ImageFont.truetype(str(font_path), size)
        box = d.textbbox((0, 0), text, font=font, stroke_width=3 * S)
        if box[2] - box[0] <= (W - 4) * S and box[3] - box[1] <= (H - 6) * S:
            break
        size -= S
    x = (W * S - (box[2] - box[0])) // 2 - box[0]
    y = (H * S - (box[3] - box[1])) // 2 - box[1]
    d.text((x, y), text, font=font, fill=(255, 255, 255, 255), stroke_width=3 * S, stroke_fill=color)
    img.resize((W, H), Image.Resampling.LANCZOS).save(out)


def save_jpg(src, dst, max_w, max_h, crop=None, quality=82):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if crop:   # crop to aspect ratio (w, h), centered
        cw, ch = crop
        r = cw / ch
        w, h = im.size
        if w / h > r:
            nw = int(h * r); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = int(w / r); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    im.save(dst, 'JPEG', quality=quality, optimize=True, progressive=True)


# ---------------------------------------------------------------- posters page

def posters_page(year, theme):
    return '''<!DOCTYPE html>
<html lang="en">
<head>
	<meta charset="utf-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<title>VSIM %(y)s - Poster session</title>
	<link rel="stylesheet" href="/common/vendor/css/bootstrap.css">
	<link rel="stylesheet" href="css/main.css">
	<link rel="stylesheet" href="/common/colors/%(t)s.css">
	<link rel="stylesheet" href="/common/vsim-archive.css">
	<link rel="stylesheet" href="/common/vsim-posters.css">
	<link href="https://fonts.googleapis.com/css?family=Economica:400,700" rel="stylesheet" type="text/css">
	<link rel="shortcut icon" href="img/favicon.ico">
</head>
<body class="posters-page">
	<nav class="navbar navbar-custom top-nav-collapse posters-nav">
		<div class="container">
			<a class="navbar-brand" href="index.html"><img src="img/logo.png" alt="VSIM %(y)s"></a>
			<a class="button-light posters-back" href="index.html">&larr; Back to the main page</a>
		</div>
	</nav>

	<section id="posters">
		<div class="container">
			<h2 class="uppercase text-center">Poster session</h2>
			<h4 class="text-center">Vanguard Scientific Instruments in Management '%(y)s</h4>
			<div class="row">
				<!-- Add one block per poster (PDF files go in the posters/ folder):
				<div class="col-md-6 poster">
					<h3>Poster 1</h3>
					<iframe class="poster-frame" src="posters/01-file-name.pdf" title="Poster 1"></iframe>
					<p><a class="button-dark" href="posters/01-file-name.pdf" target="_blank" rel="noopener" download>Download PDF</a></p>
				</div>
				-->
				<div class="col-md-12"><p class="text-center">The posters will be published here.</p></div>
			</div>
			<p class="text-center"><a class="button-dark" href="index.html">&larr; Back to the main page</a></p>
		</div>
	</section>

	<section id="archive">
		<div class="archive">
			<div class="container">
				<div class="col-lg-10 col-lg-offset-1">
					<div class="item text-left">
						<div data-vsim="archive"></div>
					</div>
				</div>
			</div>
		</div>
	</section>

	<script src="/common/vsim-years.js"></script>
	<script src="/common/vsim-archive.js"></script>
</body>
</html>
''' % {'y': year, 't': theme}


# ---------------------------------------------------------------- commands

def cmd_logo(a):
    logo(a.yy, a.color, a.out)
    print('logo written to', a.out)


def cmd_new_year(a):
    import yaml
    cfg_path = Path(a.config)
    if not cfg_path.exists():
        fail('%s not found' % cfg_path)
    cfg = yaml.safe_load(read(cfg_path)) or {}
    uploads = cfg_path.parent / 'new-year'

    index_p = ROOT / 'index.html'
    s = read(index_p)
    old = int(get_field(s, 'year') or 0)
    new = int(cfg.get('year') or 0)
    if not old:
        fail('could not read the current year from index.html')
    if new != old + 1 and not a.force:
        fail('config year %s is not the year after the current site (%s); use --force to override' % (new, old))
    archive = ROOT / str(old)
    if archive.exists():
        fail('%s already exists - this year seems to be archived already' % archive.name)

    start = parse_date(cfg.get('start_date'), 'start_date')
    end = parse_date(cfg.get('end_date'), 'end_date')
    if end < start:
        fail('end_date is before start_date')
    theme = str(cfg.get('theme_color', '')).strip()
    if theme not in THEMES:
        fail('theme_color must be one of: %s' % ', '.join(THEMES))
    header = cfg.get('header_image') or {}
    header_file = uploads / str(header.get('file', ''))
    if not header.get('file') or not header_file.is_file():
        fail('header_image.file must name an image uploaded to config/new-year/ (got %r)' % header.get('file'))
    gallery = cfg.get('gallery') or []
    if len(gallery) != 9:
        fail('gallery must list exactly 9 photo files uploaded to config/new-year/ (got %d)' % len(gallery))
    for g in gallery:
        if not (uploads / str(g)).is_file():
            fail('gallery photo %s not found in config/new-year/' % g)

    # 1. archive the current year
    archive.mkdir()
    for item in ARCHIVE_ITEMS:
        src = ROOT / item
        if src.is_dir():
            shutil.copytree(src, archive / item, ignore=shutil.ignore_patterns('candidates-*', 'gallery-20*', 'Thumbs.db', '*.psd'))
        elif src.is_file():
            shutil.copy2(src, archive / item)
    print('archived %d into %s/' % (old, archive.name))

    # 2. year list
    yp = ROOT / 'common' / 'vsim-years.js'
    ys = read(yp)
    ys, n = re.subn(r'(\{\s*year:\s*%d\b[^}]*url:\s*)"/",\s*' % old,
                    lambda m: m.group(1) + '%-11s' % ('"/%d/",' % old), ys)
    if not n:
        fail('current year %d with url "/" not found in common/vsim-years.js' % old)
    line = '  { year: %d, edition: %-8s url: "/",         playlist: null },\n' % (new, '"%s",' % edition_of(new))
    ys = re.sub(r'(window\.VSIM_YEARS = \[\n)', lambda m: m.group(1) + line, ys, count=1)
    write(yp, ys)

    # 3. index.html fields
    s = set_field(s, 'edition', edition_of(new))
    s = set_field(s, 'year', str(new))
    s = set_field(s, 'dates', '%s - %s' % (human_date(start, year=False), human_date(end)))
    cd = str(cfg.get('countdown') or '%s 09:00' % start.isoformat())
    m = re.match(r'(\d{4}-\d{2}-\d{2})[ T](\d{1,2}):(\d{2})$', cd.strip())
    if not m:
        fail('countdown must look like "2027-09-08 09:00", got %r' % cd)
    tz = str(cfg.get('timezone') or '+03:00').strip()
    if not re.match(r'^[+-]\d{2}:\d{2}$', tz):
        fail('timezone must look like "+03:00", got %r' % tz)
    until = '%sT%02d:%s:00%s' % (m.group(1), int(m.group(2)), m.group(3), tz)
    s, n = re.subn(r'(<div id="countdown" data-until=")[^"]*(")', lambda mm: mm.group(1) + until + mm.group(2), s)
    if not n:
        fail('countdown element not found in index.html')
    s = set_block(s, 'color', '<link rel="stylesheet" href="/common/colors/%s.css">' % theme)
    for key in ('application', 'visa', 'payment', 'fullpaper'):
        v = (cfg.get('deadlines') or {}).get(key)
        if v:
            s = set_field(s, 'deadline-' + key, esc(v), required=False)
    if cfg.get('fee'):
        s = set_field(s, 'fee', esc(cfg['fee']))

    ci, co = start.isoformat(), end.isoformat()
    s = set_block(s, 'accommodation-links', '''
								<a href="https://www.booking.com/searchresults.html?ss=Ravda&amp;checkin=%s&amp;checkout=%s&amp;group_adults=1&amp;no_rooms=1&amp;group_children=0">Booking.com / Ravda / %s</a><br>
								<a href="https://www.airbnb.com/s/Ravda--Bulgaria/homes?checkin=%s&amp;checkout=%s&amp;adults=1">AirBnB / Ravda / %s</a><br>
								<a href="https://www.trivago.com/en-US/srl?search=200-69163;dr-%s-%s-s;rc-1-1">Trivago / Ravda / %s</a><br>
								''' % (ci, co, MONTHS[start.month - 1], ci, co, MONTHS[start.month - 1],
                                       ci.replace('-', ''), co.replace('-', ''), MONTHS[start.month - 1]))

    # 4. empty program with the previous year's structure
    old_days = parse_program_block(get_block(s, 'program') or '') or [[]]
    ndays = (end - start).days + 1
    pattern = []
    for i in range(ndays):
        if i == 0 or len(old_days) == 1:
            src = old_days[0]
        elif i == ndays - 1:
            src = old_days[-1]
        else:
            src = old_days[min(i, len(old_days) - 2)] if len(old_days) > 2 else old_days[-1]
        pattern.append(src)
    days = []
    for i, evs in enumerate(pattern):
        d = start + dt.timedelta(days=i)
        events = []
        for e in evs:
            title = GENERIC_SESSION if e['has_papers'] or 'session' in e['title'].lower() else e['title']
            events.append(dict(time=e['time'], title=title, room=e['room'], icon=e['icon'], lines=[]))
        days.append((d, events))
    s = set_block(s, 'program', program_html(days))

    # 5. gallery
    img = ROOT / 'img'
    for old_g in list(img.glob('gallery-img*.*')) + list(img.glob('thumb*.*')):
        old_g.unlink()
    items = ''
    for i, g in enumerate(gallery, 1):
        save_jpg(uploads / str(g), img / ('gallery-img%d.jpg' % i), 1200, 1200)
        save_jpg(uploads / str(g), img / ('thumb%d.jpg' % i), 480, 320, crop=(3, 2))
        items += '\n\t\t\t\t\t\t\t\t<a class="image-link col-md-4 col-lg-4" href="img/gallery-img%d.jpg"><img class="img-responsive" src="img/thumb%d.jpg" alt=""></a>' % (i, i)
    s = set_block(s, 'gallery', items + '\n\t\t\t\t\t\t\t\t')
    write(index_p, s)

    # 6. header image + credit
    for old_h in img.glob('top-bg*.*'):
        old_h.unlink()
    save_jpg(header_file, img / 'top-bg.jpg', 2400, 2400, quality=80)
    css_p = ROOT / 'css' / 'main.css'
    css = read(css_p)
    css, n = re.subn(r'(#top\s*\{[^}]*?background:\s*url\()[^)]*(\))', r'\1../img/top-bg.jpg\2', css, count=1)
    if not n:
        fail('#top background rule not found in css/main.css')
    write(css_p, css)
    credit = header.get('credit')
    s = read(index_p)
    if credit:
        s = set_field(s, 'header-credit', 'Header image: ' + esc(credit), required=False)
    else:
        s = set_field(s, 'header-credit', '', required=False)
    write(index_p, s)

    # 7. logo (uploaded logo.png overrides the generated one)
    if (uploads / 'logo.png').is_file():
        shutil.copy2(uploads / 'logo.png', img / 'logo.png')
    else:
        logo(str(new)[2:], THEMES[theme], img / 'logo.png')

    # 8. posters
    for f in (ROOT / 'posters').glob('*'):
        if f.name != 'readme.md':
            f.unlink()
    write(ROOT / 'posters.html', posters_page(new, theme))

    # 9. clean the uploads so they are not reused next year
    for f in [header_file] + [uploads / str(g) for g in gallery] + [uploads / 'logo.png']:
        if f.exists():
            f.unlink()
    print('started %d (%s edition, theme %s, %d program days)' % (new, edition_of(new), theme, ndays))


def cmd_publish_program(a):
    import yaml
    csv_p, yml_p = Path(a.csv), Path(a.yml)
    if not csv_p.exists():
        fail('%s not found' % csv_p)
    opts = yaml.safe_load(read(yml_p)) if yml_p.exists() else {}
    opts = opts or {}
    icons = opts.get('icons') or {}
    default_icon = opts.get('default_icon', 'fa-clock-o')
    paper_icon = opts.get('session_icon', 'fa-users')
    default_room = opts.get('default_room', '')

    raw = read(csv_p).lstrip('﻿')
    dialect = csv.Sniffer().sniff(raw.split('\n')[0], delimiters=',;\t')
    rows = list(csv.DictReader(io.StringIO(raw), dialect=dialect))
    need = ['Date', 'Time', 'Session', 'Topic', 'Room', 'Paper title', 'Authors', 'Poster']
    norm = lambda k: (k or '').strip().lower()
    cols = {norm(k): k for k in (rows[0].keys() if rows else [])}
    missing = [c for c in need if norm(c) not in cols]
    if missing:
        fail('program.csv is missing columns: %s (expected: %s)' % (', '.join(missing), ', '.join(need)))
    get = lambda r, c: (r.get(cols[norm(c)]) or '').strip()

    days, order = {}, []
    last_key = None
    for n, r in enumerate(rows, 2):
        if not any((v or '').strip() for v in r.values()):
            continue
        dtxt = get(r, 'Date')
        d = parse_date(dtxt, 'Date on CSV line %d' % n) if re.match(r'\d{4}-\d{2}-\d{2}$', dtxt) else None
        if d is None:
            try:
                d = dt.datetime.strptime(dtxt, '%d.%m.%Y').date()
            except ValueError:
                fail('CSV line %d: Date must be YYYY-MM-DD or DD.MM.YYYY, got %r' % (n, dtxt))
        if d not in days:
            days[d] = []; order.append(d)
        key = (d, get(r, 'Time'), get(r, 'Session'))
        if key != last_key or not days[d]:
            title = get(r, 'Session')
            icon = next((ic for kw, ic in icons.items() if kw.lower() in title.lower()), None)
            days[d].append(dict(time=get(r, 'Time'), title=title, room=get(r, 'Room') or default_room,
                                icon=icon, topic=get(r, 'Topic'), papers=[]))
            last_key = key
        ev = days[d][-1]
        if get(r, 'Topic') and not ev['topic']:
            ev['topic'] = get(r, 'Topic')
        if get(r, 'Paper title'):
            line = esc(get(r, 'Paper title'))
            if get(r, 'Authors'):
                line += ' - ' + esc(get(r, 'Authors'))
            if get(r, 'Poster'):
                line += ' (%s)' % esc(get(r, 'Poster').lower())
            ev['papers'].append(line + ' ')
    out = []
    for d in order:
        events = []
        for e in days[d]:
            lines = (['<u>%s</u>' % esc(e['topic'] if ':' in e['topic'] else 'Discussion topic: ' + e['topic'])] if e['topic'] else []) + e['papers']
            icon = e['icon'] or (paper_icon if e['papers'] else default_icon)
            events.append(dict(time=e['time'], title=e['title'], room=e['room'], icon=icon, lines=lines))
        out.append((d, events))
    index_p = ROOT / 'index.html'
    write(index_p, set_block(read(index_p), 'program', program_html(out)))
    print('program published: %d days, %d sessions, %d papers' % (
        len(out), sum(len(e) for _, e in out), sum(len(x['papers']) for d in order for x in days[d])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('new-year'); p.add_argument('--config', default=str(CONFIG / 'new-year.yml')); p.add_argument('--force', action='store_true')
    p = sub.add_parser('publish-program'); p.add_argument('--csv', default=str(CONFIG / 'program.csv')); p.add_argument('--yml', default=str(CONFIG / 'program.yml'))
    p = sub.add_parser('logo'); p.add_argument('yy'); p.add_argument('color'); p.add_argument('out')
    a = ap.parse_args()
    {'new-year': cmd_new_year, 'publish-program': cmd_publish_program, 'logo': cmd_logo}[a.cmd](a)


if __name__ == '__main__':
    main()
