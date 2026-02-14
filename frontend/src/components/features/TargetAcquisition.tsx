import { useState, useEffect, useRef, useCallback } from "react"
import { motion, AnimatePresence, useMotionValue, useTransform } from "framer-motion"
import {
    ArrowRight, Linkedin, Twitter, Database, Gauge,
    Mail, MessageCircle, Phone, Instagram, Send, Copy, Check, RefreshCw,
    ChevronUp, Github, Globe2, StickyNote, Crosshair, MessageSquareDashed, Languages, ImagePlus
} from "lucide-react"
import { Globe } from "@/components/ui/globe"
import { SplineScene } from "@/components/ui/spline-scene"
import { MOTION } from "@/lib/motion-config"
import { TypewriterText } from "@/components/ui/typewriter-text"
import { SUBJECT_VARIANTS, CHANNEL_REPLY_SCORES } from "@/lib/dummy-data"
import { LinkedInScreenshotUpload } from "@/components/features/LinkedInScreenshotUpload"

// ── Config ─────────────────────────────────────────────
const CHANNELS = [
    { id: "email", label: "EMAIL", icon: Mail },
    { id: "linkedin", label: "LINKEDIN", icon: Linkedin },
    { id: "whatsapp", label: "WHATSAPP", icon: Phone },
    { id: "instagram", label: "INSTAGRAM", icon: Instagram },
    { id: "sms", label: "SMS", icon: Send },
]

const DATA_SOURCES = [
    { icon: Github, label: "GITHUB", status: "ACTIVE", signal: 3 },
    { icon: Linkedin, label: "LINKEDIN", status: "ACTIVE", signal: 2 },
    { icon: Twitter, label: "TWITTER/X", status: "ACTIVE", signal: 1 },
    { icon: Database, label: "KNOWLEDGE", status: "47 REC", signal: 3 },
]

const METRICS = [
    { label: "PERSONALIZATION", value: 87 },
    { label: "TONE MATCH", value: 92 },
    { label: "CTA CLARITY", value: 78 },
    { label: "REPLY PROB.", value: 65 },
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

// ── Signal Bars ─────────────────────────────────────────
const SignalBars = ({ level }: { level: number }) => (
    <div className="flex items-end gap-[2px] h-3 ml-auto">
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

// ── Result Typewriter Removed (replaced by TypewriterText component) ──

// ═══════════════════════════════════════════════════════════
//  MAIN
// ═══════════════════════════════════════════════════════════

type Stage = "idle" | "generating" | "results"

export const TargetAcquisition = ({
    onScanComplete,
    url,
    stage,
    onUrlChange,
    onStageChange,
    onDataReceived
}: {
    onScanComplete: () => void
    url: string
    stage: "idle" | "generating" | "results"
    onUrlChange: (url: string) => void
    onStageChange: (stage: "idle" | "generating" | "results") => void
    onDataReceived: (data: any) => void
}) => {
    const [activeChannel, setActiveChannel] = useState("email")
    const [copied, setCopied] = useState(false)
    const [expanded, setExpanded] = useState(false)
    const [subjectVariant, setSubjectVariant] = useState(0)
    const [language, setLanguage] = useState("EN")
    const [toneOverride, setToneOverride] = useState("AUTO")
    const [sources, setSources] = useState({
        twitter: "",
        instagram: "",
        github: "",
        company: "",
        notes: "",
        recipient_post: "",
    })
    const [missionBrief, setMissionBrief] = useState("")
    const [ocrScreenshots, setOcrScreenshots] = useState<any[]>([])
    const containerRef = useRef<HTMLDivElement>(null)

    const mouseX = useMotionValue(0.5)
    const mouseY = useMotionValue(0.5)
    const handleMouseMove = useCallback((e: React.MouseEvent) => {
        if (containerRef.current) {
            const rect = containerRef.current.getBoundingClientRect()
            mouseX.set((e.clientX - rect.left) / rect.width)
            mouseY.set((e.clientY - rect.top) / rect.height)
        }

        // Forward mouse events to Spline canvas for extended interaction area
        const canvas = containerRef.current?.querySelector('canvas')
        if (canvas && e.target !== canvas) {
            canvas.dispatchEvent(new MouseEvent('mousemove', {
                clientX: e.clientX,
                clientY: e.clientY,
                bubbles: true
            }))
        }
    }, [])
    const gradientBg = useTransform(
        [mouseX, mouseY],
        ([x, y]: number[]) =>
            `radial-gradient(600px circle at ${(x as number) * 100}% ${(y as number) * 100}%, rgba(255,255,255,0.025), transparent 55%)`
    )

    const placeholderText = useTypewriter("GitHub username (optional, e.g. torvalds)...", 30, stage === "idle")

    const handleGenerate = async () => {
        const hasIntel = url || sources.notes || sources.twitter || sources.instagram || ocrScreenshots.length > 0
        if (!hasIntel || stage !== "idle") return
        onStageChange("generating")

        try {
            const response = await fetch("http://localhost:8000/generate", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    github_username: url, // Primary input is now GitHub
                    linkedin_url: sources.notes.startsWith("http") ? sources.notes : sources.instagram, // Heuristic or reuse
                    twitter_handle: sources.twitter,
                    company_name: sources.company,
                    linkedin_text: sources.notes,
                    ocr_screenshots: ocrScreenshots,
                    pitch: missionBrief,
                    language: language,
                    tone_override: toneOverride,
                    recipient_post: sources.recipient_post,
                    generate_outreach: true
                }),
            })

            if (!response.ok) {
                const errorData = await response.json()
                throw new Error(errorData.detail || "Failed to generate persona")
            }

            const data = await response.json()
            onDataReceived(data)
            onStageChange("results")
            onScanComplete()
        } catch (error) {
            console.error("Error generating persona:", error)
            onStageChange("idle")
            alert(`Analysis failed: ${error instanceof Error ? error.message : "Unknown error"}`)
        }
    }

    // Use actual data if available, fallback to dummy for visuals where needed
    const dataReceived = (window as any)._lastPersonaData
    const currentMessage = dataReceived?.outreach?.messages?.[activeChannel] || GENERATED_MESSAGES[activeChannel]

    const handleCopy = () => {
        const body = currentMessage?.body || currentMessage
        if (body) {
            navigator.clipboard.writeText(body)
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        }
    }

    const handleBack = () => {
        onStageChange("idle")
        onUrlChange("")
    }

    return (
        <div
            ref={containerRef}
            onMouseMove={handleMouseMove}
            className="w-full min-h-screen relative overflow-hidden"
        >
            {/* ═══ z-0: BACKGROUND LAYER ═══ */}
            <motion.div className="fixed inset-0 pointer-events-none z-0" style={{ background: gradientBg }} />
            <div className="fixed inset-0 bg-grid pointer-events-none opacity-15 z-0" />
            <svg className="fixed inset-0 w-full h-full pointer-events-none z-0" style={{ opacity: 0.03 }}>
                <line x1="12%" y1="38%" x2="32%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="12%" y1="52%" x2="32%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="88%" y1="38%" x2="68%" y2="48%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
                <line x1="88%" y1="52%" x2="68%" y2="52%" stroke="white" strokeWidth="0.5" strokeDasharray="6 6" />
            </svg>
            <div className="fixed bottom-[-60px] right-[-60px] w-[200px] h-[200px] opacity-[0.03] pointer-events-none z-0">
                <Globe className="w-full h-full" />
            </div>
            <motion.div
                className="fixed inset-0 flex items-center justify-center pointer-events-none select-none overflow-hidden z-0"
                animate={{
                    opacity: stage === "results" ? 0.12 : 1,
                    scale: stage === "results" ? 0.9 : 1,
                    filter: stage === "results" ? "blur(14px)" : "blur(0px)",
                }}
                transition={{ duration: MOTION.duration.macro, ease: MOTION.ease.premium }}
            >
                <span
                    className="font-black uppercase leading-none"
                    style={{ fontSize: '15vw', color: 'rgba(255,255,255,0.02)', letterSpacing: '-0.04em', whiteSpace: 'nowrap' }}
                >
                    {stage === "results" ? "ANALYSIS" : "GENERATE"}
                </span>
            </motion.div>

            {/* ═══ z-10: CONTENT LAYER (Robot + Results — 750px central column) ═══ */}

            {/* Robot — constrained to original size but receiving proxied events */}
            <motion.div
                className="relative z-10 flex items-center justify-center pt-16 mx-auto max-w-[750px]"
                style={{ height: '52vh' }}
                animate={{
                    scale: stage === "results" ? 0.8 : 1,
                    opacity: stage === "results" ? 0.08 : 1,
                    filter: stage === "results" ? "blur(12px)" : "blur(0px)",
                    y: stage === "results" ? -50 : 0,
                }}
                transition={{ duration: MOTION.duration.macro, ease: MOTION.ease.premium }}
            >
                <motion.div
                    initial={{ opacity: 0, scale: 0.9, y: 30 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    transition={{ duration: 1, delay: 0.3, ease: [0.4, 0, 0.2, 1] }}
                    className="w-full max-w-[550px] h-full"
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

            {/* Results — constrained to 750px central column, with 40vh bottom pad */}
            <AnimatePresence>
                {stage === "results" && (
                    <motion.div
                        key="results-card"
                        initial={{ opacity: 0, y: 100, scale: 0.93 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 60, scale: 0.95 }}
                        transition={{ duration: MOTION.duration.macro, ease: MOTION.ease.premium }}
                        className="fixed inset-0 z-[25] flex items-center justify-center pointer-events-none px-4 py-8 overflow-y-auto"
                    >
                        <div className="w-full max-w-[700px] mx-auto pointer-events-auto my-auto">
                            {/* Glass pane */}
                            <div
                                className="rounded-2xl overflow-hidden border border-white/[0.12]"
                                style={{
                                    background: 'rgba(8,8,8,0.82)',
                                    backdropFilter: 'blur(48px)',
                                    WebkitBackdropFilter: 'blur(48px)',
                                    boxShadow: '0 0 80px rgba(200,200,220,0.06), 0 0 160px rgba(180,180,200,0.03), inset 0 1px 0 rgba(255,255,255,0.06)',
                                }}
                            >
                                {/* Segmented Control with reply scores */}
                                <div className="px-5 pt-5 pb-0">
                                    <div className="inline-flex items-center rounded-full bg-black/50 border border-white/[0.08] p-[3px]">
                                        {CHANNELS.map((channel) => {
                                            const Icon = channel.icon
                                            const isActive = activeChannel === channel.id
                                            const replyScore = CHANNEL_REPLY_SCORES[channel.id]
                                            return (
                                                <button
                                                    key={channel.id}
                                                    onClick={() => { setActiveChannel(channel.id); setSubjectVariant(0) }}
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
                                                    <span className={`text-[10px] font-mono tracking-[0.1em] relative z-10 ${isActive ? 'text-black font-semibold' : 'text-neutral-500'}`}>
                                                        {channel.label}
                                                    </span>
                                                    <span className={`text-[9px] font-mono relative z-10 ${isActive ? 'text-black/50' : 'text-neutral-500'}`}>
                                                        {replyScore}%
                                                    </span>
                                                </button>
                                            )
                                        })}
                                    </div>
                                </div>

                                {/* Subject with A/B variants */}
                                <div className="px-6 pt-5 pb-3 border-b border-white/[0.04]">
                                    <div className="flex items-center justify-between">
                                        <div className="flex items-baseline gap-3 flex-1 min-w-0">
                                            <span className="text-[10px] font-mono tracking-[0.2em] text-neutral-400 uppercase shrink-0">SUBJECT</span>
                                            <span className="text-sm text-white font-medium truncate">
                                                {(SUBJECT_VARIANTS[activeChannel] || [])[subjectVariant] || currentMessage.subject}
                                            </span>
                                        </div>
                                        {(SUBJECT_VARIANTS[activeChannel]?.length || 0) > 1 && (
                                            <div className="flex items-center gap-1 ml-3 shrink-0">
                                                {SUBJECT_VARIANTS[activeChannel].map((_, i) => (
                                                    <button
                                                        key={i}
                                                        onClick={() => setSubjectVariant(i)}
                                                        className={`px-2 py-0.5 rounded text-[8px] font-mono tracking-[0.1em] border ${subjectVariant === i
                                                            ? 'border-white/[0.15] text-white bg-white/[0.06]'
                                                            : 'border-white/[0.06] text-neutral-600 hover:text-neutral-400'
                                                            }`}
                                                        style={{ transition: 'none' }}
                                                    >
                                                        {String.fromCharCode(65 + i)}
                                                    </button>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                </div>

                                {/* Body */}
                                <div className="px-6 py-6 min-h-[200px] max-h-[45vh] overflow-y-auto no-scrollbar">
                                    <div className="text-xl md:text-2xl text-neutral-200 leading-relaxed font-sans whitespace-pre-line">
                                        {currentMessage.body}
                                    </div>
                                </div>

                                {/* Actions — 3-way split */}
                                <div className="flex border-t border-white/[0.06]">
                                    <button
                                        onClick={handleCopy}
                                        className="flex-1 flex items-center justify-center gap-2 py-4 text-white hover:bg-white/[0.04] border-r border-white/[0.06] rounded-bl-2xl"
                                        style={{ transition: 'none' }}
                                    >
                                        {copied ? (
                                            <><Check className="h-3.5 w-3.5 text-emerald-400" /><span className="text-[11px] font-mono tracking-[0.15em] text-emerald-400">COPIED</span></>
                                        ) : (
                                            <><Copy className="h-3.5 w-3.5" /><span className="text-[11px] font-mono tracking-[0.15em]">COPY</span></>
                                        )}
                                    </button>
                                    <button
                                        className="flex-1 flex items-center justify-center gap-2 py-4 text-neutral-500 hover:text-white hover:bg-white/[0.04] border-r border-white/[0.06]"
                                        style={{ transition: 'none' }}
                                    >
                                        <RefreshCw className="h-3.5 w-3.5" />
                                        <span className="text-[11px] font-mono tracking-[0.15em]">REGENERATE</span>
                                    </button>
                                    <button
                                        className="flex-1 flex items-center justify-center gap-2 py-4 text-neutral-500 hover:text-white hover:bg-white/[0.04] rounded-br-2xl"
                                        style={{ transition: 'none' }}
                                    >
                                        <MessageSquareDashed className="h-3.5 w-3.5" />
                                        <span className="text-[11px] font-mono tracking-[0.15em]">SIMULATE REPLY</span>
                                    </button>
                                </div>
                            </div>

                            <div className="flex justify-between items-center mt-4 px-2">
                                <button onClick={handleBack} className="text-[10px] font-mono tracking-[0.15em] text-neutral-500 hover:text-white" style={{ transition: 'none' }}>← NEW TARGET</button>
                                <div className="flex items-center gap-3">
                                    <span className="text-[8px] font-mono tracking-[0.1em] text-neutral-700 bg-white/[0.03] px-1.5 py-0.5 rounded border border-white/[0.04]">{language}</span>
                                    <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-700">{currentMessage.body.length} CHARS · LLAMA 3.1</span>
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>

            {/* ═══ z-50: HUD LAYER (Fixed overlays — never scroll) ═══ */}

            {/* ── LEFT HUD: LIVE TELEMETRY ── */}
            <motion.div
                className="fixed left-8 top-1/2 -translate-y-1/2 z-50 w-44"
                initial={{ opacity: 0, x: -10 }}
                animate={{
                    opacity: stage === "results" ? 0.2 : 0.9,
                    x: 0,
                }}
                transition={{ duration: 0.8, delay: 0.5 }}
            >
                {/* Header */}
                <div className="mb-5">
                    <span className="text-[10px] font-mono tracking-widest text-neutral-400 uppercase">LIVE SOURCES</span>
                    <div className="w-8 h-px bg-gradient-to-r from-white/15 to-transparent mt-1.5" />
                </div>

                {/* Items with circuit line */}
                <div className="relative pl-5 flex flex-col gap-6">
                    {/* Vertical circuit line */}
                    <div className="absolute left-[5px] top-1 bottom-1 w-[1px] bg-white/[0.1]" />

                    {DATA_SOURCES.map((source, i) => (
                        <div key={source.label} className="relative flex items-center h-8 gap-3">
                            {/* Node dot */}
                            <div
                                className="absolute left-[-17px] top-1/2 -translate-y-1/2 w-[5px] h-[5px] rounded-full bg-emerald-500 animate-pulse-slow"
                                style={{ animationDelay: `${i * 0.7}s` }}
                            />
                            {/* Horizontal tap */}
                            <div className="absolute left-[-12px] top-1/2 -translate-y-[0.5px] w-3 h-[1px] bg-white/[0.1]" />

                            <source.icon className="h-3.5 w-3.5 text-neutral-400 shrink-0" />
                            <div className="flex flex-col min-w-0">
                                <span className="text-[10px] font-mono tracking-widest uppercase text-neutral-400 leading-none">{source.label}</span>
                                <span className="text-[8px] font-mono tracking-wider text-emerald-500/60 mt-0.5">{source.status}</span>
                            </div>
                            <SignalBars level={source.signal} />
                        </div>
                    ))}
                </div>

                {/* Tone */}
                <div className="mt-6 pt-4 border-t border-white/[0.05]">
                    <div className="flex items-center gap-2 h-8">
                        <Gauge className="h-3 w-3 text-neutral-500 shrink-0" />
                        <span className="text-[10px] font-mono tracking-widest uppercase text-neutral-400">PROFESSIONAL</span>
                    </div>
                </div>
            </motion.div>

            {/* ── RIGHT HUD: TELEMETRY (only on results) ── */}
            <AnimatePresence>
                {stage === "results" && (
                    <motion.div
                        key="right-telemetry"
                        initial={{ opacity: 0, x: 15 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 15 }}
                        transition={{ duration: 0.8, delay: 0.4 }}
                        className="fixed right-8 top-1/2 -translate-y-1/2 z-50 w-44"
                    >
                        <div className="mb-5">
                            <span className="text-[10px] font-mono tracking-widest text-neutral-400 uppercase">QUALITY METRICS</span>
                            <div className="w-8 h-px bg-gradient-to-r from-white/15 to-transparent mt-1.5" />
                        </div>

                        <div className="flex flex-col gap-5">
                            {METRICS.map((metric, i) => (
                                <motion.div
                                    key={metric.label}
                                    initial={{ opacity: 0, y: 8 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: 0.6 + i * 0.12 }}
                                    className="space-y-1.5"
                                >
                                    <div className="flex justify-between items-baseline">
                                        <span className="text-[10px] font-mono tracking-widest uppercase text-neutral-400">{metric.label}</span>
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

            {/* ── BOTTOM: COMMAND BAR ── */}
            <motion.div
                className="fixed bottom-[8vh] left-1/2 -translate-x-1/2 z-50 w-full max-w-[640px] px-4"
                animate={{
                    opacity: stage === "results" ? 0 : 1,
                    y: stage === "results" ? 40 : 0,
                    scale: stage === "results" ? 0.95 : 1,
                }}
                transition={{ duration: 0.8, ease: MOTION.ease.premium }}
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
                    {/* ── Expanded Intel Panel ── */}
                    <AnimatePresence>
                        {expanded && (
                            <motion.div
                                initial={{ height: 0, opacity: 0 }}
                                animate={{ height: 'auto', opacity: 1 }}
                                exit={{ height: 0, opacity: 0 }}
                                transition={{ duration: 0.4, ease: MOTION.ease.premium }}
                                className="overflow-hidden"
                            >
                                <div className="px-5 pt-5 pb-5 space-y-5">
                                    {/* Mission Brief */}
                                    <div>
                                        <div className="flex items-center gap-2 mb-2.5">
                                            <Crosshair className="h-3.5 w-3.5 text-neutral-500" />
                                            <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase">Mission Brief</span>
                                        </div>
                                        <textarea
                                            value={missionBrief}
                                            onChange={(e) => setMissionBrief(e.target.value)}
                                            placeholder="What's this outreach for? e.g. Pitch our AI analytics platform, Recruit for Senior ML role..."
                                            disabled={stage !== "idle"}
                                            rows={2}
                                            className="w-full bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5 text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none focus:border-white/[0.15] resize-none disabled:opacity-40"
                                            style={{ transition: 'border-color 0.2s' }}
                                        />
                                    </div>

                                    {/* Additional Sources Grid */}
                                    <div>
                                        <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase mb-2.5 block">Additional Intel Sources</span>
                                        <div className="grid grid-cols-2 gap-2.5">
                                            {/* Twitter */}
                                            <div className="flex items-center gap-2.5 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5">
                                                <Twitter className="h-3.5 w-3.5 text-neutral-500 shrink-0" />
                                                <input
                                                    type="text"
                                                    value={sources.twitter}
                                                    onChange={(e) => setSources(s => ({ ...s, twitter: e.target.value }))}
                                                    placeholder="@handle"
                                                    disabled={stage !== "idle"}
                                                    className="flex-1 bg-transparent text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40 min-w-0"
                                                />
                                            </div>
                                            {/* Instagram */}
                                            <div className="flex items-center gap-2.5 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5">
                                                <Instagram className="h-3.5 w-3.5 text-neutral-500 shrink-0" />
                                                <input
                                                    type="text"
                                                    value={sources.instagram}
                                                    onChange={(e) => setSources(s => ({ ...s, instagram: e.target.value }))}
                                                    placeholder="@handle"
                                                    disabled={stage !== "idle"}
                                                    className="flex-1 bg-transparent text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40 min-w-0"
                                                />
                                            </div>
                                            {/* GitHub */}
                                            <div className="flex items-center gap-2.5 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5">
                                                <Github className="h-3.5 w-3.5 text-neutral-500 shrink-0" />
                                                <input
                                                    type="text"
                                                    value={sources.github}
                                                    onChange={(e) => setSources(s => ({ ...s, github: e.target.value }))}
                                                    placeholder="username"
                                                    disabled={stage !== "idle"}
                                                    className="flex-1 bg-transparent text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40 min-w-0"
                                                />
                                            </div>
                                            {/* Company */}
                                            <div className="flex items-center gap-2.5 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5">
                                                <Globe2 className="h-3.5 w-3.5 text-neutral-500 shrink-0" />
                                                <input
                                                    type="text"
                                                    value={sources.company}
                                                    onChange={(e) => setSources(s => ({ ...s, company: e.target.value }))}
                                                    placeholder="company.com"
                                                    disabled={stage !== "idle"}
                                                    className="flex-1 bg-transparent text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40 min-w-0"
                                                />
                                            </div>
                                        </div>
                                    </div>

                                    {/* Manual Notes */}
                                    <div className="flex items-start gap-2.5 bg-white/[0.03] border border-white/[0.06] rounded-lg px-3.5 py-2.5">
                                        <StickyNote className="h-3.5 w-3.5 text-neutral-500 shrink-0 mt-0.5" />
                                        <textarea
                                            value={sources.notes}
                                            onChange={(e) => setSources(s => ({ ...s, notes: e.target.value }))}
                                            placeholder="Manual LinkedIn profile text (paste here)..."
                                            disabled={stage !== "idle"}
                                            rows={2}
                                            className="flex-1 bg-transparent text-[13px] font-mono text-white placeholder:text-neutral-600 focus:outline-none resize-none disabled:opacity-40 min-w-0"
                                        />
                                    </div>

                                    {/* Language & Tone Preferences */}
                                    <div className="grid grid-cols-2 gap-4">
                                        <div>
                                            <div className="flex items-center gap-2 mb-2.5">
                                                <Languages className="h-3.5 w-3.5 text-neutral-500" />
                                                <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase">Language</span>
                                            </div>
                                            <div className="inline-flex items-center rounded-lg bg-white/[0.03] border border-white/[0.06] p-[2px]">
                                                {['EN', 'HI', 'HINGLISH'].map((lang) => (
                                                    <button
                                                        key={lang}
                                                        onClick={() => setLanguage(lang)}
                                                        disabled={stage !== 'idle'}
                                                        className={`relative px-3 py-1.5 text-[10px] font-mono tracking-[0.1em] disabled:opacity-40 ${language === lang ? 'text-white' : 'text-neutral-600'
                                                            }`}
                                                        style={{ transition: 'none' }}
                                                    >
                                                        {language === lang && (
                                                            <motion.div
                                                                layoutId="lang-pill"
                                                                className="absolute inset-0 bg-white/[0.08] rounded-md"
                                                                transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                                                            />
                                                        )}
                                                        <span className="relative z-10">{lang}</span>
                                                    </button>
                                                ))}
                                            </div>
                                        </div>
                                        <div>
                                            <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-400 uppercase mb-2.5 block">Tone Override</span>
                                            <div className="inline-flex items-center rounded-lg bg-white/[0.03] border border-white/[0.06] p-[2px]">
                                                {['AUTO', 'FORMAL', 'CASUAL'].map((tone) => (
                                                    <button
                                                        key={tone}
                                                        onClick={() => setToneOverride(tone)}
                                                        disabled={stage !== 'idle'}
                                                        className={`relative px-3 py-1.5 text-[10px] font-mono tracking-[0.1em] disabled:opacity-40 ${toneOverride === tone ? 'text-white' : 'text-neutral-600'
                                                            }`}
                                                        style={{ transition: 'none' }}
                                                    >
                                                        {toneOverride === tone && (
                                                            <motion.div
                                                                layoutId="tone-pill"
                                                                className="absolute inset-0 bg-white/[0.08] rounded-md"
                                                                transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                                                            />
                                                        )}
                                                        <span className="relative z-10">{tone}</span>
                                                    </button>
                                                ))}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                <div className="h-px bg-gradient-to-r from-transparent via-white/[0.06] to-transparent" />
                            </motion.div>
                        )}
                    </AnimatePresence>

                    {/* ── Primary Input Row (GitHub & Mission & Paste) ── */}
                    <div className="px-5 pt-6 pb-2 flex items-center justify-between">
                        <span className="text-[11px] font-mono font-bold tracking-[0.3em] text-neutral-500 uppercase">Input Terminal (Intelligence)</span>
                        <button
                            onClick={() => setExpanded(!expanded)}
                            disabled={stage !== "idle"}
                            className="flex items-center gap-1.5 text-[10px] font-mono font-bold tracking-[0.15em] text-neutral-500 hover:text-white uppercase disabled:opacity-30 transition-colors"
                        >
                            {expanded ? 'Fewer Sources' : '+ Add Social Intelligence (LinkedIn/X)'}
                            <motion.div animate={{ rotate: expanded ? 180 : 0 }} transition={{ duration: 0.3 }}>
                                <ChevronUp className="h-3 w-3" />
                            </motion.div>
                        </button>
                    </div>

                    <div className="px-5 space-y-4 pb-4">
                        {/* Row 1: GitHub Username (Primary) */}
                        <div className="flex items-center gap-4 group/input">
                            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] group-focus-within/input:border-white/[0.15] group-focus-within/input:bg-white/[0.05] transition-all">
                                <Github className="h-5 w-5 text-neutral-400 group-focus-within/input:text-white" />
                            </div>
                            <input
                                type="text"
                                value={url}
                                onChange={(e) => onUrlChange(e.target.value)}
                                onKeyDown={(e) => e.key === "Enter" && handleGenerate()}
                                placeholder={placeholderText}
                                disabled={stage !== "idle"}
                                className="flex-1 bg-transparent text-[16px] font-mono text-white placeholder:text-neutral-600 focus:outline-none disabled:opacity-40"
                            />
                        </div>

                        {/* Row 2: Mission Brief (CTA) */}
                        <div className="flex items-start gap-4 group/input">
                            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] mt-0.5 group-focus-within/input:border-white/[0.15] group-focus-within/input:bg-white/[0.05] transition-all">
                                <Crosshair className="h-5 w-5 text-neutral-400 group-focus-within/input:text-white" />
                            </div>
                            <textarea
                                value={missionBrief}
                                onChange={(e) => setMissionBrief(e.target.value)}
                                placeholder="Core Mission Brief / Call to Action..."
                                disabled={stage !== "idle"}
                                rows={2}
                                className="flex-1 bg-transparent text-[15px] font-mono text-white placeholder:text-neutral-600 focus:outline-none resize-none disabled:opacity-40 leading-relaxed"
                            />
                        </div>

                        {/* Row 3: Recipient Post (Tone Intelligence) */}
                        <div className="flex items-start gap-4 group/input">
                            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] mt-0.5 group-focus-within/input:border-white/[0.15] group-focus-within/input:bg-white/[0.05] transition-all">
                                <MessageSquareDashed className="h-5 w-5 text-neutral-400 group-focus-within/input:text-white" />
                            </div>
                            <div className="flex-1 space-y-1.5">
                                <span className="text-[9px] font-mono font-bold tracking-[0.2em] text-neutral-500 uppercase ml-1">Tone Intelligence (Optional)</span>
                                <textarea
                                    value={sources.recipient_post}
                                    onChange={(e) => setSources(s => ({ ...s, recipient_post: e.target.value }))}
                                    placeholder="Paste a specific post/comment to mimic their style (vibe, slang, emoji usage)..."
                                    disabled={stage !== "idle"}
                                    rows={2}
                                    className="w-full bg-transparent text-[14px] font-mono text-white placeholder:text-neutral-600 focus:outline-none resize-none disabled:opacity-40 leading-relaxed"
                                />
                            </div>
                        </div>

                        {/* Row 4: LinkedIn Screenshot Upload */}
                        <div className="flex items-center gap-4 group/input">
                            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06]">
                                <ImagePlus className="h-5 w-5 text-neutral-400" />
                            </div>
                            <div className="flex-1">
                                <LinkedInScreenshotUpload
                                    onScreenshotsUpdated={(results) => setOcrScreenshots(results)}
                                    disabled={stage !== "idle"}
                                />
                            </div>
                        </div>

                        {/* Row 4: LinkedIn Manual Intelligence + Execute */}
                        <div className="flex items-start gap-4 group/input">
                            <div className="p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] mt-0.5 group-focus-within/input:border-white/[0.15] group-focus-within/input:bg-white/[0.05] transition-all">
                                <StickyNote className="h-5 w-5 text-neutral-400 group-focus-within/input:text-white" />
                            </div>
                            <div className="flex-1 flex items-center gap-3">
                                <textarea
                                    value={sources.notes}
                                    onChange={(e) => setSources(s => ({ ...s, notes: e.target.value }))}
                                    placeholder="Paste LinkedIn Profile Data / Manual Intel..."
                                    disabled={stage !== "idle"}
                                    rows={2}
                                    className="flex-1 bg-transparent text-[15px] font-mono text-white placeholder:text-neutral-600 focus:outline-none resize-none disabled:opacity-40 leading-relaxed"
                                />
                                <motion.button
                                    onClick={handleGenerate}
                                    disabled={stage !== "idle" || (!url && !sources.notes && !sources.twitter && !sources.instagram && ocrScreenshots.length === 0)}
                                    whileHover={{ scale: 1.04 }}
                                    whileTap={{ scale: 0.97 }}
                                    className="flex items-center gap-2 px-6 py-3 rounded-xl bg-white text-[#050505] text-[10px] font-mono font-semibold uppercase tracking-[0.15em] disabled:opacity-10 disabled:cursor-not-allowed shrink-0 shadow-[0_0_20px_rgba(255,255,255,0.1)]"
                                    style={{ backfaceVisibility: 'hidden', WebkitFontSmoothing: 'antialiased' }}
                                >
                                    {stage === "generating" ? (
                                        <ScrambleText text="PROCESSING..." className="text-[10px]" />
                                    ) : (
                                        <>EXECUTE <ArrowRight className="h-3.5 w-3.5" /></>
                                    )}
                                </motion.button>
                            </div>
                        </div>
                    </div>
                </motion.div>

                <div className="flex justify-center mt-2.5">
                    <span className="text-[9px] font-mono tracking-[0.15em] text-neutral-600">PRESS ENTER TO EXECUTE · AI-POWERED OUTREACH</span>
                </div>
            </motion.div>

            {/* ═══ SAFE ZONE: 40vh bottom padding to ensure scroll clearance ═══ */}
            <div className="pb-[40vh]" />
        </div >
    )
}
