import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { drag, focus, listenHost, ready, type Sprite } from "./host";
import still from "../orb.png";
import firefly from "../companion.png";

export function Orb() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = ref.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(220, 180, false);
    node.appendChild(renderer.domElement);
    const scene = new THREE.Scene(),
      camera = new THREE.PerspectiveCamera(34, 220 / 180, 0.1, 100);
    camera.position.z = 9;
    const body = new THREE.Group();
    scene.add(body);
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.69, 48, 32),
      new THREE.ShaderMaterial({
        vertexShader: `varying vec3 n; void main(){ n=normalMatrix*normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
        fragmentShader: `varying vec3 n; void main(){float r=length(normalize(n).xy);gl_FragColor=vec4(mix(vec3(1.),vec3(.42,.82,1.),smoothstep(.28,1.18,r)),1.);}`,
      }),
    );
    body.add(ball);
    const glow = document.createElement("canvas");
    glow.width = glow.height = 128;
    const ctx = glow.getContext("2d")!,
      gradient = ctx.createRadialGradient(64, 64, 10, 64, 64, 64);
    gradient.addColorStop(0, "#e3ffff");
    gradient.addColorStop(0.32, "#65d5ffba");
    gradient.addColorStop(1, "#3cbafa00");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 128, 128);
    const texture = new THREE.CanvasTexture(glow);
    texture.colorSpace = THREE.SRGBColorSpace;
    const aura = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthWrite: false }));
    aura.scale.setScalar(3.4);
    aura.position.z = -0.08;
    body.add(aura);
    const fans = [-1, 1].map((side) => {
      const wing = new THREE.Group();
      wing.position.x = side * 0.43;
      wing.scale.x = side;
      body.add(wing);
      for (let j = 0; j < 5; j++) {
        const shape = new THREE.Shape();
        const w = 2.21 - j * 0.21;
        shape.moveTo(0, 0);
        shape.bezierCurveTo(0.5, 0.42, w * 0.75, 0.59, w, 0.24);
        shape.bezierCurveTo(w * 0.72, -0.11, 0.4, -0.18, 0, 0);
        const leaf = new THREE.Mesh(
          new THREE.ShapeGeometry(shape),
          new THREE.MeshBasicMaterial({
            color: 0xc9f1ff,
            transparent: true,
            opacity: 0.54,
            side: THREE.DoubleSide,
            depthWrite: false,
          }),
        );
        leaf.rotation.z = 0.42 - j * 0.31;
        leaf.position.z = -0.15 - j * 0.04;
        const edge = new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(shape.getPoints(30)),
          new THREE.LineBasicMaterial({ color: 0xf0ffff, transparent: true, opacity: 0.93 }),
        );
        leaf.add(edge);
        wing.add(leaf);
      }
      return wing;
    });
    const dust = Array.from({ length: 19 }, () => {
      const star = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthWrite: false }));
      scene.add(star);
      return star;
    });
    let frame = 0,
      last = -100;
    function paint(now: number) {
      frame = requestAnimationFrame(paint);
      if (now - last < 32 || !node.offsetWidth) return;
      last = now;
      const t = now * 0.001;
      body.position.y = 0.23 + Math.sin(2.2 * t) * 0.15;
      body.rotation.y = 0.15 * Math.sin(t * 1.6);
      fans.forEach((fan, i) => {
        fan.rotation.y = (i ? 1 : -1) * (0.39 + 0.36 * Math.sin(4 * t));
        fan.rotation.z = (i ? 1 : -1) * (0.15 + 0.24 * Math.cos(4 * t));
      });
      dust.forEach((s, i) => {
        const f = (i * 0.618 + t * 0.46) % 1;
        s.position.set(0.83 * Math.sin(i * 33 + t + f), -0.38 - 2 * f, 0);
        s.scale.setScalar(0.05 + 0.14 * Math.sin(i) ** 2);
        s.material.opacity = Math.sin(f * Math.PI);
      });
      renderer.render(scene, camera);
    }
    paint(0);
    return () => {
      cancelAnimationFrame(frame);
      scene.traverse((o) => {
        if (o instanceof THREE.Mesh || o instanceof THREE.Line || o instanceof THREE.Sprite) {
          o.geometry.dispose();
          o.material.dispose();
        }
      });
      texture.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);
  return (
    <div className="orb" ref={ref}>
      <img alt="" src={still} />
    </div>
  );
}

export function Companion() {
  const [state, set] = useState<Sprite>({
    floating: false,
    style: "planet",
    tips: false,
    count: 0,
    label: "",
  });
  const [tip, show] = useState(false);
  const origin = useRef([0, 0]);
  useEffect(() => {
    window.receive = set;
    void listenHost();
    if (location.protocol === "file:") void ready.then(() => focus("sync"));
  }, []);
  useEffect(() => {
    if (!state.tips || !state.floating || state.label) {
      show(false);
      return;
    }
    let hide = 0;
    function notify() {
      show(true);
      hide = window.setTimeout(() => show(false), 6000);
    }
    const timer = setTimeout(notify, 6000),
      repeat = setInterval(notify, 1200000);
    return () => {
      clearTimeout(timer);
      clearInterval(repeat);
      clearTimeout(hide);
    };
  }, [state.tips, state.floating, state.label]);
  return (
    <div
      className="sprite"
      onPointerDown={(e) => {
        origin.current = [e.screenX, e.screenY];
      }}
      onPointerMove={(e) => {
        if (e.buttons === 1 && Math.hypot(e.screenX - origin.current[0], e.screenY - origin.current[1]) > 5)
          drag();
      }}
      onClick={(e) => {
        if (Math.hypot(e.screenX - origin.current[0], e.screenY - origin.current[1]) < 6) void focus("tasks");
      }}
      onContextMenu={(e) => {
        e.preventDefault();
        void focus("settings");
      }}
    >
      {tip && <span>Hey, listen! · {state.count} open to-dos</span>}
      {state.floating &&
        (state.style === "planet" ? (
          <Orb />
        ) : state.style === "firefly" ? (
          <div className="fly" style={{ backgroundImage: `url(${firefly})` }} />
        ) : (
          <img src={still} alt="Navi" />
        ))}
      {state.label && <b>{state.label}</b>}
    </div>
  );
}
