// Harvest timing study. Logical canvas: 1000 by 720. No external assets.
function draw(ctx, step, t, action) {
  let c=ctx;
  const tau=2*Math.PI, {sin,cos,PI}=Math;
  const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(n,b));
  const u=((t%8)+8)%8, press=action == null?3.94:action;
  const contact=u>=4-1e-8, armed=step>=2, bonus=step>=3;
  const pressed=armed&&press>=0&&u>=press-1e-8;
  const hit=pressed&&press>=3.8&&press<=4.2;
  const won=bonus&&hit&&u>4.2000001;
  const score=contact?(won?4:1):0;
  const ink='#183838', paper='#fff4cd', bright='#fffbea', blue='#166e70';
  let seed=3711;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  function oval(x,y,rx,ry,color,a=0){c.beginPath();c.ellipse(x,y,rx,ry,a,0,tau);c.fillStyle=color;c.fill();}
  function box(x,y,w,h,color,r=0){c.fillStyle=color;if(r){c.beginPath();c.roundRect(x,y,w,h,r);c.fill();}else c.fillRect(x,y,w,h);}
  function shape(d,color,line,width=1){let p=new Path2D(d);if(color){c.fillStyle=color;c.fill(p);}if(line){c.lineWidth=width;c.strokeStyle=line;c.stroke(p);}}
  function stroke(d,color,width=1){shape(d,null,color,width);}
  function line(x,y,X,Y,color,width=1){c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.lineWidth=width;c.strokeStyle=color;c.stroke();}
  function grad(y0,y1,...colors){let g=c.createLinearGradient(0,y0,0,y1);colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;}
  function label(txt,x,y,size,color=ink,align='center'){
    c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;
    c.font='bold '+size+'px "Segoe UI", Arial, sans-serif';c.fillText(txt,x,y);
  }
  function at(x,y,r,s,f){c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);f();c.restore();}
  function shine(x,y,s,color=bright){
    if(s>0)at(x,y,0,s,()=>shape('M0 -1.45 Q.1 -.14 1 0 Q.1 .14 0 1.45 Q-.1 .14 -1 0 Q-.1 -.14 0 -1.45',color));
  }
  function grain(x,y,s,a=0,rich=true){
    at(x,y,a,s,()=>{
      line(0,9,0,-30,rich?'#cc7726':'#9b491f',3);
      for(let i=0;i<4;i++) for(const side of [1,-1]){
        const q=-i*7;
        line(side*6,q-5,side*(9-i),q-14,rich?'#ffe890':'#f5ab37',1.6);
        oval(side*4,q-4,3.45,6.4,side<0?(rich?'#ffda59':'#e79924'):(rich?'#fff1a1':'#ffd352'),-side*.65);
      }
      oval(0,-32,3.3,7,rich?'#fff6bb':'#ffda60');
    });
  }
  function stalk(x,y,h,s,a,lit){
    c.save();c.translate(x,y);c.rotate(a);
    c.lineWidth=2*s;c.strokeStyle=lit?'#ffe779':'#bd6927';
    c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(-7*s,-h*.53,0,-h);c.stroke();
    oval(-10*s,-h*.48,3*s,22*s,lit?'#ffdf5f':'#d58725',-.45);
    if(s>.78)oval(7*s,-h*.65,2.6*s,20*s,lit?'#ed9d2d':'#974d27',.5);
    grain(0,-h,s,.12,lit);c.restore();
  }
  function makeLayer(w,h,fn){
    const previous=c, canvas=document.createElement('canvas');
    canvas.width=w;canvas.height=h;c=canvas.getContext('2d');c.lineCap='round';c.lineJoin='round';
    fn();c=previous;return canvas;
  }
  function landscape(){
    box(0,0,1000,365,grad(0,332,'#49a9b1','#add9c2','#ffdf96','#ffeac0'));
    let sun=c.createRadialGradient(745,146,30,745,146,218);
    sun.addColorStop(0,'#fff9bcaa');sun.addColorStop(1,'#fff3cb00');box(480,0,500,363,sun);
    oval(745,144,92,92,'#fff6c23b');oval(745,144,75,75,'#fffae2');
    for(let j=0;j<7;j++){
      const x=[15,250,411,620,965,115,860][j],y=[78,91,36,174,136,194,93][j];
      at(x,y,0,[.9,.84,.36,.76,.96,.55,.32][j],()=>{
        shape('M-155 0 Q-136 -9 -77 -12 Q-66 -30 -37 -26 C-13 -77 35 -61 54 -34 Q91 -40 109 -12 Q137 -9 156 -1 Q65 5 -155 0','#fff7d4bd');
        oval(-13,12,86,2.4,'#fff3c58c');
      });
    }
    for(let k=0;k<3;k++)at(443+k*39,105+(k===1?-16:7),-.13,k===1?1:.71,()=>{
      stroke('M-14 -4 Q-6 -5 0 3 Q5 -5 14 -5','#416662',3);
    });
    shape('M0 231 Q134 155 224 198 T410 211 T642 228 Q809 142 1000 159 V349H0Z','#89b695');
    shape('M0 280 Q136 215 236 237 T403 257 Q574 176 742 240 T1000 204 V332H0Z','#619990');
    shape('M0 288 Q78 199 292 265 Q539 322 709 251 Q895 179 1000 238 V354H0Z','#386f69');
    shape('M0 264 C202 276 353 233 566 292 Q792 352 1000 259 V347H0Z','#a4b659');
    for(let j=0;j<33;j++){
      let x=rand()*1000, y=260+27*sin(x*.011);
      if(x>380&&x<645)continue;
      let r=8+rand()*19;
      oval(x,y,r*.42,r*1.46,'#315c52');oval(x-2,y-3,r*.26,r*1.37,'#4e7e52');
    }
    // Mill and distant farm, terracotta roofs in afternoon light.
    shape('M108 277 L125 161 H169 L193 274Z','#ffedbb');
    shape('M162 164 L170 164 L193 274 L161 274Z','#dda663');
    shape('M112 165 Q126 131 146 123 Q171 135 184 165 Z','#a44322');
    box(114,162,68,7,'#66372c');box(133,236,20,35,'#714033',8);
    box(138,194,10,15,ink,3);box(113,218,64,6,'#875333');
    for(let i=0;i<6;i++){let a=102+i*13;line(a,207,a,217,'#754c2f',2);}
    line(102,207,177,207,'#754c2f',2);line(100,219,184,219,'#754c2f',3);
    for(let i=0;i<3;i++){
      at(793+i*55,267+i*4,0,1-i*.14,()=>{
        box(-24,-33,67,38,'#ffdea0');box(-24,-33,24,38,'#fdf2cb');
        shape('M-29 -31 L-12 -56 L27 -56 L47 -31Z','#ae4a26');
        shape('M-27 -30 L-13 -54 L3 -30Z','#fff3bf');
        box(13,-64,8,15,'#944329');box(-16,-27,7,9,ink);box(-17,-11,10,16,'#6a3e31');
        box(15,-23,8,10,'#7f402a');box(29,-23,7,10,'#7f402a');
      });
    }
    for(let k=0;k<9;k++){
      const x=[34,65,213,255,715,737,963,980,1009][k], h=33+rand()*49;
      oval(x,275-h*.5,h*.18,h*.71,'#1d5450');
      oval(x+2,270-h*.57,h*.09,h*.56,'#457659');
    }
    shape('M0 259 Q170 238 360 296 C572 329 796 215 1000 282 V580H0Z',grad(267,528,'#ffdb66','#ed9e32','#c46427','#743821'));
    for(let i=0;i<7;i++){
      c.beginPath();c.moveTo(516,289);c.quadraticCurveTo(516+(i-3)*68,312,(i-3)*289+500,477);
      c.strokeStyle='#f7bf4c';c.lineWidth=3+rand()*6;c.stroke();
    }
    for(let i=0;i<3200;i++){
      const x=rand()*1000,y=279+rand()*175;
      if(y<294-14*cos(x*.007))continue;
      oval(x,y,1+rand()*1.8,2+(y-276)*.05,rand()<.5?'#ffe5768f':'#ba642b80',.4);
    }
    for(let i=0;i<220;i++)stalk(rand()*1000,469+rand()*31,35+rand()*70,.42+.36*rand(),rand()*.61-.25,rand()>.44);
    shape('M0 468 Q176 432 404 459 T775 449 Q890 436 1000 462 V580H0Z',grad(445,562,'#ffd76e','#efac45','#c3742b'));
    for(let i=0;i<400;i++){
      let x=rand()*1000,y=474+rand()*93;
      oval(x,y,2+rand()*9,.7+rand()*1.2,rand()<.4?'#ffe98b':'#bc6728aa',-.1);
    }
    for(let i=0;i<25000;i++)box(rand()*1000,rand()*572,1+rand(),1,rand()<.5?'#593c2411':'#fffde632');
  }
  function hedges(){
    for(let j=0;j<2;j++){
      const col=j===0?'#aa571d':'#794120';
      for(let i=0;i<135;i++){
        let x=rand()*1000, y=577+(j?15:0), h=28+rand()*58;
        if(x<123||x>844)h+=105*rand()+(x<78||x>912?44:5);
        oval(x,y-h*.44,5+rand()*5,h*.55,col,(rand()-.5)*.6);
      }
    }
    for(let j=0;j<70;j++){
      let x=rand()*1000, h=20+rand()*28;
      if(x<110||x>822)h+=rand()*138;
      stalk(x,589,h,.7+rand()*.52,(rand()-.45)*.7,j%3===0);
    }
    for(let j=0;j<21;j++){
      let x=j<10?rand()*162:830+rand()*170,y=498+rand()*71;
      line(x,y,x-3,601,'#517159',3);oval(x+2,y-4,12,7,'#ce3324',.2);oval(x-7,y-6,9,8,'#fa5935',-.2);oval(x,y,4,3,'#40262c');
    }
  }
  if(!draw.harvestArt)draw.harvestArt=[makeLayer(1000,580,landscape),makeLayer(1000,586,hedges)];
  ctx.save();c.lineCap='round';c.lineJoin='round';
  c.drawImage(draw.harvestArt[0],0,0);
  for(let i=0;i<4;i++)at(147,164,u*tau/16+i*PI/2+.34,1,()=>{
    line(0,0,0,-86,'#683f32',4);
    shape('M0 -84 H-15 L-12 -25 L0 -26Z','#fff7d7','#77422d',1.5);
    for(let k=0;k<4;k++)line(-14,-79+k*13,0,-79+k*13,'#c67f46',1);
  });
  oval(147,164,7,7,'#5d3927');oval(146,162,3,3,'#fff2a8');
  for(let k=0;k<18;k++)stalk(10+59*k,478,76+15*sin(k*7),.84,.11+.18*sin(k+u*PI/2),k%3===0);
  const phase=clamp((u-2)/2), lift=4*phase*(1-phase), thump=u-4;
  const mx=233+454*(phase*phase*(3-2*phase)),my=483-265*lift;
  const squash=.16*Math.exp(-(((u-1.84)*9)**2))+.23*Math.exp(-(((u-4.10)*11)**2))-.055*lift;
  const good=armed&&Math.abs(u-4)<=.200001;
  if(!contact){
    c.save();c.globalAlpha=.68;
    for(let j=0;j<=26;j++){
      let a=j/26;
      if(a>phase)oval(233+454*a*a*(3-2*a),468-1060*a*(1-a),3,3,bright);
    }c.restore();
  }
  oval(mx,486,69-34*lift,11-5*lift,'#88391c59');
  oval(mx,485,51-26*lift,7-4*lift,'#57282147');
  if(good||thump>=0&&thump<.48){
    c.save();c.globalAlpha=clamp(1-Math.max(0,thump-.13)*3);
    c.beginPath();c.ellipse(687,483,91+Math.max(0,thump)*89,20,0,0,tau);c.lineWidth=7;
    c.strokeStyle=good?'#67ffad':paper;c.stroke();c.restore();
  }
  if(!contact)at(690,417+sin(u*PI)*6,.34,1,()=>{
    oval(0,-15,40,40,'#fff1b55f');oval(0,-15,31,31,'#854021');grain(0,6,1.13);
    shine(-29,-46,8);shine(32,-8,5);
  });
  // Mouse: the feet plant on the path. The head, scarf and tail follow the jump.
  const lean=lift*(phase-.5)*.87;
  c.save();c.translate(mx,my);c.scale(1+squash*.62,1-squash+.015*sin(u*PI*2));
  c.rotate(lean);
  const dark='#522a27',coat='#b65a2d';
  const tail='M-29 -30 C-90 '+(-13-45*lift)+' -118 '+(-92+sin(u*PI)*9+41*lift)+' -148 '+(-59+8*sin(u*PI))+' C-170 -41 -144 -21 -128 -35';
  stroke(tail,dark,9);stroke(tail,'#ed9569',5);
  at(-19,-19,1.6*lift,1,()=>{shape('M-12 -10 Q-31 0 -22 4 L10 4 Q20 2 11 -5 L-6 -9Z','#ed9862',dark,4);});
  at(14,-17,-.43*lift,1,()=>{shape('M-13 -10 L-13 6 Q-10 17 22 14 Q28 5 8 1 L5 -9Z','#ffac70',dark,4);});
  shape('M-45 -25 C-56 -70 -16 -97 11 -80 Q51 -69 37 -27 Q14 1 -23 -11 Q-40 -12 -45 -25Z',coat,dark,4);
  oval(15,-40,23,27,'#f7bf7a');oval(-25,-29,23,18,'#cd713b',-.3);
  stroke('M-43 -39 Q-26 -59 -12 -41','#ec9d57',4);
  shape('M-5 -84 Q-41 -95 -86 -74 L-69 -63 L-83 -52 Q-44 -50 -5 -75Z','#146965','#163f41',3);
  stroke('M-63 -69 Q-40 -76 -15 -76','#68ccc0',4);
  at(-4,-83,-.3+lift*.26,1,()=>{
    oval(36,-25,23,25,dark);oval(36,-25,19,20,'#c17040');oval(38,-25,12,15,'#f9aa81');
  });
  shape('M-28 -103 Q-4 -136 31 -122 Q51 -117 61 -96 L82 -87 Q74 -58 38 -59 Q-9 -52 -27 -76Z','#cd713a',dark,4);
  shape('M-16 -73 C18 -70 30 -82 47 -88 L77 -87 Q72 -64 43 -62 Q1 -55 -16 -73Z','#ffdb97');
  oval(-17,-115,33,34,dark);oval(-17,-115,29,30,'#d88148');oval(-16,-113,22,23,'#873931');
  oval(-15,-110,20,19,'#ef9472');oval(-9,-102,13,11,'#f8b988');
  stroke('M-40 -123 Q-29 -150 -5 -139','#ffe09c',3.8);
  oval(15,-78,11,5,'#ff986a',-.08);
  if((u>1.1&&u<1.24)||(u>4&&u<4.19)||u>6.94&&u<7.08)stroke('M27 -94 Q36 -101 44 -94',dark,4.3);
  else {oval(36,-96,10,13,'#311d22',-.12);oval(39,-101,4.3,4.6,'white');oval(32,-90,1.9,1.9,'#c2906d');}
  oval(79,-88,7,6,'#402126',.17);
  stroke('M51 -74 Q58 -68 64 -77',dark,2.5);
  for(let k=0;k<3;k++)line(58,-81+k*3,96,-93+k*14,'#683528',1.5);
  shape('M-25 -80 Q-3 -65 33 -65 L34 -55 Q1 -47 -26 -64Z','#1e9a8b','#153f40',3);
  stroke('M-20 -70 Q-8 -62 19 -61','#86d6af',3);
  at(13,-45,-.94*lift,1,()=>{
    shape('M-8 2 Q2 16 22 15 Q39 14 35 2 Q32 -7 22 -4 L6 -14','#ef9656',dark,3);
    stroke('M17 -2 Q12 5 16 11','#9e4e32',2.5);
  });
  c.restore();
  if(thump>=0&&thump<1){
    for(let i=0;i<16;i++){
      let dir=i%2===0?1:-1, v=thump, dx=(i*31%109)+82;
      let h=64+Math.abs(49*sin(i));
      shine(687+dir*(54+v*dx),482-h*4*v*(1-v),8*(1-v),i%3?'#fff7b1':'#f8fff0');
    }
  }
  if(contact)for(let k=0;k<score;k++){
    let v=clamp((thump-(k>0?.22+.10*k:0))/.94);
    if(v>0&&v<1){
      const x=700+222*v+(k-1.35)*46*sin(PI*v),y=403-349*v-119*sin(v*PI);
      at(x,y,-.32+.64*v,1.2,()=>{oval(0,-15,24,24,'#935020');grain(0,1,.93);shine(24,-27,5);});
    }
  }
  c.drawImage(draw.harvestArt[1],0,0);
  for(let i=0;i<18;i++){
    const x=36+(i*129+534)%918+11*cos(tau*u/8+i),y=222+((i*179)%325)+11*sin(i*2+u*PI/2);
    shine(x,y,1.6+2*cos(i+u*PI/2),'#fff8b4');
  }
  box(829,28,140,71,'#10353652',36);box(829,24,140,69,ink,36);
  grain(861,73,1.07,.32);label('× '+score,919,57,37,bright);
  if(won&&u<6.8){
    const s=1-.12*cos(clamp((u-4.21)/.3)*1.5*PI);
    at(696,248+.9*sin(u*4),-.06,s,()=>{box(-60,-32,120,66,'#155746',36);label('+3',0,-3,45,'#ddff8e');});
  }
  // A linear eight-second ruler. Its centre is always the touchdown.
  box(0,568,1000,152,ink);box(0,574,1000,146,'#fff2ce');
  const status=!armed?(contact?'Landed!  +1 ear of wheat':u>=2?'Watch where the mouse lands':'One jump, one ear of wheat'):
    pressed&&bonus&&u<=4.2000001?'Tap saved  ·  Score at 4.2 s':
    pressed?(hit?(bonus?'Perfect!  1 + 3 ears of wheat':'On time!  Try the bonus next'):(press<3.8?'Too early  ·  Wait for the green':'Too late  ·  Aim for the green')):
    good?'Click now!':u>4.2?(bonus?'No bonus this time  ·  +1 ear':'Try again on the next jump'):(bonus?'Click in green for 3 extra ears':'Click as the marker enters green');
  if(good){box(0,574,1000,146,'#d5faba');}
  label(status,500,605,33,good?'#005442':pressed&&!hit?'#933e24':ink);
  const hx=x=>78+105.5*x;
  box(78,645,844,16,'#d4b983',8);
  box(78,645,Math.max(.1,844*u/8),16,ink,8);
  if(armed){
    box(hx(3.8)-3,634,hx(4.2)-hx(3.8)+6,38,'#125743',6);
    box(hx(3.8),637,hx(4.2)-hx(3.8),32,'#7fdf62',4);
    line(500,634,500,672,ink,3);
    label('4 s',500,693,26,ink);
    label('3.8 s',463,690,26,'#18553c','right');label('4.2 s',537,690,26,'#18553c','left');
    line(474,674,465,684,'#216640',2);line(526,674,535,684,'#216640',2);
  }else {line(500,636,500,671,ink,4);label('Land at 4 s',500,693,26);}
  label('0 s',78,690,26);label('8 s',922,690,26);
  for(let i=1;i<8;i++)if(i!==4)oval(hx(i),653,3,3,paper);
  if(pressed){const px=hx(press);oval(px,653,13,13,bright);oval(px,653,10,10,hit?'#0e613a':'#b84024');}
  const x=hx(u);oval(x,653,15,15,ink);oval(x,653,10,10,good?'#d0ff85':bright);
  ctx.restore();
}
