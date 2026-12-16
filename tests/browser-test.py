from playwright.sync_api import sync_playwright
from pathlib import Path
import base64

with sync_playwright() as pw:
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
    assert page.title()=='AudioStudio Mobile 0.3.3'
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
    page.locator('#expandPlayer').click()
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
    page.locator('#nav button[data-page="Impostazioni"]').click()
    page.locator('[data-color="#DDB578"]').click()
    page.locator('#nav button[data-page="Home"]').click()
    assert page.locator('.episodeArt').get_attribute('src')==cover
    ctx.set_offline(True)
    page.reload()
    page.wait_for_function("items.some(x=>x.id==='fragmentation-998')")
    page.locator('.episodePlay').click()
    page.wait_for_function('audio.readyState>=1 && !audio.paused && audio.currentTime>=5')
    assert not errors,errors
    print('PASS: offline reload, audio, artwork, theme independence, chapter seek, failed update, replacement, no duplicate, resume; no JS errors.')
    browser.close()
