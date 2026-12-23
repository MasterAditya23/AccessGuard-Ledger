import { useRef } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";

const TYPE_STYLE = {
  user: { color: "#38bdf8", x: -3 },
  group: { color: "#a78bfa", x: 0 },
  resource: { color: "#f87171", x: 3 },
};

const LABELS = {
  "user:1": "rahul",
  "group:1": "Engineering",
  "group:2": "Dev Team",
  "resource:1": "Financial Records",
};

function typeOf(id) {
  if (id.startsWith("user")) return "user";
  if (id.startsWith("group")) return "group";
  return "resource";
}

function buildScene(findings) {
  const ids = [...new Set(findings.flatMap((f) => f.path))];
  const byType = { user: [], group: [], resource: [] };
  ids.forEach((id) => byType[typeOf(id)].push(id));

  const nodes = {};
  Object.keys(byType).forEach((t) => {
    const list = byType[t];
    list.forEach((id, i) => {
      nodes[id] = {
        type: t,
        label: LABELS[id] ?? id,
        position: [TYPE_STYLE[t].x, (i - (list.length - 1) / 2) * 1.6, 0],
      };
    });
  });

  const edges = [];
  findings.forEach((f) => {
    for (let i = 0; i < f.path.length - 1; i++) {
      edges.push([f.path[i], f.path[i + 1]]);
    }
  });
  return { nodes, edges };
}

function Node({ node }) {
  const style = TYPE_STYLE[node.type];
  return (
    <group position={node.position}>
      <mesh>
        <sphereGeometry args={[0.28, 32, 32]} />
        <meshStandardMaterial color={style.color} emissive={style.color} emissiveIntensity={0.35} />
      </mesh>
      <Html center position={[0, 0.5, 0]}>
        <div className="node-label">{node.label}</div>
      </Html>
    </group>
  );
}

function Scene({ findings }) {
  const { nodes, edges } = buildScene(findings);
  return (
    <>
      {Object.entries(nodes).map(([id, node]) => (
        <Node key={id} node={node} />
      ))}
      {edges.map(([a, b], i) => (
        <Line key={i} points={[nodes[a].position, nodes[b].position]} color="#ef4444" lineWidth={3} />
      ))}
    </>
  );
}

export default function AccessMap3D({ findings }) {
  if (!findings.length) {
    return <div className="empty">No risky paths to display.</div>;
  }
  return (
    <div className="map-box">
      <Canvas camera={{ position: [0, 0, 9], fov: 50 }}>
        <ambientLight intensity={0.6} />
        <pointLight position={[5, 5, 5]} intensity={1.2} />
        <Scene findings={findings} />
        <OrbitControls autoRotate autoRotateSpeed={0.8} enableZoom={false} />
      </Canvas>
    </div>
  );
}

