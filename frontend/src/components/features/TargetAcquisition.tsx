import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import {
    ArrowRight, Loader2, Linkedin, Twitter, Database, Brain, Gauge,
    Mail, MessageCircle, Phone, Instagram, Send, Copy, Check, Zap
} from "lucide-react"
import { Globe } from "@/components/ui/globe"
import { SplineScene } from "@/components/ui/spline-scene"

const CHANNELS = [
    { id: "email", label: "Email", icon: Mail, angle: 0 },
    { id: "whatsapp", label: "WhatsApp", icon: Phone, angle: 72 },
    { id: "linkedin", label: "LinkedIn", icon: Linkedin, angle: 144 },
    { id: "instagram", label: "Instagram", icon: Instagram, angle: 216 },
    { id: "sms", label: "SMS", icon: Send, angle: 288 },
]

const QUALITY_METRICS = [
    { label: "Personalization", value: 87 },
    { label: "Tone Match", value: 92 },
    { label: "CTA Clarity", value: 78 },
    { label: "Reply Probability", value: 65 },
]

const DATA_SOURCES = [
    { icon: Linkedin, label: "LinkedIn", status: "connected" },
    { icon: Twitter, label: "Twitter/X", status: "connected" },
    { icon: Database, label: "Knowledge Base", status: "47 prospects" },
]

export const TargetAcquisition = ({ onScanComplete }: { onScanComplete: () => void }) => {
    const [url, setUrl] = useState("")
    const [generating, setGenerating] = useState(false)
    const [generated, setGenerated] = useState(false)
    const [activeChannel, setActiveChannel] = useState("email")
    const [copied, setCopied] = useState(false)

    const handleGenerate = () => {
        if (!url) return
        setGenerating(true)

        setTimeout(() => {
            setGenerating(false)
            setGenerated(true)
            onScanComplete()
        }, 3000)
    }

    const handleCopy = () => {
        setCopied(true)
        setTimeout(() => setCopied(false), 2000)
    }

    return (
        <div className="w-full min-h-screen flex flex-col relative overflow-hidden">
            {/* Background Effects */}
            <div className="fixed inset-0 bg-stars pointer-events-none" />
            <div className="fixed inset-0 bg-nebula pointer-events-none" />
            <div className="fixed inset-0 bg-depth pointer-events-none" />

            {/* Globe in Corner */}
            <div className="fixed bottom-[-100px] right-[-100px] w-[350px] h-[350px] opacity-40 pointer-events-none">
                <div className="absolute inset-0 corona-glow rounded-full" />
                <Globe className="w-full h-full" />
            </div>

            {/* Main Grid Layout */}
            <div className="flex-1 grid grid-cols-12 gap-4 p-5 relative z-10">

                {/* LEFT SIDEBAR: Target Analysis */}
                <div className="col-span-3 space-y-4">
                    <div className="glass rounded-xl p-4 space-y-4">
                        <div className="flex items-center gap-2 border-b border-primary/20 pb-2">
                            <Brain className="h-4 w-4 text-primary text-glow" />
                            <span className="label-hud text-glow-strong">Target Analysis</span>
                        </div>

                        {/* Spline Robot */}
                        <div className="h-[200px] rounded-lg overflow-hidden glass-card relative">
                            <SplineScene
                                scene="https://prod.spline.design/kZDDjO5HuC9GJUM2/scene.splinecode"
                                className="w-full h-full"
                            />
                            {/* Scan line overlay */}
                            <div className="absolute inset-0 pointer-events-none overflow-hidden">
                                <div className="scanline w-full h-8" />
                            </div>
                        </div>

                        {/* Data Sources */}
                        <div className="space-y-2">
                            <span className="label-hud">Data Sources</span>
                            {DATA_SOURCES.map((source) => (
                                <div key={source.label} className="flex items-center justify-between p-2 rounded-lg glass-card">
                                    <div className="flex items-center gap-2">
                                        <source.icon className="h-3.5 w-3.5 text-primary/70" />
                                        <span className="text-xs text-foreground">{source.label}</span>
                                    </div>
                                    <span className="text-[10px] font-mono text-emerald-400">{source.status}</span>
                                </div>
                            ))}
                        </div>

                        {/* Tone Detector */}
                        <div className="space-y-2">
                            <span className="label-hud">Tone Detector</span>
                            <div className="flex items-center gap-2 p-2 rounded-lg glass-card">
                                <Gauge className="h-3.5 w-3.5 text-primary" />
                                <span className="text-xs text-foreground">Professional + Friendly</span>
                                <div className="ml-auto h-2 w-2 rounded-full bg-emerald-400 glow-green" />
                            </div>
                        </div>
                    </div>

                    {/* LLM Status */}
                    <div className="glass rounded-xl p-4 space-y-3">
                        <div className="flex items-center gap-2 border-b border-primary/20 pb-2">
                            <Zap className="h-4 w-4 text-primary text-glow" />
                            <span className="label-hud text-glow">LLM Status</span>
                        </div>
                        <div className="space-y-2 text-xs">
                            <div className="flex justify-between">
                                <span className="text-secondary">Model</span>
                                <span className="font-mono text-foreground">LLaMA 3.1 (Offline)</span>
                            </div>
                            <div className="flex justify-between items-center">
                                <span className="text-secondary">Status</span>
                                <div className="flex items-center gap-1.5">
                                    <div className={`h-2 w-2 rounded-full ${generating ? 'bg-primary pulse-glow' : 'bg-emerald-400 glow-green'}`} />
                                    <span className="font-mono text-foreground">{generating ? 'Generating' : 'Ready'}</span>
                                </div>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-secondary">Memory</span>
                                <span className="font-mono text-foreground">47 prospects</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-secondary">Last Gen</span>
                                <span className="font-mono text-primary/70">2.4s</span>
                            </div>
                        </div>
                    </div>
                </div>

                {/* CENTER: Message Generator */}
                <div className="col-span-5 flex flex-col items-center justify-center space-y-6">
                    {/* Title */}
                    <div className="text-center space-y-1">
                        <h1 className="text-2xl font-light tracking-[0.3em] uppercase text-foreground text-glow-strong">
                            Message Generator
                        </h1>
                        <p className="text-xs font-mono text-primary/50 tracking-[0.15em]">
                            AI-Powered Outreach Automation
                        </p>
                    </div>

                    {/* Orbital Visualization */}
                    <div className="relative w-[320px] h-[320px]">
                        {/* Center Node (Target) */}
                        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-20 h-20 rounded-full glass glow-cyan-strong flex items-center justify-center z-20">
                            <div className="text-center">
                                <div className="text-2xl">👤</div>
                                <span className="text-[8px] font-mono text-primary/60">TARGET</span>
                            </div>
                        </div>

                        {/* Orbit Ring */}
                        <div className="absolute inset-4 rounded-full border border-primary/20" />
                        <div className="absolute inset-8 rounded-full border border-primary/10" />

                        {/* Orbiting Channels */}
                        <div className="absolute inset-0 orbit">
                            {CHANNELS.map((channel) => {
                                const Icon = channel.icon
                                const isActive = activeChannel === channel.id
                                const radian = (channel.angle * Math.PI) / 180
                                const x = 50 + 40 * Math.cos(radian)
                                const y = 50 + 40 * Math.sin(radian)

                                return (
                                    <button
                                        key={channel.id}
                                        onClick={() => setActiveChannel(channel.id)}
                                        className={`absolute w-12 h-12 -translate-x-1/2 -translate-y-1/2 rounded-full glass flex items-center justify-center transition-all duration-300 ${isActive ? 'glow-cyan-strong scale-110' : 'hover:glow-cyan'
                                            }`}
                                        style={{
                                            left: `${x}%`,
                                            top: `${y}%`,
                                            animation: 'none', // Stop individual rotation
                                            transform: `translate(-50%, -50%) rotate(${-channel.angle}deg)` // Counter-rotate
                                        }}
                                    >
                                        <Icon className={`h-5 w-5 ${isActive ? 'text-primary' : 'text-primary/50'}`}
                                            style={{ transform: `rotate(${channel.angle}deg)` }} />
                                    </button>
                                )
                            })}
                        </div>

                        {/* Connection Lines */}
                        <svg className="absolute inset-0 w-full h-full pointer-events-none">
                            {CHANNELS.map((channel) => {
                                const radian = (channel.angle * Math.PI) / 180
                                const x = 50 + 40 * Math.cos(radian)
                                const y = 50 + 40 * Math.sin(radian)
                                return (
                                    <line
                                        key={channel.id}
                                        x1="50%"
                                        y1="50%"
                                        x2={`${x}%`}
                                        y2={`${y}%`}
                                        stroke="rgba(100, 200, 255, 0.2)"
                                        strokeWidth="1"
                                        strokeDasharray="4 4"
                                    />
                                )
                            })}
                        </svg>
                    </div>

                    {/* Input Section */}
                    <div className="w-full max-w-md space-y-4">
                        <div className="glass rounded-xl p-4">
                            <input
                                type="text"
                                value={url}
                                onChange={(e) => setUrl(e.target.value)}
                                placeholder="Enter LinkedIn URL or paste profile data..."
                                disabled={generating}
                                className="w-full bg-transparent text-sm font-mono text-foreground placeholder:text-secondary/40 input-glass rounded-lg px-4 py-3"
                            />
                        </div>

                        <motion.button
                            onClick={handleGenerate}
                            disabled={generating || !url}
                            whileHover={{ scale: 1.02 }}
                            whileTap={{ scale: 0.98 }}
                            className="w-full flex items-center justify-center gap-3 py-4 rounded-xl btn-glass text-primary font-mono text-sm uppercase tracking-[0.15em] disabled:opacity-40 disabled:cursor-not-allowed pulse-glow"
                        >
                            {generating ? (
                                <>
                                    <Loader2 className="h-5 w-5 animate-spin" />
                                    Generating Outreach...
                                </>
                            ) : (
                                <>
                                    Generate Outreach
                                    <ArrowRight className="h-5 w-5" />
                                </>
                            )}
                        </motion.button>
                    </div>
                </div>

                {/* RIGHT PANEL: Channel Outputs */}
                <div className="col-span-4 space-y-4">
                    <div className="glass rounded-xl p-4 space-y-4 h-full">
                        <div className="flex items-center gap-2 border-b border-primary/20 pb-2">
                            <MessageCircle className="h-4 w-4 text-primary text-glow" />
                            <span className="label-hud text-glow-strong">Channel Outputs</span>
                        </div>

                        {/* Channel Tabs */}
                        <div className="flex gap-1 overflow-x-auto pb-1">
                            {CHANNELS.map((channel) => {
                                const Icon = channel.icon
                                return (
                                    <button
                                        key={channel.id}
                                        onClick={() => setActiveChannel(channel.id)}
                                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono transition-all ${activeChannel === channel.id
                                                ? 'glass-card glow-cyan text-primary'
                                                : 'text-secondary hover:text-foreground'
                                            }`}
                                    >
                                        <Icon className="h-3 w-3" />
                                        {channel.label}
                                    </button>
                                )
                            })}
                        </div>

                        {/* Quality Metrics */}
                        <div className="space-y-2">
                            <span className="label-hud">Quality Metrics</span>
                            {QUALITY_METRICS.map((metric) => (
                                <div key={metric.label} className="space-y-1">
                                    <div className="flex justify-between text-xs">
                                        <span className="text-secondary">{metric.label}</span>
                                        <span className="font-mono text-foreground">{metric.value}%</span>
                                    </div>
                                    <div className="h-1.5 bg-muted/50 rounded-full overflow-hidden">
                                        <motion.div
                                            initial={{ width: 0 }}
                                            animate={{ width: generated ? `${metric.value}%` : '0%' }}
                                            transition={{ duration: 1, delay: 0.2 }}
                                            className="h-full bar-shimmer rounded-full"
                                        />
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Generated Message */}
                        <AnimatePresence>
                            {generated && (
                                <motion.div
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="flex-1 space-y-2"
                                >
                                    <div className="flex items-center justify-between">
                                        <span className="label-hud">Generated Message</span>
                                        <button
                                            onClick={handleCopy}
                                            className="p-1.5 rounded-md text-secondary hover:text-primary hover:glow-cyan transition-all"
                                        >
                                            {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                                        </button>
                                    </div>
                                    <div className="glass-card rounded-lg p-3 text-xs text-secondary leading-relaxed max-h-[200px] overflow-y-auto">
                                        Hi [Name],

                                        I came across your profile and was impressed by your work at [Company]. Your experience in [Field] caught my attention.

                                        I'd love to connect and share how we might collaborate on [Topic]. Would you be open to a brief chat this week?

                                        Best,
                                        [Your Name]
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>
                </div>
            </div>
        </div>
    )
}
