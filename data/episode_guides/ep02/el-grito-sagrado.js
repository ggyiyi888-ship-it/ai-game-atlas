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

  // The junction is reached at three seconds of travel, not wall time.
  const click = automatic ? 1 : action;
  const wait = step >= 3 && click >= 0 && click < 3;
  const paused = wait && phase >= click && phase < click + 2;
  const lost = step >= 2 && !wait && phase >= 3;
  const walk = min(lost ? 3 : 5,phase - (wait ? 2*clamp((phase-click)/2) : 0));
  const done = walk >= 5, delivered = done && step === 4;
  const sea = '#123d5e', ink = '#1f3453', cream = '#fff9dc', red = '#d83444';
  const X = s => 123+149*s, Y = s => 431-23*s+32*sin(1.8*s)-15*cos(3.2*s);
  const jx=X(3), jy=Y(3);

  // Turquoise shallows and a cutaway island with a broad sandy rim.
  box(0,0,1000,720,0,fade(0,0,180,720,'#279cc3','#29c8cc','#197fb6'));
  for(let i=0;i<98;i++) {
    let x=(i*193+10*sin(t+i))%1040, y=i*89%720;
    line([x,y,x+9,y+1,x+18+i%9,y-1],'#e1fffa59',2+(i%3));
    if(i%12===0)sparkle(x,y,6+3*sin(i+5*t),'#f7ffffce');
  }
  function island(dy,f,s,w) {
    c.save(); c.translate(0,dy); c.beginPath(); c.moveTo(57,355);
    c.bezierCurveTo(63,317,127,313,135,259);
    c.bezierCurveTo(157,147,256,215,317,165);
    c.bezierCurveTo(384,109,437,173,513,130);
    c.bezierCurveTo(569,95,646,123,688,161);
    c.bezierCurveTo(746,222,816,147,891,202);
    c.bezierCurveTo(953,240,981,359,910,407);
    c.bezierCurveTo(873,432,835,413,817,458);
    c.bezierCurveTo(792,526,733,551,647,541);
    c.bezierCurveTo(563,535,568,596,485,580);
    c.bezierCurveTo(385,566,370,613,284,577);
    c.bezierCurveTo(232,556,241,517,158,507);
    c.bezierCurveTo(83,499,5,425,57,355); c.closePath();
    paint(f,s,w); c.restore();
  }
  island(23,'#09779d64','#a1f4d268',69+5*sin(t*2));
  island(19,'#c07951','#f8fff4dc',36+3*sin(t*2));
  island(20,'#dca264','#b9744b',23);
  island(5,'#ffe4a0','#ffdf9b',25);
  island(0,fade(0,156,40,576,'#a7d953','#7dc65a','#55af62'),'#e5ed87',8);
  for(let i=0;i<92;i++){
    let x=134+i*127%735,y=211+i*167%311;
    if(y>486&&x>750||y<300&&x<175||y>441&&x>810||y>482&&x<245)continue;
    oval(x,y,6+(i%5)*2,3+(i%2),i%2?'#44884338':'#e1ef714d');
    if(i%4===0)line([x-3,y,x-8,y-7,x-1,y,x+2,y-11,x+4,y],'#4a9e46',3);
    else if(i%3===0) {dot(x,y,4,cream);dot(x+8,y-5,3,'#ffe578')}
  }
  const road=[];
  for(let k=0;k<=100;k++)road.push(X(k/20),Y(k/20));
  for(let [w,f] of [[49,'#578c3c66'],[43,'#dea55f'],[36,'#ffe49e']]){
    if(step>=2)line([jx,179,jx,515],f,w-8);
    line(road,f,w);
  }
  for(let i=1;i<39;i++) {
    let s=i/8;
    if(i!==24)oval(X(s),Y(s)+9*cos(12*s),3.3,2,'#e7b267');
  }
  for(let a of [1.12,2.24,3.8,4.4]){
    place(X(a),Y(a),1,Math.atan2(Y(a+.01)-Y(a),1.49));
    line([-6,-8,3,0,-6,8],'#d79e55',4);c.restore();
  }
  function evergreen(x,y,k) {
    place(x,y,k);oval(6,1,34,10,'#27634947');
    box(-5,-29,10,31,2,'#82563a');
    for(let j=0;j<3;j++){
      let w=32-5*j,h=-14-j*19;
      poly([-w,h+1,-5,h-41,0,h-46,w,h,0,h+8],['#18765e','#259560','#56b555'][j],'#317e42',2);
      poly([0,h-43,0,h+5,-w+2,h],['#268963','#50b34b','#89d958'][j]);
    }c.restore();
  }
  for(let p of [[202,257,.94],[238,281,.69],[280,248,.84],[375,232,.68],[412,262,1.12],[451,244,.74],[689,243,.78],[744,262,1.04],[310,513,.73],[348,545,1],[391,520,.76],[463,490,.63],[663,475,.83],[707,500,1.06],[747,461,.72]])evergreen(...p);
  function boat(x,y,k) {
    place(x,y+3*sin(3*t),k,.05*sin(2*t));oval(0,7,54,6,'#24589d55');
    poly([-42,-8,45,-8,24,8,-24,8],'#ab5343',ink,3);
    line([-44,-9,45,-9],cream,6);line([-4,-11,-4,-74],ink,4);
    poly([-8,-67,-8,-17,-38,-17],cream);
    poly([2,-62,36,-17,2,-17],'#ff905e');
    c.restore();
  }
  boat(894,570,.9);boat(78,218,.64);
  // Tent and destination.
  place(150,383);oval(0,0,75,17,'#164c4c38');
  line([0,-72,0,-120],ink,5);
  poly([1,-120,40,-113+3*sin(5*t),1,-99],'#1e77ec');
  poly([-60,1,-10,-77,27,-77,70,-7,24,2],'#dd673a','#974935',4);
  poly([-61,0,-9,-80,29,0],'#ffb757','#9f5434',3);
  poly([-37,0,-10,-46,9,0],'#773f38');line([-8,-80,28,-80,69,-7],'#ffda7e',5);
  c.restore();
  place(858,290);
  if(delivered)glow(0,-47,189,'#fff994ff');
  oval(4,1,63,19,'#164c4c3f');
  box(-55,-14,110,24,7,'#71817e',ink,3);
  poly([-40,-15,-23,-134,23,-134,40,-15],'#fff6d8',ink,4);
  for(let i=0;i<2;i++){
    const y=-106+i*53,w=25+i*7.6;
    poly([-w,y,w,y,w+4,y+28,-w-4,y+28],'#ec5251');
  }
  poly([10,-131,22,-131,38,-18,19,-18],'#44355439');
  box(-10,-45,20,30,6,ink);box(-8,-98,16,20,6,sea);
  box(-30,-179,60,49,6,'#ffeb8c',ink,4);line([-12,-175,-12,-136],ink,3);
  box(-38,-138,76,10,3,ink);poly([-39,-177,0,-206,39,-177],'#ed5147',ink,4);
  dot(0,-207,5,'#ffbd41',ink,2);
  poly([-17,-157,-235,-193+18*sin(t*2),-235,-118+18*sin(t*2)],fade(-15,0,-235,0,'#ffe976ac','#fff5a400'));
  glow(0,-155,delivered?100:45,'#fff485d9');
  c.restore();

  {
    dot(jx,jy,34,lost?'#ff877d':'#fff2b6',lost?red:'#c68042',4);
    if(!lost)line([jx-8,jy-10,jx+4,jy,jx-8,jy+10],'#a46f31',5);
  }
  function actor(x,y,bandit,walking) {
    place(x,y);
    const stride=walking?sin(t*17):0;
    oval(0,2,35,10,'#14403555');
    for(let i of [-1,1]){
      line([i*9,-25,i*(11+stride*8),-5-7*max(0,stride*i)],ink,12);
      line([i*(11+stride*8),-5-7*max(0,stride*i),i*(11+stride*8)+6,-5-7*max(0,stride*i)],'#733e34',7);
    }
    c.translate(0,-4*abs(stride));
    poly([-8,-49,-49,-56+stride*4,-39,-47,-55,-40+stride*4,-13,-37],bandit?'#811b39':'#2859b8',ink,3);
    box(-21,-52,44,36,13,bandit?'#e04043':'#1188fd',ink,4);
    box(-24,-83,51,42,17,bandit?'#83304a':'#ffdfad',ink,4);
    if(bandit){
      box(-18,-69,39,15,7,ink);
      line([-10,-65,-4,-61],'#fff7d5',4);line([12,-65,6,-61],'#fff7d5',4);
    } else {
      oval(14,-60,3,5,ink);
      box(-25,-40,36,24,3,cream,ink,3);
      line([-22,-36,-7,-25,8,-36],'#bf753c',3);
    }
    c.beginPath();c.arc(0,-71,27,PI,TAU);paint(bandit?'#f45148':'#1478ff',ink,4);
    box(-29,-78,bandit?58:70,11,5,bandit?'#ae2944':'#56cbff',ink,3);
    dot(-6,-87,5,'#ffdf81');c.restore();
  }
  const passOffset = wait && phase >= click ? 75*ease((click-2.4)/.6)*(1-ease(abs(phase-3)/.8)) : 0;
  if(step>=2)actor(jx+(lost?31:passOffset),lost?jy:max(185,min(524,jy+126*(phase-3))),true,!lost&&phase>1.77&&phase<4.4);
  const px=X(walk)-(lost?32:0),py=Y(walk);
  if(!lost&&!paused&&!done)for(let i=0;i<4;i++) {
    let u=(i*.25+t*2)%1;
    oval(px-14-27*u,py-3-u*12,5*(1-u),4*(1-u),'#fff4c9bd');
  }
  actor(px,py,false,!lost&&!paused&&!done);
  if(paused){
    const left=clamp((click+2-phase)/2);
    dot(px,py-136,25,'#21415b',cream,4);c.beginPath();c.arc(px,py-136,25,-PI/2,-PI/2+left*TAU);paint(null,'#ffcd3e',6);
    for(let d of [-7,7])box(px+d-3,py-146,6,20,2,cream);
  }
  if(lost){
    place(jx,jy-130,1+.09*sin(clamp((phase-3)*4)*PI));dot(0,0,28,'#c93245',cream,4);
    line([-9,-9,9,9],cream,6);line([-9,9,9,-9],cream,6);c.restore();
  }
  if(delivered){
    for(let i=0;i<17;i++){
      let a=i*2.4,rr=60+52*((i/17+phase*.9)%1);
      sparkle(px+cos(a)*rr,py-47+sin(a)*rr,6+6*abs(sin(i+t*7)),'#fffbb3');
    }
    place(px-78,py-95,.73+.35*ease((phase-7)*5),-.18);
    dot(0,0,36,'#ffd344',cream,5);dot(0,0,29,'#12836f');
    line([-14,0,-3,11,15,-12],cream,7);c.restore();
  }
  const status=lost?'Caught':delivered?'Delivered!':done?'At the tower':paused?'Waiting  '+(Math.ceil((click+2-phase)*10)/10).toFixed(1)+' s':'On the move';
  const badge=lost?'#a32239':done?'#126351':sea;
  box(26,24,309,72,24,badge,'#edfff6',3);
  box(49,45,39,29,5,'#ffeb86');line([52,50,68,63,85,50],badge,3);
  label(status,105,62,29,cream,'left');
  box(349,29,134,62,23,'#113c57dc');
  label((lost?3:done?(wait?7:5):Math.floor(phase*10+1e-7)/10).toFixed(1)+' s',416,62,29,cream);
  if(step>=3&&!lost&&!done){
    const prompt=paused?'Waiting lets the guard pass':phase>=3?(phase<3.8?'The guard passes first':'The crossing is clear'):wait&&phase>=click?'Back on the move':automatic?'Watch the two-second stop':'Tap once to wait 2 seconds';
    box(226,629,548,64,30,'#103957e8');
    label(prompt,500,663,30,'#fffcec');
  }

  ctx.restore();
}
