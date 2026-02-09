export const PERSONA_DATA = {
    identity: {
        name: "Alex V.",
        role: "VP of Engineering",
        company: "TechNexus Corp",
        location: "San Francisco, CA",
        intent: "High - Hiring aggressive",
        image: "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=400&h=400&fit=crop"
    },
    tone: [
        { subject: 'Formal', A: 120, fullMark: 150 },
        { subject: 'Casual', A: 98, fullMark: 150 },
        { subject: 'Brief', A: 86, fullMark: 150 },
        { subject: 'Verbose', A: 99, fullMark: 150 },
        { subject: 'Technical', A: 130, fullMark: 150 },
        { subject: 'Emotional', A: 65, fullMark: 150 },
    ],
    insights: [
        "Prioritizes low-latency systems.",
        "Mentioned 'Rust' migration 3x in recent posts.",
        "Skeptical of AI hype, values practical utility.",
        "Active in YC discussion forums.",
        "Hiring for 2 Senior Backend roles."
    ]
}

export const GENERATED_MESSAGES = {
    email: `Subject: Solving TechNexus latency scaling\n\nHi Alex,\n\nNoticed your recent push towards Rust for the core engine. Impressive shift.\n\nAt VoidReach, we built a low-latency ingestion layer that cut processing time by 40% for similar high-throughput architectures. No fluff, just optimized binaries.\n\nWorth a 10-min technical deep dive next Tuesday?\n\nBest,\n[Your Name]`,
    linkedin: `Hey Alex, saw the move to Rust. Bold choice. We're building tooling specifically for high-performance backend teams migrating from Go. Might save your team some headaches on the memory safety front. Open to a quick chat?`,
    whatsapp: `Hey Alex, simple question: how's the Rust migration handling the concurrent connections? We have a new tiered compilation module that might help. Let me know.`,
    sms: `Alex, saw the job post. Does TechNexus need help with the Rust transition? successfully migrated 3 enterprise codebases last year. - [Name]`
}

export const OUTREACH_HISTORY = [
    { id: 1, name: "Sarah J.", company: "OpenAI", date: "2024-02-09", status: "Success", strategy: "Technical Deep Dive" },
    { id: 2, name: "Mike T.", company: "Stripe", date: "2024-02-08", status: "No Reply", strategy: "Casual Intro" },
    { id: 3, name: "Jessica L.", company: "Vercel", date: "2024-02-07", status: "Success", strategy: "Product Feedback" },
    { id: 4, name: "David K.", company: "Linear", date: "2024-02-05", status: "Fail", strategy: "Generic Sales" },
]
