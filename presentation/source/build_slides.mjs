import {spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';

const SOURCE=path.dirname(fileURLToPath(import.meta.url));
const ROOT=path.resolve(SOURCE,'../..');
const BUILD=path.join(ROOT,'.build/presentation');
await fs.mkdir(BUILD,{recursive:true});
const SKILL=process.env.CODEX_PRESENTATION_SKILL;
if(!SKILL)throw new Error('Set CODEX_PRESENTATION_SKILL to the installed Presentations skill directory.');
const PYTHON=process.env.RUNTIME_PYTHON??'python';
const {finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const E=JSON.parse(await fs.readFile(path.join(SOURCE,'evidence.json'),'utf8'));
const A=JSON.parse(await fs.readFile(path.join(ROOT,'results/phan_tich_sai_so/error_analysis.json'),'utf8'));
const files=['phone_F2','phone_M2','studio_F2','studio_M2'];
const X=E.extra,R=E.redesign;
const P=Presentation.create({slideSize:{width:1280,height:720}});
const FONT='Arial';
const C={bg:'#F5F2EB',ink:'#142F40',muted:'#60707A',line:'#D8DBD6',white:'#FFFFFF',acf:'#366AA8',amdf:'#B96C43',cepstrum:'#338675',soft:'#EAE8E0'};
const names=['acf','amdf','cepstrum'];
const nn=m=>m==='cepstrum'?'Cepstrum':m.toUpperCase();
const vn=(v,d=2)=>Number(v).toFixed(d).replace('.',',');
const num=v=>v===null?null:Number(Number(v).toPrecision(12));
const sum=(m,split='test',mode='selected')=>E.comparison.summary.find(r=>r.method===m&&r.split===split&&r.mode===mode&&r.stage==='final');
const row=(m,f,split='test')=>E.comparison.per_file.find(r=>r.method===m&&r.file===f&&r.split===split&&r.mode==='selected'&&r.stage==='final');
const tables=[],charts=[];
const SL=[];
function tx(s,text,x,y,w,h,size=24,bold=false,color=C.ink){
 const a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 a.text=text;a.text.style={typeface:FONT,fontSize:size,bold,color,autoFit:'none'};return a;
}
function add(title,notes='',dark=false){
 const s=P.slides.add();s.background.fill=dark?C.ink:C.bg;
 if(title)tx(s,title,48,35,1185,69,41,true,dark?C.bg:C.ink);
 tx(s,String(P.slides.items.length).padStart(2,'0'),1200,683,40,24,17,false,dark?'#BAC9CF':C.muted);
 s.speakerNotes.textFrame.setText(notes);
 SL.push({slide:P.slides.items.length,title,notes});return s;
}
function note(s,text,y=654){tx(s,text,50,y,1170,38,18,false,C.muted);}
function label(s,text,x,y,w=560,color=C.ink){tx(s,text,x,y,w,38,27,true,color);}
function para(s,text,x,y,w,h=100,size=24){tx(s,text,x,y,w,h,size);}
function table(s,values,x,y,width,widths,rh=51,size=23){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height:values.length*rh,columnWidths:widths,values});
 t.borders.assign({style:'solid',fill:C.line,width:.6});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const q=t.getCell(r,c);q.fill=r===0?C.ink:r%2===0?C.soft:C.bg;
  q.text.style={typeface:FONT,fontSize:size,bold:r===0||c===0,color:r===0?C.bg:C.ink,autoFit:'none'};
 }
 tables.push(P.slides.items.length);return t;
}
function series(name,x,y,color,width=2,marker='none'){
 return {name,xValues:x.map(num),values:y.map(num),line:{fill:color,width},marker:marker==='none'?{symbol:'none'}:{symbol:marker,size:5,fill:color}};
}
function scatter(s,src,pos,o={}){
 const {xmin=0,xmax=15,ymin,ymax,unit=2,yunit,xtitle='',ytitle='',legend=false,xfmt='0.0',yfmt='0.0'}=o;
 const plotted=[];let gaps=false;
 for(const a of src){
  if(!a.values.some(v=>v===null)){plotted.push(a);continue;}gaps=true;
  let indices=[];const flush=()=>{if(indices.length)plotted.push({...a,xValues:indices.map(i=>a.xValues[i]),values:indices.map(i=>a.values[i]),marker:indices.length===1?{symbol:'circle',size:3,fill:a.line.fill}:{symbol:'none'}});indices=[];};
  a.values.forEach((v,i)=>{if(v===null)flush();else indices.push(i);});flush();
 }
 const a=s.charts.add('scatter',{position:{left:pos[0],top:pos[1],width:pos[2],height:pos[3]},series:plotted,
  scatterOptions:{style:plotted.some(a=>a.marker.symbol!=='none')?'lineWithMarkers':'line'},hasLegend:legend&&!gaps,
  legend:{position:'bottom',textStyle:{fontSize:18,fill:C.ink}},
  xAxis:{min:xmin,max:xmax,majorUnit:unit,numberFormatCode:xfmt,crossesAt:xmin===0?1e-9:xmin,position:'bottom',tickLabelPosition:'low',
   ...(xtitle?{title:{text:xtitle,textStyle:{fontSize:18,fill:C.ink}}}:{}),textStyle:{fontSize:18,fill:C.muted},majorGridlines:null,line:{fill:C.line,width:.8}},
  yAxis:{...(ymin===undefined?{}:{min:ymin,crossesAt:ymin}),...(ymax===undefined?{}:{max:ymax}),...(yunit?{majorUnit:yunit}:{}),numberFormatCode:yfmt,position:'left',tickLabelPosition:'low',
   ...(ytitle?{title:{text:ytitle,textStyle:{fontSize:18,fill:C.ink}}}:{}),textStyle:{fontSize:18,fill:C.muted},majorGridlines:{fill:C.line,width:.6}},
  chartFill:C.bg,plotAreaFill:C.bg,chartLine:{fill:'none',width:0}});
 applyPresentationChartFont(a,{fontFamily:FONT});charts.push(P.slides.items.length);return a;
}
function bars(s,categories,series,pos,max=30){
 const a=s.charts.add('bar',{position:{left:pos[0],top:pos[1],width:pos[2],height:pos[3]},categories,
  series:series.map(v=>({...v,values:v.values.map(num)})),barOptions:{direction:'column',grouping:'clustered',gapWidth:95},hasLegend:true,
  legend:{position:'bottom',textStyle:{fontSize:19,fill:C.ink}},dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'0.00',textStyle:{fontSize:20,fill:C.ink}},
  xAxis:{textStyle:{fontSize:21,fill:C.ink},majorGridlines:null},yAxis:{min:0,max,majorUnit:max<=10?2:10,numberFormatCode:'0.0',textStyle:{fontSize:18,fill:C.muted},majorGridlines:{fill:C.line,width:.6}},chartFill:C.bg,chartLine:{fill:'none',width:0}});
 applyPresentationChartFont(a,{fontFamily:FONT});charts.push(P.slides.items.length);return a;
}
function legend(s,x,y,width=220){names.forEach((m,i)=>tx(s,nn(m),x+i*width,y,width,30,23,true,C[m]));}
function contour(s,name,pos,{xmin=0,xmax=null,ymin=60,ymax=410}={}){
 const d=X.all_test[name];scatter(s,names.map(m=>series(nn(m),d.time,d.methods[m],C[m],2.2)),pos,
  {xmin,xmax:xmax??d.duration,ymin,ymax,unit:1,xtitle:'Thời gian (s)',ytitle:'F0 (Hz)',yunit:100,xfmt:'0.0',yfmt:'0'});
}


// MathML is converted to native editable Office Math, not to an equation screenshot.
const Q=[];
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const tag=(n,s,attrs='')=>`<${n}${attrs?' '+attrs:''}>${s}</${n}>`;
const mi=s=>tag('mi',esc(s)),mn=s=>tag('mn',esc(s)),mo=s=>tag('mo',esc(s)),mt=s=>tag('mtext',esc(s));
const rr=(...s)=>tag('mrow',s.join('')),sub=(a,b)=>tag('msub',a+b),sup=(a,b)=>tag('msup',a+b),ss=(a,b,c)=>tag('msubsup',a+b+c);
const frac=(a,b)=>tag('mfrac',a+b),sqrt=a=>tag('msqrt',a),fence=(a,l='(',r=')')=>rr(mo(l),a,mo(r));
const abs=a=>fence(a,'|','|'),sumop=(lo,hi,a)=>rr(tag('munderover',mo('∑')+lo+hi),a);
const idx=(a,b)=>sub(mi(a),rr(...b.map(v=>typeof v==='string'?mi(v):v)));
const F=sub(mi('F'),mn('0')),fsamp=sub(mi('f'),mi('s')),T0=sub(mi('T'),mn('0'));
const ym=a=>rr(sub(mi('y'),mi('m')),fence(a,'[',']'));
const um=a=>rr(sub(mi('u'),mi('m')),fence(a,'[',']'));
const Lt=sub(mi('L'),mi('τ'));
const Sm=a=>sumop(rr(mi('n'),mo('='),mn('0')),rr(Lt,mo('−'),mn('1')),a);
function eq(s,expression,x,y,w,h,size=28){
 const name='EQ_'+String(Q.length+1).padStart(3,'0');
 const shape=tx(s,'FORMULA',x,y,w,h,size);shape.name=name;
 Q.push({slide:P.slides.items.length,name,size,mathml:`<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">${expression}</math>`});
}
const av=E.curves.v.acf,dv=E.curves.v.amdf,cv=E.curves.v.cepstrum;

// 01. Real project contour on the cover replaces generated microphone artwork.
let s=add('','Bài tập 2 do Trịnh Minh Đạt và Nguyễn Hữu Minh Quân phụ trách. 20 slide chính và 5 phụ lục. Biểu đồ bìa lấy F0 của phone_M2 từ mô hình selected đã lưu.');
tx(s,'BÀI TẬP 2',52,53,520,38,23,true,C.muted);
tx(s,'Tần số cơ bản\ncủa tiếng nói',49,144,680,170,60,true);
tx(s,'ACF, AMDF và real cepstrum',53,354,650,50,29,false,C.muted);
tx(s,'Trịnh Minh Đạt\nNguyễn Hữu Minh Quân',53,513,570,95,28);
label(s,'Kết quả thật: phone_M2',712,153,520);
legend(s,713,207,167);contour(s,'phone_M2',[696,257,543,300]);
note(s,'Đồ thị từ kết quả dự án. So sánh các pipeline đã triển khai với khung 25 ms, dịch 10 ms.');

// 02. Distinguish the two sources of truth and define the official metric.
s=add('Dữ liệu, nhãn và công thức chấm',
 'LAB mới chấm ba thống kê mean/std/num. LAB cũ có mốc V/UV/sil dùng học trên train và dùng riêng cho chẩn đoán test. Các WAV cũ/mới đều được so SHA-256 trước khi dùng mốc cũ. LAB cũ và mới khác cách định nghĩa kết quả chuẩn, không lấy số khung V cũ thay F0num mới. APE và MAPE trên slide là quy tắc chấm chính thức, không dùng F1 cũ thay vào. Điểm train là dự đoán lại tập đã fit. Test đã được tham khảo trong giai đoạn phát triển, không gọi là test mù. Nguồn: dữ liệu dự án, f0_compare.py, error_analysis.json.');
table(s,[['Nguồn','Nội dung','Sử dụng'],['4 train, 4 test','phone/studio, F1/M1 và F2/M2','Cùng khung 25 ms, hop 10 ms'],['LAB mới','F0mean, F0std, F0num','Chấm MAPE chính'],['LAB cũ khớp WAV','Mốc V, UV, sil','Học V trên train; chẩn đoán lỗi test']],48,133,1184,[260,450,474],64,24);
const ape=rr(sub(mt('APE'),mi('j')),mo('='),mn('100'),mo('×'),frac(abs(rr(sub(mi('a'),mi('j')),mo('−'),ss(mi('a'),mi('j'),mt('ref')))),abs(ss(mi('a'),mi('j'),mt('ref')))),mo('%'));
eq(s,ape,54,420,590,106,31);
eq(s,rr(sub(mt('MAPE'),mi('f')),mo('='),frac(rr(sub(mt('APE'),mi('μ')),mo('+'),sub(mt('APE'),mi('σ')),mo('+'),sub(mt('APE'),mi('K'))),mn('3'))),652,420,580,106,29);
para(s,'j gồm mean, std và num. Trung bình bốn file có trọng số bằng nhau.\nCác phân tích bằng nhãn thời gian cũ không thay đổi cách chấm này.',53,559,1168,76,25);
note(s,'Không dùng số khung V từ LAB cũ thay F0num trong LAB mới.');

// 03. Explicit operations and outputs; no ambiguous merging illustration.
s=add('Luồng xử lý: đầu vào, phép tính và đầu ra',
 'Chương trình chạy từng thuật toán riêng, không lấy trung bình ba nhánh. Đọc WAV mono/float, lọc Butterworth bậc2 tại60Hz bằng sosfiltfilt. Chia khung đủ25ms hop10ms, trừ mean, RMS tính trước cửa sổ. ACF/AMDF selected chữ nhật, cepstrum Hamming. Miền lag70–400Hz, tìm cực trị và nội suy3điểm. Strength và log RMS tương đối được làm mượt, chuẩn hóa theo train. Logistic cho mask ban đầu, mask median có thể đổi quyết định khung lân cận. Local octave, Viterbi và pitch median theo config. Giữ khoảng NaN, tính ba thống kê trên finite. Chỉ đọc LAB mới để chấm sau dự đoán. Nguồn: read_wav, extract, features, predict, summary.');
table(s,[['Bước','Phép tính thực tế','Đầu ra'],['1. Đọc WAV','Mono, đổi số thực, lọc thông cao 60 Hz','Tín hiệu đã lọc'],['2. Chia khung','25 ms, hop 10 ms, trừ mean, nhân cửa sổ','Khung và thời gian tâm'],['3. Tìm chu kỳ','ACF/AMDF/cepstrum, 70–400 Hz, nội suy','Ứng viên Hz, strength'],['4. Tạo đặc trưng','Làm mượt strength, RMS/q95, log10','Hai đặc trưng mỗi khung'],['5. Phân loại V','Chuẩn hóa theo train, logistic, ngưỡng T','Mặt nạ V ban đầu'],['6. Sửa cục bộ','Trung vị nhãn, sửa octave nếu bật','Mask và F0 cục bộ'],['7. Theo dõi chuỗi','Viterbi; trung vị F0 nếu bật','F0 contour cuối'],['8. Chấm thống kê','Chỉ lấy F0 hữu hạn; đối chiếu LAB mới','Mean, std, num, MAPE']],48,129,1184,[230,625,329],56,22);
note(s,'RMS tính từ khung đã trừ mean trước cửa sổ. Các nhánh dự đoán riêng, không ensemble.');

// 04. Sample indexing, windowing, timestamps and F0 conversion.
s=add('Chia khung và đổi chu kỳ thành F0',
 'Gọi x_f tín hiệu đã lọc, H bước dịch, N số mẫu/khung. Khung thứ m lấy từ mH đến mH+N−1, trừ trung bình thành u_m rồi nhân w thành y_m. RMS dùng u_m. Thời gian contour là tâm khung. fs16k: N400 H160 chồng240=15ms. Studio44100 có N1102/H441 do làm tròn. Code tìm lag nguyên int(fs/400)..int(fs/70), sau nội suy chặn khoảng fs/400..fs/70 để bảo đảm70–400Hz. Hìnhstudio_M1 thật, hai mốc do code gợi ý, không giả là đo tay độc lập. Nguồn: f0_project.read_wav/frame_features, f0_methods.extract.');
const wave=X.waveform,wr=Math.max(...wave.y.map(Math.abs))*1.1;
scatter(s,[series('Waveform',wave.t,wave.y,C.ink,1.6),...wave.period_markers.map(t=>series('Mốc',[t,t],[-wr,wr],C.amdf,1.3))],[42,145,739,278],{xmin:0,xmax:25,ymin:-wr,ymax:wr,unit:5,xtitle:'Trong khung studio_M1 (ms)',yfmt:'0.00'});
table(s,[['fs = 16 kHz','Số mẫu'],['N: 25 ms','400'],['H: 10 ms','160'],['Chồng 15 ms','240']],826,141,406,[270,136],53,24);
const xf=a=>rr(sub(mi('x'),mi('f')),fence(a,'[',']'));
para(s,'Thông cao 60 Hz giảm nền tần thấp.\nTrừ mean giảm lệch DC trước khi tìm chu kỳ.',53,429,726,66,23);
eq(s,rr(um(mi('n')),mo('='),xf(rr(mi('m'),mi('H'),mo('+'),mi('n'))),mo('−'),frac(mn('1'),mi('N')),sumop(rr(mi('j'),mo('='),mn('0')),rr(mi('N'),mo('−'),mn('1')),xf(rr(mi('m'),mi('H'),mo('+'),mi('j'))))),51,500,730,99,24);
eq(s,rr(ss(mi('F'),rr(mn('0'),mo(','),mi('m')),mt('cand')),mo('='),frac(fsamp,ss(mi('τ'),mi('m'),mo('⋆'))),mo('='),frac(mn('1'),T0)),831,432,400,120,34);
eq(s,rr(sub(mi('y'),mi('m')),fence(mi('n'),'[',']'),mo('='),um(mi('n')),mi('w'),fence(mi('n'),'[',']')),54,590,718,46,27);
para(s,'25 ms: coi gần dừng.\nHop 10 ms: theo biến thiên giọng.\nRMS đo trước cửa sổ.',828,565,405,78,22);
note(s,'ACF/AMDF: cửa sổ chữ nhật. Cepstrum: Hamming giảm gián đoạn ở hai mép khung.');

// 05. Native equations of the normalized, actually implemented functions.
s=add('ACF và AMDF: so khớp theo độ trễ',
 'Đặt Lτ=N−τ. ACF chuẩn hóa theo năng lượng phần chồng. AMDF trong code dùng mean sai khác chia .5(meanabs hai đoạn)+epsilon. Công thức tổng trên slide nhân cả tử và mẫu với Lτ nên epsilon trở thành Lτepsilon, tương đương đúng code. ACF bảo vệ mẫu bằng max(sqrtenergy,epsilon), không cộng epsilon khác công thức. y_m là khung đã nhân cửa sổ. Dịch gần T0 làm tương quan cao và sai khác thấp. ACF chọn đỉnh cao nhất, AMDF chọn đáy cục bộ đầu dưới.35, nếu không có lấy đáy sâu nhất. Nguồn: f0_methods.frame_curve, f0_project.frame_features.');
label(s,'ACF: đỉnh tương quan',50,123,570,C.acf);label(s,'AMDF: đáy sai khác',670,123,570,C.amdf);
const shifted=rr(mi('n'),mo('+'),mi('τ'));
const energy=rr(Sm(sup(ym(mi('n')),mn('2'))),mo('·'),Sm(sup(ym(shifted),mn('2'))));
eq(s,rr(sub(mi('R'),mi('m')),fence(mi('τ')),mo('='),frac(Sm(rr(ym(mi('n')),ym(shifted))),rr(mt('max'),fence(rr(sqrt(energy),mo(','),mi('ε')))))),49,167,568,145,25);
eq(s,rr(sub(mi('D'),mi('m')),fence(mi('τ')),mo('='),frac(Sm(abs(rr(ym(mi('n')),mo('−'),ym(shifted)))),rr(frac(mn('1'),mn('2')),Sm(fence(rr(abs(ym(mi('n'))),mo('+'),abs(ym(shifted))))),mo('+'),Lt,mi('ε')))),668,167,566,145,25);
scatter(s,[series('ACF',av.x,av.y,C.acf,2.5)],[42,328,576,215],{xmin:2.5,xmax:14.3,ymin:-1,ymax:1.1,unit:4,xtitle:'Độ trễ (ms)'});
scatter(s,[series('AMDF',dv.x,dv.y,C.amdf,2.5)],[660,328,576,215],{xmin:2.5,xmax:14.3,ymin:0,ymax:2.1,unit:4,xtitle:'Độ trễ (ms)'});
para(s,'Đỉnh cao nhất: ứng viên 120,07 Hz.',53,573,565,46,25);
para(s,'Đáy đầu dưới 0,35: ứng viên 120,06 Hz.',673,573,559,46,25);
note(s,'Lτ = N − τ là số mẫu chồng lấp. Các bội T0 cũng có thể tạo cực trị, dẫn đến lỗi octave.');

// 06. Cepstrum formula and actual spectrum/cepstrum from the project.
s=add('Real cepstrum: xử lý phổ để tìm chu kỳ',
 'Công thức là real cepstrum dùng log biên độ, không phải log power hoặc complex cepstrum có pha. Cài đặt rfft/irfft, Hamming, next_fast_len4N, floor=max(maxmag*1e−6,1e−12). Phổ trái dùng dB chỉ để hiển thị, phép tính dùng ln. Tìm đỉnh cao nhất trong quefrency2.5–14.286ms. Cùng khungstudio_M1, ứng viên102.62Hz nhưng cuối120.52Hz. Zero padding lấy mẫu phổ dày hơn, không thêm thời lượng và quefrency spacing vẫn1/fs. Nguồn: f0_methods.frame_curve; https://www.mathworks.com/help/signal/ug/cepstrum-analysis.html');
const Y=a=>rr(sub(mi('Y'),mi('m')),fence(a,'[',']'));
eq(s,rr(sub(mi('c'),mi('m')),fence(mi('q'),'[',']'),mo('='),mt('IFFT'),fence(rr(mt('ln'),fence(rr(mt('max'),fence(rr(abs(Y(mi('k'))),mo(','),sub(mi('ε'),mi('m'))))))),'{','}')),49,126,1185,98,34);
label(s,'Biên độ phổ khung Hamming',50,244,568,C.cepstrum);label(s,'Cepstrum trong miền tìm',670,244,568,C.cepstrum);
scatter(s,[series('Phổ',X.spectrum.f,X.spectrum.db,C.cepstrum,1.8)],[42,291,576,244],{xmin:0,xmax:2000,ymin:-80,ymax:3,unit:500,xtitle:'Tần số (Hz)',ytitle:'dB',yfmt:'0'});
scatter(s,[series('Cepstrum',cv.x,cv.y,C.cepstrum,1.5)],[660,291,576,244],{xmin:2.5,xmax:14.3,ymin:-.06,ymax:.06,unit:4,xtitle:'Quefrency (ms)',yfmt:'0.00'});
para(s,'FFT khoảng 4N; biên độ được chặn sàn trước log.\nĐệm FFT không thêm thông tin về tín hiệu.',52,566,565,75,24);
para(s,'Đỉnh 9,74 ms cho ứng viên 102,62 Hz.\nPhải phân biệt ứng viên với F0 cuối 120,52 Hz.',673,566,557,75,24);
note(s,'Dữ liệu thật cùng một khung. Có đỉnh cepstrum chưa đủ xác nhận hữu thanh hoặc pitch chính xác.');

// 07. Explicit periodicity feature for each of the three branches.
s=add('Đặc trưng 1: độ tuần hoàn (strength)', 'Cách tính strength đúng theo f0_methods.frame_curve.');
const ell=sub(mi('ℓ'),mi('m'));
const cm=a=>rr(sub(mi('c'),mi('m')),fence(a,'[',']'));
label(s,'ACF',51,143,160,C.acf);
eq(s,rr(sub(mi('s'),mi('m')),mo('='),mt('clip'),fence(rr(sub(mi('R'),mi('m')),fence(ell),mo(','),mn('0'),mo(','),mn('1')))),213,126,670,105,31);
para(s,'Đỉnh càng cao,\nstrength càng lớn.',911,145,320,75,25);
label(s,'AMDF',51,288,160,C.amdf);
eq(s,rr(sub(mi('s'),mi('m')),mo('='),mt('clip'),fence(rr(mn('1'),mo('−'),sub(mi('D'),mi('m')),fence(ell),mo(','),mn('0'),mo(','),mn('1')))),213,270,670,105,31);
para(s,'Đáy càng sâu,\nstrength càng lớn.',911,289,320,75,25);
label(s,'Cepstrum',51,445,170,C.cepstrum);
const med=rr(sub(mt('median'),mi('B')),fence(sub(mi('c'),mi('m'))));
const st=rr(sub(mt('std'),mi('B')),fence(sub(mi('c'),mi('m'))));
eq(s,rr(sub(mi('s'),mi('m')),mo('='),frac(rr(mt('max'),fence(rr(cm(ell),mo('−'),med,mo(','),mn('0')))),rr(mt('max'),fence(rr(st,mo(','),mi('ε')))))),213,411,670,138,27);
para(s,'Đỉnh nổi cao hơn nền\ntrong miền tìm B.',911,445,320,75,25);
para(s,'ℓ: vị trí cực trị nguyên đã chọn. B: miền tìm tương ứng 70–400 Hz.\nclip(x, 0, 1): chặn x trong [0, 1]. Ba strength có thang đo khác nhau.',53,576,1165,69,23);
note(s,'Strength lớn gợi ý tuần hoàn mạnh. Bộ phân loại còn cần năng lượng để quyết định V/không V.');

// 08. Energy and the complete processing of the two features.
s=add('Đặc trưng 2: năng lượng và phân loại V',
 'RMS tính trên u_m trước cửa sổ. E dùng log10 RMS/q95 của WAV hiện tại với sàn1e−7. Strength được trung bình trượt3/5, log RMS trượt3, mode nearest ở mép. x_m=[strengthsmoothed,esmoothed], chuẩn hóa bằngμ/σtrain, mỗi nhánh fit riêng. P(V) dùngsigmoidcliplogit[-50,50]. NhãnV=1,UV/sil=0. Bướcmedianmask có thểđổi quyếtđịnhbanđầu. Hìnhlàphân bốtrainCEP thậtđãcótrongproject, cho thấystrengthVvàUV/silchồng lấn. Nguồn:experiments_classifier.features/fit,predict,training/cepstrum_distribution.png.');
eq(s,rr(sub(mi('r'),mi('m')),mo('='),sqrt(rr(frac(mn('1'),mi('N')),sumop(rr(mi('n'),mo('='),mn('0')),rr(mi('N'),mo('−'),mn('1')),sup(um(mi('n')),mn('2')))))),52,126,550,104,29);
eq(s,rr(sub(mi('e'),mi('m')),mo('='),sub(mt('log'),mn('10')),fence(frac(rr(mt('max'),fence(rr(sub(mi('r'),mi('m')),mo(','),sup(mn('10'),rr(mo('−'),mn('7')))))),rr(mt('max'),fence(rr(sub(mi('Q'),mn('0.95')),fence(mi('r')),mo(','),sup(mn('10'),rr(mo('−'),mn('7'))))))))),651,126,578,104,29);
s.images.add({blob:new Uint8Array(await fs.readFile(path.join(ROOT,'results/comparison/training/cepstrum_distribution.png'))),contentType:'image/png',fit:'contain',position:{left:48,top:250,width:1184,height:275},alt:'Phân bố strength và P(V) của cepstrum trên train, hình có sẵn trong dự án'});
tx(s,'Q0,95: phân vị 95% RMS của WAV hiện tại.',651,222,578,25,19,false,C.muted);
eq(s,rr(sub(mi('z'),mi('m')),mo('='),frac(rr(sub(mi('x'),mi('m')),mo('−'),sub(mi('μ'),mt('train'))),sub(mi('σ'),mt('train')))),53,542,480,92,29);
const gexpr=rr(sub(mi('w'),mi('s')),sub(mi('z'),mi('s')),mo('+'),sub(mi('w'),mi('e')),sub(mi('z'),mi('e')),mo('+'),mi('b'));
const sigexpr=frac(mn('1'),rr(mn('1'),mo('+'),mt('exp'),fence(rr(mo('−'),fence(gexpr)))));
eq(s,rr(sub(mi('p'),mi('m')),mo('='),sigexpr),650,542,580,92,29);
tx(s,'x gồm strength và log RMS sau làm mượt.',53,526,570,28,18,false,C.muted);
note(s,'Làm mượt strength: 3/5 khung; log RMS: 3 khung. Chuẩn hóa theo train, rồi so P(V) với T.');

// 08. Train-only parameter selection and native F1 equation.
s=add('Học ngưỡng và kiểm tra chéo theo file',
 'Trong mỗi fold3filehọcscaler/logistic/T;filethứ4chấmMAPE. BFGS tốiưu logloss+L2.001,nobalance,nophạtbias. Quét141T.15:.005:.85,chọnF1cao nhất trênphầnhọc. Mỗi nhánh4candidatevariants×32postconfigs=128. ChọnmacroMAPE4foldthấpnhất,F1pháhòa. Fitcuối4train. ĐườngF1làtrainingcurve từmodelcuối, khôngtest. CVdùngchọntham sốkhôngnestedestimate.Nguồn:f0_compare.train/config_grid,experiments_classifier.fit.');
table(s,[['Lượt','Dùng học','File giữ lại'],['1','3 file còn lại','phone_F1'],['2','3 file còn lại','phone_M1'],['3','3 file còn lại','studio_F1'],['4','3 file còn lại','studio_M1']],48,142,570,[90,280,200],51,23);
scatter(s,names.map(m=>series(nn(m),X.diagnostics[m].sweep.map(a=>a.T),X.diagnostics[m].sweep.map(a=>a.f1),C[m],2.2)),[653,140,582,329],{xmin:.15,xmax:.85,ymin:.75,ymax:1,unit:.2,xtitle:'Ngưỡng P(V)',ytitle:'F1 train',legend:true,xfmt:'0.00',yfmt:'0.00'});
eq(s,rr(sub(mi('F'),mn('1')),mo('='),frac(rr(mn('2'),mt('TP')),rr(mn('2'),mt('TP'),mo('+'),mt('FP'),mo('+'),mt('FN')))),53,426,562,103,34);
table(s,[['T','ACF','AMDF','Cepstrum'],['P(V) ≥ T','0,570','0,605','0,415']],669,500,562,[190,112,112,148],54,22);
para(s,'128 cấu hình/nhánh, chọn bằng MAPE.\nFit trên 4 train sau kiểm tra chéo.',53,554,565,82,24);
note(s,'F1 chọn T. MAPE chọn cấu hình toàn pipeline. Hai tiêu chí có vai trò khác nhau.');

// 09. Details of each extra processing stage and the actual sequence objective.
s=add('Hậu xử lý: thao tác, tham số và rủi ro',
 'Trung vịmask3/5cóthểloạiVđơnhoặclấpUVngắn. Localoctavewidth5ratio1.6:so medianlâncận,bỏtâm,quáthấpthửx2/x3,quácaothử/2,dùngbảnsaocũ. ACFtắtlocal. Viterbi xétf/2,f,2ftrong70–400,emission.01|log2factor|,transition.2|log2ratio|/sqrtgap,với gapchênhlệchchỉsốgiữahaiF0hữuhạn. QuaUVvẫncóliênkếtyếuhơn. Pitchmedian3chỉsửatâmhữuhạnkhôngđiềnNaN,AMDFtắt. Nguồn:experiments_classifier.predict/octave_correct/viterbi_octaves.');
table(s,[['Thứ tự','Cách làm và mục đích','Giới hạn'],['1. Trung vị nhãn','Đa số V trong 3/5 khung, giảm V đơn lẻ','Có thể xóa V ngắn hoặc lấp UV'],['2. Sửa octave cục bộ','Lệch median 5 khung quá tỷ lệ 1,6.\nThấp: thử ×2/×3; cao: thử /2.','Có thể sửa nhầm biến đổi thật'],['3. Viterbi','Chọn chuỗi từ f/2, f, 2f trong 70–400 Hz','Ưu tiên liên tục có thể đổi sai octave'],['4. Trung vị F0','3 khung, giảm điểm Hz nhảy; AMDF tắt','Chỉ sửa tâm hữu hạn, giữ NaN']],48,139,1184,[270,550,364],75,22);
para(s,'Viterbi cân bằng hai mục tiêu: ít đổi octave khỏi ứng viên và ít nhảy giữa các khung.\nQua khoảng không V, liên kết yếu hơn; không tự điền F0 vào khoảng trống.',53,540,1165,93,24);
note(s,'Ví dụ thực tế tác động từng bước nằm ở phần phân tích. Hậu xử lý có thể cải thiện hoặc làm sai F0.');
// 11. Overall results and components of the actual scoring metric.
s=add('Kết quả chung: AMDF có MAPE thấp nhất',
 'Selectedfinal:trainACF2.23449AMDF1.78940CEP21.87833,testACF4.75165AMDF3.58731CEP21.44040. Trainlàin-samplecuốikhôngCV. Hìnhbarvàbảngtừcomparison.json. ACFmeanAPE1.04409thấphơnAMDF1.17823,nhưngAMDFstd6.20299vànum3.38072thấphơnACF7.25686,5.95399. Kếtluậnchỉcho3pipelinevàtập4testđangcó,khôngxếphạngmọibiếnthểthếgiới. Nguồn:comparison.json summaryselectedfinal.');
bars(s,['ACF','AMDF','Cepstrum'],[{name:'Train',values:names.map(m=>sum(m,'train').average_mape_percent),fill:'#9DAFB4'},{name:'Test',values:names.map(m=>sum(m).average_mape_percent),fill:C.ink}],[42,146,682,371],26);
label(s,'APE trung bình trên test (%)',756,142,477);
table(s,[['Nhánh','Mean','Std','Num'],...names.map(m=>[nn(m),...['MAPE_F0mean_percent','MAPE_F0std_percent','MAPE_F0num_percent'].map(k=>vn(sum(m)[k]))])],755,204,478,[163,105,105,105],60,22);
tx(s,'3,59%',52,548,250,70,51,true,C.amdf);
para(s,'AMDF tốt hơn khi gộp cả ba chỉ số.\nACF vẫn có sai số F0mean trung bình nhỏ hơn.',318,551,895,80,27);
note(s,'MAPE thấp hơn tốt hơn. Train là dự đoán lại tập đã fit. So sánh cả pipeline, gồm bộ phân loại riêng.');

// 12. Per-file results and ranking interpretation.
s=add('MAPE từng file test của ba thuật toán (%)',
 'BảngselectedfinalMAPE. AMDFthắng3/4file,ACFthắngstudioF2. CEPphoneM270.13đónggóp81.7766%tổngMAPE4file;khôngcóphoneM2thìtrungbình3filekháccủaCEP5.20957nhưngđâychỉchẩnđoán,khôngloạifilekhỏichấm. ACFwithout3.50686AMDF2.26779. Điểmtrungbìnhcóthểbịmộtfilekéo,dođócầnxemtừngfile. Khôngsuyraquyluậttổngquátchophone/studio/namnữtừ4file. Nguồn:comparison.json,redesign.analysis.');

const fileTable=table(s,[['File test','ACF','AMDF','Cepstrum'],...files.map(f=>[f,...names.map(m=>vn(row(m,f).average_mape_percent))]),['TRUNG BÌNH',...names.map(m=>vn(sum(m).average_mape_percent))]],48,137,1184,[380,268,268,268],62,25);
for(let c=0;c<4;c++)fileTable.getCell(2,c).fill='#F0DFD0';
fileTable.getCell(2,3).text.style={typeface:FONT,fontSize:25,bold:true,color:C.amdf,autoFit:'none'};
const cepHard=row('cepstrum','phone_M2').average_mape_percent;
const cepOther=files.filter(f=>f!=='phone_M2').reduce((a,f)=>a+row('cepstrum',f).average_mape_percent,0)/3;
label(s,`Cepstrum: phone_M2 = ${vn(cepHard)}%; ba file khác TB = ${vn(cepOther)}%`,51,536,1160,C.amdf);
para(s,`Cao hơn ${vn(cepHard-cepOther)} điểm phần trăm, gấp ${vn(cepHard/cepOther)} lần trung bình ba file còn lại.\nVẫn chấm đủ bốn file, không loại phone_M2 khỏi kết quả.`,52,584,1160,65,24);
note(s,'Các nhận xét giới hạn ở bốn file đang có, chưa đủ suy ra khác biệt tổng quát giữa nam/nữ hoặc thiết bị.');


// 12. This is the measured explanation for differences between files, not an SNR guess.
s=add('Vì sao cepstrum lệch mạnh riêng ở phone_M2?',
 'Chẩn đoán dùngLABcũkhớpSHA,khôngthayMAPEchính. TỷlệUVgiữnhầmCEP xấp xỉ46–52% ởcả4file. Khácbiệt quyếtđịnhlàF0gánchoUV ởphoneM2cao207.59vsV137.09vàphântán53.95Hz;nhữngfilekhácμUVgầnμVhơn,hoặcđộphântántựnhiênVcủafilelớn. Vìtrộn2nhómcómeanxanhau,var tổngtăng. phoneM2V133UV30,σV20.82,σUV53.95,μV137.09μUV207.59,fullσ40.44. Đâyphântíchthốngkêchínhxác từgiátrịdựđoánvàmốccũ,khôngphảigiảthuyếttổngquátthiếtbịphonekém. Nguồn:error_analysis.json.');
table(s,[['File','UV bị giữ / UV cũ','Mean trên V','Mean trên UV','Std toàn chuỗi'],...files.map(f=>{const a=A.files[f].methods.cepstrum;return[f,`${a.by_old_label.uv.kept}/${a.by_old_label.uv.n}`,vn(a.by_old_label.v.kept_summary.F0mean,1),vn(a.by_old_label.uv.kept_summary.F0mean,1),vn(a.summary.F0std,1)];})],48,139,1184,[300,285,205,205,189],66,24);
label(s,'phone_M2: các khung UV nhận giá trị Hz xa nhóm V',52,507,1170,C.cepstrum);
para(s,'Các file khác cũng giữ nhầm UV, nhưng F0 gán cho UV gần nhóm V hơn.\nVì vậy mean/std có thể vẫn gần chuẩn dù số khung sai.',53,557,1164,84,25);
note(s,'V/UV ở bảng là nhãn thời gian cũ đã khớp WAV. Các mean/std là thống kê đầu ra dự đoán trong từng nhóm.');

// 13. The existing project figure is used unchanged, with a measured mixture explanation.
s=add('phone_M2: 30 khung UV làm tăng độ phân tán',
 'Ảnh gốc results/comparison/test/selected/phone_M2.png được dùngnguyênvẹn. TheoLABcũ,CEPgiữ133Vvà30UV,khônggiữsil. MeantrênV137.09,std20.82;trênUV207.59,std53.95;toànchuỗimean150.06std40.44. NếuchẩnđoánchỉxétdựđoánđúngvùngVcũ,std20.82,nhưngđây khôngphải kếtquảchấmlại vìmaskoracle. ACF/AMDFchỉgiữ2UVmỗi nhánh. MôhìnhCEPphânloạiVchưađủtáchUV. SaukhiđãgiữUV,cácgiátrịcaovàtrảirộnglàmmean/stdtăng. Vẫncònlỗipitch/hậuxửlýtrongVcũkhôngkhẳngđịnhtoànsaisốchỉdoUV.Nguồn:figuregốc,error_analysis.json.');
s.images.add({blob:new Uint8Array(await fs.readFile(path.join(ROOT,'results/comparison/test/selected/phone_M2.png'))),contentType:'image/png',fit:'contain',position:{left:48,top:128,width:738,height:492},alt:'Hình gốc waveform và ba contour phone_M2 từ dự án'});
table(s,[['Cepstrum','V cũ','UV cũ'],['Số khung giữ','133','30'],['Mean (Hz)','137,09','207,59'],['Std (Hz)','20,82','53,95']],815,145,415,[185,115,115],58,23);
para(s,'Trộn hai nhóm xa nhau làm std tăng\ntừ 20,82 lên 40,44 Hz.\n\nChuẩn mới: std 15,4 Hz.\nAPE std = 162,62%.',818,415,410,181,25);
note(s,'Phân tích vùng V/UV dùng LAB cũ. Không dùng mask từ nhãn cũ để thay đầu ra chấm MAPE.');

// 14. Exact false-voicing cause at one frame, including feature contributions.
s=add('UV tại 2,3825 s: vì sao cepstrum giữ nhầm?',
 'KhungphoneM2tâm2.3825nằmtrọnUVcũ2.30–2.43,khôngsátbiên25ms. Đặc trưngenergyz=1.0052ởcả3nhánh. CEPzstrength−.6461,ws.5305tạo−.3427;energywe3.7866tạo+3.8064,b−.591,logit2.872P.94648>T.415. ACFstrengthterm−3.452vàAMDF−3.576bùenergy,raP.321/.411dướingưỡng. CEPgán269.331HzchoUV,làFPtheoLABcũ; khôngphảichỉdoViterbivìmộtkhungnàygiữnguyênqua5stage. Chỉđánhgiáđónggópvàkếtquảtạikhungnày,khôngsuyracoefficientlàfeatureimportancecầunàocũngđúng. Nguồn:error_analysis.json,models/*.json.');
const ex=A.examples.uv_failure;
eq(s,rr(mi('g'),mo('='),sub(mi('w'),mi('s')),sub(mi('z'),mi('s')),mo('+'),sub(mi('w'),mi('e')),sub(mi('z'),mi('e')),mo('+'),mi('b'),mo(','),mi('p'),mo('='),frac(mn('1'),rr(mn('1'),mo('+'),sup(mi('e'),rr(mo('−'),mi('g')))))),50,115,1180,91,32);
for(const [i,m] of names.entries()){
 const d=ex.methods[m].curve,low=Math.min(...d.y),high=Math.max(...d.y),pad=(high-low)*.1;
 label(s,nn(m),52+i*400,215,370,C[m]);
 scatter(s,[series(nn(m),d.x,d.y,C[m],2)],[44+i*400,258,380,177],{xmin:2.5,xmax:14.3,ymin:low-pad,ymax:high+pad,unit:4,xtitle:m==='cepstrum'?'Quefrency (ms)':'Lag (ms)',yfmt:'0.00'});
}
table(s,[['Nhánh','Tuần hoàn','Năng lượng','Bias','g','P(V)','Quyết định'],...names.map(m=>{const d=ex.methods[m],b=E.models[m].modes.selected.fit.coefficients;return[nn(m),vn(b[0]*d.zfeatures[0]),vn(b[1]*d.zfeatures[1]),vn(b[2]),vn(b[0]*d.zfeatures[0]+b[1]*d.zfeatures[1]+b[2]),vn(d.p,3),m==='cepstrum'?'Giữ 269,33 Hz':'Loại F0'];})],48,462,1184,[215,170,170,135,135,150,209],43,22);
note(s,'Trong mô hình cepstrum, đóng góp năng lượng +3,81 lấn át tuần hoàn −0,34 tại chính khung UV này.');

// 15. Excellent count error is not proof of excellent V/UV discrimination.
s=add('phone_F2: F0num và độ đúng của mặt nạ V',
 'F0num mới219,nhãncũV235. ACF TP223 FP12 FN12=>235pred. AMDF TP206 FP14 FN29=>220pred. VớioldlabelsACFítbỏsótVhơn,nhưngcountthầyAMDFgầnhơn. IdentityKpred=KoldV−FN+FP, Kpred−Knewref=(KoldV−Knewref)+FP−FN. ACF16+12−12=16,AMDF16+14−29=1. Vìnhãncũvà3thốngkêmớikhôngđịnhnghĩacùngmộtchuẩntheokhung, khôngdùngoldVcountthayF0numnew. CEP225TP32FP10FN=257;std30.33gầnnew30.7nhưngnumAPE17.35. Phần nàygiảithíchvìsaomộtchỉsốgầnnhauthìkhôngđồngnghĩatoànbộmaskđúng. Nguồn:error_analysis.json,comparison.json.');
table(s,[['phone_F2','ACF','AMDF','Cepstrum'],['F0num dự đoán','235','220','257'],['APE num theo chuẩn mới','7,31%','0,46%','17,35%'],['TP theo nhãn cũ','223','206','225'],['FP theo nhãn cũ','12','14','32'],['FN theo nhãn cũ','12','29','10']],48,143,1184,[470,238,238,238],56,24);
para(s,'Giữ nhầm và bỏ sót có thể bù trừ trong tổng số khung.\nACF vẫn giữ 235 khung dù có 12 FP và 12 FN theo mốc cũ.',53,505,1165,74,25);
para(s,'Chuẩn mới: 219 khung. Số V theo LAB cũ: 235 khung.\nAMDF gần F0num mới hơn, nhưng bỏ sót V cũ nhiều hơn ACF.',53,590,1165,58,23);
note(s,'Hai bộ nhãn có mục đích khác nhau. Điểm MAPE chính thức vẫn dùng ba thống kê mới.');

// 16. Counterexample to a universal winner, using an existing project figure.
s=add('studio_F2: vì sao ACF đạt MAPE thấp hơn?',
 'Ảnhgốctừresults/comparison/test/selected/studio_F2.png. Chuẩnmean198.6,std47.8,num139. ACF201.516,46.589,138;AMDF201.356,45.929,137. MeanAPEACF1.468hơnAMDF1.388mộttí,nhưngstd2.534vs3.914vànum.719vs1.439khiếnACFMAPE1.574vs2.247. PhânrãchênhMAPEAMDF−ACF=(−.0808+1.3797+.7194)/3=.6728điểm%. DữliệunàycóUVcũ23khungso65ởphoneM2vàσchuẩnlớn47.8,cácgiátrịUVgầnnhómVhơn,khôngtạocụmxa nhưphoneM2. Khônggánnguyênnhânduy nhấtchothiếtbịstudiohaygiọngnữ. Nguồn:figuregốc,comparison.json,error_analysis.json.');
s.images.add({blob:new Uint8Array(await fs.readFile(path.join(ROOT,'results/comparison/test/selected/studio_F2.png'))),contentType:'image/png',fit:'contain',position:{left:48,top:128,width:738,height:492},alt:'Hình gốc waveform và ba F0 contour studio_F2'});
table(s,[['APE (%)','ACF','AMDF'],['Mean','1,47','1,39'],['Std','2,53','3,91'],['Num','0,72','1,44'],['MAPE','1,57','2,25']],815,146,415,[185,115,115],54,24);
para(s,'Mean của AMDF nhỉnh hơn.\nACF thắng ở std và num.\n\nCấu trúc lỗi khác phone_M2:\nUV ít hơn, không tạo nhóm Hz\nxa vùng V như trường hợp kia.',819,457,408,174,24);
note(s,'Kết luận cho file này, không suy rộng rằng ACF luôn tốt hơn với giọng nữ hoặc thiết bị studio.');
// 16. Explain the contribution of the extra processing steps.
s=add('Ảnh hưởng của từng bước hậu xử lý',
 'Giữnguyênmodelsselected,khôngfitlại,khôngchọncấuhìnhtheotest. Dòngbảnglàcộngdồnbướctheođúngthứtự,khôngphảiloạitừngthànhphầnđộclập. MAPElogisticACF15.57AMDF7.34CEP52.02,saucuối4.75,3.59,21.44. MasklàmAMDFtăngnhẹ7.34→7.42,khôngphảibướcnàocũngtốt. LocalACFtắt,pitchmedianAMDFtắt. Nhậnxétthứhạngphảiđượcgắnchotoànpipeline. ControlledAMDF3.56565vsselected3.58731khácnhẹchọntrainkhôngđảmbảotestgiảm. Nguồn:extra.ablation,experiments_classifier.predict.');
const stage=[['logistic','Sau logistic'],['mask','+ Trung vị nhãn'],['local','+ Sửa octave cục bộ'],['viterbi','+ Viterbi'],['final','+ Trung vị F0 nếu bật']];
table(s,[['MAPE test (%)','ACF','AMDF','Cepstrum'],...stage.map(([k,n])=>[n,...names.map(m=>vn(X.ablation[m].test[k]))])],48,138,1184,[490,230,230,234],59,24);
label(s,'Trung vị nhãn không luôn làm MAPE giảm',51,529,1160,C.amdf);
para(s,'Khung V tại 1,1525 s: cepstrum 99,85 Hz qua local vẫn giữ nguyên.\nViterbi đổi thành 199,70 Hz, trong khi ACF/AMDF cuối gần 97,7 Hz.',52,579,1160,69,24);
note(s,'Chẩn đoán cộng dồn bằng mô hình đã lưu. Không dùng bảng test này để chọn lại cấu hình.');

// 17. Separates evidence, inference and future work.
s=add('Giới hạn và các giả thuyết cần kiểm chứng',
 'KhôngcópitchGTframe:khôngchấmđượcoctaveerrorhoặcRMSEframe,chỉ3thốngkê. 4train4testquánhỏđểkhẳngđịnhrobustdomain. Âmthanhtesttừngđượcthamkhảonênkhôngblind. CVdùngchọn128cấuhìnhkhôngnested. 25mschỉ1.75chu kỳở70Hz,làhạnchếthôngtin,khôngđãchứngminhlànguyênnhânphoneM2. Đỉnhcepstrumcóthểbịảnhhưởngbởikhung/phổlàgiảthuyết,chưakiểmchứngriêng. Cácđềxuấttrênslidechưacàiđặthoặcchưathuđủnhãn. MAPEba sốcóthểchecontourđảongược. Dùngbộlọc2chiềuvàq95cảfilelàoffline. Nguồn:code,dataset,comparison.json.');
table(s,[['Quan sát / giới hạn','Hệ quả','Cách kiểm chứng tiếp'],['LAB chỉ có 3 số','MAPE thấp chưa xác nhận\nđúng pitch từng khung','Thu thập F0 chuẩn theo khung'],['25 ms ở 70 Hz: 1,75 chu kỳ','Có thể thiếu thông tin\nđể nhận diện chu kỳ','Khảo sát khung dài hơn trên train'],['Hậu xử lý ưu tiên liên tục','Có thể đổi octave hoặc\nlàm mất biến đổi giọng thật','Kiểm tra các đoạn nhảy, dùng nhãn pitch'],['4 train, 4 test đã tham khảo','Chưa đủ kết luận tổng quát\ncho thiết bị hoặc người mới','Đóng băng mô hình, thử dữ liệu mới']],48,140,1184,[350,400,434],86,23);
note(s,'Các hướng ở cột cuối là đề xuất kiểm chứng, không phải cải tiến đã chứng minh trong bài này.');

// 18. A conclusion with scope, rather than an unsupported universal ranking.
s=add('Kết luận từ kết quả so sánh',
 'Trongphạmviđãchạy,AMDFselectedMAPE3.5873thấpnhất,ACF4.7516,CEP21.4404. AMDFthắng3fileACFthắngstudioF2. TrungbìnhF0meanACFthấpnhưngAMDFstd/numgộptốthơn. CEPcầnxétđỉnhứngviênlẫnV/hậuxửlý,khôngđổmọilỗichomộtkhối. Bàihọcchính:3thốngkêkhácnhau,điểmtheofilequantrọng,voicingvàpitchlà2việckhác. Chạylạievaluatenạpmodelsđãlưu,chạy8file3nhánhkhôngfit. PredictinputdirWAVmớikhôngcầnLAB.Nguồn:f0_compare.py,comparison.json.');
tx(s,'AMDF',52,143,460,70,54,true,C.amdf);tx(s,'3,59% MAPE test',52,221,1170,77,55,true,C.ink);
para(s,'ACF: 4,75%          Cepstrum: 21,44%',55,322,1160,48,31);
para(s,'Kết luận áp dụng cho dữ liệu và cấu hình đã khảo sát.\nThứ hạng từng file khác nhau, cần xem cả contour và ba thành phần sai số.',54,403,1165,91,27);
label(s,'Tái lập bằng mô hình đã lưu',53,532,1160);
tx(s,'python f0_compare.py evaluate',54,585,1160,48,30,true,C.amdf);
note(s,'Các slide sau là phụ lục để giải thích phép tính, cấu hình và các trường hợp cụ thể.');

// 19. Both training statistics and selected parameters retained in one appendix.
s=add('Phụ lục: cấu hình và thống kê trên train',
 'Tham sốtừmodesselected. TấtcảL2.001noclassbalancing,Viterbiemission.01transition.2. CEPFFT4Nfloor1e−6. Scorewindows3,5,3;mask3,5,3;pitch3,1,3;local0,5,5ratio1.6. Mean/stdstrengthsaulàmmượttrên1291khungcũ,614V677nonV=180UV497sil,trướcchuẩnhóaz. Khôngđồngnhấtnhãncũ614VvớiF0numLABmới. Nguồn:models/*.json,extra.diagnostics.');
table(s,[['Tham số','ACF','AMDF','Cepstrum'],['Cửa sổ, ứng viên','Chữ nhật, đỉnh cao','Chữ nhật, đáy đầu <0,35','Hamming, đỉnh cao'],['Score / mask / pitch','3 / 3 / 3','5 / 5 / tắt','3 / 3 / 3'],['Local octave','Tắt','5 khung, ratio 1,6','5 khung, ratio 1,6'],['Ngưỡng P(V)','0,570','0,605','0,415']],48,132,1184,[320,278,304,282],51,23);
label(s,'Strength sau làm mượt, chưa chuẩn hóa z',51,418,1160);
table(s,[['Nhánh','Mean V','Std V','Mean không V','Std không V'],...names.map(m=>{const d=X.diagnostics[m].stats;return[nn(m),vn(d.v.mean,3),vn(d.v.std,3),vn(d.non_v.mean,3),vn(d.non_v.std,3)];})],48,466,1184,[270,200,200,257,257],43,23);
note(s,'V: 614 khung, không V: 677 khung theo LAB cũ. Các thang đo khác nhau nên mỗi nhánh học scaler riêng.');


// 21. Exact logistic objective, regularization and a numeric example.
s=add('Phụ lục: học logistic và ví dụ tính xác suất',
 'Loss trungbìnhbinarycrossentropy+.5lambda||w||²,lambda.001,nophạtbias. BFGStốiưuw,b,sauđóquétF1chọnT. Ví dụkhungVtrainAMDF với z≈.9869,.9823;w≈3.71453,2.61609,b.588709;g≈6.824,P≈.9989. CôngthứcnativeOMMLphân số,mũ,chỉ số chỉnhsửatrongPowerPoint. Khôngthayđổicode/môhình. Nguồn:experiments_classifier.fit,models/amdf.json.');
const fit=E.models.amdf.modes.selected.fit,le=X.diagnostics.amdf.example;
table(s,[['Đặc trưng','x','Mean train','Std train','z'],['Strength',vn(le.raw[0],4),vn(fit.feature_mean[0],4),vn(fit.feature_std[0],4),vn(le.standardized[0],4)],['Log RMS',vn(le.raw[1],4),vn(fit.feature_mean[1],4),vn(fit.feature_std[1],4),vn(le.standardized[1],4)]],48,139,1184,[300,210,225,225,224],61,24);
const gi=sub(mi('g'),mi('i')),yi=sub(mi('y'),mi('i'));
const lossTerm=rr(mt('ln'),fence(rr(mn('1'),mo('+'),sup(mi('e'),gi))),mo('−'),yi,gi);
const lossExpr=rr(mt('Loss'),mo('='),frac(mn('1'),mi('M')),sumop(rr(mi('i'),mo('='),mn('1')),mi('M'),fence(lossTerm)),mo('+'),frac(mi('λ'),mn('2')),sup(rr(mo('‖'),mi('w'),mo('‖')),mn('2')));
eq(s,lossExpr,52,368,1170,119,31);
eq(s,rr(mi('g'),mo('≈'),mn('3.715'),sub(mi('z'),mn('1')),mo('+'),mn('2.616'),sub(mi('z'),mn('2')),mo('+'),mn('0.589'),mo('='),mn('6.824')),53,507,1168,71,31);
eq(s,rr(mi('p'),mo('='),frac(mn('1'),rr(mn('1'),mo('+'),sup(mi('e'),rr(mo('−'),mn('6.824'))))),mo('≈'),mn('0.9989'),mo('>'),mi('T'),mo('='),mn('0.605')),53,576,1168,72,31);
note(s,'λ = 0,001. Không cân bằng lớp, không phạt bias. μ và σ train giữ nguyên khi dự đoán file mới.');
// 21. Overview of all four contours remains available.
s=add('Phụ lục: F0 contour của đủ bốn file test',
 'Cả4filegiữđúngcontourselectedfinal,sovớichuẩnmeanstdnumkhôngvẽGTframe. CóthểđốichiếustudioM2CEPmeanrấtgầnchuẩnAPE.1293nhưngnum132vs116APE13.7931,MAPE5.3564. Khôngxemmeanthấplàtoàncontourđúng. Đầuratrongresults/comparison/test/frames/*.csv và4figure*.pngcủamộtlệnhevaluate. Nguồn:extra.all_test,comparison.json.');
legend(s,53,119,350);
for(const [i,f] of files.entries()){
 const x=44+(i%2)*620,y=172+Math.floor(i/2)*229;
 tx(s,f,x+9,y-4,565,33,25,true);
 contour(s,f,[x,y+39,574,182]);
}
note(s,'Xanh dương: ACF, cam: AMDF, xanh lá: cepstrum. Khoảng trống là F0 không xác định.');


// 23. True interpolation, rather than plain-text ASCII fractions.
s=add('Phụ lục: cửa sổ và nội suy parabol',
 'Nội suy bađiểm quanhcựctrịđãchọn. VớiđáyAMDF,đổidấuđểdùngcôngthứccựcdạihoặcdùngcùngtỷsốδ trực tiếp. Codechặn±.5mẫu;chỉnộisuykhibêntrongmiềntìmvàđộcongphùhợp. ACF/AMDFselectedchữnhật,cepHamming,khôngmặcđịnhHannluôntốt. Nguồn: f0_methods.frame_curve/candidate_grid.');
label(s,'Cửa sổ đã khảo sát',50,127,565);
scatter(s,Object.entries(X.windows.y).map(([n,y],i)=>series(n,X.windows.t,y,[C.ink,C.amdf,C.cepstrum][i],2.3)),[43,178,574,286],{xmin:0,xmax:25,ymin:0,ymax:1.1,unit:5,xtitle:'Vị trí khung (ms)',legend:true});
label(s,'Ba mẫu quanh đáy AMDF',670,127,565);
const ip=X.interpolation;
scatter(s,[series('Parabol',ip.fit_x,ip.fit_y,C.amdf,2.5),series('Ba mẫu',ip.x,ip.y,C.ink,0,'circle')],[660,178,574,286],{xmin:366,xmax:368,ymin:.17,ymax:.195,unit:.5,xtitle:'Lag (mẫu)',legend:true,yfmt:'0.000'});
eq(s,rr(mi('δ'),mo('='),frac(rr(mi('a'),mo('−'),mi('c')),rr(mn('2'),fence(rr(mi('a'),mo('−'),mn('2'),mi('b'),mo('+'),mi('c')))))),52,491,565,109,34);
eq(s,rr(ss(mi('τ'),mi('m'),mo('⋆')),mo('='),sub(mi('τ'),mt('int')),mo('+'),mi('δ'),mo('≈'),mn('367.3276')),674,491,555,109,31);
para(s,'F0 từ 120,16 thành 120,06 Hz ở fs = 44.100 Hz. Nội suy tinh vị trí cực trị, chưa xác nhận chọn đúng chu kỳ.',53,609,1164,41,24);
note(s,'a, b, c là ba giá trị liên tiếp tại lag τ−1, τ, τ+1. δ được chặn trong ±0,5 mẫu.');

// 24. Mean/std/count definitions and exact mixture variance explain the reported std increase.
s=add('Phụ lục: thống kê F0 và phương sai khi trộn nhóm',
 'TậpVởcôngthức làchỉ số F0hữu hạn củađầuracuối,khôngphảibắtbuộcnhãncũV. K=|V|,meanvàstd dùngddof0. Côngthứcvartrộn2nhómchuẩn:σ²=wσV²+(1−w)σU²+w(1−w)(μV−μU)². ÁpdụngCEPphoneM2với133/163và30/163nhãncũ:ba đónggópphươngsai353.6933,535.6351,746.3974 tổng1635.7258,sd40.4441. Đâyidentityđúngtrêncáckhungdựđoánđãgiữ,chứngminhcụmUVcaovàphântánlàmstdtăng;khôngphảichấmlạibằngmaskoracle. Nguồn:f0_compare.summary,error_analysis.json.');
eq(s,rr(mi('K'),mo('='),abs(mi('I')),mo(','),mi('μ'),mo('='),frac(mn('1'),mi('K')),sumop(rr(mi('m'),mo('∈'),mi('I')),mi(''),sub(mi('F'),rr(mn('0'),mo(','),mi('m'))))),53,110,1168,104,32);
eq(s,rr(mi('σ'),mo('='),sqrt(rr(frac(mn('1'),mi('K')),sumop(rr(mi('m'),mo('∈'),mi('I')),mi(''),sup(fence(rr(sub(mi('F'),rr(mn('0'),mo(','),mi('m'))),mo('−'),mi('μ'))),mn('2')))))),53,256,1168,114,32);
eq(s,rr(sup(mi('σ'),mn('2')),mo('='),mi('w'),ss(mi('σ'),mi('V'),mn('2')),mo('+'),fence(rr(mn('1'),mo('−'),mi('w'))),ss(mi('σ'),mi('U'),mn('2')),mo('+'),mi('w'),fence(rr(mn('1'),mo('−'),mi('w'))),sup(fence(rr(sub(mi('μ'),mi('V')),mo('−'),sub(mi('μ'),mi('U')))),mn('2'))),53,397,1168,99,31);
table(s,[['phone_M2 / cepstrum','Trong V cũ','Trong UV cũ','Giữa hai nhóm','Tổng'],['Đóng góp phương sai','353,69','535,64','746,40','1.635,73']],48,527,1184,[350,200,200,234,200],49,24);
note(s,'I: chỉ số F0 hữu hạn. K là F0num. w = 133/163. V/U: hai nhóm theo LAB cũ, dùng giải thích đầu ra.');

if(P.slides.items.length!==25)throw new Error(`Expected 25 slides, got ${P.slides.items.length}`);
const cleanNotes=JSON.parse(await fs.readFile(path.join(SOURCE,'notes.json'),'utf8'));
for(let i=0;i<SL.length;i++){
 if(!cleanNotes[i])throw new Error(`Missing notes for slide ${i+1}`);
 SL[i].notes=cleanNotes[i];
 P.slides.items[i].speakerNotes.textFrame.setText(cleanNotes[i]);
}
const version=process.env.BT2_SLIDE_REVISION??'v1';
const candidate=path.join(BUILD,`candidate_${version}.pptx`);
await(await PresentationFile.exportPptx(P)).save(candidate);
await fs.writeFile(path.join(BUILD,'native_equations.json'),JSON.stringify(Q,null,2));
const patch=spawnSync('powershell.exe',['-NoProfile','-ExecutionPolicy','Bypass','-File',path.join(SOURCE,'patch_math.ps1'),'-Pptx',candidate,'-Manifest',path.join(BUILD,'native_equations.json')],{encoding:'utf8'});
if(patch.status!==0)throw new Error(patch.stderr||patch.stdout);
console.log(patch.stdout);
await fs.writeFile(path.join(BUILD,'slide_notes.json'),JSON.stringify(SL,null,2));
const FINAL=path.join(ROOT,`presentation/BT2_rebuilt_${version}.pptx`);
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,finalPath:FINAL,pythonExecutable:PYTHON,
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',...[...new Set(tables)].flatMap(n=>['--require-native-table-slide',String(n)])],
 requiredNativeTableOwnerSlides:[...new Set(tables)],requiredNativeChartOwnerSlides:[...new Set(charts)],materializeLiteralChartWorkbooks:true,
 fontPolicy:{basis:'design',families:[FONT,'Cambria Math']},verifyArtifactToolImport:true,receiptPath:path.join(BUILD,`validation_${version}.json`)});
console.log(JSON.stringify({finalPath:FINAL,sha:result.finalSha256,slides:25,equations:Q.length}));
