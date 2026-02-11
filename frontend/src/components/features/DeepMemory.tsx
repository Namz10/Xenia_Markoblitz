import { OUTREACH_HISTORY } from "@/lib/dummy-data"
import { ArrowUpRight, CheckCircle2, XCircle, MinusCircle } from "lucide-react"
import { motion } from "framer-motion"

const statusConfig = {
    Success: { icon: CheckCircle2, dotColor: "bg-emerald-500/60", textColor: "text-emerald-500/50" },
    Fail: { icon: XCircle, dotColor: "bg-red-500/60", textColor: "text-red-500/50" },
    "No Reply": { icon: MinusCircle, dotColor: "bg-neutral-600", textColor: "text-neutral-700" },
}

export const DeepMemory = () => {
    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="overflow-hidden"
        >
            <div className="overflow-x-auto">
                <table className="w-full text-left">
                    <thead>
                        <tr className="border-b border-white/[0.04]">
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase">Target</th>
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase">Company</th>
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase">Date</th>
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase">Strategy</th>
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase">Outcome</th>
                            <th className="px-4 py-3 text-[9px] font-mono font-normal tracking-[0.2em] text-neutral-600 uppercase text-right"></th>
                        </tr>
                    </thead>
                    <tbody>
                        {OUTREACH_HISTORY.map((entry, index) => {
                            const config = statusConfig[entry.status as keyof typeof statusConfig]
                            const dotColor = config?.dotColor || "bg-neutral-600"
                            const textColor = config?.textColor || "text-neutral-700"

                            return (
                                <motion.tr
                                    key={entry.id}
                                    initial={{ opacity: 0 }}
                                    animate={{ opacity: 1 }}
                                    transition={{ delay: index * 0.04 }}
                                    className="border-b border-white/[0.02] hover:bg-white/[0.015] group cursor-pointer"
                                    style={{ transition: 'background 0s' }}
                                >
                                    <td className="px-4 py-3 font-mono text-[11px] text-white">{entry.name}</td>
                                    <td className="px-4 py-3 font-mono text-[11px] text-neutral-600">{entry.company}</td>
                                    <td className="px-4 py-3 font-mono text-[10px] text-neutral-700">{entry.date}</td>
                                    <td className="px-4 py-3">
                                        <span className="text-[10px] font-mono text-neutral-600 tracking-[0.1em] uppercase">
                                            {entry.strategy}
                                        </span>
                                    </td>
                                    <td className="px-4 py-3">
                                        <div className={`flex items-center gap-1.5 ${textColor}`}>
                                            <div className={`w-1 h-1 rounded-full ${dotColor}`} />
                                            <span className="text-[10px] font-mono uppercase tracking-[0.1em]">{entry.status}</span>
                                        </div>
                                    </td>
                                    <td className="px-4 py-3 text-right">
                                        <button
                                            className="p-1 text-neutral-800 hover:text-neutral-400 opacity-0 group-hover:opacity-100"
                                            style={{ transition: 'none' }}
                                        >
                                            <ArrowUpRight className="h-3 w-3" />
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
