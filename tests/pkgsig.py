# توقيع هيدر الـPKG @0x1000 — تنفيذ مستقل بالبايثون (للاختبارات بس)، بيتقارن بتنفيذ الأداة نفسها
import hashlib
MOD=bytes.fromhex("d212fc335f6ddb831609628b0356273782d477853529392d526b8c4c8cfb06c1845be7d4f7bcd24e6245cd2abbd77776453655273fb3f5f98eda4befaa59aeb39bea5498d206326a58312ae0d44f90b50a7decf43a9c52672d99318e0c43e682fe0746e12e50d41f2d2f7ed908ba06b3bf2e203f4e3ffe44ffaa50435791699449158282e40f4c8d9d2cc95b1d64bf888bd4c594e76547841ee57910fb989347b97d8512a640982cf792bc951932ede890560d65c1aa78c62e54fd5f54a1f67ee5e05f61c120b4b9b4330870e4df8956ed012946775f8cb8a9f51e2eb3b9bfe009b78d28d4a6c3b81e1f07ebb4120b95b88530fddc3913d07cdc8fedf9c9a3c1")
M32=0xffffffff
class MT:
    def __init__(s,seed):
        s.mt=[0]*624; s.mt[0]=0x12BD6AA
        for i in range(1,624): s.mt[i]=(i+0x6C078965*(s.mt[i-1]^(s.mt[i-1]>>30)))&M32
        s.mti=624; si,sd=1,0
        for _ in range(max(624,len(seed))):
            s.mt[si]=(((s.mt[si]^(((s.mt[si-1]^(s.mt[si-1]>>30))*0x19660D)&M32))+seed[sd]+sd))&M32
            si+=1; sd+=1
            if si>=624: s.mt[0]=s.mt[623]; si=1
            if sd>=len(seed): sd=0
        for _ in range(623):
            s.mt[si]=(((s.mt[si]^(((s.mt[si-1]^(s.mt[si-1]>>30))*0x5D588B65)&M32))-si))&M32
            si+=1
            if si>=624: s.mt[0]=s.mt[623]; si=1
        s.mt[0]=1<<31
    def u32(s):
        mt=s.mt
        if s.mti>=624:
            for k in range(227):
                y=(mt[k]&0x80000000)|(mt[k+1]&0x7fffffff); mt[k]=mt[k+397]^(y>>1)^(0x9908b0df if y&1 else 0)
            for k in range(227,623):
                y=(mt[k]&0x80000000)|(mt[k+1]&0x7fffffff); mt[k]=mt[k-227]^(y>>1)^(0x9908b0df if y&1 else 0)
            y=(mt[623]&0x80000000)|(mt[0]&0x7fffffff); mt[623]=mt[396]^(y>>1)^(0x9908b0df if y&1 else 0); s.mti=0
        y=mt[s.mti]; s.mti+=1
        y^=(y>>11); y^=(y<<7)&0x9d2c5680; y^=(y<<15)&0xefc60000; y^=(y>>18); return y&M32
def hdr_sig(header0x1000):
    h=hashlib.sha256(header0x1000).digest()
    fh=hashlib.sha256(hashlib.sha256(MOD+h).digest()).digest()
    mt=MT([int.from_bytes(fh[i:i+4],'big') for i in range(0,32,4)]); pad=bytearray(256); pad[1]=2; pad[224:]=h; k=2
    while k<223:
        b=b''.join(mt.u32().to_bytes(4,'big') for _ in range(12))
        for r in hashlib.sha256(b).digest():
            if k>=223: break
            if r: pad[k]=r; k+=1
    return pow(int.from_bytes(pad,'big'),65537,int.from_bytes(MOD,'big')).to_bytes(256,'big')
