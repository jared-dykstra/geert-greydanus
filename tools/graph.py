"""Build graph.html, the connections graph: one self-contained file that makes no network requests.

    python3 tools/graph.py             build it, and say what in the timeline needs checking against it
    python3 tools/graph.py --reviewed  the same, and record that the timeline as it now stands was checked
    python3 tools/graph.py --check     write nothing; fail if graph.html is out of date or a check is due
    python3 tools/graph.py --publish   write graph.html only if no check is due, for the Pages deploy

tools/page.py runs the first on every build, and the pull-request check runs --check, so the graph cannot
fall behind the timeline unnoticed. The data is in graph_data.py; the page and its libraries are in graph/.

The build stops if:
- a row, heading, person page or source link that the graph cites is not in index.html;
- a passage cited for a tie does not link the tie's source, or does not name the people in it;
- someone in the "People in Geert's story" table, or with a page, is neither drawn nor in NOT_DRAWN;
- an id in WAITING has arrived.

A check is due if anything in the timeline (any row, or the text or links under any heading) has been added,
removed or changed since someone last compared it with graph_data.py, or if an entry there, or a passage it
cites, is not as it was when that entry was last reviewed. graph/reviewed.json holds fingerprints of both.
"""
import hashlib, html, json, os, re, sys
import people
import graph_data as D

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REVIEWED = os.path.join(HERE, 'graph', 'reviewed.json')


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


def month(s):
    y, m = s.split('-')
    return int(y) * 12 + int(m) - 1


def spans(s):
    """'1943-04/1944-04 1945-05/' -> [[first, last], [first, None]], counting months from year 0."""
    out = []
    for part in s.split():
        a, slash, b = part.partition('/')
        first, last = month(a) if a else None, month(b) if b else None if slash else month(a)
        if first is None and last is None or None not in (first, last) and last < first:
            raise ValueError(part)
        out.append([first, last])
    return out


def given(name):
    """The names a person goes by before the surname: 'Cornelis (Cor) van der Hooft' -> {cornelis, cor, ...}."""
    return {w.strip('.').lower() for w in re.split(r'[\s()]+', name)[:-1] if w}


def surname(name):
    return re.sub(r'\s*\(.*?\)', '', name).split()[-1].lower()


def substance(s):
    """What a passage says and where its links go, without what tools/page.py adds to it."""
    s = re.sub(r'<svg.*?</svg>|<p class="person-page-link">.*?</p>|<figure class="connections".*?</figure>|'
               r'<a class="anchor".*?</a>|<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<a class="person-page" href="[^"]*">(.*?)</a>', r'\1', s, flags=re.S)
    return text(s) + ''.join('\n' + a for a in re.findall(r'(?:href|src|data-original)="([^"]+)"', s))


class Index:
    """index.html, read for the rows, headings and links the graph cites."""

    def __init__(self, doc):
        self.doc = doc.split('<!-- CONTENT START -->', 1)[1].split('<!-- CONTENT END -->', 1)[0]
        self.rows = {m.group(1): m.group(0) for m in re.finditer(r'<tr id="([^"]+)"[^>]*>.*?</tr>', self.doc, re.S)}
        self.heads = {m.group(2): m for m in re.finditer(r'<h([1-6]) id="([^"]+)"[^>]*>(.*?)</h\1>', self.doc, re.S)}
        table = re.search(r'<h2 id="people-in-geerts-story">.*?</table>', self.doc, re.S).group(0)
        self.people = [text(c) for c in re.findall(r'<td data-label="Person">(.*?)</td>', table, re.S)]

    def label(self, hid):
        """What a link to this id is called: the row's date or name, or the heading. None if it is gone."""
        if hid in self.rows:
            cell = re.search(r'<td([^>]*)>(.*?)</td>', self.rows[hid], re.S)
            kind = 'People: ' if '"Person"' in cell.group(1) else 'Conflicts: ' if hid.startswith('conflict') else ''
            return kind + text(cell.group(2))
        return text(self.heads[hid].group(3)) if hid in self.heads else None

    def raw(self, hid):
        """The HTML of a row, or of a section down to the next heading of its level."""
        if hid in self.rows:
            return self.rows[hid]
        m = self.heads[hid]
        end = re.compile(r'<h[1-%s][ >]' % m.group(1)).search(self.doc, m.end())
        return self.doc[m.start():end.start() if end else len(self.doc)]

    def links(self, hid):
        return {html.unescape(a) for a in re.findall(r'<a [^>]*?href="([^"]+)"', self.raw(hid))}

    def pieces(self):
        """The whole timeline in pieces: every table row, and what else is under each heading."""
        out = {}
        def put(key, s):
            n, k = 2, key
            while k in out:
                k, n = '%s (%d)' % (key, n), n + 1
            out[k] = substance(s)
        starts = [(m.start(), m.group(2)) for m in re.finditer(r'<h([1-6]) id="([^"]+)"', self.doc)]
        starts = [(0, 'before the first heading')] * (not starts or starts[0][0] > 0) + starts
        for (a, hid), (b, _) in zip(starts, starts[1:] + [(len(self.doc), '')]):
            part = self.doc[a:b]
            for row in re.findall(r'<tr[ >].*?</tr>', part, re.S):
                rid = re.match(r'<tr id="([^"]+)"', row)
                first = re.search(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)
                put(rid.group(1) if rid else '%s, row "%s"' % (hid, text(first.group(1))[:60] if first else ''), row)
            put(hid, re.sub(r'<tr[ >].*?</tr>', '', part, flags=re.S))
        return out


def collect(ix):
    """The graph's nodes and edges. Returns (data, ids cited by what, entries, errors); entries maps each entry
    in graph_data.py to what it says and the ids it cites."""
    errors, cited, refs, entries = [], {}, {}, {}
    for name in sorted(D.WAITING):
        if ix.label(name) is not None or any(e['slug'] == name for e in people.PEOPLE):
            errors.append('"%s" has arrived: compare what cites it with the timeline, then empty WAITING' % name)

    def waiting(name, there):
        return name in D.WAITING and not there

    def cite(ids, what):
        found = []
        for h in ids:
            name = ix.label(h)
            if waiting(h, name is not None):
                continue
            if name is None:
                errors.append('%s cites "%s", which is not a row or heading in index.html' % (what, h))
                continue
            refs[h] = name
            cited.setdefault(h, []).append(what)
            found.append(h)
        return found

    def when(s, what):
        try:
            return spans(s)
        except ValueError as e:
            errors.append('%s: bad months: %s' % (what, e))
            return []

    nodes, edges, seen = {}, [], set()
    for k, (kind, name, desc, at) in D.NODES.items():
        if at.startswith('#'):
            if waiting(at[1:], ix.label(at[1:]) is not None):
                continue
            entries['node ' + k] = [[kind, name, desc], cite([at[1:]], name)]
            href = 'index.html' + at
        else:
            there = any(e['slug'] == at for e in people.PEOPLE)
            if waiting(at, there):
                continue
            if not there:
                errors.append('%s links to people/%s.html, which is not in people.py' % (name, at))
            href = 'people/%s.html' % at
            entries['node ' + k] = [[kind, name, desc], []]
        nodes[k] = dict(id=k, type=kind, name=name, desc=desc, href=href)

    def known(k, what):
        if k not in D.NODES:
            errors.append('%s: no "%s" in NODES' % (what, k))
        return k in nodes

    used = {}
    for a, b, kind, why, at, months, src, *sure in D.EDGES:
        what = '%s – %s (%s)' % (a, b, kind)
        if (frozenset((a, b)), kind) in seen:
            errors.append(what + ' is there twice')
        seen.add((frozenset((a, b)), kind))
        if not (known(a, what) & known(b, what)):
            continue
        at = cite(at, what)
        if not at:  # all it cites is still waiting
            continue
        keys = src.split()
        entries['tie ' + what] = [[why, months, src, sure], at]
        words = ' '.join(text(ix.raw(h)) for h in at).lower()
        for k in (a, b):
            if k != 'geert' and not any(w in words for n in D.NODES[k][1].split(' and ')
                                        for w in {surname(n).strip('”)')} | {g.strip('“”') for g in given(n)} if len(w) > 3):
                errors.append('%s: the passages it cites do not name %s' % (what, D.NODES[k][1]))
        linked = set().union(*(ix.links(h) | {'#' + h} for h in at))
        if not keys:
            errors.append(what + ' names no source')
        for s in keys:
            if s not in D.SOURCES:
                errors.append('%s: no "%s" in SOURCES' % (what, s))
                continue
            if D.SOURCES[s][1] not in linked:
                errors.append('%s: no passage it cites links its source "%s" (%s)' % (what, s, D.SOURCES[s][1]))
            used.setdefault(s, []).append(len(edges))
        edges.append(dict(source=a, target=b, kind=kind, why=why, at=at, when=when(months, what),
                          src=[s for s in keys if s in D.SOURCES], sure=sure[0] if sure else ''))
    for hub, members in D.LINKS.items():
        if not known(hub, 'LINKS'):
            continue
        for who, months, ids in members:
            at = cite(ids, '%s in %s' % (who, D.NODES[hub][1]))
            for k in who.split():
                if known(k, hub) and at:
                    entries['link %s – %s' % (k, hub)] = [[months], at]
                    edges.append(dict(source=k, target=hub, kind='link', at=at, when=when(months, '%s – %s' % (k, hub))))
    for s, mine in used.items():
        name, ref = D.SOURCES[s]
        href = 'index.html' + ref if ref.startswith('#') else ref
        nodes['s-' + s] = dict(id='s-' + s, type='source', name=name, desc='A source for %d of the connections drawn here.' % len(mine)
                               if len(mine) > 1 else 'A source for one of the connections drawn here.', href=href)
        reach = {}
        for i in mine:
            for p in (edges[i]['source'], edges[i]['target']):
                reach.setdefault(p, []).extend(w for w in edges[i]['when'] if w not in reach.get(p, []))
        edges += [dict(source=p, target='s-' + s, kind='link', at=[], when=w) for p, w in reach.items()]
    for s in set(D.SOURCES) - {s for e in D.EDGES for s in e[6].split()}:
        errors.append('source "%s" is not used' % s)
    moments = {}
    for m, (what, at) in D.MOMENTS.items():
        entries['moment ' + m] = [[what], cite([at], 'the time control, ' + m)]
        moments[month(m)] = what

    drawn = {n for e in edges if e['kind'] != 'link' for n in (e['source'], e['target'])}
    errors += ['%s is tied to nobody' % n['name'] for n in nodes.values() if n['type'] == 'person' and n['id'] not in drawn]
    errors += people_missing(ix, nodes)
    return dict(nodes=list(nodes.values()), edges=edges, refs=refs, moments=moments), cited, entries, errors


def people_missing(ix, nodes):
    drawn = {}
    for n in nodes.values():
        if n['type'] == 'person':
            for part in n['name'].split(' and '):
                drawn.setdefault(surname(part), []).append(given(part))
    out, met = [], set()
    for cell in ix.people:
        for name in re.split(r'[,;]\s+(?!known as)', re.sub(r', known as .*', '', cell)):
            if name in D.NOT_DRAWN:
                met.add(name)
                continue
            plain = re.sub(r'\s*\((?:\d|["“]|Leeuwarden).*?\)', '', name)  # years, a nickname, a place
            have, mine = drawn.get(surname(plain)), given(plain)
            if have is None or mine and not any(mine & h for h in have):
                out.append('%s is in the People table but not in the graph: add them to graph_data.py, or to NOT_DRAWN with the reason' % name)
    out += ['NOT_DRAWN lists %s, who is not in the People table' % n for n in D.NOT_DRAWN if n not in met]
    have = {n['href'] for n in nodes.values()}
    out += ['people/%s.html has no one in the graph: add them to graph_data.py' % e['slug'] for e in people.PEOPLE
            if 'people/%s.html' % e['slug'] not in have]
    return out


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def fingerprints(ix, entries):
    """What a review covers: every piece of the timeline, and every entry with the passages it cites."""
    return {'timeline': {k: digest(v) for k, v in ix.pieces().items()},
            'entries': {k: digest(json.dumps([said, [[h, substance(ix.raw(h))] for h in at]], ensure_ascii=False))
                        for k, (said, at) in entries.items()}}


def due(cited, now):
    """What has changed since the timeline and graph_data.py were last compared."""
    old = json.loads(read(REVIEWED)) if os.path.exists(REVIEWED) else {'timeline': {}, 'entries': {}}
    out = []
    for part in ('timeline', 'entries'):
        for k in sorted(set(old[part]) | set(now[part])):
            if old[part].get(k) != now[part].get(k):
                state = 'new' if k not in old[part] else 'gone' if k not in now[part] else 'changed'
                ties = '; '.join(dict.fromkeys(cited.get(k, ())))
                out.append('%s: %s%s' % (state, k, '' if part == 'entries' else '\n      cited by ' + ties if ties
                                         else '\n      does it add or change a connection?'))
    return out


def page(data):
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    libs = ''.join('<script>%s</script>\n' % read(HERE, 'graph', 'vendor', f).replace('</script', '<\\/script')
                   for f in ('cytoscape.min.js', 'layout-base.js', 'cose-base.js', 'cytoscape-fcose.js'))
    doc = read(HERE, 'graph', 'template.html')
    for mark, value in (('{{LICENSES}}', read(HERE, 'graph', 'vendor', 'LICENSES.txt').replace('--', '- -')),
                        ('{{DATA}}', blob), ('{{LIBS}}', libs)):
        doc = doc.replace(mark, value)
    return doc


def build(root=ROOT, mode=''):
    """Write graph.html from index.html as it stands. Returns what is still to be checked."""
    ix = Index(read(root, 'index.html'))
    data, cited, entries, errors = collect(ix)
    if errors:
        sys.exit('graph.py: the graph and the timeline disagree. Fix tools/graph_data.py:\n  ' + '\n  '.join(errors))
    now = fingerprints(ix, entries)
    if mode == '--reviewed':
        with open(REVIEWED, 'w', encoding='utf-8') as f:
            f.write(json.dumps(now, ensure_ascii=False, indent=0, sort_keys=True) + '\n')
    left = due(cited, now)
    out, path = page(data), os.path.join(root, 'graph.html')
    if mode == '--check':
        if not os.path.exists(path) or read(path) != out:
            sys.exit('graph.py: graph.html is out of date. Run tools/build_pdf.sh and commit the result.')
    elif not (mode == '--publish' and left):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
    if left:
        print('graph.py: REVIEW DUE. These have changed since the timeline and the graph were last compared. Compare each\n'
              'with tools/graph_data.py, correct that file, then run: python3 tools/graph.py --reviewed\n  ' + '\n  '.join(left))
    else:
        kinds = [n['type'] for n in data['nodes']]
        print('graph.html: %d people, %d sources, %d connections; no review due'
              % (kinds.count('person'), kinds.count('source'), sum(e['kind'] != 'link' for e in data['edges'])))
    return left


if __name__ == '__main__':
    args = sys.argv[1:]
    if set(args) - {'--check', '--reviewed', '--publish'} or len(args) > 1:
        sys.exit(__doc__)
    sys.exit(1 if build(mode=''.join(args)) else 0)
