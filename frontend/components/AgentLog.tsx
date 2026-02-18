'use client';

import { useRef, useEffect, memo, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Terminal, Cpu, Bot, Shield, AlertTriangle, CheckCircle, Info } from 'lucide-react';

interface AgentMessage {
  agent: string;
  type: string;
  content: string;
  timestamp: string;
}

interface AgentLogProps {
  messages: AgentMessage[];
}

const AgentIcon = ({ agent, type }: { agent: string, type: string }) => {
  if (type === 'error' || type === 'warning') return <AlertTriangle className="w-3.5 h-3.5 text-rose-500" />;
  if (type === 'result') return <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />;

  switch (agent) {
    case 'Telemetry Ingest': return <Terminal className="w-3.5 h-3.5 text-blue-400" />;
    case 'Diagnostics Agent': return <Cpu className="w-3.5 h-3.5 text-cyan-400" />;
    case 'Recovery Agent': return <Bot className="w-3.5 h-3.5 text-purple-400" />;
    case 'Safety Guard Agent': return <Shield className="w-3.5 h-3.5 text-emerald-400" />;
    default: return <Info className="w-3.5 h-3.5 text-gray-400" />;
  }
};

const AgentLog = memo(({ messages }: AgentLogProps) => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [sessionId, setSessionId] = useState('');
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    setSessionId(Math.random().toString(36).substring(7).toUpperCase());
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  if (!mounted) return null; // Prevent hydration mismatch by wait for mount

  return (
    <div className="flex flex-col h-full bg-black/40 rounded-xl border border-white/5 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-white/5 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Terminal className="w-3 h-3 text-accent" />
          <span className="text-[10px] font-orbitron font-bold tracking-widest text-gray-400 uppercase">Neural Context Log</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-1 h-1 rounded-full bg-success animate-pulse" />
          <span className="text-[9px] font-mono text-success/70 tracking-tighter">THREAD_ACTIVE</span>
        </div>
      </div>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-4 space-y-3 custom-scrollbar font-mono text-[11px] leading-relaxed"
      >
        <AnimatePresence initial={false}>
          {messages.map((msg, i) => (
            <motion.div
              key={`${msg.timestamp}-${i}`}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              className="group relative"
            >
              <div className="flex items-start gap-3">
                <div className="flex flex-col items-center gap-1 py-1">
                  <AgentIcon agent={msg.agent} type={msg.type} />
                  <div className="w-[1px] h-full bg-white/5 group-last:hidden" />
                </div>

                <div className="flex-1 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className={`font-bold tracking-tight uppercase ${msg.type === 'warning' ? 'text-rose-400' :
                      msg.type === 'result' ? 'text-emerald-400' :
                        'text-gray-300'
                      }`}>
                      {msg.agent}
                    </span>
                    <span className="text-[9px] text-gray-600">
                      {mounted && new Date(msg.timestamp).toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </span>
                  </div>
                  <p className={`text-gray-400 break-words ${msg.type === 'thinking' ? 'italic opacity-70' : ''}`}>
                    <span className="opacity-30 mr-1">&gt;</span>
                    {msg.content}
                  </p>
                </div>
              </div>
            </motion.div>
          ))}
          {messages.length === 0 && (
            <div className="flex items-center justify-center h-full text-gray-600 italic">
              Initializing agent synchronization...
            </div>
          )}
        </AnimatePresence>
      </div>

      <div className="p-2 px-4 bg-white/[0.02] border-t border-white/5 flex items-center justify-between">
        <span className="text-[9px] text-gray-500 font-mono">ID: {sessionId}</span>
        <span className="text-[9px] text-accent font-mono animate-pulse">REASONING_ENGINE_v4.2</span>
      </div>
    </div>
  );
});

AgentLog.displayName = 'AgentLog';

export default AgentLog;