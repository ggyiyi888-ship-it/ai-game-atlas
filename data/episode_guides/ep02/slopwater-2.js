// A single pulse. A hit depends only on the wave's age, so seeking also works.
function draw(ctx,step,t,action) {
  const c=ctx, TAU=Math.PI*2, s=Math.max(0,t%8), start=action==null ? .55 : action;
  const age=start<0?-1:s-start, radius=150*age, live=age>=0&&radius<840;
  const X=210,Y=315, ice='#bcfff8', ink='#052637', mint='#64ffda';
  const events=[{x:450,y:495,label:'Shell'},{x:810,y:490,label:'Chest'}];
  for(const e of events) e.since=age-Math.hypot(e.x-X,e.y-Y)/150+1e-9;
  const hits=events.filter(e=>e.since>=0);
  const clamp=x=>Math.max(0,Math.min(1,x));
  const sin=Math.sin, cos=Math.cos;
  function path(cmd,fill,stroke,w=2) {
    const p=new Path2D(cmd);
    if(fill){c.fillStyle=fill;c.fill(p)}
    if(stroke){c.lineWidth=w;c.strokeStyle=stroke;c.stroke(p)}
  }
  function dot(x,y,r,color,ry=r,edge=null,w=2) {
    c.beginPath();c.ellipse(x,y,r,ry,0,0,TAU);
    if(color){c.fillStyle=color;c.fill()}
    if(edge){c.strokeStyle=edge;c.lineWidth=w;c.stroke()}
  }
  function box(x,y,w,h,r,fill) {
    c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill()
  }
  function text(str,x,y,size,fill=ice,align='left'){
    c.textAlign=align;c.textBaseline='middle';c.font='bold '+size+'px "Segoe UI",sans-serif';
    c.fillStyle=fill;c.fillText(str,x,y)
  }
  function ramp(y,h,...colors){
    const g=c.createLinearGradient(0,y,0,y+h);
    colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));return g
  }
  function glow(x,y,r,color){
    const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'#35ecd200');
    dot(x,y,r,g)
  }
  function stem(x,y,h,col,flip) {
    c.save();c.translate(x,y);c.scale(flip*h/110,h/110);c.rotate(.07*sin(t*1.3+x));
    path('M0 4 Q-14 -26 -5 -45 T-9 -110 Q12 -92 4 -60 T10 4Z',col);
    path('M-1 -20 Q-35 -31 -29 -59 Q-8 -52 -1 -20 M-1 -42 Q5 -73 27 -83 Q29 -59 -1 -42',col);
    c.restore()
  }
  function coral(x,y,k,shade){
    c.save();c.translate(x,y);c.scale(k,k);
    path('M0 0 Q-10 -45 3 -93 M-4 -42 Q-30 -43 -35 -66 L-35 -85 M-3 -25 Q36 -32 29 -68 M-35 -65 L-50 -74 M30 -49 Q48 -52 46 -68 M1 -78 L17 -89',null,shade,10);
    c.restore()
  }
  function star(x,y,r){
    c.save();c.translate(x,y);c.scale(r,r);
    path('M0 -1 Q.08 -.08 .74 0 Q.08 .08 0 1 Q-.08 .08 -.74 0 Q-.08 -.08 0 -1','#fffdeb');c.restore()
  }
  c.save();c.lineCap='round';c.lineJoin='round';
  c.fillStyle=ramp(0,720,'#127890','#074061','#082441','#07192f');c.fillRect(0,0,1000,720);
  for(let i=0;i<8;i++){
    c.save();c.translate(110+i*165+16*sin(.4*t+i),0);
    path('M0 0 H'+(38+i%3*16)+' L-120 505 H-305Z',ramp(0,450,'#a4f8fa21','#a4f8fa00'));c.restore()
  }
  for(let i=0;i<112;i++){
    let x=(201*i+120*sin(217*i)+1200)%1000, y=(193*i+940-9*t%720)%720;
    dot(x,y,1+i%3*.6,'#abffff44')
  }
  for(let i=0;i<7;i++){
    c.save();c.translate(710+i*31-17*t%175,156+i%3*23+9*sin(2*t+i));
    c.scale(.68+i%3*.16,.68+i%3*.16);
    path('M-15 0 Q-2 -12 11 -3 L22 -10 L21 9 L11 3 Q-3 13 -15 0','#064369');c.restore()
  }
  path('M0 336 Q38 320 78 411 T196 464 Q250 378 371 448 Q421 481 542 393 Q626 318 714 392 Q807 443 903 318 T1000 235 V720 H0Z','#0a3950');
  for(let i=0;i<25;i++)stem(28+i*44,533+18*sin(i*7),70+52*sin(i*45),'#0b4858',i%2?-1:1);
  path('M0 423 Q136 461 194 547 Q334 588 400 565 Q461 528 540 542 Q650 573 704 550 Q824 505 896 540 L1000 439 V720 H0Z','#09283d');
  path('M0 471 Q118 447 173 536 Q262 608 376 543 Q431 514 502 531 Q631 576 737 537 Q816 506 891 529 L1000 477 V720 H0Z',ramp(510,205,'#116577','#073045','#061827'));
  for(let i=0;i<62;i++){
    const x=(517*i)%1000,y=551+((i*29)%134)+10*sin(i*25);
    dot(x,y,4+(i%5)*2.4,i%3?'#2b879280':'#082c46',1.8+i%3)
  }
  for(let j=0;j<3;j++){
    stem(18+38*j,543+18*j,134-j*20,['#138c8a','#16b49f','#19c8aa'][j],j%2?1:-1);
    stem(935+30*j,535,94+j*20,j%2?'#19b79f':'#106f75',j%2?-1:1)
  }
  coral(150,560,.86,'#ff775f');coral(921,559,.64,'#ef7469');
  for(let i=0;i<7;i++){
    const a=(t*.23+i*.137)%1, x=93+12*sin(10*a+i);
    dot(x,316-180*a,3+i%3*2,null,3+i%3*2,'#85f9f687',1.7)
  }
  // Until the edge arrives, the seafloor hides both targets.
  if(step>=2)events.forEach((e,i)=>{
    if(e.since<0)return;
    const flash=clamp(1-e.since/.65)**2, marked=step>=3;
    c.save();c.translate(e.x,e.y);
    dot(0,41,i?84:67,'#061a2b88',10);
    if(flash>0){c.save();c.globalAlpha=flash;glow(0,0,135,'#f2ffc5');c.restore()}
    c.globalAlpha=marked?1:.68+.32*clamp(1-e.since/.88);
    c.scale(1+.15*flash,1+.15*flash);
    if(i===0){
      path('M-46 -2 Q-57 -27 -35 -30 Q-27 -46 -12 -40 Q0 -53 15 -39 Q31 -43 38 -26 Q55 -21 45 0 L15 31 Q0 44 -16 30Z',ramp(-43,80,'#ffd5b8','#ff8b8a','#be466b'),ink,4);
      path('M-36 -27 L-6 27 M-13 -37 L-2 26 M13 -37 L3 26 M36 -24 L9 28',null,'#ab4556',3);
      dot(0,21,13,'#ffeede',13,'#f69f93',2);dot(-3,16,4,'#fff')
    }else{
      path('M-63 -8 V-20 Q-60 -43 -43 -43 H42 Q61 -43 63 -20 V-8Z',ramp(-43,33,'#ffb445','#ac4d20'),ink,5);
      box(-62,-8,124,47,6,'#512c2b');box(-57,-5,114,38,3,'#9a4d2c');
      path('M-55 13 H55',null,'#662d24',4);
      for(const x of [-46,34])box(x,-41,12,77,3,'#f9af38');
      box(-65,-12,130,10,3,'#ffdb77');box(-15,-11,30,32,6,'#ffc84a');
      dot(0,1,5,'#663122');box(-2,2,4,10,1,'#663122')
    }
    c.restore()
  });
  if(live&&radius>0){
    c.save();c.globalAlpha=clamp((840-radius)/60);
    const ring=c.createRadialGradient(X,Y,Math.max(radius-97,0),X,Y,radius);
    ring.addColorStop(0,'#00ecc200');ring.addColorStop(1,'#35fadc52');
    dot(X,Y,radius,ring);
    c.shadowColor='#12ffd9';c.shadowBlur=16;
    dot(X,Y,radius,null,radius,'#76ffde',5);c.restore()
  }
  // The source is the center of the main porthole.
  c.save();c.translate(X,Y);glow(0,0,152,'#1ef3dc5a');
  path('M-8 -45 V-83 Q-8 -97 6 -97 H31',null,ink,19);
  path('M-8 -45 V-83 Q-8 -97 6 -97 H31',null,'#ffc24c',11);
  box(27,-109,14,25,5,'#26394b');box(35,-107,8,20,4,ice);
  box(-47,-77,69,42,16,'#e39221');box(-41,-71,58,12,5,'#ffd456');
  path('M-76 -14 L-121 -36 V36 L-76 14Z','#ee8945',ink,4);
  box(-135,-5,25,10,4,'#18324d');dot(-135,0,7,'#ffcf61',7+23*Math.abs(cos(t*6)));
  path('M-95 -6 Q-93 -53 -31 -56 H22 Q87 -54 90 -2 Q89 48 24 54 H-33 Q-97 51 -95 -6Z',ramp(-54,108,'#ffdf71','#ffbc2f','#df711f'),ink,5);
  path('M-84 20 Q-18 53 78 18 Q57 53 -10 51 Q-62 51 -84 20','#d36524');
  path('M-66 -31 Q-47 -45 -19 -44',null,'#fff3aa',7);
  for(let i=0;i<3;i++)box(-76+i*10,-7,5,21,2.5,'#8a512a');
  dot(0,0,39,'#294353',39,ink,4);dot(0,0,29,ramp(-29,58,'#9ef6ee','#1587a5','#064566'),29,'#e4edc8',3);
  path('M-18 -10 Q-14 -18 -4 -19',null,'#ffffff',5);
  dot(0,0,6,mint);dot(68,-7,8,'#fff8bb');
  if(live&&radius>0&&radius<92)dot(0,0,radius,null,radius,'#79ffdf99',3);
  c.restore();
  if(step>=2)events.forEach((e,i)=>{
    if(e.since<0)return;
    const v=clamp(e.since/.64);
    if(v<1){
      c.save();c.globalAlpha=1-v;
      for(let j=0;j<7;j++){let a=TAU*j/7;star(e.x+cos(a)*(53+43*v),e.y+sin(a)*(40+36*v),10+5*sin(a))}
      c.restore()
    }
    if(step>=3||v<1){
      const y=e.y-86;
      dot(e.x,y,25,mint,25,ink,4);text(String(i+1),e.x,y,29,ink,'center')
    }
  });
  text(step===1?'Sonar pulse':step===2?'Echoes':'Scan results',38,54,39,'#f6ffff');
  const status=age<0?'Tap to ping':live?'Radius  '+Math.floor(radius)+' px':'Scan complete';
  box(728,27,242,56,28,'#032a40cf');text(status,849,55,28,mint,'center');
  if(step===3){
    box(40,604,920,88,30,'#031c30ea');
    text('Found  '+hits.length+' / 2',72,648,34,mint);
    for(let i=0;i<2;i++){
      let x=347+i*298;dot(x,648,23,i<hits.length?mint:'#1c4656');
      text(i+1+'',x,648,28,i<hits.length?ink:'#8bb2ba','center');
      text(i<hits.length?events[i].label:'—',x+39,648,33,i<hits.length?'#fff8da':'#789eac')
    }
  }else{
    text(step===1?'One pulse expands at 150 px/s':'Watch the edge of the ring',500,649,32,ice,'center')
  }
  c.restore()
}
