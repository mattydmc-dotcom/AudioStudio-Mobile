/* Fragmentation Creative Studio ↔ AudioStudio Mobile, local episode package v1. */
const FragmentationPackage = (() => {
    const MAGIC = 'FREPI001';
    const MAX_COVER = 12 * 1024 * 1024;
    const MAX_MANIFEST = 1024 * 1024;
    const types = Object.freeze({mp3:'audio/mpeg',m4a:'audio/mp4',aac:'audio/aac',wav:'audio/wav',flac:'audio/flac',aif:'audio/aiff',aiff:'audio/aiff',mp4:'audio/mp4'});
    const require = (condition,message='Pacchetto Fragmentation non valido o danneggiato') => {if(!condition)throw Error(message);};
    const validEpisode = ep => typeof ep === 'string' && /^\d{3,6}$/.test(ep) && Number(ep)>0 && String(Number(ep)).padStart(3,'0')===ep;
    const format = seconds => [Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60].map(n=>String(n).padStart(2,'0')).join(':');
    function normalizeEpisode(value) {
        const s=String(value).trim();
        require(/^\d{1,6}$/.test(s)&&Number(s)>0,'Numero episodio non valido');
        return String(Number(s)).padStart(3,'0');
    }
    function parseChapters(raw) {
        const chapters=[];
        for(const [i,line] of String(raw).replace(/^\uFEFF/,'').split(/\r?\n/).entries()){
            const s=line.trim();if(!s||/^(timestamp|time|start|inizio)[;,\t]/i.test(s))continue;
            const m=s.match(/^"?(\d{1,3}):([0-5]\d):([0-5]\d)"?(?:\s*[;,\t]\s*|\s+)(.+)$/);
            require(m,'Timestamp non valido alla riga '+(i+1));
            const t=+m[1]*3600+ +m[2]*60+ +m[3];
            const name=m[4].trim().replace(/^"(.*)"$/,'$1').replace(/""/g,'"').trim();
            require(name&&name.length<=1000,'Titolo non valido alla riga '+(i+1));
            require(!chapters.some(c=>c.t===t),'Timestamp duplicato alla riga '+(i+1));
            chapters.push({t,label:format(t),name});
        }
        return chapters.sort((a,b)=>a.t-b.t);
    }
    function checkChapters(chapters,duration){
        require(Array.isArray(chapters)&&chapters.length<=1000);
        let last=-1;
        for(const c of chapters){
            require(c&&Number.isSafeInteger(c.t)&&c.t>=0&&c.t>last&&c.t<duration&&typeof c.name==='string'&&c.name.trim()&&c.name.length<=1000&&c.label===format(c.t),'Tracklist o timestamp non valido');
            last=c.t;
        }
    }
    function mimeFor(name) {
        const ext=String(name).split('.').pop().toLowerCase();
        return Object.hasOwn(types,ext)?types[ext]:null;
    }
    const crcTable=Uint32Array.from({length:256},(_,i)=>{
        for(let k=0;k<8;k++)i=(i&1)?(0xedb88320^(i>>>1)):(i>>>1);
        return i>>>0;
    });
    async function checkPNG(cover){
        require(cover && cover.size>=57&&cover.size<=MAX_COVER,'Grafica PNG non valida o superiore a 12 MB');
        const b=new Uint8Array(await cover.arrayBuffer()), v=new DataView(b.buffer);
        const invalid='Grafica PNG danneggiata o incompleta';
        require([137,80,78,71,13,10,26,10].every((n,i)=>b[i]===n),'La grafica deve essere un PNG originale');
        let offset=8,header=false,data=false,ended=false;
        while(offset+12<=b.length){
            const len=v.getUint32(offset), start=offset+8, end=start+len;
            require(end+4<=b.length,invalid);
            const type=String.fromCharCode(...b.subarray(offset+4,start));
            require(/^[A-Za-z]{4}$/.test(type),invalid);
            let crc=0xffffffff;
            for(let i=offset+4;i<end;i++)crc=crcTable[(crc^b[i])&255]^(crc>>>8);
            require(((crc^0xffffffff)>>>0)===v.getUint32(end),invalid);
            if(!header){
                require(type==='IHDR'&&len===13&&v.getUint32(start)>0&&v.getUint32(start+4)>0,invalid);
                header=true;
            }else require(type!=='IHDR',invalid);
            if(type==='IDAT'&&len>0)data=true;
            offset=end+4;
            if(type==='IEND'){
                require(len===0&&data&&offset===b.length,invalid);
                ended=true;break;
            }
        }
        require(header&&data&&ended,invalid);
    }
    async function build({episode,audio,cover,chapters,duration}){
        episode=normalizeEpisode(episode);
        require(audio&&audio.size>0&&typeof audio.name==='string'&&audio.name.length<=512&&mimeFor(audio.name),'Seleziona un file audio supportato');
        require(Number.isFinite(duration)&&duration>0,'Durata audio non disponibile');
        await checkPNG(cover);checkChapters(chapters,duration);
        const manifest={version:1,episode,title:'Episode '+episode,artist:'Fragmentation',duration,chapters,
            audio:{name:audio.name,mime:mimeFor(audio.name),offset:8,size:audio.size},
            cover:{mime:'image/png',offset:8+audio.size,size:cover.size}};
        const json=new TextEncoder().encode(JSON.stringify(manifest)), length=new Uint8Array(4);
        require(json.length<=MAX_MANIFEST,'Tracklist troppo grande');
        new DataView(length.buffer).setUint32(0,json.length,true);
        return new Blob([MAGIC,audio,cover,json,length,MAGIC],{type:'application/octet-stream'});
    }
    async function read(file){
        require(file.size>=20&&await file.slice(0,8).text()===MAGIC);
        const tail=await file.slice(-12).arrayBuffer();
        require(new TextDecoder().decode(tail.slice(4))===MAGIC);
        const length=new DataView(tail).getUint32(0,true);
        const end=file.size-12-length;
        require(length>0&&length<=MAX_MANIFEST&&end>=8);
        const m=JSON.parse(await file.slice(end,end+length).text());
        require(m&&m.version===1&&validEpisode(m.episode)&&m.title==='Episode '+m.episode&&m.artist==='Fragmentation'&&Number.isFinite(m.duration)&&m.duration>0);
        const a=m.audio,c=m.cover;
        require(a&&typeof a.name==='string'&&a.name.length<=512&&mimeFor(a.name)===a.mime&&a.mime!==null&&a.offset===8&&Number.isSafeInteger(a.size)&&a.size>0);
        require(c&&c.mime==='image/png'&&c.offset===a.offset+a.size&&Number.isSafeInteger(c.size)&&c.size>=24&&c.offset+c.size===end);
        checkChapters(m.chapters,m.duration);
        const cover=file.slice(c.offset,end,c.mime);
        await checkPNG(cover);
        return {manifest:m,audio:file.slice(a.offset,c.offset,a.mime),cover};
    }
    return {build,read,parseChapters,normalizeEpisode,mimeFor};
})();
if(typeof module!=='undefined')module.exports=FragmentationPackage;
