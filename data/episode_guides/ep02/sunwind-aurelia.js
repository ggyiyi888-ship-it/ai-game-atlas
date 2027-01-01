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

  // Integrate the one two-second gust. A replay needs no stored velocity.
  const collected = step >= 2 && phase >= 3;
  const turbo = collected && phase < 5;
  const baseX = 95+75*phase;
  const lead = collected ? 75*min(2,phase-3) : 0;
  const bikeX = baseX+lead, flowerX=95+75*3+54; // At 3 seconds the front axle is level with the flower.
  const dark='#182947',ivory='#fff9db',teal='#0b7076';
  const sky=fade(0,0,0,373,'#4daed9','#91dbed','#fff2c4');
  box(0,0,1000,720,0,sky);
  glow(780,128,171,'#ffec9ae0');dot(780,128,61,'#fff5c5');
  function cloud(x,y,k) {
    place(x,y,k);
    c.beginPath();c.moveTo(-117,0);c.quadraticCurveTo(-110,-16,-75,-16);
    c.bezierCurveTo(-69,-49,-48,-46,-32,-42);
    c.bezierCurveTo(-14,-100,53,-80,52,-29);
    c.bezierCurveTo(90,-31,100,-18,118,0);c.closePath();paint('#fffbeae3');
    box(-26,8,113,5,3,'#fff9e8aa');c.restore();
  }
  cloud(95+phase*3,202,.94);cloud(465+phase*2,159,.5);cloud(962+phase*2,210,.9);
  for(let i=0;i<4;i++){
    place(389+43*i+6*phase,164-29*i+12*(i%2)+4*sin(2*t+i),1-i*.06);
    let b=-6+6*sin(5*t+i*.61);line([-11,b,0,0,11,b],'#427892',3);c.restore();
  }
  // Peaks, a hazy ridge, then the sunlit fields.
  poly([-8,380,0,282,94,212,157,263,293,195,329,217,403,164,484,226,510,212,661,312,795,240,855,268,994,174,1010,234,1010,410], '#79b6be');
  poly([281,230,403,164,493,238,446,219,427,231,398,201,378,219,351,205],'#fff8e0');
  poly([403,164,463,249,424,215,390,290,455,332,579,327],'#6399a939');
  poly([-15,340,103,270,174,284,306,221,422,299,497,260,622,326,756,265,869,293,1022,209,1022,394,-15,414],'#64a99f');
  function field(y,u,v,z,color){
    c.beginPath();c.moveTo(0,y);c.bezierCurveTo(307,u,627,v,1000,z);
    c.lineTo(1000,560);c.lineTo(0,560);c.closePath();paint(color);
  }
  field(338,235,452,312,'#78b274');
  field(383,452,244,293,'#9cbe55');
  function tree(x,y,k) {
    place(x,y,k);oval(4,0,19,4,'#37605359');
    box(-4,-35,8,35,2,'#725440');
    c.beginPath();c.moveTo(0,-103);c.bezierCurveTo(18,-75,27,0,0,-8);c.bezierCurveTo(-27,0,-18,-75,0,-103);paint('#275f58');
    c.beginPath();c.moveTo(0,-103);c.quadraticCurveTo(-26,-32,0,-21);paint('#4b9664');c.restore();
  }
  for(let args of [[55,338,.9],[74,332,.62],[177,320,.58],[414,356,.71],[441,355,.53],[767,310,.82],[792,306,.66],[965,300,1.04]])tree(...args);
  function house(x,y,k){
    place(x,y,k);box(-36,-37,74,37,1,'#ffe6b5');box(7,-36,31,36,0,'#eab274');
    poly([-41,-36,-20,-57,16,-57,42,-36],'#b54837');
    poly([5,-36,23,-58,42,-36],'#ff8946');
    box(-19,-21,13,21,4,'#4c4c49');box(15,-23,11,10,2,teal);
    c.restore();
  }
  house(132,326,.87);house(208,325,.63);house(850,304,.85);house(915,299,.61);
  function mill(x,y,k,spin) {
    place(x,y,k);oval(7,0,65,9,'#33594755');
    poly([-43,0,-26,-114,27,-114,43,0],fade(-36,0,43,0,'#fff1cc','#fff7d7','#dda675'),'#916040',3);
    poly([-39,-108,0,-145,39,-108],'#b9402f','#84372e',3);
    poly([-39,-108,-5,-144,14,-108],'#eb6b39');
    box(-11,-38,22,38,9,'#744737');box(-7,-77,14,18,4,teal);
    line([-32,-53,32,-53],'#ce905c',5);
    place(0,-105,1,t*.58+spin);
    for(let i=0;i<4;i++){
      c.rotate(PI/2);poly([-2,-28,-2,-111,21,-106,16,-37],'#fffce5','#9e6c46',2.8);
      for(let j=0;j<4;j++)line([1,-99+18*j,17,-97+18*j],'#d8ae77',2);
      line([0,0,0,-111],'#77482f',5);
    }
    dot(0,0,10,'#fcc050',dark,3);c.restore();c.restore();
  }
  mill(605,342,1.03,.54);mill(302,340,.49,1.08);
  field(342,434,298,326,'#fbcc58');
  for(let j=0;j<13;j++){
    let y=353+j*2.05;
    c.beginPath();c.moveTo(-20,y);
    c.bezierCurveTo(275,418+j*2,614,302+j*5,1011,331+j*3);
    paint(null,j%2?'#dca840':'#f4b646',2.6);
  }
  field(402,335,457,348,'#93bf42');
  field(404,466,354,391,'#5fa64f');
  for(let i=0;i<112;i++){
    let x=i*103%1012,y=416+i*11%52;
    if(i%3===0)line([x,y,x+2*sin(t*3+i),y-10],'#2e8b46',2);
    dot(x,y,1.8+i%3,['#ffdea2','#ec9942','#457d41','#fff2c5'][i%4]);
  }
  for(let i=0;i<2;i++)line([-4,417+i*22,1004,417+i*22],'#b58154',8);
  for(let x=13;x<1024;x+=118){
    box(x,402,15,63,5,'#885d40');box(x,400,10,58,4,'#d39a60');
  }
  // A flat road keeps the baseline comparison honest.
  box(0,457,1000,17,0,'#fbda96');
  box(0,472,1000,129,0,fade(0,470,0,598,'#b47963','#c28f72','#d3a27a'));
  line([0,477,1000,477],'#ffe0a7',4);line([0,590,1000,590],'#f6d79a',5);
  for(let i=0;i<78;i++){
    let x=i*109%1012,y=485+i*23%98;
    line([x,y,x+4+i%9,y],'#8554473a',2+i%3);
  }
  box(0,600,1000,120,0,fade(0,611,0,717,'#66a447','#1c654c'));
  for(let i=0;i<155;i++){
    let x=506+506*sin(i*143.477),y=604+abs(sin(i*23.736))*118,h=10+i%18;
    poly([x-5,y+12,x+7*sin(t*2+i)-4,y-h,x+6,y+6],i%3?'#438545':'#80b84e');
    if(i%8===1) {
      dot(x,y,7+i%4,i%2?'#fcf1bc':'#ee9450');dot(x,y,4,'#faaa2c');
    }
  }
  function flower(x,y){
    place(x,y,1,.046*sin(3*t));glow(0,-27,98,'#fff584d9');
    line([0,20,0,-32],'#154d3b',10);
    poly([0,18,-32,0,-39,-14,-16,-11,0,5],'#5cc55a','#237448',3);
    poly([0,4,34,-3,41,-18,17,-18,0,-7],'#68d765','#237448',3);
    place(0,-46,1,.06*cos(t*3));
    for(let i=0;i<12;i++){
      c.rotate(TAU/12);oval(0,-29,11.8,21,'#ffd729','#dc7a13',2.5);
    }
    dot(0,0,23,'#6c3d22','#f9a822',4);dot(-6,-6,5,'#b77b35');dot(8,5,4,'#9d602b');
    c.restore();c.restore();
  }
  if(!collected||step<3)flower(flowerX,444);
  if(turbo)for(let i=0;i<8;i++){
    const d=(phase-3)*2.1+i*.19, x=bikeX-66-65*(d%1),y=386+i*21;
    line([x,y,x-29-25*(d%1),y],'#fff8bece',3+i%3);
  }
  function rider(x,ghost){
    place(x,ghost?501:539);
    const angle=(x-95)/33, crank=angle*.91, bob=sin(crank*2)*2;
    const body=ghost?'#638899':turbo?'#fa9433':'#168f9b';
    oval(0,37,99,9,'#52272048');
    for(let side of [-1,1]){
      place(side*54,0,1,angle);
      dot(0,0,33,'#ffebba25',dark,7.8);dot(0,0,28,null,'#f4f4df',2);
      for(let i=0;i<6;i++){c.rotate(PI/6);line([0,-26,0,26],'#314558aa',1.8)}
      dot(0,0,5,dark);c.restore();
    }
    function leg(a,far){
      let px=-5+14*cos(a),py=14*sin(a);
      let kx=2+12*cos(a+.39),ky=-29+sin(a)*7;
      line([-18,-54+bob,kx,ky,px,py],far?'#754b3d':'#ed9964',10);
      line([-18,-54+bob,kx,ky],far?'#18253e':'#273b67',16);
      line([px-3,py,px+11,py],far?'#304165':'#fff5d5',9);
    }
    leg(crank+PI,true);
    const frame=ghost?'#345a6e':turbo?'#fcce35':'#19f4db';
    for(let p of [[-54,0,-25,-44,36,-44,-5,0,-54,0],[-25,-44,-5,0],[54,0,32,-59]]){
      line(p,dark,9);line(p,frame,4.5);
    }
    line([-25,-44,-28,-58],dark,6);line([-39,-58,-17,-58],dark,8);
    line([32,-59,46,-63,52,-58,47,-48],dark,5.7);
    dot(-5,0,10,'#687685',dark,4);
    line([-5,0,-5+14*cos(crank),14*sin(crank)],dark,5);
    leg(crank,false);
    place(0,bob);
    line([-21,-57,10,-92],dark,31);line([-21,-57,10,-92],body,25);
    line([-15,-65,2,-82],'#fff4c6',5);
    line([14,-89,24,-69,43,-62],dark,15);line([14,-89,24,-69,43,-62],'#ffbe88',10);
    line([12,-91,19,-82],body,16);dot(45,-62,7,dark);
    line([10,-95,20,-106],'#e18b58',13);
    oval(25,-113,19,21,'#ffcd91',dark,4);
    box(27,-118,22,10,4,dark);
    c.beginPath();c.moveTo(-2,-117);c.bezierCurveTo(-2,-151,42,-150,49,-123);
    c.lineTo(27,-121);c.lineTo(18,-110);c.closePath();paint(ghost?'#6394af':'#ed5140',dark,4);
    line([8,-126,24,-134],'#fbdfb3',4);dot(17,-110,5,'#efa56d');
    c.restore();c.restore();
  }
  if(step===3){
    c.save();c.globalAlpha=.34+.15*clamp(lead/62);rider(baseX,true);c.restore();
    if(lead>83){
      line([baseX,580,bikeX,580],ivory,3);
      for(let x of [baseX,bikeX])line([x,573,x,587],ivory,4);
    }
  }
  rider(bikeX,false);
  if(collected&&phase<3.65){
    let u=(phase-3)/.65;c.save();c.globalAlpha=1-u;
    for(let i=0;i<12;i++){
      let a=i*2.4,r=45+u*85;
      sparkle(flowerX+r*cos(a),396+r*sin(a),8+(1-u)*6,'#fffb9c');
    }
    c.restore();
  }
  const hud=turbo?'#7c3c1c':dark;
  box(24,24,268,step>1?103:65,21,hud,ivory,3);
  label(turbo?'24 km/h':'12 km/h',50,61,36,ivory,'left');
  for(let i=0;i<3;i++)line([217+i*16,50,228+i*16,61,217+i*16,72],turbo?'#ffe166':'#69eff0',5);
  if(step>1){
    box(48,91,217,12,6,'#ffffff45');
    box(48,91,turbo?217:108.5,12,6,turbo?'#ffdb46':'#63e1d1');
    if(turbo){
      box(324,27,337,60,26,'#ffe866',dark,3);
      label('Tailwind  '+(Math.ceil((5-phase)*10)/10).toFixed(1)+' s',493,59,30,dark);
    }
  }
  if(step===3&&collected){
    box(263,628,474,63,28,'#133448ee');
    dot(308,659,12,'#a3c1c9');label('Original pace',337,661,28,'#d3e1e6','left');
    dot(552,659,12,turbo?'#ffdb46':'#19f4db');label('Rider',582,661,28,ivory,'left');
  }

  ctx.restore();
}
