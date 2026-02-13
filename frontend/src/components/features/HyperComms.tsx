import { useState } from "react";
import { Copy, RefreshCw, Check, Mail, MessageCircle, Phone, Send, Instagram } from "lucide-react";
import { GENERATED_MESSAGES } from "@/lib/dummy-data";
import { motion, AnimatePresence } from "framer-motion";

type Channel = "email" | "linkedin" | "whatsapp" | "instagram" | "sms";

const channels: { id: Channel; label: string; icon: React.ElementType }[] = [
    { id: "email", label: "EMAIL", icon: Mail },
    { id: "linkedin", label: "LINKEDIN", icon: MessageCircle },
    { id: "whatsapp", label: "WHATSAPP", icon: Phone },
    { id: "instagram", label: "INSTAGRAM", icon: Instagram },
    { id: "sms", label: "SMS", icon: Send },
];

export const HyperComms = ({ data }: { data?: any }) => {
    const [expanded, setExpanded] = useState<Channel | null>("email");
    const [copiedId, setCopiedId] = useState<string | null>(null);

    const messages = data?.messages || GENERATED_MESSAGES

    const handleCopy = (id: string, content: string) => {
        navigator.clipboard.writeText(content);
        setCopiedId(id);
        setTimeout(() => setCopiedId(null), 2000);
    };

    return (
        <div className="space-y-0">
            {channels.map((channel) => {
                const Icon = channel.icon;
                const isExpanded = expanded === channel.id;
                const content = messages[channel.id]?.body || messages[channel.id] || "No variant generated for this channel.";

                return (
                    <div key={channel.id}>
                        {/* Ticker row — pure text, no box */}
                        <button
                            onClick={() => setExpanded(isExpanded ? null : channel.id)}
                            className={`w-full flex items-center gap-3 py-2.5 text-left group`}
                            style={{ transition: 'none' }}
                        >
                            <span className="text-[9px] font-mono text-neutral-600">{isExpanded ? '▾' : '▸'}</span>
                            <Icon className={`h-[10px] w-[10px] ${isExpanded ? 'text-neutral-400' : 'text-neutral-700'}`} />
                            <span className={`text-[11px] font-mono tracking-[0.15em] ${isExpanded ? 'text-white' : 'text-neutral-500 group-hover:text-neutral-300'}`}>
                                {channel.label}
                            </span>
                            <div className="flex-1 h-px bg-white/[0.03]" />
                            <span className="text-[9px] font-mono text-neutral-600">
                                {content.length} CHARS
                            </span>
                        </button>

                        {/* Expanded content */}
                        <AnimatePresence>
                            {isExpanded && (
                                <motion.div
                                    initial={{ height: 0, opacity: 0 }}
                                    animate={{ height: "auto", opacity: 1 }}
                                    exit={{ height: 0, opacity: 0 }}
                                    transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
                                    className="overflow-hidden"
                                >
                                    <div className="pl-6 pb-4 pt-1">
                                        <div className="flex items-center justify-end gap-1 mb-2">
                                            <button
                                                className="p-1 text-neutral-800 hover:text-neutral-400"
                                                style={{ transition: 'none' }}
                                            >
                                                <RefreshCw className="h-2.5 w-2.5" />
                                            </button>
                                            <button
                                                onClick={(e) => {
                                                    e.stopPropagation();
                                                    handleCopy(channel.id, content);
                                                }}
                                                className="p-1 text-neutral-800 hover:text-neutral-400"
                                                style={{ transition: 'none' }}
                                            >
                                                {copiedId === channel.id
                                                    ? <Check className="h-2.5 w-2.5 text-emerald-500/60" />
                                                    : <Copy className="h-2.5 w-2.5" />
                                                }
                                            </button>
                                        </div>
                                        <textarea
                                            defaultValue={content}
                                            className="w-full min-h-[140px] bg-transparent text-neutral-400 text-[12px] font-mono leading-relaxed resize-none focus:outline-none"
                                        />
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>
                );
            })}
        </div>
    );
};
