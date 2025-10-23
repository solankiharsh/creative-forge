"use client";

import React, { useState } from 'react';
import {
    LayoutTemplate,
    ImageIcon,
    Pencil,
    Settings,
    Shapes,
    Sparkles,
    Type,
    MousePointerClick,
    Undo2,
    Redo2,
    Download
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { cn } from '@/lib/utils';

type ActiveTool = "select" | "templates" | "images" | "text" | "shapes" | "draw" | "ai" | "settings";

interface SidebarItemProps {
    icon: React.ElementType;
    label: string;
    isActive?: boolean;
    onClick: () => void;
}

const SidebarItem = ({ icon: Icon, label, isActive, onClick }: SidebarItemProps) => {
    return (
        <Button
            variant="ghost"
            onClick={onClick}
            className={cn(
                "w-full h-16 p-2 flex flex-col items-center justify-center rounded-none hover:bg-gray-100",
                isActive && "bg-blue-50 text-blue-600 border-r-2 border-blue-600"
            )}
        >
            <Icon className="size-4 mb-1" />
            <span className="text-xs font-medium">{label}</span>
        </Button>
    );
};

export default function SimpleComposer() {
    const [activeTool, setActiveTool] = useState<ActiveTool>("select");
    const [imageUrl, setImageUrl] = useState<string | undefined>(undefined);
    const [isLoading, setIsLoading] = useState(false);

    const handleToolChange = (tool: ActiveTool) => {
        setActiveTool(tool);
    };

    const handleGenerateImage = async () => {
        setIsLoading(true);
        setTimeout(() => {
            setImageUrl('https://via.placeholder.com/400x500/6366f1/ffffff?text=Generated+Image');
            setIsLoading(false);
        }, 2000);
    };

    return (
        <div className="h-full flex bg-gray-50">
            {/* Left Sidebar */}
            <aside className="bg-white flex flex-col w-[80px] h-full border-r overflow-y-auto">
                <ul className="flex flex-col">
                    <SidebarItem
                        icon={LayoutTemplate}
                        label="Design"
                        isActive={activeTool === "templates"}
                        onClick={() => handleToolChange("templates")}
                    />
                    <SidebarItem
                        icon={ImageIcon}
                        label="Image"
                        isActive={activeTool === "images"}
                        onClick={() => handleToolChange("images")}
                    />
                    <SidebarItem
                        icon={Type}
                        label="Text"
                        isActive={activeTool === "text"}
                        onClick={() => handleToolChange("text")}
                    />
                    <SidebarItem
                        icon={Shapes}
                        label="Shapes"
                        isActive={activeTool === "shapes"}
                        onClick={() => handleToolChange("shapes")}
                    />
                    <SidebarItem
                        icon={Pencil}
                        label="Draw"
                        isActive={activeTool === "draw"}
                        onClick={() => handleToolChange("draw")}
                    />
                    <SidebarItem
                        icon={Sparkles}
                        label="AI"
                        isActive={activeTool === "ai"}
                        onClick={() => handleToolChange("ai")}
                    />
                    <SidebarItem
                        icon={Settings}
                        label="Settings"
                        isActive={activeTool === "settings"}
                        onClick={() => handleToolChange("settings")}
                    />
                </ul>
            </aside>

            {/* Main Content Area */}
            <div className="flex-1 flex flex-col">
                {/* Tool Panel */}
                {activeTool === "images" && (
                    <div className="bg-white border-b border-gray-200 p-4">
                        <div className="max-w-md">
                            <h3 className="text-sm font-medium mb-3">Images</h3>
                            <p className="text-sm text-gray-600 mb-4">Add Images to your canvas</p>
                            <Button
                                onClick={handleGenerateImage}
                                disabled={isLoading}
                                className="w-full mb-4"
                            >
                                {isLoading ? "Generating..." : "Upload Image"}
                            </Button>
                            {imageUrl && (
                                <div className="mt-4">
                                    <img
                                        src={imageUrl}
                                        alt="Generated"
                                        className="w-full h-32 object-cover rounded-lg"
                                    />
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {activeTool === "ai" && (
                    <div className="bg-white border-b border-gray-200 p-4">
                        <div className="max-w-md">
                            <h3 className="text-sm font-medium mb-3">AI Tools</h3>
                            <p className="text-sm text-gray-600 mb-4">Generate content with AI</p>
                            <Button
                                onClick={handleGenerateImage}
                                disabled={isLoading}
                                className="w-full mb-4"
                            >
                                {isLoading ? "Generating..." : "Generate Image"}
                            </Button>
                            <div className="space-y-2">
                                <Button variant="outline" size="sm" className="w-full justify-start">
                                    <Sparkles className="size-4 mr-2" />
                                    AI Background
                                </Button>
                                <Button variant="outline" size="sm" className="w-full justify-start">
                                    <Sparkles className="size-4 mr-2" />
                                    AI Text
                                </Button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Canvas Area */}
                <div className="flex-1 bg-gray-100 flex items-center justify-center p-8">
                    <div className="bg-white rounded-lg shadow-lg w-full max-w-2xl aspect-[4/5] flex items-center justify-center border-2 border-dashed border-gray-300">
                        {imageUrl ? (
                            <img
                                src={imageUrl}
                                alt="Canvas content"
                                className="max-w-full max-h-full object-contain rounded-lg"
                            />
                        ) : (
                            <div className="text-center text-gray-500">
                                <div className="text-4xl mb-4">🎨</div>
                                <p className="text-lg font-medium">Start creating</p>
                                <p className="text-sm">Select a tool from the sidebar to begin</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
