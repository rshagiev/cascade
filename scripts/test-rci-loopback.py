"""Run the real Cascade worker against a loopback-only, synthetic RCI router.
Only the LAN binding, physical address and reboot wait change in the scratch copy.
No production endpoint, configuration, local credentials or app build is used.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json, shutil, subprocess, tempfile, threading, time

ROOT = Path(__file__).resolve().parents[1]
WORKER = r'''
namespace cascade
test "RCI loopback login inspect route save rollback and disconnect" {
    provide {std.sys.Host,std.tasks.PoolTasks} {
        let home=std.test.TempDir.new()?
        defer home.close_quiet()
        for i in 1u64..6u64 {
            let controls=std.sync.Channel.new<AuthControl>(0u64)
            let replies=std.sync.Channel.new<AuthResult>(0u64)
            let root=home.path().clone()
            let serial=i
            scope {
                let worker=fork {
                    let job=AuthJob {id:serial,home:root.clone(),user:"admin",realm:"Keenetic Alpha",port:80u16,address:"192.168.44.1",secret:std.bytes.Bytes.from_vec(std.bytes.of_str("fixture"))}
                    if serial!=1u64 {
                        job.pin=known_router(root,job.address,job.port);job.lookup=true
                        job.secret.truncate_zeroize(0u64)
                    }
                    if serial==5u64 {
                        job.lookup=false
                        job.pin=neighbor_id("02:01:02:03:04:06")
                        job.secret.push_str("fixture")
                    }
                    let outcome=verify_rci(mut job,replies,controls)
                    let _=replies.try_send(move outcome)
                }
                let done=false
                let sent=false
                loop {
                    let r=replies.recv() ?? break
                    if i==3u64 && r.readback==.Lost {
                        let _=controls.try_send(AuthControl {id:i,accept:true,inspect:1u64,checkSaved:true,operation:i})
                        continue
                    }
                    if i==3u64 && r.inspect==1u64 {
                        done=r.readback==.Unsaved && r.snapshot.routes==1u64
                        break
                    }
                    if r.phase==.Failed || r.phase==.Pending {
                        done=i==5u64 && r.fault==.DeviceChanged
                        break
                    }
                    if i==4u64 && r.prep.phase==.Complete {
                        done=r.snapshot.version=="5.02.C.3.0-0" && r.snapshot.routeMappingKnown && r.snapshot.wgComponent
                        break
                    }
                    if r.prep.phase==.Stopped {break}
                    if !sent && r.snapshot.routeState==.Counted {
                        if i==1u64 {
                            let other=AuthJob {id:99u64,home:root.clone(),user:"admin",realm:"Keenetic Alpha",port:80u16,address:"192.168.44.1",secret:std.bytes.Bytes.from_vec(std.bytes.of_str("fixture"))}
                            assert discover(99u64,root).access==.InUse
                            let rejected=verify_rci(mut other,replies,controls)
                            assert rejected.fault==.Rejected && std.text.contains(rejected.note,"другом окне")
                        }
                        if i==4u64 {
                            let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,prepare:true,digest:r.snapshot.stamp,
                                updateDraft:.Some(UpdateDraft {review:true,changed:["dns-tls"]})})
                            sent=true
                            continue
                        }
                        let d=SetupDraft {base:r.snapshot.stamp,commit:"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",packs:[
                            ServicePack {id:"test",name:"Test",popular:false,scope:"",ranges:["93.184.216.34/32","93.184.216.41/32"]}]}
                        let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,serial:i,target:"Wireguard1",routeDraft:.Some(move d),digest:r.snapshot.stamp})
                        sent=true
                    }
                    if r.swap!=.Idle && !swap_busy(r.swap) {
                        done=(i==1u64 && r.swap==.Applied && r.snapshot.routes==2u64) ||
                            (i==2u64 && r.swap==.Restored && r.snapshot.routes==0u64)
                        break
                    }
                }
                controls.close()
                std.tasks.Task.join_ok(move worker)
                assert done && (sent || i==5u64)
            }
            std.sync.Channel.release(move controls)
            std.sync.Channel.release(move replies)
        }
    }
}
'''
REFUSAL = r'''
namespace cascade
test "RCI stops after denial timeout cancellation and process restart" {
    provide {std.sys.Host,std.tasks.PoolTasks} {
        for i in 0u64..6u64 {
            let home="@ROOT@/$i"
            let _=private_dir(home,true)
            let base=auth_gate(home,neighbor_id("02:01:02:03:04:05"))
            let restart=gate_recent("$base.pause",60)
            for n in 0u64..3u64 {
                let controls=std.sync.Channel.new<AuthControl>(4u64)
                let replies=std.sync.Channel.new<AuthResult>(16u64)
                if i==0u64 {controls.close()}
                let job=AuthJob {id:1u64,home:home.clone(),user:"admin",realm:"Keenetic Alpha",port:80u16,address:"192.168.44.1",secret:std.bytes.Bytes.from_vec(std.bytes.of_str("fixture"))}
                if i!=0u64 && (restart || n>0u64) {assert discover(2u64,home).access==.Paused}
                let r=verify_rci(mut job,replies,controls)
                assert job.secret.len()==0u64
                if i==0u64 {assert r.fault==.Cancelled}
                else if n>0u64 || restart {assert r.fault==.Rejected && std.text.contains(r.note,"приостановлен")}
                else if i<=2u64 {assert r.fault==.Credentials}
                else if i==3u64 || i==4u64 {assert r.fault==.Rejected}
                else {assert r.fault==.Io}
                std.sync.Channel.release(move controls)
                std.sync.Channel.release(move replies)
            }
        }
    }
}
'''
class Panel(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def reply(self, body, code=200, **headers):
        data = body if isinstance(body,bytes) else body.encode() if isinstance(body,str) else json.dumps(body).encode()
        self.send_response(code)
        for key, value in headers.items(): self.send_header(key, value)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self): self.dispatch(None)
    def do_POST(self): self.dispatch(json.loads(self.rfile.read(int(self.headers['Content-Length']))))

    def dispatch(self, body):
        s, path = self.server, self.path
        if s.refusals:
            s.requests.append((self.command,path))
            if path=='/auth' and body is None:
                s.case+=1
                assert s.case<=5
            elif path=='/auth':
                if s.case<=3: return self.reply({},[0,401,403,429][s.case])
                if s.case==5:
                    time.sleep(7)
                    return
            else:
                assert s.case==4
                return self.reply({},403)
        if path == '/auth':
            if body is None:
                s.round += 1
                s.routes, s.saved = [], []
                return self.reply({}, 401, **{'WWW-Authenticate':'x-ndw2-interactive','X-NDM-Realm':'Keenetic Alpha',
                    'X-NDM-Challenge':'a'*32,'Set-Cookie':'sid=challenge'})
            assert self.headers.get('Cookie')=='sid=challenge' and body['login']=='admin' and body['password']!='fixture'
            return self.reply({}, **{'Set-Cookie':'sid=verified; HttpOnly'})
        if self.headers.get('Cookie')!='sid=verified': return self.reply({},403)
        header = ['! $$$ Model: Alpha','! $$$ Version: 5.2','interface ISP','    ip global 32767',
                  '    up','interface Wireguard1','    ip global 8191','    up']
        wg = dict(id='Wireguard1',type='Wireguard',state='up',connected='yes',
                  wireguard={'peer':[dict(online=True,rxbytes=s.calls,txbytes=s.calls,**{'last-handshake':1})]})
        s.calls += 1
        version='5.02.C.3.0-0' if s.flashed else '5.02.C.2.0-0'
        if path=='/rci/show/version': return self.reply(dict(title=version,model='Alpha',ndw=dict(components='base,wireguard,dns-tls' if s.flashed else 'base,wireguard')))
        if path=='/rci/show/components/status': return self.reply(dict(update=dict(state='idle')))
        if path=='/rci/show/interface': return self.reply(dict(Wireguard1=wg))
        if path=='/rci/show/interface/Wireguard1': return self.reply(wg)
        if path=='/rci/show/running-config': return self.reply(dict(message=header+s.routes+['!']))
        if path=='/ci/startup-config.txt': return self.reply('\r\n'.join(header+s.saved+['!'])+'\r\n')
        if path=='/ci/firmware': return self.reply(bytes(range(256))*4096)
        if path=='/rci/components/list':
            ver=dict(sandbox='stable',version=version)
            installed=dict(installed='2' if s.flashed else '1',version='2',queued=True)
            parts={'base':installed,'wireguard':installed,'dns-tls':installed if s.flashed else dict(version='2',queued=s.queue)}
            return self.reply(dict(sandbox='stable',firmware=dict(sandbox='stable',version='5.02.C.3.0-0'),local=ver,component=parts))
        if path=='/rci/components/preview': return self.reply(dict(preview=dict(size=1024,limit=2048)))
        if path=='/rci/components/install':
            assert body=={'component':'dns-tls'} and not s.queue
            s.queue=True
            return self.reply(dict(status=[dict(status='message')]))
        if path=='/rci/components/commit':
            assert body=={'reason':'manual'} and s.queue and not s.flashed
            s.flashed=True
            return  # the connection is lost on restart
        if path=='/rci/show/ip/name-server': return self.reply(dict(server=[dict(address='1.1.1.1')]))
        if path=='/rci/show/ipv6/route': return self.reply(dict(route6=[]))
        if path=='/rci/show/ip/route':
            return self.reply([dict(destination='0.0.0.0/0',gateway='192.0.2.1',interface='ISP',flags='UG',metric=10)]
                + [dict(destination=r.split()[2]+'/32',gateway='0.0.0.0',interface='Wireguard1',flags='UH',metric=10) for r in s.routes])
        if path=='/rci/tools/ping':
            if body is None: return self.reply({})
            assert body['source']=='Wireguard1' and body['count']==1
            return self.reply(dict(continued=True,message=['84 bytes from one.one.one.one (1.1.1.1): time=8 ms',
                     '1 packets transmitted, 1 packets received, 0% packet loss,']))
        if path in ('/rci/parse','/rci/'):
            batch=path=='/rci/'
            cmds=[row['parse'] for row in body] if batch else [body]
            ack=[]
            for cmd in cmds:
                assert isinstance(cmd,str)
                status='message'
                if cmd.startswith('ip route '):
                    s.adds.append(s.round)
                    if s.round==2 and s.routes: status='error'
                    else: s.routes.append(cmd)
                    if s.round==3: return
                elif cmd.startswith('no ip route '):
                    s.routes.remove(cmd[3:]+' auto reject')
                    s.undos.append(s.round)
                elif cmd=='system configuration save':
                    s.saved=s.routes.copy()
                    s.commits.append(s.round)
                else: return self.reply({},400)
                ack.append(dict(parse=dict(status=[dict(status=status)])))
            return self.reply(ack if batch else ack[0]['parse'])
        self.reply({},404)

def main():
    with HTTPServer(('127.0.0.1',0),Panel) as server, tempfile.TemporaryDirectory(prefix='cascade-loop-') as name:
        server.refusals=False
        server.round=0
        server.queue=server.flashed=False
        server.calls=1
        server.adds,server.undos,server.commits=[],[],[]
        temp=Path(name)
        src=temp/'src'
        src.mkdir()
        for p in [*ROOT.glob('*.blood'),ROOT/'package.lock']: shutil.copyfile(p,src/p.name)
        (src/'packaging').mkdir()
        for p in (ROOT/'packaging').glob('documents*'): shutil.copyfile(p,src/'packaging'/p.name)
        (src/'assets').mkdir()
        shutil.copyfile(ROOT/'assets/cascade.ico',src/'assets/cascade.ico')
        def replace(file, first, last, content):
            p=src/file
            text=p.read_text()
            a=text.index(first)
            b=text.index(last,a)
            p.write_text(text[:a]+content+text[b:])
        replace('discovery.blood','fn parse_gateway(', '\n}', 'fn parse_gateway() -> str { "192.168.44.1"')
        replace('discovery.blood','fn probe_router(', '\n}', 'fn probe_router(address:str) -> Option<str> { .None')
        replace('bootstrap-web-lan.blood','fn web_source(', '\n}', 'fn web_source(t:WebTarget) -> str { if t.address=="192.168.44.1" {"127.0.0.1"} else {""}')
        replace('rci-login.blood','fn gateway_pin(', '\n}', 'fn gateway_pin(address:str) -> str { if address=="192.168.44.1" {neighbor_id("02:01:02:03:04:05")} else {""}')
        replace('bootstrap-web.blood','::${t.address}:$port','","--header"',f'::127.0.0.1:{server.server_port}')
        replace('reconnect.blood','delay=300u64','\n','delay=1u64')
        (src/'loopback.blood').write_text(WORKER)
        (src/'refusal.blood').write_text(REFUSAL.replace('@ROOT@',temp.as_posix()))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            subprocess.run([str(Path.home()/'.blood/bin/blood'),'--db',str(temp/'db'),'test','loopback.blood','--timeout','45'],
                check=True,cwd=src,timeout=600)
            assert server.round==5 and server.flashed and server.adds==[1,1,2,2,3] and server.undos==[2] and server.commits==[1]
            print('Loopback OK. Five sessions, save, rollback, no replay, component backup and reconnect after commit loss, different router refused before auth.')
            server.refusals=True
            server.requests=[]
            server.case=0
            expected=[('GET','/auth'),('POST','/auth')]*4+[('GET','/rci/show/version'),('GET','/auth'),('POST','/auth')]
            for _ in range(2):
                subprocess.run([str(Path.home()/'.blood/bin/blood'),'--db',str(temp/'db'),'test','refusal.blood','--timeout','60'],
                    check=True,cwd=src,timeout=600)
                assert server.requests==expected,server.requests
            print('Denial OK. Five challenges, five posts, one denied read. Zero extra requests on cancellation, parallel login or restart.')
        finally:
            server.shutdown()
            thread.join()
if __name__=='__main__': main()
