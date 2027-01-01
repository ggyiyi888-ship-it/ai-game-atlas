// Rear and front contact points determine the chassis. All body parts share one frame.
function draw(ctx, step, t, action) {
  const c=ctx, s=Math.max(0,t%8), begin=action==null ? .55 : action;
  const moving=step>=2, elapsed=moving&&begin>=0?Math.max(0,s-begin):0;
  const {sin,cos,atan2,hypot,PI}=Math, R=56, span=290;
  const track=elapsed<.6 ? elapsed*elapsed*240 : 288*(elapsed-.3);
  const ink='#132735',gold='#ffcf48',white='#fff8dd',orange='#f37722',sage='#2f7270';
  const h=x=>moving?495+57*sin(x/212-.85)+16*sin(x/98-.10):504;
  const slope=x=>moving?57/212*cos(x/212-.85)+16/98*cos(x/98-.10):0;
  // A wheel's center is one radius up the local surface normal.
  function wheelAt(x) {
    const m=slope(x),r=R/hypot(1,m);
    return {x:x+r*m,y:h(x)-r,contact:x};
  }
  function axles(x){
    const a=wheelAt(x);let lo=x,hi=x+span+R*2;
    for(let j=0;j<23;j++){
      const m=(lo+hi)/2,b=wheelAt(m);
      if(hypot(b.x-a.x,b.y-a.y)<span)lo=m;else hi=m
    }
    return [a,wheelAt((lo+hi)/2)]
  }
  const [a,b]=axles(track),[a0,b0]=axles(0);
  const angle=atan2(b.y-a.y,b.x-a.x);
  const mid=(a.x+b.x)/2, yMid=(a.y+b.y)/2, view=mid-500;
  // Integrate arc length, then correct for the wheel center's normal offset.
  function spin(from,to){
    const n=Math.max(1,Math.ceil((to-from)/8)), dx=(to-from)/n;
    let arc=0;
    for(let k=0;k<n;k++)arc+=dx*hypot(1,slope(from+(k+.5)*dx));
    return arc/R+Math.atan(slope(to))-Math.atan(slope(from))
  }
  function path(d,fill,line,width=3){
    const p=new Path2D(d);
    if(fill){c.fillStyle=fill;c.fill(p)}
    if(line){c.strokeStyle=line;c.lineWidth=width;c.stroke(p)}
  }
  function rect(x,y,w,h,r,col,line,size=3){
    c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=col;c.fill();
    if(line){c.lineWidth=size;c.strokeStyle=line;c.stroke()}
  }
  function dot(x,y,r,col,line,w=3){
    c.beginPath();c.arc(x,y,r,0,PI*2);c.fillStyle=col;c.fill();
    if(line){c.lineWidth=w;c.strokeStyle=line;c.stroke()}
  }
  function label(str,x,y,size,color=ink,align='left'){
    c.font='bold '+size+'px "Segoe UI", sans-serif';c.textAlign=align;
    c.textBaseline='middle';c.fillStyle=color;c.fillText(str,x,y)
  }
  function grad(a,b,...cols){
    const g=c.createLinearGradient(0,a,0,b);
    cols.forEach((v,i)=>g.addColorStop(i/(cols.length-1),v));return g
  }
  function pine(x,y,k,shade){
    c.save();c.translate(x,y);c.scale(k,k);
    rect(-6,-66,12,70,3,'#425550');
    path('M-42 -26 L-22 -63 H-33 L-15 -95 H-23 L0 -146 L23 -95 H15 L33 -63 H22 L42 -26Z',shade);
    path('M0 -146 L-1 -26 H42 L22 -63 H33 L15 -95 H23Z','#122e402d');c.restore()
  }
  function wheel(x,turn){
    c.save();c.translate(x,0);c.rotate(turn);
    dot(0,0,R-2,'#233949',ink,4);
    dot(0,0,45,'#1a2734','#3b4b50',3);
    for(let i=0;i<18;i++){
      c.rotate(PI/9);rect(-4,-54,8,4,1,'#405663')
    }
    dot(0,0,32,'#354e59','#f7e9c6',6);
    for(let i=0;i<6;i++){
      c.rotate(PI/3);path('M-5 -7 L-3 -29 H4 L6 -7Z',white)
    }
    dot(0,-39,4,gold);dot(0,0,13,'#f8e2b1',ink,3);dot(0,0,6,orange);c.restore()
  }
  c.save();c.lineJoin='round';c.lineCap='round';
  c.fillStyle=grad(0,470,'#77cdda','#a6dfdd','#fff0b9');c.fillRect(0,0,1000,720);
  dot(815-.02*track,157,73,'#ffe598');dot(815-.02*track,157,58,'#fff6cd');
  for(let k=0;k<4;k++){
    let x=((k*378+136-.13*track+1500)%1500)-146,y=104+31*(k%3);
    c.save();c.translate(x,y);
    path('M-32 8 Q-33 -14 -9 -15 C-7 -52 45 -49 51 -21 Q88 -28 96 8Z','#ffffe2b8');c.restore()
  }
  for(let i=-1;i<6;i++){
    const x=(i*313+88)-track*.12;
    c.save();c.translate(x,177+46*sin(i*7));
    path('M-232 233 L-96 81 L-63 70 L0 0 L91 97 L128 119 L242 233Z','#76b5b9');
    path('M0 0 L91 97 L128 119 L242 233 H45 L16 88Z','#539ba5');
    path('M-67 74 L0 0 L73 78 L37 62 L21 69 L-4 43 L-26 68Z','#e5f5e7');c.restore()
  }
  for(let j=0;j<2;j++){
    c.beginPath();c.moveTo(-5,720);
    for(let x=-5;x<1010;x+=6)c.lineTo(x,318+j*68+44*sin((x+track*(.20+.16*j))/145+j*2));
    c.lineTo(1010,720);c.fillStyle=j?'#75ad68':'#48958b';c.fill()
  }
  for(let i=-1;i<24;i++){
    const j=i+Math.floor(track*.41/81),x=j*81-track*.41,y=407+18*sin(j*5);
    pine(x,y,.75+.31*sin(1.72*j),j%2?'#347b68':'#418960')
  }
  c.fillStyle=grad(417,719,'#cddb72','#77ab4d','#45784a');c.beginPath();c.moveTo(0,720);
  for(let x=0;x<=1004;x+=4)c.lineTo(x,h(x+view)-65);
  c.lineTo(1002,720);c.fill();
  for(let j=-3;j<11;j++){
    const index=j+Math.floor(view/203),x=index*203-view;
    pine(x,h(view+x)-17,.85+.14*cos(index),'#215e58')
  }
  // The road is sampled at the same world coordinates as the tire solver.
  function road(y1,y2,color){
    c.beginPath();
    for(let x=-4;x<=1004;x+=4)c.lineTo(x,h(x+view)+y1);
    for(let x=1004;x>=-4;x-=4)c.lineTo(x,h(x+view)+y2);
    c.closePath();c.fillStyle=color;c.fill()
  }
  road(0,108,'#1e3542');road(37,93,'#2f4954');road(0,8,white);road(93,99,'#abc1a6');
  for(let i=-2;i<11;i++){
    const x=i*122-(view%122);
    path('M'+x+' '+(h(view+x)+59)+' L'+(x+52)+' '+(h(view+x+52)+59),null,'#f9d87f',7);
    for(let j=0;j<4;j++){
      const xf=x+j*31,y=h(xf+view)+122+12*sin(j*4);
      path('M'+xf+' '+y+' l-4 -7 m4 7 l5 -10',null,'#e7ed7d',3)
    }
  }
  c.save();c.translate(500,yMid);c.rotate(angle);
  rect(-227,-38,455,52,16,ink);
  // A little orange utility truck. Windows and the bed are separate geometric pieces.
  path('M-243 -93 H-21 V-146 Q-21 -162 -4 -162 H93 Q116 -162 129 -134 L153 -87 L219 -78 Q244 -76 244 -51 V-7 H-243Z',grad(-155,-4,'#ffb133','#ff8325','#e85320'),ink,6);
  rect(-248,-101,221,17,5,'#ffbb3c',ink,5);
  path('M-4 -144 H90 Q103 -144 110 -130 L133 -87 H-4Z','#1a4c64',ink,5);
  path('M11 -139 H53 L22 -93 H1 V-125 M72 -139 H91 L60 -93 H43Z','#8fdae2');
  path('M69 -141 V-88 M-16 -86 V-15 H111 V-86',null,ink,4);
  rect(0,-77,32,8,4,ink);rect(125,-108,23,30,7,'#263e4a',ink);
  rect(220,-64,26,22,5,'#fff6c6',ink,4);rect(-246,-72,15,28,4,'#ce3221',ink);
  rect(-255,-24,39,23,5,'#8eabb1',ink,4);rect(214,-22,42,21,6,'#8eabb1',ink,4);
  for(let i=0;i<3;i++)rect(-212+i*54,-74,44,9,4,'#e5581d');
  for(let i=0;i<3;i++)path('M'+(18+17*i)+' -30 l14 -25 h10 l-14 25Z',white);
  // Rigid rack and five crossbars. These are all children of the chassis transform.
  for(const x of [-175,82]){rect(x,-176,14,x<0?77:17,3,'#456372',ink,4);rect(x-8,-177,30,9,3,ink)}
  rect(-226,-213,385,11,4,'#d4e9e9',ink,4);
  for(let i=0;i<5;i++){
    const x=-196+75*i;path('M'+x+' -201 l16 24',null,ink,15);path('M'+x+' -201 l16 24',null,'#c8e0dc',8)
  }
  rect(-207,-181,385,11,4,'#f0faf5',ink,4);
  for(const x of [-208,162])rect(x,-183,15,15,3,ink);
  for(const x of [-145,145]){
    path('M'+(x-67)+' 4 a67 67 0 0 1 134 0Z',ink);
    path('M'+(x-64)+' -1 a64 64 0 0 1 128 0',null,'#ffba42',8)
  }
  wheel(-145,spin(a0.contact,a.contact));wheel(145,spin(b0.contact,b.contact));c.restore();
  label(moving?'Rolling over hills':'One rigid frame',36,52,40);
  if(!moving){
    path('M465 171 V211',null,ink,3);dot(465,223,5,ink);
    rect(371,115,188,56,28,ink);label('5 rungs',465,143,30,white,'center');
    path('M355 526 V547 H645 V526',null,white,3);
    rect(386,522,228,52,26,ink);label('290 px apart',500,547,28,white,'center')
  }else{
    rect(756,24,214,60,30,ink);
    const degrees=-angle*180/PI;
    label('Tilt  '+(degrees>.05?'+':'')+degrees.toFixed(1)+'°',863,54,29,white,'center');
    if(begin<0){rect(335,606,330,65,32,ink);label('Tap to drive',500,638,34,white,'center')}
    else{
      for(const p of [a,b])dot(p.contact-view,h(p.contact),7,gold,ink,2)
    }
  }
  c.restore()
}
