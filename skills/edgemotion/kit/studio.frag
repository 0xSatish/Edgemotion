#version 330
uniform sampler2D decal;
uniform vec3 paint, white;
uniform float time, satin, seam, cutout;
in vec3 n,p;
in vec2 st;
out vec4 frag;
float box(float x,float k) { return exp(-abs(x)*k); }
void main(){
    vec3 N=normalize(n), V=normalize(vec3(0.,0.,15.)-p), R=reflect(-V,N);
    float edge=pow(1.-max(0.,dot(V,N)),3.);
    float key=dot(N,normalize(vec3(-.66,.87,.82)));
    vec2 d=R.xy+p.xy*.045;
    float strip=box(d.x+.65-.25*d.y,9.)+.62*box(d.y-.79,24.)+.94*box(d.x-.85,21.)+.58*box(d.y+.65,28.);
    float card=box(d.x+.32*d.y+time,5.);
    float amb=.31+.39*max(key,0.)+.31*max(N.z,0.)+.043*p.y;
    float reflection=strip*.49+.32*edge+.28*card+.024*max(0.,N.y);
    vec4 ink=texture(decal,st);
    if(cutout>.5 && ink.a<.5) discard;
    vec3 color=mix(paint*amb,ink.rgb,ink.a*smoothstep(.78,.95,abs(N.z)+.27));
    color+=white*reflection*satin*(1.-ink.a*.8);
    color*=1.-seam*(1.-smoothstep(.003,.006,abs(st.y-.5)))*.83;
    frag=vec4(color,1.);
}
