"""Sketch evals: how card sketches come out, through the real pen (JoeyListens --render-sketch), on varied subjects.

    python3 tests/eval_sketches.py                 # render every recorded case, check it, write a contact sheet
    python3 tests/eval_sketches.py --live [case…]  # ask the real model each case's question first (costs money; by hand)
    python3 tests/eval_sketches.py --live --review # …and let it look at its card and fix it, as JoeyListens does

Cases live in tests/evals/sketches/<case>/: question.txt, and steps/*.json or steps/*.svg (one per step, in order; a .json
step is a code step {"code", "refs"}). A live run writes its steps to runs/<stamp>/<case>/ and never over the recorded ones.
Nothing here has a subject of its own: the cases only ask questions.

The sheet (runs/<stamp>/index.html) shows each card with its automatic checks: names that overlap, names off the card,
page errors. Judge the pictures by eye with the rubric in results.md: shapes and places true, every named part visible,
names readable and on the right part, steps build in order.
"""
import json, os, pathlib, re, subprocess, sys, time, html

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / 'tests' / 'evals' / 'sketches'
RUNS = CASES / 'runs'


def app():
    """The JoeyListens binary to render with: $JOEYLISTENS_BIN, else a fresh debug build in the scratch folder, else the installed app."""
    for p in (os.environ.get('JOEYLISTENS_BIN'), '/Applications/JoeyListens.app/Contents/MacOS/JoeyListens', os.path.expanduser('~/Applications/JoeyListens.app/Contents/MacOS/JoeyListens')):
        if p and os.access(p, os.X_OK): return p
    sys.exit('Set JOEYLISTENS_BIN to a built JoeyListens binary (swiftc JoeyListens.swift -o /tmp/JoeyListens).')


def render(steps, out, grid=False):
    """steps: SVG strings or {"code"} dicts -> out PNG; the page's own report {"names", "errors", "state"}."""
    spec = out.with_suffix('.steps.json')
    spec.write_text(json.dumps({'steps': steps}))
    r = subprocess.run([app(), '--render-sketch', str(out), str(spec), *(['--grid'] if grid else [])],
                       capture_output=True, text=True, timeout=60, env={**os.environ, 'JOEYLISTENS_RESOURCES_DIR': str(ROOT)})
    try: report = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): report = {'errors': [r.stderr.strip() or 'no report']}
    return report


def checks(report):
    """The automatic checks: what a picture can't hide. Each is a short line; none means clean."""
    out, names = [], report.get('names') or []
    boxes = [(n['name'], n['box']) for n in names]
    for i, (a, (ax, ay, aw, ah)) in enumerate(boxes):
        for b, (bx, by, bw, bh) in boxes[i + 1:]:
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah: out.append(f'names overlap: "{a}" and "{b}"')
        if ax < 0 or ay < 0 or ax + aw > 600 or ay + ah > 380: out.append(f'name off the card: "{a}"')
    out += [f'page error: {e}' for e in report.get('errors') or []]
    return out


def recorded(case):
    files = sorted((case / 'steps').glob('*'), key=lambda p: (int(re.sub(r'\D', '', p.stem) or 0), p.name))
    return [json.loads(p.read_text()) if p.suffix == '.json' else p.read_text() for p in files if p.suffix in ('.svg', '.json')]


def live(question, review=False):
    """The real model's answer to the question, drawn as JoeyListens would: its sketch steps, its words, and the review's fixes."""
    sys.path.insert(0, str(ROOT))
    import joeylistens
    system = joeylistens.system_prompt(joeylistens.ASK_FIRST, 'opus')
    started = time.monotonic()
    p = subprocess.run(['claude', '-p', '--model', 'opus', '--system-prompt', system, '--tools', '', '--output-format', 'json', question],
                       capture_output=True, text=True, timeout=600)
    try: reply = json.loads(p.stdout).get('result') or ''
    except ValueError: reply = ''
    secs = round(time.monotonic() - started, 1)
    chunks, tags, _ = joeylistens._drawing_parts(reply, True)
    steps = []
    for tag in tags:
        parsed = joeylistens.parse_draw(tag)
        if isinstance(parsed, dict) and parsed.get('screen') == 'card':
            for s in parsed['shapes']:
                if s['kind'] == 'svg': steps.append(s['text'])
                elif s['kind'] == 'svgcode': steps.append(json.loads(s['text']))
    fixed = None
    if review and steps and hasattr(joeylistens, 'sketch_review'):
        fixed = joeylistens.sketch_review(question, steps, [c.strip()[:120] for c in chunks[1:]])
    return {'reply': reply, 'steps': steps, 'fixed': fixed, 'secs': secs}


def main(argv):
    want_live, review = '--live' in argv, '--review' in argv
    names = [a for a in argv if not a.startswith('--')]
    cases = [c for c in sorted(CASES.iterdir()) if c.is_dir() and c.name != 'runs' and (not names or c.name in names)]
    run = RUNS / time.strftime('%Y%m%d-%H%M%S'); run.mkdir(parents=True)
    rows = []
    for case in cases:
        question = (case / 'question.txt').read_text().strip() if (case / 'question.txt').exists() else case.name
        where = run / case.name; where.mkdir()
        versions = []
        if want_live:
            got = live(question, review)
            (where / 'reply.txt').write_text(got['reply'])
            if got['steps']: versions.append(('first draft', got['steps'], got['secs']))
            if got['fixed']: versions.append(('after its look', got['fixed'], None))
            if not got['steps']: rows.append((case.name, question, [('no sketch in the answer', None, [], None)]))
        else:
            steps = recorded(case)
            if steps: versions.append(('recorded', steps, None))
        cards = []
        for label, steps, secs in versions:
            png = where / (re.sub(r'\W+', '-', label) + '.png')
            report = render(steps, png)
            for i, s in enumerate(steps, 1): (where / f'{label[:5]}-{i}.{"json" if isinstance(s, dict) else "svg"}').write_text(json.dumps(s) if isinstance(s, dict) else s)
            cards.append((label + (f' ({secs} s)' if secs else ''), png.name, checks(report), len(steps)))
        if cards: rows.append((case.name, question, cards))
    page = ['<!doctype html><meta charset="utf-8"><title>Sketch evals</title><style>body{background:#0e0f12;color:#e5e7eb;font:14px system-ui;margin:24px}'
            'h2{margin:28px 0 6px}figure{display:inline-block;margin:0 16px 16px 0;vertical-align:top}img{width:600px;border-radius:12px}'
            'figcaption{max-width:600px}.bad{color:#fca5a5}.ok{color:#86efac}</style><h1>Sketch evals ' + run.name + '</h1>']
    for name, question, cards in rows:
        page.append(f'<h2>{html.escape(name)}</h2><p>{html.escape(question)}</p>')
        for label, png, problems, n in cards:
            if png is None: page.append(f'<p class="bad">{html.escape(label)}</p>'); continue
            notes = ''.join(f'<div class="bad">{html.escape(p)}</div>' for p in problems) or '<div class="ok">checks pass</div>'
            page.append(f'<figure><img src="{html.escape(name)}/{html.escape(png)}"><figcaption>{html.escape(label)}, {n} steps{notes}</figcaption></figure>')
    (run / 'index.html').write_text('\n'.join(page))
    bad = sum(1 for _, _, cards in rows for c in cards if c[2])
    print(f'{run / "index.html"}: {len(rows)} cases, {bad} with failed checks')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
