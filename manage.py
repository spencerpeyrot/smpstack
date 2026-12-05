#!/usr/bin/env python3
"""Canonical skill import and repository distribution; preview by default."""
import argparse, pathlib, re, shutil, sys
ROOT=pathlib.Path(__file__).resolve().parent
SKILLS=ROOT/'plugins/devstack/skills'

def name_of(p):
    t=p.read_text(encoding='utf-8'); m=re.match(r'\A---\s*\n(.*?)\n---\s*(?:\n|$)',t,re.S)
    if not m: raise ValueError(f'missing frontmatter: {p}')
    n=re.search(r'^name:\s*[\'\"]?([a-z0-9]+(?:-[a-z0-9]+)*)[\'\"]?\s*$',m[1],re.M)
    d=re.search(r'^description:\s*\S',m[1],re.M)
    if not n or not d or len(n[1])>64: raise ValueError(f'invalid simple frontmatter: {p}')
    return n[1]

def files(root):
    if root.is_symlink() or not root.is_dir(): raise ValueError(f'invalid directory {root}')
    out=[]
    for x in sorted(root.rglob('*')):
        if x.is_symlink() or not (x.is_file() or x.is_dir()): raise ValueError(f'unsafe path {x}')
        if x.is_file(): out.append(x)
    return out

def safe(root,dst):
    rel=dst.relative_to(root)
    for n in range(1,len(rel.parts)+1):
        x=root.joinpath(*rel.parts[:n])
        if x.is_symlink(): raise ValueError(f'symlink: {x}')
        if n<len(rel.parts) and x.exists() and not x.is_dir(): raise ValueError(f'non-directory parent: {x}')

def executable(path):
    return bool(path.stat().st_mode & 0o111)

def install(root, apply):
    root=root.resolve()
    if not (root/'.git').exists(): raise ValueError('target must be a git repository root')
    pairs=[(f,root/'.agents/skills'/f.relative_to(SKILLS)) for f in files(SKILLS)]
    pairs += [(f,root/'.devstack'/f.relative_to(ROOT/'kit')) for f in files(ROOT/'kit') if '__pycache__' not in f.parts]
    # Preflight all paths and detect duplicates elsewhere in repo skill directory.
    dest=root/'.agents/skills'; safe(root,dest)
    if dest.exists():
        for f in files(dest):
            if f.name=='SKILL.md' and name_of(f) in {d.name for d in SKILLS.iterdir() if d.is_dir()} and f.parent!=dest/name_of(f): raise ValueError(f'duplicate skill name: {f}')
    additions=[]
    for src,dst in pairs:
        safe(root,dst)
        if dst.exists():
            if not dst.is_file() or dst.read_bytes()!=src.read_bytes() or executable(dst)!=executable(src): raise ValueError(f'conflict: {dst}; no changes made during preflight')
        else: additions.append((src,dst))
    for src,dst in additions:
        print('ADD',dst.relative_to(root))
        if apply:
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open('xb') as f: f.write(src.read_bytes())
            if executable(src): dst.chmod(dst.stat().st_mode | ((dst.stat().st_mode & 0o444) >> 2))
    print(f'{len(additions)} additions; {len(pairs)-len(additions)} identical. Merge .devstack/AGENTS.fragment.md and configure checks.json manually.')

def import_skill(src,apply):
    src=src.absolute(); items=files(src); name=name_of(src/'SKILL.md'); dst=SKILLS/name
    if dst.exists() or dst.is_symlink(): raise ValueError(f'existing skill: {name}')
    if any(x.name=='SKILL.md' and x.parent!=src for x in items): raise ValueError('nested skills must be imported separately')
    print(f'IMPORT {name}: {len(items)} files; review all scripts, dependencies, licenses and secrets before applying')
    if apply: shutil.copytree(src,dst)

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    for name in ['install','import-skill']:
        a=sub.add_parser(name); a.add_argument('path',type=pathlib.Path); a.add_argument('--apply',action='store_true')
    sub.choices['import-skill'].add_argument('--reviewed-digest')
    a=p.parse_args()
    try:
        if a.cmd=='install': install(a.path,a.apply)
        else:
            from registry import inventory_skill, promote
            if a.apply:
                if not a.reviewed_digest: raise ValueError('use registry.py inspect/stage and supply --reviewed-digest after review')
                print(promote(a.path,SKILLS,a.reviewed_digest,True))
            else: print(inventory_skill(a.path))
        return 0
    except (OSError,ValueError) as e: print(f'BLOCKED: {e}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
