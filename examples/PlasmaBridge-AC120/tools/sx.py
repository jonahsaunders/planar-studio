"""Tiny S-expression reader/writer for KiCad files."""
class Q(str): pass            # quoted string
def parse(s):
    i=0;n=len(s);st=[[]]
    while i<n:
        c=s[i]
        if c in ' \t\r\n': i+=1
        elif c=='(': st.append([]);i+=1
        elif c==')': x=st.pop();st[-1].append(x);i+=1
        elif c=='"':
            j=i+1;b=[]
            while s[j]!='"':
                if s[j]=='\\': b.append({'n':'\n'}.get(s[j+1],s[j+1]));j+=2
                else: b.append(s[j]);j+=1
            st[-1].append(Q(''.join(b)));i=j+1
        else:
            j=i
            while j<n and s[j] not in ' \t\r\n()"': j+=1
            st[-1].append(s[i:j]);i=j
    return st[0][0]
def q(t): return '"'+str(t).replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
def dump(x,ind=0):
    if isinstance(x,Q): return q(x)
    if not isinstance(x,list): return str(x)
    flat='('+' '.join(dump(a) for a in x)+')'
    if len(flat)<110 or not any(isinstance(a,list) for a in x): return flat
    out='(';first=True;p='\n'+'\t'*(ind+1)
    for a in x:
        if isinstance(a,list): out+=p+dump(a,ind+1)
        else: out+=('' if first else ' ')+dump(a)
        first=False
    return out+'\n'+'\t'*ind+')'
def find(x,k): return [a for a in x if isinstance(a,list) and a and a[0]==k]
def one(x,k):
    r=find(x,k);return r[0] if r else None
