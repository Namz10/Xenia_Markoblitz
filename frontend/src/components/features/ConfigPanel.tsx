import { useState } from "react"
import { motion } from "framer-motion"
import {
    Cpu, Upload, ToggleLeft, ToggleRight, ShieldCheck,
    Mail, MessageCircle, Phone, Instagram, Send,
    HardDrive, Wifi, WifiOff
} from "lucide-react"

const CHANNEL_CONFIG = [
    { id: "email", label: "Email", icon: Mail, defaultOn: true },
    { id: "linkedin", label: "LinkedIn", icon: MessageCircle, defaultOn: true },
    { id: "whatsapp", label: "WhatsApp", icon: Phone, defaultOn: true },
    { id: "instagram", label: "Instagram", icon: Instagram, defaultOn: true },
    { id: "sms", label: "SMS", icon: Send, defaultOn: false },
]

export const ConfigPanel = () => {
    const [channels, setChannels] = useState<Record<string, boolean>>(
        Object.fromEntries(CHANNEL_CONFIG.map(c => [c.id, c.defaultOn]))
    )
    const [csvFile, setCsvFile] = useState<string | null>(null)
    const [dragOver, setDragOver] = useState(false)

    const toggleChannel = (id: string) => {
        setChannels(prev => ({ ...prev, [id]: !prev[id] }))
    }

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        setDragOver(false)
        const file = e.dataTransfer.files[0]
        if (file && file.name.endsWith('.csv')) {
            setCsvFile(file.name)
        }
    }

    return (
        <div className="max-w-3xl mx-auto space-y-10 w-full">

            {/* ── LLM Engine Status ── */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                className="space-y-4"
            >
                <div>
                    <span className="text-[10px] font-mono tracking-[0.2em] text-blue-400/60 uppercase">LLM Engine</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent mt-1.5" />
                </div>

                <div
                    className="rounded-xl border border-white/[0.06] p-5 space-y-4"
                    style={{ background: 'rgba(8,8,10,0.5)' }}
                >
                    {/* Model info */}
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-lg bg-white/[0.04] border border-white/[0.06] flex items-center justify-center">
                                <Cpu className="h-3.5 w-3.5 text-neutral-400" />
                            </div>
                            <div>
                                <span className="text-sm font-mono text-white block">Llama 3.1 — 8B</span>
                                <span className="text-[9px] font-mono text-neutral-600 tracking-[0.1em]">QUANTIZED · Q4_K_M · 4.7GB</span>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-[5px] h-[5px] rounded-full bg-emerald-500 animate-pulse" />
                            <span className="text-[9px] font-mono tracking-[0.15em] text-emerald-500/70 uppercase">Loaded</span>
                        </div>
                    </div>

                    {/* Stats row */}
                    <div className="flex items-center gap-6 pt-2 border-t border-white/[0.04]">
                        <div className="flex items-center gap-2">
                            <HardDrive className="h-3 w-3 text-neutral-600" />
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">VRAM</span>
                                <span className="text-[10px] font-mono text-neutral-400">5.2 / 8.0 GB</span>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <WifiOff className="h-3 w-3 text-neutral-600" />
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">Network</span>
                                <span className="text-[10px] font-mono text-neutral-400">OFFLINE</span>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <ShieldCheck className="h-3 w-3 text-emerald-600/60" />
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">Privacy</span>
                                <span className="text-[10px] font-mono text-emerald-500/50">LOCAL ONLY</span>
                            </div>
                        </div>
                    </div>
                </div>
            </motion.div>

            {/* ── Batch CSV Import ── */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="space-y-4"
            >
                <div>
                    <span className="text-[10px] font-mono tracking-[0.2em] text-violet-400/60 uppercase">Batch Import</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent mt-1.5" />
                </div>

                <div
                    onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
                    onDragLeave={() => setDragOver(false)}
                    onDrop={handleDrop}
                    className={`rounded-xl border border-dashed ${dragOver ? 'border-white/[0.2] bg-white/[0.03]' : 'border-white/[0.06]'} p-8 flex flex-col items-center gap-3 cursor-pointer`}
                    style={{ transition: 'border-color 0.2s, background 0.2s' }}
                    onClick={() => {/* file picker would go here */ }}
                >
                    <Upload className="h-5 w-5 text-neutral-600" />
                    {csvFile ? (
                        <>
                            <span className="text-[11px] font-mono text-neutral-300">{csvFile}</span>
                            <span className="text-[9px] font-mono text-emerald-500/60 tracking-[0.1em] uppercase">File ready — click Execute to process</span>
                        </>
                    ) : (
                        <>
                            <span className="text-[11px] font-mono text-neutral-500">Drop a CSV file here or click to browse</span>
                            <span className="text-[9px] font-mono text-neutral-700 tracking-[0.1em]">Columns: name, linkedin_url, company, notes (optional)</span>
                        </>
                    )}
                </div>
            </motion.div>

            {/* ── Channel Configuration ── */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="space-y-4"
            >
                <div>
                    <span className="text-[10px] font-mono tracking-[0.2em] text-emerald-400/60 uppercase">Output Channels</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent mt-1.5" />
                </div>

                <div className="space-y-0">
                    {CHANNEL_CONFIG.map((channel, i) => {
                        const Icon = channel.icon
                        const isOn = channels[channel.id]
                        return (
                            <motion.div
                                key={channel.id}
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                transition={{ delay: 0.35 + i * 0.04 }}
                                className="flex items-center justify-between py-3 border-b border-white/[0.03]"
                            >
                                <div className="flex items-center gap-3">
                                    <Icon className="h-3.5 w-3.5 text-neutral-500" />
                                    <span className="text-[11px] font-mono text-neutral-400 tracking-[0.1em] uppercase">{channel.label}</span>
                                </div>
                                <button
                                    onClick={() => toggleChannel(channel.id)}
                                    className="text-neutral-600 hover:text-neutral-400"
                                    style={{ transition: 'color 0.2s' }}
                                >
                                    {isOn
                                        ? <ToggleRight className="h-5 w-5 text-emerald-500/60" />
                                        : <ToggleLeft className="h-5 w-5" />
                                    }
                                </button>
                            </motion.div>
                        )
                    })}
                </div>
            </motion.div>

            {/* ── Privacy Disclaimer ── */}
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.5 }}
                className="flex items-start gap-3 pt-4 border-t border-white/[0.04]"
            >
                <ShieldCheck className="h-3.5 w-3.5 text-neutral-700 shrink-0 mt-0.5" />
                <p className="text-[10px] font-mono text-neutral-700 leading-relaxed">
                    This is a prototype for demonstration purposes only. All LLM inference runs locally — no data is sent to external servers.
                    Only publicly available or mock data is used. Not intended for unsolicited spam or violating platform terms of service.
                </p>
            </motion.div>
        </div>
    )
}
