import React from 'react';
import { cn } from "@/lib/utils";

interface PlanetProps {
    className?: string;
    size?: string; // e.g., "500px"
    color?: string; // Main hue
}

export const Planet: React.FC<PlanetProps> = ({ className, size = "600px", color = "#3b82f6" }) => {
    return (
        <div
            className={cn("relative rounded-full", className)}
            style={{ width: size, height: size }}
        >
            {/* Main Body */}
            <div
                className="absolute inset-0 rounded-full"
                style={{
                    background: `linear-gradient(145deg, ${color} 0%, #000000 70%)`,
                    boxShadow: `
                        inset -20px -20px 100px rgba(0,0,0,0.9),
                        inset 10px 10px 40px rgba(255,255,255,0.1),
                        0 0 100px ${color}40
                    `
                }}
            />
            {/* Atmosphere/Ring Light */}
            <div
                className="absolute -inset-4 rounded-full blur-2xl opacity-40"
                style={{
                    background: `radial-gradient(circle at 30% 30%, ${color}, transparent 60%)`
                }}
            />
            {/* Texture Overlay (optional css pattern) */}
            <div
                className="absolute inset-0 rounded-full opacity-20 mix-blend-overlay"
                style={{
                    backgroundImage: 'url("data:image/svg+xml,%3Csvg viewBox=\'0 0 200 200\' xmlns=\'http://www.w3.org/2000/svg\'%3E%3Cfilter id=\'noiseFilter\'%3E%3CfeTurbulence type=\'fractalNoise\' baseFrequency=\'0.65\' numOctaves=\'3\' stitchTiles=\'stitch\'/%3E%3C/filter%3E%3Crect width=\'100%25\' height=\'100%25\' filter=\'url(%23noiseFilter)\'/%3E%3C/svg%3E")',
                    backgroundSize: '150px 150px'
                }}
            />
        </div>
    );
};
