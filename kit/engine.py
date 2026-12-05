#!/usr/bin/env python3
"""Portable serial coordinator. Agents execute manual nodes; verifier executes trusted check IDs.
Local bookkeeping, not a security boundary. Linux/macOS only (flock/process groups).
"""
import argparse, contextlib, datetime, fcntl, hashlib, json, os, pathlib, re, signal, subprocess, sys, tempfile, time, uuid

ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}\Z')
REV = re.compile(r'(?:[a-f0-9]{40}|[a-f0-9]{64})\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')
PRIMITIVES = {'discover':('read','dev-discovery'), 'design':('read','dev-architecture'), 'implement':('write',None), 'debug':('write','dev-debug'), 'review':('read','dev-review'), 'verify':('check','verification-first')}
TERMINAL = {'VERIFIED','FAILED','BLOCKED','NEEDS_APPROVAL','CANCELLED'}

class Invalid(ValueError): pass

def require(ok, msg):
    if not ok: raise Invalid(msg)

def canonical(v): return json.dumps(v, sort_keys=True, separators=(',',':'), ensure_ascii=True, allow_nan=False).encode()
def digest(v): return hashlib.sha256(canonical(v)).hexdigest()
def filehash(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d, 'duplicate JSON key: '+k); d[k]=v
        return d
    return json.loads(pathlib.Path(p).read_text(), object_pairs_hook=pairs, parse_constant=lambda s: (_ for _ in ()).throw(Invalid('invalid constant')))
def identifier(x): return isinstance(x,str) and bool(ID.fullmatch(x))
def revision(x): return isinstance(x,str) and bool(REV.fullmatch(x))
def hexhash(x): return isinstance(x,str) and bool(HEX.fullmatch(x))
def integer(x,lo,hi): return type(x) is int and lo<=x<=hi
def nonempty(x): return isinstance(x,str) and bool(x.strip())
def safe_path(x):
    return isinstance(x,str) and bool(x) and not x.startswith('/') and all(p not in ('','.','..','.git') for p in x.split('/')) and '\\' not in x and '\x00' not in x

def overlap(a,b): return a==b or a.startswith(b+'/') or b.startswith(a+'/')
def exact(obj,keys): require(isinstance(obj,dict) and set(obj)==set(keys.split()), 'unexpected/missing fields; expected '+keys)
def unique_ids(xs): return isinstance(xs,list) and all(identifier(x) for x in xs) and len(set(xs))==len(xs)

def validate_contract(c):
    exact(c,'schema_version task_id base_revision objective scope_in scope_out risk acceptance allowed_capabilities budgets oracle_digest')
    require(type(c['schema_version']) is int and c['schema_version']==1 and identifier(c['task_id']) and revision(c['base_revision']) and nonempty(c['objective']), 'invalid task identity')
    require(c['risk'] in ('low','medium','high'),'invalid risk')
    for k in ('scope_in','scope_out'):
        require(isinstance(c[k],list) and all(safe_path(x) for x in c[k]), 'invalid scope')
    require(unique_ids(c['allowed_capabilities']) and set(c['allowed_capabilities']) <= {'read','write','check'},'invalid capabilities')
    b=c['budgets']; exact(b,'wall_seconds max_nodes max_attempts max_concurrent')
    require(integer(b['wall_seconds'],1,86400) and integer(b['max_nodes'],1,32) and integer(b['max_attempts'],1,4) and b['max_concurrent']==1 and type(b['max_concurrent']) is int,'invalid budget (portable engine is serial)')
    require(hexhash(c['oracle_digest']),'invalid oracle digest')
    require(isinstance(c['acceptance'],list) and c['acceptance'],'acceptance required')
    ids=[]
    for a in c['acceptance']:
        exact(a,'id observable oracle_id required'); require(identifier(a['id']) and identifier(a['oracle_id']) and nonempty(a['observable']) and type(a['required']) is bool,'invalid acceptance'); ids.append(a['id'])
    require(len(set(ids))==len(ids) and any(a['required'] for a in c['acceptance']),'unique acceptance and required oracle needed')
    return c

def validate_graph(c,g):
    validate_contract(c); exact(g,'schema_version task_id contract_digest nodes'); require(type(g['schema_version']) is int and g['schema_version']==1 and g['task_id']==c['task_id'] and g['contract_digest']==digest(c),'graph/contract mismatch')
    ns=g['nodes']; require(isinstance(ns,list) and 1<=len(ns)<=c['budgets']['max_nodes'],'node budget')
    nodes={}
    for n in ns:
        exact(n,'id primitive_id depends_on inputs write_scope required'); i=n['id']; p=n['primitive_id']
        require(identifier(i) and i not in nodes and isinstance(p,str) and p in PRIMITIVES,'invalid node or primitive')
        cap=PRIMITIVES[p][0]; require(cap in c['allowed_capabilities'],'capability not allowed')
        require(unique_ids(n['depends_on']) and type(n['required']) is bool and isinstance(n['inputs'],dict),'invalid node fields')
        exact(n['inputs'],'instruction'); require(nonempty(n['inputs']['instruction']),'instruction required')
        s=n['write_scope']; require(isinstance(s,list) and all(safe_path(x) for x in s),'invalid write scope')
        require(bool(s)==(cap=='write'),'write scope must match primitive')
        for path in s:
            require(any(path==a or path.startswith(a+'/') for a in c['scope_in']) and not any(overlap(path,a) for a in c['scope_out']),'write outside authorized scope')
        nodes[i]=n
    for i,n in nodes.items(): require(set(n['depends_on'])<=nodes.keys() and i not in n['depends_on'],'unknown/self dependency')
    ancestors={}; visiting=set()
    def visit(i):
        require(i not in visiting,'cycle')
        if i in ancestors: return ancestors[i]
        visiting.add(i); a=set(nodes[i]['depends_on'])
        for j in nodes[i]['depends_on']: a.update(visit(j))
        visiting.remove(i); ancestors[i]=a; return a
    for i in nodes: visit(i)
    verifiers=[i for i,n in nodes.items() if n['primitive_id']=='verify']; require(len(verifiers)==1,'exactly one final verifier required')
    v=verifiers[0]; require(nodes[v]['required'] and ancestors[v]==set(nodes)-{v},'verifier must be required and depend on all other nodes')
    for i,n in nodes.items():
        if n['required']: require(all(nodes[j]['required'] for j in ancestors[i] if j!=i) or i==v,'required node depends on optional node')
        for j,m in nodes.items():
            if i!=j and i not in ancestors[j] and j not in ancestors[i]:
                require(not any(overlap(a,b) for a in n['write_scope'] for b in m['write_scope']),'unordered overlapping writes')
    return nodes

def git(root,*args,timeout=30):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}; env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1',GIT_TERMINAL_PROMPT='0')
    return subprocess.check_output(['git','-c','core.hooksPath='+os.devnull,*args],cwd=root,env=env,stderr=subprocess.PIPE,timeout=timeout)
def head(root): return git(root,'rev-parse','HEAD').decode().strip()
def check_candidate(root,c,rev):
    require(revision(rev),'full commit hash required')
    require(git(root,'cat-file','-t',rev).strip()==b'commit','candidate must be commit')
    git(root,'merge-base','--is-ancestor',c['base_revision'],rev)
    changed=git(root,'diff','--name-only','--no-renames','-z',c['base_revision'],rev,'--').decode('utf-8').split('\0')
    for p in filter(None,changed):
        require(safe_path(p) and any(p==a or p.startswith(a+'/') for a in c['scope_in']) and not any(overlap(p,a) for a in c['scope_out']),'candidate outside scope: '+p)
    return rev

def tree_snapshot(root,version=2):
    # Includes untracked bytes; excludes ignored files. Do not treat as acceptance evidence.
    rows=git(root,'ls-files','-z','--cached','--others','--exclude-standard').decode('utf-8').split('\0'); files=[]
    for s in sorted(set(filter(None,rows))):
        require(safe_path(s),'unsafe path in worktree'); p=root/s
        if p.is_symlink(): h='link:'+os.readlink(p)
        elif p.is_file():
            h=filehash(p)
            if version>=2: h=[h,bool(p.stat().st_mode & 0o111)]
        elif p.exists(): raise Invalid('unsupported worktree entry: '+s)
        else: h='missing'
        files.append([s,h])
    return digest({'head':head(root),'files':files,'index':hashlib.sha256(git(root,'ls-files','-s','-z')).hexdigest()})

def timestamp(): return time.time()
def initial(c,g): return {'status':'RUNNING','nodes':{n['id']:{'status':'PENDING','attempts':0} for n in g['nodes']},'candidate':None,'evidence':None,'active':None,'started':None,'checkpoint':None}
def ready(n,nodes,s):
    return s['nodes'][n['id']]['status']=='PENDING' and all(s['nodes'][i]['status']=='PASSED' or (not nodes[i]['required'] and s['nodes'][i]['status']=='SKIPPED') for i in n['depends_on'])

def reduce_event(s,e,c,nodes):
    kind=e['type']; d=e['data']; now=e['at']; require(s['status'] not in TERMINAL,'terminal run immutable')
    if kind=='init':
        require(s['started'] is None,'duplicate init'); s['started']=now; s['checkpoint']=d['snapshot']; return
    require(s['started'] is not None,'missing init')
    if kind=='stop':
        require(not s['active'],'recover active lease first'); require(d['status'] in {'BLOCKED','CANCELLED','FAILED'} and nonempty(d['reason']),'invalid stop'); s['status']=d['status']; s['reason']=d['reason']; return
    i=d['node']; require(i in nodes,'unknown node'); n=nodes[i]; st=s['nodes'][i]
    if kind=='start':
        require(not s['active'] and ready(n,nodes,s),'node not ready or active lease'); require(now-s['started']<c['budgets']['wall_seconds'],'run deadline exceeded'); require(st['attempts']<c['budgets']['max_attempts'],'attempt limit'); require(d['snapshot']==s['checkpoint'],'checkpoint changed; inspect and start a new run'); st['attempts']+=1; st['status']='RUNNING'; s['active']={'node':i,'lease':d['lease'],'snapshot':d['snapshot']}; return
    if kind=='skip':
        require(not s['active'] and not n['required'] and ready(n,nodes,s) and nonempty(d['reason']),'cannot skip'); st['status']='SKIPPED'; return
    require(s['active'] and s['active']['node']==i and s['active']['lease']==d['lease'] and st['status']=='RUNNING','stale or missing lease')
    s['active']=None
    if kind in ('fail','recover'):
        require(nonempty(d['reason']),'failure reason required'); st['reason']=d['reason']; s['checkpoint']=d['snapshot']
        if st['attempts']>=c['budgets']['max_attempts']:
            st['status']='FAILED'; s['status']='FAILED' if n['required'] else 'BLOCKED'; s['reason']=d['reason']
        else: st['status']='PENDING'
        return
    require(kind=='complete' and nonempty(d['summary']),'invalid completion')
    require(now-s['started']<=c['budgets']['wall_seconds'] or n['primitive_id']=='verify','deadline exceeded; stop or recover')
    if PRIMITIVES[n['primitive_id']][0]!='write': require(d['snapshot']==s['checkpoint'],'read/check node changed working tree')
    s['checkpoint']=d['snapshot']; st['status']='PASSED'; st['summary']=d['summary']
    if n['primitive_id']=='verify':
        ev=d['evidence']; require(ev['oracle_digest']==c['oracle_digest'] and revision(ev['candidate']),'invalid evidence binding'); s['candidate']=ev['candidate']; s['evidence']=ev
        req={a['oracle_id'] for a in c['acceptance'] if a['required']}; results={r['id']:r['status'] for r in ev['checks']}
        if ev['status']!='PASS' or any(results.get(x)!='PASS' for x in req):
            st['status']='FAILED'; s['status']='BLOCKED' if ev['status']=='BLOCKED' else 'FAILED'
        else: s['status']='NEEDS_APPROVAL' if c['risk']=='high' else 'VERIFIED'

def replay(doc):
    exact(doc,'schema_version contract graph events'); require(doc['schema_version'] in (1,2),'unsupported state schema'); c=doc['contract']; g=doc['graph']; nodes=validate_graph(c,g); s=initial(c,g); prev=digest({'contract':c,'graph':g})
    for i,e in enumerate(doc['events']):
        exact(e,'seq at type data previous hash'); payload={k:v for k,v in e.items() if k!='hash'}; require(e['seq']==i and e['previous']==prev and digest(payload)==e['hash'],'event chain corrupt'); require(type(e['at']) in (int,float) and e['at']>=0 and (i==0 or e['at']>=doc['events'][i-1]['at']),'clock moved backward'); reduce_event(s,e,c,nodes); prev=e['hash']
    require(s['started'] is not None,'empty run'); return s

def append(doc,kind,data):
    events=doc['events']; e={'seq':len(events),'at':timestamp(),'type':kind,'data':data,'previous':events[-1]['hash'] if events else digest({'contract':doc['contract'],'graph':doc['graph']})}; e['hash']=digest(e); events.append(e); return replay(doc)

def save(path,doc):
    fd,tmp=tempfile.mkstemp(prefix='.checkpoint-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(canonical(doc)+b'\n'); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path); fd=os.open(path.parent,os.O_RDONLY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

@contextlib.contextmanager
def lock(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    require(not path.is_symlink() and not path.parent.is_symlink(),'unsafe checkpoint path')
    fd=os.open(str(path)+'.lock',os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    try:
        try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise Invalid('another coordinator holds the lock')
        yield
    finally: os.close(fd)

def directory_manifest(root):
    require(root.is_dir() and not root.is_symlink(),'oracle must be a real directory'); rows=[]
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink() and (p.is_file() or p.is_dir()),'unsafe oracle entry')
        if p.is_file(): rows.append([p.relative_to(root).as_posix(),filehash(p),bool(p.stat().st_mode & 0o111)])
    return rows

def oracle_config(root):
    rows=directory_manifest(root); conf=load(root/'checks.json'); exact(conf,'checks'); checks=conf['checks']; require(isinstance(checks,list) and bool(checks),'checks required'); ids=set()
    for c in checks:
        keys='id argv timeout_seconds'
        if isinstance(c,dict) and 'infra_exit_codes' in c:
            keys+=' infra_exit_codes'
            codes=c['infra_exit_codes']
            require(isinstance(codes,list) and all(integer(code,1,255) for code in codes)
                    and len(codes)==len(set(codes)),'invalid infrastructure exit codes')
        exact(c,keys); require(identifier(c['id']) and c['id'] not in ids,'duplicate/invalid check'); ids.add(c['id']); require(isinstance(c['argv'],list) and c['argv'] and all(nonempty(a) and '\x00' not in a for a in c['argv']),'invalid argv'); require(integer(c['timeout_seconds'],1,3600),'invalid timeout')
    return checks,digest(rows)

def materialize(root,rev,dst,deadline=None):
    def read(*args):
        remaining=30 if deadline is None else deadline-time.time()
        require(remaining>0,'materialization deadline exhausted')
        return git(root,*args,timeout=min(30,remaining))
    # Exact tracked blobs, independent of export-ignore, checkout filters, and user files.
    rows=read('ls-tree','-r','-z',rev).split(b'\0'); result=[]; total=0
    for row in filter(None,rows):
        meta,raw=row.split(b'\t',1); mode,typ,oid=meta.decode().split(); path=raw.decode('utf-8'); require(safe_path(path) and typ=='blob' and mode in ('100644','100755'),'unsupported candidate tree entry: '+path)
        size=int(read('cat-file','-s',oid)); total+=size; require(total<=256*1024*1024 and len(result)<20000,'candidate exceeds prototype size cap')
        data=read('cat-file','blob',oid); p=dst/path; p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as out: out.write(data)
        p.chmod(0o755 if mode=='100755' else 0o644); result.append((path,hashlib.sha256(data).hexdigest(),mode))
    return result

def unchanged(root,rows):
    for name,h,mode in rows:
        p=root/name
        # Disallow a symlink in any path component, including parents.
        if any(root.joinpath(*pathlib.PurePosixPath(name).parts[:i]).is_symlink() for i in range(1,len(pathlib.PurePosixPath(name).parts)+1)): return False
        if not p.is_file() or filehash(p)!=h or bool(p.stat().st_mode & 0o111)!=(mode=='100755'): return False
    return True

def run_check(argv,cwd,env,seconds,on_chunk=None):
    # No raw logs persisted. Stream only a digest and byte count; bound time and memory.
    import selectors
    start=time.monotonic(); sha=hashlib.sha256(); size=0; status='INFRA_ERROR'; code=None; proc=None; cleanup=True
    try:
        proc=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ)
            while True:
                remain=seconds-(time.monotonic()-start)
                if remain<=0: status='TIMEOUT'; break
                events=sel.select(min(remain,.1))
                if events:
                    chunk=os.read(proc.stdout.fileno(),65536)
                    if chunk:
                        sha.update(chunk); size+=len(chunk)
                        if on_chunk is not None: on_chunk(chunk)
                    else:
                        try: code=proc.wait(timeout=max(.01,seconds-(time.monotonic()-start))); status='PASS' if code==0 else 'FAIL'
                        except subprocess.TimeoutExpired: status='TIMEOUT'
                        break
    except OSError: status='INFRA_ERROR'
    finally:
        if proc is not None:
            try: os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            except OSError: cleanup=False
            try: proc.wait(timeout=2)
            except subprocess.TimeoutExpired: cleanup=False
            proc.stdout.close()
    return {'status':status if cleanup else 'INFRA_ERROR','exit_code':code,'seconds':round(time.monotonic()-start,3),'output_sha256':sha.hexdigest(),'output_bytes':size,'process_group_cleanup_requested':cleanup}

def evidence(root,c,rev,oracle,deadline):
    import shutil, platform
    result={'candidate':rev,'oracle_digest':c['oracle_digest'],'status':'BLOCKED','checks':[], 'environment':{'platform':platform.platform(),'python':sys.version.split()[0]},'trust':'local execution; external oracle pin, not a protected CI attestation or security sandbox'}
    try:
        check_candidate(root,c,rev); require(head(root)==rev,'candidate must be current HEAD'); require(not git(root,'status','--porcelain=v1','--untracked-files=all'),'commit candidate and keep run state outside repo; working tree must be clean')
        require(not oracle.is_symlink(),'oracle symlink'); oracle=oracle.resolve(); require(oracle!=root and root not in oracle.parents,'oracle must be outside project')
        oh=digest(directory_manifest(oracle))
        require(oh==c['oracle_digest'],'oracle digest mismatch')
        req={a['oracle_id'] for a in c['acceptance'] if a['required']}
        with tempfile.TemporaryDirectory(prefix='devstack-evidence-') as td:
            td=pathlib.Path(td); trusted=td/'oracle'; shutil.copytree(oracle,trusted,symlinks=True)
            checks,copied_hash=oracle_config(trusted)
            require(copied_hash==oh,'oracle changed while copying')
            require(req<={x['id'] for x in checks},'required check missing')
            home=td/'home'; home.mkdir(); temp=td/'tmp'; temp.mkdir()
            env={'PATH':os.defpath+':'+str(pathlib.Path(sys.executable).parent),'HOME':str(home),'TMPDIR':str(temp),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'}
            result['environment']['path']=env['PATH']; result['environment_digest']=digest(result['environment'])
            for idx,check in enumerate(checks):
                # Fresh tree per check, not reused potentially mutated state.
                remaining=deadline-time.time()
                if remaining<=0: result['checks'].append({'id':check['id'],'status':'NOT_RUN'}); continue
                dst=td/f'candidate-{idx}'; dst.mkdir(); rows=materialize(root,rev,dst,deadline)
                argv=[a.replace('{oracle}',str(trusted)).replace('{python}',sys.executable) for a in check['argv']]
                remaining=deadline-time.time()
                r=run_check(argv,dst,env,min(remaining,check['timeout_seconds'])) if remaining>0 else {'status':'NOT_RUN'}
                if r.get('exit_code') in check.get('infra_exit_codes',[]):
                    r['status']='INFRA_ERROR'
                if not unchanged(dst,rows) or oracle_config(trusted)[1]!=oh or oracle_config(oracle)[1]!=oh: r['status']='INFRA_ERROR'; r['reason']='tracked candidate or oracle modified during test'
                result['checks'].append({'id':check['id'],**r})
                if r.get('reason'): break
            statuses={x['id']:x['status'] for x in result['checks']}; result['status']='PASS' if req and all(statuses.get(i)=='PASS' for i in req) and all(v not in ('INFRA_ERROR','NOT_RUN','TIMEOUT') for v in statuses.values()) and time.time()<=deadline else ('BLOCKED' if any(v in ('INFRA_ERROR','NOT_RUN','TIMEOUT') for v in statuses.values()) or time.time()>deadline else 'FAIL')
    except (Invalid,OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e: result['reason']=str(e)
    return result

def plan(c,kind,uncertain=False):
    validate_contract(c); nodes=[]
    def add(i,p,scope,description):
        nodes.append({'id':i,'primitive_id':p,'depends_on':[nodes[-1]['id']] if nodes else [],'inputs':{'instruction':description},'write_scope':scope,'required':True})
    if uncertain or kind in ('feature','refactor','greenfield','research') or c['risk']=='high': add('discover','discover',[],'Inspect relevant repository context and identify constraints.')
    if kind in ('refactor','greenfield') or c['risk']=='high': add('design','design',[],'Specify architecture, invariants and rollback considerations.')
    if kind!='research':
        add('build','debug' if kind=='bug' else 'implement',c['scope_in'],'Implement the approved objective; establish relevant regression checks.')
        if kind!='tiny' or c['risk']!='low': add('review','review',[],'Review the candidate against scope and acceptance. Label self-review honestly.')
    add('verify','verify',[],'Run pinned oracle on exact candidate commit.')
    graph={'schema_version':1,'task_id':c['task_id'],'contract_digest':digest(c),'nodes':nodes}; validate_graph(c,graph); return graph

def cmd_main(a):
    if a.cmd=='plan': return plan(load(a.contract),a.kind,a.uncertain)
    if a.cmd=='oracle-digest': return {'oracle_digest':oracle_config(a.oracle)[1]}
    if a.cmd=='validate':
        c=load(a.contract); g=load(a.graph); validate_graph(c,g); return {'status':'VALID','contract_digest':digest(c),'graph_digest':digest(g)}
    if a.cmd=='contract-digest': return {'contract_digest':digest(validate_contract(load(a.contract)))}
    root=a.repo.resolve(); require(git(root,'rev-parse','--show-toplevel').decode().strip()==str(root),'use repo root')
    path=a.state.absolute(); require(root not in path.resolve().parents,'checkpoint must live outside repository (no silent dirty-tree exceptions)')
    with lock(path):
        if a.cmd=='init':
            require(not path.exists(),'state already exists'); c=load(a.contract); g=load(a.graph); validate_graph(c,g); require(head(root)==c['base_revision'],'base must match HEAD at initialization'); require(not git(root,'status','--porcelain=v1','--untracked-files=all'),'initialization needs clean committed baseline'); doc={'schema_version':2,'contract':c,'graph':g,'events':[]}; s=append(doc,'init',{'snapshot':tree_snapshot(root)}); save(path,doc); return s
        doc=load(path); s=replay(doc); c=doc['contract']; nodes=validate_graph(c,doc['graph']); require(revision(c['base_revision']),'invalid base'); git(root,'cat-file','-e',c['base_revision']+'^{commit}')
        if a.cmd=='status':
            return {**s,'checkpoint_matches':s['checkpoint']==tree_snapshot(root,doc['schema_version']),'remaining_seconds':max(0,round(s['started']+c['budgets']['wall_seconds']-time.time())),'ready':[i for i,n in nodes.items() if not s['active'] and s['status'] not in TERMINAL and ready(n,nodes,s)]}
        require(s['status'] not in TERMINAL,'terminal run immutable')
        if a.cmd=='start':
            require(a.node in nodes and nodes[a.node]['primitive_id']!='verify','verify uses verify command'); s=append(doc,'start',{'node':a.node,'lease':uuid.uuid4().hex,'snapshot':tree_snapshot(root,doc['schema_version'])})
        elif a.cmd=='complete':
            require(a.node in nodes and nodes[a.node]['primitive_id']!='verify','cannot self-report verifier'); s=append(doc,'complete',{'node':a.node,'lease':a.lease,'summary':a.summary,'snapshot':tree_snapshot(root,doc['schema_version'])})
        elif a.cmd in ('fail','recover'):
            if a.cmd=='recover': require(a.worker_stopped,'confirm previous worker is stopped; inspect edits first')
            s=append(doc,a.cmd,{'node':a.node,'lease':a.lease,'reason':a.reason,'snapshot':tree_snapshot(root,doc['schema_version'])})
        elif a.cmd=='skip': s=append(doc,'skip',{'node':a.node,'reason':a.reason})
        elif a.cmd=='stop': s=append(doc,'stop',{'status':a.verdict,'reason':a.reason})
        elif a.cmd=='verify':
            require(a.node in nodes and nodes[a.node]['primitive_id']=='verify','not verifier'); require(revision(a.candidate),'full candidate hash required'); snap=tree_snapshot(root,doc['schema_version']); lease=uuid.uuid4().hex; s=append(doc,'start',{'node':a.node,'lease':lease,'snapshot':snap}); save(path,doc)
            ev=evidence(root,c,a.candidate,a.oracle,s['started']+c['budgets']['wall_seconds']); after=tree_snapshot(root,doc['schema_version'])
            if after!=snap:
                ev['status']='BLOCKED'; ev['reason']='original worktree changed during verification'; s=append(doc,'fail',{'node':a.node,'lease':lease,'reason':ev['reason'],'snapshot':after})
                if s['status'] not in TERMINAL: s=append(doc,'stop',{'status':'BLOCKED','reason':ev['reason']})
            else: s=append(doc,'complete',{'node':a.node,'lease':lease,'summary':'Executed pinned oracle checks','snapshot':after,'evidence':ev})
        save(path,doc); return s

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('plan'); a.add_argument('contract',type=pathlib.Path); a.add_argument('--kind',required=True,choices=['tiny','bug','feature','refactor','greenfield','research','optimization']); a.add_argument('--uncertain',action='store_true')
    a=sub.add_parser('oracle-digest'); a.add_argument('oracle',type=pathlib.Path)
    for name in ('validate','contract-digest'):
        a=sub.add_parser(name); a.add_argument('contract',type=pathlib.Path)
        if name=='validate': a.add_argument('graph',type=pathlib.Path)
    for name in ('init','status','start','complete','fail','recover','skip','stop','verify'):
        a=sub.add_parser(name); a.add_argument('--repo',type=pathlib.Path,default=pathlib.Path.cwd()); a.add_argument('--state',required=True,type=pathlib.Path)
        if name=='init': a.add_argument('contract',type=pathlib.Path); a.add_argument('graph',type=pathlib.Path)
        if name in ('start','complete','fail','recover','skip','verify'): a.add_argument('node')
        if name in ('complete','fail','recover'): a.add_argument('--lease',required=True)
        if name=='complete': a.add_argument('--summary',required=True)
        if name in ('fail','recover','skip','stop'): a.add_argument('--reason',required=True)
        if name=='recover': a.add_argument('--worker-stopped',action='store_true')
        if name=='stop': a.add_argument('--verdict',choices=['BLOCKED','CANCELLED','FAILED'],required=True)
        if name=='verify': a.add_argument('--candidate',required=True); a.add_argument('--oracle',required=True,type=pathlib.Path)
    try:
        r=cmd_main(p.parse_args()); print(json.dumps(r,indent=2,sort_keys=True)); return 1 if r.get('status') in ('FAILED','BLOCKED','NEEDS_APPROVAL','CANCELLED') else 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as e: print(json.dumps({'status':'ERROR','reason':str(e)})); return 2
if __name__=='__main__': sys.exit(main())
