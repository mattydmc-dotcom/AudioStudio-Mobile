const assert = require('node:assert/strict');
const {test} = require('node:test');
const fs = require('node:fs');
const {read,audio,mergePlaylists} = require('./library-package.js');
const track = {id:'track1',name:'test.wav',title:'Test',artist:'Artist',album:'Album',label:'',genre:'',mime:'audio/wav',digest:'a'.repeat(64),offset:8,size:4};
const manifest={version:1,tracks:[track],playlists:[{kind:'manual',id:'p1',name:'Playlist',track_ids:['track1']}]};
function pack(m) {
    const json=Buffer.from(JSON.stringify(m)), len=Buffer.alloc(4);len.writeUInt32LE(json.length);
    return new Blob(['ASLIB001',new Uint8Array([1,2,3,4]),json,len,'ASLIB001']);
}
test('reads package and exact audio bytes',async()=>{
    const file=pack(manifest),m=await read(file);
    assert.deepEqual(m,manifest);
    assert.deepEqual([...new Uint8Array(await audio(file,track).arrayBuffer())],[1,2,3,4]);
});
test('rejects invalid IDs, unknown playlist references and invalid data range',async()=>{
    for(const bad of [{...manifest,tracks:[{...track,id:'<bad>'}]},{...manifest,tracks:[{...track,size:100}]},{...manifest,playlists:[{...manifest.playlists[0],track_ids:['missing']}]}])
        await assert.rejects(read(pack(bad)));
});
test('repeat import does not duplicate playlists; preserves local and out-of-selection tracks',()=>{
    const local={name:'Local',ids:['local']};
    const first=mergePlaylists([local],manifest);
    first[1].ids.push('ml-other');
    const again=mergePlaylists(first,manifest);
    assert.equal(again.length,2);
    assert.deepEqual(again[0],local);
    assert.deepEqual(again[1].ids,['ml-track1','ml-other']);
});
if(process.env.PACKAGE_FIXTURE)test('reads an actual desktop-exported package',async()=>{
    const file=new Blob([fs.readFileSync(process.env.PACKAGE_FIXTURE)]);
    const m=await read(file);
    assert.equal(m.tracks.length,1);
    assert.equal(m.tracks[0].title,'Brano reale di prova');
    assert.equal(Buffer.from(await audio(file,m.tracks[0]).arrayBuffer()).subarray(0,4).toString(),'RIFF');
});
