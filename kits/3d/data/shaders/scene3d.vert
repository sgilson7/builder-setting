#version 300 es
// One shape: a mesh vertex placed by the instance's three scaled axes and
// translation (iA, iB, iC, translation in .w), coloured by iD (rgb, and in .w
// the style, or for a see-through shape its opacity). Every value arrives as
// the core's whole number (Q16); uOne turns it into a number. The eye is
// taken from the translation while both are still whole numbers, so a shape
// far from the origin lands exactly (camera-relative drawing).
// After the author's zoombinipizza scene.vert.
precision highp float;
precision highp int;
in ivec3 aPos;
in ivec3 aNormal;
in ivec4 iA;
in ivec4 iB;
in ivec4 iC;
in ivec4 iD;
uniform int uOne;
uniform ivec4 uVP0;
uniform ivec4 uVP1;
uniform ivec4 uVP2;
uniform ivec4 uVP3;
uniform ivec3 uEye;
uniform int uPass;
// the outline: least width, growth per metre of the shape, greatest width
uniform ivec3 uInkSize;
out vec3 vNormal;
out vec4 vColor;
void main() {
  float q = 1.0 / float(uOne);
  mat4 vp = mat4(vec4(uVP0) * q, vec4(uVP1) * q, vec4(uVP2) * q, vec4(uVP3) * q);
  vec3 a = vec3(iA.xyz) * q;
  vec3 b = vec3(iB.xyz) * q;
  vec3 c = vec3(iC.xyz) * q;
  vec3 t = vec3(ivec3(iA.w, iB.w, iC.w) - uEye) * q;
  vec3 p = vec3(aPos) * q;
  vec3 n = vec3(aNormal) * q;
  vec3 size = vec3(length(a), length(b), length(c));
  if (uPass == 1) {
    // the inverted hull: each axis grown by the line's width on both sides
    vec3 ink = vec3(uInkSize) * q;
    float big = max(size.x, max(size.y, size.z));
    float w = clamp(ink.x + big * ink.y, ink.x, ink.z);
    p *= (size + w + w) / max(size, vec3(q));
  }
  vec3 world = a * p.x + b * p.y + c * p.z + t;
  vNormal = a * (n.x / max(dot(a, a), q)) + b * (n.y / max(dot(b, b), q)) + c * (n.z / max(dot(c, c), q));
  vColor = vec4(iD) * q;
  gl_Position = vp * vec4(world, 1.0);
}
