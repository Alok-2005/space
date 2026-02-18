'use client';

import { motion } from 'framer-motion';
import { Shield, Zap, Thermometer, Database, Activity } from 'lucide-react';
import { useMissionStore } from '@/store/missionStore';
import { useConfigStore } from '@/store/configStore';

// Dynamic icon mapping
const iconMap: Record<string, React.ElementType> = {
  Zap, Thermometer, Activity, Database, Shield
};

export default function SubsystemHealth() {
  const telemetry = useMissionStore((state) => state.telemetry);
  const healthScore = useMissionStore((state) => state.healthScore);
  const { subsystems, telemetry: telemetryConfig } = useConfigStore();

  // Calculate health for a subsystem based on its configuration
  const calculateHealth = (subsystem: any) => {
    if (!telemetry || !telemetryConfig) return 100;

    switch (subsystem.health_calculation) {
      case 'voltage_based':
        if (telemetry.voltage !== undefined) {
          const nominal = subsystem.nominal_voltage || telemetryConfig.power.nominal_voltage;
          return Math.min(100, (telemetry.voltage / nominal) * 100);
        }
        break;

      case 'temperature_based':
        if (telemetry.temperature !== undefined) {
          const nominal = subsystem.nominal_temp || telemetryConfig.thermal.nominal_temp_c;
          const max = subsystem.critical_temp || telemetryConfig.thermal.critical_threshold_c;
          const deviation = Math.abs(telemetry.temperature - nominal);
          return Math.max(0, 100 - (deviation / max) * 100);
        }
        break;

      case 'angular_velocity_based':
        if (telemetry.torque) {
          const nominal = subsystem.nominal_velocity || telemetryConfig.attitude.nominal_angular_velocity;
          const max = subsystem.critical_velocity || telemetryConfig.attitude.max_angular_velocity;
          const velocity = Math.sqrt(
            telemetry.torque.x ** 2 + 
            telemetry.torque.y ** 2 + 
            telemetry.torque.z ** 2
          );
          return Math.min(100, (nominal / Math.max(velocity, 0.001)) * 100);
        }
        break;

      case 'static':
        return subsystem.default_health || 99.9;

      default:
        return 100;
    }

    return 100;
  };

  // Determine status based on health and configuration
  const getStatus = (subsystem: any, health: number) => {
    if (!telemetryConfig) return 'NOMINAL';

    switch (subsystem.health_calculation) {
      case 'voltage_based':
        const criticalVoltage = subsystem.critical_voltage || 22;
        return telemetry?.voltage !== undefined && telemetry.voltage < criticalVoltage ? 'CRITICAL' : 'NOMINAL';

      case 'temperature_based':
        const warningTemp = subsystem.warning_temp || telemetryConfig.thermal.warning_threshold_c;
        return telemetry?.temperature !== undefined && telemetry.temperature > warningTemp ? 'WARNING' : 'NOMINAL';

      case 'angular_velocity_based':
        const maxVelocity = subsystem.critical_velocity || telemetryConfig.attitude.max_angular_velocity;
        const velocity = telemetry?.torque ? Math.sqrt(
          telemetry.torque.x ** 2 + 
          telemetry.torque.y ** 2 + 
          telemetry.torque.z ** 2
        ) : 0;
        return velocity > maxVelocity ? 'CRITICAL' : 'NOMINAL';

      default:
        return 'NOMINAL';
    }
  };

  // Build subsystem list from dynamic configuration
  const dynamicSubsystems = subsystems.length > 0 
    ? subsystems.map(sub => {
        const health = calculateHealth(sub);
        const status = getStatus(sub, health);
        const IconComponent = iconMap[sub.icon] || Activity;

        return {
          name: sub.name,
          health,
          icon: IconComponent,
          status
        };
      })
    : [];

  return (
    <div className="bg-black/40 rounded-xl p-4 border border-white/10">
      <div className="flex items-center gap-2 mb-4">
        <Shield className="w-4 h-4 text-cyan-400" />
        <span className="text-xs text-white/60 tracking-widest">SUBSYSTEM INTEGRITY</span>
      </div>

      <div className="space-y-4">
        {dynamicSubsystems.map((sub, i) => (
          <div key={i} className="space-y-1.5">
            <div className="flex justify-between items-center text-[10px]">
              <div className="flex items-center gap-1.5 text-white/80">
                <sub.icon className="w-3 h-3 text-cyan-400" />
                {sub.name}
              </div>
              <span className={sub.status === 'NOMINAL' ? 'text-green-400' : 'text-red-400'}>
                {sub.status}
              </span>
            </div>
            <div className="h-1.5 w-full bg-white/5 rounded-full overflow-hidden border border-white/5">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${sub.health}%` }}
                className={`h-full rounded-full ${sub.health > 80 ? 'bg-cyan-500' :
                  sub.health > 50 ? 'bg-yellow-500' : 'bg-red-500'
                  }`}
                style={{
                  boxShadow: `0 0 10px ${sub.health > 80 ? 'rgba(34,211,238,0.4)' : 'rgba(239,68,68,0.4)'}`
                }}
              />
            </div>
          </div>
        ))}
        
        {dynamicSubsystems.length === 0 && (
          <div className="text-center py-4 text-white/20 text-[10px]">
            NO SUBSYSTEM DATA
          </div>
        )}
      </div>
    </div>
  );
}
