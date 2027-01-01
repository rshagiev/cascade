"""Generate an isolated Blood source tree. No edits to the checkout or running app."""
from pathlib import Path
import sys,re,shutil
src,out=map(lambda s:Path(s).resolve(),sys.argv[1:3])
version=sys.argv[3]
if not re.fullmatch(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}',version): raise ValueError('stable version required')
s=(src/'src/app/cascade.blood').read_text()
def sub(a,b):
 global s
 if s.count(a)!=1: raise ValueError('Review integration anchor '+a)
 s=s.replace(a,b)
sub('enum Msg {','enum Msg { AppUpdate,')
sub('struct State {','struct State { appRelease:AppRelease=AppRelease {},')
# Keep Cascade's own status expression, including the incoming document.
# Match the widget by ID, independently of copy and the order of its branches.
headers=re.findall(r'^\s*(v\.text\("demo",[^\n]*\))\s*$',s,re.M)
if len(headers)!=1: raise ValueError('Review header status slot')
sub(headers[0],'''if s.visualPreview || s.incoming!="" {
                '''+headers[0]+'''
            } else if release_busy(s) {
                v.text("release-progress","Загрузка…",small)
            } else if s.appRelease.phase!=.Quiet && release_safe(s) {
                let hoverUpdate=v.hover_within(v.scope_id().child("app-update"))
                let actionInk=v.style(ui.Style {color:.Some(if hoverUpdate {ink} else {red}),font:ui.Font.sized(12.0,ui.FACE_MONO)})
                v.row("app-update",ui.Box {w:.Fixed(104.0),h:.Fixed(34.0),align:.Center,justify:.End}) {mut v =>
                    v.on_click(.AppUpdate)
                    v.describe_click_label("Обновить Cascade")
                    v.text("release",if s.appRelease.phase==.Failed {"Повторить"} else {"Обновить"},actionInk)
                }
            }''')
sub('else {"Прототип · настройки не изменяются"}, small)','else if s.visualPreview {"Прототип · настройки не изменяются"} else {""}, small)')
# Insert a separate message arm. Do not split grouped no-op cases.
arms=re.findall(r'^        [^\n]*\.VisitSite => \{\}$',s,re.M)
if len(arms)!=1: raise ValueError('Review live reducer message arms')
sub(arms[0],'        .AppUpdate => release_request(mut s)\n'+arms[0])
sub('    if s.earth.active && ((msg is .Next)', '    if release_busy(s) && !(msg is .AuthPoll {..}) && !(msg is .SearchPoll {..}) {return move cmds}\n    if s.earth.active && ((msg is .Next)')
sub('        let catalogResults = std.sync.Channel.new<CatalogueReply>(1u64)','''        let releaseJobs=std.sync.Channel.new<str>(1u64)
        let releaseReplies=std.sync.Channel.new<ReleaseReply>(1u64)
        let releaseTool=if headless {""} else {release_tool()}
        let acknowledged=false
        let acknowledge=(std.sys.Env.var_non_empty("CASCADE_EXPECT_VERSION") ?? "")==APP_VERSION
        let catalogResults = std.sync.Channel.new<CatalogueReply>(1u64)''')
sub('            let catalogWorker=fork {','''            let releaseWorker=fork {
                loop {
                    let id=releaseJobs.recv() ?? break
                    let reply=release_fetch(releaseTool,id)
                    let _=releaseReplies.try_send(move reply)
                }
            }
            if releaseTool!="" && !acknowledge {let _=releaseJobs.try_send("")}
            let catalogWorker=fork {''')
sub('                if catalogResults.try_recv()', '''                if state.appRelease.phase==.Requested {
                    if releaseJobs.try_send(state.appRelease.id.clone()) is .Ok(_) {state.appRelease.phase=.Downloading}
                    else {state.appRelease.phase=.Failed}
                    scene.invalidate()
                }
                if releaseReplies.try_recv() is .Ok(reply) {
                    if reply.stage && state.appRelease.phase==.Downloading {
                        if release_safe(state) && release_launch(reply.value) {break}
                        state.appRelease.phase=.Failed
                    } else if !reply.stage && reply.value.len()==64u64 {
                        state.appRelease=AppRelease {phase:.Offered,id:reply.value.clone()}
                    }
                    scene.invalidate()
                }
                if catalogResults.try_recv()''')
sub('                if endpoint is .Some(listener) { serve_status(listener,state,started) }','''                if acknowledge && !acknowledged && !headless && sh.is_open() && state.earth.ready {
                    acknowledged=true
                    let _=std.sys.Stdio.write_out("cascade-ready/$APP_VERSION\\n") ?? ()
                }
                if endpoint is .Some(listener) { serve_status(listener,state,started) }''')
sub('            catalogJobs.close()','''            releaseJobs.close()
            std.tasks.Task.join_ok(move releaseWorker)
            catalogJobs.close()''')
sub('        std.sync.Channel.release(move catalogJobs)','''        std.sync.Channel.release(move releaseJobs)
        std.sync.Channel.release(move releaseReplies)
        std.sync.Channel.release(move catalogJobs)''')
out.mkdir(parents=True,exist_ok=False)
for f in [src/'package.blood', *(src/'src').rglob('*.blood'),src/'package.lock']:shutil.copyfile(f,out/f.name)
# Native document providers are package inputs on all desktop targets.
(out/'packaging').mkdir()
for name in ('documents.m','documents-stub.c','codec.c'):
 shutil.copyfile(src/'packaging'/name,out/'packaging'/name)
(out/'cascade.blood').write_text(s)
(out/'app-release.blood').write_text(Path(__file__).with_name('release.blood.in').read_text().replace('@VERSION@',version))
welcome=out/'welcome-motion.blood'
text=welcome.read_text()
label='v.text("notice","Прототип · настройки не изменяются",tiny)'
if label in text:
 welcome.write_text(text.replace(label,'if s.visualPreview {'+label+'}'))
if (src/'assets/cascade.ico').is_file():
 (out/'assets').mkdir()
 shutil.copyfile(src/'assets/cascade.ico',out/'assets/cascade.ico')
art=out/'animation-frames.blood'
text=art.read_text()
anchor='''    let argv=std.os.argv0_bytes() ?? return fallback
    let exe=argv.to_str() ?? return fallback'''
if text.count(anchor)!=1:raise ValueError('Review executable path resolution')
art.write_text(text.replace(anchor,'    let exe=app_executable()\n    if exe=="" {return fallback}'))
