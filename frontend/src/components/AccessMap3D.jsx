import { Suspense, useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";

const COLOR = { user: "#44403c", group: "#a8a29e", resource: "#e11d48" };
const RISK = "#e11d48";
const BASE = "#d6d3d1";

function layout(findings) {
  const nodes = [];
  const seen = new Set();
  findings.forEach((f) => {
    f.path.forEach((id, j) => {
      if (seen.has(id)) return;
      seen.add(id);
      const kind = j === 0 ? "user" : j === f.path.length - 1 ? "resource" : "group";
      nodes.push({ id, kind, label: f.path_names[j] });
    });
  });
  return nodes;
}

function Node({ node, x, index }) {
  const size = node.kind === "resource" ? 0.42 : 0.3;
  const above = index % 2 === 0;
  return (
    <group position={[x, 0, 0]}>
      <mesh>
        <sphereGeometry args={[size, 48, 48]} />
        <meshStandardMaterial color={COLOR[node.kind]} metalness={0.2} roughness={0.3} />
      </mesh>
      <mesh>
        <ringGeometry args={[size + 0.12, size + 0.15, 64]} />
        <meshBasicMaterial color="#ffffff" transparent opacity={0.6} />
      </mesh>
      <Html center position={[0, above ? size + 0.7 : -(size + 0.7), 0]}>
        <div className={`node-tag ${node.kind === "resource" ? "risk" : ""}`}>{node.label}</div>
      </Html>
    </group>
  );
}

function Scene({ findings }) {
  const nodes = useMemo(() => layout(findings), [findings]);
  const group = useRef();
  const span = 10;
  const step = nodes.length > 1 ? span / (nodes.length - 1) : 0;
  const xOf = {};
  nodes.forEach((n, i) => {
    xOf[n.id] = -span / 2 + i * step;
  });
  const pos = (id) => [xOf[id] ?? 0, 0, 0];

  useFrame(({ clock }) => {
    if (group.current) group.current.rotation.y = Math.sin(clock.elapsedTime * 0.35) * 0.16;
  });

  const risky = findings.flatMap((f) => f.path.slice(1).map((id, i) => [f.path[i], id]));

  return (
    <group ref={group}>
      {risky.map(([a, b], i) => (
        <Line key={`r-${i}`} points={[pos(a), pos(b)]} color={RISK} lineWidth={3} />
      ))}
      {nodes.map((n, i) => (
        <Node key={n.id} node={n} x={xOf[n.id]} index={i} />
      ))}
    </group>
  );
}

export default function AccessMap3D({ findings }) {
  if (!findings.length) {
    return <div className="empty">No risky paths to display.</div>;
  }
  return (
    <div className="map">
      <Canvas camera={{ position: [0, 0, 11], fov: 42 }} dpr={[1, 2]} gl={{ alpha: true }}>
        <ambientLight intensity={0.8} />
        <directionalLight position={[3, 5, 4]} intensity={1} />
        <Suspense fallback={null}>
          <Scene findings={findings} />
        </Suspense>
        <OrbitControls enablePan={false} enableZoom={false} minPolarAngle={Math.PI / 2.4} maxPolarAngle={Math.PI / 1.7} />
      </Canvas>
      <div className="map-legend">
        <span><i className="dot" style={{ background: COLOR.user }} />User</span>
        <span><i className="dot" style={{ background: COLOR.group }} />Group</span>
        <span><i className="dot" style={{ background: COLOR.resource }} />Resource</span>
        <span><i className="dot" style={{ background: RISK }} />Risky path</span>
      </div>
    </div>
  );
}
