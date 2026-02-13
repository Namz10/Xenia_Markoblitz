import { useEffect, useRef, useCallback } from 'react';

function hexToRgba(hex: string, alpha = 1) {
    if (!hex) return `rgba(0,0,0,${alpha})`;
    let h = hex.replace('#', '');
    if (h.length === 3) {
        h = h
            .split('')
            .map(c => c + c)
            .join('');
    }
    const int = parseInt(h, 16);
    const r = (int >> 16) & 255;
    const g = (int >> 8) & 255;
    const b = int & 255;
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

interface ElectricBorderProps {
    children: React.ReactNode;
    color?: string;
    speed?: number;
    chaos?: number;
    thickness?: number;
    borderRadius?: number;
    className?: string;
    style?: React.CSSProperties;
}

const ElectricBorder = ({
    children,
    color = '#3b82f6', // Warmer deep blue by default
    speed = 0.8, // Slower, more majestic
    chaos = 0.04, // Much lower chaos for "fluid" cosmic feel
    thickness = 1.5, // Thinner, sharper lines
    borderRadius = 24,
    className,
    style
}: ElectricBorderProps) => {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const containerRef = useRef<HTMLDivElement>(null);
    const animationRef = useRef<number>(0);
    const timeRef = useRef(0);
    const lastFrameTimeRef = useRef(0);

    const random = useCallback((x: number) => {
        return (Math.sin(x * 12.9898) * 43758.5453) % 1;
    }, []);

    const noise2D = useCallback(
        (x: number, y: number) => {
            const i = Math.floor(x);
            const j = Math.floor(y);
            const fx = x - i;
            const fy = y - j;

            const a = random(i + j * 57);
            const b = random(i + 1 + j * 57);
            const c = random(i + (j + 1) * 57);
            const d = random(i + 1 + (j + 1) * 57);

            const ux = fx * fx * (3.0 - 2.0 * fx);
            const uy = fy * fy * (3.0 - 2.0 * fy);

            return a * (1 - ux) * (1 - uy) + b * ux * (1 - uy) + c * (1 - ux) * uy + d * ux * uy;
        },
        [random]
    );

    const octavedNoise = useCallback(
        (x: number, octaves: number, lacunarity: number, gain: number, baseAmplitude: number, baseFrequency: number, time: number, seed: number, baseFlatness: number) => {
            let y = 0;
            let amplitude = baseAmplitude;
            let frequency = baseFrequency;

            for (let i = 0; i < octaves; i++) {
                let octaveAmplitude = amplitude;
                if (i === 0) {
                    octaveAmplitude *= baseFlatness;
                }
                y += octaveAmplitude * noise2D(frequency * x + seed * 100, time * frequency * 0.3);
                frequency *= lacunarity;
                amplitude *= gain;
            }

            return y;
        },
        [noise2D]
    );

    const getCornerPoint = useCallback((centerX: number, centerY: number, radius: number, startAngle: number, arcLength: number, progress: number) => {
        const angle = startAngle + progress * arcLength;
        return {
            x: centerX + radius * Math.cos(angle),
            y: centerY + radius * Math.sin(angle)
        };
    }, []);

    const getRoundedRectPoint = useCallback(
        (t: number, left: number, top: number, width: number, height: number, radius: number) => {
            const straightWidth = width - 2 * radius;
            const straightHeight = height - 2 * radius;
            const cornerArc = (Math.PI * radius) / 2;
            const totalPerimeter = 2 * straightWidth + 2 * straightHeight + 4 * cornerArc;
            const distance = t * totalPerimeter;

            let accumulated = 0;

            if (distance <= accumulated + straightWidth) {
                const progress = (distance - accumulated) / straightWidth;
                return { x: left + radius + progress * straightWidth, y: top };
            }
            accumulated += straightWidth;

            if (distance <= accumulated + cornerArc) {
                const progress = (distance - accumulated) / cornerArc;
                return getCornerPoint(left + width - radius, top + radius, radius, -Math.PI / 2, Math.PI / 2, progress);
            }
            accumulated += cornerArc;

            if (distance <= accumulated + straightHeight) {
                const progress = (distance - accumulated) / straightHeight;
                return { x: left + width, y: top + radius + progress * straightHeight };
            }
            accumulated += straightHeight;

            if (distance <= accumulated + cornerArc) {
                const progress = (distance - accumulated) / cornerArc;
                return getCornerPoint(left + width - radius, top + height - radius, radius, 0, Math.PI / 2, progress);
            }
            accumulated += cornerArc;

            if (distance <= accumulated + straightWidth) {
                const progress = (distance - accumulated) / straightWidth;
                return { x: left + width - radius - progress * straightWidth, y: top + height };
            }
            accumulated += straightWidth;

            if (distance <= accumulated + cornerArc) {
                const progress = (distance - accumulated) / cornerArc;
                return getCornerPoint(left + radius, top + height - radius, radius, Math.PI / 2, Math.PI / 2, progress);
            }
            accumulated += cornerArc;

            if (distance <= accumulated + straightHeight) {
                const progress = (distance - accumulated) / straightHeight;
                return { x: left, y: top + height - radius - progress * straightHeight };
            }
            accumulated += straightHeight;

            const progress = (distance - accumulated) / cornerArc;
            return getCornerPoint(left + radius, top + radius, radius, Math.PI, Math.PI / 2, progress);
        },
        [getCornerPoint]
    );

    useEffect(() => {
        const canvas = canvasRef.current;
        const container = containerRef.current;
        if (!canvas || !container) return;

        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const octaves = 6; // Reduced octaves for smoother waves
        const lacunarity = 1.8;
        const gain = 0.55;
        const amplitude = chaos;
        const frequency = 4; // Lower frequency for bigger, gentler waves
        const baseFlatness = 0.5;
        const displacement = 40;
        const borderOffset = 50;

        const updateSize = () => {
            const rect = container.getBoundingClientRect();
            const width = rect.width + borderOffset * 2;
            const height = rect.height + borderOffset * 2;

            const dpr = Math.min(window.devicePixelRatio || 1, 2);
            canvas.width = width * dpr;
            canvas.height = height * dpr;
            canvas.style.width = `${width}px`;
            canvas.style.height = `${height}px`;
            ctx.scale(dpr, dpr);

            return { width, height };
        };

        let { width, height } = updateSize();

        const drawElectricBorder = (currentTime: number) => {
            if (!canvas || !ctx) return;

            const deltaTime = (currentTime - lastFrameTimeRef.current) / 1000;
            timeRef.current += deltaTime * speed;
            lastFrameTimeRef.current = currentTime;

            const dpr = Math.min(window.devicePixelRatio || 1, 2);
            ctx.setTransform(1, 0, 0, 1, 0, 0);
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.scale(dpr, dpr);

            // Create gradient for spacy look
            const gradient = ctx.createLinearGradient(0, 0, width, height);
            gradient.addColorStop(0, color);
            gradient.addColorStop(0.5, '#ffffff'); // Center shine
            gradient.addColorStop(1, color);

            ctx.strokeStyle = gradient;
            ctx.lineWidth = thickness;
            ctx.lineCap = 'round';
            ctx.lineJoin = 'round';
            ctx.shadowColor = color;
            ctx.shadowBlur = 10; // Add bloom

            const scale = displacement;
            const left = borderOffset;
            const top = borderOffset;
            const borderWidth = width - 2 * borderOffset;
            const borderHeight = height - 2 * borderOffset;
            const maxRadius = Math.min(borderWidth, borderHeight) / 2;
            const effectiveRadius = Math.min(borderRadius, maxRadius);

            const approximatePerimeter = 2 * (borderWidth + borderHeight) + 2 * Math.PI * effectiveRadius;
            const sampleCount = Math.floor(approximatePerimeter / 2);

            ctx.beginPath();

            for (let i = 0; i <= sampleCount; i++) {
                const progress = i / sampleCount;

                const point = getRoundedRectPoint(progress, left, top, borderWidth, borderHeight, effectiveRadius);

                const xNoise = octavedNoise(
                    progress * 6, // Smoother transitions along path
                    octaves,
                    lacunarity,
                    gain,
                    amplitude,
                    frequency,
                    timeRef.current,
                    0,
                    baseFlatness
                );
                const yNoise = octavedNoise(
                    progress * 6,
                    octaves,
                    lacunarity,
                    gain,
                    amplitude,
                    frequency,
                    timeRef.current,
                    1,
                    baseFlatness
                );

                const displacedX = point.x + xNoise * scale;
                const displacedY = point.y + yNoise * scale;

                if (i === 0) {
                    ctx.moveTo(displacedX, displacedY);
                } else {
                    ctx.lineTo(displacedX, displacedY);
                }
            }

            ctx.closePath();
            ctx.stroke();

            animationRef.current = requestAnimationFrame(drawElectricBorder);
        };

        const resizeObserver = new ResizeObserver(() => {
            const newSize = updateSize();
            width = newSize.width;
            height = newSize.height;
        });
        resizeObserver.observe(container);

        animationRef.current = requestAnimationFrame(drawElectricBorder);

        return () => {
            if (animationRef.current) {
                cancelAnimationFrame(animationRef.current);
            }
            resizeObserver.disconnect();
        };
    }, [color, speed, chaos, borderRadius, thickness, octavedNoise, getRoundedRectPoint]);

    return (
        <div
            ref={containerRef}
            className={`relative overflow-visible isolate ${className ?? ''}`}
            style={{ borderRadius, ...style } as React.CSSProperties}
        >
            <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none z-[2]">
                <canvas ref={canvasRef} className="block" />
            </div>
            <div className="absolute inset-0 rounded-[inherit] pointer-events-none z-0">
                <div
                    className="absolute inset-0 rounded-[inherit] pointer-events-none"
                    style={{
                        border: `1px solid ${hexToRgba(color, 0.3)}`,
                        boxShadow: `0 0 15px ${hexToRgba(color, 0.1)}`
                    }}
                />
                {/* Subtle moving field */}
                <div
                    className="absolute inset-0 rounded-[inherit] pointer-events-none -z-[1] opacity-20"
                    style={{
                        background: `radial-gradient(circle at 50% 50%, ${color}, transparent 70%)`,
                        filter: 'blur(40px)',
                    }}
                />
            </div>
            <div className="relative rounded-[inherit] z-[1]">{children}</div>
        </div>
    );
};

export default ElectricBorder;
