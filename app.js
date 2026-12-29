(() => {
'use strict';
const canvas=document.querySelector('#scene'),ctx=canvas.getContext('2d');
const intro=document.querySelector('#intro'), message=document.querySelector('#message');
const portraitUI=document.querySelector('#portrait'), finale=document.querySelector('#finale');
const $=id=>document.getElementById(id);
const asset=(name)=>{const im=new Image();im.src='assets/'+name;return im};
const openImg=asset('IMG_20261218_012558_305.jpg'), closedImg=asset('1798478545209.jpg');
const flowerNames=['flowerA1.png','flowerA2.png','flowerA3.png','flowerA4.png','flowerB1.png','flowerB2.png','flowerB3.png','flowerB4.png'];
const butterflyNames=['butterfly1.png','butterfly2.png','butterfly3.png','butterfly4.png','butterfly5.png','butterfly6.png'];
const flowers=flowerNames.map(asset), butterflies=butterflyNames.map(asset);
const messages=[
'في بداية السنة الجديدة حبيت أقولك إنك أجمل حاجة أنا طلعت بيها السنة دي',
'انتي الحاجة الوحيدة الي حبتها في حياتي والسبب الي بحارب عشانه السبب الي مخليني أكمل.',
'انتي حبي الأول وحبي الأخير انتي أساس كل حاجة السنة دي بحبك يا هيامي.'
];
let W=0,H=0,DPR=1,raf=0,startAt=0,phase='intro',particles=[],stars=[],garden=[],flight=[],portraitOpen=[],portraitClosed=[],blink=0,lastMessage=-1,resizeTimer;
const rand=(a,b)=>a+Math.random()*(b-a), lerp=(a,b,t)=>a+(b-a)*t, clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function ready(im){return im.complete&&im.naturalWidth>0}
function resize(){
 DPR=Math.min(window.devicePixelRatio||1,1.65);W=innerWidth;H=innerHeight;
 canvas.width=Math.round(W*DPR);canvas.height=Math.round(H*DPR);canvas.style.width=W+'px';canvas.style.height=H+'px';
 ctx.setTransform(DPR,0,0,DPR,0,0);
 stars=Array.from({length:Math.round(W*H/1250)},()=>({x:rand(0,W),y:rand(0,H),r:rand(.35,1.55),a:rand(.15,.8),s:rand(.4,1.7),p:rand(0,6.28)}));
 garden=Array.from({length:Math.min(210,Math.floor(W/3.8))},(_,i)=>({x:rand(-20,W+20),y:rand(H*.48,H*1.05),s:rand(15,43),f:Math.floor(rand(0,flowers.length)),p:rand(0,6.28),depth:rand(.35,1)}));
 flight=Array.from({length:7},(_,i)=>({f:i%butterflies.length,x:rand(0,W),y:rand(H*.16,H*.72),s:rand(23,48),p:rand(0,6.28),speed:rand(.35,.85)}));
 makeParticles();
}
function heartPoint(){
 const a=Math.random()*Math.PI*2,r=Math.sqrt(Math.random());
 const x=16*Math.pow(Math.sin(a),3),y=13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a);
 const scale=Math.min(W,H)*.023;
 return {x:W*.5+x*r*scale,y:H*.49-y*r*scale};
}
function makeParticles(){
 const n=Math.min(6800,Math.max(3000,Math.floor(W*H/145))); 
 particles=Array.from({length:n},()=>({x:rand(0,W),y:rand(0,H),tx:rand(0,W),ty:rand(0,H),vx:0,vy:0,size:rand(.8,2.5),h:rand(315,390),a:rand(.55,1),p:rand(0,6.28),flower:Math.random()<.12?Math.floor(rand(0,flowers.length)):-1,color:null}));
 if(phase==='heart')targetHeart(); else if(phase==='garden'||phase==='butterflies')targetGarden(); else if(phase==='portrait')targetPortrait(blink?portraitClosed:portraitOpen);
}
function getImagePoints(im){
 if(!ready(im))return [];
 const maxW=Math.min(W*.64,560),maxH=Math.min(H*.76,700),scale=Math.min(maxW/im.naturalWidth,maxH/im.naturalHeight);
 const w=Math.max(1,Math.floor(im.naturalWidth*scale)),h=Math.max(1,Math.floor(im.naturalHeight*scale));
 const c=document.createElement('canvas');c.width=w;c.height=h;const q=c.getContext('2d',{willReadFrequently:true});
 q.drawImage(im,0,0,w,h);const d=q.getImageData(0,0,w,h).data,pts=[];
 // Keep the recognizable photo silhouette but sample darker pixels lightly too.
 const step=Math.max(2,Math.round(Math.sqrt((w*h)/42000))); 
 for(let y=0;y<h;y+=step)for(let x=0;x<w;x+=step){
  const k=(y*w+x)*4,r=d[k],g=d[k+1],b=d[k+2],v=(r+g+b)/3;
  if(v>14){pts.push({x:W/2-w/2+x,y:H*.48-h/2+y,color:`rgba(${r},${g},${b},.96)`});}
 }
 return pts;
}
function targetHeart(){particles.forEach(p=>{const q=heartPoint();p.tx=q.x;p.ty=q.y;p.color=null;});}
function targetGarden(){particles.forEach(p=>{p.tx=rand(-W*.08,W*1.08);p.ty=rand(H*.36,H*1.08);p.color=null;});}
function targetPortrait(pts){
 if(!pts.length)return;
 const offset=Math.floor(Math.random()*Math.max(1,pts.length));
 particles.forEach((p,i)=>{const q=pts[(offset+Math.floor(i*pts.length/particles.length))%pts.length];p.tx=q.x;p.ty=q.y;p.color=q.color;p.size=rand(.75,1.75);p.flower=-1;});
}
function drawBg(t){
 const g=ctx.createRadialGradient(W*.5,H*.48,0,W*.5,H*.48,Math.max(W,H)*.78);
 g.addColorStop(0,'#321332');g.addColorStop(.52,'#10091c');g.addColorStop(1,'#020208');ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 for(const s of stars){ctx.globalAlpha=s.a*(.6+.4*Math.sin(t*s.s+s.p));ctx.fillStyle='#fff0fa';ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,Math.PI*2);ctx.fill();}
 ctx.globalAlpha=1;
}
function drawFlower(x,y,size,index,alpha=1,rotation=0){
 const im=flowers[index%flowers.length];if(!ready(im))return;
 ctx.save();ctx.translate(x,y);ctx.rotate(rotation);ctx.globalAlpha=alpha;ctx.shadowColor='#ff8bc9';ctx.shadowBlur=size*.22;ctx.drawImage(im,-size/2,-size/2,size,size);ctx.restore();
}
function drawRose(t){
 const im=flowers[0],b=butterflies[2],size=Math.min(W*.55,H*.40,330),x=W/2,y=H*.37;
 if(ready(im)){ctx.save();ctx.shadowColor='#ff5cae';ctx.shadowBlur=45;ctx.drawImage(im,x-size/2,y-size/2,size,size);ctx.restore();}
 // delicate stem and leaves
 ctx.save();ctx.strokeStyle='#397d56';ctx.lineWidth=5;ctx.beginPath();ctx.moveTo(x,y+size*.24);ctx.bezierCurveTo(x-15,y+size*.55,x+12,y+size*.78,x,y+size*1.18);ctx.stroke();
 ctx.fillStyle='#397d56';ctx.beginPath();ctx.ellipse(x-size*.2,y+size*.75,size*.17,size*.07,-.45,0,Math.PI*2);ctx.fill();ctx.restore();
 if(ready(b)){const s=size*.25;ctx.save();ctx.translate(x+size*.12,y-size*.15);ctx.rotate(Math.sin(t*1.8)*.07);ctx.scale(.88+.12*Math.sin(t*5),1);ctx.shadowColor='#ffb8df';ctx.shadowBlur=22;ctx.drawImage(b,-s/2,-s/2,s,s);ctx.restore();}
}
function drawMiniParticle(p,t){
 const wob=Math.sin(t*2+p.p)*.17,sz=p.size*(1+wob);
 if(p.flower>=0&&phase!=='portrait'){drawFlower(p.x,p.y,sz*6,p.flower,.8,.3*Math.sin(t+p.p));return;}
 ctx.globalAlpha=p.a;ctx.fillStyle=p.color||`hsla(${p.h},92%,${68+12*Math.sin(t+p.p)}%,.95)`;ctx.shadowColor=p.color||'#ff78c9';ctx.shadowBlur=phase==='portrait'?8:5;
 ctx.beginPath();ctx.arc(p.x,p.y,sz,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;ctx.globalAlpha=1;
}
function drawGarden(t){
 garden.forEach((g,i)=>{const sway=Math.sin(t*.8+g.p)*5;drawFlower(g.x+sway,g.y,g.s,g.f,.35+.5*g.depth,Math.sin(t*.45+g.p)*.08);});
}
function drawButterflies(t){
 flight.forEach((b,i)=>{const im=butterflies[b.f];if(!ready(im))return;const x=(b.x+Math.sin(t*b.speed+b.p)*W*.13+W)%W,y=b.y+Math.cos(t*.8+b.p)*H*.055,s=b.s*(.9+.1*Math.sin(t*8+b.p));
 ctx.save();ctx.translate(x,y);ctx.rotate(Math.sin(t*.8+b.p)*.2);ctx.globalAlpha=.86;ctx.shadowColor='#ff9bd5';ctx.shadowBlur=16;ctx.drawImage(im,-s/2,-s/2,s,s);ctx.restore();});
}
function draw(t){
 drawBg(t);
 if(phase==='intro'){drawRose(t);}
 if(phase==='heart'){particles.forEach(p=>drawMiniParticle(p,t));}
 if(phase==='garden'||phase==='butterflies'){drawGarden(t);particles.forEach(p=>drawMiniParticle(p,t));if(phase==='butterflies')drawButterflies(t);}
 if(phase==='portrait'){particles.forEach(p=>drawMiniParticle(p,t));drawButterflies(t);}
}
function update(t){
 for(const p of particles){const dx=p.tx-p.x,dy=p.ty-p.y;p.vx=(p.vx+dx*(phase==='portrait'?.019:.014))*(phase==='portrait'?.78:.83);p.vy=(p.vy+dy*(phase==='portrait'?.019:.014))*(phase==='portrait'?.78:.83);p.x+=p.vx+Math.sin(t+p.p)*.10;p.y+=p.vy+Math.cos(t*.9+p.p)*.10;}
}
function messageAt(i){
 if(i===lastMessage)return;lastMessage=i;message.classList.remove('show');
 setTimeout(()=>{if(phase==='intro'){message.textContent=messages[i];message.classList.add('show');}},650);
}
function setPhase(next){
 if(phase===next)return;phase=next;
 if(next==='heart')targetHeart();
 if(next==='garden'||next==='butterflies')targetGarden();
 if(next==='portrait'){portraitUI.classList.add('show');portraitOpen=getImagePoints(openImg);portraitClosed=getImagePoints(closedImg);blink=0;targetPortrait(portraitOpen);}
}
function timeline(t){
 // Intro: butterfly and rose, three exact messages.
 if(t<18){if(phase!=='intro'){phase='intro';intro.classList.remove('hide');portraitUI.classList.remove('show');finale.classList.remove('show');}
  intro.classList.remove('hide');messageAt(Math.min(2,Math.floor(t/6)));return;}
 intro.classList.add('hide');
 // The original visual journey: heart -> flower field -> butterflies -> portrait.
 if(t<22){setPhase('heart');return;}
 if(t<30){setPhase('garden');return;}
 if(t<35){setPhase('butterflies');return;}
 setPhase('portrait');
 const cycle=(t-35)%4.6,closed=cycle>3.35&&cycle<3.72,want=closed?1:0;
 if(want!==blink){blink=want;targetPortrait(want?portraitClosed:portraitOpen);}
 if(t>40)finale.classList.add('show');
}
function frame(now){const t=(now-startAt)/1000;timeline(t);update(t);draw(t);raf=requestAnimationFrame(frame);}
function start(){
 cancelAnimationFrame(raf);startAt=performance.now();phase='intro';lastMessage=-1;blink=0;
 intro.classList.remove('hide');portraitUI.classList.remove('show');finale.classList.remove('show');
 message.textContent=messages[0];message.classList.add('show');
 targetGarden();raf=requestAnimationFrame(frame);
}
$('replay').addEventListener('click',start);
window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(resize,120);},{passive:true});
resize();
const wait=()=>{if(ready(openImg)&&ready(closedImg)&&flowers.every(ready)&&butterflies.every(ready)){start();}else setTimeout(wait,100);};
wait();
})();