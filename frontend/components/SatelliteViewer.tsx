"use client";

import { useRef, useMemo, useEffect } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { 
  OrbitControls, 
  Stars, 
  Sphere, 
  Trail,
  Text,
  Html
} from "@react-three/drei";
import * as THREE from "three";
import { useMissionStore } from "@/store/missionStore";

// Earth component with texture
function Earth() {
  const earthRef = useRef<THREE.Mesh>(null);
  
  useFrame(({ clock }) => {
    if (earthRef.current) {
      earthRef.current.rotation.y = clock.getElapsedTime() * 0.05;
    }
  });

  // Create earth-like material programmatically
  const earthMaterial = useMemo(() => {
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color(0x1a4d6e),
      roughness: 0.7,
      metalness: 0.1,
      emissive: new THREE.Color(0x001133),
      emissiveIntensity: 0.1
    });
  }, []);

  return (
    <group>
      {/* Main Earth sphere */}
      <mesh ref={earthRef} position={[0, 0, 0]} material={earthMaterial}>
        <sphereGeometry args={[2, 64, 64]} />
      </mesh>
      
      {/* Atmosphere glow */}
      <mesh position={[0, 0, 0]}>
        <sphereGeometry args={[2.1, 64, 64]} />
        <meshBasicMaterial
          color={0x00aaff}
          transparent
          opacity={0.1}
          side={THREE.BackSide}
        />
      </mesh>
      
      {/* Continents (simplified as darker spots) */}
      <mesh position={[0, 0, 0]}>
        <sphereGeometry args={[2.01, 32, 32]} />
        <meshStandardMaterial
          color={0x0d3328}
          roughness={0.9}
          transparent
          opacity={0.8}
        />
      </mesh>
    </group>
  );
}

// Satellite component with trail
function Satellite({ 
  position, 
  isFaulted 
}: { 
  position: { lat: number; lon: number; alt: number };
  isFaulted: boolean;
}) {
  const satelliteRef = useRef<THREE.Group>(null);
  const orbitRef = useRef<THREE.Group>(null);
  
  // Convert lat/lon to 3D position
  const { x, y, z } = useMemo(() => {
    const radius = 3.5; // Orbital radius (Earth radius + altitude)
    const latRad = (position.lat * Math.PI) / 180;
    const lonRad = (position.lon * Math.PI) / 180;
    
    return {
      x: radius * Math.cos(latRad) * Math.cos(lonRad),
      y: radius * Math.sin(latRad),
      z: radius * Math.cos(latRad) * Math.sin(lonRad)
    };
  }, [position]);

  useFrame(({ clock }) => {
    if (orbitRef.current) {
      // Subtle orbit animation
      orbitRef.current.rotation.y = clock.getElapsedTime() * 0.1;
    }
  });

  return (
    <group ref={orbitRef}>
      {/* Orbital path visualization */}
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[3.5, 0.005, 16, 100]} />
        <meshBasicMaterial 
          color={isFaulted ? 0xff3333 : 0x00ffff} 
          transparent 
          opacity={0.3} 
        />
      </mesh>
      
      {/* Satellite body */}
      <group ref={satelliteRef} position={[x, y, z]}>
        {/* Main satellite body */}
        <mesh>
          <boxGeometry args={[0.15, 0.15, 0.2]} />
          <meshStandardMaterial 
            color={isFaulted ? 0xff0000 : 0xcccccc}
            emissive={isFaulted ? 0xff0000 : 0x000000}
            emissiveIntensity={isFaulted ? 0.5 : 0}
          />
        </mesh>
        
        {/* Solar panels */}
        <mesh position={[-0.2, 0, 0]}>
          <boxGeometry args={[0.25, 0.02, 0.15]} />
          <meshStandardMaterial 
            color={0x1a1a4d}
            metalness={0.8}
            roughness={0.2}
          />
        </mesh>
        <mesh position={[0.2, 0, 0]}>
          <boxGeometry args={[0.25, 0.02, 0.15]} />
          <meshStandardMaterial 
            color={0x1a1a4d}
            metalness={0.8}
            roughness={0.2}
          />
        </mesh>
        
        {/* Status indicator light */}
        <mesh position={[0, 0.1, 0]}>
          <sphereGeometry args={[0.03, 8, 8]} />
          <meshBasicMaterial 
            color={isFaulted ? 0xff0000 : 0x00ff00}
          />
        </mesh>
        
        {/* Satellite label */}
        <Html distanceFactor={10}>
          <div className="text-[10px] text-cyan-400 font-mono whitespace-nowrap pointer-events-none"
               style={{ textShadow: '0 0 10px rgba(0,255,255,0.5)' }}>
            ASTRARAKSHAK-1
            {isFaulted && <span className="text-red-500 ml-2 animate-pulse">⚠ FAULT</span>}
          </div>
        </Html>
        
        {/* Fault glow effect */}
        {isFaulted && (
          <mesh>
            <sphereGeometry args={[0.3, 16, 16]} />
            <meshBasicMaterial
              color={0xff0000}
              transparent
              opacity={0.2}
            />
          </mesh>
        )}
      </group>
      
      {/* Trail effect */}
      <Trail
        width={2}
        length={10}
        color={isFaulted ? new THREE.Color(0xff3333) : new THREE.Color(0x00ffff)}
        attenuation={(width) => width}
      >
        <mesh position={[x, y, z]}>
          <sphereGeometry args={[0.02, 8, 8]} />
          <meshBasicMaterial color={isFaulted ? 0xff0000 : 0x00ffff} />
        </mesh>
      </Trail>
    </group>
  );
}

// Ground track visualization
function GroundTrack({ position }: { position: { lat: number; lon: number } }) {
  const trackRef = useRef<THREE.Group>(null);
  
  // Create ground track line
  const points = useMemo(() => {
    const trackPoints = [];
    const earthRadius = 2;
    
    // Current position
    const latRad = (position.lat * Math.PI) / 180;
    const lonRad = (position.lon * Math.PI) / 180;
    
    // Generate track points for next orbit (simplified)
    for (let i = 0; i <= 90; i++) {
      const t = i / 90;
      const lat = latRad + (t * Math.PI); // Move around orbit
      const lon = lonRad + (t * Math.PI * 0.25); // Slight longitude drift
      
      trackPoints.push(new THREE.Vector3(
        earthRadius * 1.01 * Math.cos(lat) * Math.cos(lon),
        earthRadius * 1.01 * Math.sin(lat),
        earthRadius * 1.01 * Math.cos(lat) * Math.sin(lon)
      ));
    }
    
    return trackPoints;
  }, [position]);

  return (
    <group ref={trackRef}>
      <line>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={points.length}
            array={new Float32Array(points.flatMap(p => [p.x, p.y, p.z]))}
            itemSize={3}
          />
        </bufferGeometry>
        <lineBasicMaterial color={0x00ffff} opacity={0.5} transparent />
      </line>
    </group>
  );
}

// Camera controller
function CameraController() {
  const { camera } = useThree();
  
  useEffect(() => {
    camera.position.set(6, 3, 6);
    camera.lookAt(0, 0, 0);
  }, [camera]);
  
  return null;
}

export function SatelliteViewer() {
  const { satellitePosition, faultDetected, currentFault } = useMissionStore();
  
  return (
    <div className="w-full h-full relative">
      {/* Overlay UI */}
      <div className="absolute top-4 left-4 z-10 space-y-2">
        <div className="flex items-center gap-2 bg-slate-900/80 backdrop-blur-sm px-3 py-2 rounded-lg border border-slate-700/50">
          <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
          <span className="text-[10px] text-slate-400 uppercase tracking-widest">Live Orbit</span>
        </div>
        <div className="text-xs font-mono text-cyan-400/70">
          {satellitePosition ? (
            <>
              <div>LAT: {satellitePosition.lat?.toFixed(4)}°</div>
              <div>LON: {satellitePosition.lon?.toFixed(4)}°</div>
              <div>ALT: {satellitePosition.alt?.toFixed(2)} km</div>
            </>
          ) : (
            <div className="animate-pulse">Acquiring signal...</div>
          )}
        </div>
      </div>
      
      {faultDetected && (
        <div className="absolute top-4 right-4 z-10">
          <div className="bg-red-900/80 backdrop-blur-sm px-4 py-2 rounded-lg border border-red-500/50 animate-pulse">
            <div className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full bg-red-500" />
              <span className="text-[10px] text-red-400 font-bold uppercase tracking-widest">
                ⚠ Fault Detected
              </span>
            </div>
            <div className="text-[10px] text-red-300/70 mt-1">{currentFault?.fault_type}</div>
          </div>
        </div>
      )}
      
      {/* 3D Canvas */}
      <Canvas
        camera={{ position: [6, 3, 6], fov: 45 }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: 'transparent' }}
      >
        <CameraController />
        
        {/* Lighting */}
        <ambientLight intensity={0.3} />
        <directionalLight position={[10, 10, 5]} intensity={1} />
        <pointLight position={[-10, -10, -10]} intensity={0.5} color={0x0044ff} />
        
        {/* Stars background */}
        <Stars 
          radius={100} 
          depth={50} 
          count={5000} 
          factor={4} 
          saturation={0} 
          fade 
          speed={0.5}
        />
        
        {/* Earth */}
        <Earth />
        
        {/* Satellite */}
        {satellitePosition && (
          <Satellite 
            position={satellitePosition}
            isFaulted={faultDetected}
          />
        )}
        
        {/* Ground track */}
        {satellitePosition && (
          <GroundTrack position={satellitePosition} />
        )}
        
        {/* Orbit controls */}
        <OrbitControls 
          enableZoom={true}
          enablePan={false}
          minDistance={4}
          maxDistance={15}
          autoRotate
          autoRotateSpeed={0.5}
        />
      </Canvas>
      
      {/* Bottom info bar */}
      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-slate-950 to-transparent p-4">
        <div className="flex justify-between items-end">
          <div className="text-[10px] text-slate-500 font-mono">
            <div>SGP4 PROPAGATION</div>
            <div className="text-cyan-400/50">CelesTrak Data Feed</div>
          </div>
          <div className="text-[10px] text-slate-500 font-mono text-right">
            <div>UPDATE RATE: 1 Hz</div>
            <div className="text-cyan-400/50">React Three Fiber</div>
          </div>
        </div>
      </div>
    </div>
  );
}
