"""Build the real Cascade entry against the repository's isolated RCI panel."""
from http.server import HTTPServer
from pathlib import Path
import hashlib
import ipaddress
import json
import os
import runpy
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
ENTRY = 'cascade.candidate.main' if os.environ.get('CASCADE_TEST_CANDIDATE') == '1' else 'cascade.main'
FIXTURE = runpy.run_path(str(ROOT / 'scripts/test-rci-loopback.py'))
SWAP = runpy.run_path(str(ROOT / 'scripts/test-swap-rci.py'))
PACK = dict(id='Fixture/Boundary', name='Boundary', scope='Global', popular=False,
            ranges=[f'93.185.{i}.0/25' for i in range(1, 34)])
CATALOG = json.loads((ROOT / 'assets/route-catalog.json').read_text())
CATALOG['packs'].append(PACK)
SECRET = 'never-print-synthetic-secret'


def stage(root, port):
    src = FIXTURE['stage_loopback'](root, port)
    def patch(name, old, new):
        p = src / name
        text = p.read_text()
        assert old in text
        p.write_text(text.replace(old, new))
    patch('discovery.blood', 'probe_router(address:str) -> Option<str> { .None',
          'probe_router(address:str) -> Option<str> { .Some("Keenetic Alpha")')
    patch('agent-session.blood', 'agent_source() -> str {"rci"}', 'agent_source() -> str {"loopback"}')
    patch('agent-cli.blood', 'std.sys.home_dir() ?? return AgentReply {code:"home_unavailable"}', f'"{root}"')
    patch('status.blood', 'std.sys.home_dir() ?? ""', f'"{root}"')
    # Only the staged build can create a synthetic record. No fixture mode,
    # gateway override, credential input or test login in the delivered CLI.
    patch('cascade.blood', 'if args.len()>0u64 && args[0]=="--agent"', '''
        if args.len()==1u64 && args[0]=="--seed-test" {
            let job=AuthJob {id:1u64,home:"@HOME@",user:"admin",realm:"Keenetic Alpha",port:80u16,
                address:"192.168.44.1",pin:gateway_pin("192.168.44.1"),secret:std.bytes.Bytes.from_vec(std.bytes.of_str("@SECRET@"))}
            return if remember_router(job) {0u8} else {1u8}
        }
        if args.len()>0u64 && args[0]=="--agent"'''.replace('@HOME@', str(root)).replace('@SECRET@', SECRET))
    if ENTRY == 'cascade.candidate.main':
        # The legacy benchmark lives behind a separate production entry.
        # Enable only that comparator in the staged fixture, never in the app.
        patch('cascade.blood', 'if candidate && args.len()>0u64 && !previewChoice',
              'if candidate && args.len()>0u64 && !previewChoice && !(args.len()==1u64 && args[0]=="--diagnose")')
    (src / 'assets/route-catalog.json').write_text(json.dumps(CATALOG))
    exe = src / 'Cascade'
    subprocess.run([os.environ.get('BLOOD', str(Path.home() / '.blood/bin/blood')),
                    '--db', str(root / 'db'), 'build', ENTRY, '-o', str(exe)], cwd=src, check=True, timeout=300)
    return exe


class Panel(FIXTURE['Panel']):
    def dispatch(self, body):
        s, path = self.server, self.path
        s.requests.append((self.command, path))
        if path == '/auth' and body is None:
            return self.reply({}, 401, **{'WWW-Authenticate': 'x-ndw2-interactive', 'X-NDM-Realm': 'Keenetic Alpha',
                                      'X-NDM-Challenge': 'a'*32, 'Set-Cookie': 'sid=challenge'})
        if path == '/auth':
            assert body['password'] != SECRET
            if s.mode == 'reject_login':
                return self.reply({}, 401)
            return super().dispatch(body)
        assert self.headers.get('Cookie') == 'sid=verified'
        if s.mode=='outage' and s.writes:
            return
        if s.mode == 'deny':
            return self.reply({}, 403)
        if path in ('/rci/show/running-config', '/ci/startup-config.txt'):
            saved = path.startswith('/ci/')
            header = ['! $$$ Model: Alpha', '! $$$ Version: 5.2', 'interface ISP', '    ip global 32767',
                      '    up', 'interface Bridge0', '    up', 'ip nat Bridge0']
            if s.mode != 'setup':
                header += ['interface Wireguard1', '    ip global 8191', '    wireguard peer old',
                           '        endpoint 203.0.113.2:51820', '        allow-ips 0.0.0.0 0.0.0.0',
                           '        connect', '    up']
            header += ['user secret ' + SECRET] + (s.saved if saved else s.routes) + ['!']
            return self.reply('\r\n'.join(header)+'\r\n' if saved else dict(message=header))
        if path == '/rci/show/interface' and s.mode in ('multi', 'setup', 'offline'):
            rows = {k: dict(id=k, type='Wireguard', state='up', connected='no' if s.mode=='offline' else 'yes',
                            description=SECRET) for k in ('Wireguard1', 'Wireguard2')}
            if s.mode == 'setup':
                rows = dict(ISP=dict(id='ISP', type='Ethernet', state='up'))
            return self.reply(rows)
        if path == '/rci/show/ip/route':
            rows = [dict(destination='0.0.0.0/0', gateway='192.0.2.1', interface='ISP', flags='UG', metric=10)]
            for line in s.routes:
                if not line.startswith('ip route ') or s.mode == 'inactive':
                    continue
                args = line.split()
                mask = '32' if args[3].startswith('Wireguard') else args[3]
                rows.append(dict(destination=str(ipaddress.ip_network(args[2]+'/'+mask)), gateway='0.0.0.0',
                                 interface='Wireguard1', flags='UH', metric=10))
            return self.reply(rows)
        if path == '/rci/show/ip/name-server':
            dns = {'1.1.1.1'} | {x.split()[2] for x in s.routes if x.startswith('ip name-server ')}
            return self.reply(dict(server=[dict(address=ip) for ip in sorted(dns)]))
        if path == '/rci/tools/ping':
            assert body and body['source']=='Wireguard1'
            return self.reply(dict(message=['84 bytes from 1.1.1.1: time=8 ms',
                                             '1 packets transmitted, 1 packets received, 0% packet loss,']))
        if path not in ('/rci/', '/rci/parse'):
            assert self.command == 'GET' or path == '/rci/components/list'
            return super().dispatch(body)
        commands = [c['parse'] for c in body] if isinstance(body, list) else [body]
        assert 1 <= len(commands) <= 32
        s.batches.append(len(commands))
        ack = []
        for cmd in commands:
            s.writes.append(cmd)
            status = 'message'
            if cmd.startswith(('ip route ', 'ip name-server ')):
                assert cmd not in s.routes
                if s.mode in ('reject33', 'undo_loss') and len(s.routes)==32:
                    status = 'error'
                else:
                    s.routes.append(cmd)
                if s.mode in ('batch_loss','outage') and len(s.routes)==5:
                    return
            elif cmd.startswith('no ip route '):
                s.routes.remove(cmd[3:]+' auto reject')
                if s.mode=='undo_loss' and len(s.routes)==29:
                    return
            else:
                assert cmd=='system configuration save'
                s.saved=s.routes.copy()
                if s.mode=='save_loss':
                    return
            ack.append(dict(parse=dict(status=[dict(status=status)])))
        self.reply(ack if isinstance(body,list) else ack[0]['parse'])


def reset(s, mode='normal', routes=()):
    s.mode=mode
    s.refusals=s.flashed=s.queue=False
    s.calls=s.round=1
    s.routes=list(routes)
    s.saved=s.routes.copy()
    s.writes, s.requests, s.batches = [], [], []


def measure(run, s):
    """Compare the retained text command and the inputs for a named review."""
    import http.client
    enc=None
    if os.environ.get('CASCADE_COUNT_TOKENS')=='1':
        import tiktoken
        enc=tiktoken.get_encoding('o200k_base')

    def report(name, calls, replies, start, ms):
        payload=b''.join(replies)
        tokens=len(enc.encode(payload.decode())) if enc else 'n/a'
        print('MEASURE',name,'calls',calls,'bytes',len(payload),'tokens',tokens,
              'HTTP',len(s.requests)-start,'ms',ms,flush=True)

    pack=next(p for p in CATALOG['packs'] if p['name']=='YouTube')
    wanted=list(map(ipaddress.ip_network, pack['ranges']))
    base=list(ipaddress.collapse_addresses(wanted))[:16]
    base.extend(ipaddress.ip_network(f'198.18.{i//256}.{i%256}/32') for i in range(581-len(base)))
    routes=['ip route '+str(n.network_address)+(' '+str(n.netmask) if n.prefixlen<32 else '')+
            ' Wireguard1 auto reject' for n in base]
    reset(s,routes=routes)
    start=len(s.requests)
    diag,ms=run('--diagnose',data=b'192.168.44.1\nadmin\n'+SECRET.encode())
    assert diag.returncode==0 and b'581' in diag.stdout
    report('legacy-diagnose',1,[diag.stdout],start,ms)
    # Synthetic existing-session comparison. Project just destinations from
    # a single-target fixture. Never emit config, auth or the actual payloads.
    before=time.monotonic()
    def read(path):
        c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=5)
        c.request('GET',path,headers={'Cookie':'sid=verified'})
        response=c.getresponse()
        assert response.status==200
        data=response.read()
        c.close()
        return data
    def networks(lines):
        nets=[]
        for line in lines:
            if line.startswith('ip route '):
                a=line.split()
                mask='32' if a[3]=='Wireguard1' else a[3]
                nets.append(str(ipaddress.ip_network(a[2]+'/'+mask)))
        return sorted(nets)
    running=networks(json.loads(read('/rci/show/running-config'))['message'])
    saved=networks(read('/ci/startup-config.txt').decode().splitlines())
    active=sorted(r['destination'] for r in json.loads(read('/rci/show/ip/route')) if r['interface']=='Wireguard1')
    assert running==saved==active and len(active)==581
    # A focused caller could compare these three lists locally and return only
    # the distinct relevant inputs. Also count that cheaper baseline.
    def encode(data):
        return json.dumps(data,separators=(',',':')).encode()
    relevant=[str(n) for n in base if any(n.overlaps(w) for w in wanted)]
    raw=[diag.stdout]+[encode(x) for x in (pack['ranges'],running,saved,active)]
    focused=[diag.stdout,encode(pack['ranges']),encode(relevant)]
    ms+=round((time.monotonic()-before)*1000)
    report('diagnose+pack+3-projections',5,raw,start,ms)
    report('batched-filtered-inputs',1,focused,start,ms)
    start=len(s.requests)
    status,ms=run('--agent','status')
    assert status.returncode==0 and json.loads(status.stdout)['state']['routes']==581
    report('status',1,[status.stdout],start,ms)
    start=len(s.requests)
    result,ms=run('--agent','plan','routes','YouTube')
    data=json.loads(result.stdout)
    assert result.returncode==0 and data['code']=='planned' and not s.writes
    coverage=data['state']['coverage'][0]
    count=sum(any(w.subnet_of(n) for n in base) for w in wanted)
    assert coverage['active']==coverage['configured']==count and coverage['aligned']
    expected=sorted(ipaddress.collapse_addresses(w for w in wanted if not any(w.subnet_of(n) for n in base)))
    assert data['change']['count']==len(expected)
    assert data['change']['digest']==hashlib.sha256(encode(list(map(str,expected)))).hexdigest()
    report('plan-youtube',1,[result.stdout],start,ms)
    print('ORACLE',count,'of',len(wanted),'covered, exact additions',len(expected))
    # Exercise exactly that reviewed delta and a subsequent fresh plan.
    applied,_=run('--agent','apply',data['change']['ticket'],'--confirm')
    receipt=json.loads(applied.stdout)
    assert applied.returncode==0 and receipt['code']=='applied'
    assert receipt['change']['digest']==data['change']['digest'] and receipt['change']['confirmed']==len(expected)
    assert receipt['state']['coverage'][0]['active']==len(wanted)
    assert networks(s.saved)==sorted(running+list(map(str,expected))) and s.routes==s.saved
    writes=len(s.writes)
    again,_=run('--agent','plan','routes','YouTube')
    assert again.returncode==0 and json.loads(again.stdout)['code']=='noop' and len(s.writes)==writes
    if enc:
        skill=(ROOT/'.agents/skills/cascade-router/SKILL.md').read_text()
        print('SKILL',len(skill.encode()),'bytes',len(enc.encode(skill)),'tokens')
    reset(s)


def suite(exe, s, root):
    def run(*args, data=b''):
        t=time.monotonic()
        result=subprocess.run([exe,*args], cwd=exe.parent, input=data, capture_output=True,
                              env={**os.environ,'HOME':str(root)}, timeout=60)
        for marker in (SECRET, SWAP['KEY'], 'sid=', 'wireguard peer', 'X-NDM', 'PrivateKey', str(root)):
            assert marker.encode() not in result.stdout+result.stderr, 'sensitive output'
        return result, round((time.monotonic()-t)*1000)
    def cli(code,*args):
        writes = len(s.writes)
        start = len(s.requests)
        result, ms=run('--agent',*args)
        assert result.stdout.count(b'\n')==1 and len(result.stdout)<=12289, (result.returncode,result.stderr[:150])
        r=json.loads(result.stdout)
        assert r['schema']=='cascade.agent.v1' and r['code']==code, (args[0],code,r)
        expected = 0 if code in ('help','services','discovered','status','planned','preview','noop','applied','verified_after_loss') else 2 if code=='invalid_arguments' else 4 if code in ('partial','unconfirmed') else 3
        assert result.returncode==expected
        if args[0]!='apply':
            assert len(s.writes)==writes
            assert not any(path=='/rci/tools/ping' for _,path in s.requests[start:])
        if r['state']:
            assert r['source']=='loopback' and r['sampled']>0
        print(args[0],code,len(result.stdout),'bytes',len(s.requests)-start,'HTTP',ms,'ms',flush=True)
        return r
    def plan():
        r=cli('planned','plan','routes','Boundary','Boundary','--details')
        assert r['change']['count']==33 and r['change']['items']==PACK['ranges'][:32]
        assert r['change']['digest']==hashlib.sha256(json.dumps(PACK['ranges'],separators=(',',':')).encode()).hexdigest()
        return r['change']['ticket']
    def apply(ticket,code):
        return cli(code,'apply',ticket,'--confirm','--details')

    reset(s)
    cli('help','help')
    cli('services','services','youtube')
    cli('invalid_arguments','apply','0'*64)
    cli('invalid_arguments','status','--password','redacted')
    cli('unknown_service','plan','routes','YouTube','unknown-service')
    assert not s.requests
    cli('auth_required','status')
    assert run('--seed-test')[0].returncode==0
    cli('discovered','discover')
    measure(run,s)
    assert cli('status','status','--details')['info']
    cli('status','status','YouTube','Telegram')
    ticket=plan()
    assert cli('planned','details',ticket,'--offset','32')['change']['items']==PACK['ranges'][32:]
    assert apply(ticket,'applied')['change']['confirmed']==33
    assert s.batches==[32,1,1] and s.routes==s.saved and len(s.routes)==33
    calls=len(s.requests)
    apply(ticket,'stale_plan')
    assert len(s.requests)==calls
    cli('noop','plan','routes','Boundary')
    assert len(s.writes)==34
    s.mode='inactive'
    cli('active_diverged','plan','routes','Boundary')
    s.mode='normal'
    s.saved=[]
    cli('saved_diverged','plan','routes','Boundary')
    reset(s)
    ticket=plan()
    current=plan()
    apply(ticket,'stale_plan')
    s.routes.append('ip route 93.184.216.41 Wireguard1 auto reject')
    s.saved=s.routes.copy()
    apply(current,'stale_plan')
    assert not s.writes
    reset(s,'multi')
    cli('select_target','plan','routes','Boundary')
    cli('single_tunnel_required','plan','optimize')
    cli('planned','plan','routes','Boundary','--target','Wireguard1')
    reset(s,'offline')
    cli('tunnel_not_online','plan','routes','Boundary','--target','Wireguard1')
    reset(s)
    cli('preview','plan','update','dns-tls')
    cli('existing_tunnel','plan','setup')
    cli('profile_required','plan','replace')
    profile=root/'secret.conf'
    profile.write_text(SWAP['PROFILE'])
    cli('preview','plan','replace','--profile',str(profile))
    reset(s,'setup')
    cli('preview','plan','setup','Telegram','--profile',str(profile))
    for mode,code,left in [('reject33','rolled_back',0),('undo_loss','partial',29),('batch_loss','partial',5),('save_loss','verified_after_loss',33)]:
        reset(s,mode)
        ticket=plan()
        result=apply(ticket,code)
        assert result['change']['confirmed']==left and len(s.routes)==left
        if code=='partial':
            assert result['change']['observed']['items']==PACK['ranges'][:left]
            assert result['state']['saved']=='diverged'
        if code=='rolled_back':
            assert result['change']['rollback']=='verified' and s.saved==s.routes
        assert len(s.writes)==len(set(s.writes)) and len(s.saved)==(33 if mode=='save_loss' else 0)
        apply(ticket,'stale_plan')
    reset(s,'outage')
    ticket=plan()
    assert apply(ticket,'unconfirmed')['change']['confirmed'] is None
    assert len(s.writes)==5
    for p in (root/'.cascade-auth').glob('*.pause'):
        os.utime(p,(1,1))
    s.mode='normal'
    assert cli('status','status','Boundary')['state']['saved']=='diverged'
    apply(ticket,'stale_plan')
    assert len(s.writes)==5
    reset(s)
    ticket=plan()
    file=next((root/'.cascade-auth').glob('*.review'))
    assert SECRET not in file.read_text() and file.stat().st_mode & 0o777==0o600
    if os.name!='nt':
        file.chmod(0o644)
        apply(ticket,'stale_plan')
        file.chmod(0o600)
    # A changed cached range under an unchanged catalog commit invalidates review.
    cache=root/'.cascade-route-catalog.json'
    altered=json.loads(json.dumps(CATALOG))
    altered['packs'][-1]['ranges'][0]='93.185.200.0/25'
    cache.write_text(json.dumps(altered))
    apply(ticket,'stale_plan')
    cache.unlink()
    apply(ticket,'stale_plan')
    assert not s.writes
    cli('dns_requires_routes','plan','optimize','dns')
    plan_dns=cli('planned','plan','optimize')
    r=apply(plan_dns['change']['ticket'],'applied')
    assert r['change']['confirmed']==10 and not s.saved and len(s.routes)==10
    reset(s,'deny')
    cli('access_denied','status')
    calls=len(s.requests)
    cli('auth_paused','status')
    assert len(s.requests)==calls
    for p in (root/'.cascade-auth').glob('*.pause'):
        os.utime(p,(1,1))
    reset(s,'reject_login')
    cli('auth_required','status')
    assert len(s.requests)==2 and len(list((root/'.cascade-routers').iterdir()))==1
    for p in (root/'.cascade-auth').glob('*.pause'):
        os.utime(p,(1,1))
    reset(s)
    cli('status','status')
    print('CLI loopback OK')


if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Panel) as server, tempfile.TemporaryDirectory(prefix='cascade-agent-') as name:
        root=Path(name)
        exe=stage(root,server.server_port)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            suite(exe,server,root)
        finally:
            server.shutdown()
            thread.join()
