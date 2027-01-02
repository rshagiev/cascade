"""Loopback replacement with synthetic secrets. Never send a user's profile."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
import sys, json, tempfile, subprocess, threading, shutil, ipaddress

OFFLINE="--offline" in sys.argv
ROOT=Path(__file__).resolve().parents[1]
OLD,NEW='Wireguard1','Wireguard0'
DNS=['8.8.8.8','8.8.4.4','1.1.1.1','1.0.0.1','9.9.9.9']
KEY='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopQ='
PROFILE=f"""[Interface]
PrivateKey={KEY}
Address=192.0.2.49/32
DNS=1.1.1.1, 8.8.8.8
Jc=4
Jmin=40
Jmax=70
S1=32
S2=48
S3=24
S4=16
H1=1
H2=2
H3=3
H4=4
HeaderProtectionKey={KEY}
RekeyAfterTime=110-130
RekeyTimeout=4-6
RejectAfterTime=170-190
KeepaliveTimeout=9-11
MaxHandshakeAttempts=15-20
RandomTrailers=on
DisableCookies=on
[Peer]
PublicKey={KEY}
PresharedKey={KEY}
AllowedIPs=0.0.0.0/0, ::/0
Endpoint=203.0.113.1:51820
PersistentKeepalive=20-30
"""
WORKER=r'''
namespace cascade
test "replacement from picker to RCI saved state and undo" {
    provide {std.sys.Host} {
        for scenario in 0u64..@COUNT@u64 {
            let home=std.test.TempDir.new()?
            defer home.close_quiet()
            let controls=std.sync.Channel.new<AuthControl>(4u64)
            let replies=std.sync.Channel.new<AuthResult>(256u64)
            let term=RciSession {target:WebTarget {generation:7u64,address:"192.168.44.1",realm:"Keenetic Giga",port:80u16},source:"127.0.0.1",cookie:"sid=verified",pin:"fixture"}
            let s=State {device:preview_device(),stage:.Choice}
            s.device.authRequest=7u64
            assert refresh_audit(mut term,mut s.device.snapshot,7u64,controls)==.None
            assert s.device.snapshot.routes==581u64 && ipv4_only(s.device.snapshot)
            choose_task(mut s,.Replace);assert s.stage==.Connection
            let path="@PROFILE@"
            let p=ProfilePicker {}
            read_profile(mut p,path)
            assert p.evidence.compilable
            s.profileJob=1u64;s.profileBusy=true
            accept_profile(mut s,ProfileJob {id:1u64,action:.Read,profile:move p})
            assert s.device.plan.check.bindings==1u64 && s.device.plan.check.backupRole
            assert !audit_candidate(s.device.snapshot)
            s.device.snapshot.auditRuntime=AuditRuntime {}
            s.device.snapshot.proof.localV6=false
            assert !live_replace_ready(s)
            assert replacement_ipv6(mut term,mut s.device.snapshot,7u64,controls)==.None
            assert live_replace_ready(s)
            start_swap(mut s,false,controls)
            let c=match controls.try_recv() {.Ok(value)=>move value,_=>AuthControl {id:0u64,accept:false}}
            let h=SwapHistory {}
            let snap=s.device.snapshot.clone()
            let result=execute_swap(mut term,mut snap,mut h,c,.Remembered,replies,controls,home.path())
            if @OFFLINE@ {
                assert result.swap==.Stopped && result.saveReview is .Some(_) && result.backupPath==""
                accept_swap(mut s,result)
                assert reviewing_save(s) && live_replace_ready(s)
                start_swap(mut s,false,controls)
                let approved=match controls.try_recv() {.Ok(value)=>move value,_=>AuthControl {id:0u64,accept:false}}
                assert approved.saveReview is .Some(_) && !reviewing_save(s)
                result=execute_swap(mut term,mut snap,mut h,approved,.Remembered,replies,controls,home.path())
            }
            loop {
                let update=match replies.try_recv() {.Ok(value)=>move value,_=>break}
                accept_swap(mut s,update)
            }
            let folder=home.path()
            let log=std.sys.Fs.read_text("$folder/.cascade-debug/replacement.txt") ?? ""
            assert !std.text.contains(log,"ABCDEFG") && !std.text.contains(log,".conf") && !std.text.contains(log,"203.0.")
            if scenario==0u64 {
                assert result.swap==.Stopped && !h.available
                assert std.text.contains(log,"stage=create") && std.text.contains(log,"code=12345") && std.text.contains(log,"outcome=unchanged")
                accept_swap(mut s,result)
                assert std.text.contains(swap_message(s),"Без изменений")
            } else if @OFFLINE@ && scenario==1u64 {
                assert std.text.contains(log,"stage=probe") && std.text.contains(log,"outcome=restored")
                assert result.swap==.Restored && !h.available
            } else if @OFFLINE@ && scenario==2u64 {
                assert std.text.contains(log,"stage=remove-routes") && std.text.contains(log,"outcome=restored")
                assert result.swap==.Restored && !h.available
            } else if scenario==1u64 || @OFFLINE@ && scenario==3u64 {
                assert std.text.contains(log,"stage=verify") && std.text.contains(log,"outcome=restored")
                assert result.swap==.Restored && !h.available
                assert result.swapTarget=="Wireguard1"
            } else {
                assert std.text.contains(log,"outcome=saved")
                assert result.swap==.Applied && h.available && result.backupPath!=""
                accept_swap(mut s,result)
                assert s.work.swap==.Applied && s.work.target=="Wireguard0" && s.work.profilePercent==100u64
                start_swap(mut s,true,controls)
                let back=match controls.try_recv() {.Ok(value)=>move value,_=>AuthControl {id:0u64,accept:false}}
                let restored=execute_swap(mut term,mut snap,mut h,back,.Remembered,replies,controls,home.path())
                assert restored.swap==.Restored && !h.available
            }
            rci_close(move term)
            std.sync.Channel.release(move controls)
            std.sync.Channel.release(move replies)
        }
    }
}
'''
class Router:
    def __init__(self):
        self.items=[f'10.{i//256}.{i%256}.0 255.255.255.0' for i in range(508)]+DNS+[f'198.51.100.{i}' for i in range(1,69)]
        self.routes={OLD:set(self.items),NEW:set()}
        self.priority={OLD:8191,NEW:0}
        self.up={OLD:True,NEW:False}
        self.allowed={OLD}
        self.new=[]
        self.drop=True
        self.verified=False
        self.creates=0
        self.saves=0
        self.saved=self.config()
        self.start=self.saved.copy()
        if OFFLINE:
            self.saved=[r for r in self.saved if not r.startswith('known host ')]
        self.initial_saved=self.saved.copy()
        self.proved=False
    def config(self):
        rows=['! $$$ Model: Giga','! $$$ Version: 5.2','interface GigabitEthernet1','    rename ISP','    ip global 32767','    ip no name-servers','    up','interface Bridge0','    up','interface Bridge2','    up','ip nat Bridge0','ip nat Bridge2']
        for target in [OLD,NEW]:
            if target==NEW and not self.new: continue
            rows+=['interface '+target]
            if self.priority[target]: rows+=[f'    ip global {self.priority[target]}']
            rows+=['    '+x for x in (self.new if target==NEW else ['security-level public','ip mtu 1380','wireguard asc 4 40 70 32 48 1 2 3 4','wireguard peer old','    endpoint 203.0.113.2:51820','    allow-ips 0.0.0.0 0.0.0.0','    connect'])]
            rows+=['    up' if self.up[target] else '    down']
        rows+=['ip name-server '+ip for ip in DNS]
        rows+=['object-group fqdn Example']+['    include '+t for t in ['ru','su','xn--p1ai','example.com','example.net']]+['ip policy Policy0','    no permit global GigabitEthernet1']
        rows+=[f'    permit global {t} order 1' for t in sorted(self.allowed)]
        rows+=['    dns-proxy route object-group Example ISP auto','ip hotspot','    policy Bridge2 Policy0']
        for t in [OLD,NEW]:
            rows+=[f'ip route {r} {t}'+(' auto' if r!=self.items[-1] else '') for r in self.items if r in self.routes[t]]
        if OFFLINE:rows+=['known host Example 02:00:00:00:00:01']
        return rows+['!']
    def write(self,line):
        w=line.split()
        if line.startswith(('ip route ','no ip route ')):
            assert self.proved
            add=w[0]=='ip'
            if w[-1]=='auto':w=w[:-1]
            item=' '.join(w[2 if add else 3:-1])
            assert item in self.items
            if add:self.routes[w[-1]].add(item)
            else:
                assert item in self.routes[OLD if w[-1]==NEW else NEW]
                if OFFLINE and w[-1]==OLD and not self.saves:
                    # Same negative reply for a partial batch and a fully applied one.
                    if self.creates!=3 or item!=self.items[17]:
                        self.routes[OLD].remove(item)
                    return {'status':[{'status':'error','code':268239279,'message':'file exists'}]}
                self.routes[w[-1]].remove(item)
        elif line.startswith('interface '):
            t=w[1]; arg=' '.join(w[2:])
            if t==NEW and not self.new:
                return {'status':[{'status':'error','code':12345,'message':'unable to find Wireguard0'}]}
            if arg in ['up','down']:self.up[t]=arg=='up'
            elif arg.startswith('ip global '): self.priority[t]=int(w[-1])
            elif arg=='no ip global': self.priority[t]=0
            else:
                assert t==NEW
                if arg.startswith('wireguard peer '):
                    if len(w)>5:
                        assert ' '.join(w[2:5]) in self.new
                        arg='    '+' '.join(w[5:])
                self.new.append(arg)
        elif line.startswith('ip policy Policy0 '):
            if w[3]=='no': self.allowed.remove(w[-1])
            else:
                assert w[-2:]==['order','1']
                self.allowed.add(w[5])
        elif line=='no interface Wireguard0':
            assert not self.routes[NEW] and NEW not in self.allowed
            self.new=[];self.priority[NEW]=0;self.up[NEW]=False
        elif line=='system configuration save':
            t=[NEW,OLD][self.saves]
            assert self.allowed=={t} and self.priority[t]==8191 and self.up[t]
            assert self.routes[t]==set(self.items) and len(self.routes[OLD])+len(self.routes[NEW])==581
            self.saves+=1;self.saved=self.config()
        else: raise AssertionError('unexpected command')
        assert any(self.up[t] for t in self.allowed)
        return {'status':[{'status':'message'}]}
    def read(self,path,data):
        if path=='/rci/interface':
            assert not self.new and self.config()==self.start
            assert set(data)=={'name','description','up'} and data['name']==NEW and data['up'] is False
            assert data['description'].startswith('Cascade-')
            self.proved=False
            self.creates+=1
            if self.creates==1:
                return {'status':[{'status':'error','code':12345,'message':'sensitive text must never be logged'}]}
            self.new=['description '+data['description']]
            return {'status':[{'status':'message'}]}
        if path=='/rci/':return [dict(parse=self.write(x['parse'])) for x in data]
        if path=='/rci/parse':return self.write(data)
        if path=='/ci/startup-config.txt':return ('\r\n'.join(self.saved)+'\r\n').encode()
        if path=='/rci/tools/ping':
            assert self.up[data['source']]
            if OFFLINE and not self.saves:assert data['source']==NEW
            return dict(message=['84 bytes from one.one.one.one (1.1.1.1): time=8 ms','1 packets transmitted, 1 packets received, 0% packet loss,'])
        cmd=path.removeprefix('/rci/show/')
        if cmd=='version':return dict(title='5.02.C.3.0-0',model='Giga',ndw=dict(components='base,wireguard'))
        if cmd=='components/status':return dict(update=dict(state='idle'))
        if cmd=='running-config':
            if OFFLINE and not self.new and not self.saves and self.creates in (2,3,4):
                assert self.config()==self.start and self.saved==self.initial_saved
                if self.creates==4:self.verified=True
            return dict(message=self.config())
        if cmd=='ip/name-server':return dict(server=[dict(address=x) for x in DNS])
        if cmd=='ipv6/route':return dict(route6=[dict(destination='fd12:3456::/64',interface='Home',gateway='::',flags='U',rejecting=False,proto='kernel',floating=False,static=False)])
        if cmd in ['ip/route','ip/policy']:
            policy=cmd=='ip/policy'
            iface=next(iter(self.allowed)) if policy else 'ISP'
            table=[dict(destination='0.0.0.0/0',interface=iface,gateway='192.0.2.1',metric=10,flags='UG')]
            for dst,bridge in [('172.16.0.0/24','Bridge0'),('172.16.2.0/24','Bridge2'),('192.0.2.0/24','ISP')]:
                table.append(dict(destination=dst,interface=bridge,gateway='0.0.0.0',flags='U',metric=10))
            for t in (OLD,NEW):
                if OFFLINE and t==OLD and not self.saves:continue
                for item in self.routes[t]:
                    dst=str(ipaddress.ip_network(item.replace(' ','/')))
                    table.append(dict(destination=dst,interface=t,gateway='0.0.0.0',flags='U',metric=10))
            if policy and iface==NEW and self.drop:
                self.drop=False
                table.pop()  # Running config is intact, effective policy lost one route.
            elif policy and not self.drop and not self.new and self.saves==0:
                assert self.config()==self.saved==self.start
                self.verified=True
            return dict(Policy0=dict(route4=dict(route=table),route6=self.read("/rci/show/ipv6/route",None))) if policy else table
        if cmd.startswith('interface'):
            wg={t:dict(id=t,type='Wireguard',state='up' if self.up[t] else 'down',connected=self.up[t],wireguard=dict(peer=[dict(online=True,rxbytes=100,txbytes=100,**{'last-handshake':1})])) for t in self.up if t==OLD or self.new}
            if OFFLINE and not self.saves:
                wg[OLD]['connected']=False
                wg[OLD]['wireguard']['peer'][0].update(online=False,rxbytes=0)
            if OFFLINE and self.creates==2 and NEW in wg:
                wg[NEW]['wireguard']['peer'][0].update(online=False,rxbytes=0)
            elif cmd=='interface/'+NEW:self.proved=True
            return wg if cmd=='interface' else wg[cmd.split('/')[-1]]
        raise AssertionError('unexpected read')

class Panel(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length']))) if self.command=='POST' else None
        assert self.headers.get('Cookie')=='sid=verified'
        r=self.server.router.read(self.path,body)
        raw=r if isinstance(r,bytes) else json.dumps(r).encode()
        self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    do_POST=do_GET

def main():
    with HTTPServer(('127.0.0.1',0),Panel) as server,tempfile.TemporaryDirectory(prefix='swap-rci-') as name:
        server.router=Router()
        temp=Path(name);src=temp/'src';src.mkdir()
        for p in [ROOT/'package.blood', *(ROOT/'src').rglob('*.blood'),ROOT/'package.lock']:shutil.copyfile(p,src/p.name)
        for folder in ['packaging','assets']:(src/folder).mkdir()
        for p in [*(ROOT/'packaging').glob('documents*'), ROOT/'packaging/codec.c']:shutil.copyfile(p,src/'packaging'/p.name)
        shutil.copyfile(ROOT/'assets/cascade.ico',src/'assets/cascade.ico')
        for file,func,expr in [('bootstrap-web-lan','web_source','"127.0.0.1"'),('rci-login','gateway_pin','"fixture"')]:
            p=src/(file+'.blood');s=p.read_text();a=s.index('{',s.index('}',s.index('fn '+func+'('))+1);b=s.index('\n}',a);p.write_text(s[:a+1]+expr+s[b:])
        p=src/'bootstrap-web.blood';s=p.read_text();assert s.count('::${t.address}:$port')==1
        p.write_text(s.replace('::${t.address}:$port',f'::127.0.0.1:{server.server_port}'))
        profile=temp/'sample.conf';profile.write_text(PROFILE)
        (src/'swap-loop.blood').write_text(WORKER.replace('@COUNT@','5' if OFFLINE else '3').replace('@PROFILE@',profile.as_posix()).replace('@OFFLINE@',str(OFFLINE).lower()))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            subprocess.run([str(Path.home()/'.blood/bin/blood'),'--db',str(temp/'db'),'test','swap-loop.blood','--timeout','180'],cwd=src,check=True,timeout=420)
            assert server.router.creates==(5 if OFFLINE else 3) and server.router.verified and server.router.saves==2 and server.router.start==server.router.saved
            print('offline' if OFFLINE else 'online','581 routes, 5 DNS, local IPv6, ordered policy, automatic recovery, saved replacement and saved undo OK')
        finally:server.shutdown();thread.join()
if __name__=='__main__':main()
