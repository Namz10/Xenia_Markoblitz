import { useState, useEffect, useRef, useCallback } from "react"
import { motion, AnimatePresence, useMotionValue, useTransform } from "framer-motion"
import {
    ArrowRight, Linkedin, Twitter, Database, Gauge,
    Mail, MessageCircle, Phone, Instagram, Send, Copy, Check, RefreshCw
} from "lucide-react"
import { Globe } from "@/components/ui/globe"
import { SplineScene } from "@/components/ui/spline-scene"

// ── Channel config ─────────────────────────────────────
const CHANNELS = [
    { id: "email", label: "EMAIL", icon: Mail },
    { id: "linkedin", label: "LINKEDIN", icon: Linkedin },
    { id: "whatsapp", label: "WHATSAPP", icon: Phone },
    { id: "instagram", label: "INSTAGRAM", icon: Instagram },
    { id: "sms", label: "SMS", icon: Send },
]

const DATA_SOURCES = [
    { icon: Linkedin, label: "LINKEDIN", status: "ACTIVE", signal: 3 },
    { icon: Twitter, label: "TWITTER/X", status: "ACTIVE", signal: 2 },
    { icon: Database, label: "KNOWLEDGE BASE", status: "47 RECORDS", signal: 3 },
]

const METRICS = [
    { label: "PERSONALIZATION", value: 87 },
    { label: "TONE MATCH", value: 92 },
    { label: "CTA CLARITY", value: 78 },
    { label: "REPLY PROBABILITY", value: 65 },
]

const GENERATED_MESSAGES: Record<string, { subject: string; body: string }> = {
    email: {
        subject: "Quick thought on your ML infrastructure work",
        body: `Hi Sarah,\n\nI came across your profile and was genuinely impressed by the ML infrastructure work you've been leading at TechCorp. The way your team handled the migration to a distributed training pipeline is exactly the kind of engineering excellence we admire.\n\nI'm reaching out because we've built an AI-powered outreach platform that I think could complement your team's workflow — particularly around automating personalized communications at scale.\n\nWould you be open to a brief 15-minute call this week? I'd love to share what we're working on and hear your perspective.\n\nBest regards,\nAlex Chen\nFounder, VoidReach`,
    },
    linkedin: {
        subject: "Connection request",
        body: `Hey Sarah — I noticed your recent post about scaling ML pipelines at TechCorp. Really sharp perspective on the distributed training challenges.\n\nWe're building something in a similar space (AI-driven outreach personalization) and I think there's a natural synergy worth exploring. Would love to exchange ideas if you're open to it.\n\nNo pitch, just a genuine conversation between builders.`,
    },
    whatsapp: {
        subject: "Quick intro",
        body: `Hi Sarah! Saw your work at TechCorp — the ML infrastructure projects are impressive. Quick question: have you explored AI-powered outreach personalization for your GTM teams? Would love to share what we're building. Happy to jump on a 2-min call whenever works.`,
    },
    instagram: {
        subject: "DM intro",
        body: `Hey Sarah 👋 Love your content on ML engineering and the behind-the-scenes at TechCorp. We're working on something at the intersection of AI and outreach that I think you'd find interesting. Would love to chat if you're curious!`,
    },
    sms: {
        subject: "Text outreach",
        body: `Hi Sarah, Alex here from VoidReach. Impressed by your ML work at TechCorp. We've built AI outreach tools that might complement your team's workflow — would love 5 min of your time this week. Free Thursday?`,
    },
}

// ── Signal Strength bars ────────────────────────────────
const SignalBars = ({ level }: { level: number }) => (
    <div className="flex items-end gap-[2px] h-3">
        {[1, 2, 3].map((bar) => (
            <div
                key={bar}
                className="w-[3px] rounded-sm"
                style={{
                    height: `${bar * 4}px`,
                    background: bar <= level ? 'rgba(52,211,153,0.7)' : 'rgba(255,255,255,0.08)',
                }}
            />
        ))}
    </div>
)

// ── Typewriter ──────────────────────────────────────────
function useTypewriter(text: string, speed = 40, active = true) {
    const [displayed, setDisplayed] = useState("")
    useEffect(() => {
        if (!active) { setDisplayed(""); return }
        setDisplayed("")
        let i = 0
        const interval = setInterval(() => {
            if (i < text.length) { setDisplayed(text.slice(0, i + 1)); i++ }
            else clearInterval(interval)
        }, speed)
        return () => clearInterval(interval)
    }, [text, speed, active])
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

// ── Result Typewriter (editorial) ───────────────────────
const ResultTypewriter = ({ text, speed = 14 }: { text: string; speed?: number }) => {
    const displayed = useTypewriter(text, speed, true)
    return (
        <div className="text-lg md:text-xl text-neutral-200 leading-relaxed font-sans whitespace-pre-line">
            {displayed}
            <span
                className="inline-block w-[2px] h-[1.1em] bg-white/50 ml-0.5 align-text-bottom"
                style={{ animation: 'cursorBlink 1s steps(2) infinite' }}
            />
        </div>
    )
}

// ═══════════════════════════════════════════════════════════
//  MAIN
// ═══════════════════════════════════════════════════════════

type Stage = "idle" | "generating" | "results"

export const TargetAcquisition = ({ onScanComplete }: { onScanComplete: () => void }) => {
    const [url, setUrl] = useState("")
    const [stage, setStage] = useState<Stage>("idle")
    const [activeChannel, setActiveChannel] = useState("email")
    const [copied, setCopied] = useState(false)
    const containerRef = useRef<HTMLDivElement>(null)

    const mouseX = useMotionValue(0.5)
    const mouseY = useMotionValue(0.5)
    const handleMouseMove = useCallback((e: React.MouseEvent) => {
        if (containerRef.current) {
            const rect = containerRef.current.getBoundingClientRect()
            mouseX.set((e.clientX - rect.left) / rect.width)
            mouseY.set((e.clientY - rect.top) / rect.height)
        }
    }, [])
    const gradientBg = useTransform(
        [mouseX, mouseY],
        ([x, y]: number[]) =>
            `radial-gradient(600px circle at ${(x as number) * 100}% ${(y as number) * 100}%, rgba(255,255,255,0.03), transparent 55%)`
    )

    const placeholderText = useTypewriter("Enter a LinkedIn URL, email, or company name...", 30, stage === "idle")

    const handleGenerate = () => {
        if (!url || stage !== "idle") return
        setStage("generating")
        setTimeout(() => {
            setStage("results")
            onScanComplete()
        }, 3000)
    }

    const handleCopy = () => {
        navigator.clipboard.writeText(GENERATED_MESSAGES[activeChannel].body)
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    const handleBack = () => {
        setStage("idle")
        setUrl("")
    }

    const currentMessage = GENERATED_MESSAGES[activeChannel]

    return (
        <div
            ref={containerRef}
            onMouseMove={handleMouseMove}
            className="w-full min-h-screen relative overflow-hidden cursor-crosshair pb-96"
        >
            {/* ── Flashlight ── */}
            <motion.div className="fixed inset-0 pointer-events-none z-[1]" style={{ background: gradientBg }} />
            <div className="fixed inset-0 bg-grid pointer-events-none opacity-15 z-0" />

            {/* ── SVG feed lines ── */}
            <svg className="fixed inset-0 w-full h-full pointer-events-none z-[2]" style={{ opacity: 0.03 }}>
                <line x1="10%" y1="35%" x2="35%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="10%" y1="50%" x2="35%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="90%" y1="35%" x2="65%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="90%" y1="50%" x2="65%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
            </svg>

            {/* ── Globe accent ── */}
            <div className="fixed bottom-[-60px] right-[-60px] w-[220px] h-[220px] opacity-[0.04] pointer-events-none z-[2]">
                <Globe className="w-full h-full" />
            </div>

            {/* ── Watermark ── */}
            <motion.div
                className="absolute inset-0 flex items-center justify-center pointer-events-none select-none overflow-hidden z-[2]"
                animate={{
                    opacity: stage === "results" ? 0.15 : 1,
                    scale: stage === "results" ? 0.9 : 1,
                    filter: stage === "results" ? "blur(12px)" : "blur(0px)",
                }}
                transition={{ duration: 1.4, ease: [0.4, 0, 0.2, 1] }}
            >
                <span
                    className="font-black uppercase leading-none"
                    style={{ fontSize: '15vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em', whiteSpace: 'nowrap' }}
                >
                    {stage === "results" ? "ANALYSIS" : "GENERATE"}
                </span>
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 HERO ROBOT — top half, breathing, recedes on results
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="relative z-[3] flex items-center justify-center pt-16"
                style={{ height: '55vh' }}
                animate={{
                    scale: stage === "results" ? 0.8 : 1,
                    opacity: stage === "results" ? 0.08 : 1,
                    filter: stage === "results" ? "blur(12px)" : "blur(0px)",
                    y: stage === "results" ? -50 : 0,
                }}
                transition={{ duration: 1.4, ease: [0.4, 0, 0.2, 1] }}
            >
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 30 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{ duration: 1, delay: 0.3, ease: [0.4, 0, 0.2, 1] }}
                    className="w-full max-w-[600px] h-full"
                    style={{ filter: 'grayscale(100%) contrast(120%) brightness(75%)' }}
                >
                    <motion.div
                        animate={{ y: [0, -18, 0] }}
                        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
                        className="w-full h-full"
                    >
                        <SplineScene
                            scene="https://prod.spline.design/kZDDjO5HuC9GJUM2/scene.splinecode"
                            className="w-full h-full"
                        />
                    </motion.div>
                </motion.div>
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 LEFT — LIVE TELEMETRY (Circuit line + signal bars)
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="fixed left-8 bottom-[28%] z-[12]"
                initial={{ opacity: 0, x: -10 }}
                animate={{
                    opacity: stage === "results" ? 0.15 : 0.8,
                    x: 0,
                }}
                transition={{ duration: 0.8, delay: 0.5 }}
            >
                {/* Section label */}
                <div className="mb-4">
                    <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase">LIVE SOURCES</span>
                    <div className="w-8 h-px bg-gradient-to-r from-white/15 to-transparent mt-1" />
                </div>

                {/* Items with circuit line */}
                <div className="relative pl-5 space-y-6">
                    {/* Circuit line */}
                    <div className="absolute left-[5px] top-1 bottom-1 w-[1px] bg-white/[0.08]" />

                    {DATA_SOURCES.map((source, i) => (
                        <div key={source.label} className="relative">
                            {/* Node dot on circuit line */}
                            <div
                                className="absolute left-[-17px] top-1 w-[5px] h-[5px] rounded-full bg-emerald-500 animate-pulse-slow"
                                style={{ animationDelay: `${i * 0.7}s` }}
                            />
                            {/* Horizontal tap from circuit */}
                            <div className="absolute left-[-12px] top-[5px] w-[12px] h-[1px] bg-white/[0.08]" />

                            <div className="flex items-center gap-3">
                                <source.icon className="h-3.5 w-3.5 text-neutral-400" />
                                <div className="space-y-0.5">
                                    <span className="text-[11px] font-mono tracking-[0.1em] text-neutral-300 block">{source.label}</span>
                                    <span className="text-[8px] font-mono tracking-[0.15em] text-emerald-500/60">{source.status}</span>
                                </div>
                                <SignalBars level={source.signal} />
                            </div>
                        </div>
                    ))}
                </div>

                {/* Tone section */}
                <div className="mt-6 pt-4 border-t border-white/[0.04]">
                    <div className="flex items-center gap-2">
                        <Gauge className="h-3 w-3 text-neutral-500" />
                        <span className="text-[10px] font-mono tracking-[0.15em] text-neutral-400">PROFESSIONAL TONE</span>
                    </div>
                </div>
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 RIGHT TELEMETRY — context-aware, appears on results
                 ══════════════════════════════════════════════════ */}
            <AnimatePresence>
                {stage === "results" && (
                    <motion.div
                        key="telemetry"
                        initial={{ opacity: 0, x: 15 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 15 }}
                        transition={{ duration: 0.8, delay: 0.4 }}
                        className="fixed right-8 top-1/2 -translate-y-1/2 z-[15] w-44"
                    >
                        <div className="mb-4">
                            <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase">QUALITY METRICS</span>
                            <div className="w-8 h-px bg-gradient-to-r from-white/15 to-transparent mt-1" />
                        </div>

                        <div className="space-y-5">
                            {METRICS.map((metric, i) => (
                                <motion.div
                                    key={metric.label}
                                    initial={{ opacity: 0, y: 8 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.6 + i * 0.12 }}
                                    className="space-y-1.5"
                                >
                                    <div className="flex justify-between items-baseline">
                                        <span className="text-[10px] font-mono tracking-[0.15em] text-neutral-400 uppercase">{metric.label}</span>
                                        <span className="text-sm font-mono text-white font-medium">{metric.value}%</span>
                                    </div>
                                    <div className="h-[2px] bg-white/[0.06] relative overflow-hidden rounded-full">
                                        <motion.div
                                            initial={{ width: 0 }}
                                            animate={{ width: `${metric.value}%` }}
                                            transition={{ duration: 1.4, delay: 0.8 + i * 0.15, ease: [0.4, 0, 0.2, 1] }}
                                            className="h-full bg-gradient-to-r from-white/20 to-white/40 absolute left-0 top-0 rounded-full"
                                        />
                                    </div>
                                </motion.div>
                            ))}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ══════════════════════════════════════════════════
                 CENTER STAGE RESULT CARD
                 ══════════════════════════════════════════════════ */}
            <AnimatePresence>
                {stage === "results" && (
                    <motion.div
                        key="results-card"
                        initial={{ opacity: 0, y: 120, scale: 0.92 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 80, scale: 0.95 }}
                        transition={{ duration: 1.0, ease: [0.4, 0, 0.2, 1] }}
                        className="fixed inset-0 z-[20] flex items-center justify-center px-6 pointer-events-none"
                    >
                        <div className="w-full max-w-2xl pointer-events-auto">
                            <div
                                className="rounded-2xl overflow-hidden border border-white/[0.12]"
                                style={{
                                    background: 'rgba(8,8,8,0.8)',
                                    backdropFilter: 'blur(48px)',
                                    WebkitBackdropFilter: 'blur(48px)',
                                    boxShadow: '0 0 80px rgba(200,200,220,0.06), 0 0 160px rgba(180,180,200,0.03), inset 0 1px 0 rgba(255,255,255,0.06)',
                                }}
                            >
                                {/* Segmented Control */}
                                <div className="px-5 pt-5 pb-0">
                                    <div className="inline-flex items-center rounded-full bg-black/50 border border-white/[0.08] p-[3px]">
                                        {CHANNELS.map((channel) => {
                                            const Icon = channel.icon
                                            const isActive = activeChannel === channel.id
                                            return (
                                                <button
                                                    key={channel.id}
                                                    onClick={() => setActiveChannel(channel.id)}
                                                    className="relative px-3 py-1.5 flex items-center gap-1.5"
                                                    style={{ transition: 'none' }}
                                                >
                                                    {isActive && (
                                                        <motion.div
                                                            layoutId="channel-pill"
                                                            className="absolute inset-0 bg-white rounded-full"
                                                            transition={{ type: "spring", stiffness: 400, damping: 30 }}
                                                        />
                                                    )}
                                                    <Icon className={`h-3 w-3 relative z-10 ${isActive ? 'text-black' : 'text-neutral-600'}`} />
                                                    <span className={`text-[9px] font-mono tracking-[0.1em] relative z-10 ${isActive ? 'text-black font-semibold' : 'text-neutral-600'}`}>
                                                        {channel.label}
                                                    </span>
                                                </button>
                                            )
                                        })}
                                    </div>
                                </div>

                                {/* Subject */}
                                <div className="px-6 pt-5 pb-3 border-b border-white/[0.04]">
                                    <div className="flex items-baseline gap-3">
                                        <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 uppercase shrink-0">SUBJECT</span>
                                        <span className="text-sm text-white font-medium">{currentMessage.subject}</span>
                                    </div>
                                </div>

                                {/* Body — editorial large type */}
                                <div className="px-6 py-6 min-h-[260px]">
                                    <ResultTypewriter key={activeChannel} text={currentMessage.body} speed={14} />
                                </div>

                                {/* 50/50 Action bar */}
                                <div className="flex border-t border-white/[0.06]">
                                    <button
                                        onClick={handleCopy}
                                        className="flex-1 flex items-center justify-center gap-2 py-4 text-white hover:bg-white/[0.04] border-r border-white/[0.06] rounded-bl-2xl"
                                        style={{ transition: 'none' }}
                                    >
                                        {copied ? (
                                            <>
                                                <Check className="h-3.5 w-3.5 text-emerald-400" />
                                                <span className="text-[10px] font-mono tracking-[0.15em] text-emerald-400">COPIED</span>
                                            </>
                                        ) : (
                                            <>
                                                <Copy className="h-3.5 w-3.5" />
                                                <span className="text-[10px] font-mono tracking-[0.15em]">COPY OUTREACH</span>
                                            </>
                                        )}
                                    </button>
                                    <button
                                        className="flex-1 flex items-center justify-center gap-2 py-4 text-neutral-500 hover:text-white hover:bg-white/[0.04] rounded-br-2xl"
                                        style={{ transition: 'none' }}
                                    >
                                        <RefreshCw className="h-3.5 w-3.5" />
                                        <span className="text-[10px] font-mono tracking-[0.15em]">REGENERATE</span>
                                    </button>
                                </div>
                            </div>

                            <div className="flex justify-between items-center mt-4 px-2">
                                <button onClick={handleBack} className="text-[10px] font-mono tracking-[0.15em] text-neutral-500 hover:text-white" style={{ transition: 'none' }}>
                                    ← NEW TARGET
                                </button>
                                <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-700">{currentMessage.body.length} CHARS · LLAMA 3.1</span>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ══════════════════════════════════════════════════
                 COMMAND BAR — bottom half, silvery pearl glow
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="fixed bottom-[10vh] left-1/2 -translate-x-1/2 z-[40] w-full max-w-[640px] px-4"
                animate={{
                    opacity: stage === "results" ? 0 : 1,
                    y: stage === "results" ? 40 : 0,
                    scale: stage === "results" ? 0.95 : 1,
                }}
                transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1] }}
                style={{ pointerEvents: stage === "results" ? "none" : "auto" }}
            >
                <motion.div
                    initial={{ opacity: 0, y: 20, scale: 0.95 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    transition={{ duration: 0.8, delay: 0.6, ease: [0.4, 0, 0.2, 1] }}
                    className="rounded-2xl overflow-hidden border border-white/[0.12]"
                    style={{
                        background: 'rgba(12,12,14,0.8)',
                        backdropFilter: 'blur(40px)',
                        WebkitBackdropFilter: 'blur(40px)',
                        boxShadow: '0 0 80px rgba(200,200,220,0.07), 0 0 160px rgba(180,180,200,0.035), 0 8px 32px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.08)',
                    }}
                >
                    <div className="px-5 pt-4 pb-1">
                        <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase">Target Acquisition</span>
                    </div>
                    <div className="flex items-center gap-3 px-5 pb-4">
                        <input
                            type="text"
                            value={url}
                            onChange={(e) => setUrl(e.target.value)}
                            onKeyDown={(e) => e.key === "Enter" && handleGenerate()}
                            placeholder={placeholderText}
                            disabled={stage !== "idle"}
                            className="flex-1 bg-transparent text-[14px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40"
                        />
                        <motion.button
                            onClick={handleGenerate}
                            disabled={stage !== "idle" || !url}
                            whileHover={{ scale: 1.04 }}
                            whileTap={{ scale: 0.97 }}
                            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-[#050505] text-[10px] font-mono font-semibold uppercase tracking-[0.15em] disabled:opacity-10 disabled:cursor-not-allowed shrink-0"
                        >
                            {stage === "generating" ? (
                                <ScrambleText text="PROCESSING..." className="text-[10px]" />
                            ) : (
                                <>
                                    EXECUTE
                                    <ArrowRight className="h-3.5 w-3.5" />
                                </>
                            )}
                        </motion.button>
                    </div>
                </motion.div>

                <div className="flex justify-center mt-2.5">
                    <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-600">
                        PRESS ENTER TO EXECUTE · AI-POWERED OUTREACH
                    </span>
                </div>
            </motion.div>
        </div>
    )
}
