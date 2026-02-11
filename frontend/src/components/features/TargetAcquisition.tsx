import { useState, useEffect, useRef, useCallback } from "react"
import { motion, AnimatePresence, useMotionValue, useTransform } from "framer-motion"
import {
    ArrowRight, Linkedin, Twitter, Database, Gauge,
    Mail, MessageCircle, Phone, Instagram, Send, Copy, Check, Zap
} from "lucide-react"
import { Globe } from "@/components/ui/globe"
import { SplineScene } from "@/components/ui/spline-scene"

// ── Channel / data config ───────────────────────────────
const CHANNELS = [
    { id: "email", label: "EMAIL", icon: Mail },
    { id: "linkedin", label: "LINKEDIN", icon: Linkedin },
    { id: "whatsapp", label: "WHATSAPP", icon: Phone },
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

const GENERATED_MESSAGES: Record<string, string> = {
    email: `Hi Sarah,\n\nI came across your profile and was impressed by your work at TechCorp. Your experience in ML infrastructure caught my attention.\n\nI'd love to connect and share how our platform automates outreach personalization at scale. Would you be open to a brief chat this week?\n\nBest,\nAlex`,
    linkedin: `Hey Sarah — I noticed your recent post about scaling ML pipelines. Really sharp perspective.\n\nWe're building something in a similar space (AI-driven outreach personalization) and I think there's a natural synergy. Would love to exchange ideas if you're open to it.`,
    whatsapp: `Hi Sarah! Saw your work at TechCorp — impressive ML infrastructure projects. Quick question: have you explored AI-powered outreach personalization? Would love to share what we're building. 2 min call?`,
    instagram: `Hey Sarah 👋 Love your content on ML engineering. We're working on something that might interest you — AI outreach at scale. DM me if you'd like to hear more!`,
    sms: `Hi Sarah, Alex here. Impressed by your ML work at TechCorp. Building AI outreach tools — would love 5 min of your time. Free this week?`,
}

// ── Typewriter hook (character-by-character reveal) ──────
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

// ── Scramble/Decode Text ────────────────────────────────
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

// ── Result Typewriter (large, staggered) ────────────────
const ResultTypewriter = ({ text, speed = 18 }: { text: string; speed?: number }) => {
    const displayed = useTypewriter(text, speed, true)
    return (
        <div className="text-lg md:text-xl text-neutral-300 leading-relaxed font-mono whitespace-pre-line">
            {displayed}
            <span
                className="inline-block w-[2px] h-[1.2em] bg-white/60 ml-0.5 align-text-bottom"
                style={{ animation: 'cursorBlink 1s steps(2) infinite' }}
            />
        </div>
    )
}

// ═══════════════════════════════════════════════════════════
//  MAIN COMPONENT
// ═══════════════════════════════════════════════════════════

type Stage = "idle" | "generating" | "results"

export const TargetAcquisition = ({ onScanComplete }: { onScanComplete: () => void }) => {
    const [url, setUrl] = useState("")
    const [stage, setStage] = useState<Stage>("idle")
    const [activeChannel, setActiveChannel] = useState("email")
    const [copied, setCopied] = useState(false)
    const containerRef = useRef<HTMLDivElement>(null)

    // Cursor flashlight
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
            `radial-gradient(700px circle at ${(x as number) * 100}% ${(y as number) * 100}%, rgba(255,255,255,0.035), transparent 55%)`
    )

    const placeholderText = useTypewriter("ENTER TARGET URL OR PASTE PROFILE DATA...", 35, stage === "idle")

    const handleGenerate = () => {
        if (!url || stage !== "idle") return
        setStage("generating")
        setTimeout(() => {
            setStage("results")
            onScanComplete()
        }, 3000)
    }

    const handleCopy = () => {
        navigator.clipboard.writeText(GENERATED_MESSAGES[activeChannel])
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    const handleBack = () => {
        setStage("idle")
        setUrl("")
    }

    return (
        <div
            ref={containerRef}
            onMouseMove={handleMouseMove}
            className="w-full min-h-screen relative overflow-hidden cursor-crosshair"
        >
            {/* ── Flashlight cursor ── */}
            <motion.div className="fixed inset-0 pointer-events-none z-[1]" style={{ background: gradientBg }} />
            <div className="fixed inset-0 bg-grid pointer-events-none opacity-20 z-0" />

            {/* ── Viewport Crosshairs ── */}
            <div className="fixed top-5 left-[220px] text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed top-5 right-5 text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed bottom-20 left-[220px] text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>
            <div className="fixed bottom-20 right-5 text-[10px] font-mono text-neutral-800 z-[5] select-none">+</div>

            {/* ── SVG feed lines ── */}
            <svg className="fixed inset-0 w-full h-full pointer-events-none z-[2]" style={{ opacity: 0.04 }}>
                <line x1="0" y1="25%" x2="38%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="0" y1="40%" x2="38%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="0" y1="55%" x2="38%" y2="56%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="28%" x2="62%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="43%" x2="62%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="100%" y1="58%" x2="62%" y2="56%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
            </svg>

            {/* ── Globe accent ── */}
            <div className="fixed bottom-[-80px] right-[-80px] w-[280px] h-[280px] opacity-[0.06] pointer-events-none z-[2]">
                <Globe className="w-full h-full" />
            </div>

            {/* ══════════════════════════════════════════════════
                 WATERMARK — recedes in RESULTS state
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="absolute inset-0 flex items-center justify-center pointer-events-none select-none overflow-hidden z-[2]"
                animate={{
                    opacity: stage === "results" ? 0.3 : 1,
                    scale: stage === "results" ? 0.95 : 1,
                    filter: stage === "results" ? "blur(8px)" : "blur(0px)",
                }}
                transition={{ duration: 1.2, ease: [0.4, 0, 0.2, 1] }}
            >
                <span
                    className="font-black uppercase leading-none"
                    style={{ fontSize: '15vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em', whiteSpace: 'nowrap' }}
                >
                    {stage === "results" ? "OUTREACH" : "GENERATE"}
                </span>
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 HERO ROBOT — breathing animation, recedes on results
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="relative z-[3] flex items-center justify-center"
                style={{ height: '62vh' }}
                animate={{
                    scale: stage === "results" ? 0.75 : 1,
                    opacity: stage === "results" ? 0.15 : 1,
                    filter: stage === "results" ? "blur(6px)" : "blur(0px)",
                    y: stage === "results" ? -40 : 0,
                }}
                transition={{ duration: 1.2, ease: [0.4, 0, 0.2, 1] }}
            >
                {/* Staggered entrance */}
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 30 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{ duration: 1, delay: 0.4, ease: [0.4, 0, 0.2, 1] }}
                    className="w-full max-w-[650px] h-full"
                    style={{ filter: 'grayscale(100%) contrast(120%) brightness(80%)' }}
                >
                    {/* Robot breathing float */}
                    <motion.div
                        animate={{ y: [0, -20, 0] }}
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
                 LEFT EDGE HUD — fades in RESULTS state
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="fixed left-8 top-1/2 -translate-y-1/2 z-[15] space-y-5"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: stage === "results" ? 0.3 : 1, x: 0 }}
                transition={{ duration: 0.8, delay: 0.6 }}
            >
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
                <div className="space-y-1 pt-3">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">TONE</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                    <div className="flex items-center gap-1.5">
                        <Gauge className="h-[10px] w-[10px] text-neutral-700" />
                        <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-600">PROFESSIONAL</span>
                    </div>
                </div>
                <div className="space-y-1 pt-3">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">LLM</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                    <div className="text-[8px] font-mono text-neutral-700 space-y-0.5">
                        <div>MODEL <span className="text-neutral-500">LLAMA 3.1</span></div>
                        <div className="flex items-center gap-1.5">
                            STATUS
                            <div className="w-1 h-1 rounded-full bg-emerald-500/60" />
                            <span className="text-emerald-500/50">{stage === "generating" ? 'GENERATING' : 'READY'}</span>
                        </div>
                        <div>MEMORY <span className="text-neutral-500">47</span></div>
                    </div>
                </div>
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 RIGHT EDGE HUD — dims in results, metrics still visible
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="fixed right-8 top-1/2 -translate-y-1/2 z-[15] space-y-5 w-44"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: stage === "results" ? 0.3 : 1, x: 0 }}
                transition={{ duration: 0.8, delay: 0.7 }}
            >
                <div className="space-y-1">
                    <span className="text-[9px] font-mono tracking-[0.2em] text-neutral-600">QUALITY METRICS</span>
                    <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />
                </div>
                {METRICS.map((metric) => (
                    <div key={metric.label} className="space-y-1">
                        <div className="flex justify-between">
                            <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-700">{metric.label}</span>
                            <span className="text-[9px] font-mono text-neutral-500">{stage === "results" ? `${metric.value}%` : '—'}</span>
                        </div>
                        <div className="h-px bg-white/[0.04] relative overflow-hidden">
                            <motion.div
                                initial={{ width: 0 }}
                                animate={{ width: stage === "results" ? `${metric.value}%` : '0%' }}
                                transition={{ duration: 1.2, delay: 0.5, ease: [0.4, 0, 0.2, 1] }}
                                className="h-full bg-white/20 absolute left-0 top-0"
                            />
                        </div>
                    </div>
                ))}
            </motion.div>

            {/* ══════════════════════════════════════════════════
                 CENTER STAGE — Results Glass Pane (only in RESULTS)
                 ══════════════════════════════════════════════════ */}
            <AnimatePresence>
                {stage === "results" && (
                    <motion.div
                        key="results-pane"
                        initial={{ opacity: 0, y: 60, scale: 0.95 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 40, scale: 0.95 }}
                        transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1] }}
                        className="fixed inset-0 z-[20] flex items-center justify-center px-8 pointer-events-none"
                        style={{ top: '-2vh' }}
                    >
                        <div className="w-full max-w-2xl pointer-events-auto">
                            {/* Glass pane */}
                            <div
                                className="rounded-sm border border-white/[0.08] overflow-hidden"
                                style={{
                                    background: 'rgba(0,0,0,0.45)',
                                    backdropFilter: 'blur(40px)',
                                    WebkitBackdropFilter: 'blur(40px)',
                                }}
                            >
                                {/* Channel tabs */}
                                <div className="flex items-center border-b border-white/[0.06] px-6 pt-5 pb-0 gap-6">
                                    {CHANNELS.map((channel) => {
                                        const Icon = channel.icon
                                        const isActive = activeChannel === channel.id
                                        return (
                                            <button
                                                key={channel.id}
                                                onClick={() => setActiveChannel(channel.id)}
                                                className={`flex items-center gap-1.5 pb-3 relative ${isActive ? 'text-white' : 'text-neutral-700 hover:text-neutral-500'}`}
                                                style={{ transition: 'none' }}
                                            >
                                                <Icon className="h-3 w-3" />
                                                <span className="text-[9px] font-mono tracking-[0.15em]">{channel.label}</span>
                                                {isActive && (
                                                    <motion.div
                                                        layoutId="result-tab"
                                                        className="absolute bottom-0 left-0 right-0 h-[1px] bg-white/60"
                                                        transition={{ type: "spring", stiffness: 500, damping: 35 }}
                                                    />
                                                )}
                                            </button>
                                        )
                                    })}
                                </div>

                                {/* Message body — typewriter reveal */}
                                <div className="p-6 md:p-8 min-h-[280px]">
                                    <ResultTypewriter
                                        key={activeChannel}
                                        text={GENERATED_MESSAGES[activeChannel]}
                                        speed={16}
                                    />
                                </div>

                                {/* Bottom actions */}
                                <div className="flex items-center justify-between px-6 py-4 border-t border-white/[0.04]">
                                    <button
                                        onClick={handleBack}
                                        className="text-[9px] font-mono tracking-[0.2em] text-neutral-600 hover:text-white"
                                        style={{ transition: 'none' }}
                                    >
                                        ← BACK TO INPUT
                                    </button>
                                    <div className="flex items-center gap-4">
                                        <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700">
                                            {GENERATED_MESSAGES[activeChannel].length} CHARS
                                        </span>
                                        <button
                                            onClick={handleCopy}
                                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-sm bg-white text-[#050505] text-[9px] font-mono font-semibold tracking-[0.15em] uppercase hover:scale-105"
                                            style={{ transition: 'transform 0s' }}
                                        >
                                            {copied ? (
                                                <><Check className="h-2.5 w-2.5" /> COPIED</>
                                            ) : (
                                                <><Copy className="h-2.5 w-2.5" /> COPY</>
                                            )}
                                        </button>
                                    </div>
                                </div>
                            </div>

                            {/* Micro-info below pane */}
                            <div className="flex justify-between mt-3 px-1">
                                <span className="text-[8px] font-mono tracking-[0.2em] text-neutral-800">
                                    GENERATED BY LLAMA 3.1 (OFFLINE)
                                </span>
                                <span className="text-[8px] font-mono tracking-[0.2em] text-neutral-800">
                                    LATENCY: 2.4S
                                </span>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ══════════════════════════════════════════════════
                 FLOATING COMMAND BAR — transforms during stages
                 ══════════════════════════════════════════════════ */}
            <motion.div
                className="fixed bottom-0 left-0 right-0 z-50"
                animate={{
                    opacity: stage === "results" ? 0 : 1,
                    y: stage === "results" ? 20 : 0,
                }}
                transition={{ duration: 0.6 }}
            >
                <div className="border-t border-white/[0.06] bg-[#050505]/70 backdrop-blur-2xl">
                    <div className="max-w-2xl mx-auto flex items-center gap-4 px-6 py-4">
                        {/* Staggered entrance for CMD label */}
                        <motion.span
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 0.8 }}
                            className="text-[9px] font-mono tracking-[0.3em] text-neutral-700 shrink-0"
                        >
                            CMD
                        </motion.span>
                        <div className="h-3 w-px bg-white/[0.08]" />

                        <motion.input
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 1.0 }}
                            type="text"
                            value={url}
                            onChange={(e) => setUrl(e.target.value)}
                            placeholder={placeholderText}
                            disabled={stage !== "idle"}
                            className="flex-1 bg-transparent text-sm font-mono text-white placeholder:text-neutral-800 focus:outline-none disabled:opacity-40"
                        />

                        <motion.button
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ delay: 1.2 }}
                            onClick={handleGenerate}
                            disabled={stage !== "idle" || !url}
                            whileHover={{ scale: 1.05, letterSpacing: '0.25em' }}
                            whileTap={{ scale: 0.97 }}
                            className="flex items-center gap-2 px-5 py-2 rounded-sm bg-white text-[#050505] text-[10px] font-mono font-semibold uppercase tracking-[0.15em] disabled:opacity-15 disabled:cursor-not-allowed"
                        >
                            {stage === "generating" ? (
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
            </motion.div>
        </div>
    )
}
