import struct,sys
def parse(path):
    d=open(path,'rb').read()
    magic,ver,kt,dt,n=struct.unpack('<4sIIII',d[:20]); out={}
    for i in range(n):
        ko,fmt,ln,mx,do=struct.unpack('<HHIII',d[20+16*i:36+16*i])
        k=d[kt+ko:d.index(b'\0',kt+ko)].decode()
        v=d[dt+do:dt+do+ln]
        out[k]= v.rstrip(b'\0').decode('utf-8','replace') if fmt in (0x204,0x004) else (struct.unpack('<I',v)[0] if fmt==0x404 else v)
    return out
if __name__=='__main__':
    for k,v in parse(sys.argv[1]).items(): print(k, repr(v)[:120])
