'use client';

import React, { useState, useEffect } from 'react';
import { useMissionStore } from '@/store/missionStore';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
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
    Radio,
    Shield,
    CheckCircle,
    AlertTriangle,
    ChevronRight,
    ChevronDown,
    Layers,
    Activity,
    Zap,
    Thermometer,
    Battery,
    Cpu,
    Wifi,
    Server,
    Lock,
    Unlock,
    RefreshCw,
    FileDown,
    ScrollText,
    Wrench,
    ListOrdered,
    AlertOctagon,
    Play,
    Pause,
    Settings,
    Target,
    Crosshair,
    ScanLine,
    Radar
} from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface SOPStep {
    step_number: number;
    action: string;
    parameter: string;
    verification?: string;
    rollback?: string;
    timeout_seconds: number;
}

interface SOPProcedure {
    id: string;
    title: string;
    description: string;
    estimated_duration: string;
    applicable_subsystems: string[];
    revision_date: string;
    prerequisites: string[];
    safety_warnings: string[];
    steps: SOPStep[];
}

interface SOPDocument {
    id: string;
    title: string;
    abstract: string;
    authors: string[];
    center: string;
    published_date: string;
    ntrs_url: string;
    pdf_url?: string;
    subject_categories: string[];
    keywords: string[];
    procedures: SOPProcedure[];
}

/**
 * Enhanced Technical Intel: A comprehensive mission intelligence dashboard
 * with detailed SOP display, PDF generation, and professional aerospace UI
 */
export default function EnhancedTechnicalIntel() {
    const {
        workflow_status,
        nasaCitations,
        activeSOP,
        currentFault,
        reasoningLogs
    } = useMissionStore();

    const [isOpen, setIsOpen] = useState(false);
    const [activeTab, setActiveTab] = useState<'overview' | 'procedures' | 'safety' | 'technical'>('overview');
    const [sopDocument, setSopDocument] = useState<SOPDocument | null>(null);
    const [loading, setLoading] = useState(false);
    const [expandedProcedures, setExpandedProcedures] = useState<Set<string>>(new Set());
    const [downloading, setDownloading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Auto-open when we have valid data during a crisis
    useEffect(() => {
        if ((workflow_status === 'awaiting_approval' || workflow_status === 'reading_manual') && nasaCitations.length > 0) {
            generateSOPDocument();
        }
    }, [workflow_status, nasaCitations]);

    const generateSOPDocument = async () => {
        if (nasaCitations.length === 0 || !currentFault) return;
        
        setLoading(true);
        setError(null);
        
        try {
            const citation = nasaCitations[0];
            
            // Ensure we have all required fields
            const requestData = {
                fault_type: currentFault.fault_type || 'generic_fault',
                document_id: citation.id || 'unknown',
                title: citation.title || 'NASA Technical Document',
                abstract: citation.description || citation.abstract || 'No abstract available for this document.',
                center: citation.center || citation.organization || 'NASA',
                authors: citation.authors || ['NASA Technical Team'],
                published_date: citation.published_date || new Date().toISOString().split('T')[0],
                ntrs_url: citation.ntrs_url || citation.pdf_url || `https://ntrs.nasa.gov/citations/${citation.id}`,
                pdf_url: citation.pdf_url || null
            };
            
            console.log('Generating SOP document with data:', requestData);
            
            const response = await axios.post(`${API_URL}/api/sop/generate`, requestData);
            
            console.log('SOP Document generated:', response.data);
            
            setSopDocument(response.data);
            
            // Expand first procedure by default
            if (response.data.procedures && response.data.procedures.length > 0) {
                setExpandedProcedures(new Set([response.data.procedures[0].id]));
            }
            
            setIsOpen(true);
        } catch (err: any) {
            console.error('Failed to generate SOP document:', err);
            setError(err.response?.data?.detail || err.message || 'Failed to load SOP document');
        } finally {
            setLoading(false);
        }
    };

    const downloadSOP = async (format: 'txt' | 'pdf' = 'txt') => {
        if (!sopDocument) return;
        
        setDownloading(true);
        try {
            const response = await axios.get(
                `${API_URL}/api/sop/download/${sopDocument.id}?format=${format}`,
                { responseType: 'blob' }
            );
            
            const blob = new Blob([response.data], { 
                type: format === 'pdf' ? 'application/pdf' : 'text/plain' 
            });
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `NASA_SOP_${sopDocument.id}_${currentFault?.fault_type || 'recovery'}.${format}`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
        } catch (err: any) {
            console.error('Failed to download SOP:', err);
            setError('Failed to download SOP document');
        } finally {
            setDownloading(false);
        }
    };

    const toggleProcedure = (procId: string) => {
        const newExpanded = new Set(expandedProcedures);
        if (newExpanded.has(procId)) {
            newExpanded.delete(procId);
        } else {
            newExpanded.add(procId);
        }
        setExpandedProcedures(newExpanded);
    };

    const getSubsystemIcon = (subsystem: string) => {
        const lower = subsystem.toLowerCase();
        if (lower.includes('power') || lower.includes('battery')) return Battery;
        if (lower.includes('thermal')) return Thermometer;
        if (lower.includes('attitude') || lower.includes('control')) return Crosshair;
        if (lower.includes('communication')) return Wifi;
        if (lower.includes('propulsion')) return Zap;
        if (lower.includes('computer') || lower.includes('data')) return Cpu;
        return Server;
    };

    const getFaultSeverityColor = (faultType: string) => {
        const critical = ['thermal_runaway', 'battery_fault', 'power_bus_fault'];
        const warning = ['voltage_drop', 'thermal_anomaly', 'reaction_wheel_fault'];
        
        if (critical.some(f => faultType?.toLowerCase().includes(f))) return 'text-red-400 border-red-500/30 bg-red-500/20';
        if (warning.some(f => faultType?.toLowerCase().includes(f))) return 'text-amber-400 border-amber-500/30 bg-amber-500/20';
        return 'text-cyan-400 border-cyan-500/30 bg-cyan-500/20';
    };

    if (nasaCitations.length === 0 && !sopDocument) return null;

    const citation = nasaCitations[0];

    return (
        <>
            {/* Toggle Button (Floating) */}
            <motion.button
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                onClick={() => {
                    if (!sopDocument && nasaCitations.length > 0) {
                        generateSOPDocument();
                    } else {
                        setIsOpen(true);
                    }
                }}
                className="fixed bottom-24 left-1/2 -translate-x-1/2 bg-gradient-to-r from-cyan-600 to-blue-600 text-white px-6 py-3 rounded-full border border-cyan-400/50 shadow-[0_0_30px_rgba(8,145,178,0.4)] backdrop-blur-xl flex items-center gap-2 z-[55] hover:scale-105 transition-all font-bold uppercase tracking-widest text-[10px] group"
            >
                {loading ? (
                    <>
                        <RefreshCw className="w-4 h-4 animate-spin" />
                        Generating SOP...
                    </>
                ) : (
                    <>
                        <BookOpen className="w-4 h-4 group-hover:animate-pulse" />
                        Mission Intel Report
                        {sopDocument && (
                            <span className="ml-2 px-2 py-0.5 bg-white/20 rounded-full text-[8px]">
                                {sopDocument.procedures.length} Procedures
                            </span>
                        )}
                    </>
                )}
            </motion.button>

            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 z-[100] bg-black/95 backdrop-blur-2xl overflow-hidden"
                    >
                        {/* Header */}
                        <div className="h-16 border-b border-white/10 bg-black/50 flex items-center justify-between px-6">
                            <div className="flex items-center gap-4">
                                <div className="p-2 bg-cyan-500/20 rounded-lg border border-cyan-500/30">
                                    <Database className="w-5 h-5 text-cyan-400" />
                                </div>
                                <div>
                                    <div className="flex items-center gap-2">
                                        <span className="text-[10px] text-cyan-400 uppercase tracking-widest">NASA NTRS Technical Intelligence</span>
                                        <span className="px-2 py-0.5 bg-cyan-500/20 rounded text-[8px] text-cyan-400">LIVE</span>
                                    </div>
                                    <h1 className="text-sm font-bold text-white">
                                        {sopDocument?.title || citation?.title || 'Mission Intel Report'}
                                    </h1>
                                </div>
                            </div>
                            
                            <div className="flex items-center gap-3">
                                {/* Download Buttons */}
                                {sopDocument && (
                                    <>
                                        <button
                                            onClick={() => downloadSOP('txt')}
                                            disabled={downloading}
                                            className="flex items-center gap-2 px-4 py-2 bg-white/10 text-white border border-white/20 rounded-lg hover:bg-white/20 transition-all text-[10px] font-bold uppercase tracking-wider"
                                        >
                                            <FileDown className="w-4 h-4" />
                                            {downloading ? '...' : 'TXT'}
                                        </button>
                                        <a
                                            href={sopDocument?.ntrs_url || citation?.ntrs_url || citation?.pdf_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="flex items-center gap-2 px-4 py-2 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded-lg hover:bg-cyan-500/30 transition-all text-[10px] font-bold uppercase tracking-wider"
                                        >
                                            <ExternalLink className="w-4 h-4" />
                                            NASA NTRS
                                        </a>
                                    </>
                                )}
                                <button
                                    onClick={() => setIsOpen(false)}
                                    className="p-2 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-white transition-all"
                                >
                                    <X className="w-5 h-5" />
                                </button>
                            </div>
                        </div>

                        {/* Error Display */}
                        {error && (
                            <div className="mx-6 mt-4 p-4 bg-red-500/10 border border-red-500/30 rounded-lg">
                                <div className="flex items-center gap-2 text-red-400">
                                    <AlertTriangle className="w-4 h-4" />
                                    <span className="text-sm">{error}</span>
                                </div>
                            </div>
                        )}

                        <div className="flex h-[calc(100vh-64px)]">
                            {/* Sidebar */}
                            <div className="w-80 border-r border-white/10 bg-black/30 p-6 overflow-y-auto">
                                {/* Fault Info */}
                                <div className="mb-6 p-4 bg-red-500/5 border border-red-500/20 rounded-xl">
                                    <h3 className="text-[10px] text-red-400 uppercase tracking-widest font-bold mb-2">
                                        Target Fault
                                    </h3>
                                    <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase ${getFaultSeverityColor(currentFault?.fault_type || '')}`}>
                                        <Target className="w-3 h-3" />
                                        {currentFault?.fault_type?.replace(/_/g, ' ') || 'Unknown Fault'}
                                    </div>
                                </div>

                                {/* Document Info */}
                                {sopDocument && (
                                    <div className="mb-6">
                                        <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                            Document Information
                                        </h3>
                                        <div className="space-y-3">
                                            <div className="flex items-start gap-2">
                                                <Globe className="w-4 h-4 text-cyan-400 mt-0.5" />
                                                <div>
                                                    <p className="text-[9px] text-white/40 uppercase">NASA Center</p>
                                                    <p className="text-xs text-white/80">{sopDocument.center}</p>
                                                </div>
                                            </div>
                                            <div className="flex items-start gap-2">
                                                <Clock className="w-4 h-4 text-cyan-400 mt-0.5" />
                                                <div>
                                                    <p className="text-[9px] text-white/40 uppercase">Published</p>
                                                    <p className="text-xs text-white/80">{sopDocument.published_date}</p>
                                                </div>
                                            </div>
                                            <div className="flex items-start gap-2">
                                                <FileText className="w-4 h-4 text-cyan-400 mt-0.5" />
                                                <div>
                                                    <p className="text-[9px] text-white/40 uppercase">Document ID</p>
                                                    <p className="text-xs text-white/80 font-mono">{sopDocument.id}</p>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {/* Keywords */}
                                {sopDocument?.keywords && (
                                    <div className="mb-6">
                                        <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                            Technical Keywords
                                        </h3>
                                        <div className="flex flex-wrap gap-1.5">
                                            {sopDocument.keywords.slice(0, 10).map((keyword, i) => (
                                                <span
                                                    key={i}
                                                    className="px-2 py-1 bg-cyan-500/10 border border-cyan-500/20 rounded text-[9px] text-cyan-400"
                                                >
                                                    {keyword}
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Procedures List */}
                                {sopDocument?.procedures && (
                                    <div>
                                        <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                            Recovery Procedures ({sopDocument.procedures.length})
                                        </h3>
                                        <div className="space-y-2">
                                            {sopDocument.procedures.map((proc) => (
                                                <button
                                                    key={proc.id}
                                                    onClick={() => {
                                                        setActiveTab('procedures');
                                                        toggleProcedure(proc.id);
                                                    }}
                                                    className={`w-full text-left p-3 rounded-lg border transition-all ${
                                                        expandedProcedures.has(proc.id)
                                                            ? 'bg-cyan-500/10 border-cyan-500/30'
                                                            : 'bg-white/5 border-white/10 hover:bg-white/10'
                                                    }`}
                                                >
                                                    <p className="text-[10px] text-white/80 font-medium line-clamp-2">
                                                        {proc.title}
                                                    </p>
                                                    <p className="text-[9px] text-white/40 mt-1">
                                                        {proc.steps.length} steps • {proc.estimated_duration}
                                                    </p>
                                                </button>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Reasoning Logs */}
                                {reasoningLogs.length > 0 && (
                                    <div className="mt-6">
                                        <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                            Agent Reasoning Log
                                        </h3>
                                        <div className="space-y-1 max-h-40 overflow-y-auto">
                                            {reasoningLogs.slice(-5).map((log, i) => (
                                                <div key={i} className="text-[9px] text-white/50 font-mono p-2 bg-white/5 rounded">
                                                    {log}
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Main Content */}
                            <div className="flex-1 overflow-y-auto">
                                {/* Tabs */}
                                <div className="sticky top-0 bg-black/80 backdrop-blur-md border-b border-white/10 px-6 py-3 flex gap-6 z-10">
                                    {(['overview', 'procedures', 'safety', 'technical'] as const).map((tab) => (
                                        <button
                                            key={tab}
                                            onClick={() => setActiveTab(tab)}
                                            className={`text-[11px] font-bold uppercase tracking-widest transition-all flex items-center gap-2 ${
                                                activeTab === tab
                                                    ? 'text-cyan-400 border-b-2 border-cyan-400 pb-1'
                                                    : 'text-white/40 hover:text-white/60'
                                            }`}
                                        >
                                            {tab === 'overview' && <Activity className="w-3 h-3" />}
                                            {tab === 'procedures' && <ListOrdered className="w-3 h-3" />}
                                            {tab === 'safety' && <Shield className="w-3 h-3" />}
                                            {tab === 'technical' && <Cpu className="w-3 h-3" />}
                                            {tab}
                                        </button>
                                    ))}
                                </div>

                                <div className="p-8 max-w-5xl">
                                    {/* Loading State */}
                                    {loading && (
                                        <div className="flex flex-col items-center justify-center py-20">
                                            <motion.div
                                                animate={{ rotate: 360 }}
                                                transition={{ repeat: Infinity, duration: 2, ease: "linear" }}
                                            >
                                                <Binary className="w-16 h-16 text-cyan-400" />
                                            </motion.div>
                                            <p className="mt-4 text-white/40 text-sm uppercase tracking-widest">
                                                Generating Mission SOP...
                                            </p>
                                        </div>
                                    )}

                                    {/* Content */}
                                    {!loading && sopDocument && (
                                        <>
                                            {/* Title Section */}
                                            <div className="mb-8">
                                                <div className="flex items-center gap-2 mb-4">
                                                    <span className={`px-3 py-1 rounded-full text-[9px] font-bold uppercase tracking-wider ${getFaultSeverityColor(currentFault?.fault_type || '')}`}>
                                                        Target: {currentFault?.fault_type?.replace(/_/g, ' ') || 'Unknown'}
                                                    </span>
                                                    <span className="px-3 py-1 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded-full text-[9px] font-bold uppercase tracking-wider">
                                                        NASA STI Document
                                                    </span>
                                                    <span className="px-3 py-1 bg-purple-500/20 text-purple-400 border border-purple-500/30 rounded-full text-[9px] font-bold uppercase tracking-wider">
                                                        {sopDocument.subject_categories[0] || 'Technical'}
                                                    </span>
                                                </div>
                                                <h1 className="text-3xl font-bold text-white leading-tight mb-4">
                                                    {sopDocument.title}
                                                </h1>
                                                <p className="text-white/60 text-base leading-relaxed">
                                                    {sopDocument.abstract}
                                                </p>
                                            </div>

                                            {/* Overview Tab */}
                                            {activeTab === 'overview' && (
                                                <motion.div
                                                    initial={{ opacity: 0, y: 10 }}
                                                    animate={{ opacity: 1, y: 0 }}
                                                    className="space-y-6"
                                                >
                                                    {/* Procedure Cards */}
                                                    <div className="grid grid-cols-2 gap-4">
                                                        {sopDocument.procedures.map((proc, i) => (
                                                            <motion.div
                                                                key={proc.id}
                                                                initial={{ opacity: 0, y: 20 }}
                                                                animate={{ opacity: 1, y: 0 }}
                                                                transition={{ delay: i * 0.1 }}
                                                                className="bg-white/5 border border-white/10 rounded-xl p-5 hover:border-cyan-500/30 transition-all cursor-pointer group"
                                                                onClick={() => {
                                                                    setActiveTab('procedures');
                                                                    toggleProcedure(proc.id);
                                                                }}
                                                            >
                                                                <div className="flex items-center justify-between mb-3">
                                                                    <span className="px-2 py-0.5 bg-cyan-500/20 text-cyan-400 rounded text-[9px] font-bold">
                                                                        {proc.id}
                                                                    </span>
                                                                    <ChevronRight className="w-4 h-4 text-white/20 group-hover:text-cyan-400 transition-colors" />
                                                                </div>
                                                                <h3 className="text-sm font-bold text-white mb-2 group-hover:text-cyan-400 transition-colors">
                                                                    {proc.title}
                                                                </h3>
                                                                <p className="text-[10px] text-white/40 line-clamp-2 mb-3">
                                                                    {proc.description}
                                                                </p>
                                                                <div className="flex items-center gap-4 text-[9px] text-white/30">
                                                                    <span className="flex items-center gap-1">
                                                                        <Clock className="w-3 h-3" />
                                                                        {proc.estimated_duration}
                                                                    </span>
                                                                    <span className="flex items-center gap-1">
                                                                        <ListOrdered className="w-3 h-3" />
                                                                        {proc.steps.length} steps
                                                                    </span>
                                                                </div>
                                                            </motion.div>
                                                        ))}
                                                    </div>

                                                    {/* Applicable Subsystems */}
                                                    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
                                                        <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
                                                            <Layers className="w-4 h-4 text-purple-400" />
                                                            Applicable Subsystems
                                                        </h3>
                                                        <div className="flex flex-wrap gap-2">
                                                            {Array.from(new Set(sopDocument.procedures.flatMap(p => p.applicable_subsystems))).map((sub, i) => {
                                                                const Icon = getSubsystemIcon(sub);
                                                                return (
                                                                    <div
                                                                        key={i}
                                                                        className="flex items-center gap-2 px-3 py-2 bg-purple-500/10 border border-purple-500/20 rounded-lg"
                                                                    >
                                                                        <Icon className="w-3 h-3 text-purple-400" />
                                                                        <span className="text-[10px] text-purple-400">{sub}</span>
                                                                    </div>
                                                                );
                                                            })}
                                                        </div>
                                                    </div>

                                                    {/* Document Metadata */}
                                                    <div className="grid grid-cols-3 gap-4">
                                                        <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                                                            <h4 className="text-[10px] text-white/40 uppercase tracking-widest mb-2">Authors</h4>
                                                            <p className="text-xs text-white/70">{sopDocument.authors.slice(0, 2).join(', ')}</p>
                                                        </div>
                                                        <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                                                            <h4 className="text-[10px] text-white/40 uppercase tracking-widest mb-2">Center</h4>
                                                            <p className="text-xs text-white/70">{sopDocument.center}</p>
                                                        </div>
                                                        <div className="bg-white/5 border border-white/10 rounded-xl p-4">
                                                            <h4 className="text-[10px] text-white/40 uppercase tracking-widest mb-2">Revision</h4>
                                                            <p className="text-xs text-white/70">{sopDocument.procedures[0]?.revision_date || 'N/A'}</p>
                                                        </div>
                                                    </div>
                                                </motion.div>
                                            )}

                                            {/* Procedures Tab */}
                                            {activeTab === 'procedures' && (
                                                <motion.div
                                                    initial={{ opacity: 0, y: 10 }}
                                                    animate={{ opacity: 1, y: 0 }}
                                                    className="space-y-6"
                                                >
                                                    {sopDocument.procedures.map((proc) => (
                                                        <div
                                                            key={proc.id}
                                                            className="bg-white/5 border border-white/10 rounded-xl overflow-hidden"
                                                        >
                                                            {/* Procedure Header */}
                                                            <button
                                                                onClick={() => toggleProcedure(proc.id)}
                                                                className="w-full p-6 flex items-start justify-between hover:bg-white/5 transition-all"
                                                            >
                                                                <div className="flex-1 text-left">
                                                                    <div className="flex items-center gap-2 mb-2">
                                                                        <span className="px-2 py-0.5 bg-cyan-500/20 text-cyan-400 rounded text-[9px] font-bold">
                                                                            {proc.id}
                                                                        </span>
                                                                        <span className="text-[9px] text-white/40">
                                                                            Rev. {proc.revision_date}
                                                                        </span>
                                                                    </div>
                                                                    <h3 className="text-lg font-bold text-white mb-2">
                                                                        {proc.title}
                                                                    </h3>
                                                                    <p className="text-sm text-white/60">
                                                                        {proc.description}
                                                                    </p>
                                                                </div>
                                                                <div className="ml-4">
                                                                    {expandedProcedures.has(proc.id) ? (
                                                                        <ChevronDown className="w-5 h-5 text-cyan-400" />
                                                                    ) : (
                                                                        <ChevronRight className="w-5 h-5 text-white/40" />
                                                                    )}
                                                                </div>
                                                            </button>

                                                            {/* Procedure Details */}
                                                            <AnimatePresence>
                                                                {expandedProcedures.has(proc.id) && (
                                                                    <motion.div
                                                                        initial={{ height: 0 }}
                                                                        animate={{ height: 'auto' }}
                                                                        exit={{ height: 0 }}
                                                                        className="overflow-hidden"
                                                                    >
                                                                        <div className="border-t border-white/10 p-6">
                                                                            {/* Prerequisites */}
                                                                            <div className="mb-6">
                                                                                <h4 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3 flex items-center gap-2">
                                                                                    <CheckCircle className="w-3 h-3 text-green-400" />
                                                                                    Prerequisites
                                                                                </h4>
                                                                                <div className="grid grid-cols-2 gap-2">
                                                                                    {proc.prerequisites.map((prereq, i) => (
                                                                                        <div
                                                                                            key={i}
                                                                                            className="flex items-center gap-2 text-[10px] text-white/60 bg-white/5 p-2 rounded"
                                                                                        >
                                                                                            <CheckCircle className="w-3 h-3 text-green-400" />
                                                                                            {prereq}
                                                                                        </div>
                                                                                    ))}
                                                                                </div>
                                                                            </div>

                                                                            {/* Steps */}
                                                                            <div className="space-y-4">
                                                                                <h4 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3 flex items-center gap-2">
                                                                                    <ListOrdered className="w-3 h-3 text-cyan-400" />
                                                                                    Procedure Steps
                                                                                </h4>
                                                                                {proc.steps.map((step) => (
                                                                                    <div
                                                                                        key={step.step_number}
                                                                                        className="bg-black/40 rounded-lg p-4 border border-white/5 hover:border-cyan-500/20 transition-all"
                                                                                    >
                                                                                        <div className="flex items-start gap-4">
                                                                                            <div className="w-8 h-8 rounded-full bg-cyan-500/20 border border-cyan-500/30 flex items-center justify-center flex-shrink-0">
                                                                                                <span className="text-xs font-bold text-cyan-400">
                                                                                                    {step.step_number}
                                                                                                </span>
                                                                                            </div>
                                                                                            <div className="flex-1">
                                                                                                <h5 className="text-sm font-bold text-white mb-2">
                                                                                                    {step.action}
                                                                                                </h5>
                                                                                                <div className="bg-cyan-500/5 rounded p-3 mb-3 border border-cyan-500/10">
                                                                                                    <p className="text-[10px] text-cyan-400/60 uppercase mb-1">
                                                                                                        Parameter / Command
                                                                                                    </p>
                                                                                                    <p className="text-xs text-cyan-200 font-mono">
                                                                                                        {step.parameter}
                                                                                                    </p>
                                                                                                </div>
                                                                                                <div className="grid grid-cols-2 gap-3">
                                                                                                    {step.verification && (
                                                                                                        <div className="flex items-start gap-2 bg-green-500/5 p-2 rounded border border-green-500/10">
                                                                                                            <CheckCircle className="w-3 h-3 text-green-400 mt-0.5" />
                                                                                                            <div>
                                                                                                                <p className="text-[9px] text-green-400/60 uppercase">
                                                                                                                    Verification
                                                                                                                </p>
                                                                                                                <p className="text-[10px] text-green-200/80">
                                                                                                                    {step.verification}
                                                                                                                </p>
                                                                                                            </div>
                                                                                                        </div>
                                                                                                    )}
                                                                                                    {step.rollback && step.rollback !== 'N/A' && (
                                                                                                        <div className="flex items-start gap-2 bg-amber-500/5 p-2 rounded border border-amber-500/10">
                                                                                                            <Unlock className="w-3 h-3 text-amber-400 mt-0.5" />
                                                                                                            <div>
                                                                                                                <p className="text-[9px] text-amber-400/60 uppercase">
                                                                                                                    Rollback
                                                                                                                </p>
                                                                                                                <p className="text-[10px] text-amber-200/80">
                                                                                                                    {step.rollback}
                                                                                                                </p>
                                                                                                            </div>
                                                                                                        </div>
                                                                                                    )}
                                                                                                </div>
                                                                                                <div className="mt-2 flex items-center gap-2 text-[9px] text-white/30">
                                                                                                    <Clock className="w-3 h-3" />
                                                                                                    Timeout: {step.timeout_seconds}s
                                                                                                </div>
                                                                                            </div>
                                                                                        </div>
                                                                                    </div>
                                                                                ))}
                                                                            </div>
                                                                        </div>
                                                                    </motion.div>
                                                                )}
                                                            </AnimatePresence>
                                                        </div>
                                                    ))}
                                                </motion.div>
                                            )}

                                            {/* Safety Tab */}
                                            {activeTab === 'safety' && (
                                                <motion.div
                                                    initial={{ opacity: 0, y: 10 }}
                                                    animate={{ opacity: 1, y: 0 }}
                                                    className="space-y-6"
                                                >
                                                    {sopDocument.procedures.map((proc) => (
                                                        <div
                                                            key={proc.id}
                                                            className="bg-red-500/5 border border-red-500/20 rounded-xl p-6"
                                                        >
                                                            <h3 className="text-sm font-bold text-red-400 mb-4 flex items-center gap-2">
                                                                <AlertOctagon className="w-4 h-4" />
                                                                {proc.title}
                                                            </h3>
                                                            <div className="space-y-3">
                                                                {proc.safety_warnings.map((warning, i) => (
                                                                    <div
                                                                        key={i}
                                                                        className="flex items-start gap-3 bg-red-500/10 rounded-lg p-4 border border-red-500/20"
                                                                    >
                                                                        <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
                                                                        <p className="text-sm text-red-100/80">
                                                                            {warning}
                                                                        </p>
                                                                    </div>
                                                                ))}
                                                            </div>
                                                        </div>
                                                    ))}
                                                </motion.div>
                                            )}

                                            {/* Technical Tab */}
                                            {activeTab === 'technical' && (
                                                <motion.div
                                                    initial={{ opacity: 0, y: 10 }}
                                                    animate={{ opacity: 1, y: 0 }}
                                                    className="space-y-6"
                                                >
                                                    {/* Subject Categories */}
                                                    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
                                                        <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
                                                            <Tag className="w-4 h-4 text-purple-400" />
                                                            Subject Categories
                                                        </h3>
                                                        <div className="flex flex-wrap gap-2">
                                                            {sopDocument.subject_categories.map((cat, i) => (
                                                                <span
                                                                    key={i}
                                                                    className="px-3 py-1.5 bg-purple-500/10 border border-purple-500/20 rounded-lg text-[10px] text-purple-400"
                                                                >
                                                                    {cat}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>

                                                    {/* Keywords */}
                                                    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
                                                        <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
                                                            <Database className="w-4 h-4 text-cyan-400" />
                                                            Technical Keywords
                                                        </h3>
                                                        <div className="flex flex-wrap gap-2">
                                                            {sopDocument.keywords.map((keyword, i) => (
                                                                <span
                                                                    key={i}
                                                                    className="px-2 py-1 bg-cyan-500/10 border border-cyan-500/20 rounded text-[10px] text-cyan-400"
                                                                >
                                                                    {keyword}
                                                                </span>
                                                            ))}
                                                        </div>
                                                    </div>

                                                    {/* Document References */}
                                                    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
                                                        <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
                                                            <ExternalLink className="w-4 h-4 text-green-400" />
                                                            References
                                                        </h3>
                                                        <div className="space-y-3">
                                                            <a
                                                                href={sopDocument.ntrs_url}
                                                                target="_blank"
                                                                rel="noopener noreferrer"
                                                                className="flex items-center gap-3 p-3 bg-white/5 rounded-lg hover:bg-white/10 transition-all group"
                                                            >
                                                                <Globe className="w-4 h-4 text-cyan-400" />
                                                                <div className="flex-1">
                                                                    <p className="text-xs text-white group-hover:text-cyan-400 transition-colors">
                                                                        NASA NTRS Document Page
                                                                    </p>
                                                                    <p className="text-[9px] text-white/40 font-mono truncate">
                                                                        {sopDocument.ntrs_url}
                                                                    </p>
                                                                </div>
                                                                <ExternalLink className="w-3 h-3 text-white/20 group-hover:text-cyan-400" />
                                                            </a>
                                                            {sopDocument.pdf_url && (
                                                                <a
                                                                    href={sopDocument.pdf_url}
                                                                    target="_blank"
                                                                    rel="noopener noreferrer"
                                                                    className="flex items-center gap-3 p-3 bg-white/5 rounded-lg hover:bg-white/10 transition-all group"
                                                                >
                                                                    <FileText className="w-4 h-4 text-red-400" />
                                                                    <div className="flex-1">
                                                                        <p className="text-xs text-white group-hover:text-red-400 transition-colors">
                                                                            Original NASA PDF
                                                                        </p>
                                                                        <p className="text-[9px] text-white/40 font-mono truncate">
                                                                            {sopDocument.pdf_url}
                                                                        </p>
                                                                    </div>
                                                                    <ExternalLink className="w-3 h-3 text-white/20 group-hover:text-red-400" />
                                                                </a>
                                                            )}
                                                        </div>
                                                    </div>
                                                </motion.div>
                                            )}
                                        </>
                                    )}

                                    {/* No Data State */}
                                    {!loading && !sopDocument && !error && (
                                        <div className="flex flex-col items-center justify-center py-20">
                                            <BookOpen className="w-16 h-16 text-white/10 mb-4" />
                                            <p className="text-white/40 text-sm">No SOP document available</p>
                                            <button
                                                onClick={generateSOPDocument}
                                                className="mt-4 px-4 py-2 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded-lg text-xs font-bold uppercase tracking-wider hover:bg-cyan-500/30 transition-all"
                                            >
                                                Generate SOP
                                            </button>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>

                        {/* Footer */}
                        <div className="absolute bottom-0 left-0 right-0 h-8 bg-gradient-to-t from-black to-transparent pointer-events-none" />
                    </motion.div>
                )}
            </AnimatePresence>
        </>
    );
}
