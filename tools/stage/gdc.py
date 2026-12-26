"""GDScript to Python, for the way this game is written."""
import re,ast,os,types,keyword
import gdlib as L
TOK=re.compile(r'(?P<S>"""[\s\S]*?"""|[&^]?"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|(?P<C>#[^\n]*)|(?P<N>0x[0-9a-fA-F]+|\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?|\.\d+)|(?P<I>[A-Za-z_]\w*|\$[A-Za-z_"/]+|@\w+)|(?P<O>:=|->|\*\*=?|<<|>>|[=!<>+\-*/%&|^]=|&&|\|\||\.\.|[-+*/%=<>!&|^~()\[\]{},.:;\\])|(?P<L>\n)|(?P<W>[ \t]+)')
PYK=set(keyword.kwlist)-{'and','or','not','in','if','else','elif','for','while','return','break','continue','pass','is','match','class','True','False','None','as'}
def lines(src):
    """[(indent, line number, tokens)] by logical line"""
    out=[];i=0;ln=1;cur=[];dep=0;ind=0;start=True;bol=1
    while i<len(src):
        m=TOK.match(src,i)
        if not m:raise SyntaxError(f'line {ln}: {src[i:i+20]!r}')
        k,t=m.lastgroup,m[0];i=m.end()
        if start and not cur and k!='L':
            if k=='W':ind=t.count('\t');continue
        if k=='C' or k=='W':
            start=False if k=='C' else start;continue
        if k=='L':
            ln+=1
            if dep==0 and cur and cur[-1][1]!='\\':out.append((ind,bol,cur));cur=[];ind=0
            elif cur and cur[-1][1]=='\\':cur.pop();continue
            if not cur:ind=0;start=True
            continue
        if not cur:bol=ln
        if k=='S':ln+=t.count('\n');t=t.lstrip('&^')
        if t in '([{' and k=='O':dep+=1
        if t in ')]}' and k=='O':dep-=1
        cur.append((k,t))
    if cur:out.append((ind,bol,cur))
    return out
def skip_type(t,i):
    """past a type starting at i"""
    i+=1
    while i<len(t) and t[i][1]=='.':i+=2
    if i<len(t) and t[i][1]=='[':
        d=0
        while True:
            d+=(t[i][1]=='[')-(t[i][1]==']');i+=1
            if d==0:break
    return i
ZERO={'float':'0.0','int':'0','bool':'False','String':'""','Vector2':'Vector2()','Vector2i':'Vector2i()','Array':'A()','Dictionary':'D()','Color':'Color(0,0,0)','PackedVector2Array':'A()','PackedFloat32Array':'A()','PackedInt32Array':'A()','PackedColorArray':'A()','PackedStringArray':'A()','Rect2':'Rect2()'}
def params(t):
    """[(name, default tokens)] of tokens between the brackets"""
    out=[];i=0
    while i<len(t):
        nm=t[i][1];i+=1;df=None
        if i<len(t) and t[i][1]==':':i=skip_type(t,i+1)
        if i<len(t) and t[i][1] in('=',':='):
            j=i+1;d=0
            while j<len(t) and not(d==0 and t[j][1]==','):d+=(t[j][1] in '([{')-(t[j][1] in ')]}');j+=1
            df=t[i+1:j];i=j
        out.append((nm,df));i+=1
    return out
def close(t,i):
    d=0
    while True:
        d+=(t[i][0]=='O' and t[i][1] in '([{')-(t[i][0]=='O' and t[i][1] in ')]}')
        if d==0:return i
        i+=1
class Fix(ast.NodeTransformer):
    VAL={'x','y','z','r','g','b','a','size','position','origin'}
    def c(s,f,*a):return ast.Call(ast.Name(f,ast.Load()),list(a),[])
    def visit_BinOp(s,n):
        s.generic_visit(n)
        if isinstance(n.op,ast.Div):return s.c('_div',n.left,n.right)
        if isinstance(n.op,ast.Mod):return s.c('_mod',n.left,n.right)
        return n
    def visit_List(s,n):
        s.generic_visit(n);return s.c('A',n) if isinstance(n.ctx,ast.Load) else n
    def visit_Dict(s,n):s.generic_visit(n);return s.c('D',n)
    def visit_For(s,n):s.generic_visit(n);n.iter=s.c('_it',n.iter);return n
    def visit_Call(s,n):
        if isinstance(n.func,ast.Attribute) and n.func.attr in L.STRM:
            return s.c('_sm',s.visit(n.func.value),ast.Constant(n.func.attr),*[s.visit(a) for a in n.args])
        if isinstance(n.func,ast.Attribute):n.func.value=s.visit(n.func.value);n.args=[s.visit(a) for a in n.args];return n
        s.generic_visit(n);return n
    def visit_Attribute(s,n):
        s.generic_visit(n)
        if isinstance(n.ctx,ast.Load) and n.attr in L.COLL:return s.c('_ga',n.value,ast.Constant(n.attr))
        return n
    def st(s,o):
        import copy;o=copy.deepcopy(o)
        for q in ast.walk(o):
            if hasattr(q,'ctx'):q.ctx=ast.Load()
        return o
    def put(s,tg,val):
        """an assignment to tg, writing a changed Vector2 back to where it came from"""
        if isinstance(tg,ast.Attribute) and tg.attr in s.VAL and not(isinstance(tg.value,ast.Name) and tg.value.id=='self'):
            o=s.visit(s.st(tg.value));new=s.c('_setw',o,ast.Constant(tg.attr),val)
            t=tg.value
            if isinstance(t,ast.Call):return ast.Expr(new)
            return s.put(t,new) if isinstance(t,ast.Attribute) else ast.Assign([s.tgt(t)],new)
        return ast.Assign([s.tgt(tg)],val)
    def tgt(s,t):
        import copy;t=copy.deepcopy(t);t.ctx=ast.Store()
        if isinstance(t,ast.Subscript):t.value=s.visit(s.st(t.value));t.slice=s.visit(s.st(t.slice))
        if isinstance(t,ast.Attribute):t.value=s.visit(s.st(t.value))
        return t
    def visit_Assign(s,n):return s.put(n.targets[0],s.visit(n.value))
    def visit_AugAssign(s,n):return s.put(n.target,s.visit(ast.BinOp(s.st(n.target),n.op,n.value)))
class Script:
    def __init__(sc,path,world):
        sc.path=path;sc.name=os.path.basename(path)[:-3];sc.world=world;src=open(path).read();sc.L=lines(src);sc.bad={}
        sc.parse()
    def parse(sc):
        sc.consts=[];sc.vars=[];sc.funcs=[];sc.inner=[];sc.enums=[];sc.ext='RefCounted';i=0;LN=sc.L
        while i<len(LN):
            ind,ln,t=LN[i];w=[x[1] for x in t]
            while w[0].startswith('@'):
                t=t[1:];w=w[1:]
                if w and w[0]=='(':k=close(t,0);t=t[k+1:];w=w[k+1:]
            j=i+1
            while j<len(LN) and LN[j][0]>ind:j+=1
            if w[0]=='extends':sc.ext=w[1]
            elif w[0]=='enum':
                nm=w[1] if w[1]!='{' else None;b=w[w.index('{')+1:-1];vals=[];n=0;k=0
                while k<len(b):
                    if b[k]==',':k+=1;continue
                    if k+1<len(b) and b[k+1]=='=':n=int(b[k+2]);vals.append((b[k],n));k+=3
                    else:vals.append((b[k],n));k+=1
                    n+=1
                sc.enums.append((nm,vals))
            elif w[0]=='const':sc.consts.append((w[1],sc.init(t[1:])[1],ln))
            elif w[0]=='var':sc.vars.append((w[1],sc.init(t[1:]),False,ln))
            elif w[0]=='static' and w[1]=='var':sc.vars.append((w[2],sc.init(t[2:]),True,ln))
            elif w[0] in('func','static'):
                st=w[0]=='static';t2=t[2:] if st else t[1:];nm=t2[0][1];k=close(t2,1);sc.funcs.append((nm,params(t2[2:k]),st,sc.body(t2[k+1:],LN[i+1:j]),ln))
            elif w[0]=='class':
                q=object.__new__(Script);q.path=sc.path;q.name=w[1];q.world=sc.world;q.bad=sc.bad;q.L=[(a-1,b,c) for a,b,c in LN[i+1:j]];q.parse();sc.inner.append(q)
            elif w[0] in('signal','class_name'):pass
            else:raise SyntaxError(f'{sc.name}:{ln} {w[:6]}')
            i=j
    def init(sc,t):
        """(type, tokens) of `NAME [: T] [= e]`"""
        i=1;ty=None
        if t[-1][1]==':':t=t[:-1]        # (a setter follows: they only ask for a redraw)
        if i<len(t) and t[i][1]==':':ty=t[i+1][1];i=skip_type(t,i+1)
        return (ty,t[i+1:] if i<len(t) and t[i][1] in('=',':=') else None)
    def body(sc,rest,L_):
        i=next((k for k,x in enumerate(rest) if x[1]==':'),-1);r=rest[i+1:];return ([(1,L_[0][1] if L_ else 0,r)] if r else [])+L_
    # --- names
    def scope(sc):
        sc.M={v[0] for v in sc.vars if not v[2]}|{f[0] for f in sc.funcs if not f[2]};sc.C={v[0] for v in sc.vars if v[2]}|{c[0] for c in sc.consts}|{f[0] for f in sc.funcs if f[2]}|{q.name for q in sc.inner}|{e[0] for e in sc.enums if e[0]}|{n for e in sc.enums if not e[0] for n,_ in e[1]}
        sc.N=(L.NODE_NAMES|L.DRAWS) if sc.ext in('Node2D','Control') else set()
    def expr(sc,t,loc):
        """tokens to Python source"""
        out=[];i=0;n=len(t)
        while i<n:
            k,x=t[i];pv=t[i-1][1] if i else ''
            if k=='I':
                if x=='func' and t[i+1][1]=='(':
                    e=close(t,i+1);ps=params(t[i+2:e]);j=e+1
                    if t[j][1]=='->':j=skip_type(t,j+1)
                    j+=1;d=0;b=j
                    while j<n:
                        if t[j][1] in ')]}' and d==0:break
                        if t[j][1]==',' and d==0:break
                        d+=(t[j][1] in '([{')-(t[j][1] in ')]}');j+=1
                    bt=t[b:j]
                    if bt[0][1]=='return':bt=bt[1:]
                    if bt[0][1]=='pass':bt=[('I','null')]
                    out.append('(lambda '+','.join(sc.py(p) for p,_ in ps)+': '+sc.expr(bt,loc|{p for p,_ in ps})+')');i=j;continue
                if x=='as' and pv!='.':i=skip_type(t,i+1);continue
                if pv=='.':out.append(x+'_k' if x in PYK or x in('in','is','as','not','or','and','if','pass','class') else x)
                elif x in('true','false','null'):out.append({'true':'True','false':'False','null':'None'}[x])
                elif x in('and','or','not','in','if','else','is'):out.append(x)
                elif x=='self':out.append('self')
                elif x in('preload','load'):out.append('_load')
                elif x=='new' and x not in loc:out.append('CLS.new')
                elif x in loc:out.append(sc.py(x))
                elif x in sc.M:out.append('self.'+x)
                elif x in sc.C:out.append('CLS.'+x)
                elif x in sc.N:out.append('self.'+x)
                elif getattr(sc,'outer',None) and x in sc.outer.C:out.append('OUT.'+x)
                else:out.append(sc.py(x))
            elif k=='O':out.append({'&&':'and','||':'or','!':'not'}.get(x,x))
            elif k=='N':out.append(x if x.startswith('0x') else re.sub(r'^0+(?=\d)','',x.replace('_','')))
            else:out.append(x)
            i+=1
        return ' '.join(out).replace(' . ','.')
    def py(sc,x):return x+'_k' if x in PYK or x in('match','type','A','D') else x
    def locals_(sc,ps,B):
        loc={p for p,_ in ps}
        for _,_,t in B:
            for i,(k,x) in enumerate(t):
                if x in('var','for','const') and k=='I' and i+1<len(t) and (i==0 or t[i-1][1]==':'):loc.add(t[i+1][1])
        return loc
    def stmts(sc,B,loc,base):
        out=[];ms=[]
        def emit(ind,t):
            w=[x[1] for x in t];p='    '*ind
            while ms and ind<=ms[-1]:ms.pop()
            def colon():
                d=0
                for i,x in enumerate(t):
                    if x[0]!='O':continue
                    if x[1]==':' and d==0:return i
                    d+=(x[1] in '([{')-(x[1] in ')]}')
                raise SyntaxError('no colon '+' '.join(w))
            if ms and ind==ms[-1]+1:
                c=colon();q=t[:c];alts=[[]];d=0
                for x in q:
                    if x[1]==',' and d==0:alts.append([]);continue
                    d+=(x[1] in '([{')-(x[1] in ')]}');alts[-1].append(x)
                pat=[]
                for a in alts:
                    if a[0][1]=='_':pat.append('_')
                    elif a[0][0] in('S','N') or a[0][1]=='-':pat.append(' '.join(x[1] for x in a))
                    else:
                        e=sc.expr(a,loc);pat.append(e if '.' in e else 'GG.'+e)
                out.append(p+'case '+' | '.join(pat)+':')
                if t[c+1:]:emit(ind+1,t[c+1:])
                return
            h=w[0]
            if h in('var','const'):
                ty,e=sc.init(t[1:]);out.append(p+sc.py(w[1])+' = '+(('_ty("%s",'%ty+sc.expr(e,loc)+')' if ty in('float','int','Vector2','bool') else sc.expr(e,loc)) if e is not None else ZERO.get(ty,'None')));return
            if h=='match':
                c=colon();out.append(p+'match '+sc.expr(t[1:c],loc)+':');ms.append(ind);return
            if h=='for':
                i=w.index('in');c=colon()
                if w[2]==':':c=[k for k,x in enumerate(t) if x[1]==':'];i=w.index('in');q=[];d=0;c=next(k for k in range(i,len(t)) if t[k][1]==':' and sum((x[1] in '([{')-(x[1] in ')]}') for x in t[i:k])==0)
                out.append(p+'for '+sc.py(w[1])+' in '+sc.expr(t[i+1:c],loc)+':')
                if t[c+1:]:emit(ind+1,t[c+1:])
                return
            if h in('if','elif','while','else'):
                c=colon();out.append(p+h+' '+sc.expr(t[1:c],loc)+':')
                if t[c+1:]:emit(ind+1,t[c+1:])
                return
            if h=='return':out.append(p+'return '+sc.expr(t[1:],loc));return
            if h=='await':out.append(p+'pass');return
            out.append(p+sc.expr(t,loc))
        for ind,ln,t in B:emit(ind-base+1,t)
        return out
    def build(sc):
        sc.scope();g=dict(L.ENV);sc.g=g;g['GG']=types.SimpleNamespace(**{k:v for k,v in L.ENV.items() if k.isidentifier()});g['_load']=sc.world.load;g['_ty']=_ty
        base={'Node2D':L.Node,'Control':L.Node}.get(sc.ext,L.RefCounted);ns={'__init__':_init,'_sc':sc};CLS=type(sc.name,(base,),ns);sc.cls=CLS;g['CLS']=CLS
        if getattr(sc,'outer',None):g['OUT']=sc.outer.cls
        CLS.new=staticmethod(lambda *a:CLS(*a))
        for q in sc.inner:q.outer=sc;q.build();setattr(CLS,q.name,q.cls)
        for nm,vals in sc.enums:
            if nm:setattr(CLS,nm,types.SimpleNamespace(**dict(vals)))
            else:
                for a,b in vals:setattr(CLS,a,b)
        for f in sc.funcs:sc.fn(f)
        sc.todo=[(n,sc.expr(t,set()),ln) for n,t,ln in sc.consts]+[(n,sc.expr(i[1],set()) if i[1] else ZERO.get(i[0],'None'),ln) for n,i,st,ln in sc.vars if st]
        sc.vinit=[(n,sc.comp(sc.expr(i[1],set()) if i[1] else ZERO.get(i[0],'None'),ln),i[0]) for n,i,st,ln in sc.vars if not st]
        for _ in range(12):
            left=[]
            for n,e,ln in sc.todo:
                try:setattr(CLS,n,eval(sc.comp(e,ln),g))
                except AttributeError as x:left.append((n,e,ln));err=x
            sc.todo=left
            if not left:break
        if sc.todo:raise RuntimeError(f'{sc.name}: consts {sc.todo[:2]} {err}')
    def comp(sc,e,ln):
        a=Fix().visit(ast.parse('('+e+')',mode='eval'));ast.fix_missing_locations(a);return compile(a,sc.name+'.gd:%d'%ln,'eval')
    def fn(sc,f):
        nm,ps,st,B,ln=f
        try:
            loc=sc.locals_(ps,B);base=min((b[0] for b in B),default=1);src='def %s(%s):\n'%(sc.py(nm),','.join(([] if st else ['self'])+[sc.py(p)+('='+sc.expr(d,set()) if d else '') for p,d in ps]))
            ls=sc.stmts(B,loc,base)
            if not ls:ls=['    pass']
            m=ast.parse(src+'\n'.join(ls));Fix().visit(m);ast.fix_missing_locations(m)
            exec(compile(m,sc.name+'.gd:'+nm,'exec'),sc.g);fnc=sc.g.pop(sc.py(nm));setattr(sc.cls,nm,staticmethod(fnc) if st else fnc)
        except (SyntaxError,ValueError,KeyError,StopIteration) as e:
            sc.bad[sc.name+'.'+nm]=str(e)
            def stub(*a,_n=sc.name+'.'+nm,_e=str(e)):raise NotImplementedError(f'{_n}: {_e}')
            setattr(sc.cls,nm,staticmethod(stub) if st else stub)
def _ty(t,v):
    if v is None:raise TypeError(f'null assigned to {t}')
    if t=='float':
        if isinstance(v,(int,float)):return float(v)
        raise TypeError(f'{type(v).__name__} assigned to a float')
    if t=='int':
        if isinstance(v,(int,float)):return int(v)
        raise TypeError(f'{type(v).__name__} assigned to an int')
    if t=='Vector2' and not isinstance(v,L.V2):raise TypeError(f'{type(v).__name__} assigned to a Vector2')
    return v
def _init(self,*a):
    sc=type(self)._sc
    if isinstance(self,L.Node):L.Node.__init__(self)
    g=dict(sc.g)
    g['self']=self
    for n,c,ty in sc.vinit:
        v=eval(c,g);object.__setattr__(self,n,_ty(ty,v) if ty in('float','int') else v)
    if hasattr(type(self),'_init'):self._init(*a)
class Tex:
    def __init__(s,p):s.path=p
    def get_size(s):
        import gdview;i=gdview.img(s.path);return L.V2(i.shape[1],i.shape[0])
class World:
    def __init__(w,root,over={}):w.root=root;w.S={};w.over=over
    def load(w,p):
        if p.endswith('.gd'):return w.script(os.path.basename(p)[:-3])
        return Tex(p.replace('res://',w.root))
    def script(w,n):
        if n in w.over:return w.over[n]
        if n not in w.S:
            path=next(p for p in(w.root+n+'.gd',w.root+'assets/buildings/'+n+'.gd',w.root+'assets/units/'+n+'.gd') if os.path.exists(p));sc=Script(path,w);w.S[n]=sc;sc.build()
        return w.S[n].cls
