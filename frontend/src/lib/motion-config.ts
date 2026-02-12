export const MOTION = {
  duration: {
    micro: 0.15,
    ui: 0.35,
    macro: 0.8
  },
  ease: {
    smooth: [0.25, 0.1, 0.25, 1.0],
    premium: [0.4, 0, 0.2, 1]
  },
  spring: {
    nav: { type: "spring", stiffness: 250, damping: 25 },
    default: { type: "spring", stiffness: 300, damping: 30 }
  }
} as const;
