
// Teahupo'o / first barrel. Units in metres. y up, z down the line.
uniform sampler2D physical,worldPos;
const float stPI=3.141592654;
float stSat(float f){return clamp(f,0.,1.);}
mat2 stRot(float f){return mat2(cos(f),sin(f),-sin(f),cos(f));}
float stN(vec2 p){
 vec2 i=floor(p),r=fract(p);r=r*r*(3.-2.*r);
 return textureLod(noiseTex,(i+r+.5)/256.,0.).r;
}
float stNo(vec3 p){
 vec3 i=floor(p),r=fract(p);r=r*r*(3.-2.*r);
 vec2 b=textureLod(noiseTex,(i.xz+vec2(37.,17.)*i.y+r.xz+.5)/256.,0.).rg;
 return mix(b.x,b.y,r.y);
}
const mat2 ST=mat2(1.82,1.0,-1.,1.82);
float stF(vec2 p){
 float x=.5*stN(p);p=ST*p+10.72;
 x+=.251*stN(p);p=ST*p+1.22;
 x+=.132*stN(p);p=ST*p+12.84;
 x+=.063*stN(p);p=ST*p+3.64;
 return x+.032*stN(p);
}
float stV(vec3 p){
 return .55*stNo(p)+.27*stNo(p*2.2+16.)+.13*stNo(p*4.7)+.065*stNo(p*10.+6.);
}
vec3 stSun=normalize(vec3(.183,.241,1.));
vec3 stWarm=vec3(1.,.808,.524);
float stCap(float z,float sec){
 float r=smoothstep(-.04,1.05,.14+.355*sec-.00846*z);
 float s=.534+3.49*r;
 return s+.127*sin(z*.27+sec*.32)+.129*sin(z*.14+1.26*sec)+.041*stN(vec2(z*1.337,sec));
}
vec2 stXY(float a){return vec2(-cos(a),sin(a));}
float stRadius(float z,float sec){return 13.78+1.313*sin(z*.062-sec*.73)+.637*cos(z*.104+sec*.61);}
vec3 stCfg(float z,float sec){
 float r=stRadius(z,sec);
 return vec3(1.319*sin(.084*z+1.09*sec),r*.975,r);
}
float stAngle(vec2 q){float a=atan(q.y,-q.x);if(a< -1.571)a+=6.283185;return a;}
// The peak pitches out in front of its base as the centre of the section unloads.
// Inverse, smooth, one-to-one mapping keeps the entire pressure face watertight.
vec2 stShape(vec3 p,vec3 cfg,float sec){
 vec2 q=p.xy-cfg.xy;
 float arch=smoothstep(.0,26.,p.y);
 float run=.097*p.z-.47*sec;
 float fold=(.88+.29*sin(run)+.15*sin(p.z*.235+sec*.742));
 // The crest grows down the line and the wind opens a larger pocket below it.
 q.x-=arch*(5.8*fold+1.4*sin(p.z*.079+.38*sec));
 q.x+=sin(arch*3.14)*1.05*fold;
 q.y+=arch*(.22*max(q.x,-8.)+.96*cos(.87*run+.31*sec));
 return q;
}
// Distorted rolling cross sea where the lip first contacts the trough
float stWash(vec3 p,vec3 cfg,float sec){
 float down=smoothstep(3.255,3.954,stCap(p.z,sec));
 float x=p.x-cfg.x-.772*cfg.z;
 float s=p.z*.66-sec*1.39;
 float radius=abs(x+.912*sin(s));
 float b=stNo(vec3(p.x*.56,p.z*.49,sec*3.31)+.54*stNo(p*1.883));
 float v=down*(1.-smoothstep(2.,13.8,radius));
 return v*(.253+1.026*b+.165*sin(s*.87-x*1.199-5.86*sec));
}
float stD(vec3 p,float sec,out float edge,out float height){
 vec3 cfg=stCfg(p.z,sec);
 vec2 q=stShape(p,cfg,sec);
 float c=stCap(p.z,sec);
 float a=stAngle(q);
 float r=cfg.z;
 // Break at top of the moving tube; lower arc merges tangent with the ocean.
 float thickness=1.18+.821*stN(vec2(p.z*.32,sec*.7));
 vec2 dir=stXY(c);
 vec2 endpoint=dir*(r+thickness);
 edge=length(q-endpoint)-thickness; height=q.y-endpoint.y;
 float shell=r-length(q);
 if(a>c)shell=edge;
 else if(q.y>0.||q.x>0.)shell=max(shell,length(q)-r-2.*thickness);
 float floorDist=p.y+.025*r;
 if(q.x>0.||p.y<-.4)shell=min(shell,floorDist);
 // Wide swell, crossed chop and spindrift eroding the lip
 float b=stNo(p*.284+vec3(.74,-1.376,.24)*sec);
 float h=(b-.5)*.386+(stNo(p*.108+vec3(-.323,.24,.043)*sec)-.5)*.762;
 float wave=sin(p.x*1.564+p.z*.242+sec*3.47+.66*b)+.65*sin(p.z*1.973-.77*p.x+sec*4.);
 float nearLip=1.-smoothstep(1.,7.,edge);
 vec3 w=p+sec*vec3(3.3,-.19,.6);
 float crinkle=stNo(1.27*w)+.41*stNo(3.39*w)-.705;
 if(p.y<4.3&&p.x>-2.8&&sec>2.12)
   shell-=stWash(p,cfg,sec)*(1.-smoothstep(2.64,4.3,p.y))*smoothstep(-2.8,.4,p.x);
 shell+=h*mix(.981,2.41,nearLip)+.069*wave+crinkle*mix(.118, .83,nearLip);
 return shell;
}
float stD(vec3 p,float sec){float e,h;return stD(p,sec,e,h);}
vec3 stCloud(vec3 d,float sec){
 float sun=stSat(dot(d,stSun));
 vec3 zen=mix(vec3(.839,.826,.758),vec3(.126,.268,.369),pow(stSat(d.y),.52));
 vec2 sky=d.xz/(.09+max(.0,d.y));
 float m=stF(1.64*sky+vec2(-2.2,9.1)+.031*sec);
 float n=stF(4.3*sky+.57*m);
 float sh=smoothstep(.32,.72,m+.136*n);
 float b=stF(1.64*sky+vec2(-2.22,9.022)+.031*sec);
 vec3 dark=mix(vec3(.154,.224,.292),vec3(.828,.839,.832),stSat(1.19-1.43*m+1.6*(b-m)));
 zen=mix(zen,dark,.94*sh*smoothstep(.0,.089,d.y));
 zen+=stWarm*(.32*pow(sun,9.)+.94*pow(sun,89.)+1.2*pow(sun,1103.)+3.*smoothstep(.99988,1.,sun));
 return zen;
}
vec3 stSky(vec3 d,float sec){
 vec3 c=stCloud(d,sec);
 float ang=atan(d.x,d.z);
 float x=ang+.06;
 float shore=smoothstep(.0,.3,x);
 for(int j=0;j<3;j++){
  float i=float(j);
  vec2 q=vec2(ang*3.54,13.4+26.*i);
  float v=stF(q)*.81+.19*stF(q*4.1);
  float h=(.101-.027*i)*pow(smoothstep(.23,.81,v),1.37)*shore;
  float m=stF(vec2(ang,d.y)*47.+71.*i);
  vec3 col=mix(vec3(.49,.626,.65),vec3(.174,.308,.327),.35*i)*(.85+.37*m);
  c=mix(c,col,smoothstep(h-.006,h+.001,-d.y+2.*h)*smoothstep(.003,.018,h));
 }
 return mix(vec3(.664,.755,.792),c,smoothstep(-.035,.06,d.y));
}
vec2 stSurfUV(vec3 p,float sec){
 vec3 w=stCfg(p.z,sec);
 vec2 q=stShape(p,w,sec);
 float a=stAngle(q);
 float dist=(a+1.5707963)*mix(w.z,13.78,smoothstep(.012,1.45,p.y));
 dist+=.23*(stN(vec2(.407*p.z,.354*dist-.31*sec))-.5)*smoothstep(1.,6.,p.y);
 if(q.x>0.&&q.y<-.619*w.z)dist=-q.x;
 // Independent cross flow shears the foam without changing the upper lip geometry.
 float wrap=smoothstep(-.4,4.2,p.y);
 float warp=.655*stN(vec2(dist*.143-.846*sec,p.z*.314-.209*sec))-.321;
 return vec2(dist-9.6*sec+warp,p.z-.71*sec+.174*sin(dist*.31-2.16*sec+p.z*.39)+.39*warp*wrap);
}
float stBump(vec2 u,float sec){
 vec2 c=u*vec2(1.39,3.12)+vec2(1.1,0.)*sec;
 return stN(c)*.47+.215*stN(c*2.59+sec*.37)+.138*stN(c*5.11)+.067*stN(c*11.7+sec*.82);
}
// Filament pattern in stretched, advected foam. Two closest seed distances
// estimate the diameter of the liquid film between air pockets.
float stNet(vec2 u){
 vec2 i=floor(u),f=fract(u);
 float a=9.,b=10.;
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
   vec2 k=vec2(x,y);
   vec2 d=k-f+.073+.854*textureLod(noiseTex,(i+k+.5)/256.,0.).rg;
   float z=dot(d,d);
   b=min(b,max(a,z));a=min(a,z);
 }
 return sqrt(b)-sqrt(a);
}
vec3 stShade(vec3 p,vec3 d,float dist,float sec,float edge){
 float eps=.0035+dist*.001;
 vec2 e=vec2(eps,0.);
 vec3 n=normalize(vec3(stD(p+e.xyy,sec)-stD(p-e.xyy,sec),stD(p+e.yxy,sec)-stD(p-e.yxy,sec),stD(p+e.yyx,sec)-stD(p-e.yyx,sec)));
 vec2 u=stSurfUV(p,sec);
 vec3 q=stCfg(p.z,sec);
 float c=stCap(p.z,sec);
 vec2 rad=normalize(stShape(p,q,sec));
 vec3 tangent=vec3(rad.y,-rad.x,0.);
 if(p.x>q.x&&p.y<q.z*.5)tangent=vec3(-1.,0.,0.);
 float b=stBump(u,sec);
 float rippleX=stBump(u+e.xy,sec)-b,rippleY=stBump(u+e.yx,sec)-b;
 n=normalize(n-(.044-.022*smoothstep(11.,54.,dist))*(rippleX*tangent+rippleY*vec3(0.,0.,1.))/eps);
 vec3 rd=reflect(d,n);
 float fres=.027+.83*pow(1.-stSat(-dot(n,d)),4.4);
 float trans=smoothstep(.0,1.,p.y/24.);
 float thin=stSat(trans+.11*pow(stSat(dot(stSun,d)),4.));
 vec2 shear=u*vec2(.19,.31)+.55*b;
 float whirl=stF(shear);
 vec2 nu=u+(.75*whirl+.23*b)*vec2(.511,1.);
 float fil=stF(nu*vec2(.322,2.59));
 float stream=stF(nu*vec2(.117,1.21)*1.72+.18*fil);
 float rays=stF(nu*vec2(.045,.23)*1.72+.126*fil+vec2(.053*sec,0.));
 float bulk=stF(u*vec2(.075,.119)+.473*whirl+vec2(.16*sec,.32));
 float veins=stF(nu*vec2(.16,4.1)-.35*fil+.7*bulk);
 float illum=stSat(.046+.602*thin+.24*(stream-.47)+.77*(rays-.5)+.28*(whirl-.5)+.194*(fil-.5)+.42*(bulk-.5));
 // Subsurface light from the thin translucent curtain, attenuated in deep troughs
 float lens=stN(nu*vec2(.18,.54)+.24*whirl+.206*sec);
 float glass=stF(vec2(u.x*.226,u.y*.162)+2.1*whirl+.19*sec);
 float curtains=stF(vec2(nu.x*.068,nu.y*.39)+.63*glass+.35*lens);
 float canopy=stSat(.52+.22*glass+.48*curtains+.29*sin(.28*p.z-.665*sec+1.3*glass));
 float scatter=stSat(.326+.926*thin+.271*(fil-.5)-.73*bulk+.21*(veins-.5));
 scatter*=canopy*(.68+.16*curtains);
 vec3 deep=vec3(.007,.035,.053);
 vec3 col=mix(deep,vec3(.015,.438,.465),illum*illum);
 col+=vec3(.34,.624,.647)*illum*illum*illum*(.07+.49*whirl);
 col+=vec3(.034,.112,.157)*(.02+.56*fil+.09*whirl);
 col+=vec3(.127,.532,.416)*scatter*scatter*(.54+.43*lens);
 col+=vec3(.161,.197,.157)*pow(stSat(dot(stSun,d)),4.)*scatter*scatter*(.37+.62*lens);
 col+=vec3(.112,.212,.169)*smoothstep(.501,.82,veins)*thin*thin*(.69+.34*lens);
 float reflSun=stSat(dot(rd,stSun));
 float reach=stSat(.393+1.39*rd.y+.37*rd.x-.25*smoothstep(1.3,3.4,c));
 vec3 env=mix(vec3(.014,.073,.115),vec3(.775,.87,.911),reach);
 float glint=.37*pow(reflSun,28.)+1.35*pow(reflSun,235.)+4.13*pow(reflSun,2412.);
 // Occluded reflections under the curl
 float hit=stD(p+rd*9.+n*.23,sec);
 env*=.569+.431*smoothstep(-1.,2.,hit);
 col=mix(col,env,fres)+stWarm*glint*(.24+.76*fres)*smoothstep(-.3,.9,hit);
 float froth=stSat(1.-edge/3.4);
 float boiling=stF(nu*vec2(2.,3.8));
 float bubbles=stN(nu*49.)-.5;
 float foamfield=.50*whirl+.22*fil+.28*stream+.21*(boiling-.5)+.06*bubbles;
 float shore=1.-smoothstep(.5,5.,p.y);
 vec2 film=u*vec2(.95,2.11)+vec2(.8*fil+.21*whirl,1.7*whirl+.59*stream)+.198*boiling;
 float width=stSat(.011+.011*dist);
 float lace=1.-smoothstep(.011,.07+.11*width,stNet(film*1.93));
 float etch=1.-smoothstep(.0,.103+.073*width,stNet(film*4.61+boiling));
 float network=lace*.76+etch*.47;
 float ribbon=smoothstep(.47,.639,foamfield+.018*shore);
 float foam=smoothstep(.608,.726,foamfield+.263*froth+.011*trans+.022*shore+.052*network);
 foam=stSat(foam+ribbon*network*.55*(1.-.75*width)+.147*smoothstep(.59,.83,veins+.111*foamfield-.061));
 foam+=.033*network*shore*(1.-width);
 // Cellular fronts bleed into each other as fresh water boils out at the base.
 float crash=stWash(p,q,sec)*shore;
 vec2 streak=vec2(.836*u.x,1.725*u.y)+1.112*vec2(whirl+.38*b,.8*boiling+fil-.36*stream);
 float oil=stF(streak*vec2(1.66,1.14)+vec2(0.,-.233*sec));
 float vortex=stF(streak*.33+vec2(-.233,.09)*sec+.569*oil);
 float cells=stNet(streak*vec2(.537,1.156)+vortex*.924+vec2(.198,.146)*oil);
 float lace2=1.-smoothstep(.012,.073+.051*width,cells);
 float fHead=smoothstep(.497,.767,.644*vortex+.309*oil+.126*shore+.244*crash+.067*froth);
 float wash=smoothstep(.587,.933,.751*vortex+.31*bulk+.311*crash+.481*froth+.082*lace2);
 float skin=smoothstep(.14,.51,vortex)*smoothstep(.33,.68,boiling+.16*crash);
 float lather=fHead*(.46*lace2+.396*network+.57*wash)+skin*.094*lace2;
 float effervescence=smoothstep(.564,.817,oil+.29*crash+.11*foamfield)*smoothstep(.37,.78,vortex+.21*skin);
 float dapple=1.-smoothstep(.019,.226,stNet(streak*vec2(4.212,6.741)+whirl+.066*boiling));
 lather+=.471*effervescence*dapple+.216*wash*dapple;
 foam=stSat(foam*.928+.096*network*skin+lather*(1.-.59*width)+.65*wash);
 float thread=smoothstep(.022,.16,oil-.429)*smoothstep(.681,.9,rays+.23*glass);
 col+=vec3(.092,.19,.173)*thread*thin;
 float sparks=pow(stSat(1.-abs(lens-.511)*3.4),3.);
 col+=vec3(.152,.36,.347)*sparks*(.53+.23*whirl)*smoothstep(.43,.704,stream)*scatter*.864;
 vec3 scum=mix(vec3(.183,.392,.413),vec3(.954,.989,1.),stSat(.21+.58*boiling+.31*n.y+.15*trans+.46*bubbles+.14*fil));
 float depthShine=1.-.194*smoothstep(.35,.864,oil+.27*wash);
 scum=mix(scum,vec3(.702,.849,.886)+.36*(oil-.5)+.207*bubbles,smoothstep(.017,.693,fHead+crash)*.482);
 col*=1.-.165*smoothstep(.61,.888,foam+.21*oil);
 col=mix(col,scum*depthShine,foam);
 col+=vec3(.168,.202,.191)*effervescence*(.239+.69*dapple);
 col+=vec3(.145,.226,.235)*fHead*pow(stSat(.5*b+.55*bubbles+.516*whirl+.415*oil),6.);
 col+=vec3(.117,.159,.138)*wash*skin;
 col+=vec3(.181,.184,.166)*pow(1.-stSat(cells/.137),2.)*fHead*stSat(.78+.43*bubbles);
 float haze=1.-exp(-.0124*dist);
 haze=mix(haze,1.,smoothstep(31.,162.,dist));
 return mix(col,vec3(.318,.517,.57)+.625*stWarm*pow(stSat(dot(stSun,d)),19.),haze);
}
// Close ballistic spray shards against the collapsing curtain and low troughs.
float stDrop(vec3 d,vec3 o,float sec){
 float f=0.;
 for(int i=0;i<4;i++){
  float k=float(i);
  float tick=sec*(.89+.115*k)+k*.747;
  float flick=floor(tick);
  float age=fract(tick);
  float z=1.232+1.825*k;
  float windY=(age-.48)*(age-.48)*3.9-.398;
  vec2 a=d.xy/max(.65,d.z);
  vec2 q=(a*vec2(1.,1.14)+vec2(1.85*age,windY))*(21.+k*8.7)+flick*37.;
  vec2 b=floor(q),g=fract(q);
  vec2 r=textureLod(noiseTex,(b+.5)/256.,0.).rg;
  vec2 c=g-.154-.692*r;
  c.y-=(age-.46)*1.54*c.x;
  c.x*=.47;
  float rs=length(c);
  float burst=stN(b*.125+vec2(k,0.));
  float chance=stN(b+63.);
  float broad=stSat(.22+sin(7.52*sec+2.*d.x+k)+.38*burst);
  float core=1.-smoothstep(.017,.098+.035*r.y,rs);
  float glint=1.-smoothstep(.011,.064,length(c-.022));
  f+=(.5*core+.88*glint)*smoothstep(.69,.99,chance+.32*(burst-.51))*sin(3.14159*age)*broad;
 }
 return f;
}
vec2 stMist(vec3 p,float edge,float ht,float sec){
 vec3 q=stCfg(p.z,sec);
 float c=stCap(p.z,sec);
 float rise=smoothstep(3.11,3.96,c);
 float low=length((p.xy-vec2(q.x+.79*q.z,.64))*vec2(.85,1.15));
 float de=min(edge,low+16.*(1.-rise)-1.35);
 float feathering=smoothstep(.43,1.96,c)*(1.-smoothstep(2.,3.6,c));
 de-=.72*feathering*smoothstep(-1.,2.7,ht);
 float spill=rise*smoothstep(1.26,5.6,ht);
 de-=spill*1.21;
 if(de>8.56)return vec2(0.);
 // Wind shear at the crest, falling clusters blown into the barrel.
 vec3 u=p+sec*vec3(.65,5.48,1.8);
 vec3 v=p+sec*vec3(3.62,-.84,1.57);
 float hit=stV(.7*u);
 float feather=stV(2.26*u+hit*.87);
 float dust=stV(9.13*v+hit+.99*feather);
 // The ceiling leaks into the fall line in alternating sheets, leaving cavities in the curtain.
 float bill=stV(p*vec3(.533,.19,.606)+sec*vec3(.054,1.43,-.665)+hit);
 float taper=stN(vec2(p.z*.493+.379*hit,sec*1.087));
 vec3 drift=p+vec3(.94*sec,.569*sec,1.78*sec);
 float pulse=stV(drift*.448+.47*hit);
 float rise2=rise*stSat((p.y-.17)*.647);
 float inner=low-1.4-2.64*pulse-(.48+.68*taper)*rise2;
 float roil=rise*smoothstep(-.61,2.1,-inner)*smoothstep(-.31,1.269,p.y);
 float voids=stSat(-.17+1.568*bill+.48*(dust-.63));
 float f=hit+.532*(feather-.5)+.402*(dust-.5);
 float wind=stV(v*vec3(.39,.71,1.81)+.534*hit+.102*feather);
 f+=.27*(wind-.5)+.39*(bill-.5)+.097*(pulse-.5);
 de+=.816*rise*(taper-.5)-.77*roil;
 de-=.91*feathering*(bill-.461);
 float density=stSat(.95-.35*de+2.36*(f-.46))+.13*stSat(.61-.125*de+1.92*(f-.5));
 float sun=stSat(.527+1.06*(hit-.5)+1.14*(feather-.5)+.62*(dust-.5)+.052*de);
 float heel=stSat(1.-.197*low)*rise;
 float billow=stSat(1.-.14*low)*rise*smoothstep(-.6,1.12,p.y);
 density+=billow*stSat((dust-.529)*4.7)*.718;
 density+=.28*heel+roil*stSat(2.71*feather-.828);
 density*=.56+.812*voids;
 float crestWash=smoothstep(-.35,1.6,p.y)*(1.-smoothstep(1.6,4.4,p.y))*rise;
 float heelSpread=stSat(1.-.094*low)*crestWash;
 float crossFlow=stV(.778*vec3(v.x,v.y*1.42,p.z-.31*sec)+.36*wind);
 float groundBurst=stSat(.551+1.364*(crossFlow-.5)+1.485*(feather-.5)+1.055*(dust-.45));
 density+=heelSpread*stSat((groundBurst-.358)*2.107)*1.047;
 density*=.774+.224*hit;
 float shade=stSat(.53*bill+.87*wind+.466*hit+.093*groundBurst);
 sun*=.684+.381*shade;
 sun-=.132*crestWash;
 sun+=.231*(dust-.49)+.117*(pulse-.49)-.118*roil;
 return vec2(density*.653*(1.-smoothstep(6.86,8.56,de)),sun-.132*heel);
}
// Backlit spindrift at three depths. Gravity bends each sheet as it enters the pocket.
float stSpindrift(vec3 d,vec3 eye,float sec){
 float mist=0.;
 for(int i=0;i<3;i++){
  float k=float(i);
  float u=sec*(.66+.084*k)+1.69*k;
  float r=1.9+3.36*k;
  vec3 v=d*r+eye;
  vec2 cell=vec2(v.x+.115*v.z+4.57*u,v.y-.337*v.x+4.4*sec);
  cell+=vec2(.37*stN(v.yz*.37),.274*stN(v.zx*.55));
  cell*=vec2(12.7,6.8);
  vec2 idx=floor(cell);
  vec2 g=textureLod(noiseTex,(idx+.5)/256.,0.).rg;
  vec2 q=fract(cell)-mix(vec2(.13),vec2(.87),g);
  float area=length(q*vec2(.85,1.17));
  float speck=1.-smoothstep(.018,.057+.032*g.x,area);
  float real=stN(idx+112.14);
  float cluster=stN(.15*idx+.08);
  mist+=speck*smoothstep(.85,.99,real+.17*(cluster-.5))*smoothstep(.29,.6,cluster);
 }
 return mist;
}
vec3 shot(vec2 uv,float t){
 float sec=t*6.;
 float z=97.*t;
 vec3 cfg=stCfg(z,sec);
 float x=8.9-16.1*smoothstep(.01,.65,t)+5.2*smoothstep(.76,.99,t);
 float ride=cfg.y-sqrt(max(.01,cfg.z*cfg.z-min(0.,x)*min(0.,x)));
 vec3 o=vec3(x+cfg.x,ride+1.573+.123*sin(sec*7.5)+.052*cos(sec*12.2),z);
 float yaw=-1.13+1.34*smoothstep(.05,.57,t)+.074*sin(6.*t);
 float pitch=.395+.294*sin(5.91*t+.04)+.036*smoothstep(.74,1.,t)+.026*sin(18.*t);
 float roll=-.084+.211*sin(8.5*t-.65)+.019*sin(24.*t);
 vec3 d=normalize(vec3(stRot(roll)*uv,.572));
 d.yz=stRot(-pitch)*d.yz;d.xz=stRot(-yaw)*d.xz;
 vec2 st=gl_FragCoord.xy/R;
 vec4 hit=textureLod(worldPos,st,0.);
 vec4 plate=textureLod(physical,st,0.);
 float limit=hit.w>.5?distance(hit.xyz,o):262.;
 float s=.24,edge,height;
 float spray=0.;vec3 hue=vec3(0.);
 vec3 p;
 for(int i=0;i<230;i++){
  p=o+s*d;
  float h=stD(p,sec,edge,height);
  if(s>limit||p.y>43.||spray>.997)break;
  float stepLen=max(.128,abs(h)*.584);
  if(edge<12.2||(p.x>-5.2&&sec>2.53&&p.y<14.2&&s<91.)){
   stepLen=min(stepLen,.323+.0073*s);
   vec2 m=stMist(p,edge,height,sec);
   float opac=(1.-exp(-stepLen*m.x))*(1.-spray);
   hue+=opac*mix(vec3(.071,.199,.243),vec3(1.032,1.068,1.092),stSat(m.y));
   spray+=opac;
  }
  s+=stepLen;
 }
 vec3 col;
 if(hit.w<.5) col=stSky(d,sec);
 else {
  p=hit.xyz;
  stD(p,sec,edge,height);
  s=limit;
  vec3 caustics=stShade(p,d,s,sec,edge);
  vec3 water=plate.rgb*vec3(.78,.861,.913);
  col=mix(caustics,water,plate.a*(.26+.12*smoothstep(4.,19.,s)));
  col+=.285*max(plate.rgb-.67,vec3(0.))*plate.a;
 }
 // Backlit aerosols near the puncture of the tube
 float g=pow(stSat(dot(d,stSun)),18.);
 vec3 atm=vec3(.45,.532,.559)+stWarm*g*.632;
 col=mix(col,atm,.741*smoothstep(43.,135.,s)*(1.-smoothstep(.016,.32,d.y)));
 col=col*(1.-spray)+hue*(.93+.291*g);
 if(sec>2.65){
   float sprayGate=smoothstep(2.65,3.8,sec)*smoothstep(-.513,.552,d.x-.18*d.y);
   col=mix(col,vec3(1.29,1.231,1.109),.847*sprayGate*stSpindrift(d,o,sec));
 }
 float pock=smoothstep(.29,.857,d.x+.17-.451*d.y);
 float right=smoothstep(3.341,4.37,sec)*pock;
 float early=smoothstep(.108,.694,-d.y)*(1.-smoothstep(.39,1.536,sec));
 float veil=stDrop(d,o,sec)*(.769*right+.268*early);
 col=mix(col,vec3(1.231,1.276,1.291),stSat(veil));
 float gust=smoothstep(3.66,4.03,sec)*(1.-smoothstep(4.303,4.76,sec))+.863*smoothstep(5.11,5.41,sec);
 float back=stSat(.657*smoothstep(.11,.48,d.x)+.544*smoothstep(.015,.55,-d.y));
 float tail=stDrop(normalize(vec3(d.x+.21,d.y-.088,d.z)),o,sec+.681);
 col=mix(col,vec3(1.396,1.325,1.267),stSat(.864*back*gust*tail));
 col+=vec3(1.,.928,.836)*.118*pow(stSat(dot(d,stSun)),87.)*mix(.23,1.,smoothstep(24.,88.,s));
 return col;
}
