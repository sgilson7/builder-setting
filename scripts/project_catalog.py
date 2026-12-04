#!/usr/bin/env python3
"""Render or check the README project catalog from its public registry."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- BEGIN BUILDER PROJECT CATALOG -->'
END = '<!-- END BUILDER PROJECT CATALOG -->'
FIELDS = {'id','name','kind','description','creator','relationship','status','link','evidence','notes'}
RELATIONSHIPS = {'Documented','Reported','To confirm','Built with Builder','Adopted Builder','Predecessor'}
STATUSES = {'Public','Prototype','Private','Retired','Unconfirmed','In development'}

def valid_url(value):
    if not isinstance(value,str) or re.search(r'[\s<>|()]',value):
        return False
    u=urlparse(value)
    return u.scheme=='https' and bool(u.netloc) and not u.username and not u.password

def validate(data):
    if data.get('schema_version') != 1 or not isinstance(data.get('projects'),list):
        raise ValueError('Expected schema_version 1 and projects list')
    ids=set()
    for p in data['projects']:
        if set(p)!=FIELDS: raise ValueError(f'Unexpected fields: {p.get("id")}')
        if not isinstance(p['id'],str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',p['id']) or p['id'] in ids:
            raise ValueError(f'Invalid or duplicate id: {p["id"]}')
        ids.add(p['id'])
        for k in ('name','kind','description','creator','notes'):
            if not isinstance(p[k],str) or (k!='notes' and not p[k].strip()) or '\n' in p[k] or '\r' in p[k]:
                raise ValueError(f'{p["id"]}: invalid {k}')
        if p['relationship'] not in RELATIONSHIPS or p['status'] not in STATUSES:
            raise ValueError(f'{p["id"]}: unknown relationship or status')
        if p['link'] is not None and not valid_url(p['link']):
            raise ValueError(f'{p["id"]}: invalid link')
        if not isinstance(p['evidence'],list) or not all(valid_url(u) for u in p['evidence']):
            raise ValueError(f'{p["id"]}: invalid evidence')
        if p['relationship'] in {'Documented','Built with Builder','Adopted Builder','Predecessor'} and not p['evidence'] and not p['notes']:
            raise ValueError(f'{p["id"]}: supply evidence or a public-safe attestation note')
        if p['relationship'] in {'Reported','To confirm'} and not p['notes']:
            raise ValueError(f'{p["id"]}: record what needs confirmation')
        if p['status']=='Private' and p['link']:
            raise ValueError(f'{p["id"]}: private entry cannot expose a project URL')
    return data['projects']

def esc(s):
    # Escape Markdown formatting and HTML in plain registry text.
    return re.sub(r'([\\|\[\]<>`*_])',r'\\\1',s)

def render(projects):
    lines=['| Project | Kind | What it does | Built by | Builder use | Status |', '| --- | --- | --- | --- | --- | --- |']
    for p in sorted(projects,key=lambda p:(p['kind'].casefold(),p['name'].casefold(),p['id'])):
        name=esc(p['name'])
        if p['link']:
            name=f'[{name}]({p["link"]})'
        lines.append('| '+' | '.join([name,esc(p['kind']),esc(p['description']),esc(p['creator']),p['relationship'],p['status']])+' |')
    return '\n'.join(lines)

def replace(text, table):
    if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):
        raise ValueError('Expected exactly one ordered pair of catalog markers')
    return text.split(START)[0]+START+'\n'+table+'\n'+END+text.split(END)[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='fail if README catalog is stale')
    args=parser.parse_args()
    try:
        projects=validate(json.loads((ROOT/'docs/builder-projects.json').read_text(encoding='utf-8')))
        path=ROOT/'README.md'
        old=path.read_text(encoding='utf-8')
        new=replace(old,render(projects))
    except (ValueError,OSError,TypeError) as exc:
        parser.exit(1,f'Catalog error: {exc}\n')
    if args.check and old!=new:
        parser.exit(1,'README catalog is stale. Run python3 scripts/project_catalog.py and commit both files.\n')
    if not args.check and old!=new:
        path.write_text(new,encoding='utf-8')
    print(f'Catalog: {len(projects)} entries; '+('up to date' if args.check else 'rendered'))

if __name__=='__main__': main()
