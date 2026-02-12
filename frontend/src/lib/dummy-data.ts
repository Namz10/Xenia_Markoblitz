export const PERSONA_DATA = {
    identity: {
        name: "Alex V.",
        role: "VP of Engineering",
        company: "TechNexus Corp",
        location: "San Francisco, CA",
        intent: "High - Hiring aggressive",
        image: "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=400&h=400&fit=crop"
    },
    inferred: {
        seniority: "SENIOR LEADER",
        industry: "AI / INFRASTRUCTURE",
        language: "ENGLISH",
        toneStyle: "PROFESSIONAL",
        emojiUsage: "RARE",
        slangLevel: "NONE",
        abbreviations: "MODERATE",
        dataSourcesUsed: 3,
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

export const SCRAPED_DATA = {
    source: "linkedin",
    fetchedAt: "2024-02-10T14:32:00Z",
    profile: {
        name: "Alex Volkov",
        headline: "VP of Engineering @ TechNexus Corp | Building the future of distributed systems",
        location: "San Francisco Bay Area",
        connections: 500,
        about: "Engineering leader with 12+ years of experience building scalable infrastructure. Currently leading TechNexus's migration to Rust-based microservices. Previously at Google Cloud and Stripe. Passionate about developer tooling, low-latency systems, and mentoring the next generation of engineers. Open to connecting with folks building innovative dev tools.",
        experience: [
            { title: "VP of Engineering", company: "TechNexus Corp", duration: "2022 - Present", description: "Leading a team of 40+ engineers across infrastructure, platform, and ML teams." },
            { title: "Senior Staff Engineer", company: "Google Cloud", duration: "2018 - 2022", description: "Built distributed tracing infrastructure serving 10B+ spans/day." },
            { title: "Staff Engineer", company: "Stripe", duration: "2015 - 2018", description: "Core payments infrastructure, real-time fraud detection systems." }
        ],
        education: [
            { school: "Stanford University", degree: "M.S. Computer Science", year: "2013" },
            { school: "UC Berkeley", degree: "B.S. EECS", year: "2011" }
        ],
        skills: ["Distributed Systems", "Rust", "Go", "Kubernetes", "Machine Learning", "System Design", "Team Leadership"],
        recentPosts: [
            { text: "Just shipped our Rust migration for the core engine. 40% latency reduction. The team crushed it.", likes: 234, date: "2024-02-08" },
            { text: "Hot take: Most AI startups are solving problems that don't exist. Build something people actually need.", likes: 891, date: "2024-02-05" },
            { text: "We're hiring 2 Senior Backend Engineers. Rust/Go experience preferred. DM me if interested.", likes: 156, date: "2024-02-01" }
        ]
    },
    additionalSources: {
        twitter: {
            handle: "@alexv_eng",
            bio: "VP Eng @TechNexus | Rust evangelist | ex-Google, ex-Stripe",
            followers: 12400,
            recentTweets: [
                "The best code is the code you don't write. Spent the week deleting 30k lines.",
                "Rust's borrow checker is the best code reviewer I've ever had."
            ]
        },
        github: {
            username: "alexvolkov",
            publicRepos: 23,
            stars: 1240,
            topLanguages: ["Rust", "Go", "Python"]
        }
    }
}

export const GENERATED_MESSAGES = {
    email: `Subject: Solving TechNexus latency scaling\n\nHi Alex,\n\nNoticed your recent push towards Rust for the core engine. Impressive shift.\n\nAt VoidReach, we built a low-latency ingestion layer that cut processing time by 40% for similar high-throughput architectures. No fluff, just optimized binaries.\n\nWorth a 10-min technical deep dive next Tuesday?\n\nBest,\n[Your Name]`,
    linkedin: `Hey Alex, saw the move to Rust. Bold choice. We're building tooling specifically for high-performance backend teams migrating from Go. Might save your team some headaches on the memory safety front. Open to a quick chat?`,
    whatsapp: `Hey Alex, simple question: how's the Rust migration handling the concurrent connections? We have a new tiered compilation module that might help. Let me know.`,
    instagram: `Hey Alex 👋 Saw your posts about the Rust migration — super impressive results. We're working on dev tooling that's right up your alley. Would love to connect if you're curious!`,
    sms: `Alex, saw the job post. Does TechNexus need help with the Rust transition? Successfully migrated 3 enterprise codebases last year. - [Name]`
}

export const SUBJECT_VARIANTS: Record<string, string[]> = {
    email: [
        "Quick thought on your ML infrastructure work",
        "Re: TechNexus Rust migration — we can help",
    ],
    linkedin: [
        "Fellow systems engineer — quick question",
        "Saw your Rust migration post",
    ],
    whatsapp: [
        "Quick intro",
        "Rust migration question",
    ],
    instagram: [
        "DM intro",
        "Love your engineering content",
    ],
    sms: [
        "Text outreach",
        "Re: your hiring post",
    ],
}

export const CHANNEL_REPLY_SCORES: Record<string, number> = {
    email: 68,
    linkedin: 74,
    whatsapp: 52,
    instagram: 41,
    sms: 35,
}

export const OUTREACH_HISTORY = [
    { id: 1, name: "Sarah J.", company: "OpenAI", industry: "AI", date: "2024-02-09", status: "Success", strategy: "Technical Deep Dive", channel: "email" },
    { id: 2, name: "Mike T.", company: "Stripe", industry: "Fintech", date: "2024-02-08", status: "No Reply", strategy: "Casual Intro", channel: "linkedin" },
    { id: 3, name: "Jessica L.", company: "Vercel", industry: "DevTools", date: "2024-02-07", status: "Success", strategy: "Product Feedback", channel: "email" },
    { id: 4, name: "David K.", company: "Linear", industry: "Productivity", date: "2024-02-05", status: "Fail", strategy: "Generic Sales", channel: "whatsapp" },
    { id: 5, name: "Priya S.", company: "Razorpay", industry: "Fintech", date: "2024-02-04", status: "Success", strategy: "Technical Deep Dive", channel: "email" },
    { id: 6, name: "Tom H.", company: "Figma", industry: "Design", date: "2024-02-03", status: "No Reply", strategy: "Casual Intro", channel: "instagram" },
    { id: 7, name: "Ananya R.", company: "Cred", industry: "Fintech", date: "2024-02-01", status: "Success", strategy: "Referral Mention", channel: "linkedin" },
    { id: 8, name: "James W.", company: "Cloudflare", industry: "Infrastructure", date: "2024-01-30", status: "Fail", strategy: "Generic Sales", channel: "sms" },
]

export const CHANNEL_ANALYTICS = [
    { channel: "Email", sent: 42, replied: 18, rate: 43 },
    { channel: "LinkedIn", sent: 35, replied: 12, rate: 34 },
    { channel: "WhatsApp", sent: 20, replied: 8, rate: 40 },
    { channel: "Instagram", sent: 15, replied: 4, rate: 27 },
    { channel: "SMS", sent: 10, replied: 2, rate: 20 },
]
