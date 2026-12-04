#version 300 es
// Passes (the core says which, crates/core/src/render3d.rs): 0 solid and
// lit, 1 the outline in ink, 2 see-through with the opacity in the colour.
// Styles in the colour's fourth value: 0 lit, 1 glow (unlit).
// Every number arrives from the core as a whole number over uOne.
precision highp float;
precision highp int;
in vec3 vNormal;
in vec4 vColor;
uniform int uOne;
uniform int uPass;
uniform ivec3 uLightDir;
uniform ivec3 uLight;
uniform ivec3 uAmbient;
uniform ivec3 uInk;
out vec4 outColor;
void main() {
  float q = 1.0 / float(uOne);
  if (uPass > 1) {
    outColor = vColor;
    return;
  }
  if (uPass == 1) {
    outColor = vec4(vec3(uInk) * q, 1.0);
    return;
  }
  if (vColor.a > 1.0 - q) {
    outColor = vec4(vColor.rgb, 1.0);
    return;
  }
  float d = max(dot(normalize(vNormal), vec3(uLightDir) * q), 0.0);
  outColor = vec4(vColor.rgb * (vec3(uAmbient) * q + vec3(uLight) * q * d), 1.0);
}
