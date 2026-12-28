#version 330
in vec3 xyz, normal;
in vec2 uv;
uniform mat4 pose;
uniform vec3 camera;
uniform float curl;
out vec3 n, p;
out vec2 st;
void main(){
    vec3 v=xyz, nn=normal;
    float a=max(0.,-v.y-.6);
    v.z+=curl*a*a;
    nn.y+=2.*a*curl*nn.z;
    p=(pose*vec4(v,1.)).xyz;
    n=normalize(transpose(inverse(mat3(pose)))*nn);
    st=uv;
    float w=1.-p.z/15.;
    gl_Position=vec4(p.xy*camera.z*vec2(.5625,1.)+camera.xy*w,-p.z*.08,w);
}
