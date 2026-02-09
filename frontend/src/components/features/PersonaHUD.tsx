import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card"
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, ResponsiveContainer } from 'recharts';
import { PERSONA_DATA } from "@/lib/dummy-data"
import { MapPin, Briefcase, Building, Sparkles } from "lucide-react"
import { motion } from "framer-motion"

export const PersonaHUD = () => {
    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="grid grid-cols-1 md:grid-cols-3 gap-4 w-full"
        >
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
            >
                <Card className="h-full">
                    <CardHeader className="pb-3">
                        <CardTitle className="flex justify-between items-center label-hud">
                            Identity
                            <span className="text-[10px] text-primary flex items-center gap-1 text-glow">
                                <Sparkles className="h-3 w-3" />
                                Verified
                            </span>
                        </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <div className="flex items-center gap-4">
                            <div className="h-14 w-14 rounded-full overflow-hidden border border-primary/30 relative glow-cyan">
                                <img src={PERSONA_DATA.identity.image} alt="Profile" className="h-full w-full object-cover" />
                                <div className="absolute inset-0 bg-gradient-to-t from-black/50 to-transparent" />
                            </div>
                            <div>
                                <h3 className="text-lg font-medium text-foreground text-glow">{PERSONA_DATA.identity.name}</h3>
                                <p className="text-secondary text-sm">{PERSONA_DATA.identity.role}</p>
                            </div>
                        </div>

                        <div className="space-y-2 text-sm">
                            <div className="flex items-center gap-2 text-secondary">
                                <Building className="h-3.5 w-3.5 text-primary/60" />
                                <span>{PERSONA_DATA.identity.company}</span>
                            </div>
                            <div className="flex items-center gap-2 text-secondary">
                                <MapPin className="h-3.5 w-3.5 text-primary/60" />
                                <span>{PERSONA_DATA.identity.location}</span>
                            </div>
                            <div className="flex items-center gap-2 text-primary">
                                <Briefcase className="h-3.5 w-3.5" />
                                <span className="font-medium text-glow">{PERSONA_DATA.identity.intent}</span>
                            </div>
                        </div>
                    </CardContent>
                </Card>
            </motion.div>

            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
            >
                <Card className="h-full">
                    <CardHeader className="pb-3">
                        <CardTitle className="label-hud">Communication Style</CardTitle>
                    </CardHeader>
                    <CardContent className="h-[180px]">
                        <ResponsiveContainer width="100%" height="100%">
                            <RadarChart cx="50%" cy="50%" outerRadius="70%" data={PERSONA_DATA.tone}>
                                <PolarGrid stroke="rgba(100,200,255,0.1)" />
                                <PolarAngleAxis
                                    dataKey="subject"
                                    tick={{ fill: 'rgba(176,212,232,0.5)', fontSize: 10, fontFamily: 'monospace' }}
                                />
                                <Radar
                                    name="Persona"
                                    dataKey="A"
                                    stroke="#64c8ff"
                                    strokeWidth={1.5}
                                    fill="#64c8ff"
                                    fillOpacity={0.15}
                                />
                            </RadarChart>
                        </ResponsiveContainer>
                    </CardContent>
                </Card>
            </motion.div>

            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
            >
                <Card className="h-full">
                    <CardHeader className="pb-3">
                        <CardTitle className="label-hud">Detected Signals</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <ul className="space-y-2.5">
                            {PERSONA_DATA.insights.map((insight, i) => (
                                <li key={i} className="flex gap-2 text-sm">
                                    <span className="text-primary/60 mt-0.5">•</span>
                                    <span className="text-secondary">{insight}</span>
                                </li>
                            ))}
                        </ul>
                    </CardContent>
                </Card>
            </motion.div>
        </motion.div>
    )
}
