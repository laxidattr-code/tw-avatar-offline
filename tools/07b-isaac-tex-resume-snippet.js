// イサック tex/idx 再開スニペット（403対策・低速版）
// 元のシミュレーター https://talesdb.xyz/simulator/avatar/ のConsoleに1回貼るだけです。
// 初回はChromeの貼り付け警告で allow pasting と入力が必要な場合があります。
// Chromeが複数ファイルのダウンロード許可を聞いてきたら許可してください。
// animは取得済みのため、残りtex 172件・染色用idx 18件だけを取得します。
// 同時1件・600ms間隔、25件ごとに10秒休止して isaac-tex-1.json.gz ... と分割ダウンロードします。
// 403が出た直後は数分待ってから実行してください。texで403が出たら自動停止します（再実行でキャッシュ再開）。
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
const TEX=[2901, 2902, 3312, 3456, 3457, 3459, 3460, 3461, 3462, 3463, 3464, 3465, 3466, 3467, 3468, 3469, 3470, 3471, 3472, 3473, 3474, 3475, 3476, 3477, 3478, 3479, 3480, 3481, 3482, 3483, 3484, 3485, 3486, 3487, 3489, 3490, 3492, 3493, 3494, 3495, 3496, 3497, 3498, 3499, 3500, 3501, 3502, 3503, 3504, 3505, 3506, 3507, 3508, 3509, 3510, 3511, 3512, 3513, 3514, 3515, 3516, 3517, 3518, 3519, 3520, 3521, 3522, 3523, 3524, 3525, 3609, 3610, 3611, 3612, 3613, 3679, 3851, 3852, 3895, 3896, 3922, 3923, 3948, 3949, 4885, 4886, 4992, 4993, 5128, 5129, 5158, 5159, 5269, 5279, 5291, 5292, 5459, 5529, 5530, 5595, 5596, 5597, 6281, 6282, 6344, 6345, 6928, 6931, 6934, 6935, 7018, 7019, 7198, 7199, 7883, 7884, 7929, 7930, 8498, 8499, 9890, 9891, 10866, 10867, 11030, 11031, 11173, 11176, 11253, 11254, 11908, 11909, 11938, 11939, 12357, 12358, 12535, 12647, 12733, 12734, 12914, 12935, 13242, 13243, 13383, 13384, 13422, 13423, 13766, 13767, 13905, 13906, 14757, 14758, 15181, 15234, 15235, 15272, 15273, 15429, 15430, 15514, 15515, 15530, 15626, 15830, 15917, 15918, 16200, 16201, 16249, 16250];
const IDX=[3312, 3609, 3610, 3611, 3612, 3613, 5269, 5459, 7198, 7199, 10866, 10867, 12733, 12734, 15514, 15515, 16249, 16250];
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
let batchNo=0,done=0,tskip=0,iskip=0;
for(let s=0;s<jobs.length;s+=25){
  const chunk=jobs.slice(s,s+25);
  const batch={tex:{},idx:{}};
  for(const [kind,id] of chunk){
    const suffix=kind==='tex'?'.webp':'.idx.webp';
    const r=await fetch('https://talesdb.xyz/_cdn/avatar-sim/tex/'+id+suffix+V,{cache:'force-cache'});
    if(kind==='tex'&&r.status===403)throw new Error('403 stop at isaac tex '+id+' - wait a few minutes and re-run (cache will resume)');
    if(!r.ok){if(kind==='tex')tskip++;else iskip++;console.log(kind,'skip',id,r.status);}
    else batch[kind][id]=b64(new Uint8Array(await r.arrayBuffer()));
    if(++done%25===0)console.log('isaac tex/idx',done,'/',jobs.length);
    await sleep(600);
  }
  batchNo++; await download('isaac-tex-'+batchNo+'.json.gz',batch);
  console.log('batch',batchNo,'done',done,'/',jobs.length,'- pause 10s');
  await sleep(10000);
}
console.log('ISAAC TEX DONE files',batchNo,'texSkip',tskip,'idxSkip',iskip);
})()
