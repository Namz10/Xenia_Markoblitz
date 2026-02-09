import { useState } from "react";
import { Copy, RefreshCw, Check, Mail, MessageCircle, Phone, Send } from "lucide-react";
import { cn } from "@/lib/utils";
import { GENERATED_MESSAGES } from "@/lib/dummy-data";
import { motion } from "framer-motion";

type Channel = "email" | "linkedin" | "whatsapp" | "sms";

const channels: { id: Channel; label: string; icon: React.ElementType }[] = [
    { id: "email", label: "Email", icon: Mail },
    { id: "linkedin", label: "LinkedIn", icon: MessageCircle },
    { id: "whatsapp", label: "WhatsApp", icon: Phone },
    { id: "sms", label: "SMS", icon: Send },
];

const MessageCard = ({
    channel,
    content,
}: {
    channel: typeof channels[number];
    content: string;
}) => {
    const [copied, setCopied] = useState(false);
    const [isRegenerating, setIsRegenerating] = useState(false);
    const [localContent, setLocalContent] = useState(content);

    const handleCopy = () => {
        navigator.clipboard.writeText(localContent);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    const handleRegenerate = () => {
        setIsRegenerating(true);
        setTimeout(() => {
            setLocalContent(content + "\n\n[Regenerated]");
            setIsRegenerating(false);
        }, 800);
    };

    const Icon = channel.icon;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass rounded-xl overflow-hidden flex flex-col h-full"
        >
            <div className="flex items-center justify-between px-4 py-3 border-b border-primary/15">
                <div className="flex items-center gap-2">
                    <Icon className="h-4 w-4 text-primary text-glow" />
                    <span className="text-sm font-medium text-foreground">{channel.label}</span>
                </div>
                <div className="flex items-center gap-1">
                    <button
                        onClick={handleRegenerate}
                        disabled={isRegenerating}
                        className="p-1.5 rounded-md text-secondary hover:text-foreground hover:bg-primary/10 transition-all disabled:opacity-50"
                    >
                        <RefreshCw className={cn("h-3.5 w-3.5", isRegenerating && "animate-spin")} />
                    </button>
                    <button
                        onClick={handleCopy}
                        className="p-1.5 rounded-md text-secondary hover:text-foreground hover:bg-primary/10 transition-all"
                    >
                        {copied ? <Check className="h-3.5 w-3.5 text-primary" /> : <Copy className="h-3.5 w-3.5" />}
                    </button>
                </div>
            </div>

            <div className="flex-1 p-4">
                <textarea
                    value={localContent}
                    onChange={(e) => setLocalContent(e.target.value)}
                    className="w-full h-full min-h-[200px] bg-transparent text-secondary text-sm leading-relaxed resize-none focus:outline-none placeholder:text-secondary/30"
                    placeholder="Generated message will appear here..."
                />
            </div>
        </motion.div>
    );
};

export const HyperComms = () => {
    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <h2 className="label-hud text-glow">Generated Outreach Variants</h2>
                <span className="text-[10px] font-mono text-secondary/50">
                    Click to edit • Auto-save enabled
                </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                {channels.map((channel) => (
                    <MessageCard
                        key={channel.id}
                        channel={channel}
                        content={GENERATED_MESSAGES[channel.id]}
                    />
                ))}
            </div>
        </div>
    );
};
