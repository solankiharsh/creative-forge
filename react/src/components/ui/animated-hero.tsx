import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { MoveRight, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";

interface HeroProps {
    titles?: string[];
    description?: string;
    onCreateTemplateClick?: () => void;
    onBrowseClick?: () => void;
}

function Hero({
    titles = ["collaborative", "intelligent", "powerful", "flexible", "scalable"],
    description = "Create AI-driven templates that transform your workflow. Build, customize, and share templates that make content creation faster and more effective.",
    onCreateTemplateClick,
    onBrowseClick
}: HeroProps) {
    const [titleNumber, setTitleNumber] = useState(0);

    useEffect(() => {
        const timeoutId = setTimeout(() => {
            if (titleNumber === titles.length - 1) {
                setTitleNumber(0);
            } else {
                setTitleNumber(titleNumber + 1);
            }
        }, 2000);
        return () => clearTimeout(timeoutId);
    }, [titleNumber, titles]);

    return (
        <div className="w-full">
            <div className="container mx-auto">
                <div className="flex gap-8 py-12 lg:py-20 items-center justify-center flex-col">
                    <div className="flex gap-4 flex-col">
                        <h1 className="text-5xl md:text-7xl max-w-2xl tracking-tighter text-center font-regular">
                            <span className="italic text-4xl md:text-5xl font-thin text-foreground">AI-powered template creation</span>
                            <br />
                            <span className="relative flex w-full justify-center overflow-hidden text-center md:pb-4 md:pt-1">
                                &nbsp;
                                {titles.map((title, index) => (
                                    <motion.span
                                        key={index}
                                        className="absolute font-semibold text-foreground"
                                        initial={{ opacity: 0, y: "-100" }}
                                        transition={{ type: "spring", stiffness: 50 }}
                                        animate={
                                            titleNumber === index
                                                ? {
                                                    y: 0,
                                                    opacity: 1,
                                                }
                                                : {
                                                    y: titleNumber > index ? -150 : 150,
                                                    opacity: 0,
                                                }
                                        }
                                    >
                                        {title}
                                    </motion.span>
                                ))}
                            </span>
                        </h1>

                        <p className="text-lg md:text-xl leading-relaxed tracking-tight text-muted-foreground max-w-2xl text-center">
                            {description}
                        </p>
                    </div>
                    <div className="flex flex-row gap-3 mt-4">
                        <Button size="lg" className="gap-4" variant="outline" onClick={onBrowseClick}>
                            Browse Templates <FileText className="w-4 h-4" />
                        </Button>
                        <Button size="lg" className="gap-4" onClick={onCreateTemplateClick}>
                            Create Template <MoveRight className="w-4 h-4" />
                        </Button>
                    </div>
                </div>
            </div>
        </div>
    );
}

export { Hero };

