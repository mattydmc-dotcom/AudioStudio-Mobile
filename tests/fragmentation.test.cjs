const assert=require('node:assert/strict');
const {test}=require('node:test');
const fs=require('node:fs');
const P=require('../fragmentation-package.js');
const cover=new Blob([fs.readFileSync(__dirname+'/../apple-touch-icon-v2.png')],{type:'image/png'});
const audio=new File([new Uint8Array([1,2,3,4])],'demo.mp3',{type:'audio/mpeg'});
const chapters=P.parseChapters('Timestamp;Title\n00:00:15;B\n00:00:00;A');
const opts={episode:'1',audio,cover,chapters,duration:30};
test('round trip preserves original bytes and timestamps',async()=>{
 const result=await P.read(await P.build(opts));
 assert.equal(result.manifest.episode,'001');
 assert.deepEqual(result.manifest.chapters,chapters);
 assert.deepEqual(Buffer.from(await result.cover.arrayBuffer()),Buffer.from(await cover.arrayBuffer()));
 assert.deepEqual(Buffer.from(await result.audio.arrayBuffer()),Buffer.from(await audio.arrayBuffer()));
});
test('rejects duplicate and invalid timestamps',async()=>{
 assert.throws(()=>P.parseChapters('00:00:00 A\n00:00:00 B'));
 assert.throws(()=>P.parseChapters('00:61:00 A'));
 await assert.rejects(P.build({...opts,duration:15}));
});
test('rejects truncated package and corrupted PNG bytes',async()=>{
 const b=await P.build(opts);
 await assert.rejects(P.read(b.slice(0,-1)));
 const bytes=new Uint8Array(await b.arrayBuffer());bytes[8+audio.size+30]^=1;
 await assert.rejects(P.read(new Blob([bytes])),/PNG/);
 await assert.rejects(P.build({...opts,cover:cover.slice(0,-12)}),/PNG/);
});
test('rejects invalid manifest and signatures',async()=>{
 const b=await P.build(opts);
 const bytes=new Uint8Array(await b.arrayBuffer());bytes[0]=0;
 await assert.rejects(P.read(new Blob([bytes])));
 await assert.rejects(P.build({...opts,episode:'0'}));
});
