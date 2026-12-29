"""Draws the README's pictures. Standard library only.

  python3 scripts/build.py           draws everything, with fresh activity
  python3 scripts/build.py --keep    draws everything from assets/activity.json

GitHub shows SVGs as plain images: no scripts, no web fonts, no outside files.
Each drawing is therefore complete in itself, and finished when motion is off.
"""
import datetime, html, json, pathlib, re, sys, textwrap, urllib.request

USER = 'tmuzanenhamo'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets'
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

THEMES = {
    'dark': dict(board='#0A2144', edge='#1F4C8A', copper='#1B3E70', lit='#5CC4FF',
                 pulse='#FFFFFF', chip='#071326', chipedge='#2B4F80', pin='#B4C2D6',
                 ink='#EEF4FC', soft='#A3BCDD', led='#7DE3FF', hole='#0D1117', finger='#E3B457'),
    'light': dict(board='#EAF1F8', edge='#8FB0D3', copper='#C2D5E8', lit='#1F4E8C',
                  pulse='#E4572E', chip='#FFFFFF', chipedge='#1F4E8C', pin='#7F9DBF',
                  ink='#12305A', soft='#43648C', led='#E4572E', hole='#FFFFFF', finger='#1F4E8C'),
}

# The name is drawn as copper track, so each letter is a set of lines.
GLYPHS = {
    'T': [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    'A': [[(0, 6), (0, 1.5), (1.5, 0), (2.5, 0), (4, 1.5), (4, 6)], [(0, 3.7), (4, 3.7)]],
    'W': [[(0, 0), (0, 6), (2, 4), (4, 6), (4, 0)]],
    'N': [[(0, 6), (0, 0)], [(0, 1), (4, 5)], [(4, 0), (4, 6)]],
    'D': [[(0, 0), (2.5, 0), (4, 1.5), (4, 4.5), (2.5, 6), (0, 6), (0, 0)]],
    'M': [[(0, 6), (0, 0), (2, 2), (4, 0), (4, 6)]],
    'U': [[(0, 0), (0, 4.5), (1.5, 6), (2.5, 6), (4, 4.5), (4, 0)]],
    'Z': [[(0, 0), (4, 0), (4, 1), (0, 5), (0, 6), (4, 6)]],
    'E': [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    'H': [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    'O': [[(1.5, 0), (2.5, 0), (4, 1.5), (4, 4.5), (2.5, 6), (1.5, 6), (0, 4.5), (0, 1.5), (1.5, 0)]],
}


def d(points):
    return 'M' + 'L'.join(f'{x:g} {y:g}' for x, y in points)


def text(x, y, words, size=16, fill='ink', anchor='start', weight=400, extra=''):
    return (f'<text x="{x}" y="{y}" font-size="{size}" class="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{words}</text>')


def track(points, at, lasts=.7, width=4, pulse=None):
    """Bare copper, the current that fills it, and a pulse that keeps running."""
    path = d(points)
    out = (f'<path d="{path}" class="cu" stroke-width="{width}"/>'
           f'<path d="{path}" class="on" pathLength="1" stroke-width="{width}" '
           f'style="animation-delay:{at}s;animation-duration:{lasts}s"/>')
    if pulse:
        out += (f'<path d="{path}" class="pulse" pathLength="1" stroke-width="{width + 1}" '
                f'style="animation-delay:{at + 2.5 + pulse[0]:g}s;animation-duration:{pulse[1]}s"/>')
    return out


def page(w, h, c, label, body, css=''):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" font-family="{MONO}">
<style>
.ink{{fill:{c['ink']}}}.soft{{fill:{c['soft']}}}.gold{{fill:{c['lit']}}}
.cu,.on,.pulse{{fill:none;stroke-linecap:round;stroke-linejoin:round}}
.cu{{stroke:{c['copper']}}}
.on{{stroke:{c['lit']};stroke-dasharray:1 1;animation:draw .7s linear both}}
.pulse{{stroke:{c['pulse']};stroke-dasharray:.03 1.2;opacity:0;animation:run 4s linear infinite}}
.up{{animation:up .5s ease-out both}}
.blink{{animation:blink 2.4s steps(1) infinite}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes run{{0%{{stroke-dashoffset:.03;opacity:1}}60%{{stroke-dashoffset:-1;opacity:1}}61%,100%{{stroke-dashoffset:-1;opacity:0}}}}
@keyframes up{{from{{opacity:.12}}to{{opacity:1}}}}
@keyframes blink{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x="1.5" y="1.5" width="{w - 3}" height="{h - 3}" rx="20" fill="{c['board']}" stroke="{c['edge']}" stroke-width="3"/>
{body}
</svg>
'''


def board(c):
    out = []
    for x, y in ((28, 28), (872, 28), (28, 592), (872, 592)):
        out.append(f'<circle cx="{x}" cy="{y}" r="10" fill="{c["hole"]}" stroke="{c["finger"]}" stroke-width="4"/>')

    # The horn antenna from the 2020 project: signal in, top right.
    out.append(text(842, 66, 'ANT1  horn, 8.25 GHz', 15, 'soft', 'end'))
    for i in range(3):
        r = 26 + i * 22
        out.append(f'<path class="wave" style="animation-delay:{(2 - i) * .3}s" fill="none" stroke="{c["lit"]}" '
                   f'stroke-width="3" stroke-linecap="round" d="M{650 - i * 22} {122 - r * .8:g}q-{r * .45:g} {r * .8:g} 0 {r * 1.6:g}"/>')
    out.append(f'<path d="M672 86L760 110H806V134H760L672 158Z" fill="{c["chip"]}" stroke="{c["lit"]}" stroke-width="3" stroke-linejoin="round"/>')
    out.append(track([(806, 122), (846, 122), (862, 138), (862, 316), (850, 328), (60, 328)], .5, 1.5, pulse=(0, 5)))

    # The name.
    s, step, n = 12, 70, 0
    for word, top in (('TAWANDA', 92), ('MUZANENHAMO', 192)):
        for i, letter in enumerate(word):
            for line in GLYPHS[letter]:
                pts = [(60 + i * step + x * s, top + y * s) for x, y in line]
                out.append(track(pts, round(.9 + n * .11, 2), .45, 9))
            n += 1
    out.append(text(60, 302, 'Electrical engineer turned software and cloud engineer', 20, 'ink'))

    # Chips. Each feeds one output.
    chips = [(48, 118, 'TypeScript', 'React, Node.js'), (182, 118, 'PostgreSQL', 'Redis'),
             (316, 268, 'AWS', ''), (600, 118, 'Python', 'Django, AI'), (734, 118, 'PHP', 'Laravel')]
    top, high = 358, 88
    for i, (x, w, name, sub) in enumerate(chips):
        mid = x + w / 2
        at = round(2 + abs(2 - i) * .15, 2)
        out.append(track([(mid, 328), (mid, top)], at, .2))
        for k in range(int(w // 20)):
            px = x + (w - (w // 20 - 1) * 20) / 2 + k * 20
            out.append(f'<path d="M{px:g} {top - 7}v6M{px:g} {top + high + 1}v6" stroke="{c["pin"]}" stroke-width="6"/>')
        out.append(f'<g class="up" style="animation-delay:{at + .2:g}s"><rect x="{x}" y="{top}" width="{w}" height="{high}" rx="5" '
                   f'fill="{c["chip"]}" stroke="{c["chipedge"]}" stroke-width="2"/>'
                   f'<circle cx="{x + 13}" cy="{top + 13}" r="4" fill="{c["led"]}" class="blink" style="animation-delay:{i * .37:g}s"/>')
        if name == 'AWS':
            out.append(text(mid, 392, 'AWS', 26, 'gold', 'middle', 700))
            out.append(text(mid, 415, 'Lambda  ECS  RDS  SQS', 16, 'ink', 'middle'))
            out.append(text(mid, 435, 'Terraform  CDK  Docker', 16, 'ink', 'middle'))
        else:
            out.append(text(mid, 402, name, 17, 'ink', 'middle', 700))
            out.append(text(mid, 425, sub, 13, 'soft', 'middle'))
        out.append('</g>')

    # Outputs, on gold fingers at the board's edge.
    outs = [(60, 'TENDAO', 'runs whole schools'), (460, 'SNAPSALE', 'sells on WhatsApp')]
    routes = [[(107, 453), (107, 468), (147, 508)], [(241, 453), (241, 508)], [(450, 453), (450, 468), (410, 508)],
              [(659, 453), (659, 508)], [(793, 453), (793, 468), (753, 508)]]
    for i, r in enumerate(routes):
        out.append(track(r, 2.7, .4, pulse=(i * .6, 3.6)))
    for i, (x, name, sub) in enumerate(outs):
        out.append(f'<g class="up" style="animation-delay:{3.1 + i * .2:g}s">'
                   f'<rect x="{x}" y="508" width="380" height="62" rx="6" fill="{c["chip"]}" stroke="{c["lit"]}" stroke-width="2.5"/>'
                   + text(x + 190, 535, name, 20, 'gold', 'middle', 700)
                   + text(x + 190, 558, sub, 15, 'ink', 'middle') + '</g>')
        for k in range(16):
            out.append(f'<rect x="{x + 18 + k * 22}" y="584" width="14" height="33" fill="{c["finger"]}"/>')
    css = '.wave{animation:wave 1.8s ease-in-out infinite}@keyframes wave{0%,100%{opacity:.25}40%{opacity:1}}'
    label = ('A circuit board. A horn antenna feeds copper tracks that spell Tawanda Muzanenhamo, then chips for '
             'TypeScript, PostgreSQL, AWS, Python and PHP, then two outputs: Tendao and SnapSale.')
    return page(900, 620, c, label, '\n'.join(out), css)


def scope(c, act):
    weeks, total = act['weeks'], act['total']
    x0, y0, w, h = 40, 64, 820, 200
    out = [text(40, 42, 'CH1  GitHub activity', 18, 'ink', weight=700),
           text(860, 42, f'{total:,} contributions in 12 months', 18, 'gold', 'end', 700),
           f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="6" fill="{c["chip"]}" stroke="{c["chipedge"]}" stroke-width="2"/>']
    for i in range(1, 10):
        out.append(f'<path d="M{x0 + i * w / 10:g} {y0}v{h}" stroke="{c["chipedge"]}" stroke-width="1" opacity=".5"/>')
    for i in range(1, 4):
        out.append(f'<path d="M{x0} {y0 + i * h / 4:g}h{w}" stroke="{c["chipedge"]}" stroke-width="1" opacity=".5"/>')
    top, pts = max(weeks) or 1, []
    for i, v in enumerate(weeks):
        pts.append((round(x0 + 10 + i * (w - 20) / (len(weeks) - 1), 1), round(y0 + h - 16 - v / top * (h - 40), 1)))
    curve = f'M{pts[0][0]} {pts[0][1]}'
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        m = round((ax + bx) / 2, 1)
        curve += f'C{m} {ay} {m} {by} {bx} {by}'
    out.append(f'<path d="{curve}" fill="none" stroke="{c["led"]}" stroke-width="9" opacity=".18" class="sweep" pathLength="1"/>')
    out.append(f'<path d="{curve}" fill="none" stroke="{c["led"]}" stroke-width="3" stroke-linejoin="round" class="sweep" pathLength="1"/>')
    out.append(f'<circle r="6" fill="{c["pulse"]}" class="dot" style="offset-path:path(\'{curve}\')"/>')
    out.append(text(40, 292, 'one point per week', 15, 'soft'))
    out.append(text(860, 292, f'busiest week: {top}', 15, 'soft', 'end'))
    css = ('.sweep{stroke-dasharray:1 1;animation:draw 5s linear both}'
           '.dot{offset-distance:100%;animation:dot 5s linear both}@keyframes dot{from{offset-distance:0%}to{offset-distance:100%}}')
    return page(900, 312, c, f'An oscilloscope trace of weekly GitHub activity: {total:,} contributions in the last 12 months.', '\n'.join(out), css)


def agent(c):
    """An agent that looks things up before it answers."""
    out = [text(40, 46, 'How my AI agents answer', 22, 'ink', weight=700),
           text(860, 46, 'agentic RAG', 16, 'soft', 'end'),
           f'<rect x="226" y="290" width="218" height="178" rx="12" fill="none" stroke="{c["edge"]}" stroke-width="2" stroke-dasharray="8 7"/>']

    def box(x, y, w, name, sub, at, big=False):
        return (f'<g class="up" style="animation-delay:{at}s"><rect x="{x}" y="{y}" width="{w}" height="70" rx="7" fill="{c["chip"]}" '
                f'stroke="{c["lit"] if big else c["chipedge"]}" stroke-width="{3 if big else 2}"/>'
                + text(x + w / 2, y + 31, name, 22 if big else 18, 'gold', 'middle', 700) + text(x + w / 2, y + 54, sub, 14, 'ink', 'middle') + '</g>')

    # In the order an answer is made, so the pulses read as one trip.
    lines = [([(180, 119), (300, 119)], .4, 0), ([(180, 223), (318, 223), (330, 211), (330, 154)], .6, .2),
             ([(700, 223), (542, 223), (530, 211), (530, 154)], .6, .2), ([(400, 154), (400, 188)], 1.1, .5),
             ([(400, 258), (400, 274), (115, 274), (115, 300)], 1.4, .8), ([(190, 335), (240, 335)], 2, 1.3),
             ([(115, 370), (115, 419), (240, 419)], 2, 1.3), ([(430, 335), (480, 335)], 2.4, 1.8),
             ([(430, 405), (565, 405), (565, 370)], 2.4, 1.8), ([(565, 300), (565, 274), (460, 274), (460, 258)], 2.9, 2.3),
             ([(460, 188), (460, 154)], 3.3, 2.7), ([(560, 119), (700, 119)], 3.6, 3.1), ([(700, 440), (444, 440)], 1.6, .4)]
    for pts, at, wait in lines:
        out.append(track(pts, at, .4, 3.5, pulse=(round(4 - at + wait, 2), 5)))
    out += [box(40, 84, 140, 'Question', 'in plain words', .1), box(300, 84, 260, 'AGENT', 'plans, looks up, replies', .7, True),
            box(700, 84, 160, 'Answer', 'with its sources', 3.9), box(40, 188, 140, 'Memory', 'what was said', .3),
            box(350, 188, 160, 'Search tool', 'used when needed', 1.3), box(700, 188, 160, 'Budget', 'a cap on each call', .3),
            box(40, 300, 150, 'Access', 'who may see what', 1.8), box(240, 300, 190, 'By meaning', 'embeddings', 2.3),
            box(240, 384, 190, 'By words', 'full-text search', 2.3), box(480, 300, 170, 'Merge', 'one ranking', 2.7),
            box(700, 384, 160, 'Documents', 'read and split up', 1.2)]
    label = ('How my AI agents answer. An agent takes a question, with memory and a spending cap, and calls a search tool. '
             'Access is checked first, then documents are searched by meaning and by words, merged into one ranking and returned. '
             'The agent answers with its sources.')
    return page(900, 490, c, label, '\n'.join(out))


def asked(c, last):
    """The question panel. Its words may be a stranger's, so they are escaped."""
    def lines(words, most):
        got = textwrap.wrap(' '.join(words.split()), 76) or ['']
        return got if len(got) <= most else got[:most - 1] + [got[most - 1][:73].rstrip() + '...']

    out, y, n = [text(40, 44, 'ASK MY AGENT', 20, 'gold', weight=700), text(860, 44, 'press to ask your own', 16, 'soft', 'end')], 86, 0
    for mark, words, most, fill in (('>', last['question'], 2, 'ink'), ('', last['answer'], 5, 'soft')):
        for i, line in enumerate(lines(words, most)):
            out.append(f'<g class="up" style="animation-delay:{.3 + n * .35:g}s">'
                       + (text(40, y, '&gt;', 17, 'gold', weight=700) if mark and not i else '')
                       + text(66, y, html.escape(line), 17, fill) + '</g>')
            y, n = y + 27, n + 1
        y += 10
    out.append(f'<rect x="66" y="{y - 22}" width="11" height="20" fill="{c["led"]}" class="blink"/>')
    label = html.escape(f"Ask my agent. Latest question: {last['question']} Answer: {last['answer']}", quote=True)
    return page(900, y + 22, c, label, '\n'.join(out))


def fetch():
    """The public contributions calendar, which needs no token."""
    req = urllib.request.Request(f'https://github.com/users/{USER}/contributions', headers={'User-Agent': 'profile-readme'})
    page_ = urllib.request.urlopen(req, timeout=30).read().decode()
    dates = dict(re.findall(r'data-date="([\d-]+)" id="([\w-]+)"', page_))
    counts = {i: (0 if n == 'No' else int(n.replace(',', ''))) for i, n in
              re.findall(r'<tool-tip[^>]*for="([\w-]+)"[^>]*>(No|[\d,]+) contribution', page_)}
    days = sorted((day, counts[i]) for day, i in dates.items() if i in counts)
    if len(days) < 350:
        raise SystemExit(f'Read only {len(days)} days: GitHub has changed the page. Nothing was drawn.')
    weeks = {}
    for day, n in days:
        when = datetime.date.fromisoformat(day)
        start = when - datetime.timedelta(days=(when.weekday() + 1) % 7)
        weeks[start] = weeks.get(start, 0) + n
    return {'total': sum(n for _, n in days), 'weeks': [weeks[k] for k in sorted(weeks)]}


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    kept = OUT / 'activity.json'
    if '--keep' not in sys.argv:
        kept.write_text(json.dumps(fetch()) + '\n')
    act = json.loads(kept.read_text())
    last = json.loads((OUT / 'asked.json').read_text())
    for name, colours in THEMES.items():
        (OUT / f'board-{name}.svg').write_text(board(colours))
        (OUT / f'scope-{name}.svg').write_text(scope(colours, act))
        (OUT / f'agent-{name}.svg').write_text(agent(colours))
        (OUT / f'asked-{name}.svg').write_text(asked(colours, last))
    print(act['total'], 'contributions;', len(act['weeks']), 'weeks')
