function draw(ctx, step, t, action) {
  ctx.save();
  ctx.lineJoin = ctx.lineCap = 'round';
  const c = ctx, TAU = Math.PI * 2;
  const {sin,cos,PI,min,max,abs} = Math;
  const phase = t >= 0 ? t % 8 : 0, automatic = action == null;
  const clamp = x => max(0,min(1,x));
  const ease = x => clamp(x)**2 * (3-2*clamp(x));
  function paint(f,s,w=1) {
    if (f) { c.fillStyle=f; c.fill(); }
    if (s) { c.strokeStyle=s; c.lineWidth=w; c.stroke(); }
  }
  function oval(x,y,a,b,f,s,w) {
    c.beginPath(); c.ellipse(x,y,a,b,0,0,TAU); paint(f,s,w);
  }
  function dot(x,y,r,f,s,w) {oval(x,y,r,r,f,s,w)}
  function box(x,y,a,b,r,f,s,w) {
    c.beginPath(); c.roundRect(x,y,a,b,r); paint(f,s,w);
  }
  function line(p,s,w=2) {
    c.beginPath(); c.moveTo(p[0],p[1]);
    for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
    paint(null,s,w);
  }
  function poly(p,f,s,w=1) {
    c.beginPath(); c.moveTo(p[0],p[1]);
    for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
    c.closePath(); paint(f,s,w);
  }
  function fade(x,y,X,Y,...colors) {
    const g=c.createLinearGradient(x,y,X,Y);
    colors.forEach((col,i)=>g.addColorStop(i/(colors.length-1),col));
    return g;
  }
  function glow(x,y,r,hue) {
    const g=c.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,hue); g.addColorStop(1,hue.slice(0,7)+'00');
    dot(x,y,r,g);
  }
  function label(text,x,y,size,color,align='center') {
    c.textAlign=align; c.textBaseline='middle';
    c.font='bold '+size+'px "Trebuchet MS",Arial,sans-serif';
    c.fillStyle=color; c.fillText(text,x,y);
  }
  function place(x,y,scale=1,a=0) {
    c.save(); c.translate(x,y); c.scale(scale,scale); c.rotate(a);
  }
  function sparkle(x,y,r,f) {
    poly([x,y-r,x+r*.23,y-r*.23,x+r*.76,y,x+r*.23,y+r*.23,x,y+r,x-r*.23,y+r*.23,x-r*.76,y,x-r*.23,y-r*.23],f);
  }

  // Sample only the center at the instant of impact. An exact edge is unsafe.
  const rollAt = step===3 ? (automatic ? 1.3 : action) : -1;
  const roll = sec => rollAt>=0 ? clamp((sec-rollAt)/.6) : 0;
  const center = 410, cy = 384, radius = 160;
  const offset = sec => 320 * roll(sec);
  const struck = phase >= 2, resolved = struck && step>1;
  const hit = resolved && offset(2)<=radius+1e-8;
  const u=roll(phase),rx=center+offset(phase),burst=phase-2;
  const progress=clamp(phase/2),arcing=sin(PI*u);
  const ink='#111b39',aqua='#67f7e9',white='#ecf8fc',coral='#ff6558';

  // A raised observatory above the clouds.
  box(0,0,1000,720,0,fade(0,0,0,532,'#18204b','#445396','#9b82c1'));
  glow(731,107,210,'#87baff71');
  dot(742,111,60,'#bce2ee');dot(718,92,56,'#42568e');
  for(let i=0;i<58;i++){
    const x=(i*289.71)%1000,y=(i*51.73)%205;
    if(Math.hypot(x-740,y-100)<68)continue;
    sparkle(x,y,(3+1.8*sin(t*1.8+i))*(i%8?1:1.8),'#bbf3ffbe');
  }
  for(let j=0;j<2;j++)for(let i=0;i<24;i++){
    const x=i*46-45+j*27,y=177+42*j-37*sin(1.64*i+j*4);
    box(x,y,42,115,4,j?'#253765':'#43538a');
    if(i%4===0){
      line([x+16,y,x+16,y-36],j?'#253765':'#43538a',5);
      dot(x+16,y-36,3,'#ff9e8a');
    }
    for(let k=0;k<3;k++)box(x+6+k*10,y+13,6,11,1,k%2===0?'#7baad8':'#536b9c');
  }
  poly([0,231,1000,231,1000,720,0,720],'#151f41');
  poly([0,262,140,197,860,197,1000,262,1000,603,913,679,86,679,0,603],'#192743','#0b122c',8);
  poly([-12,266,132,190,868,190,1012,266,1012,571,912,644,88,644,-12,571],fade(0,190,0,647,'#41567e','#283854','#243452'),'#101932',7);
  for(let y of [237,304,385,486,609]) {
    const margin=y<270?56:y>580?59:0;
    line([margin,y,1000-margin,y],'#1c2a46',3);
    line([margin,y+2,1000-margin,y+2],'#bce5ff24',2);
  }
  for(let k=-4;k<=4;k++) {
    const xx=500+k*98;
    line([xx,192,500+k*145,628-abs(k)*12],'#13244280',2);
  }
  // Deck edges and runway lights.
  for(let side of [0,1]){
    c.save();if(side){c.translate(1000,0);c.scale(-1,1)}
    poly([0,252,119,182,315,182,295,207,133,207,0,288],'#405474',ink,4);
    line([135,198,275,198],aqua,4);
    poly([0,281,42,261,42,523,0,555],'#314665',ink,4);
    for(let j=0;j<5;j++){
      box(12,306+41*j,14,25,3,'#10203e');box(15,312+41*j,8,13,2,'#46e4d6');
    }
    line([0,555,105,633,280,633],aqua,3);
    for(let j=0;j<6;j++){
      let x=88+j*27;poly([x,654,x+14,654,x+21,668,x+7,668],j%2?'#7591b5':'#495978');
    }
    c.restore();
  }
  // The outer rail stays fixed as the charge grows.
  const power = resolved ? 1-ease(burst/.66) : 1;
  const hot = resolved ? (hit?'#ff734b':'#ffb24c'):'#ff784d';
  glow(center,cy,260,'#ff703831');
  dot(center,cy,radius+29,'#151a32b0','#101936',4);
  dot(center,cy,radius+23,null,'#7280a1',2);
  for(let j=0;j<48;j++){
    place(center,cy,1,j*TAU/48);
    const lit=progress>j/48;
    line([0,-radius-9,0,-radius-(j%4?15:20)],lit&&power>.12?'#ffc25a':'#536184',j%4?3:6);
    c.restore();
  }
  dot(center,cy,radius,'#60223f77');
  if(progress>0&&power>0){
    c.save();c.globalAlpha=power;
    const r=radius*progress;
    dot(center,cy,r,fade(center,cy-r,center,cy+r,'#ffa33b9c','#fa3354d9'));
    dot(center,cy,r,null,'#ffbd78',3);
    c.clip();
    for(let x=-365;x<210;x+=32) {
      const xx=center+x+(t*32%32);
      line([xx,cy+180,xx+200,cy-180],'#ffc68232',12);
    }
    c.restore();
  }
  dot(center,cy,radius,null,resolved&&burst>.6?'#ca7159':coral,5);
  for(let j=0;j<4;j++){
    place(center,cy,1,j*PI/2);
    poly([-12,-150,0,-138,12,-150],resolved?'#bd665d':'#ffd495');
    c.restore();
  }
  if(step===3&&(rollAt<0||phase<rollAt)&&!struck){
    for(let j=0;j<3;j++){
      const x=616+j*42+6*sin(t*6);
      line([x,cy-17,x+17,cy,x,cy+17],aqua,9);
    }
    dot(730,cy,49,'#46e2e211','#67e2d0a6',3);
    line([710,cy,725,cy+15,751,cy-14],aqua,5);
  }
  if(resolved&&burst<.82){
    c.save(); const f=burst/.82;c.globalAlpha=(1-f)**2;
    glow(center,cy,310,'#ffdc70e0');
    dot(center,cy,radius+46*ease(f),null,'#ffdfa2',16-11*f);
    for(let j=0;j<24;j++){
      const a=j*2.4,r=85+80*(j%3)*.32+80*f;
      line([center+r*cos(a),cy+r*sin(a),center+(r+21)*cos(a),cy+(r+21)*sin(a)],j%2?'#fff9ae':'#ff8c58',3+j%5);
    }c.restore();
  }

  function droid(x,p,alpha=1){
    const impact=hit&&burst>=0&&burst<.42?sin(PI*burst/.42):0;
    const air=sin(PI*p),v=3*sin(t*4.9)*(1-air);
    const hurt=hit&&burst<.44, skin=hurt?'#ffd4a7':'#d7edfa';
    c.save();c.globalAlpha=alpha;
    oval(x,cy+71,58-air*20,14-air*6,'#080d2d76');
    place(x+6*impact*sin(burst*49),cy+impact*4,1,TAU*p);
    const tech=hit?'#ff996c':aqua;
    for(let side of [-1,1]) {
      place(21*side,38-6*air,1,side*air*.35);
      box(-10,-5,20,27,6,'#5285ac',ink,5);
      box(-14,13,32,21-5*air,8,'#89b7ce',ink,5);
      line([-7,19,9,19],white,3);c.restore();
    }
    place(0,v+impact*6,1,-impact*.16);
    box(-35,-4,70,52,15,skin,ink,6);
    box(-24,5,48,27,9,'#397193',ink,4);
    dot(0,18,8,tech);
    for(let side of [-1,1]){
      place(36*side,8,1,side*(-.35-.42*air+.12*sin(t*4)));
      box(-11,-5,22,35,9,'#598aae',ink,5);
      box(-14,15,28,25,10,skin,ink,5);c.restore();
    }
    c.translate(0,air*7+2*sin(t*3));
    line([0,-64,0,-82],ink,6);glow(0,-83,23,tech+'80');dot(0,-84,7,tech,ink,3);
    box(-62,-54,124,36,12,'#63a7cd',ink,5);
    box(-52,-71,104,80,26,skin,ink,6);
    box(-42,-60,84,56,20,'#122449',ink,4);
    line([-32,-65,-9,-65],'#ffffff',4);
    for(let side of [-1,1]){
      if(hit){
        line([17*side-6,-42,17*side+6,-28],tech,5);
        line([17*side+6,-42,17*side-6,-28],tech,5);
      } else if(resolved){
        line([17*side-8,-31,17*side,-40,17*side+8,-31],tech,5);
      } else {
        oval(16*side,-34,6,phase>.76&&phase<.86?2:11,tech);
      }
    }
    c.restore();c.restore();c.restore();
  }
  if(u>0&&u<1){
    for(let j=3;j>=1;j--){
      let v=max(0,u-j*.09);droid(center+320*v,v,.06+(3-j)*.07);
    }
    for(let j=0;j<8;j++){
      let x=rx-64-j*14;line([x,cy+27-j*7,x-19,cy+27-j*7],'#68f3ffab',3);
    }
  }
  droid(rx,u);
  if(resolved&&!hit&&burst<1.25){
    for(let i=0;i<8;i++){
      let a=i*TAU/8; sparkle(rx+96*cos(a),cy+98*sin(a),10*(1-burst/1.25),aqua);
    }
  }
  function heart(x,y,filled){
    place(x,y,1);
    c.beginPath();c.moveTo(0,20);c.bezierCurveTo(-7,14,-29,-1,-21,-14);
    c.bezierCurveTo(-16,-24,-5,-22,0,-13);c.bezierCurveTo(6,-22,17,-24,22,-13);
    c.bezierCurveTo(29,0,8,15,0,20);
    paint(filled?'#ff4768':'#39405d',filled?'#ffd8b8':'#7888ab',3);
    if(filled)line([-13,-10,-9,-13],'#fff5d4',4);c.restore();
  }
  if(step>=2){
    box(24,24,214,74,25,'#121d3ce8','#6c7aab',2);
    for(let i=0;i<3;i++)heart(72+57*i,61,i<2||!hit);
    if(hit&&burst<.55){
      c.save();c.globalAlpha=1-burst/.55;heart(186+burst*18,61-burst*70,true);c.restore();
    }
  }
  const state=resolved?(hit?'Hit!  −1 heart':'Dodged!'):struck?'Fully charged':(Math.ceil((2-phase)*10)/10).toFixed(1)+' s';
  const color=resolved?(hit?'#ff9b81':aqua):'#ffd390';
  const span=resolved||struck?299:176;
  box(500-span/2,28,span,66,24,'#121d3cee',color,3);
  label(state,500,64,33,color);
  if(step===3&&!struck){
    const note=u===1?'Clear of the circle':u>0?'Rolling':automatic?'Watch the roll':'Tap once to roll';
    box(302,610,396,65,26,'#101e3bf5',aqua,2);
    label(note,500,645,30,white);
  }
  if(resolved){
    label(hit?'Inside at impact':'Outside at impact',500,586,29,hit?'#ffbaa6':'#a5fdec');
  }

  ctx.restore();
}
