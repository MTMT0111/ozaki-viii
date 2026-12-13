// High altitude descent over a volcanic archipelago. Cloud liquid water content sampled in metres.
const vec3 sun=vec3(-.552,.418,.719);
float sat(float a){return clamp(a,0.,1.);}
float sq(float a){return a*a;}
float val3(vec3 p){
 vec3 i=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 vec2 v=textureLod(noiseTex,(i.xz+vec2(37.,17.)*i.y+f.xz+.5)/256.,0.).rg;
 return mix(v.x,v.y,f.y);
}
float val2(vec2 p){
 vec2 f=fract(p);
 return textureLod(noiseTex,(floor(p)+f*f*(3.-2.*f)+.5)/256.,0.).r;
}
const mat2 tw=mat2(.8,.6,-.6,.8);
float fb(vec2 p){
 float s=.48*val2(p);p=tw*p*2.1;s+=.252*val2(p);
 p=tw*p*2.09;s+=.134*val2(p);
 p=tw*p*2.06;s+=.079*val2(p);
 p=tw*p*2.1;s+=.042*val2(p);
 return s;
}
float fb3(vec3 p){
 float n=.53*val3(p);p.xz=tw*p.xz;n+=.28*val3(p*2.057);
 p.yz=tw*p.yz;n+=.13*val3(p*4.33);
 return n+.06*val3(p*8.62);
}
float cloud(vec3 p){
 float y=p.y;
 vec3 r=p*vec3(.0044,.0056,.0044);
 float n=val3(r*.301)-.5;
 float body=.48-abs(y-1262.)*.0052+2.86*n;
 // crest, a torn gap under the camera, lower banks of fair weather cumulus
 body+=.58*smoothstep(155.,395.,length(p.xz));
 vec2 a=p.xz-vec2(48.,-21.);
 body-=1.23*exp(-dot(a,a)/16400.);
 vec2 b=p.xz-vec2(-108.,172.);
 body=max(body,.922-abs(y-1231.)*.0039-dot(b,b)/17400.);
 vec2 c=p.xz-vec2(136.,135.);
 body=max(body,.913-abs(y-1069.)*.0064-dot(c,c)/13600.);
 float base=1.08-abs(y-661.)*.008+2.1*(val3(r*.233)-.57)-1.22*exp(-dot(p.xz,p.xz)/136000.);
 body=max(body,base);
 if(body<-.86)return body;
 vec3 u=r*2.01;
 float f=.605*val3(u);u.xz=tw*u.xz;u*=2.21;
 f+=.259*val3(u);
 u.xy=tw*u.xy;u*=2.23;
 f+=.13*val3(u);
 f+=.066*val3(u*2.09)+.031*val3(u*4.33);
 return body+1.9*(f-.589);
}
float shadowCloud(vec3 p){
 float b=0.;
 for(int i=0;i<4;i++){
  float r=7.*exp2(float(i)*1.47);
  b+=sat(cloud(p+sun*r))*r*.049;
 }
 return b;
}
vec3 air(vec3 d){
 float g=sat(dot(d,sun));
 vec3 c=mix(vec3(.904,.855,.791),vec3(.192,.392,.613),1.-exp(-max(.0,d.y+.065)*4.3));
 vec2 uv=d.xz/max(d.y+.27,.051);
 c=mix(c,vec3(.96,.956,.933),.54*smoothstep(.456,.736,fb(uv*vec2(2.4,4.6))));
 return c+vec3(1.,.794,.546)*(.39*pow(g,11.)+.86*pow(g,112.)+1.4*pow(g,3981.));
}
vec3 vapor(vec3 o,vec3 d,vec3 back,float t,vec2 uv){
 float g=sat(dot(d,sun));
 vec3 l=vec3(0.);
 float tr=1.;
 float dist=1.04+fract(52.982*fract(dot(uv*R.y,vec2(.06711,.00584))))*3.;
 for(int i=0;i<115;i++){
  vec3 p=o+d*dist;
  if(p.y<382.||p.y>1776.||dist>4350.||tr<.011)break;
  p.xz+=vec2(1.7,-3.8)*t;
  float f=cloud(p);
  float stepLen=2.22+dist*.026+min(46.,max(-f-.12,0.)*23.);
  if(f>0.){
   float den=sat(f);
   float optical=shadowCloud(p);
   float sunlit=exp(-optical*.94);
   float scatter=.30+.7*exp(-optical*.168);
   float edge=pow(g,23.);
   float hg=pow(g,5.)*.37+edge*.72;
   float up=smoothstep(1080.,1460.,p.y)+smoothstep(450.,842.,p.y)*(1.-smoothstep(872.,1000.,p.y));
   vec3 c=vec3(.252,.34,.458)*(.69+.26*up+.32*scatter);
   c+=vec3(1.,.857,.644)*(sunlit*(.375+hg)+scatter*.225);
   c+=vec3(.777,.861,1.)*max(.0,1.-den)*.056;
   c=mix(c,vec3(.948,.892,.841),1.-exp(-.000211*dist));
   float absorb=1.-exp(-stepLen*den*.112);
   l+=tr*absorb*c;
   tr*=1.-absorb;
  }
  dist+=stepLen;
 }
 return l+back*tr;
}
