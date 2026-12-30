// Boisko 3D (Gabinet) – scena three.js przez @react-three/fiber (zgoda autora 27.12.2026).
// Pokazuje te same dane co boisko 2D: zawodnik na pozycji, punkty (ocena × przydatność), kolor oceny.
// Można obracać myszką (przeciąganie); najechanie unosi zawodnika; kliknięcie → onSelect (wybór zawodnika).
// Wygląd „stadion nocą”: ciemna murawa w pasy, cztery reflektory, bandy LED, świecące dyski zawodników.
// Żadnych obliczeń modelu – tylko wyświetlanie wyniku z API (pozycje na murawie z formationLayout.js).
import { useMemo, useRef, useState } from "react";
import { AdditiveBlending, Vector3 } from "three";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Line, OrbitControls } from "@react-three/drei";
import { FORMATION_SPOTS } from "../utils/formationLayout.js";
import { roleShort } from "../utils/roles.js";

// Boisko 105 × 68 m w skali 1 jednostka = 10 m (oś x: od własnej bramki, oś z: szerokość)
const LENGTH = 10.5;
const WIDTH = 6.8;
const LINE_COLOR = "#e9f5ef";
// Kolor oceny jak w całej aplikacji: 75+ zielony, 60–74 złoty, poniżej 60 czerwony
const ratingHex = (value) => (value >= 75 ? "#2bd4bd" : value >= 60 ? "#f2d49b" : "#ff5a6e");

function spotTo3D(formationName, slotNumber) {
  const spots = FORMATION_SPOTS[formationName] || FORMATION_SPOTS["4-3-3"];
  const [length, width] = spots[slotNumber - 1] || [50, 50];
  return [(length / 100 - 0.5) * LENGTH, 0, (width / 100 - 0.5) * WIDTH];
}

// Prostokąt z linii (pole karne, pole bramkowe, obrys boiska)
function Rectangle({ x1, x2, z1, z2 }) {
  return <Line points={[[x1, 0.011, z1], [x2, 0.011, z1], [x2, 0.011, z2], [x1, 0.011, z2], [x1, 0.011, z1]]}
               color={LINE_COLOR} lineWidth={1.6} transparent opacity={0.85} />;
}

function Circle({ x = 0, radius, from = 0, to = Math.PI * 2 }) {
  const points = useMemo(() => Array.from({ length: 49 }, (_, index) => {
    const angle = from + ((to - from) * index) / 48;
    return [x + Math.cos(angle) * radius, 0.011, Math.sin(angle) * radius];
  }), [x, radius, from, to]);
  return <Line points={points} color={LINE_COLOR} lineWidth={1.6} transparent opacity={0.85} />;
}

function Goal({ side }) {
  const x = side * (LENGTH / 2 + 0.12);
  const posts = [[x, 0.12, -0.366], [x, 0.12, 0.366]];
  return (
    <group>
      {posts.map((position) => (
        <mesh key={position[2]} position={position} castShadow><boxGeometry args={[0.04, 0.24, 0.04]} /><meshStandardMaterial color="#ffffff" /></mesh>
      ))}
      <mesh position={[x, 0.24, 0]} castShadow><boxGeometry args={[0.04, 0.04, 0.77]} /><meshStandardMaterial color="#ffffff" /></mesh>
      <mesh position={[x + side * 0.12, 0.12, 0]}><boxGeometry args={[0.22, 0.24, 0.73]} />
        <meshStandardMaterial color="#ffffff" transparent opacity={0.12} /></mesh>
    </group>
  );
}

// Bandy reklamowe LED wzdłuż linii bocznych i za bramkami – ciemne z cienkim świecącym paskiem
function AdBoards() {
  const boards = [
    { position: [0, 0.09, -WIDTH / 2 - 0.75], size: [LENGTH, 0.18, 0.05] },
    { position: [0, 0.09, WIDTH / 2 + 0.75], size: [LENGTH, 0.18, 0.05] },
    { position: [-LENGTH / 2 - 0.9, 0.09, 0], size: [0.05, 0.18, WIDTH * 0.7] },
    { position: [LENGTH / 2 + 0.9, 0.09, 0], size: [0.05, 0.18, WIDTH * 0.7] },
  ];
  return boards.map(({ position, size }, index) => (
    <group key={index} position={position}>
      <mesh><boxGeometry args={size} /><meshStandardMaterial color="#0a1418" roughness={0.4} metalness={0.3} /></mesh>
      <mesh position={[0, 0.03, 0]}>
        <boxGeometry args={[size[0] * 1.002, 0.035, size[2] * 1.2]} />
        <meshBasicMaterial color={index % 2 ? "#ff6a4d" : "#2bd4bd"} transparent opacity={0.85} toneMapped={false} />
      </mesh>
    </group>
  ));
}

function Turf() {
  const stripes = 12;
  return (
    <group>
      {/* otoczenie boiska */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]} receiveShadow>
        <planeGeometry args={[LENGTH + 3.4, WIDTH + 3]} /><meshStandardMaterial color="#0c2419" roughness={1} />
      </mesh>
      {/* pasy koszonej trawy */}
      {Array.from({ length: stripes }, (_, index) => (
        <mesh key={index} rotation={[-Math.PI / 2, 0, 0]} receiveShadow
              position={[-LENGTH / 2 + (LENGTH / stripes) * (index + 0.5), 0, 0]}>
          <planeGeometry args={[LENGTH / stripes, WIDTH]} />
          <meshStandardMaterial color={index % 2 ? "#23663f" : "#1e5a37"} roughness={0.95} />
        </mesh>
      ))}
      <Rectangle x1={-LENGTH / 2} x2={LENGTH / 2} z1={-WIDTH / 2} z2={WIDTH / 2} />
      <AdBoards />
      <Line points={[[0, 0.011, -WIDTH / 2], [0, 0.011, WIDTH / 2]]} color={LINE_COLOR} lineWidth={1.6} transparent opacity={0.85} />
      <Circle radius={0.915} />
      {[-1, 1].map((side) => (
        <group key={side}>
          <Rectangle x1={side * LENGTH / 2} x2={side * (LENGTH / 2 - 1.65)} z1={-2.016} z2={2.016} />
          <Rectangle x1={side * LENGTH / 2} x2={side * (LENGTH / 2 - 0.55)} z1={-0.916} z2={0.916} />
          <Circle x={side * (LENGTH / 2 - 1.1)} radius={0.915}
                  from={side > 0 ? Math.PI - 0.93 : -0.93} to={side > 0 ? Math.PI + 0.93 : 0.93} />
          <Goal side={side} />
        </group>
      ))}
    </group>
  );
}

function PlayerToken({ slot, position, hovered, selected, onHover, onSelect, registerAnchor }) {
  const group = useRef();
  const halo = useRef();
  const player = slot.player;
  const score = player ? player.score : 0;
  const color = player ? ratingHex(score) : "#9db3ae";
  const active = hovered || selected;
  // płynne uniesienie po najechaniu i delikatne „oddychanie” poświaty wybranego zawodnika
  useFrame((state, delta) => {
    if (group.current) {
      const target = active ? 0.32 : 0;
      group.current.position.y += (target - group.current.position.y) * Math.min(1, delta * 10);
    }
    if (halo.current) {
      const pulse = selected ? 0.42 + Math.sin(state.clock.elapsedTime * 3) * 0.12 : hovered ? 0.4 : 0.16;
      halo.current.material.opacity += (pulse - halo.current.material.opacity) * Math.min(1, delta * 8);
    }
  });
  return (
    <group position={position}>
      {/* poświata na murawie (dodawanie światła – wygląda jak blask) */}
      <mesh ref={halo} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.013, 0]}>
        <circleGeometry args={[selected ? 0.55 : 0.4, 48]} />
        <meshBasicMaterial color={color} transparent opacity={0.16} blending={AdditiveBlending} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.014, 0]}>
        <ringGeometry args={selected ? [0.3, 0.36, 64] : [0.27, 0.3, 64]} />
        <meshBasicMaterial color={selected ? "#ffffff" : color} transparent opacity={active ? 1 : 0.8} toneMapped={false} />
      </mesh>
      <group ref={(node) => { group.current = node; registerAnchor(slot.slot_number, node); }}>
        <mesh position={[0, 0.07, 0]} castShadow
              onPointerOver={(event) => { event.stopPropagation(); onHover(slot.slot_number); }}
              onPointerOut={() => onHover(null)}
              onClick={(event) => { event.stopPropagation(); onSelect?.(slot); }}>
          <cylinderGeometry args={[0.22, 0.24, 0.14, 48]} />
          <meshStandardMaterial color={player ? "#0a1619" : "#1f2f31"} metalness={0.6} roughness={0.25}
                                emissive={color} emissiveIntensity={active ? 0.25 : 0.06} />
        </mesh>
        {/* świecąca obręcz na wierzchu dysku */}
        <mesh position={[0, 0.142, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.15, 0.21, 48]} />
          <meshBasicMaterial color={color} toneMapped={false} />
        </mesh>
      </group>
    </group>
  );
}

// Podpisy zawodników jako zwykłe elementy HTML nad sceną: w każdej klatce rzutujemy pozycję zawodnika
// z 3D na ekran i przesuwamy podpis (bez ponownego renderowania Reacta – płynnie przy obracaniu).
function LabelTracker({ anchors, labels }) {
  const { camera, size } = useThree();
  const point = useMemo(() => new Vector3(), []);
  useFrame(() => {
    for (const [slotNumber, anchor] of Object.entries(anchors.current)) {
      const label = labels.current[slotNumber];
      if (!anchor || !label) continue;
      anchor.getWorldPosition(point);
      point.y += 0.2;
      point.project(camera);
      const x = (point.x * 0.5 + 0.5) * size.width;
      const y = (-point.y * 0.5 + 0.5) * size.height;
      const scale = Math.max(0.75, Math.min(1.25, 1.15 - point.z * 0.1));
      label.style.transform = `translate(-50%, -100%) translate(${x}px, ${y}px) scale(${scale})`;
      label.style.visibility = point.z < 1 ? "visible" : "hidden";
    }
  });
  return null;
}

function surname(fullName) {
  const parts = fullName.split(" ");
  return parts.length > 1 ? parts.slice(1).join(" ") : fullName;
}

// selectedSlot – wybrany zawodnik (podświetlony); badges – numer pozycji → { leader, noBackup } (z danych backendu)
export default function Pitch3D({ formationName, lineup, onSelect, selectedSlot = null, badges = {} }) {
  const [hoveredSlot, setHoveredSlot] = useState(null);
  const anchors = useRef({});   // numer pozycji → obiekt 3D zawodnika (do rzutowania podpisu)
  const labels = useRef({});    // numer pozycji → element HTML podpisu
  const registerAnchor = (slotNumber, node) => { anchors.current[slotNumber] = node; };
  const controls = useRef();   // sterowanie kamerą – przycisk „Widok z ławki” wraca do ustawienia startowego
  return (
    <div className="pitch3d" role="img"
         aria-label={`Boisko 3D – ${formationName}: ${lineup.map((slot) => `${roleShort(slot.slot_role)} ${slot.player?.full_name || "wolne"}`).join(", ")}`}
         style={{ cursor: hoveredSlot ? "pointer" : "grab" }}>
      {/* kamera zza własnej bramki (jak trener z ławki); atak w głąb ekranu */}
      <Canvas shadows dpr={[1, 2]} camera={{ position: [0, 8.6, 9.9], fov: 42 }}>
        <color attach="background" args={["#050b0e"]} />
        <fog attach="fog" args={["#050b0e", 13, 24]} />
        <ambientLight intensity={0.22} />
        <hemisphereLight args={["#cfe6ff", "#06120c", 0.45]} />
        <directionalLight position={[3, 10, 4]} intensity={0.9} castShadow shadow-mapSize={[1024, 1024]}
                          shadow-camera-left={-7} shadow-camera-right={7} shadow-camera-top={7} shadow-camera-bottom={-7} />
        {/* cztery maszty reflektorów w narożnikach stadionu */}
        {[[-7, -5.5], [7, -5.5], [-7, 5.5], [7, 5.5]].map(([x, z]) => (
          <spotLight key={`${x}${z}`} position={[x, 9, z]} angle={0.75} penumbra={0.9} intensity={85} decay={2}
                     color="#f4f8ff" distance={30} />
        ))}
        {/* obrót o 90°: własna bramka bliżej kamery, lewa strona drużyny po lewej stronie ekranu */}
        <group rotation={[0, Math.PI / 2, 0]}>
          <Turf />
          {lineup.map((slot) => (
            <PlayerToken key={slot.slot_number} slot={slot} position={spotTo3D(formationName, slot.slot_number)}
                         hovered={hoveredSlot === slot.slot_number} selected={selectedSlot === slot.slot_number}
                         onHover={setHoveredSlot} onSelect={onSelect}
                         registerAnchor={registerAnchor} />
          ))}
        </group>
        {/* bez przybliżania kółkiem – kółko myszy przewija stronę, a nie scenę */}
        <LabelTracker anchors={anchors} labels={labels} />
        <OrbitControls ref={controls} target={[0, 0, 0.3]} enablePan={false} enableZoom={false} minPolarAngle={0.25} maxPolarAngle={1.25}
                       enableDamping dampingFactor={0.08} />
      </Canvas>
      {/* winieta: ciemne brzegi sceny, światło skupione na boisku */}
      <div className="pitch3d-vignette" aria-hidden="true" />
      <button type="button" className="button button-small pitch3d-reset" onClick={() => controls.current?.reset()}>
        Widok z ławki
      </button>
      <div className="pitch3d-labels" aria-hidden="true">
        {lineup.map((slot) => {
          const player = slot.player;
          const score = player ? player.score : 0;
          const hovered = hoveredSlot === slot.slot_number;
          const badge = badges[slot.slot_number] || {};
          return (
            <div key={slot.slot_number} ref={(node) => { labels.current[slot.slot_number] = node; }}
                 className={`pitch3d-label ${hovered ? "is-hovered" : ""} ${selectedSlot === slot.slot_number ? "is-selected" : ""}`}>
              {(badge.leader || badge.noBackup) && (
                <em className="pitch3d-badges">
                  {badge.leader && <span className="badge-star" title="Lider kadry">★</span>}
                  {badge.noBackup && <span className="badge-warn" title="Bez zmiennika z oceną">⚠</span>}
                </em>
              )}
              <b style={{ color: player ? ratingHex(score) : "#9db3ae" }}>{player ? Math.round(score) : "+"}</b>
              <span>{player ? surname(player.full_name) : "wolne"}</span>
              {hovered && player && (
                <small>{slot.slot_label} · ocena {Math.round(player.rating)}{player.suitability < 1 ? ` · poza pozycją ×${player.suitability}` : ""}</small>
              )}
              {player && player.suitability < 1 && !hovered && <i title="Gra poza nominalną pozycją">!</i>}
            </div>
          );
        })}
      </div>
    </div>
  );
}
