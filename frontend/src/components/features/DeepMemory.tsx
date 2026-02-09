import { OUTREACH_HISTORY } from "@/lib/dummy-data"
import { ArrowUpRight, Clock, CheckCircle2, XCircle, MinusCircle } from "lucide-react"
import { motion } from "framer-motion"

const statusConfig = {
    Success: { icon: CheckCircle2, color: "text-emerald-400", glow: "0 0 10px rgba(52, 211, 153, 0.5)" },
    Fail: { icon: XCircle, color: "text-red-400", glow: "0 0 10px rgba(248, 113, 113, 0.5)" },
    "No Reply": { icon: MinusCircle, color: "text-secondary", glow: "none" },
}

export const DeepMemory = () => {
    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass rounded-xl overflow-hidden"
        >
            <div className="flex items-center justify-between px-5 py-4 border-b border-primary/15">
                <div className="flex items-center gap-3">
                    <Clock className="h-4 w-4 text-primary text-glow" />
                    <h3 className="text-sm font-medium text-foreground text-glow">Outreach History</h3>
                </div>
                <span className="text-[10px] font-mono text-secondary/50">
                    {OUTREACH_HISTORY.length} records
                </span>
            </div>

            <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                    <thead className="bg-primary/5 text-secondary/60 text-xs uppercase tracking-wider border-b border-primary/10">
                        <tr>
                            <th className="px-5 py-3 font-medium">Target</th>
                            <th className="px-5 py-3 font-medium">Company</th>
                            <th className="px-5 py-3 font-medium">Date</th>
                            <th className="px-5 py-3 font-medium">Strategy</th>
                            <th className="px-5 py-3 font-medium">Outcome</th>
                            <th className="px-5 py-3 font-medium text-right">Action</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-primary/5">
                        {OUTREACH_HISTORY.map((entry, index) => {
                            const StatusIcon = statusConfig[entry.status as keyof typeof statusConfig]?.icon || MinusCircle
                            const statusColor = statusConfig[entry.status as keyof typeof statusConfig]?.color || "text-secondary"
                            const statusGlow = statusConfig[entry.status as keyof typeof statusConfig]?.glow || "none"

                            return (
                                <motion.tr
                                    key={entry.id}
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    transition={{ delay: index * 0.05 }}
                                    className="hover:bg-primary/5 transition-colors group cursor-pointer"
                                >
                                    <td className="px-5 py-4 font-medium text-foreground">{entry.name}</td>
                                    <td className="px-5 py-4 text-secondary">{entry.company}</td>
                                    <td className="px-5 py-4 text-secondary/60 font-mono text-xs">{entry.date}</td>
                                    <td className="px-5 py-4">
                                        <span className="text-xs px-2 py-1 rounded-md glass-card text-secondary">
                                            {entry.strategy}
                                        </span>
                                    </td>
                                    <td className="px-5 py-4">
                                        <div className={`flex items-center gap-1.5 ${statusColor}`} style={{ textShadow: statusGlow }}>
                                            <StatusIcon className="h-3.5 w-3.5" />
                                            <span className="text-xs">{entry.status}</span>
                                        </div>
                                    </td>
                                    <td className="px-5 py-4 text-right">
                                        <button className="p-1.5 rounded-md text-secondary hover:text-foreground hover:bg-primary/10 transition-all opacity-0 group-hover:opacity-100">
                                            <ArrowUpRight className="h-4 w-4" />
                                        </button>
                                    </td>
                                </motion.tr>
                            )
                        })}
                    </tbody>
                </table>
            </div>
        </motion.div>
    )
}
