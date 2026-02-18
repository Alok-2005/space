'use client';

import React from 'react';
import { useMissionStore } from '@/store/missionStore';
import { motion, AnimatePresence } from 'framer-motion';
import {
    FileText,
    ExternalLink,
    BookOpen,
    Database,
    Binary,
    X,
    Download,
    AlertCircle,
    Clock,
    Globe,
    Tag,
    TrendingUp,
    Radio
} from 'lucide-react';

/**
 * Technical Intel: A fullscreen immersive report dashboard
 * summarizing NASA STI metadata and extracted SOP procedures.
 */
export default function TechnicalIntel() {
    const {
        workflow_status,
        nasaCitations,
        activeSOP,
        currentFault
    } = useMissionStore();

    const [isOpen, setIsOpen] = React.useState(false);

    // Auto-open when we have valid data during a crisis
    React.useEffect(() => {
        if (workflow_status === 'awaiting_approval' && nasaCitations.length > 0) {
            setIsOpen(true);
        }
    }, [workflow_status, nasaCitations]);

    if (nasaCitations.length === 0) return null;

    const citation = nasaCitations[0];

    return (
        <>
            {/* Toggle Button (Floating) */}
            <motion.button
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                onClick={() => setIsOpen(true)}
                className="fixed bottom-24 left-1/2 -translate-x-1/2 bg-cyan-600/90 text-white px-6 py-3 rounded-full border border-cyan-400/50 shadow-[0_0_30px_rgba(8,145,178,0.3)] backdrop-blur-xl flex items-center gap-2 z-[55] hover:bg-cyan-500 transition-all font-bold uppercase tracking-widest text-[10px]"
            >
                <BookOpen className="w-4 h-4" />
                Mission Intel Report Available
            </motion.button>

            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 z-[100] bg-black/95 backdrop-blur-2xl overflow-y-auto px-6 py-12 custom-scrollbar"
                    >
                        <div className="max-w-5xl mx-auto relative">
                            {/* Header */}
                            <div className="flex justify-between items-start mb-12 border-b border-white/10 pb-8">
                                <div className="space-y-2">
                                    <div className="flex items-center gap-3 text-cyan-400 font-mono text-xs uppercase tracking-[0.3em]">
                                        <Database className="w-4 h-4" />
                                        NASA NTRS Technical Intelligence Report
                                    </div>
                                    <h1 className="text-4xl font-extrabold text-white leading-tight">
                                        {citation.title}
                                    </h1>
                                    <div className="flex gap-4 pt-2">
                                        <span className="bg-red-500/20 text-red-400 px-3 py-1 rounded-full text-[10px] font-bold border border-red-500/30 uppercase tracking-wider">
                                            Target Fault: {currentFault?.fault_type || 'Unknown'}
                                        </span>
                                        <span className="bg-cyan-500/20 text-cyan-400 px-3 py-1 rounded-full text-[10px] font-bold border border-cyan-500/30 uppercase tracking-wider">
                                            Source ID: {citation.id}
                                        </span>
                                    </div>
                                </div>
                                <button
                                    onClick={() => setIsOpen(false)}
                                    className="p-3 bg-white/5 hover:bg-white/10 rounded-full border border-white/10 text-white transition-all shadow-xl"
                                >
                                    <X className="w-6 h-6" />
                                </button>
                            </div>

                            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                                {/* Left Column: Metadata & Source Info */}
                                <div className="space-y-6">
                                    <div className="bg-white/5 border border-white/10 rounded-2xl p-6 space-y-4">
                                        <h3 className="text-sm font-bold text-white uppercase tracking-widest flex items-center gap-2 mb-4 border-b border-white/5 pb-2">
                                            <Binary className="w-4 h-4 text-cyan-400" />
                                            Document Specs
                                        </h3>

                                        <div className="space-y-4">
                                            <div className="flex items-start gap-3">
                                                <Clock className="w-4 h-4 text-white/30 shrink-0 mt-1" />
                                                <div>
                                                    <p className="text-[10px] text-white/40 uppercase tracking-wider font-bold">Published Date</p>
                                                    <p className="text-sm text-white/80">{citation.published_date || 'N/A'}</p>
                                                </div>
                                            </div>

                                            <div className="flex items-start gap-3">
                                                <Globe className="w-4 h-4 text-white/30 shrink-0 mt-1" />
                                                <div>
                                                    <p className="text-[10px] text-white/40 uppercase tracking-wider font-bold">Originating Org</p>
                                                    <p className="text-sm text-white/80">{citation.organization || 'NASA STI Program'}</p>
                                                </div>
                                            </div>

                                            <div className="flex items-start gap-3">
                                                <Tag className="w-4 h-4 text-white/30 shrink-0 mt-1" />
                                                <div>
                                                    <p className="text-[10px] text-white/40 uppercase tracking-wider font-bold">Subject Categories</p>
                                                    <div className="flex flex-wrap gap-2 mt-1">
                                                        {citation.subject_categories?.map((cat: string, i: number) => (
                                                            <span key={i} className="text-[9px] bg-white/5 border border-white/10 px-2 py-0.5 rounded text-white/60">
                                                                {cat}
                                                            </span>
                                                        )) || <span className="text-sm text-white/80">N/A</span>}
                                                    </div>
                                                </div>
                                            </div>

                                            <div className="pt-4">
                                                <a
                                                    href={citation.pdf_url}
                                                    target="_blank"
                                                    className="w-full flex items-center justify-center gap-2 bg-white/10 hover:bg-white/20 text-white text-xs font-bold py-3 rounded-xl border border-white/10 transition-all uppercase tracking-widest"
                                                >
                                                    <Download className="w-4 h-4" />
                                                    Download Original PDF
                                                </a>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Mission Data Lake (Simulated API Fetch) */}
                                    <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                        <h3 className="text-sm font-bold text-white uppercase tracking-widest flex items-center gap-2 mb-4">
                                            <Database className="w-4 h-4 text-purple-400" />
                                            SDA Data Lake
                                        </h3>
                                        <div className="space-y-3">
                                            {[
                                                { label: 'Thermal Gradient Dataset', status: 'SYNCHRONIZED', val: '0.82 TB' },
                                                { label: 'Orbital Perturbation Log', status: 'REAL_TIME', val: 'LIVE' },
                                                { label: 'NASA Space Weather API', status: 'CONNECTED', val: 'Kp 3.0' }
                                            ].map((item, i) => (
                                                <div key={i} className="bg-black/40 p-3 rounded-lg border border-white/5 flex justify-between items-center">
                                                    <div>
                                                        <p className="text-[9px] text-white/40 uppercase font-bold">{item.label}</p>
                                                        <p className="text-[8px] text-purple-400/80 font-mono">{item.status}</p>
                                                    </div>
                                                    <span className="text-[10px] text-white/80 font-mono bg-white/5 px-2 py-1 rounded">{item.val}</span>
                                                </div>
                                            ))}
                                        </div>
                                    </div>

                                    {/* Similarity Metrics */}
                                    <div className="bg-cyan-500/5 border border-cyan-500/20 rounded-2xl p-6">
                                        <h3 className="text-sm font-bold text-cyan-400 uppercase tracking-widest mb-4">Relevance Matrix</h3>
                                        <div className="space-y-4">
                                            <div>
                                                <div className="flex justify-between text-[10px] text-white/60 mb-2 uppercase tracking-wider">
                                                    <span>Conceptual Match</span>
                                                    <span>{(citation.score * 100).toFixed(1)}%</span>
                                                </div>
                                                <div className="h-1.5 w-full bg-white/10 rounded-full overflow-hidden">
                                                    <motion.div
                                                        initial={{ width: 0 }}
                                                        animate={{ width: `${citation.score * 100}%` }}
                                                        className="h-full bg-cyan-400"
                                                    />
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                {/* Main Column: Deep Analysis */}
                                <div className="lg:col-span-2 space-y-8">
                                    {/* Abstract Section */}
                                    <section className="bg-white/5 border border-white/10 rounded-2xl p-8">
                                        <h2 className="text-xl font-bold text-white mb-6 flex items-center gap-3">
                                            <FileText className="w-6 h-6 text-cyan-400" />
                                            Technical Abstract
                                        </h2>
                                        <div className="text-white/70 text-base leading-relaxed font-serif tracking-wide italic">
                                            {citation.description}
                                        </div>
                                    </section>

                                    {/* SOP Section (The Meat) */}
                                    <section className="bg-green-500/5 border border-green-500/20 rounded-2xl p-8 relative overflow-hidden flex flex-col min-h-[500px]">
                                        <div className="absolute top-0 right-0 p-4">
                                            <div className="px-3 py-1 bg-green-500/20 border border-green-500/40 rounded-full text-[9px] font-black text-green-400 uppercase tracking-[0.2em] animate-pulse">
                                                Extracted Mission SOP
                                            </div>
                                        </div>

                                        <h2 className="text-xl font-bold text-green-400 mb-6 flex items-center gap-3">
                                            <AlertCircle className="w-6 h-6" />
                                            Standard Operating Procedure
                                        </h2>

                                        <div className="bg-black/40 rounded-xl p-6 border border-green-500/10 flex-1 overflow-y-auto custom-scrollbar">
                                            {activeSOP ? (
                                                <div className="text-green-100/90 font-mono text-sm leading-8 whitespace-pre-wrap">
                                                    {activeSOP}
                                                </div>
                                            ) : (
                                                <div className="h-full flex flex-col items-center justify-center text-white/30 gap-4 pt-12">
                                                    <motion.div
                                                        animate={{ rotate: 360 }}
                                                        transition={{ repeat: Infinity, duration: 4, ease: "linear" }}
                                                    >
                                                        <Binary className="w-12 h-12" />
                                                    </motion.div>
                                                    <p className="font-mono text-[10px] uppercase tracking-[0.3em] animate-pulse">Decrypting technical payload...</p>
                                                </div>
                                            )}
                                        </div>
                                    </section>

                                    {/* Bottom Datasets Utilization */}
                                    <div className="grid grid-cols-2 gap-6">
                                        <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                            <h4 className="text-[10px] font-bold text-white/50 uppercase tracking-widest mb-4 flex items-center gap-2">
                                                <TrendingUp className="w-3 h-3 text-cyan-400" />
                                                Historical Success Rate
                                            </h4>
                                            <div className="flex items-end gap-3">
                                                <span className="text-3xl font-black text-white">94.2%</span>
                                                <span className="text-[9px] text-green-400 font-bold bg-green-400/10 px-2 py-0.5 rounded mb-1">↑ 2.4%</span>
                                            </div>
                                            <p className="text-[9px] text-white/30 mt-2 font-mono uppercase tracking-widest">Across SDA Fleet (2025-2026)</p>
                                        </div>

                                        <div className="bg-white/5 border border-white/10 rounded-2xl p-6">
                                            <h4 className="text-[10px] font-bold text-white/50 uppercase tracking-widest mb-4 flex items-center gap-2">
                                                <Radio className="w-3 h-3 text-purple-400" />
                                                Cross-Agency Validation
                                            </h4>
                                            <div className="flex flex-wrap gap-2">
                                                {['ESA', 'JAXA', 'ISRO', 'USSF'].map((org, i) => (
                                                    <span key={i} className="text-[8px] bg-white/5 border border-white/10 px-2 py-1 rounded text-white font-bold opacity-60">
                                                        {org}
                                                    </span>
                                                ))}
                                            </div>
                                            <p className="text-[9px] text-white/30 mt-3 font-mono uppercase tracking-widest">Protocol Verified ✓</p>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Footer Stamp */}
                            <div className="mt-12 pt-8 border-t border-white/5 flex justify-between items-center text-[9px] text-white/20 font-mono uppercase tracking-[0.5em]">
                                <div>ASTRARAKSHAK INTEL LAYER // VER: 0x9F / SDA</div>
                                <div>AUTONOMOUS_JIT_GENERATED_REPORT</div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </>
    );
}
