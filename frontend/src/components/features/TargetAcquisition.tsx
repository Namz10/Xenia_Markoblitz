import { useState, useEffect, useRef } from "react"
import { motion, useMotionValue, useTransform } from "framer-motion"
import {
    ArrowRight, Loader2, Linkedin, Twitter, Database, Brain, Gauge,
    Mail, MessageCircle, Phone, Instagram, Send, Copy, Check, Zap
} from "lucide-react"
import { Globe } from "@/components/ui/globe"
import { SplineScene } from "@/components/ui/spline-scene"

const CHANNELS = [
    { id: "email", label: "EMAIL", icon: Mail },
    { id: "whatsapp", label: "WHATSAPP", icon: Phone },
    { id: "linkedin", label: "LINKEDIN", icon: Linkedin },
    { id: "instagram", label: "INSTAGRAM", icon: Instagram },
    { id: "sms", label: "SMS", icon: Send },
]

const DATA_SOURCES = [
    { icon: Linkedin, label: "LINKEDIN", status: "CONNECTED" },
    { icon: Twitter, label: "TWITTER/X", status: "CONNECTED" },
    { icon: Database, label: "KNOWLEDGE", status: "47 RECORDS" },
]

const METRICS = [
    { label: "PERSONALIZATION", value: 87 },
    { label: "TONE MATCH", value: 92 },
    { label: "CTA CLARITY", value: 78 },
    { label: "REPLY PROB.", value: 65 },
]

// ── Typewriter ──────────────────────────────────────────
const PLACEHOLDER_TEXT = "ENTER TARGET URL OR PASTE PROFILE DATA..."
function useTypewriter(text: string, speed = 40) {
    const [displayed, setDisplayed] = useState("")
    useEffect(() => {
        setDisplayed("")
        let i = 0
        const interval = setInterval(() => {
            if (i < text.length) { setDisplayed(text.slice(0, i + 1)); i++ }
            else clearInterval(interval)
        }, speed)
        return () => clearInterval(interval)
    }, [text, speed])
    return displayed
}

// ── Scramble Text ───────────────────────────────────────
const ScrambleText = ({ text, className }: { text: string; className?: string }) => {
    const [displayed, setDisplayed] = useState("")
    const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789█▓▒░"
    useEffect(() => {
        let iteration = 0
        const interval = setInterval(() => {
            setDisplayed(
                text.split("").map((char, idx) => {
                    if (char === " ") return " "
                    if (idx < iteration) return text[idx]
                    return chars[Math.floor(Math.random() * chars.length)]
                }).join("")
            )
            iteration += 0.5
            if (iteration >= text.length) clearInterval(interval)
        }, 30)
        return () => clearInterval(interval)
    }, [text])
    return <span className={className}>{displayed}</span>
}

export const TargetAcquisition = ({ onScanComplete }: { onScanComplete: () => void }) => {
    const [url, setUrl] = useState("")
    const [generating, setGenerating] = useState(false)
    const [generated, setGenerated] = useState(false)
    const [activeChannel, setActiveChannel] = useState("email")
    const [copied, setCopied] = useState(false)
    const [generatedText, setGeneratedText] = useState("")
    const containerRef = useRef<HTMLDivElement>(null)

    const mouseX = useMotionValue(0.5)
    const mouseY = useMotionValue(0.5)

    const handleMouseMove = (e: React.MouseEvent) => {
        if (containerRef.current) {
            const rect = containerRef.current.getBoundingClientRect()
            mouseX.set((e.clientX - rect.left) / rect.width)
            mouseY.set((e.clientY - rect.top) / rect.height)
        }
    }

    const gradientBg = useTransform(
        [mouseX, mouseY],
        ([x, y]: number[]) =>
            `radial-gradient(700px circle at ${(x as number) * 100}% ${(y as number) * 100}%, rgba(255,255,255,0.035), transparent 55%)`
    )

    const placeholder = useTypewriter(PLACEHOLDER_TEXT, 35)

    const handleGenerate = () => {
        if (!url) return
        setGenerating(true)
        setTimeout(() => {
            setGenerating(false)
            setGenerated(true)
            setGeneratedText(`Hi [Name],\n\nI came across your profile and was impressed by your work at [Company]. Your experience in [Field] caught my attention.\n\nI'd love to connect and share how we might collaborate on [Topic]. Would you be open to a brief chat this week?\n\nBest,\n[Your Name]`)
            onScanComplete()
        }, 3000)
    }

    const handleCopy = () => {
        navigator.clipboard.writeText(generatedText)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    return (
        <div
            ref={containerRef}
            onMouseMove={handleMouseMove}
            className="w-full min-h-screen relative overflow-hidden"
        >
            {/* ── Flashlight cursor ── */}
            <motion.div
                className="fixed inset-0 pointer-events-none z-[1]"
                style={{ background: gradientBg }}
            />

            {/* ── Background grid ── */}
            <div className="fixed inset-0 bg-grid pointer-events-none opacity-20 z-0" />

            {/* ── Viewport Crosshairs (4 corners) ── */}
            <div className="fixed top-5 left-[calc(var(--sidebar-w,220px)+20px)] text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed top-5 right-5 text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed bottom-20 left-[calc(var(--sidebar-w,220px)+20px)] text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed bottom-20 right-5 text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>

            {/* ══════════════════════════════════════════════
                 STRUCTURAL WATERMARK — 15vw background text
                 ══════════════════════════════════════════════ */}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none z-[2] select-none overflow-hidden">
                <span
                    className="font-black uppercase leading-none"
                    style={{
                        fontSize: '15vw',
                        color: 'rgba(255,255,255,0.02)',
                        letterSpacing: '-0.04em',
                        whiteSpace: 'nowrap',
                    }}
                >
                    GENERATE
                </span>
            </div>

            {/* ── Globe — faint corner accent ── */}
            <div className="fixed bottom-[-80px] right-[-80px] w-[280px] h-[280px] opacity-[0.06] pointer-events-none z-[2]">
                <Globe className="w-full h-full" />
            </div>

            {/* ── SVG feed lines — data flowing into center ── */}
            <svg className="fixed inset-0 w-full h-full pointer-events-none z-[2]" style={{ opacity: 0.04 }}>
                <line x1="0" y1="25%" x2="38%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="0" y1="40%" x2="38%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="0" y1="55%" x2="38%" y2="56%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="28%" x2="62%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="43%" x2="62%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="58%" x2="62%" y2="56%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
            </svg>

            {/* ══════════════════════════════════════════════
                 HERO ROBOT — floating in the void, no container
                 ══════════════════════════════════════════════ */}
            <div className="relative z-[10] flex items-center justify-center" style={{ height: '62vh' }}>
                <div
                    className="w-full max-w-[650px] h-full"
                    style={{
                        filter: 'grayscale(100%) contrast(120%) brightness(80%)',
                    }}
                >
                    <SplineScene
                        scene="https://prod.spline.design/kZDDjO5HuC9GJUM2/scene.splinecode"
                        className="w-full h-full"
                    />
                </div>
            </div>

            {/* ══════════════════════════════════════════════
                 LEFT EDGE — Data Sources (floating text on void)
                 ══════════════════════════════════════════════ */}
            <div className="fixed left-8 top-1/2 -translate-y-1/2 z-[15] space-y-5">
                {/* Data sources */}
                <div className="space-y-1">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">DATA SOURCES</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                </div>
                {DATA_SOURCES.map((source) => (
                    <div key={source.label} className="space-y-0.5">
                        <div className="flex items-center gap-2">
                            <source.icon className="h-[10px] w-[10px] text-neutral-700" />
                            <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">{source.label}</span>
                        </div>
                        <div className="flex items-center gap-1.5 pl-[18px]">
                            <div className="w-1 h-1 rounded-full bg-emerald-500/60" />
                            <span className="text-[8px] font-mono tracking-[0.15em] text-emerald-500/50">{source.status}</span>
                        </div>
                    </div>
                ))}

                {/* Tone */}
                <div className="space-y-1 pt-3">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">TONE</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                    <div className="flex items-center gap-1.5">
                        <Gauge className="h-[10px] w-[10px] text-neutral-700" />
                        <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-600">PROFESSIONAL</span>
                    </div>
                </div>

                {/* LLM Status */}
                <div className="space-y-1 pt-3">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">LLM</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                    <div className="text-[8px] font-mono text-neutral-700 space-y-0.5">
                        <div>MODEL <span className="text-neutral-500">LLAMA 3.1</span></div>
                        <div className="flex items-center gap-1.5">
                            STATUS
                            <div className="w-1 h-1 rounded-full bg-emerald-500/60" />
                            <span className="text-emerald-500/50">{generating ? 'GENERATING' : 'READY'}</span>
                        </div>
                        <div>MEMORY <span className="text-neutral-500">47</span></div>
                        <div>LATENCY <span className="text-neutral-500">2.4S</span></div>
                    </div>
                </div>
            </div>

            {/* ══════════════════════════════════════════════
                 RIGHT EDGE — Metrics + Channel Ticker (no borders)
                 ══════════════════════════════════════════════ */}
            <div className="fixed right-8 top-1/2 -translate-y-1/2 z-[15] space-y-5 w-48">
                {/* Quality Metrics */}
                <div className="space-y-1">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">QUALITY METRICS</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                </div>
                {METRICS.map((metric) => (
                    <div key={metric.label} className="space-y-1">
                        <div className="flex justify-between">
                            <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-700">{metric.label}</span>
                            <span className="text-[9px] font-mono text-neutral-500">{generated ? `${metric.value}%` : '—'}</span>
                        </div>
                        <div className="h-px bg-white/[0.04] relative overflow-hidden">
                            <motion.div
                                initial={{ width: 0 }}
                                animate={{ width: generated ? `${metric.value}%` : '0%' }}
                                transition={{ duration: 1.2, delay: 0.3, ease: [0.4, 0, 0.2, 1] }}
                                className="h-full bg-white/20 absolute left-0 top-0"
                            />
                        </div>
                    </div>
                ))}

                {/* Channel Selector */}
                <div className="space-y-1 pt-3">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">CHANNELS</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                </div>
                <div className="space-y-0">
                    {CHANNELS.map((channel) => {
                        const Icon = channel.icon
                        const isActive = activeChannel === channel.id
                        return (
                            <button
                                key={channel.id}
                                onClick={() => setActiveChannel(channel.id)}
                                className={`w-full flex items-center gap-2 py-1 text-left ${isActive ? 'text-white' : 'text-neutral-700 hover:text-neutral-500'}`}
                                style={{ transition: 'none' }}
                            >
                                <span className="text-[8px] font-mono">{isActive ? '▸' : '\u00A0'}</span>
                                <Icon className="h-[10px] w-[10px]" />
                                <span className="text-[9px] font-mono tracking-[0.15em]">{channel.label}</span>
                            </button>
                        )
                    })}
                </div>

                {/* Generated output — just text, no box */}
                {generated && (
                    <motion.div
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="space-y-2 pt-2"
                    >
                        <div className="flex items-center justify-between">
                            <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">OUTPUT</span>
                            <button
                                onClick={handleCopy}
                                className="text-neutral-700 hover:text-white"
                                style={{ transition: 'none' }}
                            >
                                {copied ? <Check className="h-2.5 w-2.5 text-emerald-400" /> : <Copy className="h-2.5 w-2.5" />}
                            </button>
                        </div>
                        <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                        <div className="text-[10px] font-mono text-neutral-600 leading-relaxed max-h-[160px] overflow-y-auto no-scrollbar whitespace-pre-line">
                            {generatedText}
                        </div>
                    </motion.div>
                )}
            </div>

            {/* ══════════════════════════════════════════════
                 FLOATING COMMAND BAR — bottom center
                 ══════════════════════════════════════════════ */}
            <div className="fixed bottom-0 left-0 right-0 z-50">
                <div className="border-t border-white/[0.06] bg-[#050505]/70 backdrop-blur-2xl">
                    <div className="max-w-2xl mx-auto flex items-center gap-4 px-6 py-4">
                        <span className="text-[9px] font-mono tracking-[0.3em] text-neutral-700 shrink-0">CMD</span>
                        <div className="h-3 w-px bg-white/[0.08]" />
                        <input
                            type="text"
                            value={url}
                            onChange={(e) => setUrl(e.target.value)}
                            placeholder={placeholder}
                            disabled={generating}
                            className="flex-1 bg-transparent text-sm font-mono text-white placeholder:text-neutral-800 focus:outline-none disabled:opacity-40"
                        />
                        <motion.button
                            onClick={handleGenerate}
                            disabled={generating || !url}
                            whileHover={{ scale: 1.02 }}
                            whileTap={{ scale: 0.98 }}
                            className="flex items-center gap-2 px-5 py-2 rounded-sm bg-white text-[#050505] text-[10px] font-mono font-semibold uppercase tracking-[0.15em] disabled:opacity-15 disabled:cursor-not-allowed"
                        >
                            {generating ? (
                                <ScrambleText text="PROCESSING..." className="text-[10px]" />
                            ) : (
                                <>
                                    EXECUTE
                                    <ArrowRight className="h-3 w-3" />
                                </>
                            )}
                        </motion.button>
                    </div>
                </div>
            </div>
        </div>
    )
}
