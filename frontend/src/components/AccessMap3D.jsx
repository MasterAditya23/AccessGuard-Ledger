import { Suspense, useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";
import { label } from "../labels";

const COLOR = { user: "#44403c", group: "#a8a29e", resource: "#e11d48" };
const RISK = "#e11d48";
const BASE = "#d6d3d1";

function kindOf(id) {
  const kind = id.split(":")[0];
  return COLOR[kind] ? kind : "group";
}

function layout(findings) {
  const ids = [];
  findings.forEach((f) =>
    f.path.forEach((id) => {
      if (!ids.includes(id)) ids.push(id);
    })
  );
  const span = 9;
  const step = ids.length > 1 ? span / (ids.length - 1) : 0;
  return ids.map((id, i) => ({
    id,
    index: i,
    kind: kindOf(id),
    label: label(id),
    x: -span / 2 + i * step,
  }));
}

function Node({ node }) {
  const size = node.kind === "resource" ? 0.42 : 0.3;
  const above = node.index % 2 === 0;
  return (
    <group position={[node.x, 0, 0]}>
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
  const xOf = Object.fromEntries(nodes.map((n) => [n.id, n.x]));
  const pos = (id) => [xOf[id] ?? 0, 0, 0];

  useFrame(({ clock }) => {
    if (group.current) group.current.rotation.y = Math.sin(clock.elapsedTime * 0.35) * 0.16;
  });

  const chain = nodes.slice(1).map((n, i) => [nodes[i].id, n.id]);
  const risky = findings.flatMap((f) => f.path.slice(1).map((id, i) => [f.path[i], id]));

  return (
    <group ref={group}>
      {chain.map(([a, b]) => (
        <Line key={`c-${a}-${b}`} points={[pos(a), pos(b)]} color={BASE} lineWidth={1.5} />
      ))}
      {risky.map(([a, b], i) => (
        <Line key={`r-${i}`} points={[pos(a), pos(b)]} color={RISK} lineWidth={3} />
      ))}
      {nodes.map((n) => (
        <Node key={n.id} node={n} />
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
      <Canvas camera={{ position: [0, 0, 10], fov: 42 }} dpr={[1, 2]} gl={{ alpha: true }}>
        <ambientLight intensity={0.8} />
        <directionalLight position={[3, 5, 4]} intensity={1} />
        <Suspense fallback={null}>
          <Scene findings={findings} />
        </Suspense>
        <OrbitControls
          enablePan={false}
          enableZoom={false}
          minPolarAngle={Math.PI / 2.4}
          maxPolarAngle={Math.PI / 1.7}
        />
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
