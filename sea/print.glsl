uniform sampler2D plate;
float rand2(vec2 p){
 vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 p3+=dot(p3,p3.yzx+33.33);
 return fract((p3.x+p3.y)*p3.z);
}
void main(){
 vec2 u=gl_FragCoord.xy/R;
 vec2 o=(u-.5)*2.;
 float r2=dot(o,o);
 // glass, emulsion, halation
 vec2 d=o*r2*.43/R;
 vec3 a=vec3(textureLod(plate,u-d,0.).r,textureLod(plate,u,0.).g,textureLod(plate,u+d,0.).b);
 vec3 s=textureLod(plate,u,1.3).rgb;
 vec3 m=textureLod(plate,u,3.2).rgb;
 vec3 l=textureLod(plate,u,5.9).rgb;
 a+=.142*(a-s)+.046*(a-m);
 a+=max(m-.54,vec3(0))*.06+max(l-.5,vec3(0))*vec3(.105,.083,.052);
 a=mix(a,l,.016);
 vec3 c=sqrt(max(a,vec3(.00025)));
 c=mix(vec3(dot(c,vec3(.255,.669,.076))),c,1.039);
 c=c*(1.075-.046*r2-.014*r2*r2)-.035;
 c=mix(c,.773+.227*(1.-exp(-max(c-.773,0.)/.227)),step(.773,c));
 c=max(c,.0)+vec3(.008,.011,.018)*exp(-c*6.);
 float grain=(rand2(gl_FragCoord.xy+fract(T*364.7)*787.)+rand2(gl_FragCoord.yx+fract(T*872.1)*257.)-1.);
 c+=grain*(.008+.012*c.g*(1.-c.g));
 resultPixel=vec4(c,1.);
}
