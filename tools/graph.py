"""Build graph.html, the connections graph: one self-contained file that makes no network requests.

    python3 tools/graph.py             build it, and say what in the timeline needs checking against it
    python3 tools/graph.py --reviewed  the same, and record that the timeline as it now stands was checked
    python3 tools/graph.py --check     write nothing; fail if graph.html is out of date or a check is due

tools/page.py runs the first on every build, and the pull-request check runs the last, so the graph cannot
fall behind the timeline unnoticed. The data is in graph_data.py; the page and its libraries are in graph/.

What it checks:
- every row, heading, person page and source that the graph cites is still in index.html (else it stops);
- everyone in the "People in Geert's story" table and everyone with a page is drawn, or listed in
  NOT_DRAWN with the reason (else it stops);
- no timeline or People row, and no section the graph cites, has been added, removed or reworded since
  someone last compared it with graph_data.py. graph/reviewed.json holds a fingerprint of each.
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
    """'1943-04/1944-04 1945-05' -> [[first, last], ...], counting months from year 0."""
    out = []
    for part in re.split(r'[ ,]+', s.strip()) if s.strip() else []:
        a, _, b = part.partition('/')
        out.append([month(a), month(b or a)])
        if out[-1][1] < out[-1][0]:
            raise ValueError('"%s" ends before it starts' % part)
    return out


class Index:
    """index.html, read for the rows, headings and links the graph cites."""

    def __init__(self, doc):
        self.doc = doc.split('<!-- CONTENT START -->', 1)[1].split('<!-- CONTENT END -->', 1)[0]
        self.rows = {m.group(1): m.group(0) for m in re.finditer(r'<tr id="([^"]+)"[^>]*>.*?</tr>', self.doc, re.S)}
        self.heads = {m.group(2): m for m in re.finditer(r'<h([1-6]) id="([^"]+)"[^>]*>(.*?)</h\1>', self.doc, re.S)}
        table = re.search(r'<h2 id="people-in-geerts-story">.*?</table>', self.doc, re.S).group(0)
        self.people = [text(c) for c in re.findall(r'<td data-label="Person">(.*?)</td>', table, re.S)]
        self.people_rows = re.findall(r'<tr(?: id="[^"]*")?><td data-label="Person">.*?</tr>', table, re.S)
        self.links = [(html.unescape(a), text(t)) for a, t in re.findall(r'<a [^>]*?href="([^"]+)"[^>]*>(.*?)</a>', self.doc, re.S)]

    def label(self, hid):
        """What a link to this id is called: the row's date or name, or the heading. None if it is gone."""
        if hid in self.rows:
            cell = re.search(r'<td([^>]*)>(.*?)</td>', self.rows[hid], re.S)
            kind = 'People: ' if '"Person"' in cell.group(1) else 'Conflicts: ' if hid.startswith('conflict') else ''
            return kind + text(cell.group(2))
        return text(self.heads[hid].group(3)) if hid in self.heads else None

    def passage(self, hid):
        """The text of a row, or of a section down to the next heading of its level, without table rows
        (each of those is tracked by itself) and without links to person pages."""
        if hid in self.rows:
            return text(self.rows[hid])
        m = self.heads[hid]
        end = re.compile(r'<h[1-%s][ >]' % m.group(1)).search(self.doc, m.end())
        part = re.sub(r'<svg.*?</svg>|<p class="person-page-link">.*?</p>', '', self.doc[m.start():end.start() if end else len(self.doc)], flags=re.S)
        return text(re.sub(r'<tr id=.*?</tr>', '', part, flags=re.S))

    def source(self, ref):
        """The link to a source: the first in the page whose target, or text, starts as given."""
        if ref.startswith('#'):
            return 'index.html' + ref if self.label(ref[1:]) is not None else None
        if ref.startswith('text:'):
            return next((a for a, t in self.links if t == ref[5:]), None)
        return next((a for a, t in self.links if a.startswith(ref)), None)


def collect(ix):
    """The graph's nodes and edges. Returns (data, ids cited by what, errors)."""
    errors, cited, refs = [], {}, {}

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
            cite([at[1:]], name)
            href = 'index.html' + at
        else:
            there = any(e['slug'] == at for e in people.PEOPLE)
            if waiting(at, there):
                continue
            if not there:
                errors.append('%s links to people/%s.html, which is not in people.py' % (name, at))
            href = 'people/%s.html' % at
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
        if not keys:
            errors.append(what + ' names no source')
        for s in keys:
            if s not in D.SOURCES:
                errors.append('%s: no "%s" in SOURCES' % (what, s))
                continue
            used.setdefault(s, []).append(len(edges))
        edges.append(dict(source=a, target=b, kind=kind, why=why, at=at, when=when(months, what),
                          src=[s for s in keys if s in D.SOURCES], sure=sure[0] if sure else ''))
    for hub, at, months, who in D.LINKS:
        if not known(hub, 'LINKS'):
            continue
        at = cite(at, D.NODES[hub][1])
        for entry in who.split():
            k, _, own = entry.partition(':')
            if known(k, hub):
                edges.append(dict(source=k, target=hub, kind='link', at=at, when=when(own or months, '%s – %s' % (k, hub))))
    for s, mine in used.items():
        name, ref = D.SOURCES[s]
        href = ix.source(ref)
        if href is None:
            errors.append('source "%s": no link in index.html starts with "%s"' % (s, ref))
            continue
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
        cite([at], 'the time control, ' + m)
        moments[month(m)] = what

    drawn = {n for e in edges if e['kind'] != 'link' for n in (e['source'], e['target'])}
    errors += ['%s is tied to nobody' % n['name'] for n in nodes.values() if n['type'] == 'person' and n['id'] not in drawn]
    errors += people_missing(ix, nodes)
    return dict(nodes=list(nodes.values()), edges=edges, refs=refs, moments=moments), cited, errors


def people_missing(ix, nodes):
    surname = lambda s: re.sub(r'\s*\(.*?\)', '', s).split()[-1].lower()
    names = {surname(part) for n in nodes.values() if n['type'] == 'person' for part in n['name'].split(' and ')}
    out, met = [], set()
    for cell in ix.people:
        for name in re.split(r'[,;]\s+(?!known as)', re.sub(r', known as .*', '', cell)):
            if name in D.NOT_DRAWN:
                met.add(name)
            elif surname(name) not in names:
                out.append('%s is in the People table but not in the graph: add them to graph_data.py, or to NOT_DRAWN with the reason' % name)
    out += ['NOT_DRAWN lists %s, who is not in the People table' % n for n in D.NOT_DRAWN if n not in met]
    have = {n['href'] for n in nodes.values()}
    out += ['people/%s.html has no one in the graph: add them to graph_data.py' % e['slug'] for e in people.PEOPLE
            if 'people/%s.html' % e['slug'] not in have]
    return out


def fingerprints(ix, cited):
    """A short hash of every dated row, every People row and every section the graph cites."""
    ids = {h: ix.passage(h) for h in list(ix.rows) + [h for h in cited if h in ix.heads]}
    for row, name in zip(ix.people_rows, ix.people):
        if not re.match(r'<tr id=', row):
            ids['People: ' + name] = text(row)
    return {h: hashlib.sha256(t.encode()).hexdigest()[:12] for h, t in ids.items()}


def due(ix, cited, now):
    """What has changed in the timeline since it was last compared with the graph."""
    old = json.loads(read(REVIEWED)) if os.path.exists(REVIEWED) else {}
    out = []
    for h in sorted(set(old) | set(now)):
        if old.get(h) == now.get(h):
            continue
        state = 'new' if h not in old else 'gone' if h not in now else 'changed'
        ties = cited.get(h)
        out.append('%s: %s\n      %s' % (state, h, 'cited by ' + '; '.join(ties) if ties else
                                         'not cited; does it add or change a connection?'))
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


def build(root=ROOT, check=False, reviewed=False):
    """Write graph.html from index.html as it stands. Returns the changes still to be checked."""
    ix = Index(read(root, 'index.html'))
    data, cited, errors = collect(ix)
    if errors:
        sys.exit('graph.py: the graph and the timeline disagree. Fix tools/graph_data.py:\n  ' + '\n  '.join(errors))
    now = fingerprints(ix, cited)
    out, path = page(data), os.path.join(root, 'graph.html')
    if check:
        if not os.path.exists(path) or read(path) != out:
            sys.exit('graph.py: graph.html is out of date. Run tools/build_pdf.sh and commit the result.')
    else:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        if reviewed:
            with open(REVIEWED, 'w', encoding='utf-8') as f:
                f.write(json.dumps(now, ensure_ascii=False, indent=0, sort_keys=True) + '\n')
    left = due(ix, cited, now)
    if left:
        print('graph.py: the timeline has changed since the graph was last compared with it. Compare each passage\n'
              'with tools/graph_data.py, correct that file, then run: python3 tools/graph.py --reviewed\n  ' + '\n  '.join(left))
    else:
        kinds = [n['type'] for n in data['nodes']]
        print('graph.html: %d people, %d sources, %d connections; checked against the timeline as it stands'
              % (kinds.count('person'), kinds.count('source'), sum(e['kind'] != 'link' for e in data['edges'])))
    return left


if __name__ == '__main__':
    args = sys.argv[1:]
    if set(args) - {'--check', '--reviewed'} or len(args) > 1:
        sys.exit(__doc__)
    if build(check='--check' in args, reviewed='--reviewed' in args) and '--check' in args:
        sys.exit(1)
