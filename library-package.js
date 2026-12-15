/* Local-only AudioStudio transfer package reader, shared with desktop Music Library. */
const LibraryPackage = (() => {
    const MAGIC = 'ASLIB001', MAX_MANIFEST = 32 * 1024 * 1024;
    const mimes = new Set(['audio/mpeg','audio/mp4','audio/aac','audio/wav','audio/flac','audio/aiff']);
    const validId = id => typeof id === 'string' && /^[a-zA-Z0-9_-]{1,128}$/.test(id);
    const validText = s => typeof s === 'string' && s.length <= 8192;
    const require = (condition) => {if(!condition) throw Error('Pacchetto Music Library non valido o danneggiato');};
    async function read(file) {
        require(file.size >= 20);
        require(await file.slice(0,8).text() === MAGIC);
        const tail = await file.slice(-12).arrayBuffer();
        require(new TextDecoder().decode(tail.slice(4)) === MAGIC);
        const length = new DataView(tail).getUint32(0,true);
        const end = file.size - 12 - length;
        require(length > 0 && length <= MAX_MANIFEST && end >= 8);
        const m = JSON.parse(await file.slice(end,end+length).text());
        require(m && m.version === 1 && Array.isArray(m.tracks) && m.tracks.length > 0 && Array.isArray(m.playlists));
        const ids = new Set(), ranges = [];
        function range(offset,size) {
            require(Number.isSafeInteger(offset) && Number.isSafeInteger(size) && offset >= 8 && size > 0 && offset+size <= end);
            ranges.push([offset,offset+size]);
        }
        for(const t of m.tracks) {
            require(t && validId(t.id) && !ids.has(t.id) && [t.name,t.title,t.artist,t.album,t.label,t.genre].every(validText));
            require(mimes.has(t.mime) && typeof t.digest === 'string' && /^[0-9a-f]{64}$/.test(t.digest));
            ids.add(t.id); range(t.offset,t.size);
            if(t.cover_offset !== undefined || t.cover_size !== undefined) {
                require(t.cover_size <= 1024*1024); range(t.cover_offset,t.cover_size);
            }
        }
        ranges.sort((a,b)=>a[0]-b[0]);
        for(let i=1;i<ranges.length;i++) require(ranges[i][0]>=ranges[i-1][1]);
        const playlistKeys = new Set();
        for(const p of m.playlists) {
            require(p && validId(p.id) && validText(p.name) && ['manual','automatic','smart'].includes(p.kind) && Array.isArray(p.track_ids) && p.track_ids.every(id=>ids.has(id)));
            const key=p.kind+':'+p.id; require(!playlistKeys.has(key)); playlistKeys.add(key);
        }
        return m;
    }
    function audio(file,t){return file.slice(t.offset,t.offset+t.size,t.mime);}
    function mergePlaylists(existing, manifest) {
        const incomingIds = new Set(manifest.tracks.map(t=>'ml-'+t.id));
        const result = existing.slice();
        for(const p of manifest.playlists) {
            const source='ml:'+p.kind+':'+p.id;
            const index=result.findIndex(x=>x.source===source);
            const ids=p.track_ids.map(id=>'ml-'+id);
            if(index < 0) result.push({name:p.name,ids,source});
            else {
                const old=result[index];
                // A partial export must not remove tracks outside the incoming selection.
                result[index]={...old,name:p.name,ids:[...ids,...old.ids.filter(id=>!incomingIds.has(id))],source};
            }
        }
        return result;
    }
    return {read,audio,mergePlaylists};
})();
if(typeof module!=='undefined') module.exports=LibraryPackage;
