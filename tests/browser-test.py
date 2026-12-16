from playwright.sync_api import sync_playwright
from pathlib import Path
import base64

with sync_playwright() as pw:
    Path('artifacts').mkdir(exist_ok=True)
    browser=pw.chromium.launch(args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844})
    page=ctx.new_page()
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    dialogs=[]
    def ondialog(d):
        dialogs.append(d.message)
        d.accept()
    page.on('dialog',ondialog)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate('navigator.serviceWorker.ready')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    assert page.title()=='AudioStudio Mobile 0.4.4'

    # Atmosphere layout checks on a phone-sized viewport.
    assert page.locator('#quickNav').is_hidden()
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")== '#648575'
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path='artifacts/01-home-empty.png')
    page.locator('#nav button[data-page="DJ Set"]').click()
    cover='data:image/png;base64,'+base64.b64encode(Path(__file__).parent.parent.joinpath('apple-touch-icon-v2.png').read_bytes()).decode()
    def build(duration, names):
        result=page.evaluate('''async ({duration,names,cover})=>{
          const rate=8000, n=rate*duration, b=new ArrayBuffer(44+n*2),v=new DataView(b);
          const str=(p,s)=>[...s].forEach((c,i)=>v.setUint8(p+i,c.charCodeAt(0)));
          str(0,'RIFF');v.setUint32(4,36+n*2,true);str(8,'WAVE');str(12,'fmt ');
          v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
          v.setUint32(24,rate,true);v.setUint32(28,rate*2,true);v.setUint16(32,2,true);
          v.setUint16(34,16,true);str(36,'data');v.setUint32(40,n*2,true);
          const audio=new File([b],'fixture.wav',{type:'audio/wav'});
          const chapters=FragmentationPackage.parseChapters(names);
          const pkg=await FragmentationPackage.build({episode:'998',duration,audio,cover:await(await fetch(cover)).blob(),chapters});
          return Array.from(new Uint8Array(await pkg.arrayBuffer()));
        }''',{'duration':duration,'names':names,'cover':cover})
        return bytes(result)
    def upload(data):
        page.locator('#fragmentationPackage').set_input_files({'name':'test.frepisode','mimeType':'application/octet-stream','buffer':data})
        page.wait_for_function('!importingEpisode')
    p1=build(12,'00:00:00 First\n00:00:05 Second')
    upload(p1)
    page.wait_for_function("items.some(x=>x.id==='fragmentation-998')")
    assert page.evaluate("items.find(x=>x.id==='fragmentation-998').episodeArt")==cover
    page.locator('[data-id="fragmentation-998"]').first.click()
    page.wait_for_function('audio.readyState>=1')
    assert page.locator('#player.expanded').is_visible()
    assert page.locator('#back').is_visible()
    page.locator('#expandPlayer').click()
    # Compact mini player and single navigation must not overlap.
    mini=page.locator('#player').bounding_box()
    nav=page.locator('#nav').bounding_box()
    assert mini['height'] <= 80 and mini['y']+mini['height'] <= nav['y']+1
    assert page.locator('#playerArt').is_visible()
    assert page.locator('#playerArtist').is_visible()
    assert page.locator('#back').is_hidden()
    page.screenshot(path='artifacts/02-dj-set.png')
    page.locator('#expandPlayer').click()
    assert page.locator('#back').is_visible()
    assert page.locator('#forward').is_visible()
    page.screenshot(path='artifacts/03-expanded.png')
    page.locator('#fullChapters [data-time="5"]').click()
    page.wait_for_function('audio.currentTime>=5 && document.querySelector("#currentChapter").textContent==="Second"')
    page.locator('#play').click()
    page.locator('#expandPlayer').click()
    # Inject a failed database save; previous state must survive.
    p2=build(8,'00:00:00 New\n00:00:03 Next')
    page.evaluate("()=>{window.originalSave=save;save=async()=>{throw Error('test forced failure')};}")
    upload(p2)
    assert page.evaluate("current.id==='fragmentation-998' && audio.currentTime>=5 && items.find(x=>x.id==='fragmentation-998').chapters[0].name==='First'")
    assert 'test forced failure' in dialogs[-1]
    page.evaluate('()=>{save=window.originalSave;}')
    upload(p2)
    assert page.evaluate("items.filter(x=>x.id==='fragmentation-998').length===1 && items.find(x=>x.id==='fragmentation-998').chapters[0].name==='New' && +localStorage.getItem('pos:fragmentation-998')>=5")
    page.locator('#nav button[data-page="Home"]').click()
    assert page.locator('.episodeArt').get_attribute('src')==cover
    page.screenshot(path='artifacts/04-home-filled.png')
    for width in [320,390,430]:
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        assert page.locator('#nav').bounding_box()['width']<=width
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#nav button[data-page="Libreria"]').click()
    page.screenshot(path='artifacts/05-library.png')
    page.locator('#nav button[data-page="Impostazioni"]').click()
    def colors():
        return page.evaluate("""()=>[getComputedStyle(document.body).backgroundColor,getComputedStyle(document.querySelector('nav button.active')).backgroundColor,getComputedStyle(document.querySelector('#player')).getPropertyValue('--player-base'),getComputedStyle(document.querySelector('#player')).getPropertyValue('--player-control')]""")
    default_colors=colors()
    seen=[default_colors]
    for accent in ['#DDB578','#B3A1C7','#508BA5','#B87990']:
        page.locator('[data-color="'+accent+'"]').click()
        assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()")==accent
        assert all(x!=y for x,y in zip(colors(),default_colors))
        assert colors() not in seen
        seen.append(colors())
    page.locator('#color').evaluate("(el)=>{el.value='#c74268';el.dispatchEvent(new Event('change',{bubbles:true}));}")
    assert colors() not in seen
    custom=colors()
    page.reload()
    page.wait_for_function("items.some(x=>x.id==='fragmentation-998')")
    page.locator('#nav button[data-page="Impostazioni"]').click()
    assert colors()==custom
    page.locator('[data-color="#DDB578"]').click()
    page.locator('#nav button[data-page="Home"]').click()
    assert page.locator('.episodeArt').get_attribute('src')==cover
    page.screenshot(path='artifacts/06-amber-home.png')
    page.locator('.episodePlay').click()
    assert page.locator('#player.expanded').is_visible()
    assert page.locator('#playerArt img').get_attribute('src')==cover
    page.screenshot(path='artifacts/07-amber-player.png')
    page.locator('#play').click()
    page.locator('#expandPlayer').click()
    page.locator('#nav button[data-page="Impostazioni"]').click()
    page.locator('#mode').select_option('dark')
    assert page.evaluate("document.documentElement.style.colorScheme")=='dark'
    page.locator('#mode').select_option('light')
    page.locator('[data-color="#648575"]').click()
    assert page.evaluate("localStorage.accent")=='#648575'
    page.locator('#nav button[data-page="Home"]').click()
    assert page.locator('.episodeArt').get_attribute('src')==cover
    ctx.set_offline(True)
    page.reload()
    page.wait_for_function("items.some(x=>x.id==='fragmentation-998')")
    page.locator('.episodePlay').click()
    page.wait_for_function('audio.readyState>=1 && !audio.paused && audio.currentTime>=5')
    assert page.locator('#player.expanded').is_visible()
    page.locator('#expandPlayer').click()
    page.locator('#play').click()
    page.locator('#play').click()
    assert page.locator('#player:not(.expanded)').is_visible()
    # Ordinary audio and playlist starts must also open full-screen.
    page.locator('#nav button[data-page="Libreria"]').click()
    import io, wave
    wav=io.BytesIO()
    with wave.open(wav,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(bytes(8000*2*10))
    page.locator('#import').set_input_files([{'name':'A.wav','mimeType':'audio/wav','buffer':wav.getvalue()},{'name':'B.wav','mimeType':'audio/wav','buffer':wav.getvalue()}])
    page.wait_for_function('items.filter(x=>!x.frag).length===2')
    page.locator('#libraryTracks [data-id]').first.click()
    assert page.locator('#player.expanded').is_visible()
    page.locator('#expandPlayer').click()
    page.evaluate("()=>{playlists.push({name:'Test',ids:items.filter(x=>!x.frag).map(x=>x.id)});persist();}")
    page.locator('#nav button[data-page="Playlist"]').click()
    page.locator('[data-pl]').first.click()
    assert page.locator('#player.expanded').is_visible()
    page.locator('#expandPlayer').click()
    page.evaluate("()=>{audio.dispatchEvent(new Event('ended'))}")
    page.wait_for_function('current.id===activePlaylist.ids[1]')
    assert page.locator('#player:not(.expanded)').is_visible()
    # Raw sets have their own visible importer and do not replace the Fragmentation hero.
    page.locator('#nav button[data-page="DJ Set"]').click()
    assert page.get_by_label('Importa DJ set',exact=True).is_visible()
    assert page.get_by_label('Importa episodio ufficiale',exact=True).is_visible()
    page.locator('#import').set_input_files({'name':'Work In Progress.wav','mimeType':'audio/wav','buffer':wav.getvalue()})
    page.wait_for_function("items.some(x=>x.frag&&x.source==='dj-audio'&&x.name==='Work In Progress.wav')")
    assert page.locator('.setCard').count()==2
    raw_id=page.evaluate("items.find(x=>x.source==='dj-audio').id")
    page.locator('[data-id="'+raw_id+'"]').click()
    assert page.locator('#player.expanded').is_visible()
    assert page.locator('#playerArtist').inner_text()=='DJ Set'
    page.locator('#expandPlayer').click()
    page.locator('#nav button[data-page="Home"]').click()
    assert page.locator('.episodeArt').get_attribute('src')==cover
    assert page.locator('.episodeInfo p').inner_text()=='Episode 998'
    page.locator('#nav button[data-page="Libreria"]').click()
    assert not page.locator('#libraryTracks [data-id="'+raw_id+'"]').count()
    page.reload()
    page.wait_for_function("items.some(x=>x.source==='dj-audio')")
    page.locator('#nav button[data-page="DJ Set"]').click()
    assert page.locator('.setCard').count()==2
    page.screenshot(path='artifacts/08-dj-imports.png')
    # Bluetooth diagnostics are opt-in, local, bounded and do not change playback.
    page.locator('#nav button[data-page="Impostazioni"]').click()
    page.locator('#audioLogToggle').evaluate("(el)=>{el.closest('details').open=true;}")
    page.locator('#audioLogToggle').click()
    assert page.evaluate("localStorage.getItem('audio-diagnostic-enabled')")=='1'
    page.locator('#nav button[data-page="DJ Set"]').click()
    page.locator('[data-id="'+raw_id+'"]').click()
    page.wait_for_function('audio.readyState>=1&&!audio.paused')
    page.locator('#play').click()
    page.wait_for_function("getAudioLog().some(x=>x.event==='audio:pause')")
    page.evaluate("remotePlay()")
    page.wait_for_function("getAudioLog().some(x=>x.event==='remote:play-resolved')")
    page.locator('#play').click()
    page.locator('#expandPlayer').click()
    page.locator('#nav button[data-page="Impostazioni"]').click()
    page.locator('#audioLogToggle').evaluate("(el)=>{el.closest('details').open=true;}")
    assert 'remote:play' in page.locator('#audioLogText').input_value()
    page.locator('#audioLogToggle').click()
    assert page.evaluate("localStorage.getItem('audio-diagnostic-enabled')") is None
    assert not errors,errors
    print('PASS: offline reload, audio, artwork, theme independence, chapter seek, failed update, replacement, no duplicate, resume; no JS errors.')
    browser.close()
