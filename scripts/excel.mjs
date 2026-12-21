// Run a copy beside the bundled node_modules junction in an isolated work folder.
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const [src,dst]=process.argv.slice(2);
const spec=JSON.parse(await fs.readFile(src,'utf8'));
const book=Workbook.create({defaultFont:'Helvetica Neue'});
const summary=book.worksheets.add('样品汇总');
const isTPR=spec.samples.every(d=>d.raw&&d.baseline&&d.meta);
function table(s,headers,rows,widths){
 const m=rows.length+1,n=headers.length;
 const r=s.getRangeByIndexes(0,0,m,n);
 r.values=[headers,...rows];r.format.font={size:10,name:'Helvetica Neue',color:'#18334A'};r.format.rowHeight=18;
 const t=s.tables.add(r,true,'Records'+book.worksheets.items.length+'N'+n);
 t.style='TableStyleLight1';t.showFilterButton=true;
 const h=s.getRangeByIndexes(0,0,1,n);h.format.fill='#174C61';h.format.font={bold:true,color:'#FFFFFF',size:10};h.format.rowHeight=25;h.format.horizontalAlignment='center';
 widths.forEach((w,i)=>s.getCell(0,i).format.columnWidth=w);s.freezePanes.freezeRows(1);
}
const entries=spec.samples.map((d,i)=>['S'+(i+1),d.name,d.source||'',d.raw?.length??d.x.length,d.x.length,...(isTPR?[d.meta.SampleQuality?.replace(/\s+/g,' ')||'',d.spikes.length,d.peaks.map(j=>d.x[j]).join(' / ')]:[])]);
table(summary,['表名','样品','源文件','记录数','绘图点数',...(isTPR?['称样量','尖点数','峰温 (°C)']:[])],entries,[12,24,32,15,15,...(isTPR?[16,14,38]:[])]);
const notes=isTPR?['升温段截至首次达到 800 °C。逐点时间和原始信号包含后续恒温段。','孤立偏差超过 1.0 的读数用 7 点中位数代替后进行 101 点三阶 Savitzky–Golay 平滑。','AsLS 基线采用二阶差分，λ = 10⁸，p = 0.01，迭代 15 次。前 45 点和末 25 点权重固定为 2。','归一化信号为校正值除以各自主峰高度，仅用于比较峰形。等比例图使用平滑信号。','寻峰最小间距为 95 点，突出度阈值取 0.45 与校正信号极差的 6% 中较大者。峰温按升温顺序列出。','平滑、基线和寻峰在导出前计算。更改原始数据后需重新运行处理脚本。']:[spec.xlabel,spec.ylabel,spec.shape_label].filter(Boolean);
notes.forEach((t,i)=>summary.getCell(entries.length+2+i,0).values=[[t]]);
for(const [i,d] of spec.samples.entries()){
 const s=book.worksheets.add('S'+(i+1)),n=d.x.length;
 if(isTPR){
 const spikes=new Set(d.spikes);
 table(s,['序号','采集时间','温度 (°C)','原始 TCD','孤立尖点','平滑信号','基线','校正信号','归一化信号'],d.raw.map(([x,y,t],j)=>[j+1,t,x,y,spikes.has(j)?'是':null,d.y[j]??null,d.baseline[j]??null,null,null]),[12,26,16,16,14,16,16,16,18]);
 s.getRange('B2:B'+(d.raw.length+1)).setNumberFormat('yyyy-mm-dd hh:mm:ss');
 s.getRange('F2:I'+(n+1)).setNumberFormat('0.0000');
 s.getRange('K1').values=[['校正主峰高度']];s.getRange('K1').format.columnWidth=20;
 s.getRange('K2').formulas=[['=MAX(H2:H'+(n+1)+')']];
 s.getRange('H2:I'+(n+1)).formulas=d.x.map((_,j)=>['=F'+(j+2)+'-G'+(j+2),'=H'+(j+2)+'/$K$2']);
 }else table(s,[spec.xlabel,spec.ylabel,...(d.shape?[spec.shape_label]:[])],d.x.map((x,j)=>[x,d.y[j],...(d.shape?[d.shape[j]]:[])]),d.shape?[36,36,36]:[36,36]);
}
book.recalculate();
const file=await SpreadsheetFile.exportXlsx(book);
if(await fs.stat(dst).catch(()=>null))throw Error('Destination exists');
await file.save(dst);
const b=await SpreadsheetFile.importXlsx(await FileBlob.load(dst));
for(const [i,d] of spec.samples.entries()){
 const s=b.worksheets.getItem('S'+(i+1));
 const raw=d.raw||d.x.map((x,j)=>[x,d.y[j]]);
 const vals=s.getRangeByIndexes(1,isTPR?2:0,raw.length,2).values;
 for(let j=0;j<raw.length;j++)assert.deepEqual(vals[j],raw[j].slice(0,2));
 console.log(s.name,raw.length,'verified');
}
for(const [i,s] of book.worksheets.items.entries()){
 const png=await book.render({sheetName:s.name,range:i?'A1:K5':'A1:H'+(entries.length+notes.length+4),scale:1});
 await fs.writeFile('preview'+i+'.png',new Uint8Array(await png.arrayBuffer()));
}
