'use client';

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useMissionStore } from '@/store/missionStore';
import axios from 'axios';
import {
    FileText,
    Download,
    BookOpen,
    AlertTriangle,
    CheckCircle,
    Clock,
    ChevronRight,
    ChevronDown,
    X,
    ExternalLink,
    Shield,
    ListOrdered,
    AlertOctagon,
    User,
    Building,
    Calendar,
    Tag,
    Layers,
    Activity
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

export default function SOPDocumentViewer() {
    const { nasaCitations, currentFault, workflow_status } = useMissionStore();
    const [isOpen, setIsOpen] = useState(false);
    const [sopDocument, setSopDocument] = useState<SOPDocument | null>(null);
    const [loading, setLoading] = useState(false);
    const [expandedProcedures, setExpandedProcedures] = useState<Set<string>>(new Set());
    const [activeTab, setActiveTab] = useState<'overview' | 'procedures' | 'safety'>('overview');
    const [downloading, setDownloading] = useState(false);

    // Auto-open when we have valid data during a crisis
    useEffect(() => {
        if (workflow_status === 'awaiting_approval' && nasaCitations.length > 0 && !sopDocument) {
            generateSOPDocument();
        }
    }, [workflow_status, nasaCitations]);

    const generateSOPDocument = async () => {
        if (nasaCitations.length === 0 || !currentFault) return;
        
        setLoading(true);
        try {
            const citation = nasaCitations[0];
            const response = await axios.post(`${API_URL}/api/sop/generate`, {
                fault_type: currentFault.fault_type,
                document_id: citation.id,
                title: citation.title,
                abstract: citation.description || citation.abstract || 'No abstract available',
                center: citation.center || citation.organization || 'NASA',
                authors: citation.authors || ['NASA Technical Team'],
                published_date: citation.published_date || 'Unknown',
                ntrs_url: citation.ntrs_url || citation.pdf_url || `https://ntrs.nasa.gov/citations/${citation.id}`,
                pdf_url: citation.pdf_url
            });
            
            setSopDocument(response.data);
            // Expand first procedure by default
            if (response.data.procedures.length > 0) {
                setExpandedProcedures(new Set([response.data.procedures[0].id]));
            }
            setIsOpen(true);
        } catch (error) {
            console.error('Failed to generate SOP document:', error);
        } finally {
            setLoading(false);
        }
    };

    const downloadSOP = async () => {
        if (!sopDocument) return;
        
        setDownloading(true);
        try {
            const response = await axios.get(
                `${API_URL}/api/sop/download/${sopDocument.id}?format=txt`,
                { responseType: 'blob' }
            );
            
            const blob = new Blob([response.data], { type: 'text/plain' });
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `SOP_${sopDocument.id}_${currentFault?.fault_type || 'recovery'}.txt`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Failed to download SOP:', error);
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

    if (nasaCitations.length === 0 && !sopDocument) return null;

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
                className="fixed bottom-24 right-8 bg-gradient-to-r from-cyan-600 to-blue-600 text-white px-6 py-3 rounded-full border border-cyan-400/50 shadow-[0_0_30px_rgba(8,145,178,0.4)] backdrop-blur-xl flex items-center gap-2 z-[55] hover:scale-105 transition-all font-bold uppercase tracking-widest text-[10px] group"
            >
                <BookOpen className="w-4 h-4 group-hover:animate-pulse" />
                {loading ? 'Generating SOP...' : 'View SOP Document'}
                {sopDocument && (
                    <span className="ml-2 px-2 py-0.5 bg-white/20 rounded-full text-[8px]">
                        {sopDocument.procedures.length} Procedures
                    </span>
                )}
            </motion.button>

            <AnimatePresence>
                {isOpen && sopDocument && (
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
                                    <FileText className="w-5 h-5 text-cyan-400" />
                                </div>
                                <div>
                                    <h1 className="text-sm font-bold text-white uppercase tracking-wider">
                                        NASA Standard Operating Procedure
                                    </h1>
                                    <p className="text-[10px] text-white/40 font-mono">
                                        Document ID: {sopDocument.id} | Generated: {new Date().toLocaleDateString()}
                                    </p>
                                </div>
                            </div>
                            <div className="flex items-center gap-3">
                                <button
                                    onClick={downloadSOP}
                                    disabled={downloading}
                                    className="flex items-center gap-2 px-4 py-2 bg-green-500/20 text-green-400 border border-green-500/30 rounded-lg hover:bg-green-500/30 transition-all text-[10px] font-bold uppercase tracking-wider"
                                >
                                    <Download className="w-4 h-4" />
                                    {downloading ? 'Downloading...' : 'Download SOP'}
                                </button>
                                <a
                                    href={sopDocument.ntrs_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-center gap-2 px-4 py-2 bg-white/10 text-white border border-white/20 rounded-lg hover:bg-white/20 transition-all text-[10px] font-bold uppercase tracking-wider"
                                >
                                    <ExternalLink className="w-4 h-4" />
                                    NASA NTRS
                                </a>
                                <button
                                    onClick={() => setIsOpen(false)}
                                    className="p-2 bg-white/5 hover:bg-white/10 rounded-lg border border-white/10 text-white transition-all"
                                >
                                    <X className="w-5 h-5" />
                                </button>
                            </div>
                        </div>

                        <div className="flex h-[calc(100vh-64px)]">
                            {/* Sidebar */}
                            <div className="w-80 border-r border-white/10 bg-black/30 p-6 overflow-y-auto">
                                {/* Document Info */}
                                <div className="mb-6">
                                    <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                        Document Information
                                    </h3>
                                    <div className="space-y-3">
                                        <div className="flex items-start gap-2">
                                            <Building className="w-4 h-4 text-cyan-400 mt-0.5" />
                                            <div>
                                                <p className="text-[9px] text-white/40 uppercase">NASA Center</p>
                                                <p className="text-xs text-white/80">{sopDocument.center}</p>
                                            </div>
                                        </div>
                                        <div className="flex items-start gap-2">
                                            <User className="w-4 h-4 text-cyan-400 mt-0.5" />
                                            <div>
                                                <p className="text-[9px] text-white/40 uppercase">Authors</p>
                                                <p className="text-xs text-white/80">{sopDocument.authors.slice(0, 2).join(', ')}</p>
                                            </div>
                                        </div>
                                        <div className="flex items-start gap-2">
                                            <Calendar className="w-4 h-4 text-cyan-400 mt-0.5" />
                                            <div>
                                                <p className="text-[9px] text-white/40 uppercase">Published</p>
                                                <p className="text-xs text-white/80">{sopDocument.published_date}</p>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                {/* Keywords */}
                                <div className="mb-6">
                                    <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                        Keywords
                                    </h3>
                                    <div className="flex flex-wrap gap-1.5">
                                        {sopDocument.keywords.slice(0, 8).map((keyword, i) => (
                                            <span
                                                key={i}
                                                className="px-2 py-1 bg-cyan-500/10 border border-cyan-500/20 rounded text-[9px] text-cyan-400"
                                            >
                                                {keyword}
                                            </span>
                                        ))}
                                    </div>
                                </div>

                                {/* Subject Categories */}
                                <div className="mb-6">
                                    <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                        Subject Categories
                                    </h3>
                                    <div className="space-y-1.5">
                                        {sopDocument.subject_categories.map((cat, i) => (
                                            <div key={i} className="flex items-center gap-2 text-[10px] text-white/60">
                                                <Tag className="w-3 h-3 text-purple-400" />
                                                {cat}
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                {/* Procedures List */}
                                <div>
                                    <h3 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                        Procedures ({sopDocument.procedures.length})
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
                            </div>

                            {/* Main Content */}
                            <div className="flex-1 overflow-y-auto">
                                {/* Tabs */}
                                <div className="sticky top-0 bg-black/80 backdrop-blur-md border-b border-white/10 px-6 py-3 flex gap-6 z-10">
                                    {(['overview', 'procedures', 'safety'] as const).map((tab) => (
                                        <button
                                            key={tab}
                                            onClick={() => setActiveTab(tab)}
                                            className={`text-[11px] font-bold uppercase tracking-widest transition-all ${
                                                activeTab === tab
                                                    ? 'text-cyan-400 border-b-2 border-cyan-400 pb-1'
                                                    : 'text-white/40 hover:text-white/60'
                                            }`}
                                        >
                                            {tab}
                                        </button>
                                    ))}
                                </div>

                                <div className="p-8 max-w-4xl">
                                    {/* Title Section */}
                                    <div className="mb-8">
                                        <div className="flex items-center gap-2 mb-4">
                                            <span className="px-3 py-1 bg-red-500/20 text-red-400 border border-red-500/30 rounded-full text-[9px] font-bold uppercase tracking-wider">
                                                Target Fault: {currentFault?.fault_type || 'Unknown'}
                                            </span>
                                            <span className="px-3 py-1 bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 rounded-full text-[9px] font-bold uppercase tracking-wider">
                                                NASA STI Document
                                            </span>
                                        </div>
                                        <h1 className="text-3xl font-bold text-white leading-tight mb-4">
                                            {sopDocument.title}
                                        </h1>
                                        <p className="text-white/60 text-base leading-relaxed italic">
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
                                            <div className="grid grid-cols-3 gap-4">
                                                {sopDocument.procedures.map((proc, i) => (
                                                    <div
                                                        key={proc.id}
                                                        className="bg-white/5 border border-white/10 rounded-xl p-4 hover:border-cyan-500/30 transition-all cursor-pointer"
                                                        onClick={() => {
                                                            setActiveTab('procedures');
                                                            toggleProcedure(proc.id);
                                                        }}
                                                    >
                                                        <div className="flex items-center gap-2 mb-3">
                                                            <Layers className="w-4 h-4 text-cyan-400" />
                                                            <span className="text-[9px] text-cyan-400 uppercase tracking-wider">
                                                                Procedure {i + 1}
                                                            </span>
                                                        </div>
                                                        <h3 className="text-sm font-bold text-white mb-2">
                                                            {proc.title}
                                                        </h3>
                                                        <p className="text-[10px] text-white/40 line-clamp-2">
                                                            {proc.description}
                                                        </p>
                                                        <div className="mt-3 pt-3 border-t border-white/5 flex justify-between text-[9px] text-white/30">
                                                            <span>{proc.steps.length} steps</span>
                                                            <span>{proc.estimated_duration}</span>
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>

                                            {/* Applicable Subsystems */}
                                            <div className="bg-white/5 border border-white/10 rounded-xl p-6">
                                                <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
                                                    <Activity className="w-4 h-4 text-purple-400" />
                                                    Applicable Subsystems
                                                </h3>
                                                <div className="flex flex-wrap gap-2">
                                                    {Array.from(new Set(sopDocument.procedures.flatMap(p => p.applicable_subsystems))).map((sub, i) => (
                                                        <span
                                                            key={i}
                                                            className="px-3 py-1.5 bg-purple-500/10 border border-purple-500/20 rounded-lg text-[10px] text-purple-400"
                                                        >
                                                            {sub}
                                                        </span>
                                                    ))}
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
                                                            <div className="mt-3 flex items-center gap-4 text-[10px] text-white/40">
                                                                <span className="flex items-center gap-1">
                                                                    <Clock className="w-3 h-3" />
                                                                    {proc.estimated_duration}
                                                                </span>
                                                                <span className="flex items-center gap-1">
                                                                    <ListOrdered className="w-3 h-3" />
                                                                    {proc.steps.length} steps
                                                                </span>
                                                            </div>
                                                        </div>
                                                        <div className="ml-4">
                                                            {expandedProcedures.has(proc.id) ? (
                                                                <ChevronDown className="w-5 h-5 text-cyan-400" />
                                                            ) : (
                                                                <ChevronRight className="w-5 h-5 text-white/40" />
                                                            )}
                                                        </div>
                                                    </button>

                                                    {/* Procedure Steps */}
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
                                                                        <h4 className="text-[10px] text-white/40 uppercase tracking-widest font-bold mb-3">
                                                                            Prerequisites
                                                                        </h4>
                                                                        <div className="grid grid-cols-2 gap-2">
                                                                            {proc.prerequisites.map((prereq, i) => (
                                                                                <div
                                                                                    key={i}
                                                                                    className="flex items-center gap-2 text-[10px] text-white/60"
                                                                                >
                                                                                    <CheckCircle className="w-3 h-3 text-green-400" />
                                                                                    {prereq}
                                                                                </div>
                                                                            ))}
                                                                        </div>
                                                                    </div>

                                                                    {/* Steps */}
                                                                    <div className="space-y-4">
                                                                        {proc.steps.map((step) => (
                                                                            <div
                                                                                key={step.step_number}
                                                                                className="bg-black/40 rounded-lg p-4 border border-white/5"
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
                                                                                        <div className="bg-white/5 rounded p-3 mb-2">
                                                                                            <p className="text-[10px] text-white/40 uppercase mb-1">
                                                                                                Parameter
                                                                                            </p>
                                                                                            <p className="text-xs text-cyan-300 font-mono">
                                                                                                {step.parameter}
                                                                                            </p>
                                                                                        </div>
                                                                                        <div className="grid grid-cols-2 gap-3">
                                                                                            {step.verification && (
                                                                                                <div className="flex items-start gap-2">
                                                                                                    <CheckCircle className="w-3 h-3 text-green-400 mt-0.5" />
                                                                                                    <div>
                                                                                                        <p className="text-[9px] text-white/40 uppercase">
                                                                                                            Verification
                                                                                                        </p>
                                                                                                        <p className="text-[10px] text-white/70">
                                                                                                            {step.verification}
                                                                                                        </p>
                                                                                                    </div>
                                                                                                </div>
                                                                                            )}
                                                                                            {step.rollback && step.rollback !== 'N/A' && (
                                                                                                <div className="flex items-start gap-2">
                                                                                                    <Shield className="w-3 h-3 text-amber-400 mt-0.5" />
                                                                                                    <div>
                                                                                                        <p className="text-[9px] text-white/40 uppercase">
                                                                                                            Rollback
                                                                                                        </p>
                                                                                                        <p className="text-[10px] text-white/70">
                                                                                                            {step.rollback}
                                                                                                        </p>
                                                                                                    </div>
                                                                                                </div>
                                                                                            )}
                                                                                        </div>
                                                                                        <div className="mt-2 text-[9px] text-white/30">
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
                                                        {proc.title} - Safety Warnings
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
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </>
    );
}
