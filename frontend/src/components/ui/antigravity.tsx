import React, { useRef, useEffect } from 'react';

interface AntigravityProps {
    count?: number;
    magnetRadius?: number;
    ringRadius?: number;
    waveSpeed?: number;
    waveAmplitude?: number;
    particleSize?: number;
    lerpSpeed?: number;
    color?: string;
    autoAnimate?: boolean;
    particleVariance?: number;
    rotationSpeed?: number;
    depthFactor?: number;
    pulseSpeed?: number;
    particleShape?: 'circle' | 'capsule';
    fieldStrength?: number;
    className?: string;
}

export const Antigravity: React.FC<AntigravityProps> = ({
    count = 300,
    magnetRadius = 10,
    ringRadius = 10,
    waveSpeed = 0.4,
    waveAmplitude = 1,
    particleSize = 2,
    lerpSpeed = 0.1,
    color = '#FF9FFC',
    autoAnimate = false,
    particleVariance = 1,
    rotationSpeed = 0,
    depthFactor = 1,
    pulseSpeed = 3,
    particleShape = 'capsule',
    fieldStrength = 10,
    className,
}) => {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const animationRef = useRef<number>(0);
    const particles = useRef<any[]>([]);
    const mouse = useRef({ x: 0, y: 0, isActive: false });

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let width = canvas.width;
        let height = canvas.height;

        const resize = () => {
            if (canvas.parentElement) {
                width = canvas.parentElement.clientWidth;
                height = canvas.parentElement.clientHeight;
                canvas.width = width;
                canvas.height = height;
            }
        };

        window.addEventListener('resize', resize);
        resize();

        // Initialize particles
        particles.current = [];
        for (let i = 0; i < count; i++) {
            const x = Math.random() * width;
            const y = Math.random() * height;
            particles.current.push({
                x,
                y,
                baseX: x,
                baseY: y,
                vx: (Math.random() - 0.5) * 0.5,
                vy: (Math.random() - 0.5) * 0.5,
                size: Math.random() * particleVariance + particleSize,
                angle: Math.random() * Math.PI * 2,
            });
        }

        const animate = () => {
            ctx.clearRect(0, 0, width, height);

            // Update physics
            particles.current.forEach((p) => {
                // Mouse interaction
                if (mouse.current.isActive) {
                    const dx = mouse.current.x - p.x;
                    const dy = mouse.current.y - p.y;
                    const distance = Math.sqrt(dx * dx + dy * dy);
                    const maxDistance = 200; // Interaction radius

                    if (distance < maxDistance) {
                        const force = (maxDistance - distance) / maxDistance;
                        const angle = Math.atan2(dy, dx);
                        const pushX = Math.cos(angle) * force * fieldStrength;
                        const pushY = Math.sin(angle) * force * fieldStrength;

                        p.vx -= pushX * 0.05;
                        p.vy -= pushY * 0.05;
                    }
                }

                // Auto movement
                p.x += p.vx;
                p.y += p.vy;

                // Friction
                p.vx *= 0.95;
                p.vy *= 0.95;

                // Return to base (Gravity/Antigravity feel)
                if (!mouse.current.isActive) {
                    // Slight drift when idle
                    p.x += Math.sin(Date.now() * 0.001 * waveSpeed + p.y * 0.01) * 0.2;
                    p.y += Math.cos(Date.now() * 0.001 * waveSpeed + p.x * 0.01) * 0.2;
                }

                // Boundaries
                if (p.x < 0) p.x = width;
                if (p.x > width) p.x = 0;
                if (p.y < 0) p.y = height;
                if (p.y > height) p.y = 0;

                // Draw
                ctx.beginPath();
                ctx.fillStyle = color;
                ctx.globalAlpha = 0.6;

                if (particleShape === 'capsule') {
                    ctx.ellipse(p.x, p.y, p.size, p.size * 0.6, p.angle, 0, Math.PI * 2);
                } else {
                    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                }
                ctx.fill();
            });

            animationRef.current = requestAnimationFrame(animate);
        };

        const handleMouseMove = (e: MouseEvent) => {
            const rect = canvas.getBoundingClientRect();
            mouse.current.x = e.clientX - rect.left;
            mouse.current.y = e.clientY - rect.top;
            mouse.current.isActive = true;
        };

        const handleMouseLeave = () => {
            mouse.current.isActive = false;
        };

        canvas.addEventListener('mousemove', handleMouseMove);
        canvas.addEventListener('mouseleave', handleMouseLeave);
        animate();

        return () => {
            window.removeEventListener('resize', resize);
            canvas.removeEventListener('mousemove', handleMouseMove);
            canvas.removeEventListener('mouseleave', handleMouseLeave);
            cancelAnimationFrame(animationRef.current);
        };
    }, [count, color, particleShape, fieldStrength, particleSize, waveSpeed]);

    return <canvas ref={canvasRef} className={className} />;
};

export default Antigravity;
