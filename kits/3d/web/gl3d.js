// The 3D kit's WebGL 2 renderer. It uploads the meshes once and, each frame,
// the instances the core built; then it replays the core's draws. The buffer
// layout, the GL state of each pass and every uniform come from the core
// (crates/core/src/render3d.rs: layout() once, frame() each frame), so this
// file holds no number and names no pass.
//
// A renderer that takes every size from the core is Peter's pattern
// (GitHub ptonkle), from Mandible and Ape Race. This file was written fresh
// for the kit; the author's 3D games served only as a description of what it
// must do.

function compile(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    throw new Error(gl.getShaderInfoLog(shader));
  }
  return shader;
}

function program(gl, vert, frag) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vert));
  gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, frag));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
    throw new Error(gl.getProgramInfoLog(p));
  }
  return p;
}

// Points each attribute in `list` at the bound buffer, `start` bytes in.
function point(gl, prog, list, start) {
  for (const a of list) {
    const at = gl.getAttribLocation(prog, a.name);
    if (at < 0) continue;
    gl.enableVertexAttribArray(at);
    gl.vertexAttribIPointer(at, a.size, gl.INT, a.stride, start + a.offset);
    gl.vertexAttribDivisor(at, a.per_instance ? 1 : 0);
  }
}

// Is the browser drawing with its CPU? `names` comes from data/display.json;
// the core decides what follows (act "display.software").
export function softwareRenderer(canvas, names) {
  const gl = canvas.getContext("webgl2");
  const info = gl && gl.getExtension("WEBGL_debug_renderer_info");
  const name = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : "";
  return names.some((n) => name.includes(n));
}

// A renderer for `canvas`, or null when the browser has no WebGL 2 (the page
// then says so). `meshes` holds each mesh's vertex values (an Int32Array) in
// the core's mesh order. `onLost` and `onRestored` let the page tell the
// reader; after a restore the renderer rebuilds itself from what it was given.
export function renderer3d(canvas, layout, meshes, shaders, onLost, onRestored) {
  const gl = canvas.getContext("webgl2");
  if (!gl) return null;
  let prog, meshBuffers, instanceBuffer, places, lost;

  function build() {
    prog = program(gl, shaders.vert, shaders.frag);
    meshBuffers = meshes.map((values) => {
      const b = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, values, gl.STATIC_DRAW);
      return b;
    });
    instanceBuffer = gl.createBuffer();
    places = new Map();
    gl.bindVertexArray(gl.createVertexArray());
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    lost = false;
  }

  function place(name) {
    if (!places.has(name)) places.set(name, gl.getUniformLocation(prog, name));
    return places.get(name);
  }

  function enter(state) {
    if (state.blend) {
      gl.enable(gl.BLEND);
      gl.blendFunc(gl[state.blend[0]], gl[state.blend[1]]);
    } else {
      gl.disable(gl.BLEND);
    }
    gl.depthMask(state.depth_write);
    if (state.depth_test) gl.enable(gl.DEPTH_TEST);
    else gl.disable(gl.DEPTH_TEST);
    gl.cullFace(gl[state.cull]);
  }

  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    lost = true;
    if (onLost) onLost();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    build();
    if (onRestored) onRestored();
  });
  build();

  return {
    // The drawing buffer's size, in pixels, as the core decided it.
    size(width, height) {
      canvas.width = width;
      canvas.height = height;
      gl.viewport(0, 0, width, height);
    },
    // One frame: { uniforms, instances (Int32Array), draws (Uint32Array) }
    // and the clear colour as four numbers the shim translated.
    draw(frame, clear) {
      if (lost) return;
      gl.clearColor(...clear);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.useProgram(prog);
      for (const u of frame.uniforms) gl[u.call](place(u.name), u.values);
      gl.bindBuffer(gl.ARRAY_BUFFER, instanceBuffer);
      gl.bufferData(gl.ARRAY_BUFFER, frame.instances, gl.DYNAMIC_DRAW);
      const passUniform = place(layout.pass_uniform);
      for (let i = 0; i < frame.draws.length; i += layout.draw_values) {
        const [mesh, offset, count, pass] = frame.draws.subarray(i, i + layout.draw_values);
        enter(layout.passes[pass]);
        gl.uniform1i(passUniform, pass);
        gl.bindBuffer(gl.ARRAY_BUFFER, meshBuffers[mesh]);
        point(gl, prog, layout.mesh_attributes, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, instanceBuffer);
        point(gl, prog, layout.instance_attributes, offset);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, layout.vertex_counts[mesh], count);
      }
    },
  };
}
