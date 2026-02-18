'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { Cpu } from 'lucide-react';
import { useMissionStore } from '@/store/missionStore';

export default function DiagnosticCore() {
    const workflowStatus = useMissionStore((state) => state.workflow_status);
    const healthScore = useMissionStore((state) => state.healthScore);

    const isAnomalous = healthScore < 95;

    return (
        <div className="bg-black/40 rounded-xl p-4 border border-white/10 flex flex-col items-center justify-center min-h-[200px] relative overflow-hidden">
            {/* Background Pulse */}
            <AnimatePresence>
                {isAnomalous && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: [0.1, 0.3, 0.1] }}
                        exit={{ opacity: 0 }}
                        transition={{ duration: 2, repeat: Infinity }}
                        className="absolute inset-0 bg-red-500/10"
                    />
                )}
            </AnimatePresence>

            <div className="relative z-10 flex flex-col items-center">
                <div className="relative mb-4">
                    <Cpu className={`w-12 h-12 ${isAnomalous ? 'text-red-500' : 'text-cyan-400'} transition-colors duration-500`} />
                    <motion.div
                        animate={{
                            scale: isAnomalous ? [1, 1.2, 1] : [1, 1.1, 1],
                            opacity: [0.5, 0.8, 0.5]
                        }}
                        transition={{ duration: isAnomalous ? 1 : 3, repeat: Infinity }}
                        className={`absolute inset-0 blur-xl ${isAnomalous ? 'bg-red-500/40' : 'bg-cyan-400/40'}`}
                    />
                </div>

                <div className="text-center">
                    <div className="text-[10px] text-white/40 tracking-[0.2em] mb-1">NEURAL DIAGNOSTIC CORE</div>
                    <div className={`text-sm font-bold tracking-widest uppercase ${isAnomalous ? 'text-red-400' : 'text-cyan-400'}`}>
                        {workflowStatus.replace('_', ' ')}
                    </div>
                </div>

                {/* Dynamic Nodes */}
                <div className="mt-6 flex gap-4">
                    {[0, 1, 2, 3].map((i) => (
                        <motion.div
                            key={i}
                            animate={{
                                height: [10, 20, 10],
                                opacity: [0.3, 1, 0.3]
                            }}
                            transition={{
                                duration: 1.5,
                                repeat: Infinity,
                                delay: i * 0.2
                            }}
                            className={`w-1 rounded-full ${isAnomalous ? 'bg-red-500' : 'bg-cyan-500'}`}
                        />
                    ))}
                </div>
            </div>

            <svg className="absolute inset-0 w-full h-full pointer-events-none opacity-20" viewBox="0 0 100 100">
                <circle cx="50" cy="50" r="40" fill="none" stroke="currentColor" strokeWidth="0.1" className={isAnomalous ? 'text-red-500' : 'text-cyan-400'} />
                <motion.circle
                    cx="50" cy="50" r="40"
                    fill="none" stroke="currentColor" strokeWidth="0.5"
                    strokeDasharray="1 10"
                    className={isAnomalous ? 'text-red-500' : 'text-cyan-400'}
                    animate={{ rotate: 360 }}
                    transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
                />
            </svg>
        </div>
    );
}
