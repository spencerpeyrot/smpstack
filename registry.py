#!/usr/bin/env python3
"""Review-first skill inventory, staging and explicit promotion. Does not execute skill content."""
import argparse, hashlib, json, os, pathlib, shutil, sys, tempfile
import manage
ROOT=pathlib.Path(__file__).resolve().parent

def inventory_skill(src):
    files=manage.files(src); name=manage.name_of(src/'SKILL.md')
    if any(f.name=='SKILL.md' and f.parent!=src for f in files): raise ValueError('nested skills must be separate')
    entries=[{'path':f.relative_to(src).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'executable':manage.executable(f)} for f in files]
    h=hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'name':name,'digest':h,'files':entries,'review_required':True,'warning':'Review all instructions, licenses, secrets, executable dependencies and overlap. Digest is identity, not safety.'}

def inventory(root):
    result=[]; seen=set()
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.is_symlink(): raise ValueError(f'unsafe skill directory: {d}')
        item=inventory_skill(d)
        if item['name']!=d.name or item['name'] in seen: raise ValueError('duplicate/mismatched skill name')
        seen.add(item['name']); result.append(item)
    return result

def stage(src,quarantine,apply=False):
    quarantine=quarantine.absolute()
    if quarantine!=quarantine.resolve(): raise ValueError('quarantine path must not traverse symlinks')
    item=inventory_skill(src); dest=quarantine/item['name']/item['digest']; manage.safe(quarantine,dest)
    if apply:
        if dest.exists():
            if inventory_skill(dest)['digest']!=item['digest']: raise ValueError('staged content mismatch')
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.skill-stage-',dir=dest.parent) as td:
                tmp=pathlib.Path(td)/'skill'
                shutil.copytree(src,tmp,symlinks=True)
                if inventory_skill(tmp)['digest']!=item['digest']: raise ValueError('source changed during stage')
                if dest.exists():
                    if inventory_skill(dest)['digest']!=item['digest']: raise ValueError('staged content mismatch')
                else:
                    os.rename(tmp,dest)
    return {**item,'staged_path':str(dest),'applied':apply}

def promote(src,skills,reviewed_digest,apply=False):
    item=inventory_skill(src)
    if item['digest']!=reviewed_digest: raise ValueError('reviewed digest mismatch')
    dest=skills/item['name']; manage.safe(skills,dest)
    if dest.exists(): raise ValueError('skill already exists; review a merge manually')
    if apply:
        # Stage into non-active temporary directory and verify before renaming.
        with tempfile.TemporaryDirectory(prefix='.skill-promotion-',dir=skills.parent) as td:
            tmp=pathlib.Path(td)/'skill'; shutil.copytree(src,tmp,symlinks=True)
            if inventory_skill(tmp)['digest']!=reviewed_digest: raise ValueError('source changed during promotion')
            if dest.exists(): raise ValueError('destination appeared; abort')
            os.rename(tmp,dest)
    return {**item,'destination':str(dest),'applied':apply,'reviewed_digest':reviewed_digest}

def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd',required=True); s.add_parser('inventory')
    a=s.add_parser('inspect'); a.add_argument('path',type=pathlib.Path)
    a=s.add_parser('stage'); a.add_argument('path',type=pathlib.Path); a.add_argument('--apply',action='store_true')
    a=s.add_parser('promote'); a.add_argument('path',type=pathlib.Path); a.add_argument('--reviewed-digest',required=True); a.add_argument('--apply',action='store_true')
    a=p.parse_args()
    try:
        if a.cmd=='inventory': r=inventory(manage.SKILLS)
        elif a.cmd=='inspect': r=inventory_skill(a.path)
        elif a.cmd=='stage': r=stage(a.path,ROOT/'quarantine',a.apply)
        else: r=promote(a.path,manage.SKILLS,a.reviewed_digest,a.apply)
        print(json.dumps(r,indent=2)); return 0
    except (ValueError,OSError) as e: print('BLOCKED: '+str(e),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
