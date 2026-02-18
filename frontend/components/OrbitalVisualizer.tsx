'use client';

import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Stars, PerspectiveCamera, Float, Sphere, Html } from '@react-three/drei';
import * as THREE from 'three';
import { useMissionStore } from '@/store/missionStore';
import { useConfigStore } from '@/store/configStore';

function Earth() {
  const meshRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y += 0.002;
    }
  });

  return (
    <group>
      {/* Outer Glow */}
      <Sphere args={[2.2, 32, 32]}>
        <meshBasicMaterial color="#00ffff" wireframe transparent opacity={0.03} />
      </Sphere>

      {/* Main Earth Sphere */}
      <Sphere ref={meshRef} args={[2, 64, 64]}>
        <meshStandardMaterial
          color="#0a192f"
          emissive="#004466"
          emissiveIntensity={2}
          wireframe={true}
          transparent
          opacity={0.4}
        />
        {/* Core Glow */}
        <meshStandardMaterial
          color="#0088ff"
          transparent
          opacity={0.15}
          depthWrite={false}
        />
      </Sphere>

      {/* Grid Lines */}
      <Sphere args={[2.01, 24, 24]}>
        <meshBasicMaterial color="#00ffff" wireframe transparent opacity={0.1} />
      </Sphere>
    </group>
  );
}

function SatelliteModel({ lat, lon, alt }: { lat: number; lon: number; alt: number }) {
  const satRef = useRef<THREE.Group>(null);
  const pulseRef = useRef<THREE.Mesh>(null);
  const { mission } = useConfigStore();

  const position = useMemo(() => {
    const phi = (90 - lat) * (Math.PI / 180);
    const theta = (lon + 180) * (Math.PI / 180);
    const r = 2.4 + (alt / 10000); // Earth is R=2, Atmosphere at 2.2, Orbit at 2.4+

    return new THREE.Vector3(
      -(r * Math.sin(phi) * Math.cos(theta)),
      r * Math.cos(phi),
      r * Math.sin(phi) * Math.sin(theta)
    );
  }, [lat, lon, alt]);

  useFrame((state) => {
    if (satRef.current) {
      satRef.current.position.lerp(position, 0.05);
      satRef.current.lookAt(0, 0, 0);
    }
    if (pulseRef.current) {
      const s = 1 + Math.sin(state.clock.elapsedTime * 4) * 0.5;
      pulseRef.current.scale.set(s, s, s);
      (pulseRef.current.material as THREE.MeshBasicMaterial).opacity = Math.max(0, (2 - s) * 0.3);
    }
  });

  // Get dynamic satellite ID from config
  const satelliteId = mission?.satellite_id || 'ASTRARAKSHAK-01';

  return (
    <group ref={satRef}>
      {/* Satellite Body */}
      <mesh>
        <boxGeometry args={[0.08, 0.08, 0.12]} />
        <meshStandardMaterial color="#00ffff" emissive="#00ffff" emissiveIntensity={2} />
      </mesh>

      {/* HUD Label */}
      <Html distanceFactor={10} position={[0.2, 0.2, 0]}>
        <div className="bg-black/80 backdrop-blur-md border border-cyan-500/30 p-2 rounded text-[8px] whitespace-nowrap pointer-events-none select-none">
          <div className="flex items-center gap-1.5 mb-1">
            <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
            <span className="text-cyan-400 font-bold tracking-widest uppercase">ID: {satelliteId}</span>
          </div>
          <div className="text-white/40 font-mono">POS: {lat.toFixed(4)}N / {lon.toFixed(4)}E</div>
          <div className="text-white/40 font-mono">ALT: {alt.toFixed(2)} KM</div>
          <div className="mt-1 h-[1px] bg-cyan-500/20 w-full" />
          <div className="text-[7px] text-cyan-400/60 mt-1 tracking-[0.2em] uppercase">Telemetry Link Active</div>
        </div>
      </Html>

      {/* Solar Wings */}
      <mesh position={[0.15, 0, 0]}>
        <boxGeometry args={[0.2, 0.05, 0.01]} />
        <meshStandardMaterial color="#003366" emissive="#0066aa" emissiveIntensity={0.5} />
      </mesh>
      <mesh position={[-0.15, 0, 0]}>
        <boxGeometry args={[0.2, 0.05, 0.01]} />
        <meshStandardMaterial color="#003366" emissive="#0066aa" emissiveIntensity={0.5} />
      </mesh>

      {/* Pulsing Signal */}
      <mesh ref={pulseRef}>
        <sphereGeometry args={[0.15, 16, 16]} />
        <meshBasicMaterial color="#00ffff" transparent opacity={0.3} wireframe />
      </mesh>

      {/* Signal Beam to Earth */}
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.005, 0.005, 2, 8]} />
        <meshBasicMaterial color="#00ffff" transparent opacity={0.05} />
      </mesh>

      <pointLight color="#00ffff" intensity={2} distance={2} />
    </group>
  );
}

function OrbitalRing() {
  return (
    <group rotation={[Math.PI / 1.5, 0.2, 0]}>
      <mesh>
        <torusGeometry args={[2.5, 0.005, 16, 100]} />
        <meshBasicMaterial color="#00ffff" transparent opacity={0.1} />
      </mesh>
      <mesh rotation={[Math.PI / 10, 0, 0]}>
        <torusGeometry args={[2.45, 0.001, 16, 100]} />
        <meshBasicMaterial color="#00ffff" transparent opacity={0.05} />
      </mesh>
    </group>
  );
}

function Scene() {
  const satellitePosition = useMissionStore((state) => state.satellitePosition);

  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 0, 8]} />
      <ambientLight intensity={0.5} />
      <pointLight position={[10, 10, 10]} intensity={1.5} />

      <Stars radius={100} depth={50} count={6000} factor={4} saturation={0} fade speed={1.5} />

      <Float speed={2} rotationIntensity={0.3} floatIntensity={0.2}>
        <Earth />
      </Float>

      <OrbitalRing />

      {satellitePosition && (
        <SatelliteModel
          lat={satellitePosition.lat}
          lon={satellitePosition.lon}
          alt={satellitePosition.alt}
        />
      )}

      {/* Decorative Grid */}
      <gridHelper
        args={[50, 50, 0xffffff, 0xffffff]}
        position={[0, -10, 0]}
        rotation={[0, 0, 0]}
      />
    </>
  );
}

export default function OrbitalVisualizer() {
  return (
    <div className="w-full h-full bg-[#050510]">
      <Canvas
        shadows
        gl={{ antialias: true, alpha: true }}
      >
        <Scene />
      </Canvas>

      {/* Overlay UI elements */}
      <div className="absolute top-0 left-0 w-full h-full pointer-events-none">
        {/* Circular HUD segments */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[350px] h-[350px] border-[0.5px] border-cyan-500/10 rounded-full animate-pulse opacity-40" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[450px] h-[450px] border-[0.5px] border-cyan-500/5 rounded-full" />

        {/* Scanning HUD line */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[1px] bg-cyan-500/5 rotate-12" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[1px] bg-cyan-500/5 -rotate-12" />

        <div className="absolute top-4 right-4 flex flex-col items-end gap-1">
          <div className="text-[10px] text-cyan-400 font-bold tracking-tighter uppercase opacity-60">Visual Augmentation Active</div>
          <div className="text-[8px] text-white/20 font-mono">RENDERING: WEBGL_2.0_PBR</div>
        </div>

        {/* Dynamic Scanning Line */}
        <div className="absolute top-0 left-0 w-full h-[1px] bg-cyan-400/20 animate-scan pointer-events-none shadow-[0_0_15px_rgba(34,211,238,0.5)]" />
      </div>
    </div>
  );
}
