"use client";

import React, { useState, useRef, useEffect, useMemo } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { ColorPicker } from '@/components/ui/color-picker';
import { FloatingToolbar } from './FloatingToolbar';
import { TextElement, TextElementData } from './TextElement';
import { cn } from '@/lib/utils';
import {
    LayoutTemplate,
    Image as ImageIcon,
    Type,
    Shapes,
    Pencil,
    Sparkles,
    Settings,
    Archive,
    FileText,
    Layout,
    Palette,
    Brain,
    X,
    CheckCircle2,
    Maximize,
    Download,
    RefreshCw,
    AlertTriangle,
    Layers
} from 'lucide-react';

// Types
type AspectRatio = "4:5" | "1:1" | "9:16" | "16:9";
type PosterMode = "minimal3d" | "creative";
type BackgroundColor = "white" | "slate";

// Brand-compliant text colors
const BRAND_COLORS = {
    coral: "#ff444f",
    slate: "#181C25",
    white: "#ffffff",
} as const;

interface SidebarItemProps {
    icon: React.ElementType;
    label: string;
    isActive?: boolean;
    onClick: () => void;
}

// Sidebar Item Component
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
            <span className="text-xs font-medium whitespace-pre-line text-center leading-tight">
                {label}
            </span>
        </Button>
    );
};

export default function CanvaStyleEditor() {
    const canvasRef = useRef<HTMLDivElement>(null);

    // UI State
    const [activePanel, setActivePanel] = useState<string | null>(null);
    const [selectedElement, setSelectedElement] = useState<string | null>(null);
    const [currentMode, setCurrentMode] = useState<PosterMode>("creative");
    const [backgroundColor, setBackgroundColor] = useState<BackgroundColor>("white");

    // Poster Generator State
    const [headline, setHeadline] = useState("Your headline here");
    const [highlightText, setHighlightText] = useState("");
    const [showHighlight, setShowHighlight] = useState(false);
    const [aiGeneratedImage, setAiGeneratedImage] = useState<string>("");
    const [lowerText, setLowerText] = useState("Your capital is at risk. Not investment advice.");
    const [headlineColor, setHeadlineColor] = useState("#000000");
    const [highlightColor, setHighlightColor] = useState<string>(BRAND_COLORS.coral);
    const [lowerTextColor, setLowerTextColor] = useState("#666666");
    const [headlineFontSize, setHeadlineFontSize] = useState(20);
    const [highlightFontSize, setHighlightFontSize] = useState(20);
    const [lowerTextFontSize, setLowerTextFontSize] = useState(12);

    // Background controls
    const [bgScale, setBgScale] = useState(1);
    const [bgOffsetY, setBgOffsetY] = useState(0);
    const [bgBaseScale, setBgBaseScale] = useState(1);
    const [iconScale, setIconScale] = useState(1);
    const [iconOffsetY, setIconOffsetY] = useState(0);
    // Logo scale state - make it controllable
    const [logoScale, setLogoScale] = useState(2.5);

    // Logo position state - make it draggable
    const [logoPosition, setLogoPosition] = useState({ x: 24, y: 25 }); // 6% of 400px = 24px, 5% of 500px = 25px
    const [showWrapperOverlay, setShowWrapperOverlay] = useState(true);

    // Canvas and layout
    const [canvasRatio, setCanvasRatio] = useState<AspectRatio>("4:5");
    const [textBehindImage, setTextBehindImage] = useState(false);

    // Position states
    const [headlinePosition, setHeadlinePosition] = useState({ x: 20, y: 100 });
    const [highlightPosition, setHighlightPosition] = useState({ x: 20, y: 140 });
    const [imageDragOffset, setImageDragOffset] = useState({ x: 0, y: 0 });

    // Lock states
    const [isHeadlineLocked, setIsHeadlineLocked] = useState(false);
    const [isHighlightLocked, setIsHighlightLocked] = useState(false);
    const [isImageLocked, setIsImageLocked] = useState(false);
    const [isLogoLocked, setIsLogoLocked] = useState(false);

    // Generation states
    const [imagePrompt, setImagePrompt] = useState("");
    const [isGenerating, setIsGenerating] = useState(false);
    const [campaignDescription, setCampaignDescription] = useState("");
    const [isConcepting, setIsConcepting] = useState(false);

    // File upload state
    const [uploadedImage, setUploadedImage] = useState<string>("");
    const [isUploading, setIsUploading] = useState(false);

    // Text elements state
    const [textElements, setTextElements] = useState<TextElementData[]>([]);
    const [selectedTextElement, setSelectedTextElement] = useState<TextElementData | null>(null);
    const [isDragging, setIsDragging] = useState(false);
    const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

    // Logo drag state
    const [isLogoDragging, setIsLogoDragging] = useState(false);
    const [logoDragStart, setLogoDragStart] = useState({ x: 0, y: 0 });

    // Logo selection state - set default logo
    const [selectedLogo, setSelectedLogo] = useState<string | null>("deriv-black");

    // Gradient overlay state
    const [selectedGradientOverlay, setSelectedGradientOverlay] = useState<string | null>(null);
    const [customGradient, setCustomGradient] = useState({
        startColor: '#ff0000',
        endColor: '#0000ff',
        opacity: 0.8,
        direction: 'to bottom',
        position: 'top-third' // New positioning option
    });
    const [showCustomGradient, setShowCustomGradient] = useState(false);

    // Canvas dimensions state - match ad-generator base dimensions
    const [canvasDimensions, setCanvasDimensions] = useState({
        width: 400,
        height: 500,
        aspectRatio: '4:5'
    });

    // Function to resize canvas
    const resizeCanvas = (width: number, height: number) => {
        console.log('Resizing canvas to:', width, 'x', height);

        const aspectRatio = width / height;
        let aspectRatioText = '';

        if (Math.abs(aspectRatio - 1) < 0.1) {
            aspectRatioText = '1:1';
        } else if (aspectRatio > 1.5) {
            aspectRatioText = '16:9';
        } else if (aspectRatio > 1.2) {
            aspectRatioText = '4:3';
        } else if (aspectRatio < 0.7) {
            aspectRatioText = '9:16';
        } else if (aspectRatio < 0.9) {
            aspectRatioText = '3:4';
        } else {
            aspectRatioText = `${Math.round(aspectRatio * 10)}:10`;
        }

        setCanvasDimensions({
            width,
            height,
            aspectRatio: aspectRatioText
        });

        // Update logo position to maintain proper margins
        const margins = { x: 0.06, y: 0.05 };
        setLogoPosition({
            x: width * margins.x,
            y: height * margins.y
        });

        console.log('Canvas dimensions updated:', { width, height, aspectRatio: aspectRatioText });
    };

    // Function to get gradient positioning styles
    const getGradientPosition = (position: string) => {
        switch (position) {
            case 'top-third':
                return {
                    width: '100%',
                    height: '33.33%',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 'auto'
                };
            case 'bottom-third':
                return {
                    width: '100%',
                    height: '33.33%',
                    top: 'auto',
                    left: 0,
                    right: 0,
                    bottom: 0
                };
            case 'center':
                return {
                    width: '100%',
                    height: '50%',
                    top: '25%',
                    left: 0,
                    right: 0,
                    bottom: 'auto'
                };
            case 'full':
            default:
                return {
                    width: '100%',
                    height: '100%',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0
                };
        }
    };

    // Size utility options for different platforms
    const sizeOptions = [
        {
            category: "Instagram",
            icon: "📷",
            options: [
                { name: "Post", dimensions: "1080×1080 px", width: 1080, height: 1080 },
                { name: "Story", dimensions: "1080×1920 px", width: 1080, height: 1920 },
                { name: "Reel", dimensions: "1080×1920 px", width: 1080, height: 1920 },
                { name: "Ad", dimensions: "1080×1080 px", width: 1080, height: 1080 }
            ]
        },
        {
            category: "Facebook",
            icon: "📘",
            options: [
                { name: "Post (Landscape)", dimensions: "1200×630 px", width: 1200, height: 630 },
                { name: "Post (Square)", dimensions: "1080×1080 px", width: 1080, height: 1080 },
                { name: "Cover", dimensions: "851×315 px", width: 851, height: 315 },
                { name: "Profile", dimensions: "170×170 px", width: 170, height: 170 }
            ]
        },
        {
            category: "YouTube",
            icon: "📺",
            options: [
                { name: "Thumbnail", dimensions: "1280×720 px", width: 1280, height: 720 },
                { name: "Channel Art", dimensions: "2560×1440 px", width: 2560, height: 1440 },
                { name: "Short", dimensions: "1080×1920 px", width: 1080, height: 1920 },
                { name: "Video", dimensions: "1920×1080 px", width: 1920, height: 1080 }
            ]
        },
        {
            category: "LinkedIn",
            icon: "💼",
            options: [
                { name: "Post", dimensions: "1200×627 px", width: 1200, height: 627 },
                { name: "Banner", dimensions: "1584×396 px", width: 1584, height: 396 },
                { name: "Square", dimensions: "1080×1080 px", width: 1080, height: 1080 },
                { name: "Article", dimensions: "1200×627 px", width: 1200, height: 627 }
            ]
        },
        {
            category: "Twitter",
            icon: "🐦",
            options: [
                { name: "Post", dimensions: "1600×900 px", width: 1600, height: 900 },
                { name: "Header", dimensions: "1500×500 px", width: 1500, height: 500 },
                { name: "Square", dimensions: "1080×1080 px", width: 1080, height: 1080 },
                { name: "Card", dimensions: "1200×675 px", width: 1200, height: 675 }
            ]
        },
        {
            category: "Video",
            icon: "🎥",
            options: [
                { name: "Full HD", dimensions: "1920×1080 px", width: 1920, height: 1080 },
                { name: "4K UHD", dimensions: "3840×2160 px", width: 3840, height: 2160 },
                { name: "Vertical HD", dimensions: "1080×1920 px", width: 1080, height: 1920 },
                { name: "Square HD", dimensions: "1080×1080 px", width: 1080, height: 1080 }
            ]
        },
        {
            category: "Print",
            icon: "📄",
            options: [
                { name: "A4 Portrait", dimensions: "21×29.7 cm", width: 2480, height: 3508 },
                { name: "A4 Landscape", dimensions: "29.7×21 cm", width: 3508, height: 2480 },
                { name: "A3", dimensions: "29.7×42 cm", width: 3508, height: 4961 },
                { name: "Letter Portrait", dimensions: "8.5×11 in", width: 2550, height: 3300 },
                { name: "Letter Landscape", dimensions: "11×8.5 in", width: 3300, height: 2550 },
                { name: "Business Card", dimensions: "3.5×2 in", width: 1050, height: 600 },
                { name: "Poster", dimensions: "18×24 in", width: 5400, height: 7200 }
            ]
        }
    ];

    // Available gradient options for accessibility
    const gradientOptions = [
        {
            id: 'slate-ig-gradient',
            name: 'Slate Gradient',
            path: '/composer-assets/slate-ig-gradient.png',
            description: 'Dark gradient for light backgrounds - improves text readability'
        },
        {
            id: 'white-ig-gradient',
            name: 'White Gradient',
            path: '/composer-assets/white-ig-gradient.png',
            description: 'Light gradient for dark backgrounds - improves text contrast'
        },
        {
            id: 'gradient-4x5',
            name: '4:5 Gradient',
            path: '/composer-assets/gradient-4x5.png',
            description: 'Optimized for 4:5 aspect ratio posts'
        },
        {
            id: 'gradient-9x16',
            name: '9:16 Gradient',
            path: '/composer-assets/gradient-9x16.png',
            description: 'Optimized for 9:16 aspect ratio stories'
        },
        {
            id: 'gradient-16x9',
            name: '16:9 Gradient',
            path: '/composer-assets/gradient-16x9.png',
            description: 'Optimized for 16:9 aspect ratio landscape'
        },
        {
            id: 'gradient-square',
            name: 'Square Gradient',
            path: '/composer-assets/gradient-square.png',
            description: 'Optimized for square format posts'
        }
    ];

    // Sidebar tools configuration
    const sidebarTools = [
        { id: "ai", icon: Brain, label: "AI", panel: "ai" },
        { id: "text", icon: Type, label: "Text", panel: "text" },
        { id: "images", icon: ImageIcon, label: "Images", panel: "images" },
        { id: "vault", icon: Archive, label: "Vault", panel: "vault" },
        { id: "logos", icon: FileText, label: "Logos", panel: "logos" },
        { id: "layers", icon: Layers, label: "Layers", panel: "layers" },
        { id: "size", icon: Maximize, label: "Size", panel: "size" },
        { id: "gradients", icon: Palette, label: "Gradient\nOverlays", panel: "gradients" },
    ];

    // AI Generation Functions
    const generateConcept = async () => {
        setIsConcepting(true);
        try {
            const resp = await fetch("/api/generate-concept", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    campaignDescription: campaignDescription || "Professional trading platform ad",
                    currentHeadline: headline,
                    mode: currentMode
                }),
            });

            if (resp.ok) {
                const data = await resp.json();
                if (data.headline) setHeadline(data.headline);
                if (data.imagePrompt) setImagePrompt(data.imagePrompt);
            } else {
                throw new Error(`Concept generation request failed with status: ${resp.status}`);
            }
        } catch (error) {
            console.error('Concept generation failed:', error);
        } finally {
            setIsConcepting(false);
        }
    };

    const generateImage = async () => {
        if (!imagePrompt.trim()) return;

        setIsGenerating(true);
        try {
            const resp = await fetch("/api/generate-image", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    prompt: imagePrompt,
                    mode: currentMode,
                    aspectRatio: canvasRatio
                }),
            });

            if (resp.ok) {
                const data = await resp.json();
                if (data.imageUrl) {
                    setAiGeneratedImage(data.imageUrl);
                }
            } else {
                throw new Error(`Image generation request failed with status: ${resp.status}`);
            }
        } catch (error) {
            console.error('Image generation failed:', error);
        } finally {
            setIsGenerating(false);
        }
    };

    const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (!file) return;

        setIsUploading(true);

        // Create a local URL for the uploaded file
        const reader = new FileReader();
        reader.onload = (e) => {
            const result = e.target?.result as string;
            if (result) {
                setUploadedImage(result);
                setAiGeneratedImage(result); // Also set as the main canvas image
                setIsUploading(false);
            }
        };
        reader.onerror = () => {
            console.error('File reading failed');
            setIsUploading(false);
        };
        reader.readAsDataURL(file);
    };

    // Text element management
    const addTextElement = (type: 'headline' | 'subheadline' | 'disclaimer') => {
        const newElement: TextElementData = {
            id: `text-${Date.now()}`,
            type,
            text: type === 'headline' ? 'Your headline here' :
                type === 'subheadline' ? 'Your subheadline here' :
                    'Your disclaimer here',
            fontSize: type === 'headline' ? 24 : type === 'subheadline' ? 18 : 12,
            fontFamily: 'Inter',
            fontWeight: type === 'headline' ? 700 : 400,
            fontStyle: 'normal',
            textDecoration: 'none',
            textAlign: type === 'disclaimer' ? 'center' : 'left',
            color: type === 'disclaimer' ? '#666666' : '#000000',
            x: type === 'disclaimer' ? 0 : 50, // Disclaimer starts at left edge for center alignment
            y: type === 'headline' ? 80 : type === 'subheadline' ? 120 : 400
        };

        setTextElements(prev => [...prev, newElement]);
        setSelectedTextElement(newElement);
    };

    const updateTextElement = (updatedElement: TextElementData) => {
        setTextElements(prev =>
            prev.map(el => el.id === updatedElement.id ? updatedElement : el)
        );
        setSelectedTextElement(updatedElement);
    };

    const deleteTextElement = (id: string) => {
        setTextElements(prev => prev.filter(el => el.id !== id));
        setSelectedTextElement(null);
    };

    const duplicateTextElement = (element: TextElementData) => {
        const newElement: TextElementData = {
            ...element,
            id: `text-${Date.now()}`,
            x: element.x + 20,
            y: element.y + 20
        };
        setTextElements(prev => [...prev, newElement]);
        setSelectedTextElement(newElement);
    };

    const bringTextElementForward = (id: string) => {
        setTextElements(prev => {
            const elementIndex = prev.findIndex(el => el.id === id);
            if (elementIndex === -1 || elementIndex === prev.length - 1) return prev;

            const newElements = [...prev];
            const element = newElements[elementIndex];
            newElements.splice(elementIndex, 1);
            newElements.splice(elementIndex + 1, 0, element);
            return newElements;
        });
    };

    const sendTextElementBackward = (id: string) => {
        setTextElements(prev => {
            const elementIndex = prev.findIndex(el => el.id === id);
            if (elementIndex === -1 || elementIndex === 0) return prev;

            const newElements = [...prev];
            const element = newElements[elementIndex];
            newElements.splice(elementIndex, 1);
            newElements.splice(elementIndex - 1, 0, element);
            return newElements;
        });
    };

    const startTextDrag = (element: TextElementData, startX: number, startY: number) => {
        setIsDragging(true);
        setDragStart({ x: startX, y: startY });
        setSelectedTextElement(element);
    };

    // Logo drag handlers
    const startLogoDrag = (startX: number, startY: number) => {
        setIsLogoDragging(true);
        setLogoDragStart({ x: startX, y: startY });
    };

    const handleLogoMouseDown = (e: React.MouseEvent) => {
        e.preventDefault();
        e.stopPropagation();
        const rect = canvasRef.current?.getBoundingClientRect();
        if (rect) {
            const x = e.clientX - rect.left;
            const y = e.clientY - rect.top;
            startLogoDrag(x, y);
        }
    };

    const handleMouseMove = (e: MouseEvent) => {
        if (isDragging && selectedTextElement) {
            const deltaX = e.clientX - dragStart.x;
            const deltaY = e.clientY - dragStart.y;

            updateTextElement({
                ...selectedTextElement,
                x: selectedTextElement.x + deltaX,
                y: selectedTextElement.y + deltaY
            });

            setDragStart({ x: e.clientX, y: e.clientY });
        } else if (isLogoDragging) {
            const deltaX = e.clientX - logoDragStart.x;
            const deltaY = e.clientY - logoDragStart.y;

            setLogoPosition(prev => ({
                x: Math.max(0, Math.min(canvasDimensions.width - 80, prev.x + deltaX)),
                y: Math.max(0, Math.min(canvasDimensions.height - 32, prev.y + deltaY))
            }));

            setLogoDragStart({ x: e.clientX, y: e.clientY });
        }
    };

    const handleMouseUp = () => {
        setIsDragging(false);
        setIsLogoDragging(false);
    };

    // Add event listeners for dragging
    useEffect(() => {
        if (isDragging || isLogoDragging) {
            document.addEventListener('mousemove', handleMouseMove);
            document.addEventListener('mouseup', handleMouseUp);

            return () => {
                document.removeEventListener('mousemove', handleMouseMove);
                document.removeEventListener('mouseup', handleMouseUp);
            };
        }
    }, [isDragging, isLogoDragging, selectedTextElement, dragStart, logoDragStart]);

    const handleCanvasClick = (e: React.MouseEvent) => {
        if (e.target === e.currentTarget) {
            setSelectedTextElement(null);
        }
    };


    // Panel content renderer
    const renderPanel = () => {
        if (!activePanel) return null;

        const panelContent = {
            ai: (
                <div className="space-y-4">
                    <div className="p-3 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-300">
                        <h4 className="font-medium text-gray-800 text-sm mb-2 flex items-center">
                            <Brain className="w-4 h-4 mr-2 text-blue-600" />
                            AI Assistant
                        </h4>
                        <p className="text-xs text-gray-600 mb-3">Generate content with AI</p>
                        <div className="space-y-3">
                            <div>
                                <Label className="text-xs">Campaign Description</Label>
                                <Textarea
                                    value={campaignDescription}
                                    onChange={(e) => setCampaignDescription(e.target.value)}
                                    placeholder="Describe your campaign..."
                                    className="mt-1 text-sm"
                                    rows={3}
                                />
                            </div>
                            <Button
                                onClick={generateConcept}
                                disabled={isConcepting}
                                className="w-full"
                                size="sm"
                            >
                                {isConcepting ? "Generating..." : "Generate Concept"}
                            </Button>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <div>
                            <Label className="text-xs">Image Prompt</Label>
                            <Textarea
                                value={imagePrompt}
                                onChange={(e) => setImagePrompt(e.target.value)}
                                placeholder="Describe the image you want to generate..."
                                className="mt-1 text-sm"
                                rows={3}
                            />
                        </div>
                        <Button
                            onClick={generateImage}
                            disabled={isGenerating}
                            className="w-full"
                            size="sm"
                        >
                            {isGenerating ? "Generating..." : "Generate Image"}
                        </Button>
                    </div>
                </div>
            ),

            text: (
                <div className="space-y-4">
                    <div>
                        <Label className="text-xs">Add Text Elements</Label>
                        <div className="grid grid-cols-1 gap-2 mt-2">
                            <Button
                                onClick={() => addTextElement('headline')}
                                variant="outline"
                                size="sm"
                                className="justify-start"
                            >
                                <Type className="w-4 h-4 mr-2" />
                                Add Headline
                            </Button>
                            <Button
                                onClick={() => addTextElement('subheadline')}
                                variant="outline"
                                size="sm"
                                className="justify-start"
                            >
                                <Type className="w-4 h-4 mr-2" />
                                Add Subheadline
                            </Button>
                            <Button
                                onClick={() => addTextElement('disclaimer')}
                                variant="outline"
                                size="sm"
                                className="justify-start"
                            >
                                <Type className="w-4 h-4 mr-2" />
                                Add Disclaimer
                            </Button>
                        </div>
                    </div>

                    {textElements.length > 0 && (
                        <div>
                            <Label className="text-xs">Text Elements ({textElements.length})</Label>
                            <div className="mt-2 space-y-1">
                                {textElements.map((element) => (
                                    <div
                                        key={element.id}
                                        className={cn(
                                            "p-2 rounded border cursor-pointer text-xs",
                                            selectedTextElement?.id === element.id
                                                ? "border-blue-500 bg-blue-50"
                                                : "border-gray-200 hover:border-gray-300"
                                        )}
                                        onClick={() => setSelectedTextElement(element)}
                                    >
                                        <div className="font-medium capitalize">{element.type}</div>
                                        <div className="text-gray-500 truncate">{element.text}</div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            ),

            images: (
                <div className="space-y-4">
                    <div>
                        <Label className="text-xs">Upload Image</Label>
                        <div className="mt-1">
                            <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center hover:border-gray-400 transition-colors">
                                <input
                                    type="file"
                                    accept="image/*"
                                    onChange={handleFileUpload}
                                    disabled={isUploading}
                                    className="hidden"
                                    id="file-upload"
                                />
                                <label
                                    htmlFor="file-upload"
                                    className="cursor-pointer block"
                                >
                                    {isUploading ? (
                                        <div className="text-sm text-blue-600">Uploading...</div>
                                    ) : (
                                        <div>
                                            <ImageIcon className="w-8 h-8 mx-auto text-gray-400 mb-2" />
                                            <div className="text-sm text-gray-600">Click to upload image</div>
                                            <div className="text-xs text-gray-400 mt-1">or drag and drop</div>
                                        </div>
                                    )}
                                </label>
                            </div>
                        </div>
                    </div>

                    <div className="border-t pt-4">
                        <Label className="text-xs">Or Generate with AI</Label>
                        <Textarea
                            value={imagePrompt}
                            onChange={(e) => setImagePrompt(e.target.value)}
                            placeholder="Describe the image you want..."
                            className="mt-1 text-sm"
                            rows={3}
                        />

                        <Button
                            onClick={generateImage}
                            disabled={isGenerating}
                            className="w-full mt-2"
                            size="sm"
                        >
                            {isGenerating ? "Generating..." : "Generate Image"}
                        </Button>
                    </div>

                    {(aiGeneratedImage || uploadedImage) && (
                        <div className="mt-4">
                            <img
                                src={aiGeneratedImage || uploadedImage}
                                alt="Canvas content"
                                className="w-full h-32 object-cover rounded-lg"
                            />
                        </div>
                    )}
                </div>
            ),

            vault: (
                <div className="space-y-4">
                    <div className="text-center py-8">
                        <Archive className="w-12 h-12 mx-auto text-gray-400 mb-3" />
                        <p className="text-sm text-gray-500">No saved items yet</p>
                        <p className="text-xs text-gray-400 mt-1">Your saved designs will appear here</p>
                    </div>
                </div>
            ),

            logos: (
                <div className="space-y-4">
                    <div className="space-y-3">
                        <Label className="text-sm font-medium">Logo Selection</Label>
                        <div className="grid grid-cols-2 gap-2">
                            <Button
                                variant={selectedLogo === "deriv-black" ? "default" : "outline"}
                                size="sm"
                                onClick={() => setSelectedLogo("deriv-black")}
                                className="aspect-square"
                            >
                                <FileText className="w-4 h-4" />
                            </Button>
                            <Button
                                variant={selectedLogo === "deriv-white" ? "default" : "outline"}
                                size="sm"
                                onClick={() => setSelectedLogo("deriv-white")}
                                className="aspect-square"
                            >
                                <FileText className="w-4 h-4" />
                            </Button>
                            <Button
                                variant={selectedLogo === "deriv-red-teal" ? "default" : "outline"}
                                size="sm"
                                onClick={() => setSelectedLogo("deriv-red-teal")}
                                className="aspect-square"
                            >
                                <FileText className="w-4 h-4" />
                            </Button>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <Label className="text-sm font-medium">Logo Size</Label>
                        <div className="space-y-2">
                            <Label className="text-xs text-gray-600">Scale: {logoScale.toFixed(1)}x</Label>
                            <Slider
                                value={[logoScale]}
                                onValueChange={(value) => setLogoScale(value[0])}
                                min={0.5}
                                max={5}
                                step={0.1}
                                className="w-full"
                            />
                        </div>
                    </div>

                    <div className="space-y-3">
                        <Label className="text-sm font-medium">Logo Position</Label>
                        <div className="grid grid-cols-2 gap-2">
                            <div>
                                <Label className="text-xs text-gray-600">X Position</Label>
                                <Input
                                    type="number"
                                    value={Math.round(logoPosition.x)}
                                    onChange={(e) => setLogoPosition(prev => ({ ...prev, x: parseInt(e.target.value) || 0 }))}
                                    className="text-xs"
                                />
                            </div>
                            <div>
                                <Label className="text-xs text-gray-600">Y Position</Label>
                                <Input
                                    type="number"
                                    value={Math.round(logoPosition.y)}
                                    onChange={(e) => setLogoPosition(prev => ({ ...prev, y: parseInt(e.target.value) || 0 }))}
                                    className="text-xs"
                                />
                            </div>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <div className="flex items-center space-x-2">
                            <input
                                type="checkbox"
                                id="logo-lock"
                                checked={isLogoLocked}
                                onChange={(e) => setIsLogoLocked(e.target.checked)}
                                className="rounded"
                            />
                            <Label htmlFor="logo-lock" className="text-sm">Lock Logo Position</Label>
                        </div>
                    </div>
                </div>
            ),

            layers: (
                <div className="space-y-4">
                    <div className="space-y-3">
                        <Label className="text-sm font-medium">Layer Controls</Label>
                        <div className="space-y-3">
                            <div className="flex items-center justify-between">
                                <Label htmlFor="text-behind-image" className="text-sm">Text Behind Image</Label>
                                <Switch
                                    id="text-behind-image"
                                    checked={textBehindImage}
                                    onCheckedChange={setTextBehindImage}
                                />
                            </div>
                            <p className="text-xs text-gray-500">
                                When enabled, text elements will appear behind the background image
                            </p>
                        </div>
                    </div>

                    <div className="space-y-3">
                        <Label className="text-sm font-medium">Z-Index Order</Label>
                        <div className="space-y-2">
                            <div className="flex items-center justify-between text-xs">
                                <span>Background Image</span>
                                <span className="text-gray-500">z-10</span>
                            </div>
                            <div className="flex items-center justify-between text-xs">
                                <span>Text Elements</span>
                                <span className="text-gray-500">{textBehindImage ? 'z-5' : 'z-30'}</span>
                            </div>
                            <div className="flex items-center justify-between text-xs">
                                <span>Logo</span>
                                <span className="text-gray-500">z-30</span>
                            </div>
                        </div>
                    </div>
                </div>
            ),

            style: (
                <div className="space-y-4">
                    <div>
                        <Label className="text-xs">Background Color</Label>
                        <ToggleGroup
                            type="single"
                            value={backgroundColor}
                            onValueChange={(value: BackgroundColor) => setBackgroundColor(value || "white")}
                            className="mt-1"
                        >
                            <ToggleGroupItem value="white" size="sm">White</ToggleGroupItem>
                            <ToggleGroupItem value="slate" size="sm">Slate</ToggleGroupItem>
                        </ToggleGroup>
                    </div>

                    <div>
                        <Label className="text-xs">Headline Color</Label>
                        <div className="flex gap-2 mt-1">
                            <Button
                                variant={headlineColor === "#000000" ? "default" : "outline"}
                                size="sm"
                                onClick={() => setHeadlineColor("#000000")}
                                className="flex-1"
                            >
                                Black
                            </Button>
                            <Button
                                variant={headlineColor === "#ffffff" ? "default" : "outline"}
                                size="sm"
                                onClick={() => setHeadlineColor("#ffffff")}
                                className="flex-1"
                            >
                                White
                            </Button>
                        </div>
                    </div>
                </div>
            ),

            gradients: (
                <div className="space-y-4">
                    <div>
                        <h3 className="font-semibold text-gray-800 mb-3">Gradient Overlays</h3>
                        <p className="text-xs text-gray-600 mb-4">
                            Choose a gradient overlay to improve text readability and accessibility. These overlays enhance visual appeal and ensure proper contrast.
                        </p>
                    </div>

                    {/* Custom Gradient Section */}
                    <div className="border-t pt-4">
                        <div className="flex items-center justify-between mb-3">
                            <h4 className="font-medium text-gray-700">Custom Gradient</h4>
                            <Button
                                variant="outline"
                                size="sm"
                                onClick={() => setShowCustomGradient(!showCustomGradient)}
                            >
                                {showCustomGradient ? 'Hide' : 'Show'} Custom
                            </Button>
                        </div>

                        {showCustomGradient && (
                            <div className="space-y-4 p-4 bg-gradient-to-br from-blue-50 to-purple-50 rounded-lg border-2 border-blue-200">
                                <div className="text-center">
                                    <h4 className="font-semibold text-gray-800 mb-2">Create Custom Gradient</h4>
                                    <p className="text-xs text-gray-600">Choose colors and customize your gradient overlay</p>
                                </div>

                                {/* Color Selection */}
                                <div className="space-y-4">
                                    <div className="grid grid-cols-2 gap-4">
                                        <div className="space-y-2">
                                            <Label className="text-sm font-medium text-gray-700">Start Color</Label>
                                            <ColorPicker
                                                value={customGradient.startColor}
                                                onChange={(color) => {
                                                    // Convert RGBA to hex if needed
                                                    let hexColor = color;
                                                    if (color.startsWith('rgba')) {
                                                        const rgba = color.match(/\d+/g);
                                                        if (rgba) {
                                                            const r = parseInt(rgba[0]);
                                                            const g = parseInt(rgba[1]);
                                                            const b = parseInt(rgba[2]);
                                                            hexColor = `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
                                                        }
                                                    }
                                                    setCustomGradient(prev => ({ ...prev, startColor: hexColor }));
                                                }}
                                                label=""
                                                showHexInput={false}
                                            />
                                        </div>
                                        <div className="space-y-2">
                                            <Label className="text-sm font-medium text-gray-700">End Color</Label>
                                            <ColorPicker
                                                value={customGradient.endColor}
                                                onChange={(color) => {
                                                    // Convert RGBA to hex if needed
                                                    let hexColor = color;
                                                    if (color.startsWith('rgba')) {
                                                        const rgba = color.match(/\d+/g);
                                                        if (rgba) {
                                                            const r = parseInt(rgba[0]);
                                                            const g = parseInt(rgba[1]);
                                                            const b = parseInt(rgba[2]);
                                                            hexColor = `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
                                                        }
                                                    }
                                                    setCustomGradient(prev => ({ ...prev, endColor: hexColor }));
                                                }}
                                                label=""
                                                showHexInput={false}
                                            />
                                        </div>
                                    </div>

                                    {/* Direction Selection */}
                                    <div className="space-y-2">
                                        <Label className="text-sm font-medium text-gray-700">Gradient Direction</Label>
                                        <div className="grid grid-cols-2 gap-2">
                                            {[
                                                { value: 'to bottom', label: '↓ Top to Bottom', icon: '↓' },
                                                { value: 'to right', label: '→ Left to Right', icon: '→' },
                                                { value: 'to bottom right', label: '↘ Diagonal', icon: '↘' },
                                                { value: 'to bottom left', label: '↙ Diagonal', icon: '↙' }
                                            ].map((dir) => (
                                                <button
                                                    key={dir.value}
                                                    onClick={() => setCustomGradient(prev => ({ ...prev, direction: dir.value }))}
                                                    className={`p-2 text-xs rounded border-2 transition-all ${customGradient.direction === dir.value
                                                        ? 'border-blue-500 bg-blue-50 text-blue-700'
                                                        : 'border-gray-200 bg-white hover:border-gray-300'
                                                        }`}
                                                >
                                                    <div className="text-lg mb-1">{dir.icon}</div>
                                                    <div>{dir.label}</div>
                                                </button>
                                            ))}
                                        </div>
                                    </div>

                                    {/* Gradient Position */}
                                    <div className="space-y-2">
                                        <Label className="text-sm font-medium text-gray-700">Gradient Position</Label>
                                        <div className="grid grid-cols-2 gap-2">
                                            {[
                                                { value: 'full', label: 'Full Canvas', icon: '⬜', desc: 'Entire canvas' },
                                                { value: 'top-third', label: 'Top 1/3', icon: '⬆️', desc: 'Top third only' },
                                                { value: 'bottom-third', label: 'Bottom 1/3', icon: '⬇️', desc: 'Bottom third only' },
                                                { value: 'center', label: 'Center', icon: '🎯', desc: 'Center area' }
                                            ].map((pos) => (
                                                <button
                                                    key={pos.value}
                                                    onClick={() => setCustomGradient(prev => ({ ...prev, position: pos.value }))}
                                                    className={`p-2 text-xs rounded border-2 transition-all ${customGradient.position === pos.value
                                                        ? 'border-blue-500 bg-blue-50 text-blue-700'
                                                        : 'border-gray-200 bg-white hover:border-gray-300'
                                                        }`}
                                                >
                                                    <div className="text-lg mb-1">{pos.icon}</div>
                                                    <div className="font-medium">{pos.label}</div>
                                                    <div className="text-xs text-gray-500">{pos.desc}</div>
                                                </button>
                                            ))}
                                        </div>
                                    </div>

                                    {/* Opacity Control */}
                                    <div className="space-y-2">
                                        <div className="flex items-center justify-between">
                                            <Label className="text-sm font-medium text-gray-700">Opacity</Label>
                                            <span className="text-sm font-semibold text-blue-600">
                                                {Math.round(customGradient.opacity * 100)}%
                                            </span>
                                        </div>
                                        <Slider
                                            value={[customGradient.opacity]}
                                            onValueChange={([value]) => setCustomGradient(prev => ({ ...prev, opacity: value }))}
                                            max={1}
                                            min={0}
                                            step={0.05}
                                            className="w-full"
                                        />
                                        <div className="flex justify-between text-xs text-gray-500">
                                            <span>Transparent</span>
                                            <span>Opaque</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Live Preview */}
                                <div className="space-y-2">
                                    <Label className="text-sm font-medium text-gray-700">Preview</Label>
                                    <div className="p-3 bg-white rounded-lg border-2 border-gray-200">
                                        <div
                                            className="h-12 w-full rounded-lg border"
                                            style={{
                                                background: `linear-gradient(${customGradient.direction}, ${customGradient.startColor}, ${customGradient.endColor})`,
                                                opacity: customGradient.opacity
                                            }}
                                        />
                                    </div>
                                    {/* Debug Info */}
                                    <div className="text-xs text-gray-500 bg-gray-100 p-2 rounded">
                                        <div>Start: {customGradient.startColor}</div>
                                        <div>End: {customGradient.endColor}</div>
                                        <div>Direction: {customGradient.direction}</div>
                                        <div>Position: {customGradient.position}</div>
                                        <div>Opacity: {Math.round(customGradient.opacity * 100)}%</div>
                                    </div>
                                </div>

                                {/* Action Buttons */}
                                <div className="flex gap-2">
                                    <Button
                                        onClick={() => {
                                            setSelectedGradientOverlay('custom');
                                            setShowCustomGradient(false);
                                        }}
                                        className="flex-1"
                                        size="sm"
                                    >
                                        Apply Gradient
                                    </Button>
                                    <Button
                                        variant="outline"
                                        onClick={() => setShowCustomGradient(false)}
                                        size="sm"
                                    >
                                        Cancel
                                    </Button>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Preset Gradients */}
                    <div className="space-y-3">
                        <div className="flex items-center justify-between">
                            <h4 className="font-medium text-gray-700">Quick Gradients</h4>
                            <span className="text-xs text-gray-500">Click to apply</span>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                            {gradientOptions.map((gradient) => (
                                <div
                                    key={gradient.id}
                                    className={`p-3 border-2 rounded-lg cursor-pointer transition-all hover:scale-105 ${selectedGradientOverlay === gradient.path
                                        ? "border-blue-500 bg-blue-50 shadow-lg"
                                        : "border-gray-200 bg-white hover:border-blue-300 hover:shadow-md"
                                        }`}
                                    onClick={() => setSelectedGradientOverlay(gradient.path)}
                                >
                                    <div className="flex items-center justify-between mb-2">
                                        <span className="text-sm font-medium text-gray-700">{gradient.name}</span>
                                        {selectedGradientOverlay === gradient.path && (
                                            <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                                        )}
                                    </div>
                                    <div className="flex items-center justify-center p-2 bg-gray-100 rounded border mb-2">
                                        <img
                                            src={gradient.path}
                                            alt={`${gradient.name} Overlay`}
                                            className="h-6 object-contain"
                                        />
                                    </div>
                                    <p className="text-xs text-gray-500 leading-tight">{gradient.description}</p>
                                </div>
                            ))}
                        </div>
                    </div>

                    {selectedGradientOverlay && (
                        <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                            <div className="flex items-center gap-2 mb-2">
                                <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                                <span className="text-sm font-medium text-green-800">
                                    {selectedGradientOverlay === 'custom' ? 'Custom Gradient Applied' : 'Gradient Overlay Active'}
                                </span>
                            </div>
                            <p className="text-xs text-green-700">
                                {selectedGradientOverlay === 'custom'
                                    ? 'Your custom gradient is now applied to the canvas.'
                                    : 'This gradient overlay will improve text contrast and readability on your design.'
                                }
                            </p>
                            {selectedGradientOverlay === 'custom' && (
                                <div className="mt-2 p-2 bg-white rounded border">
                                    <div
                                        className="h-4 w-full rounded"
                                        style={{
                                            background: `linear-gradient(${customGradient.direction}, ${customGradient.startColor}, ${customGradient.endColor})`,
                                            opacity: customGradient.opacity
                                        }}
                                    />
                                </div>
                            )}
                            <div className="mt-3">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => setSelectedGradientOverlay(null)}
                                    className="w-full"
                                >
                                    Remove Gradient
                                </Button>
                            </div>
                        </div>
                    )}
                </div>
            ),

            size: (
                <div className="space-y-4">
                    <div>
                        <h3 className="font-semibold text-gray-800 mb-3">Size Utility</h3>
                        <p className="text-xs text-gray-600 mb-4">
                            Choose from predefined sizes for different platforms and formats. Click any size to apply it to your canvas.
                        </p>
                    </div>

                    {/* Manual Resize Controls */}
                    <div className="p-4 bg-gray-50 rounded-lg border">
                        <h4 className="font-medium text-gray-700 mb-3">Custom Dimensions</h4>
                        <div className="grid grid-cols-2 gap-3">
                            <div>
                                <Label className="text-xs text-gray-600">Width (px)</Label>
                                <Input
                                    type="number"
                                    value={canvasDimensions.width}
                                    onChange={(e) => {
                                        const width = parseInt(e.target.value) || 400;
                                        resizeCanvas(width, canvasDimensions.height);
                                    }}
                                    className="mt-1"
                                    min="100"
                                    max="4000"
                                />
                            </div>
                            <div>
                                <Label className="text-xs text-gray-600">Height (px)</Label>
                                <Input
                                    type="number"
                                    value={canvasDimensions.height}
                                    onChange={(e) => {
                                        const height = parseInt(e.target.value) || 500;
                                        resizeCanvas(canvasDimensions.width, height);
                                    }}
                                    className="mt-1"
                                    min="100"
                                    max="4000"
                                />
                            </div>
                        </div>
                        <div className="mt-3 flex gap-2">
                            <Button
                                size="sm"
                                onClick={() => resizeCanvas(400, 400)}
                                className="flex-1"
                            >
                                1:1
                            </Button>
                            <Button
                                size="sm"
                                onClick={() => resizeCanvas(400, 500)}
                                className="flex-1"
                            >
                                4:5
                            </Button>
                            <Button
                                size="sm"
                                onClick={() => resizeCanvas(400, 225)}
                                className="flex-1"
                            >
                                16:9
                            </Button>
                            <Button
                                size="sm"
                                onClick={() => resizeCanvas(400, 711)}
                                className="flex-1"
                            >
                                9:16
                            </Button>
                        </div>
                    </div>

                    <div className="space-y-4 max-h-96 overflow-y-auto">
                        {sizeOptions.map((category) => (
                            <div key={category.category} className="space-y-2">
                                <div className="flex items-center gap-2 mb-2">
                                    <span className="text-lg">{category.icon}</span>
                                    <h4 className="font-medium text-gray-700 text-sm">{category.category}</h4>
                                </div>
                                <div className="space-y-1">
                                    {category.options.map((option, index) => (
                                        <button
                                            key={`${category.category}-${index}`}
                                            onClick={() => {
                                                // Apply the size to canvas
                                                resizeCanvas(option.width, option.height);
                                            }}
                                            className="w-full p-3 text-left border border-gray-200 rounded-lg hover:border-blue-300 hover:bg-blue-50 transition-all group"
                                        >
                                            <div className="flex items-center justify-between">
                                                <div className="flex items-center gap-3">
                                                    <span className="text-lg">{category.icon}</span>
                                                    <div>
                                                        <div className="font-medium text-sm text-gray-800">{option.name}</div>
                                                        <div className="text-xs text-gray-500">{option.dimensions}</div>
                                                    </div>
                                                </div>
                                                <div className="text-xs text-gray-400 group-hover:text-blue-600">
                                                    {option.width}×{option.height}
                                                </div>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>

                    <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                        <div className="flex items-center gap-2 mb-2">
                            <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                            <span className="text-sm font-medium text-green-800">Current Canvas</span>
                        </div>
                        <div className="text-sm text-green-700">
                            <div className="font-medium">{canvasDimensions.width} × {canvasDimensions.height} px</div>
                            <div className="text-xs text-green-600">Aspect Ratio: {canvasDimensions.aspectRatio}</div>
                        </div>
                    </div>

                    <div className="mt-2 p-3 bg-blue-50 border border-blue-200 rounded-lg">
                        <div className="flex items-center gap-2 mb-2">
                            <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                            <span className="text-sm font-medium text-blue-800">Quick Resize</span>
                        </div>
                        <p className="text-xs text-blue-700">
                            Click any size above to instantly resize your canvas. Perfect for creating content for specific platforms.
                        </p>
                    </div>
                </div>
            )
        };

        return panelContent[activePanel as keyof typeof panelContent] || null;
    };

    return (
        <div className="h-full flex bg-gray-50">
            {/* Left Sidebar */}
            <aside className="bg-white flex flex-col w-[80px] h-full border-r overflow-y-auto">
                <ul className="flex flex-col">
                    {sidebarTools.map((tool) => (
                        <TooltipProvider key={tool.id}>
                            <Tooltip>
                                <TooltipTrigger asChild>
                                    <SidebarItem
                                        icon={tool.icon}
                                        label={tool.label}
                                        isActive={activePanel === tool.panel}
                                        onClick={() => setActivePanel(activePanel === tool.panel ? null : tool.panel)}
                                    />
                                </TooltipTrigger>
                                <TooltipContent side="right">
                                    <p>{tool.label}</p>
                                </TooltipContent>
                            </Tooltip>
                        </TooltipProvider>
                    ))}
                </ul>
            </aside>

            {/* Main Canvas Area */}
            <div className="flex-1 flex">
                {/* Canvas Area with Toolbar */}
                <div className="flex-1 flex flex-col">
                    {/* Toolbar */}
                    <FloatingToolbar
                        selectedElement={selectedTextElement}
                        onUpdateElement={updateTextElement}
                        onDeleteElement={deleteTextElement}
                        onDuplicateElement={duplicateTextElement}
                        onBringForward={bringTextElementForward}
                        onSendBackward={sendTextElementBackward}
                        onClose={() => setSelectedTextElement(null)}
                    />

                    {/* Canvas Area */}
                    <div className="flex-1 bg-gray-100 flex items-center justify-center p-8 relative">
                        {/* Canvas Info Display */}
                        <div className="absolute top-4 left-4 bg-white/90 backdrop-blur-sm rounded-lg px-3 py-2 shadow-lg border">
                            <div className="text-sm font-medium text-gray-800">
                                {canvasDimensions.width} × {canvasDimensions.height}
                            </div>
                            <div className="text-xs text-gray-500">
                                {canvasDimensions.aspectRatio}
                            </div>
                        </div>
                        <div
                            ref={canvasRef}
                            className="bg-white rounded-lg shadow-lg flex items-center justify-center border-2 border-dashed border-gray-300 relative overflow-hidden"
                            style={{
                                backgroundColor: backgroundColor === "slate" ? "#181C25" : "#ffffff",
                                width: `${canvasDimensions.width}px`,
                                height: `${canvasDimensions.height}px`,
                                aspectRatio: `${canvasDimensions.width} / ${canvasDimensions.height}`
                            }}
                            onClick={handleCanvasClick}
                        >
                            {(aiGeneratedImage || uploadedImage) && (
                                <img
                                    src={aiGeneratedImage || uploadedImage}
                                    alt="Canvas content"
                                    className="max-w-full max-h-full object-contain rounded-lg"
                                    style={{ zIndex: 10 }}
                                />
                            )}

                            {/* Gradient Overlay */}
                            {selectedGradientOverlay && (
                                <div
                                    className="absolute pointer-events-none z-10 rounded-lg"
                                    style={
                                        selectedGradientOverlay === 'custom'
                                            ? {
                                                background: `linear-gradient(${customGradient.direction}, ${customGradient.startColor}, ${customGradient.endColor})`,
                                                opacity: customGradient.opacity,
                                                borderRadius: '8px',
                                                ...getGradientPosition(customGradient.position)
                                            }
                                            : {
                                                backgroundImage: `url(${selectedGradientOverlay})`,
                                                backgroundSize: 'cover',
                                                backgroundPosition: 'center',
                                                backgroundRepeat: 'no-repeat',
                                                opacity: 0.8,
                                                borderRadius: '8px',
                                                width: '100%',
                                                height: '100%',
                                                top: 0,
                                                left: 0,
                                                right: 0,
                                                bottom: 0
                                            }
                                    }
                                />
                            )}

                            {/* Logo */}
                            {selectedLogo && (
                                <div
                                    className={`absolute z-30 select-none group ${isLogoLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                                    style={{
                                        top: `${logoPosition.y}px`,
                                        left: `${logoPosition.x}px`
                                    }}
                                    onMouseDown={handleLogoMouseDown}
                                >
                                    <img
                                        src={`https://skrdgouyngibtwxbpsmd.supabase.co/storage/v1/object/public/creative-forge-images/brand-assets/${selectedLogo}.png`}
                                        alt="Company Logo"
                                        className="object-contain"
                                        style={{
                                            maxWidth: `${80 * logoScale}px`,
                                            maxHeight: `${32 * logoScale}px`,
                                            width: 'auto',
                                            height: 'auto',
                                            imageRendering: 'auto'
                                        }}
                                        crossOrigin="anonymous"
                                    />
                                </div>
                            )}

                            {/* Text Elements */}
                            {textElements.map((element) => (
                                <div
                                    key={element.id}
                                    style={{
                                        zIndex: textBehindImage ? 5 : 30
                                    }}
                                >
                                    <TextElement
                                        element={element}
                                        isSelected={selectedTextElement?.id === element.id}
                                        onSelect={setSelectedTextElement}
                                        onUpdate={updateTextElement}
                                        onStartDrag={startTextDrag}
                                    />
                                </div>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Right Tool Sidebar */}
                {activePanel && (
                    <aside className="w-80 bg-white border-l border-gray-200 overflow-y-auto">
                        <div className="p-4 border-b border-gray-200">
                            <div className="flex items-center justify-between">
                                <h2 className="font-medium text-black">
                                    {sidebarTools.find(t => t.panel === activePanel)?.label}
                                </h2>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    className="border border-gray-800 bg-white text-black hover:bg-gray-200 rounded-lg"
                                    onClick={() => setActivePanel(null)}
                                >
                                    <X className="w-4 h-4" />
                                </Button>
                            </div>
                        </div>
                        <div className="p-4 overflow-y-auto max-h-[calc(100vh-120px)]">
                            {renderPanel()}
                        </div>
                    </aside>
                )}
            </div>
        </div>
    );
}