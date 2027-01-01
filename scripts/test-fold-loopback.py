"""One loopback-only panel. Real route additions followed by a verified fold."""
from pathlib import Path
import ipaddress, runpy, subprocess, shutil, tempfile, threading
from http.server import HTTPServer
ROOT = Path(__file__).resolve().parents[1]
Panel=runpy.run_path(str(ROOT/'scripts/test-rci-loopback.py'),run_name='fixture')['Panel']
worker=r'''
namespace cascade
test "fold loopback engine accumulates receipts from two additions then saves" {
    provide {std.sys.Host} {
        let home=std.test.TempDir.new()?
        defer home.close_quiet()
        let controls=std.sync.Channel.new<AuthControl>(0u64)
        let replies=std.sync.Channel.new<AuthResult>(0u64)
        let term=RciSession {target:WebTarget {address:"192.168.44.1",realm:"Keenetic Alpha",generation:7u64,port:80u16},source:"127.0.0.1",cookie:"sid=verified",pin:"fixture"}
        let s=Snapshot {}
        assert refresh_audit(mut term,mut s,7u64,controls)==.None
        assert safe_scan(s)
        for i in 1u64..3u64 {
            let subnet=if i==1u64 {"93.184.216.0/25"} else {"93.184.216.128/25"}
            let d=SetupDraft {base:s.stamp,commit:"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",packs:[ServicePack {id:"x",name:"Test",scope:"",popular:false,ranges:[subnet]}]}
            let c=AuthControl {id:7u64,serial:i,accept:true,apply:true,digest:s.stamp,target:"Wireguard1"}
            let result=execute_routes(mut term,mut s,c,d,.Remembered,replies,controls)
            assert result.swap==.Applied && s.proof.fold.owned.len()==i
        }
        assert refresh_audit(mut term,mut s,7u64,controls)==.None && s.proof.fold.plan.add.len()==1u64
        let c=AuthControl {id:7u64,accept:true,apply:true,auditSerial:1u64,target:"Wireguard1",digest:s.stamp}
        let result=execute_repairs(mut term,mut s,c,.Remembered,replies,controls,home.path())
        assert result.step==.Applied && s.routes==6u64
        rci_close(move term)
        std.sync.Channel.release(move replies)
        std.sync.Channel.release(move controls)
    }
}
'''
dns=['1.1.1.1','1.0.0.1','8.8.8.8','8.8.4.4','9.9.9.9']
class Local(Panel):
    def dispatch(self,body):
        s=self.server
        assert self.headers.get('Cookie')=='sid=verified'
        if self.path=='/rci/show/ip/name-server':return self.reply(dict(server=[dict(address=x) for x in dns]))
        if self.path in ['/rci/show/running-config','/ci/startup-config.txt']:
            live=self.path.startswith('/rci')
            lines=['! $$$ Model: Alpha','! $$$ Version: 5.2','interface Wireguard1','    up']
            for x in dns:lines.extend(['ip name-server '+x,'ip route '+x+' Wireguard1 auto'])
            lines+=(s.routes if live else s.saved)+['!']
            return self.reply(dict(message=lines) if live else '\r\n'.join(lines)+'\r\n')
        if self.path=='/rci/show/ip/route':
            nets=[str(ipaddress.ip_network('/'.join(r.split()[2:4]))) for r in s.routes]
            return self.reply([dict(destination='0.0.0.0/0',gateway='192.0.2.1',interface='ISP',flags='UG',metric=10)]+[dict(destination=n,gateway='0.0.0.0',interface='Wireguard1',flags='U',metric=1000) for n in nets+[x+'/32' for x in dns]])
        if self.path in ['/rci/','/rci/parse']:
            commands=[x['parse'] for x in body] if isinstance(body,list) else [body]
            for c in commands:
                if c.startswith('no '):assert 'ip route 93.184.216.0 255.255.255.0 Wireguard1 auto reject' in s.routes
                s.calls_log.append(c)
        return super().dispatch(body)
with HTTPServer(('127.0.0.1',0),Local) as server,tempfile.TemporaryDirectory() as d:
    server.refusals=server.flashed=False
    server.round=server.calls=1
    server.batches=[]
    server.routes,server.saved,server.adds,server.undos,server.commits,server.calls_log=[],[],[],[],[],[]
    dst=Path(d)
    for file in [ROOT/'package.blood', *(ROOT/'src').rglob('*.blood'),ROOT/'package.lock']:shutil.copyfile(file,dst/file.name)
    (dst/'assets').mkdir()
    shutil.copyfile(ROOT/'assets/cascade.ico',dst/'assets/cascade.ico')
    (dst/'packaging').mkdir()
    for f in [*(ROOT/'packaging').glob('documents*'), ROOT/'packaging/codec.c']:shutil.copyfile(f,dst/'packaging'/f.name)
    for file,name,binding in [('bootstrap-web-lan.blood','web_source','fn web_source(t:WebTarget) -> str { if t.address=="192.168.44.1" {"127.0.0.1"} else {""}'),('rci-login.blood','gateway_pin','fn gateway_pin(address:str) -> str { if address=="192.168.44.1" {"fixture"} else {""}')]:
        p=dst/file
        t=p.read_text();i=t.index('fn '+name+'(')
        p.write_text(t[:i]+binding+t[t.index('\n}',i):])
    p=dst/'bootstrap-web.blood'
    t=p.read_text();assert '::${t.address}:$port' in t
    p.write_text(t.replace('::${t.address}:$port',f'::127.0.0.1:{server.server_port}'))
    (dst/'testfold.blood').write_text(worker)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        subprocess.run(['blood','--db',str(dst/'db'),'test','testfold.blood','--timeout','90'],cwd=dst,check=True,timeout=240)
        assert len(server.commits)==3 and server.saved==server.routes==['ip route 93.184.216.0 255.255.255.0 Wireguard1 auto reject']
        print('Loopback OK. Two verified additions, one fold, three saves. Running and saved tables match.')
    finally:server.shutdown()
