#version 330
uniform vec2 R;
uniform float T;
in vec3 position;
out vec3 pos;
mat2 rot(float f){return mat2(cos(f),sin(f),-sin(f),cos(f));}
void main(){
 float sec=T*6.;
 float z=97.*T;
 float r=13.78+1.313*sin(z*.062-sec*.73)+.637*cos(z*.104+sec*.61);
 float x=8.9-16.1*smoothstep(.01,.65,T)+5.2*smoothstep(.76,.99,T);
 float ride=.975*r-sqrt(max(.01,r*r-min(0.,x)*min(0.,x)));
 vec3 o=vec3(x+1.319*sin(.084*z+1.09*sec),ride+1.573+.123*sin(sec*7.5)+.052*cos(sec*12.2),z);
 float yaw=-1.13+1.34*smoothstep(.05,.57,T)+.074*sin(6.*T);
 float pitch=.395+.294*sin(5.91*T+.04)+.036*smoothstep(.74,1.,T)+.026*sin(18.*T);
 float roll=-.084+.211*sin(8.5*T-.65)+.019*sin(24.*T);
 pos=position.xzy;
 vec3 v=pos-o;
 v.xz=rot(yaw)*v.xz;v.yz=rot(pitch)*v.yz;v.xy=rot(-roll)*v.xy;
 gl_Position=vec4(v.x*1.144*R.y/R.x,v.y*1.144,v.z*1.0001-.05,v.z);
}
