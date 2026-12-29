"""Writes what the chat's agent may read, all of it public: library.py <path>"""
import json, os, pathlib, re, subprocess, sys

OWNER = 'tmuzanenhamo'
PIECE = 900

PROJECTS = ['Pyramidal-Horn-Antenna', 'SonarImaging-Project', 'Algorithm-for-Slice-Handover-in-5G-Networks',
            'Joint-Call-Admission-Control', 'EEE3096S-Mini-Project-A', 'Django-Weather-App', 'Covid-19-Tracker',
            'Face-Recognition-System', 'Who-s-in-the-House', 'terraform-example', 'laravel-graphql']

def gh(*args, body=None):
    done = subprocess.run(['gh', *args], input=body, capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(f'gh {args[0]} {args[1]} failed: {done.stderr.strip()[:200]}')
    return done.stdout


def plain(markdown):
    markdown = re.sub(r'<[^>]+>|!\[[^\]]*\]\([^)]*\)', ' ', markdown)
    markdown = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', markdown)
    return re.sub(r'[ \t]+', ' ', markdown).strip()


def pieces(title, url, body):
    held = ''
    for part in re.split(r'\n\s*\n', plain(body)):
        if held and len(held) + len(part) > PIECE:
            yield {'title': title, 'url': url, 'text': held.strip()}
            held = ''
        held += part[:PIECE] + '\n'
    if held.strip():
        yield {'title': title, 'url': url, 'text': held.strip()}


def library():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'README.md')
    found = list(pieces('Profile', f'https://github.com/{OWNER}', open(here).read()))
    repos = json.loads(gh('api', f'users/{OWNER}/repos?per_page=100&type=owner'))
    own = [r for r in repos if not r['fork'] and not r['private']]
    lines = [f"{r['name']} ({r['language'] or 'no main language'}): {r['description'] or 'no description'}" for r in own]
    found += pieces('Public repositories', f'https://github.com/{OWNER}?tab=repositories', '\n\n'.join(lines))
    for name in PROJECTS:
        try:
            text = gh('api', f'repos/{OWNER}/{name}/readme', '-H', 'Accept: application/vnd.github.raw+json')
        except RuntimeError:
            continue  # No README: its description is in the list above.
        found += pieces(name, f'https://github.com/{OWNER}/{name}', text)
    return found


if __name__ == '__main__':
    pathlib.Path(sys.argv[1]).write_text(json.dumps(library(), indent=1, ensure_ascii=False) + '\n')
