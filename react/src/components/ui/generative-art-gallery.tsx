"use client";

import React from 'react';
import { motion, useMotionValue, useTransform, useSpring } from 'motion/react';
import { ArrowUpRight } from 'lucide-react';
import { cn } from '@/lib/utils';

// Generative Art Canvas Component
const GenerativeArtCanvas = ({ isHovered }: { isHovered: boolean }) => {
    const canvasRef = React.useRef<HTMLCanvasElement>(null);

    React.useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let animationFrameId: number;
        let lines: Line[] = [];
        const numLines = 30;

        class Line {
            x: number;
            y: number;
            speed: number;
            angle: number;
            length: number;
            canvasWidth: number;
            canvasHeight: number;

            constructor(width: number, height: number) {
                this.canvasWidth = width;
                this.canvasHeight = height;
                this.x = Math.random() * width;
                this.y = Math.random() * height;
                this.speed = Math.random() * 0.5 + 0.1;
                this.angle = Math.random() * Math.PI * 2;
                this.length = Math.random() * 20 + 5;
            }
            update() {
                this.x += Math.cos(this.angle) * this.speed;
                this.y += Math.sin(this.angle) * this.speed;
                if (this.x < 0 || this.x > this.canvasWidth || this.y < 0 || this.y > this.canvasHeight) {
                    this.x = Math.random() * this.canvasWidth;
                    this.y = Math.random() * this.canvasHeight;
                }
            }
            draw(context: CanvasRenderingContext2D) {
                context.beginPath();
                context.moveTo(this.x, this.y);
                context.lineTo(this.x - Math.cos(this.angle) * this.length, this.y - Math.sin(this.angle) * this.length);
                context.strokeStyle = `rgba(168, 85, 247, ${Math.random() * 0.3 + 0.1})`;
                context.lineWidth = 1;
                context.stroke();
            }
        }

        if (!canvas || !ctx) return;

        const init = () => {
            lines = [];
            for (let i = 0; i < numLines; i++) {
                lines.push(new Line(canvas.width, canvas.height));
            }
        };

        const animate = () => {
            if (isHovered && canvas && ctx) {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
                lines.forEach(line => {
                    line.update();
                    line.draw(ctx);
                });
            } else if (canvas && ctx) {
                ctx.clearRect(0, 0, canvas.width, canvas.height);
            }
            animationFrameId = requestAnimationFrame(animate);
        };

        canvas.width = 400;
        canvas.height = 400;
        init();
        animate();

        return () => cancelAnimationFrame(animationFrameId);
    }, [isHovered]);

    return <canvas ref={canvasRef} className="absolute inset-0 w-full h-full opacity-0 group-hover:opacity-100 transition-opacity duration-500" />;
};

interface GalleryItem {
    id: string;
    title: string;
    category?: string;
    image: string;
}

interface GalleryCardProps {
    item: GalleryItem;
    index: number;
    onClick?: () => void;
}

// Gallery Card Component with 3D tilt effect
const GalleryCard = ({ item, index, onClick }: GalleryCardProps) => {
    const [isHovered, setIsHovered] = React.useState(false);
    const x = useMotionValue(0);
    const y = useMotionValue(0);

    const mouseXSpring = useSpring(x);
    const mouseYSpring = useSpring(y);

    const rotateX = useTransform(mouseYSpring, [-0.5, 0.5], ["10deg", "-10deg"]);
    const rotateY = useTransform(mouseXSpring, [-0.5, 0.5], ["-10deg", "10deg"]);

    const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
        const rect = e.currentTarget.getBoundingClientRect();
        x.set((e.clientX - rect.left) / rect.width - 0.5);
        y.set((e.clientY - rect.top) / rect.height - 0.5);
    };

    const handleMouseLeave = () => {
        x.set(0);
        y.set(0);
    };

    const cardVariants = {
        offscreen: { y: 50, opacity: 0 },
        onscreen: {
            y: 0,
            opacity: 1,
            transition: {
                type: "spring" as const,
                bounce: 0.4,
                duration: 0.8,
                delay: index * 0.1
            }
        }
    };

    return (
        <motion.div
            key={item.id}
            variants={cardVariants}
            initial="offscreen"
            whileInView="onscreen"
            viewport={{ once: true, amount: 0.5 }}
            onMouseMove={handleMouseMove}
            onMouseLeave={handleMouseLeave}
            onHoverStart={() => setIsHovered(true)}
            onHoverEnd={() => setIsHovered(false)}
            onClick={onClick}
            style={{ rotateX, rotateY, transformStyle: "preserve-3d" }}
            className="group relative h-80 w-full rounded-xl bg-card border border-border cursor-pointer"
        >
            <div
                style={{ transform: "translateZ(50px)", transformStyle: "preserve-3d" }}
                className="absolute inset-4 flex flex-col justify-end p-6 rounded-lg overflow-hidden"
            >
                <img
                    src={item.image}
                    alt={item.title}
                    className="absolute inset-0 w-full h-full object-cover object-center transition-transform duration-500 group-hover:scale-110"
                    onError={(e) => {
                        const target = e.target as HTMLImageElement;
                        target.onerror = null;
                        target.src = 'https://placehold.co/400x400/000000/ffffff?text=Error';
                    }}
                />
                <GenerativeArtCanvas isHovered={isHovered} />
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/40 to-transparent"></div>

                <div className="relative z-10">
                    <motion.h3
                        initial={{ y: 20, opacity: 0 }}
                        animate={{ y: isHovered ? 0 : 20, opacity: isHovered ? 1 : 0 }}
                        transition={{ type: 'spring', stiffness: 200, damping: 15 }}
                        className="text-xl font-bold text-white mb-1"
                    >
                        {item.title}
                    </motion.h3>
                    {item.category && (
                        <motion.p
                            initial={{ y: 20, opacity: 0 }}
                            animate={{ y: isHovered ? 0 : 20, opacity: isHovered ? 1 : 0 }}
                            transition={{ type: 'spring', stiffness: 200, damping: 15, delay: 0.05 }}
                            className="text-sm text-white/70"
                        >
                            {item.category}
                        </motion.p>
                    )}
                </div>
                <div className="absolute top-4 right-4 text-white opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                    <ArrowUpRight />
                </div>
            </div>
        </motion.div>
    );
};

interface GenerativeArtGalleryProps {
    items: GalleryItem[];
    title?: string;
    description?: string;
    onItemClick?: (item: GalleryItem) => void;
    className?: string;
}

// The main Gallery component
const GenerativeArtGallery = ({
    items,
    title = "Our Creations",
    description = "A curated selection of our finest work, where innovation meets elegant design.",
    onItemClick,
    className
}: GenerativeArtGalleryProps) => {
    return (
        <div className={cn("relative w-full min-h-screen bg-background flex flex-col items-center justify-center p-8 md:p-16 overflow-hidden", className)}>
            <div className="relative z-10 flex flex-col items-center text-center mb-16">
                <motion.h1
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2, duration: 0.8, ease: "easeInOut" }}
                    className="text-5xl md:text-6xl font-bold tracking-tighter mb-4 text-foreground"
                >
                    {title}
                </motion.h1>
                <motion.p
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.4, duration: 0.8, ease: "easeInOut" }}
                    className="text-lg text-muted-foreground max-w-2xl"
                >
                    {description}
                </motion.p>
            </div>

            {/* Gallery Grid */}
            {items.length > 0 ? (
                <div className="relative z-10 w-full max-w-6xl grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                    {items.map((item, index) => (
                        <GalleryCard
                            key={item.id}
                            item={item}
                            index={index}
                            onClick={() => onItemClick?.(item)}
                        />
                    ))}
                </div>
            ) : (
                <div className="relative z-10 text-center py-16">
                    <p className="text-muted-foreground text-lg">No templates available</p>
                </div>
            )}
        </div>
    );
};

export default GenerativeArtGallery;

