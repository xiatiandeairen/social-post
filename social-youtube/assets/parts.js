// Building blocks for film.js. Everything is a function of the second t, so any frame can be drawn alone.
// TL, TOTAL and TAKES come from cut.py.
const $=i=>document.getElementById(i),cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),io=x=>{x=cl(x);return x*x*(3-2*x)},mix=(a,b,k)=>a+(b-a)*k;
const pop=x=>{x=cl(x);return x>=1?1:1+Math.pow(2,-9*x)*Math.sin((x*9-.75)*2.1)*-1};
// Seconds at which the line with this id starts and ends.
const at=id=>TL.find(l=>l.id==id)??(()=>{throw new Error(`no line has the id ${id}`)})(),A=id=>at(id).a,Z=id=>at(id).b;
// k goes 0 to 1: fade in an element, let it jump in, draw a path. 'inherit' and not 'visible', or it shows through other scenes.
const op=(i,k)=>{$(i).style.opacity=cl(k)},scale=(i,k)=>{$(i).style.transform=`scale(${pop(k)})`;$(i).style.visibility=k>0?'inherit':'hidden'};
const line=(p,k)=>{const n=p.getTotalLength();p.style.strokeDasharray=n;p.style.strokeDashoffset=n*(1-cl(k));p.style.visibility=k>0?'inherit':'hidden'};

// A real recording (record.py) fed to a real terminal emulator. Returns f(s): show the take up to its second s.
// It only runs forward: within a scene s must not go back.
function player(el,take,size=30){const t=new Terminal({cols:take.cols,rows:take.rows,fontSize:size,fontFamily:'Menlo',cursorBlink:false,theme:{background:'#1a1b1e',foreground:'#e6e6e6',red:'#ff6b6b',green:'#5cc46b'}});
t.open($(el));let i=0;return upto=>{let s='';while(i<take.events.length&&take.events[i][0]<=upto)s+=take.events[i++][1];return s?new Promise(r=>t.write(s,r)):null}}

// A hand-drawn red ring around (x, y).
const ring=(x,y,color='#f0384b')=>`<path class=ring fill=none stroke=${color} stroke-width=8 stroke-linecap=round d="M${x-30} ${y-105} C${x-230} ${y-110} ${x-250} ${y+130} ${x-110} ${y+180} C${x+40} ${y+225} ${x+240} ${y+190} ${x+245} ${y+50} C${x+248} ${y-90} ${x+90} ${y-125} ${x-75} ${y-92}"/>`;

// The flow chart the film keeps coming back to. nodes: [name, what it does, x, y, colour]; arrows: svg path strings.
// Returns f(t, stops): stops [[node number, second], ...] moves the camera there and rings the node.
function flow(svg,{title='',nodes,arrows}){
$(svg).innerHTML=`<defs><marker id=h viewBox="0 0 10 10" refX=8 refY=5 markerWidth=7 markerHeight=7 orient=auto><path d="M0 0 L10 5 L0 10 z" fill="#8b8f98"/></marker></defs><g class=cam><text x=960 y=130 text-anchor=middle font-size=56 font-family=Menlo fill=#c4b5fd>${title}</text>`
+arrows.map(d=>`<path d="${d}" fill=none stroke=#8b8f98 stroke-width=5 marker-end="url(#h)"/>`).join('')
+nodes.map(([n,s,x,y,c])=>`<circle cx=${x} cy=${y} r=64 fill=#121212 stroke=${c} stroke-width=6 /><circle cx=${x} cy=${y} r=20 fill=${c} /><text x=${x} y=${y+112} text-anchor=middle font-family=Menlo font-size=36 fill=${c}>${n}</text><text x=${x} y=${y+152} text-anchor=middle font-family=Menlo font-size=23 fill=#a3a8b3>${s}</text>`).join('')
+nodes.map(n=>ring(n[2],n[3])).join('')+'</g>';
const rings=[...$(svg).querySelectorAll('.ring')],cam=$(svg).querySelector('.cam');
return(t,stops)=>{let x=960,y=540,s=1;for(const[i,at]of stops){const n=nodes[i],k=io((t-at)/.8);x=mix(x,n[2],k);y=mix(y,n[3]+30,k);s=mix(s,1.5,k)}
x=cl(x,960/s,1920-960/s);y=cl(y,540/s,1080-540/s);cam.setAttribute('transform',`translate(${960-x*s} ${540-y*s}) scale(${s})`);
rings.forEach((r,j)=>{const q=stops.find(l=>l[0]==j);line(r,q?(t-q[1]-.35)/.6:0)})}}

// A slice of a real screenshot, to move on its own: y, h, cw in the picture's own units (its width counts as `of`), shown w wide.
const strip=(img,w,y,h,cw,of=720)=>{const k=w/of,e=document.createElement('i');Object.assign(e.style,{top:y*k+'px',width:(cw??of)*k+'px',height:h*k+'px',backgroundImage:`url(${img})`,backgroundSize:w+'px auto',backgroundPosition:`0 ${-y*k}px`});return e};

// scenes: [element id, start second, f(t), options]. The last one that has started is shown; an id may come back.
// Nothing stands still: a scene moves in slowly. options.push false turns it off; options.push(t, element) replaces it.
function play(scenes){window.draw=async t=>{let c=0;scenes.forEach((s,i)=>{if(t>=s[1])c=i});const[id,from,f,o={}]=scenes[c],el=$(id),end=scenes[c+1]?.[1]??TOTAL;
for(const i of new Set(scenes.map(s=>s[0])))$(i).style.visibility=i==id?'visible':'hidden';
const w=f(t);
if(typeof o.push=='function')o.push(t,el);else if(o.push!==false){el.style.transformOrigin='46% 45%';el.style.transform=`scale(${1+.045*(t-from)/(end-from)})`}
if(w){await w;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}return 1}}
