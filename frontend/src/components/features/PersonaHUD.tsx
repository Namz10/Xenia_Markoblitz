import { Radar, RadarChart, PolarGrid, PolarAngleAxis, ResponsiveContainer } from 'recharts';
import { PERSONA_DATA } from "@/lib/dummy-data"
import { MapPin, Briefcase, Building } from "lucide-react"
import { motion } from "framer-motion"

const InferenceChip = ({ label, value, delay }: { label: string; value: string; delay: number }) => (
    <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay }}
        className="flex items-center justify-between py-1.5"
    >
        <span className="text-[10px] font-mono tracking-[0.15em] text-neutral-500 uppercase">{label}</span>
        <span className="text-[11px] font-mono tracking-[0.1em] text-neutral-300 bg-white/[0.04] px-2 py-0.5 rounded">{value}</span>
    </motion.div>
)

export const PersonaHUD = () => {
    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="grid grid-cols-1 md:grid-cols-4 gap-8 w-full"
        >
            {/* Identity — no box, content on void */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                className="space-y-4"
            >
                <span className="text-[10px] font-mono tracking-[0.2em] text-blue-400/60">IDENTITY</span>
                <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />

                <div className="flex items-center gap-4 pt-1">
                    <div className="h-12 w-12 rounded-sm overflow-hidden border border-white/[0.06]">
                        <img
                            src={PERSONA_DATA.identity.image}
                            alt="Profile"
                            className="h-full w-full object-cover grayscale hover:grayscale-0"
                            style={{ transition: 'filter 0.5s' }}
                        />
                    </div>
                    <div>
                        <h3 className="text-sm font-medium text-white">{PERSONA_DATA.identity.name}</h3>
                        <p className="text-[11px] font-mono text-neutral-500">{PERSONA_DATA.identity.role}</p>
                    </div>
                </div>

                <div className="space-y-2 text-[12px] font-mono">
                    <div className="flex items-center gap-2 text-neutral-600">
                        <Building className="h-[10px] w-[10px] text-neutral-700" />
                        <span>{PERSONA_DATA.identity.company}</span>
                    </div>
                    <div className="flex items-center gap-2 text-neutral-600">
                        <MapPin className="h-[10px] w-[10px] text-neutral-700" />
                        <span>{PERSONA_DATA.identity.location}</span>
                    </div>
                    <div className="flex items-center gap-2 text-neutral-400">
                        <Briefcase className="h-[10px] w-[10px] text-neutral-600" />
                        <span>{PERSONA_DATA.identity.intent}</span>
                    </div>
                </div>
            </motion.div>

            {/* Inferred Attributes */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.15 }}
                className="space-y-4"
            >
                <span className="text-[10px] font-mono tracking-[0.2em] text-violet-400/60">INFERRED PROFILE</span>
                <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />

                <div className="space-y-0.5 pt-1">
                    <InferenceChip label="Seniority" value={PERSONA_DATA.inferred.seniority} delay={0.2} />
                    <InferenceChip label="Industry" value={PERSONA_DATA.inferred.industry} delay={0.25} />
                    <InferenceChip label="Language" value={PERSONA_DATA.inferred.language} delay={0.3} />
                    <InferenceChip label="Tone" value={PERSONA_DATA.inferred.toneStyle} delay={0.35} />
                    <div className="pt-2 border-t border-white/[0.04] mt-2">
                        <div className="flex items-center gap-4">
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">Emoji</span>
                                <span className="text-[10px] font-mono text-neutral-500">{PERSONA_DATA.inferred.emojiUsage}</span>
                            </div>
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">Slang</span>
                                <span className="text-[10px] font-mono text-neutral-500">{PERSONA_DATA.inferred.slangLevel}</span>
                            </div>
                            <div className="flex flex-col">
                                <span className="text-[8px] font-mono tracking-[0.15em] text-neutral-700 uppercase">Abbr.</span>
                                <span className="text-[10px] font-mono text-neutral-500">{PERSONA_DATA.inferred.abbreviations}</span>
                            </div>
                        </div>
                    </div>
                </div>
            </motion.div>

            {/* Communication Style — minimal radar */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="space-y-4"
            >
                <span className="text-[10px] font-mono tracking-[0.2em] text-amber-400/60">COMMUNICATION STYLE</span>
                <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />

                <div className="h-[180px]">
                    <ResponsiveContainer width="100%" height="100%">
                        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={PERSONA_DATA.tone}>
                            <PolarGrid stroke="rgba(255,255,255,0.03)" />
                            <PolarAngleAxis
                                dataKey="subject"
                                tick={{ fill: 'rgba(255,255,255,0.25)', fontSize: 9, fontFamily: 'JetBrains Mono, monospace' }}
                            />
                            <Radar
                                name="Persona"
                                dataKey="A"
                                stroke="rgba(255,255,255,0.4)"
                                strokeWidth={0.5}
                                fill="rgba(255,255,255,0.02)"
                                fillOpacity={1}
                            />
                        </RadarChart>
                    </ResponsiveContainer>
                </div>
            </motion.div>

            {/* Detected Signals — floating list */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="space-y-4"
            >
                <span className="text-[10px] font-mono tracking-[0.2em] text-emerald-400/60">DETECTED SIGNALS</span>
                <div className="w-6 h-px bg-gradient-to-r from-white/10 to-transparent" />

                <ul className="space-y-2.5 pt-1">
                    {PERSONA_DATA.insights.map((insight, i) => (
                        <li key={i} className="flex gap-2 text-[11px] font-mono">
                            <span className="text-neutral-500 text-[10px]">▸</span>
                            <span className="text-neutral-500 leading-relaxed">{insight}</span>
                        </li>
                    ))}
                </ul>
            </motion.div>
        </motion.div>
    )
}
