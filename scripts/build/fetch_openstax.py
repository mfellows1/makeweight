import subprocess, random, re, json, os, sys, hashlib
BASE=os.environ.get('MAKEWEIGHT_OPENSTAX', 'openstax'); OUT=os.path.join(os.environ.get('MAKEWEIGHT_WORK', 'work'), 'corpus_v1', 'academic_openstax'); os.makedirs(OUT,exist_ok=True)
repos=['osbooks-us-history','osbooks-american-government','osbooks-psychology','osbooks-introduction-sociology','osbooks-biology-bundle','osbooks-college-physics-bundle','osbooks-principles-economics-bundle','osbooks-introduction-business','osbooks-astronomy','osbooks-anatomy-physiology','osbooks-chemistry-bundle','osbooks-business-ethics','osbooks-entrepreneurship','osbooks-college-success-bundle','osbooks-microbiology','osbooks-introductory-statistics-bundle','osbooks-writing-guide','osbooks-introduction-philosophy','osbooks-introduction-anthropology','osbooks-world-history','osbooks-principles-accounting-bundle','osbooks-introduction-intellectual-property']
rng=random.Random(20261219); pick=rng.sample(sorted(repos),12); print('books drawn:',pick,flush=True)
def run(args,cwd=None,t=600): return subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=t,env=dict(os.environ,GIT_LFS_SKIP_SMUDGE='1'))
man=[]
for r in pick:
    d=f'{BASE}/{r}'
    if not os.path.isdir(d+'/.git'):
        c=run(['git','clone','--filter=blob:none','--no-checkout',f'https://github.com/openstax/{r}',d])
        if c.returncode: man.append(dict(repo=r,ok=False,why=c.stderr[-200:])); print(r,'clone failed',c.stderr[-150:],flush=True); continue
    head=run(['git','symbolic-ref','--short','refs/remotes/origin/HEAD'],d).stdout.strip() or 'origin/main'
    sha=run(['git','rev-list','-1','--before=2022-12-01T00:00:00Z',head],d).stdout.strip()
    if not sha: man.append(dict(repo=r,ok=False,why='no commit before 1 Dec 2022')); print(r,'no commit in period',flush=True); continue
    cdate=run(['git','show','-s','--format=%cI',sha],d).stdout.strip()
    mods=[p for p in run(['git','ls-tree','-r','--name-only',sha],d).stdout.split('\n') if re.match(r'modules/m\d+/index\.cnxml$',p)]
    sel=random.Random(r).sample(sorted(mods),min(24,len(mods))); n=0
    for p in sel:
        x=run(['git','show',f'{sha}:{p}'],d).stdout
        if not x: continue
        mid=p.split('/')[1]; open(f'{OUT}/{r}__{mid}.cnxml','w',encoding='utf-8').write(x); n+=1
    lic=run(['git','show',f'{sha}:LICENSE'],d).stdout[:80].replace('\n',' ')
    man.append(dict(repo=r,ok=True,branch=head,commit=sha,commit_date=cdate,modules_in_book=len(mods),modules_fetched=n,licence_file=lic)); print(r,cdate[:10],len(mods),'modules, fetched',n,'|',lic[:50],flush=True)
json.dump(man,open(OUT+'/../openstax_manifest.json','w'),indent=1)
