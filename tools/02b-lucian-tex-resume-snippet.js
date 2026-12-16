// ルシアン tex/idx 分割再開スニペット（403対策・低速版）
// 元のシミュレーター https://talesdb.xyz/simulator/avatar/ のConsoleに1回貼るだけです。
// 初回はChromeの貼り付け警告で allow pasting と入力が必要な場合があります。
// Chromeが複数ファイルのダウンロード許可を聞いてきたら許可してください。
// 不足tex 233件・染色用idx 13件だけを取得します（anim取得済み）。
// 同時2件・300ms間隔、50件ごとに5秒休止して lucian-tex-1.json.gz ... と分割ダウンロードします。
// texで403が出たら自動停止します（数分待って再実行するとキャッシュから再開）。
// idxの403は染色対象外としてスキップします。
(async()=>{
if(location.hostname!=='talesdb.xyz'||!location.pathname.includes('/simulator/avatar')){
  console.error('STOP: 元のシミュレーター https://talesdb.xyz/simulator/avatar/ のタブで実行してください。現在のページ:',location.href);
  return;
}
let V='?v=1795760246&cg=2';
try{
  const vr=await fetch('https://talesdb.xyz/_cdn/avatar-sim/version.json?cg=2',{cache:'no-store'});
  if(vr.ok){const vj=await vr.json(); if(vj.stamp) V='?v='+vj.stamp+'&cg=2';}
}catch(e){console.log('version fetch failed, using known stamp',e);}
console.log('data version',V);
const TEX=[41, 43, 58, 71, 72, 73, 233, 234, 235, 236, 237, 238, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 530, 531, 659, 660, 661, 662, 774, 775, 803, 804, 818, 862, 863, 876, 880, 881, 951, 1007, 1008, 1089, 1090, 1112, 1113, 1145, 1146, 1228, 1254, 1363, 1364, 1450, 1462, 1553, 1554, 1555, 1606, 1607, 1677, 1792, 1946, 1950, 1952, 1953, 1967, 1968, 1984, 2182, 2192, 2205, 2206, 2300, 2344, 2345, 2375, 2376, 2390, 2393, 2394, 2431, 2432, 2433, 2434, 2468, 2472, 2773, 2774, 2807, 2808, 2921, 2922, 3068, 3126, 3240, 3293, 3294, 3843, 3844, 3861, 3862, 3876, 3877, 3878, 3879, 3880, 3881, 3882, 3885, 3886, 3972, 3973, 3974, 4859, 4864, 4895, 4956, 4979, 4982, 4983, 5003, 5020, 5284, 5285, 5305, 5306, 5344, 5345, 5354, 5355, 5382, 5383, 5456, 5504, 5505, 5607, 5608, 5609, 6150, 6271, 6272, 6334, 6335, 6553, 6579, 6915, 6916, 6938, 6939, 6955, 6956, 6991, 6992, 7072, 7219, 7220, 7873, 7874, 7894, 7919, 7939, 7940, 8488, 8489, 8509, 8930, 9880, 9881, 9901, 10412, 10854, 10855, 11020, 11021, 11042, 11158, 11159, 11243, 11244, 11276, 11800, 11801, 11897, 11899, 11928, 11929, 11963, 12157, 12361, 12643, 12927, 12929, 13134, 13135, 13373, 13380, 13411, 13412, 13727, 13728, 13890, 13894, 13943, 13970, 14464, 14747, 14748, 15159, 15216, 15249, 15252, 15279, 15294, 15297, 15401, 15410, 15411, 15525, 15620, 15818, 15921, 15931, 15936, 16092, 16102, 16154, 16156];
const IDX=[3126, 5284, 5285, 5456, 7219, 7220, 10854, 10855, 11800, 11801, 15401, 16092, 16102];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function b64(buf){let s='';for(let i=0;i<buf.length;i+=8192)s+=String.fromCharCode(...buf.subarray(i,i+8192));return btoa(s);}
async function download(name,obj){
  const blob=new Blob([JSON.stringify(obj)],{type:'application/json'});
  const gz=await new Response(blob.stream().pipeThrough(new CompressionStream('gzip'))).blob();
  const a=document.createElement('a');a.href=URL.createObjectURL(gz);a.download=name;a.click();
  console.log('downloaded',name,gz.size,'bytes');
  await sleep(2000);
}
const jobs=[...TEX.map(id=>['tex',id]),...IDX.map(id=>['idx',id])];
let batchNo=0,done=0,tskip=0,iskip=0,stopped=false;
for(let s=0;s<jobs.length;s+=50){
  const chunk=jobs.slice(s,s+50);let ci=0;
  const batch={tex:{},idx:{}};
  async function worker(){
    while(ci<chunk.length&&!stopped){
      const[kind,id]=chunk[ci++];
      const suffix=kind==='tex'?'.webp':'.idx.webp';
      const r=await fetch('https://talesdb.xyz/_cdn/avatar-sim/tex/'+id+suffix+V,{cache:'force-cache'});
      if(kind==='tex'&&r.status===403){stopped=true;throw new Error('403 stop at lucian tex '+id+' - wait a few minutes and re-run (cache will resume)');}
      if(!r.ok){if(kind==='tex')tskip++;else iskip++;console.log(kind,'skip',id,r.status);}
      else batch[kind][id]=b64(new Uint8Array(await r.arrayBuffer()));
      if(++done%25===0)console.log('lucian tex/idx',done,'/',jobs.length);
      await sleep(300);
    }
  }
  await Promise.all([worker(),worker()]);
  batchNo++; await download('lucian-tex-'+batchNo+'.json.gz',batch);
  console.log('batch',batchNo,'done',done,'/',jobs.length,'- pause 5s');
  await sleep(5000);
}
console.log('LUCIAN TEX DONE files',batchNo,'texSkip',tskip,'idxSkip',iskip);
})()
