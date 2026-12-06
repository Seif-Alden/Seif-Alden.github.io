import struct, zlib, hashlib, sys
sha=lambda b: hashlib.sha256(b).digest()
def parse(b):
    assert struct.unpack('>I',b[:4])[0]==0x7F434E54
    n=struct.unpack_from('>I',b,0x10)[0]; sc=struct.unpack_from('>H',b,0x14)[0]; to=struct.unpack_from('>I',b,0x18)[0]
    bo=struct.unpack_from('>I',b,0x24)[0]; bs=struct.unpack_from('>I',b,0x2C)[0]
    es=[]
    for i in range(n):
        id_,no,f1,f2,off,size=struct.unpack_from('>IIIIII',b,to+32*i); es.append(dict(i=i,id=id_,no=no,f1=f1,off=off,size=size))
    nt=[e for e in es if e['id']==0x200][0]; dg=[e for e in es if e['id']==1][0]
    for e in es:
        s=nt['off']+e['no']; t=s
        while b[t]: t+=1
        e['name']=b[s:t].decode() if e['no'] else ''
    return dict(n=n,sc=sc,to=to,bo=bo,bs=bs,es=es,nt=nt,dg=dg)
def checks(b,k):
    r={}
    dg=k['dg']; dt=b[dg['off']:dg['off']+dg['size']]
    for e in k['es']:
        if e['id']==1: continue
        sz=((e['size']+15)&~15) if e['f1']&0x80000000 else e['size']
        r['entry %#x'%e['id']]=sha(b[e['off']:e['off']+sz])==dt[e['i']*32:e['i']*32+32]
    bo,bs,to,sc=k['bo'],k['bs'],k['to'],k['sc']
    r['h100']=sha(b[bo:dg['off']+dg['size']])==b[0x100:0x120]
    r['h120']=sha(b[bo:to+sc*32])==b[0x120:0x140]
    r['h140']=sha(b[dg['off']:dg['off']+dg['size']])==b[0x140:0x160]
    r['h160']=sha(b[bo:bo+bs])==b[0x160:0x180]
    r['hfe0']=sha(b[0:0xfe0])==b[0xfe0:0x1000]
    from pkgsig import hdr_sig; r['hsig']=hdr_sig(b[0:0x1000])==b[0x1000:0x1100]
    return r
def png_ok(d):
    assert d[:8]==b'\x89PNG\r\n\x1a\n'
    p=8; idat=b''; w=h=None
    while p<len(d):
        l=struct.unpack('>I',d[p:p+4])[0]; t=d[p+4:p+8]; body=d[p+8:p+8+l]; crc=struct.unpack('>I',d[p+8+l:p+12+l])[0]
        assert zlib.crc32(t+body)&0xffffffff==crc,'bad crc '+t.decode()
        if t==b'IHDR': w,h=struct.unpack('>II',body[:8]); assert body[9]==2,'PNG لازم يكون RGB 24-bit بس'; bpp=3
        if t==b'IDAT': idat+=body
        p+=12+l
    raw=zlib.decompress(idat); assert len(raw)==h*(w*bpp+1)
    return w,h
def main(orig,out,expect_bad=()):
    A=open(orig,'rb').read(); B=open(out,'rb').read()
    ok=True
    def rep(c,m):
        nonlocal ok; print(('PASS ' if c else 'FAIL ')+m); ok&=bool(c)
    rep(len(A)==len(B),'size identical %d'%len(B))
    ka,kb=parse(A),parse(B)
    ca,cb=checks(A,ka),checks(B,kb)
    badA={k for k,v in ca.items() if not v}; badB={k for k,v in cb.items() if not v}
    rep(badB==badA,'bad-hash set unchanged by edit (orig %s -> out %s)'%(sorted(badA),sorted(badB)))
    L=ka['bo']+ka['bs']
    rep(A[L:]==B[L:],'tail after body (game data) byte-identical')
    # which entries differ
    diffs={}
    for e in ka['es']:
        if A[e['off']:e['off']+e['size']]!=B[e['off']:e['off']+e['size']]: diffs[e['name'] or hex(e['id'])]=1
    print('entries changed:',sorted(diffs))
    exp={'0x1','param.sfo','icon0.png','pic0.png','pic1.png','icon0.dds','pic0.dds','pic1.dds'}
    rep(set(diffs)<=exp|{''} and 'npbind.dat' not in diffs,'only expected entries changed')
    for e in kb['es']:
        if e['name'].endswith('.png') and e['name']!='':
            print(' ',e['name'],png_ok(B[e['off']:e['off']+e['size']]))
    sf=[e for e in kb['es'] if e['name']=='param.sfo'][0]
    print(' sfo has new title:', 'عنوان جديد'.encode() in B[sf['off']:sf['off']+sf['size']])
    return ok
if __name__=='__main__': sys.exit(0 if main(sys.argv[1],sys.argv[2]) else 1)
