"""Offline large catalogue -> UI -> actual RCI worker -> synthetic HTTP panel."""
from pathlib import Path
import ipaddress as ip, json, runpy, subprocess, tempfile, threading, time
from http.server import HTTPServer
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
fixture=runpy.run_path(str(ROOT/'scripts/test-rci-loopback.py'))
catalog=json.loads((ROOT/'assets/route-catalog.json').read_text())
names='Google Microsoft twitch TikTok xbox Outlook Netflix Youtube ChatGPT(OpenAI) Discord'.split()
catalog['packs']=[p for p in catalog['packs'] if p['id'] in ['Global/'+n for n in names]]
catalog['popularOrder']=[]
assert len(catalog['packs'])==10
nets=[ip.ip_network(x) for p in catalog['packs'] for x in p['ranges']]
union=list(ip.collapse_addresses(nets))
# Existing coverage includes complete prefixes, one half-prefix, and unrelated hosts.
existing=set(union[::9])
split=next(n for n in union if n not in existing and n.prefixlen<=24)
half,rest=split.subnets()
expected=(set(union)-existing-{split})|{rest}
existing.add(half)
existing.update(ip.ip_network(int(ip.ip_address('198.18.0.1'))+i) for i in range(581-len(existing)))
assert len(existing)==581 and len(nets)>len(set(nets)) and len(expected)>1000
def route(n):
    dest=str(n.network_address)+(' '+str(n.netmask) if n.prefixlen<32 else '')
    return 'ip route '+dest+' Wireguard1 auto reject'
base=list(map(route,sorted(existing)))
new=set(map(route,expected))
print('raw',len(nets),'distinct',len(set(nets)),'collapsed',len(union),'baseline',len(base),'expected delta',len(new),flush=True)

worker=r'''
namespace cascade
test "ten real services with overlaps, saved goal, partial rollback and lost acknowledgement" {
    provide {std.sys.Host,std.tasks.PoolTasks} {
        let data=std.sys.Fs.read("ten.json")?
        let cat=std.json.decode<RouteCatalog>(std.bytes.to_str(data)?)?
        for i in 1u64..5u64 {
            let home=std.test.TempDir.new()?
            defer home.close_quiet()
            let root=home.path().clone()
            let controls=std.sync.Channel.new<AuthControl>(0u64)
            let replies=std.sync.Channel.new<AuthResult>(0u64)
            let requests=std.sync.Channel.new<DiscoveryRequest>(2u64)
            let results=std.sync.Channel.new<DiscoveryResult>(2u64)
            let jobs=std.sync.Channel.new<ProfileJob>(1u64)
            let returns=std.sync.Channel.new<ProfileJob>(1u64)
            let authjobs=std.sync.Channel.new<AuthJob>(1u64)
            let s=State {device:preview_device(),stage:.Choice,routeCatalog:cat.clone()}
            s.device.authRequest=i;s.device.routerName="Keenetic Alpha"
            let sent=false;let batches=0u64;let saved=false;let ok=false
            scope {
                let task=fork {
                    let job=AuthJob {id:i,home:root.clone(),user:"admin",realm:"Keenetic Alpha",port:80u16,address:"192.168.44.1",secret:std.bytes.Bytes.from_vec(std.bytes.of_str("fixture"))}
                    let outcome=verify_rci(mut job,replies,controls)
                    let _=replies.try_send(move outcome)
                }
                loop {
                    let r=replies.recv() ?? break
                    if r.phase==.Failed || r.phase==.Pending {break}
                    if !sent && r.snapshot.routeState==.Counted {
                        s.device.snapshot=r.snapshot.clone()
                        choose_task(mut s,.AddRoutes)
                        for n in 0u64..10u64 {
                            let _=on(mut s,.TogglePack {index:n},ui.Cmds.new<Msg>(),requests,results,jobs,returns,authjobs,replies,controls)
                        }
                        if !can_continue(s) || s.work.selectedPacks.len()!=10u64 || s.work.catalogRangeCount!=@N@u64 {break}
                        let _=on(mut s,.ApplyRoutes,ui.Cmds.new<Msg>(),requests,results,jobs,returns,authjobs,replies,controls)
                        if !route_review(s) || s.work.swap!=.Preparing || lit_chapters(s)!=3u8 || !chapters_busy(s) {break}
                        sent=true;continue
                    }
                    if r.readback==.Lost {
                        if i!=4u64 && (i!=3u64 || !saved) {break}
                        let _=recovery_event(mut s,r,controls)
                        if !s.recovery.waiting || !chapters_busy(s) {break}
                        continue
                    }
                    if r.inspect>0u64 {
                        if i==4u64 {
                            let _=recovery_event(mut s,r,controls)
                            if r.readback!=.Unsaved || !s.recovery.blocked || r.snapshot.routes!=643u64 {break}
                            if r.inspect==1u64 {query_work(mut s,controls);continue}
                            ok=r.inspect==2u64 && !chapters_busy(s)
                            break
                        }
                        if r.readback!=.Goal || r.snapshot.routes!=581u64+@N@u64 {break}
                        if r.inspect==1u64 {
                            if i==3u64 {let _=recovery_event(mut s,r,controls)}
                            let _=controls.try_send(AuthControl {id:i,accept:true,inspect:2u64,checkSaved:true,operation:1u64})
                            continue
                        }
                        ok=s.work.installedPacks.len()==10u64 && s.work.catalogRangeCount==0u64 && s.work.swap==.Applied && lit_chapters(s)==3u8 && !chapters_busy(s)
                        break
                    }
                    if r.swap==.Idle {continue}
                    accept_routes(mut s,r)
                    if r.swap==.Routing {
                        if s.work.swap!=.Routing || lit_chapters(s)!=3u8 || !chapters_busy(s) || r.confirmed!=batches*32u64 || r.total!=@N@u64 {break}
                        batches+=1u64
                    }
                    if r.swap==.Saving {
                        if i==2u64 || s.work.swap!=.Saving || lit_chapters(s)!=3u8 || !chapters_busy(s) || r.confirmed!=@N@u64 || batches!=(@N@u64+31u64)/32u64 {break}
                        saved=true
                    }
                    if r.swap==.Restored {ok=i==2u64 && r.snapshot.routes==581u64 && !saved && !chapters_busy(s);break}
                    if r.swap==.Applied && saved && i==1u64 {
                        let _=controls.try_send(AuthControl {id:i,accept:true,inspect:1u64,checkSaved:true,operation:1u64})
                    } else if !swap_busy(r.swap) {break}
                }
                let _=controls.try_send(AuthControl {id:i,accept:false})
                std.tasks.Task.join_ok(move task)
            }
            let _=replies.try_recv()
            std.sync.Channel.release(move controls)
            std.sync.Channel.release(move replies)
            std.sync.Channel.release(move requests)
            std.sync.Channel.release(move results)
            std.sync.Channel.release(move jobs)
            std.sync.Channel.release(move returns)
            std.sync.Channel.release(move authjobs)
            assert ok
        }
    }
}
'''.replace('@N@',str(len(new)))

class Stress(fixture['Panel']):
    def reply(self, body, code=200, **headers):
        size=len(body if isinstance(body,(str,bytes)) else json.dumps(body))
        self.server.max_reply=max(size,self.server.max_reply)
        super().reply(body,code,**headers)

    def dispatch(self,body):
        s=self.server
        if self.path=='/auth' and body is None:
            if s.round: report(s)
            s.started=time.monotonic()
            s.stats=Counter()
            s.max_reply=s.max_payload=0
            s.sizes=[]
            s.accepted=[]
            s.deleted=[]
            s.reverse=[]
        s.stats[self.command+' '+self.path]+=1
        if self.path=='/auth':
            super().dispatch(body)
            s.routes=base.copy()
            s.saved=base.copy()
            return
        if self.path not in ('/rci/','/rci/parse'):return super().dispatch(body)
        assert self.headers.get('Cookie')=='sid=verified'
        commands=[c['parse'] for c in body] if isinstance(body,list) else [body]
        s.max_payload=max(s.max_payload,int(self.headers['Content-Length']))
        assert 1<=len(commands)<=32 and s.max_payload<=32768
        ack=[]
        if commands[0].startswith('ip route '):s.sizes.append(len(commands))
        if commands[0].startswith('no ip route '):s.reverse.append(len(commands))
        for cmd in commands:
            status='message'
            if cmd.startswith('ip route '):
                assert cmd in new and cmd not in s.routes
                if s.round in (2,4) and len(s.accepted)>=67:status='error'
                else:s.routes.append(cmd);s.accepted.append(cmd)
            elif cmd.startswith('no ip route '):
                line=cmd[3:]+' auto reject'
                assert s.round in (2,4) and line in s.accepted
                if s.round==4 and len(s.deleted)>=5:status='error'
                else:
                    s.routes.remove(line)
                    s.deleted.append(line)
            else:
                assert cmd=='system configuration save' and not isinstance(body,list) and s.round not in (2,4)
                assert len(s.accepted)==len(new) and set(s.accepted)==new and not s.stats['save']
                s.saved=s.routes.copy()
                s.stats['save']=1
                if s.round==3:return
            ack.append(dict(parse=dict(status=[dict(status=status)])))
        self.reply(ack if isinstance(body,list) else ack[0]['parse'])

def report(s):
    print('case',s.round,'seconds',round(time.monotonic()-s.started,2),'requests',sum(s.stats.values())-s.stats['save'],
          'batch count',len(s.sizes),'last',s.sizes[-1:] ,'max post / reply',s.max_payload,s.max_reply,
          'undo batches',s.reverse,'added / undone',len(s.accepted),len(s.deleted),'running / saved',len(s.routes),len(s.saved),dict(s.stats),flush=True)
    assert s.stats['GET /auth']==s.stats['POST /auth']==1
    if s.round==4:
        assert not s.stats['save'] and s.saved==base and s.reverse==[32]
        assert s.routes==base+s.accepted[:-5] and s.deleted==s.accepted[::-1][:5]
        return
    assert s.routes==s.saved and s.stats['GET /ci/startup-config.txt']>=3
    if s.round==2:
        assert not s.stats['save'] and s.routes==base and s.reverse==[32,32,3] and len(s.accepted)==67 and s.deleted==s.accepted[::-1]
    else:
        assert s.stats['save']==1 and len(s.routes)==len(new)+len(base) and set(s.routes)==set(base)|new
        assert s.sizes==[min(32,len(new)-n) for n in range(0,len(new),32)]

with HTTPServer(('127.0.0.1',0),Stress) as server,tempfile.TemporaryDirectory() as d:
    server.refusals=server.flashed=server.queue=False
    server.round=server.calls=0
    src=fixture['stage_loopback'](Path(d),server.server_port)
    (src/'ten.json').write_text(json.dumps(catalog))
    (src/'stress.blood').write_text(worker)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        subprocess.run(['blood','--db',str(Path(d)/'db'),'test','stress.blood','--timeout','240'],cwd=src,check=True,timeout=420)
        assert server.round==4
        report(server)
    finally:
        server.shutdown()
        thread.join()
