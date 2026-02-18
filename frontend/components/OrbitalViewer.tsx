'use client';

import React, { useRef, useMemo, memo, useState, useEffect } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Stars } from '@react-three/drei';
import { Globe, AlertTriangle } from 'lucide-react';
import * as THREE from 'three';

interface OrbitalViewerProps {
  position: { lat: number; lon: number; alt: number } | null;
}

function Earth() {
  const meshRef = useRef<THREE.Mesh>(null);

  const earthMaterial = useMemo(() => {
    return new THREE.MeshStandardMaterial({
      color: '#1a365d',
      roughness: 0.8,
      metalness: 0.1,
    });
  }, []);

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y = state.clock.elapsedTime * 0.05;
    }
  });

  return (
    <mesh ref={meshRef}>
      <sphereGeometry args={[2, 32, 32]} />
      <primitive object={earthMaterial} attach="material" />
      <mesh>
        <sphereGeometry args={[2.05, 32, 32]} />
        <meshBasicMaterial
          color="#3b82f6"
          transparent
          opacity={0.1}
          side={THREE.BackSide}
        />
      </mesh>
    </mesh>
  );
}

function SatelliteMarker({ position }: { position: { lat: number; lon: number; alt: number } }) {
  const meshRef = useRef<THREE.Group>(null);

  const satellitePosition = useMemo(() => {
    const radius = 2 + (position.alt / 6371) * 2;
    const latRad = (position.lat * Math.PI) / 180;
    const lonRad = (position.lon * Math.PI) / 180;

    const x = radius * Math.cos(latRad) * Math.cos(lonRad);
    const y = radius * Math.sin(latRad);
    const z = radius * Math.cos(latRad) * Math.sin(lonRad);

    return new THREE.Vector3(x, y, z);
  }, [position]);

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y = state.clock.elapsedTime * 2;
      meshRef.current.rotation.z = state.clock.elapsedTime * 0.5;
    }
  });

  return (
    <group position={satellitePosition} ref={meshRef}>
      <mesh>
        <boxGeometry args={[0.08, 0.08, 0.08]} />
        <meshStandardMaterial color="#60a5fa" emissive="#3b82f6" emissiveIntensity={0.5} />
      </mesh>
      <mesh position={[-0.12, 0, 0]}>
        <boxGeometry args={[0.15, 0.01, 0.08]} />
        <meshStandardMaterial color="#1e40af" />
      </mesh>
      <mesh position={[0.12, 0, 0]}>
        <boxGeometry args={[0.15, 0.01, 0.08]} />
        <meshStandardMaterial color="#1e40af" />
      </mesh>
      <mesh>
        <sphereGeometry args={[0.15, 8, 8]} />
        <meshBasicMaterial color="#3b82f6" transparent opacity={0.3} />
      </mesh>
    </group>
  );
}

function OrbitRing() {
  const points = useMemo(() => {
    const pts = [];
    const segments = 64;
    for (let i = 0; i <= segments; i++) {
      const angle = (i / segments) * Math.PI * 2;
      const radius = 2.3;
      pts.push(
        Math.cos(angle) * radius,
        Math.sin(angle) * radius * 0.3,
        Math.sin(angle) * radius
      );
    }
    return new Float32Array(pts);
  }, []);

  return (
    <line>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          args={[points, 3]}
        />
      </bufferGeometry>
      <lineBasicMaterial color="#3b82f6" transparent opacity={0.3} />
    </line>
  );
}

// Fallback component for when WebGL fails - Premium 2D Tactical Mode
const WebGLFallback = ({ position }: OrbitalViewerProps) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (!canvasRef.current || !position) return;
    const ctx = canvasRef.current.getContext('2d');
    if (!ctx) return;

    const draw = () => {
      const width = canvasRef.current!.width;
      const height = canvasRef.current!.height;
      ctx.clearRect(0, 0, width, height);

      // Draw Background Glow
      const gradient = ctx.createRadialGradient(width / 2, height / 2, 0, width / 2, height / 2, width / 2);
      gradient.addColorStop(0, 'rgba(10, 20, 50, 0.4)');
      gradient.addColorStop(1, 'rgba(5, 5, 10, 0)');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, width, height);

      // Draw Grid (Scanlines style)
      ctx.strokeStyle = 'rgba(59, 130, 246, 0.15)';
      ctx.lineWidth = 1;
      for (let i = 0; i < width; i += 50) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, height);
        ctx.stroke();
      }
      for (let i = 0; i < height; i += 50) {
        ctx.beginPath();
        ctx.moveTo(0, i);
        ctx.lineTo(width, i);
        ctx.stroke();
      }

      // Draw Map Outlines (Simplified World Representation)
      ctx.strokeStyle = 'rgba(59, 130, 246, 0.2)';
      ctx.setLineDash([5, 15]);
      ctx.strokeRect(width * 0.1, height * 0.2, width * 0.2, height * 0.4); // North America approx
      ctx.strokeRect(width * 0.4, height * 0.2, width * 0.2, height * 0.4); // Eurasia approx
      ctx.strokeRect(width * 0.15, height * 0.65, width * 0.15, height * 0.25); // South America
      ctx.strokeRect(width * 0.45, height * 0.6, width * 0.15, height * 0.3); // Africa
      ctx.setLineDash([]);

      // Draw Axes
      ctx.strokeStyle = 'rgba(59, 130, 246, 0.4)';
      ctx.beginPath();
      ctx.moveTo(width / 2, 0);
      ctx.lineTo(width / 2, height);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, height / 2);
      ctx.lineTo(width, height / 2);
      ctx.stroke();

      // Plot Satellite
      const x = ((position.lon + 180) / 360) * width;
      const y = ((90 - position.lat) / 180) * height;

      // Pulse Effect
      const time = Date.now();
      const pulse = (Math.sin(time / 200) + 1) / 2;

      // Target Crosshair
      ctx.strokeStyle = '#3b82f6';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(x, y, 15 + pulse * 5, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = '#60a5fa';
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, Math.PI * 2);
      ctx.fill();

      // Signal Beam Lines
      ctx.strokeStyle = 'rgba(96, 165, 250, 0.3)';
      ctx.setLineDash([2, 6]);
      ctx.beginPath();
      ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
      ctx.setLineDash([]);

      requestAnimationFrame(draw);
    };

    const animId = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(animId);
  }, [position]);

  return (
    <div className="w-full h-full flex flex-col items-center justify-center bg-[#050510] relative overflow-hidden">
      <canvas
        ref={canvasRef}
        width={1200}
        height={600}
        className="absolute inset-0 w-full h-full opacity-60"
      />

      {/* Futuristic HUD Scanning Line */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        <div className="w-full h-1 bg-accent/20 absolute animate-scan top-0 shadow-[0_0_15px_rgba(59,130,246,0.5)]" />
      </div>

      <div className="z-10 text-center p-8 glass-panel border border-accent/30 max-w-md mx-4 bg-black/40 backdrop-blur-xl shadow-2xl">
        <div className="flex items-center justify-center gap-3 mb-4">
          <Globe className="w-7 h-7 text-accent animate-spin-slow" />
          <h3 className="text-lg font-orbitron font-black text-white uppercase tracking-[0.2em]">Tactical_2D_Plotter</h3>
        </div>
        <p className="text-[11px] text-accent/70 font-mono mb-8 leading-relaxed tracking-wider uppercase">
          Standard 3D engine restricted by GPU constraints. System operational in High-Fidelity 2D Satellite Tracking Mode (UPLINK_PRIMARY).
        </p>

        {position && (
          <div className="space-y-2 p-5 bg-black/60 rounded-xl border-t-2 border-accent/50 font-mono text-xs text-accent shadow-inner">
            <div className="flex justify-between items-center group">
              <span className="opacity-40 text-[10px] uppercase font-bold">Orbital Longitude</span>
              <span className="text-white font-black drop-shadow-glow">{position.lon.toFixed(4)}° E/W</span>
            </div>
            <div className="w-full h-[1px] bg-accent/10 my-1" />
            <div className="flex justify-between items-center group">
              <span className="opacity-40 text-[10px] uppercase font-bold">Orbital Latitude</span>
              <span className="text-white font-black drop-shadow-glow">{position.lat.toFixed(4)}° N/S</span>
            </div>
            <div className="w-full h-[1px] bg-accent/10 my-1" />
            <div className="flex justify-between items-center group">
              <span className="opacity-40 text-[10px] uppercase font-bold">Radial Altitude</span>
              <span className="text-white font-black drop-shadow-glow">{position.alt.toFixed(1)} KM</span>
            </div>
          </div>
        )}
      </div>

      <div className="absolute top-6 right-6 flex items-center gap-3 px-3 py-1.5 bg-accent/10 border border-accent/30 rounded-full backdrop-blur-md">
        <span className="w-2 h-2 rounded-full bg-accent animate-pulse shadow-[0_0_8px_rgba(59,130,246,1)]" />
        <span className="text-[10px] font-orbitron text-accent font-black tracking-widest">TACTICAL_V2_LINK</span>
      </div>
    </div>
  );
};

const OrbitalViewer = memo(({ position }: OrbitalViewerProps) => {
  const [webglSupported, setWebglSupported] = useState<boolean | null>(null);

  useEffect(() => {
    try {
      const canvas = document.createElement('canvas');
      const support = !!(window.WebGLRenderingContext &&
        (canvas.getContext('webgl') || canvas.getContext('experimental-webgl')));
      setWebglSupported(support);
    } catch (e) {
      setWebglSupported(false);
    }
  }, []);

  if (webglSupported === false) {
    return <WebGLFallback position={position} />;
  }

  // Still checking or supported
  return (
    <div className="w-full h-full rounded-xl overflow-hidden bg-black relative">
      {webglSupported === null ? (
        <div className="absolute inset-0 flex items-center justify-center text-accent animate-pulse font-orbitron text-xs">
          INITIALIZING_ORBITAL_ENGINE...
        </div>
      ) : (
        <Canvas
          camera={{ position: [5, 3, 5], fov: 45 }}
          gl={{ antialias: false, powerPreference: "low-power" }} // Optimize for constrained environments
        >
          <ambientLight intensity={0.4} />
          <directionalLight position={[10, 10, 5]} intensity={1.2} />
          <pointLight position={[-10, -10, -10]} intensity={0.5} color="#3b82f6" />
          <Stars radius={100} depth={50} count={500} factor={4} saturation={0} fade speed={1} />
          <Earth />
          <OrbitRing />
          {position && <SatelliteMarker position={position} />}
          <OrbitControls
            enableZoom={true}
            enablePan={false}
            minDistance={3}
            maxDistance={30}
            autoRotate
            autoRotateSpeed={0.5}
          />
        </Canvas>
      )}
    </div>
  );
});

OrbitalViewer.displayName = 'OrbitalViewer';

export default OrbitalViewer;