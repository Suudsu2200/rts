"""Finds `var x := e` where e has no type Godot can work out, which it refuses to load."""
import sys,glob,os,ast,subprocess,re;sys.path.insert(0,'.')
import gdc,gdlib as L
R='/home/claude/rts/';w=gdc.World(R);base=sys.argv[1] if len(sys.argv)>1 else '00e271e'
VAR={'min','max','abs','lerp','clamp','round','floor','ceil','sign','snapped','wrap','_load','load','instance_from_id','weakref'}
VEC={'x':'float','y':'float','z':'float','r':'float','g':'float','b':'float','a':'float','position':'Vector2','size':'Vector2','end':'Vector2'}
UNT={'get','pop_back','pop_front','back','front','pick_random','reduce','call','max','min','values_at'}
S={}
def norm(t):return t or None
def ftypes(path):
    """name -> return type, of each function"""
    out={}
    for m in re.finditer(r'^(?:static )?func (\w+)\((?:[^()]|\([^()]*\))*\)(?: -> ([\w.]+))?',open(path).read(),re.M):out[m[1]]=m[2]
    return out
ALLF={os.path.basename(f)[:-3]:ftypes(f) for f in glob.glob(R+'*.gd')}
def infer(n,env,sc):
    f=lambda q:infer(q,env,sc)
    if isinstance(n,ast.Constant):return type(n.value).__name__
    if isinstance(n,(ast.List,ast.Dict,ast.Compare,ast.BoolOp,ast.Lambda,ast.JoinedStr)):return 'ok'
    if isinstance(n,ast.UnaryOp):return 'bool' if isinstance(n.op,ast.Not) else f(n.operand)
    if isinstance(n,ast.BinOp):
        a,b=f(n.left),f(n.right)
        if isinstance(n.op,ast.Mod) and a in('str','String'):return 'String'
        return None if a is None or b is None else ('Vector2' if 'Vector2' in(a,b) else a if a!='int' else b)
    if isinstance(n,ast.IfExp):a,b=f(n.body),f(n.orelse);return None if a is None or b is None else a
    if isinstance(n,ast.Name):return env.get(n.id,'ok')
    if isinstance(n,ast.Subscript):
        v=f(n.value);return {'PackedVector2Array':'Vector2','PackedFloat32Array':'float','PackedInt32Array':'int','PackedColorArray':'Color','PackedByteArray':'int','String':'String','const':'ok'}.get(v)
    if isinstance(n,ast.Attribute):
        if isinstance(n.value,ast.Name) and n.value.id=='CLS':return sc.kt.get(n.attr,'const')
        if isinstance(n.value,ast.Name) and n.value.id=='self':return sc.mt.get(n.attr,'ok')
        v=f(n.value)
        if v is None:return None
        if v in('Dictionary','Array'):return None
        if v=='const':return 'ok'
        if n.attr in VEC and v in('Vector2','Vector3','Color','Rect2','Vector2i'):return VEC[n.attr]
        return 'ok'
    if isinstance(n,ast.Call):
        g=n.func
        if isinstance(g,ast.Name):
            return None if g.id in VAR else {'Vector2':'Vector2','Color':'Color','int':'int','float':'float'}.get(g.id,'float' if g.id in L.ENV else 'ok')
        if isinstance(g,ast.Attribute):
            if isinstance(g.value,ast.Name) and g.value.id in('CLS','self'):
                t=ALLF.get(sc.name,{}).get(g.attr,'ok');return t
            if isinstance(g.value,ast.Attribute) and isinstance(g.value.value,ast.Name) and g.value.value.id=='CLS':   # another script's function
                fn=re.sub(r'(?<!^)(?=[A-Z])','_',g.value.attr).lower();return ALLF[fn].get(g.attr,'ok') if fn in ALLF else 'ok'
            v=f(g.value)
            if v is None:return None
            if g.attr in UNT and v not in('Vector2','Color'):return None
            return {'filter':'Array','map':'Array','duplicate':v,'size':'int','lerp':v,'normalized':v,'rotated':v,'orthogonal':v}.get(g.attr,'ok')
    return 'ok'
bad=0
for p in sorted(glob.glob(R+'*.gd')):
    nm=os.path.basename(p);d=subprocess.run(['git','-C',R,'diff','-U0',base,'--',nm],capture_output=True,text=True).stdout;new=set()
    for m in re.finditer(r'^@@ .*\+(\d+)(?:,(\d+))? @@',d,re.M):new|=set(range(int(m[1]),int(m[1])+int(m[2] or 1)))
    sc=gdc.Script(p,w)
    for q in [sc]+sc.inner:
        if q is not sc:q.outer=sc
        q.scope();q.mt={};q.kt={}
        for n,i,st,ln in q.vars:
            t=i[0]
            if t is None and i[1]:t='ok' if re.search(r'\bvar\s+%s\s*:='%n,open(p).read()) else None
            (q.kt if st else q.mt)[n]=t if t not in('Variant',) else None
        for fnm,ps,st,B,ln in q.funcs:
            loc=q.locals_(ps,B);env={}
            src=open(p).read().split('\n')
            sig=re.search(r'func %s\((.*)$'%re.escape(fnm),src[ln-1]);
            for a,df in ps:
                m=re.search(r'\b%s\s*:\s*([A-Za-z]\w*)'%a,sig[1]);env[q.py(a)]=m[1] if m else ('float' if re.search(r'\b%s\s*:='%a,sig[1]) else None)
            for ind,l,t in B:
                ws=[x[1] for x in t]
                for i,x in enumerate(ws):
                    if x=='for' and (i==0 or ws[i-1]==':') and 'in' in ws:
                        j=ws.index('in');v=q.py(ws[i+1]);e=t[j+1:]
                        c=max(k for k,y in enumerate(ws) if y==':') if ws[-1]==':' else ws.index(':',j)
                        try:ty=infer(ast.parse('('+q.expr(t[j+1:c],loc)+')',mode='eval').body,env,q)
                        except Exception:ty='?'
                        env[v]=(ws[i+3] if ws[i+2]==':' else 'int' if ty in('int',) or re.match(r'^\d+$',ws[j+1]) or ws[j+1] in('range',) else {'PackedVector2Array':'Vector2','PackedFloat32Array':'float'}.get(ty,None if ty not in('float',) else 'int'))
                    if x=='var' and (i==0 or ws[i-1]==':'):
                        ty,e=q.init(t[i+1:]);v=q.py(ws[i+1])
                        if ty:env[v]=ty if ty!='Variant' else None;continue
                        if e is None:env[v]=None;continue
                        try:ty=infer(ast.parse('('+q.expr(e,loc)+')',mode='eval').body,env,q)
                        except SyntaxError:ty='ok'
                        if ':=' in ws[i:i+3]:
                            if ty is None and l in new:print(f'{nm}:{l}: '+src[l-1].strip()[:150]);bad+=1
                            env[v]=ty or 'ok'
                        else:env[v]=None
print('untyped :=',bad)
