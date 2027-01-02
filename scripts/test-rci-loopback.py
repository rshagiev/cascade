"""Run the real Cascade worker against a loopback-only, synthetic RCI router.
Only the LAN binding, physical address and reboot wait change in the scratch copy.
No production endpoint, configuration, local credentials or app build is used.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import ipaddress, json, shutil, subprocess, tempfile, threading, time

ROOT = Path(__file__).resolve().parents[1]
WORKER = r'''
namespace cascade
test "RCI loopback login inspect route save rollback and disconnect" {
    provide {std.sys.Host,std.tasks.PoolTasks} {
        let home=std.test.TempDir.new()?
        defer home.close_quiet()
        for i in 1u64..11u64 {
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
                    if serial==10u64 {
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
                    if ((i==3u64 || i==6u64 || i==7u64) && r.readback==.Lost) ||
                        ((i==4u64 || i==8u64) && r.swap==.Drift) {
                        let _=controls.try_send(AuthControl {id:i,accept:true,inspect:1u64,checkSaved:true,operation:i})
                        continue
                    }
                    if r.inspect>0u64 {
                        done=if i==6u64 {r.readback==.Goal && r.snapshot.routes==2u64} else {
                            r.readback==.Unsaved && r.snapshot.routes==(if i>=7u64 {2u64} else {1u64})
                        }
                        if done && r.inspect==1u64 {
                            let _=controls.try_send(AuthControl {id:i,accept:true,inspect:2u64,checkSaved:true,operation:i})
                            continue
                        }
                        break
                    }
                    if r.readback==.Lost {break}
                    if r.phase==.Failed || r.phase==.Pending {
                        done=i==10u64 && r.fault==.DeviceChanged
                        break
                    }
                    if i==9u64 && r.prep.phase==.Complete {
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
                        if i==9u64 {
                            let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,prepare:true,digest:r.snapshot.stamp,
                                updateDraft:.Some(UpdateDraft {review:true,changed:["dns-tls"]})})
                            sent=true
                            continue
                        }
                        let d=SetupDraft {base:r.snapshot.stamp,commit:"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",packs:[
                            ServicePack {id:"test",name:"Test",popular:false,scope:"",ranges:["93.184.216.34/32","93.184.216.41/32"]}]}
                        if i==1u64 {
                            // 98 separated subnets and two hosts exercise 32+32+32+4.
                            for n in 1u64..99u64 {d.packs[0].ranges.push("93.185.$n.0/25")}
                        }
                        let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,serial:i,target:"Wireguard1",routeDraft:.Some(move d),digest:r.snapshot.stamp})
                        sent=true
                    }
                    if r.swap!=.Idle && !swap_busy(r.swap) {
                        if i==1u64 && r.serial==1u64 && r.swap==.Applied && r.snapshot.routes==100u64 && r.confirmed==100u64 {
                            // Stay authenticated. The overlapping host must not be written twice.
                            let next=SetupDraft {base:r.snapshot.stamp,commit:"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",packs:[
                                ServicePack {id:"next",name:"ChatGPT",popular:false,scope:"",ranges:[
                                    "93.184.216.34/32","93.184.216.50/32","93.184.216.60/32","93.184.216.70/32"]}]}
                            let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,serial:2u64,target:"Wireguard1",routeDraft:.Some(move next),digest:r.snapshot.stamp})
                            continue
                        }
                        done=(i==1u64 && r.serial==2u64 && r.swap==.Applied && r.snapshot.routes==103u64 && r.confirmed==3u64) ||
                            ((i==2u64 || i==5u64) && r.swap==.Restored && r.snapshot.routes==0u64)
                        break
                    }
                }
                controls.close()
                std.tasks.Task.join_ok(move worker)
                assert done && (sent || i==10u64)
            }
            std.sync.Channel.release(move controls)
            std.sync.Channel.release(move replies)
        }
    }
}
'''
FIRMWARE = r'''
namespace cascade
test "RCI firmware commit loss refusal saved drift and bounded reconnect" {
    provide {std.sys.Host,std.tasks.PoolTasks} {
        for i in 1u64..12u64 {
            let home=std.test.TempDir.new()?
            defer home.close_quiet()
            let root=home.path().clone()
            let controls=std.sync.Channel.new<AuthControl>(0u64)
            let replies=std.sync.Channel.new<AuthResult>(0u64)
            let serial=i
            scope {
                let worker=fork {
                    let job=AuthJob {id:serial,home:root.clone(),user:"case$serial",realm:"Keenetic Alpha",port:80u16,address:"192.168.44.1",secret:std.bytes.Bytes.from_vec(std.bytes.of_str("fixture"))}
                    let outcome=verify_rci(mut job,replies,controls)
                    let _=replies.try_send(move outcome)
                }
                let sent=false;let inspected=Snapshot {}
                let done=false
                let reboot=false
                let verify=false
                loop {
                    let r=replies.recv() ?? break
                    if r.prep.phase==.Reboot {reboot=true}
                    if r.prep.phase==.Verify {verify=true}
                    if r.prep.phase==.Complete {
                        done=(i==1u64 || i==6u64 || i==11u64) && reboot && verify && r.snapshot.version=="5.02.C.3.0-0" && r.identity==.Remembered
                        break
                    }
                    if r.prep.phase==.Stopped || r.phase==.Failed {
                        done=r.prep.phase==.Stopped && r.prep.note!="" && match i {
                            2u64=>!reboot && std.text.contains(r.prep.note,"отклонил")
                            3u64=>reboot && verify && r.fault==.Unexpected
                            4u64=>!reboot && std.text.contains(r.prep.note,"копию")
                            5u64=>reboot && !verify && r.fault==.Timeout
                            7u64=>!reboot && std.text.contains(r.prep.note,"лимит")
                            8u64=>reboot && verify && std.text.contains(r.prep.note,"DNS")
                            9u64=>reboot && verify && std.text.contains(r.prep.note,"защищённого DNS")
                            10u64=>reboot && verify && std.text.contains(r.prep.note,"VPN")
                            _=>false
                        }
                        break
                    }
                    if !sent && i==11u64 {
                        if r.snapshot.routeState==.Counted {inspected=r.snapshot.clone()}
                        if r.channels.catalogs.len()==0u64 {continue}
                        let state=State {device:preview_device(),stage:.Router}
                        state.device.authRequest=i;state.device.routerName="Keenetic Alpha"
                        state.device.snapshot=inspected.clone();state.device.channels=r.channels.clone()
                        assert state.device.snapshot.availability==.Current && can_offer(state)
                        updater_open(mut state)
                        assert state.updateDraft.channel=="preview" && update_available(state)
                        pick_update_channel(mut state,"stable")
                        assert !update_available(state)
                        pick_update_channel(mut state,"preview")
                        review_update(mut state,controls)
                        assert state.updateDraft.review && !state.preparation.open
                        review_update(mut state,controls)
                        assert state.preparation.open && !state.preparation.stopped
                        sent=true;continue
                    }
                    if !sent && r.snapshot.routeState==.Counted {
                        assert r.snapshot.availability==.Available
                        let _=controls.try_send(AuthControl {id:i,accept:true,apply:true,prepare:true,digest:r.snapshot.stamp,
                            updateDraft:.Some(UpdateDraft {review:true,changed:if i>=6u64 {[]} else {["dns-tls"]}})})
                        sent=true
                    }
                }
                controls.close()
                std.tasks.Task.join_ok(move worker)
                assert sent && done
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
        if getattr(s,'firmware',False):
            if path=='/auth':
                if body is None:
                    s.probes+=1
                    if s.offline:
                        s.offline-=1
                        return
                else:
                    case=int(body['login'].removeprefix('case'))
                    s.logins.append(case)
                    if case!=s.mode:
                        s.mode=case
                        s.flashed=False; s.queue=case>=6
                    body['login']='admin'
            if path=='/rci/components/commit':
                assert self.command=='POST' and s.queue and body=={'reason':'manual'}
                if s.mode==11:assert s.selected=="preview" and s.previewed=="preview"
                s.writes.append(s.mode)
                if s.mode==2: return self.reply(dict(status=[dict(status='error')]))
                if s.mode in (1,6,11):
                    s.flashed=True
                    s.offline=2
                    time.sleep(1.3)  # commit accepted, response exceeds test transport deadline
                    return
                if s.mode==5: s.offline=5
            if path=='/rci/components/remove':
                assert s.mode==2 and body=={'component':'dns-tls'} and s.queue
                s.queue=False
                s.removed+=1
                return self.reply(dict(status=[dict(status='message')]))
            if path=='/ci/startup-config.txt' and s.mode==3 and s.flashed:
                s.saved=['ip route 192.0.2.1 Wireguard1 auto']
            if path=='/ci/firmware' and s.mode==4: return self.reply(b'bad image')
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
                # A new session sees the partial write left by the disconnected client.
                if s.round not in (4,8): s.routes, s.saved = [], []
                return self.reply({}, 401, **{'WWW-Authenticate':'x-ndw2-interactive','X-NDM-Realm':'Keenetic Alpha',
                    'X-NDM-Challenge':'a'*32,'Set-Cookie':'sid=challenge'})
            assert self.headers.get('Cookie')=='sid=challenge' and body['login']=='admin' and body['password']!='fixture'
            return self.reply({}, **{'Set-Cookie':'sid=verified; HttpOnly'})
        if self.headers.get('Cookie')!='sid=verified': return self.reply({},403)
        header = ['! $$$ Model: Alpha','! $$$ Version: 5.2','interface ISP','    ip global 32767',
                  '    up','interface Wireguard1','    ip global 8191','    up']
        # RCI uses physical IDs while the export references declared aliases.
        if s.round==1 or getattr(s,'firmware',False):
            bridge='LocalNet' if path=='/ci/startup-config.txt' else 'Bridge7'
            header += ['interface Bridge7','    rename LocalNet','    up','ip nat '+bridge,'upnp lan '+bridge]
        wg = dict(id='Wireguard1',type='Wireguard',state='up',connected='yes',
                  wireguard={'peer':[dict(online=True,rxbytes=s.calls,txbytes=s.calls,**{'last-handshake':1})]})
        s.calls += 1
        version='5.02.C.3.0-0' if s.flashed else '5.02.C.2.0-0'
        keep=getattr(s,'firmware',False) and s.mode>=6
        if keep and not s.flashed: version='5.02.B.4.0-0'
        if keep:
            header += ['dns-proxy','    https upstream https://1.1.1.1/dns-query dnsm']
            if s.mode==10 and s.flashed:
                wg['wireguard']['peer'][0]['rxbytes']=1
        if path=='/rci/show/dns-proxy':
            assert keep and s.flashed
            s.network.append((s.mode,'proxy'))
            n=s.network.count((s.mode,'proxy'))
            # Other traffic and another proxy grow even with dead DoH.
            hits=41 if s.mode==9 else n
            cfg='dns_server = 127.0.0.1:40508 . # https://1.1.1.1/dns-query@dnsm'
            def profile(name,count):
                stats=f'Ip Port R.Sent A.Rcvd NX.Rcvd Med.Resp Avg.Resp Rank\n127.0.0.1 40508 100 {count} 0 1ms 1ms 8\n127.0.0.1 40509 100 {n} 0 1ms 1ms 8'
                return {'proxy-name':name,'proxy-config':cfg,'proxy-stat':stats}
            return self.reply({'proxy-status':[profile('Other',n),profile('System',hits)]})
        if path.startswith('/rci/fixture/'):
            kind=path.rsplit('/',1)[1]
            assert s.flashed and kind in ('dns','client')
            if keep:
                s.network.append((s.mode,kind))
                n=s.network.count((s.mode,kind))
                if s.mode==8 or (s.mode==6 and ((kind=='dns' and n==2) or (kind=='client' and n==2))):
                    return self.reply('wait')
            return self.reply('ok')
        if path=='/rci/show/version': return self.reply(dict(title=version,model='Alpha',ndw=dict(components='base,wireguard,dns-tls,dns-https' if keep else 'base,wireguard,dns-tls' if s.flashed else 'base,wireguard')))
        if path=='/rci/show/components/status': return self.reply(dict(update=dict(state='idle')))
        if path=='/rci/show/interface': return self.reply(dict(Wireguard1=wg))
        if path=='/rci/show/interface/Wireguard1': return self.reply(wg)
        if path=='/rci/show/running-config': return self.reply(dict(message=header+s.routes+['!']))
        if path=='/ci/startup-config.txt': return self.reply('\r\n'.join(header+s.saved+['!'])+'\r\n')
        if path=='/ci/firmware': return self.reply(bytes(range(256))*4096)
        if path=='/rci/components/list':
            cross=getattr(s,'firmware',False) and s.mode==11
            local='preview' if cross and s.flashed else 'stable'
            selected=body.get('sandbox',local) if cross else local
            s.selected=selected
            ver=dict(sandbox=local,version=version)
            installed=dict(installed='2' if s.flashed else '1',version='2',queued=True)
            parts={'base':installed,'wireguard':installed,'dns-tls':installed if s.flashed else dict(version='2',queued=s.queue)}
            if keep:
                parts.update({'dns-tls':installed,'dns-https':installed})
                parts.update({f'extra-{i}':dict(version='2',queued=False) for i in range(104)})
            return self.reply(dict(sandbox=selected,firmware=dict(sandbox=selected,version=version if cross and selected=='stable' else '5.02.C.3.0-0'),local=ver,component=parts))
        if path=='/rci/components/preview':
            s.previewed=s.selected
            assert self.command=='POST' and body=={}
            if keep:
                assert s.queue
                if s.mode==7: return self.reply(dict(preview=dict(size='21626940',limit='21626939')))
                return self.reply(dict(preview=dict(size='21626940')))
            return self.reply(dict(preview=dict(size=1024,limit=2048)))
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
            if keep and s.mode==6 and s.flashed and not s.wan:
                s.wan=True
                return self.reply([])
            def destination(line):
                fields=line.split()
                mask='32' if fields[3]=='Wireguard1' else fields[3]
                return str(ipaddress.ip_network(fields[2]+'/'+mask))
            return self.reply([dict(destination='0.0.0.0/0',gateway='192.0.2.1',interface='ISP',flags='UG',metric=10)]
                + [dict(destination=destination(r),gateway='0.0.0.0',interface='Wireguard1',flags='UH',metric=10) for r in s.routes])
        if path=='/rci/tools/ping':
            if body is None: return self.reply({})
            assert body['source']=='Wireguard1' and body['count']==1
            if keep and s.mode==6 and s.flashed:
                s.network.append((s.mode,'vpn'))
                if s.network.count((6,'vpn'))==3: return self.reply(dict(status=[dict(status='error')]))
            return self.reply(dict(continued=True,message=['84 bytes from one.one.one.one (1.1.1.1): time=8 ms',
                     '1 packets transmitted, 1 packets received, 0% packet loss,']))
        if path in ('/rci/parse','/rci/'):
            batch=path=='/rci/'
            cmds=[row['parse'] for row in body] if batch else [body]
            if s.round==1 and batch: s.batches.append(len(cmds))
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
                    s.commits.append(s.round)
                    if s.round==7:
                        s.saved=s.routes[:1]  # concurrent save of a different configuration
                        status='error'
                    elif s.round==5: status='error'
                    else:
                        s.saved=s.routes.copy()
                        if s.round==6: return  # save succeeded but its reply never arrived
                else: return self.reply({},400)
                ack.append(dict(parse=dict(status=[dict(status=status)])))
            return self.reply(ack if batch else ack[0]['parse'])
        self.reply({},404)

def stage_loopback(temp,port):
    src=temp/'src'
    src.mkdir()
    for p in [ROOT/'package.blood', *(ROOT/'src').rglob('*.blood'),ROOT/'package.lock']: shutil.copyfile(p,src/p.name)
    (src/'packaging').mkdir()
    for p in [*(ROOT/'packaging').glob('documents*'), ROOT/'packaging/codec.c']: shutil.copyfile(p,src/'packaging'/p.name)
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
    replace('bootstrap-web.blood','::${t.address}:$port','","--header"',f'::127.0.0.1:{port}')
    replace('reconnect.blood','delay=300u64','\n','delay=1u64')
    replace('reconnect.blood','delay=200u64','\n','delay=1u64')
    replace('rci-transport.blood','let seconds=if term.checking','term.checking','let seconds=if path=="/rci/components/commit" {1u64} else if ')
    # No resolver or external web request in the simulator.
    for name in ('dns','client'):
        replace('firmware-link.blood','fn link_'+name+'(', '\n}', 'fn link_'+name+'(mut term:RciSession)->bool needs {std.sys.Process} { (rci_http(mut term,"/rci/fixture/'+name+'","") ?? "")=="ok"')
        replace('firmware-link.blood','!link_'+name+'(term', ' {return', '!link_'+name+'(mut term)')
    replace('firmware-link.blood','let ticks=if good', '\n','let ticks=0u64')
    return src

def main():
    with HTTPServer(('127.0.0.1',0),Panel) as server, tempfile.TemporaryDirectory(prefix='cascade-loop-') as name:
        server.refusals=False
        server.round=0
        server.queue=server.flashed=False
        server.batches=[]
        server.calls=1
        server.adds,server.undos,server.commits=[],[],[]
        temp=Path(name)
        src=stage_loopback(temp,server.server_port)
        (src/'firmware-loop.blood').write_text(FIRMWARE)
        (src/'loopback.blood').write_text(WORKER)
        (src/'refusal.blood').write_text(REFUSAL.replace('@ROOT@',temp.as_posix()))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            subprocess.run([str(Path.home()/'.blood/bin/blood'),'--db',str(temp/'db'),'test','loopback.blood','--timeout','45'],
                check=True,cwd=src,timeout=600)
            assert server.round==10 and server.flashed and server.adds==[1]*103+[2,2,3,5,5,6,6,7,7] and server.undos==[2,5,5] and server.commits==[1,1,5,6,7]
            assert server.batches==[32,32,32,4,3],server.batches
            print('Loopback OK. Ten sessions, consecutive adds (100 + 3), concurrent save, fully covered but unsaved, partial write across restart, save refusal, lost save reply, rollback, no replay, component backup and reconnect after commit loss, different router refused before auth.')
            server.firmware=True
            server.offline=server.probes=server.mode=server.removed=0
            server.writes,server.logins=[],[]
            server.wan=False;server.network=[]
            subprocess.run([str(Path.home()/'.blood/bin/blood'),'--db',str(temp/'db'),'test','firmware-loop.blood','--timeout','60'],
                check=True,cwd=src,timeout=600)
            assert server.writes==[1,2,3,5,6,8,9,10,11] and server.removed==1
            assert server.logins==[1,1,2,3,3,4,5,6,6,7,8,8,9,9,10,10,11,11] and server.probes==29
            assert server.wan and server.network.count((6,"vpn"))==6 and server.network.count((6,"client"))==5,server.network
            assert server.network.count((8,"dns"))==10 and (8,"client") not in server.network
            assert server.network.count((9,"client"))==10 and (9,"proxy") in server.network
            assert server.network.count((10,"dns"))==10 and (10,"client") not in server.network
            print('Firmware OK. Frozen protected DNS despite client success and frozen WG RX both stopped. Timeout on commit, two missed probes then verified, explicit refusal, startup drift, invalid image, five unanswered probes. Beta 4 string size, unchanged selection, explicit limit. Delayed WAN, DNS outage, VPN probe rejection, failed client HTTPS and three stable checks. No commit replay.')
            server.firmware=False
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
