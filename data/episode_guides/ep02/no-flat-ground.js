// World units are canvas pixels. The course is fixed so the two jumps can be compared.
function draw(ctx, step, t, action) {
  const c=ctx,{sin,cos,PI,max,min}=Math, s=max(0,t%8);
  const edge=340, bank=640, floor=410, gap=bank-edge, launch=3.2, flight=1.5;
  const trigger=action==null?1.20:action;
  // The button arms one boost. The extra impulse is applied at the takeoff lip.
  const armed=step===3&&trigger>=0&&s>=trigger&&trigger<launch;
  const v=armed?240:170, jump=step===1?0:240, g=320;
  const u=s-launch, landed=s>=launch+flight&&armed, short=step!==1&&!armed;
  const ink='#16283c', cream='#fff6d9', orange='#ff592e', green='#1c815e';
  const clamp=x=>max(0,min(1,x));
  const road=x=>floor-144*max(0,1-x/300)**2;
  const slope=x=>.96*max(0,1-x/300);
  const wet=step===1?Math.sqrt(210*2/g):(flight+Math.sqrt(flight*flight+4*210/160))/2;
  let x,y,angle,speed,meters;
  if(u<0){
    const q=s/launch;
    x=68+272*q*q; y=road(x); angle=Math.atan(slope(x));
    speed=170*q; meters=x-68;
  }else{
    x=edge+v*u;y=floor-jump*u+g*u*u/2;speed=v;
    angle=step===1 ? .83*clamp(u/.65) : -.24*sin(PI*clamp(u/flight)*1.5)*sin(PI*clamp(u/flight));
    meters=272+u*v;
    if(landed){
      const q=clamp(u-flight);
      x=edge+v*flight+v*(q-q*q*.5);y=floor;
      speed=v*(1-q);angle=0;meters=272+x-edge
    }else if(short&&u>=flight){
      // The front tire catches the lip, the bike rebounds into the water.
      const q=u-flight;x=edge+v*flight-92*q;angle=-.58*clamp(q/.26);speed=0
    }
  }
  function path(d,fill,line,width=3){
    const p=new Path2D(d);
    if(fill){c.fillStyle=fill;c.fill(p)}
    if(line){c.strokeStyle=line;c.lineWidth=width;c.stroke(p)}
  }
  function line(coords,col,w=3){
    c.beginPath();for(let j=0;j<coords.length;j+=2)c.lineTo(coords[j],coords[j+1]);
    c.strokeStyle=col;c.lineWidth=w;c.stroke()
  }
  function box(x,y,w,h,r,col,edge,size=2){
    c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=col;c.fill();
    if(edge){c.lineWidth=size;c.strokeStyle=edge;c.stroke()}
  }
  function dot(x,y,r,fill,edge=null,w=3,ry=r){
    c.beginPath();c.ellipse(x,y,r,ry,0,0,2*PI);
    if(fill){c.fillStyle=fill;c.fill()}
    if(edge){c.lineWidth=w;c.strokeStyle=edge;c.stroke()}
  }
  function label(str,x,y,size,color=ink,align='left'){
    c.font='bold '+size+'px "Segoe UI", sans-serif';c.textAlign=align;
    c.textBaseline='middle';c.fillStyle=color;c.fillText(str,x,y)
  }
  function ramp(y1,y2,...colors){
    const g=c.createLinearGradient(0,y1,0,y2);colors.forEach((v,j)=>g.addColorStop(j/(colors.length-1),v));return g
  }
  function plant(x,y,k){
    c.save();c.translate(x,y);c.scale(k,k);
    path('M0 0 V-104 M0 -56 Q-25 -54 -25 -73 V-86 M0 -39 Q26 -36 26 -54 V-68',null,'#227767',15);
    path('M-2 -8 V-104 M-28 -73 V-86 M23 -55 V-68',null,'#5ca966',4);
    dot(3,-110,6,'#ff6943');dot(-4,-112,4,'#ffc341');c.restore()
  }
  function wheel(x){
    c.save();c.translate(x,-23);c.rotate(meters/23);
    dot(0,0,20.3,'#ffffff1a',ink,5.4);
    for(let i=0;i<8;i++){c.rotate(PI/4);line([0,0,17,0],'#355163',1.6)}
    dot(0,0,17.5,null,'#ffebbb',1.6);dot(0,-17,2.8,orange);c.restore()
  }
  function bike(){
    const knee=meters/40, pedal=11*sin(knee),rise=10*cos(knee);
    const squat=(armed&&u<0?6:0)+(landed?12*Math.exp(-6*(u-flight))*Math.sin(11*(u-flight)):0);
    c.save();c.translate(x,y);c.rotate(angle);
    if(armed&&u<flight){
      for(let j=0;j<3;j++){
        const x1=-48-9*sin(s*15+j*4), yy=-36-j*13;
        line([x1,yy,x1-31-12*sin(s*11+j*2),yy-1],j===1?'#fff5ae':'#f97020',5)
      }
    }
    for(let j of [-35,35])wheel(j);
    line([-12,-59+squat,0,-40,-3-pedal,-25-rise],ink,11);
    line([-3-pedal,-25-rise,6-pedal,-25-rise],cream,6);
    line([-35,-23,-11,-50,23,-50,-3,-25,-35,-23],'#143149',8);
    line([-35,-23,-11,-50,23,-50,-3,-25,-35,-23],'#fb5226',4);
    line([-3,-25,-13,-56],ink,6);line([-3,-25,-13,-56],'#ffca24',3);
    line([35,-23,22,-53,19,-63,30,-63],ink,6);
    line([35,-23,27,-42],'#ffca24',3.5);line([-23,-56,-6,-56],ink,7);
    for(const j of [-35,35])dot(j,-23,3.8,cream,ink,2);
    dot(-3,-25,7,ink);line([-3-pedal,-25-rise,-3+pedal,-25+rise],ink,4);
    line([-14,-61+squat,7+pedal*.35,-48+rise*.3,-4+pedal,-28+rise],'#183552',12);
    line([-5+pedal,-29+rise,5+pedal,-29+rise],cream,6);
    c.translate(0,squat);
    const f=3*sin(s*13);
    path('M5 -91 Q-24 '+(-92+f)+' -32 -85 T-66 '+(-89+f)+' L-55 -77 Q-40 -70 -24 -78 L4 -82Z','#eb4927');
    line([-14,-64,0,-83],ink,23);line([-14,-64,1,-83],orange,18);
    line([-17,-68,-7,-61],cream,4);
    line([3,-81,10,-69,27,-63-squat],ink,10);
    line([11,-70,25,-64-squat],'#f0aa74',6);
    dot(28,-63-squat,5,ink);
    dot(10,-96,13,'#f2ad76',ink,3);
    box(12,-101,15,7,3,ink);
    path('M-6 -94 Q-8 -111 7 -113 Q22 -115 26 -102 L4 -100 L3 -93Z','#ffe541',ink,3);
    line([4,-107,10,-108],ink,3);line([15,-108,18,-106],ink,3);
    c.restore()
  }
  c.save();c.lineJoin='round';c.lineCap='round';
  c.fillStyle=ramp(0,550,'#75cedd','#ffdfac','#fec176');c.fillRect(0,0,1000,720);
  dot(709,172,87,'#fff4ac77');dot(709,172,67,'#fff4c5');
  for(let j=0;j<4;j++){
    c.save();c.translate(67+286*j+10*sin(t*.26+j),151+40*sin(j*7));
    path('M0 0 Q9 -20 41 -16 Q70 -58 102 -17 Q132 -20 152 0Z','#fff9dfaf');c.restore()
  }
  for(let j=-1;j<5;j++){
    c.save();c.translate(154+j*280,241+34*sin(j*5));
    path('M-227 291 L-118 107 L-65 75 L-52 5 L45 0 L58 54 L97 83 L113 128 L229 291Z','#e99769');
    path('M-19 6 L45 0 L58 54 L97 83 L113 128 L229 291 H-14 L-37 150 L-10 141Z','#c67660');
    path('M-58 16 L44 10 M-65 44 L-22 40',null,'#ffb875',6);
    c.restore()
  }
  path('M0 353 L92 299 L156 338 L213 319 L365 351 L427 407 L525 416 L586 393 L654 328 L774 300 L960 381 L1000 372 V720 H0Z','#945c59');
  path('M0 337 L197 355 L290 389 L413 505 L497 562 L588 489 L764 350 L1000 308 V720 H0Z','#684756');
  path('M0 520 L367 486 L443 552 L526 570 L670 484 L1000 507 V720 H0Z','#473853');
  // Strata and the two broken trestles make the gap readable at a glance.
  path('M0 273 Q150 414 307 416 L267 432 L239 523 L191 546 L177 720 H0Z','#b65439');
  path('M0 395 L225 459 L211 493 L143 502 L118 720 H0Z','#8e4137');
  path('M765 417 H1000 V720 H816 L803 612 L770 576 L746 484Z','#ae5439');
  path('M743 442 L1000 469 V499 L752 474Z M0 356 L229 434 L218 459 L0 396Z','#e08649');
  for(let sign of [-1,1]){
    c.save();c.translate(sign===-1?edge:bank,410);c.scale(sign,1);
    path('M23 17 V99 M93 19 V167 M19 94 L126 14 M24 34 L99 123',null,'#44293a',16);
    path('M21 17 V99 M91 19 V167 M17 94 L124 14 M22 34 L97 123',null,'#99583d',8);
    box(0,0,146,24,4,'#68372c');box(0,0,146,9,2,'#fac369');
    for(let j=0;j<5;j++)dot(10+j*31,16,3,'#ffe080');
    c.restore()
  }
  path('M0 266 Q150 410 300 410 H340 V423 H300 Q150 423 0 279Z','#352e35');
  path('M0 266 Q150 410 300 410 H340',null,'#fff0a4',7);
  box(bank,410,360,17,4,'#1e674e');box(bank,410,360,8,3,'#56ee85');
  for(let i=0;i<6;i++)line([660+i*50,427,673+i*50,414],'#b7f98b',5);
  plant(23,277,.76);plant(986,414,.81);plant(889,416,.48);
  // Checkered flag and a clearly marked stopping area.
  line([939,408,939,287],ink,6);
  for(let i=0;i<4;i++)for(let j=0;j<3;j++)box(883+i*14,287+j*13,14,13,0,(i+j)%2?ink:cream);
  dot(939,285,6,'#e13124',ink);
  box(729,457,214,56,26,'#114f40');
  label('Safe landing',836,485,29,'#beffd4','center');
  if(u>0&&step>1){
    const end=min(flight,u);
    for(let q=0;q<end;q+=.09)dot(edge+v*q,floor-jump*q+.5*g*q*q,4.2,armed?'#edffad':cream)
  }
  const splash=!armed&&u>=wet;
  if(!splash)bike();
  if(landed){
    const k=clamp((u-flight)/.55);
    for(let j=0;j<6;j++)dot(700+k*(j-4)*23,409-sin(k*PI)*(12+j*4),6*(1-k),'#ffe9a2')
  }
  // Keep the ruler clear during a fall.
  if(!(u>.16&&step===1&&!splash)&&!(short&&u>flight&&!splash)){
    line([edge,511,edge,542,bank,542,bank,511],'#ffdcab',3);
    box(375,516,230,51,24,'#2d243c');label(gap+' px gap',490,540,28,cream,'center')
  }
  if(step>1&&s>=launch+flight){
    const mark=edge+flight*v;
    line([mark,427,mark,444,bank,444,bank,427],armed?'#adffb1':'#ffcf93',4);
    dot(mark,410,6,armed?'#5fee9b':'#ffba69',ink,2)
  }
  c.fillStyle=ramp(601,720,'#228093','#0c475f');c.beginPath();c.moveTo(0,720);
  for(let i=0;i<=1000;i+=5)c.lineTo(i,620+4*sin(.052*i+t*3)+3*sin(.072*i-t*2));
  c.lineTo(1000,720);c.fill();
  for(let i=0;i<20;i++){
    const xx=(127*i+t*23)%1030-20,yy=632+(i*23)%89;
    line([xx,yy,xx+16+i%5*7,yy],'#6dc9c6',3)
  }
  if(splash){
    const dt=u-wet, sx=step===1?edge+v*wet:595-92*(wet-flight);
    c.save();c.globalAlpha=clamp(1-dt*.85);dot(sx,620,24+112*dt,null,cream,5,5+14*dt);
    for(let j=0;j<14;j++){
      const p=dt*(.9+.19*(j%4)), drop=619-((j%4)*32+177)*p+434*p*p;
      if(drop<624)dot(sx+(j-6)*27*p,drop,4+j%4,'#c3ffef')
    }
    c.restore()
  }
  label(['','Ride off the edge','Jump at the edge','Boost before takeoff'][step],32,53,39,ink);
  const top=step===1?'No jump':landed?Math.round(speed)+' px/s':armed?'240 px/s':'170 px/s';
  box(762,23,208,61,30,ink);label(top,866,54,32,armed?'#bafa72':cream,'center');
  let caption=step===1?'No lift at takeoff':step===2?'Air time  1.5 s':'Tap before the edge';
  if(step===3&&armed)caption=u<0?'Boost ready':'Air time  1.5 s';
  if(step===3&&!armed&&u>=0)caption='Too late to boost';
  if(u>=flight&&step>1)caption=armed?(u>=2.5?'360 px  ·  Stopped safely':'360 px  ·  Braking'):'255 px  ·  45 px short';
  if(step===1&&splash)caption='Straight into the river';
  if(step===3&&!armed&&splash)caption='Try again before takeoff';
  const width=max(336,caption.length*17+64);
  box(500-width/2,636,width,64,32,ink);
  label(caption,500,668,31,armed?'#c8ff85':cream,'center');
  c.restore()
}
