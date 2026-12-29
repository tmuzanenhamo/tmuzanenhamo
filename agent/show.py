"""Puts one answered question on the profile, once its owner has labelled it `show`."""
import json, os, pathlib, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ask import FORM_HEADING, REPO, gh

number = json.load(open(os.environ['GITHUB_EVENT_PATH']))['issue']['number']
issue = json.loads(gh('issue', 'view', str(number), '-R', REPO, '--json', 'body,comments,labels'))
if 'answered' not in [label['name'] for label in issue['labels']]:
    sys.exit('That question was not answered, so there is nothing to show.')
said = next(c['body'] for c in issue['comments'] if c['author']['login'] in ('github-actions', 'github-actions[bot]'))
said = re.sub(r'\\(.)', r'\1', said.split('\n\n**Where this came from')[0].split('\n\n<sub>')[0]).replace('\u200b', '')
said = said.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
kept = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'asked.json'
kept.write_text(json.dumps({'question': issue['body'].partition(FORM_HEADING)[2].strip(), 'answer': said}) + '\n')
