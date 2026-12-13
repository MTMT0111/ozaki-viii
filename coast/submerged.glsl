// Underwater optical pass
float sat(float a) {return clamp(a,0.,1.);}
float sq(float a){return a*a;}
vec2 sample2(vec2 p){return textureLod(noiseTex,(p+.5)/256.,0.).rg;}
float n(vec2 p){return sample2(p).x;}
float ns3(vec3 p){
    vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    vec2 a=sample2(i.xy+vec2(37,17)*i.z+f.xy);
    return mix(a.x,a.y,f.z);
}
const mat2 mx=mat2(1.86,1.,-1.,1.86);
float fb(vec2 p) {
    float a=.528*n(p);
    p=mx*p;a+=.261*n(p);
    p=mx*p;a+=.138*n(p);
    p=mx*p;a+=.067*n(p);
    return a+.033*n(mx*p);
}
float vol(vec3 p){
    float a=.541*ns3(p);
    p=p.zxy*2.19;a+=.264*ns3(p);
    p=p.zxy*2.13;a+=.135*ns3(p);
    return a+.067*ns3(p.zxy*2.36);
}
mat2 turn(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
// Underwater. The sun is refracted towards the normal. Project its caustics
// through the swimming volume, accumulating single scattering to the eye.
vec3 below(vec2 uv,float et) {
    float depth=.075+6.54*(1.-exp(-3.86*et))+.68*et;
    vec3 o=vec3(0.,-depth,.89*et);
    float pitch=.13+.574*(1.-exp(-2.59*et));
    float roll=-.19+.56*exp(-3.12*et);
    vec3 d=normalize(vec3(turn(roll)*uv,.683));
    d.yz=turn(-pitch)*d.yz;
    vec3 L=normalize(vec3(.174,.765,.631));
    float limit=min(depth/max(.01,d.y),38.);
    vec3 atten=vec3(.178,.099,.067);
    vec3 trans=exp(-atten*limit);
    vec3 background=vec3(.011,.087,.241)*(.66+.75*d.y);
    vec2 q=(o+d*limit).xz;
    vec2 advection=sample2(q*1.56+vec2(-et,et))-.5;
    float swell=fb(q*.61+.36*advection-.411*et);
    vec2 rip=sample2(q*3.28+advection*1.43+vec2(.59,-.15)*et)-.5;
    vec2 micro=sample2(q*10.9+.86*rip+.39*advection+1.21*et)-.5;
    vec2 flow=advection*.77+rip*.52+micro*.29;
    vec3 N=normalize(vec3(flow.x,-1.,flow.y));
    float sun=sat(dot(d,L));
    float cosA=sat(dot(-N,d));
    float window=smoothstep(.638,.712,cosA);

    vec3 through=mix(vec3(.031,.168,.57),vec3(.92,1.3,1.19),swell);
    float streak=fb(q*vec2(1.,2.6)+3.7*flow+et*.71);
    through*=.23+1.78*smoothstep(.29,.73,streak);
    through+=vec3(3.4,2.7,1.78)*pow(sat(dot(normalize(d-.32*(N+vec3(0.,1.,0.))),L)),47.);
    vec3 ceiling=mix(vec3(.008,.052,.168)*(.1+2.17*streak),through,window);
    vec3 c=background*(1.-trans)+ceiling*trans*smoothstep(.16,.61,d.y);
    float ds=limit/32.;
    vec2 base=o.xz-o.y*L.xz/L.y;
    vec2 slope=d.xz-d.y*L.xz/L.y;
    float shaft=0.;
    for(int j=0;j<32;j++){
        float dist=ds*(float(j)+.41);
        vec2 coords=base+slope*dist;
        vec2 bends=sample2(coords*.41+et*.19)-.5;
        float opening=n(coords*.494-.17*et+bends*.42);
        float blade=n(coords*1.16+bends*1.11+et*.28);
        float lace=n(coords*4.07+bends*.79-et*.41);
        float beams=smoothstep(.553,.716,.49*opening+.37*blade+.14*lace);
        shaft+=beams*beams*exp(-.126*dist)*ds;
    }
    vec3 scatter=vec3(.125,.371,.862)*(.39+.61*pow(sun,6.));
    c+=scatter*(shaft*.241+.084*pow(sun,2.));
    float rift=fb(normalize(slope+vec2(.000001))*12.+vec2(.21,.11)*et);
    c+=vec3(.457,.937,1.)*(.29*smoothstep(.23,.82,rift)+.071*rift)*pow(sun,3.7);
    c+=vec3(.89,1.,.867)*(.72*pow(sun,167.)+.15*pow(sun,8.));
    // Rising ribbons of air: independent parallax for every layer.
    for(int i=0;i<14;i++) {
        float j=float(i);
        float z=5.57*exp(-j*.194);
        float dist=z/max(.01,d.z);
        if(dist>=limit)continue;
        float rate=(8.+mod(j*37.,16.));
        vec2 spot=((o+d*dist).xy-vec2(.17*sin(j+.49*et),et*(.56+.13*sin(j))))*rate;
        spot.x+=.26*sin(.28*spot.y+2.*et+j);
        vec2 id=floor(spot);
        vec2 roll=sample2(id+j*53.);
        vec2 center=vec2(.33)+.34*sample2(id.yx+90.+j*23.);
        vec2 s=fract(spot)-center;
        float size=.029+.177*pow(roll.y,3.);
        float shade=1.-smoothstep(.0,.751,et);
        float mask=smoothstep(.692-.53*shade,.894-.58*shade,roll.x);
        vec2 b=s*vec2(1.,1.11+.18*cos(roll.y*30.+5.*et))/size;
        float rr=dot(b,b);
        float bw=clamp(.0023*rate*dist/size,.061,1.7);
        float air=mask*(1.-smoothstep(1.-bw,1.+bw,rr));
        float stripe=.26+.89*pow(sat(rr),3.)+.62*exp(-abs(rr-.677)*14.);
        float hot=exp(-31.*dot(b-vec2(-.28,.54),b-vec2(-.28,.54)));
        vec3 bubble=vec3(.65,.83,1.)*(stripe*(.55+.46*b.y)+hot*1.54);
        c=mix(c,bubble,air*(.72-.35*smoothstep(1.,5.,dist)));
    }
    float churn=vol(d*4.+o*.74+vec3(.29,-1.3,.75)*et);
    float froth=vol(d*13.+o*2.34+vec3(.61,-3.,1.24)*et);
    float spray=vol(d*54.+o*4.33+vec3(.53,-6.12,2.47)*et);
    float density=sat(.57+1.79*(churn-.49)+1.49*(froth-.5)+.84*(spray-.5));
    float wake=exp(-et*3.69);
    c=mix(c,vec3(.67,.825,1.)*(.64+.77*density),sat(wake*(.32+1.92*density)));
    c*=.68+.33*smoothstep(-.31,.75,d.y);
    return c;
}
