"""Stress test for the production player. The fixture is synthetic silence, not music."""
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

fixture=Path('/tmp/audiostudio-long.mp3')
hours=int(os.environ.get('TEST_HOURS','5'))
seconds=hours*3600
assert fixture.stat().st_size >= seconds*40000*.98, fixture.stat().st_size
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844})
    page=ctx.new_page()
    page.set_default_timeout(120000)
    errors=[]
    dialogs=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    def dialog(d):
        dialogs.append(d.message)
        d.accept()
    page.on('dialog',dialog)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate('navigator.serviceWorker.ready')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    page.locator('#nav button[data-page="DJ Set"]').click()
    start=time.monotonic()
    page.locator('#import').set_input_files(str(fixture))
    page.wait_for_function("items.some(x=>x.source==='dj-audio'&&x.name==='audiostudio-long.mp3')", timeout=180000)
    print(f'IMPORT {fixture.stat().st_size} bytes, {time.monotonic()-start:.2f} seconds',flush=True)
    item_id=page.evaluate("items.find(x=>x.name==='audiostudio-long.mp3').id")
    page.locator('[data-id="'+item_id+'"]').click()
    page.wait_for_function('audio.readyState>=1 && Number.isFinite(audio.duration) && !audio.paused')
    duration=page.evaluate('audio.duration')
    assert abs(duration-seconds)<2,(duration,seconds)
    print(f'DURATION {duration:.3f}s',flush=True)
    assert page.locator('#player.expanded').is_visible()
    page.locator('#expandPlayer').click()
    page.locator('#chapterText').evaluate("(el)=>{el.closest('details').open=true;}")
    chapter_times=[0,3600,seconds//2,seconds-60]
    def label(t):return f'{t//3600:02}:{t//60%60:02}:{t%60:02}'
    page.locator('#chapterText').fill('\n'.join(f'{label(t)} Checkpoint {i}' for i,t in enumerate(chapter_times)))
    page.locator('#saveChapters').click()
    page.wait_for_function('current.chapters.length===4')
    page.locator('#expandPlayer').click()
    for i,t in enumerate(chapter_times[1:],1):
        page.locator(f'#fullChapters [data-time="{t}"]').click()
        page.wait_for_function("t=>Math.abs(audio.currentTime-t)<2 && !audio.seeking && !audio.paused",arg=t)
        assert page.locator('#currentChapter').inner_text()==f'Checkpoint {i}'
        print(f'SEEK {label(t)} OK',flush=True)
    page.locator('#play').click()
    position=page.evaluate('audio.currentTime')
    page.wait_for_function("id=>Math.abs(+localStorage.getItem('pos:'+id)-audio.currentTime)<2",arg=item_id)
    ctx.set_offline(True)
    page.reload()
    page.wait_for_function("id=>items.some(x=>x.id===id)",arg=item_id)
    page.locator('#nav button[data-page="DJ Set"]').click()
    page.locator('[data-id="'+item_id+'"]').click()
    page.wait_for_function('audio.readyState>=1 && !audio.paused && !audio.seeking')
    page.wait_for_function("t=>Math.abs(audio.currentTime-t)<3",arg=position)
    assert page.evaluate('current.blob.size')==fixture.stat().st_size
    assert page.evaluate('current.chapters.length')==4
    page.locator('#forward').click()
    page.wait_for_function("t=>audio.currentTime>=t+28 && !audio.seeking",arg=position)
    page.locator('#back').click()
    page.wait_for_function("t=>Math.abs(audio.currentTime-t)<4 && !audio.seeking",arg=position)
    assert not errors,errors
    assert not dialogs,dialogs
    print(f'PASS: {hours}h / 320 kbps; offline import persistence, seek, chapters, resume, +/-30s',flush=True)
    browser.close()
