// A painted grove. The layers are deterministic so both camera passes can be compared.
function draw(ctx,step,t,action) {
  let c=ctx,seed=1905;
  const R=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const {PI,sin,cos}=Math, tau=2*PI;
  const pick=a=>a[Math.floor(R()*a.length)];
  const gold='#ffda66', cream='#fffae3', ink='#112e3c';
  function oval(x,y,w,h,col,rot=0){c.beginPath();c.ellipse(x,y,w,h,rot,0,tau);c.fillStyle=col;c.fill();}
  function rect(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h);}
  function line(x,y,a,b,col,width){c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.lineWidth=width;c.strokeStyle=col;c.stroke();}
  function path(str,col){c.fillStyle=col;c.fill(new Path2D(str));}
  function gradient(x,y,a,b,p){let g=c.createLinearGradient(x,y,a,b);p.forEach((v,i)=>g.addColorStop(i/(p.length-1),v));return g;}
  function layer(w,h,seed0,f){
    const old=c,s=document.createElement('canvas');s.width=w;s.height=h;
    seed=seed0;c=s.getContext('2d');c.lineCap='round';c.lineJoin='round';f();c=old;return s;
  }
  // Flat, broken, tapered paint marks with an impasto edge and two split bristles.
  const bristle=new Path2D('M-.52 -.14 L-.43 -.14 L-.46 -.41 Q-.12 -.54 .28 -.38 L.54 -.21 L.39 -.15 L.51 .05 L.36 .07 L.45 .29 Q.02 .42 -.27 .42 L-.47 .29 L-.37 .16 L-.54 .1Z');
  const fleck=new Path2D('M-.34 -.39 L-.25 -.54 L.46 -.29 L.31 -.19Z M-.1 .03 L.42 .11 L.16 .19Z');
  function dab(x,y,len,h,a,col,detail=0){
    c.save();c.translate(x,y);c.rotate(a);c.scale(len,h);c.fillStyle=col;c.fill(bristle);
    if(detail){c.fillStyle=detail===1?'#fff5cf38':'#fff5cf5b';c.fill(fleck);
      if(detail===2){rect(-.45,.38,.79,.045,'#30163751');rect(-.58,-.37,.53,.052,'#fff0b557');}
    }c.restore();
  }
  const leafDark=['#163e43','#153941','#193347','#22484a','#254e49','#265954'];
  const leafMid=['#38654a','#5a7941','#566b36','#307259','#4e8150','#397453'];
  const leafLight=['#aeca52','#f8c334','#e89430','#eab537','#bea42e','#fae05f'];
  const grass=['#84aa60','#65a074','#49816b','#95b867','#b3c75c','#93b553'];
  function bough(x,y,r,n,colors){
    for(let i=0;i<n;i++){
      let th=R()*tau, d=Math.sqrt(R())*r;
      dab(x+d*cos(th),y+.57*d*sin(th),r*(.085+R()*.17),r*(.052+R()*.074),.38+sin(th)*.67+R()*.55,pick(colors),i%3?1:0);
    }
  }
  function woods(){
    rect(0,0,1200,720,gradient(0,0,0,435,['#59abb4','#b2d7b7','#ffdf9b','#fbd671']));
    let g=c.createRadialGradient(885,150,1,885,150,310);
    g.addColorStop(0,'#fffad9');g.addColorStop(.55,'#fff6b990');g.addColorStop(1,'#ffe59800');
    rect(410,-160,790,740,g);
    for(let i=0;i<1300;i++)dab(R()*1200,R()*310,17+R()*26,4+R()*11,R()*.7-.42,pick(['#fffbdd32','#95c3ad21','#f7d68c2d']),0);
    for(let i=0;i<21;i++){
      let x=R()*1200,y=170+R()*105;
      path('M'+(x-170)+' 386 L'+x+' '+y+' L'+(x+220)+' 382Z',pick(['#77a49974','#78a79763','#91b6a669']));
    }
    for(let j=0;j<3;j++)for(let i=0;i<24;i++){
      let x=50*i+R()*51, y=274+R()*66+j*26;
      let h=86+R()*146+j*32,w=2+R()*3+j*2;
      const col=pick([['#81ada0','#8db8a3'],['#53968d','#7fab8f'],['#397572','#5c8d7b']][j]);
      line(x,y,x+5,y-h,col,w*.55);
      for(let k=0;k<23;k++){
        const f=(k+.5)/23;
        dab(x+5+R()*8-4,y-h+h*f,6+w*9*f,6+w*1.35,(-.3+R()*.22)*(k%2?1:-1),col,1);
      }
    }
    for(let i=0;i<27;i++){
      let x=10+i*48, y=284+76*R(),w=5+18*R(), a=R()*.2-.1;
      const dark=pick(['#236160','#30625a','#55836c','#4a725f']);
      line(x,y,x-a*375,-110,dark,w);line(x+w*.39,y,x-a*375+w*.42,-110,'#94b376',w*.21);
      for(let j=0;j<12;j++)dab(x-a*j*17,y-17*j,w*.79,24*R()+22,PI*.5+a,pick([dark,'#3d6b62','#8aa778']),1);
      bough(x,40+R()*120,84,84,x<685?leafMid:leafLight);
    }
    for(let i=0;i<14;i++)bough(i*90,299+R()*51,86,75,i%3?leafMid:leafDark);
    rect(0,342,1200,400,gradient(0,342,0,719,['#edcd58','#91a446','#45875a','#185b52','#143748']));
    for(let j=0;j<8;j++){
      const y=349+49*j;
      for(let i=0;i<300;i++){
        const x=R()*1200;
        const r=.65+.115*j, q=sin(x*.019+j*.63)+cos(x*.007-y*.021);
        const colors=j<3?(q>.2?leafLight:grass):j<6?(q>.25?grass:leafMid):(q>.6?leafMid:leafDark);
        dab(x,y+R()*53+8*sin(x*.008+j),r*(21+R()*46),r*(7+R()*9),R()*.5-.30,pick(colors),1);
      }
    }
    for(let i=0;i<9;i++){
      const x=[65,134,264,323,454,548,912,1045,1158][i],
        y=353+95*R(), w=21+33*R(), sl=(R()-.5)*.26;
      line(x,y,x-4*w,y+48,'#2e594788',21);
      line(x,y,x-540*sl,-92,'#204749',w);
      for(let a=0;a<127;a++){
        let d=R()*517,p=R()-.5;
        dab(x-sl*d+p*w,y-d,24+R()*72,4+R()*12,PI*.5-sl*.8+R()*.22,pick(p>.22?['#c28e46','#9b823f','#8c7a50']:['#20434b','#285655','#275359','#403e42']),1);
      }
      bough(x,92*R(),129,163,leafDark);
      bough(x+49,118*R(),103,181,leafMid);
    }
    for(let j=0;j<10;j++)bough(j*130,-15+R()*47,125,157,j%3?leafDark:leafMid);
    // Filtered shafts of sunlight.
    for(let j=0;j<12;j++){
      let x=870+R()*240;
      const beam=gradient(950,58,620,464,['#fff9c668','#fff4aa1a','#fff2ab00']);
      path('M'+x+' 0 l'+(7+R()*62)+' 0 l-369 504 h-107 Z',beam);
    }
    for(let j=0;j<7;j++)bough(-8+R()*160,180+R()*147,81,140,j%2?leafDark:leafMid);
    for(let j=0;j<5;j++)bough(1100+R()*70,185+R()*157,91,125,j%2?leafDark:leafMid);
    for(let j=0;j<8;j++)bough(290+R()*758,13+R()*75,94,101,j%3?leafMid:leafLight);
    for(let j=0;j<440;j++){
      const x=R()*1200,y=453+R()*281;
      dab(x,y,17+R()*42,4+R()*12,R()*1.05-1.52,pick(y<562?grass:leafMid),2);
      if(R()<.44)dab(x-1,y-15,8+R()*12,6+R()*7,R()-.25,pick(['#ffb72e','#fb7543','#f7d849','#f1daa8','#ffa642']),2);
    }
  }
  function bark(){
    rect(0,0,850,720,gradient(0,210,850,210,['#493140','#292d40','#703832','#845039','#8c623e','#47293b']));
    const shade=['#222d42','#323047','#472b3c','#55333e','#292c40','#274451'];
    const rust=['#975337','#9b563e','#a45b37','#613439','#773a36','#c6783a'];
    const light=['#d78439','#ec9940','#fcbd51','#ae643e','#ce8247'];
    for(let i=0;i<70;i++){
      let x=-8+13*i;
      for(let y=-70;y<726;y+=21+R()*57){
        const k=x+sin(x*.03+y*.014)*9+cos(x*.006+y*.022)*3;
        const col=sin(k*.036+sin(k*.021+y*.015))+cos(k*.043-1.5)+sin(y*.005+.2);
        const tones=col<.3?shade:(col>2?light:rust);
        dab(k+R()*7,y,57+R()*97,15+R()*30,1.53+.13*cos(k*.015+y*.022)+.13*R(),pick(tones),2);
      }
    }
    for(let i=0;i<1800;i++){
      let x=R()*850,y=R()*680;
      const col=R()<.47?shade:rust;
      dab(x,y,10+R()*64,2+R()*10,1.48+.23*R()+.12*cos(x*.037-y*.01),pick(col),1);
    }
    // Distinct ochre brush marks tested against the bark knot.
    for(let i=0;i<11;i++){
      let x=411+R()*32,y=282+R()*60;
      dab(x,y,86+R()*50,7+R()*11,1.65+R()*.2,pick(['#ffb02c','#ffcc52','#ffe396','#ff9629']),2);
    }
    dab(426,288,117,12,1.82,'#fff098',2);
  }
  const trunk='M-176 -22 Q-165 69 -160 126 Q-242 117 -314 -26 L-382 -14 Q-348 99 -262 164 Q-184 221 -179 265 Q-155 345 -183 447 Q-211 527 -307 573 Q-358 599 -409 607 Q-350 637 -254 603 Q-202 596 -140 578 Q-176 647 -249 685 Q-131 670 -69 626 Q-5 588 60 624 Q114 651 219 649 Q169 620 140 593 Q218 615 287 586 Q196 576 158 509 C136 461 175 334 178 287 Q180 225 226 186 Q345 123 388 10 L308 -19 Q263 94 167 121 Q164 24 188 -23Z';
  function rim(){
    c.translate(425,0);
    const haze=gradient(-206,0,201,0,['#10283aea','#17243856','#33172519','#a8472212','#ffb035a0']);
    rect(-416,0,829,720,haze);
    for(let j=0;j<210;j++){
      let y=R()*525, x=146-15*sin(y*.014)+R()*27;
      dab(x,y,22+R()*77,5+R()*21,1.60+.16*sin(y*.021)+.16*R(),pick(['#f59b38','#e3762a','#a65227','#fbce6e']),2);
    }
    for(let j=0;j<116;j++){
      const q=R(),a=q<.55?-1:1;
      dab(a*(135+R()*148),540+R()*69,29+R()*73,6+R()*20,a*.41+R()*.46,pick(['#36273a','#623139','#7c4334','#c4792c']),1);
    }
    for(let j=0;j<105;j++){
      const x=R()*317-166,y=517+R()*87;
      dab(x,y,13+R()*49,9+R()*13,-.3+R()*.78,pick(x<0?leafDark:leafMid),2);
    }
    // Knot remains a physical feature in both passes.
    c.translate(-5,416);c.rotate(.24);
    for(let j=0;j<8;j++){
      let a=52-j*5,b=77-j*7;
      oval(0,0,a,b,['#381f2b','#925331','#bd7245','#562e31','#9a532e','#c7874c','#712b21','#290f1c'][j]);
      for(let k=0;k<26;k++){
        const r=k*tau/26;
        dab(a*cos(r),b*sin(r),Math.max(6,b*.26),7+R()*4,r+1.54,cos(r)>.1?'#ebb4677b':'#251d30a1',1);
      }
    }
  }
  function foliage(){
    for(let i=0;i<185;i++){
      let x=R()*1400,y=672+R()*77-53*cos(x*.009);
      const a=R()*1.02-1.64;
      dab(x,y,35+65*R(),6+R()*26,a,pick(x<480||x>922?leafDark:leafMid),2);
      if(i%4===0){
        dab(x+14,y-36,28,18,a,pick(['#e8572b','#faab31','#e88328','#d84031']),2);
        dab(x+14,y-45,15,7,.15,'#fae565',2);
      }
    }
    for(let j=0;j<6;j++){
      const x=j%2?180+R()*107:1080+R()*137,y=-10+R()*70;
      bough(x,y,126,113,leafDark);
      bough(x,y+87,78,45,j%3?leafLight:leafMid);
    }
  }
  // Ground samples share a seed and position field. Dropping three marks never re-rolls the rest.
  function meadow(keep){
    rect(0,0,1240,440,gradient(0,0,0,440,['#ccac42','#819653','#48724c','#125451','#0f373d']));
    seed=109;
    let index=0;
    for(let i=0;i<2510;i++){
      const x=-20+1270*R(), y=R()*464, a=.13+R()*.63-.48;
      const d=.78+y/505, len=(26+R()*42)*d, h=(6+14*R())*d;
      const wave=sin(x*.016+y*.029)*.62+cos(y*.04-x*.005)*.39;
      const palette=y<182?(wave<-.44?leafMid:wave<.22?grass:leafLight):(wave<-.35?leafDark:wave<.38?leafMid:grass);
      const col=pick(palette),far=y<191;
      if(far&&keep&&index++%4!==0)continue;
      const size=far&&keep?2:1;
      dab(x,y,len*size,h*size,a,col,2);
    }
    seed=502;
    for(let i=0;i<350;i++){
      const x=R()*1240,y=219+R()*218,d=.32+y/425;
      dab(x,y,(23+R()*26)*d,(5+R()*12)*d,-1.3+R()*.9,pick(i%4?grass:leafDark),2);
      if(i%3===0){
        const col=pick(['#e95d32','#ff9141','#ffd568','#fff0c1']);
        dab(x+12,y-21*d,21*d,16*d,.22,col,2);dab(x+5,y-22*d,16*d,12*d,-.46,col,2);
        dab(x+9,y-22*d,8*d,8*d,.12,'#74343d');
      }
    }
  }
  if(!draw.grove){
    const all=layer(1200,720,271,woods), tree=layer(850,720,200,bark), edge=layer(850,720,41,rim);
    const fronds=layer(1400,720,2,foliage);
    const tooth=layer(1000,720,378,()=>{
      for(let j=0;j<60000;j++)rect(R()*1000,R()*720,1+2*R(),.6+R(),R()>.5?'#eae7b524':'#0e203526');
    });
    draw.grove={all,tree,edge,fronds,tooth};
  }
  const art=draw.grove, a=sin(t*tau/8),pos=500+117*a;
  function drawTree(x,y,scale,lock){
    c.save();c.translate(x,y);c.scale(scale,scale);const m=new Path2D(trunk);
    c.fillStyle='#5d312f';c.fill(m);c.lineWidth=6;c.strokeStyle='#392834';c.stroke(m);
    c.clip(m);c.drawImage(art.tree,-425+(lock?0:500-x),0);
    c.drawImage(art.edge,-425,0);c.restore();
  }
  function tag(x,y,txt,size=30,bg=ink,col=cream){
    c.font='bold '+size+'px "Segoe UI", Arial, sans-serif';c.textBaseline='middle';c.textAlign='center';
    let w=Math.ceil(c.measureText(txt).width+42),h=size+27;
    c.beginPath();c.roundRect(x-w/2,y-h/2,w,h,12);c.fillStyle=bg;c.fill();
    c.fillStyle=col;c.fillText(txt,x,y-1);
  }
  function callout(x,y,X,Y,txt,color){
    line(x,y,X,Y,ink,7);line(x,y,X,Y,color,3.4);
    oval(X,Y,13,13,ink);oval(X,Y,9,9,color);
    tag(x,y,txt,28,ink,color);
  }
  c.save();c.lineCap='round';c.lineJoin='round';
  if(step<3){
    c.drawImage(art.all,-100+30*a,0);
    oval(pos,583,362,51,'#17263578',-.1);
    drawTree(pos,0,1,step===2);
    c.drawImage(art.fronds,-200+148*a,0);
    c.drawImage(art.tooth,0,0);
    callout(124,484,pos-5,416,'Knot',cream);
    callout(847,230,step===1?500:pos,296,'Paint',gold);
    tag(500,61,step===1?'Paint stays on screen':'Paint moves with the bark',32,ink,step===1?gold:'#adf4be');
  }else{
    if(!art.full){
      art.full=layer(1240,440,19,()=>meadow(false));
      art.thin=layer(1240,440,19,()=>meadow(true));
    }
    c.drawImage(art.all,-100+20*a,-80);
    c.drawImage(art.full,-120+72*a,285);
    c.save();c.beginPath();c.rect(500,285,500,191);c.clip();
    c.drawImage(art.thin,-120+72*a,285);c.restore();
    // Margin trees frame the meadow. The split exists only above the close grass.
    drawTree(19+34*a,-30,.57,true);
    drawTree(985+34*a,-73,.60,true);
    c.drawImage(art.fronds,-200+122*a,0);
    c.drawImage(art.tooth,0,0);
    tag(500,55,'Far grass',32);
    tag(250,234,'All strokes',30);
    tag(750,234,'1 in 4  ·  2× size',30,ink,gold);
    line(500,206,500,476,ink,7);line(500,206,500,476,cream,3);
    line(0,476,1000,476,ink,5);line(0,476,1000,476,cream,2);
    tag(500,643,'Near grass  ·  All strokes',30,ink,'#c2f5bf');
  }
  c.restore();
}
