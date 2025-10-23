"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ComplianceWarning } from "@/components/ui/compliance-warning";
import { Input } from "@/components/ui/input";
import { InteractiveHoverButton } from "@/components/ui/interactive-hover-button";
import { Label } from "@/components/ui/label";
import { LockIcon } from "@/components/ui/lock-icon";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { useLayout } from "@/contexts/layout-context";
import { cn } from "@/lib/utils";
import { removeBackground } from "@imgly/background-removal";
import {
  AlertTriangle,
  Archive,
  ArrowLeft,
  Brain,
  CheckCircle2,
  Download,
  Edit3,
  Eye,
  FileText,
  Image as ImageIcon,
  Info,
  Layout,
  Palette,
  RefreshCw,
  Sparkles,
  Type,
  X
} from "lucide-react";
import React, { useEffect, useRef, useState } from 'react';
import { calculateLogoConfig } from "../../utils/logoUtils";
import ComposerChatEditor from "./ComposerChatEditor";

// Import existing poster generator functionality
function toSentenceCase(text: string): string {
  const trimmed = String(text || "").trim();
  if (!trimmed) return trimmed;
  const lowered = trimmed.toLowerCase();
  return lowered.charAt(0).toUpperCase() + lowered.slice(1);
}

function clampTo30Chars(text: string): string {
  const s = String(text || "");
  return s.length > 30 ? s.slice(0, 30).trim() : s;
}

interface CanvasAutoFillData {
  headline?: string;
  highlightText?: string;
  campaignDescription?: string;
  imagePrompt?: string;
  finalImageUrl?: string;
  source?: string;
}

interface HeadlineRow {
  id: string;
  session_id: string;
  variant_id: string;
  headline_order: number;
  text: string;
  character_count?: number;
  hook_archetype?: string;
  formula_category?: string;
  psychological_technique?: string;
  stylistic_voice?: string;
  synthesis_approach?: string;
  tot_branch?: string;
  tot_branch_score?: number;
  is_selected?: boolean;
  variant_name?: string;
  variant_type?: string;
}

interface VisualPromptRow {
  id: string;
  session_id: string;
  variant_id: string;
  headline_id: string;
  visual_description: string;
  creative_method?: string;
  brand_integration?: string;
  generation_successful?: boolean;
  is_selected?: boolean;
  variant_name?: string;
  variant_type?: string;
  headline_text?: string;
  headline_order?: number;
}

interface CanvaStyleCreativeCanvasProps {
  onBack: () => void;
  autoFillData?: CanvasAutoFillData;
  headlineOptions?: HeadlineRow[];
  promptOptions?: VisualPromptRow[];
}

type AspectRatio = "4:5" | "1:1" | "9:16" | "16:9";
type PosterMode = "minimal3d" | "creative";
type BackgroundColor = "white" | "slate";

// Brand-compliant text colors
const BRAND_COLORS = {
  coral: "#ff444f",
  slate: "#181C25",
  white: "#ffffff",
} as const;

export function CanvaStyleCreativeCanvas({ onBack, autoFillData, headlineOptions = [], promptOptions = [] }: CanvaStyleCreativeCanvasProps) {
  const posterRef = useRef<HTMLDivElement>(null);
  const { setHideSidebar } = useLayout();

  // Log received data for debugging
  console.log('[Canvas] Received data:', {
    headlineOptionsCount: headlineOptions.length,
    promptOptionsCount: promptOptions.length,
    selectedHeadlines: headlineOptions.filter(opt => opt.is_selected).map(opt => opt.text),
    selectedPrompts: promptOptions.filter(opt => opt.is_selected).map(opt => opt.visual_description),
    allHeadlines: headlineOptions.map(opt => opt.text),
    allPrompts: promptOptions.map(opt => opt.visual_description),
    rawHeadlineOptions: headlineOptions,
    rawPromptOptions: promptOptions,
    autoFillData
  });

  // Log aiSuggestions to see if we're using fallbacks
  console.log('[Canvas] AI Suggestions logic:', {
    usingHeadlineFallback: headlineOptions.length === 0,
    usingPromptFallback: promptOptions.length === 0,
    headlineOptionsLength: headlineOptions.length,
    promptOptionsLength: promptOptions.length
  });

  // UI State
  const [activePanel, setActivePanel] = useState<string | null>(null);
  const [selectedElement, setSelectedElement] = useState<string | null>(null);
  const [currentMode, setCurrentMode] = useState<PosterMode>("creative");
  const [backgroundColor, setBackgroundColor] = useState<BackgroundColor>("white");

  // Hide sidebar when component mounts, show when unmounts
  useEffect(() => {
    setHideSidebar(true);
    return () => setHideSidebar(false);
  }, [setHideSidebar]);

  // Auto-adjust text colors based on background (like in PosterGenerator3D)
  useEffect(() => {
    if (currentMode === "minimal3d") {
      if (backgroundColor === "slate") {
        // Dark background - use light text
        setHeadlineColor("#ffffff");
        setLowerTextColor("#cccccc");
      } else {
        // Light backgrounds - use dark text
        setHeadlineColor("#000000");
        setLowerTextColor("#666666");
      }
    }
  }, [backgroundColor, currentMode]);

  // Auto-regenerate image when mode changes if we already have an image
  useEffect(() => {
    // Only regenerate if:
    // 1. We already have an image (user has generated at least once)
    // 2. We have an image prompt
    // 3. Not currently generating
    if (aiGeneratedImage && imagePrompt && !isGenerating) {
      // Clear the current image to show loading state
      setAiGeneratedImage("");
      // Generate new image with the new mode
      generateImage();
    }
  }, [currentMode]);

  // Poster Generator State (from PosterGenerator3D)
  const [headline, setHeadline] = useState(autoFillData?.headline);
  const [highlightText, setHighlightText] = useState(autoFillData?.highlightText || "");
  const [showHighlight, setShowHighlight] = useState(!!autoFillData?.highlightText);
  const [aiGeneratedImage, setAiGeneratedImage] = useState<string>(autoFillData?.finalImageUrl || "");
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
  const [logoScale, setLogoScale] = useState(2.5); // Will be updated by useEffect
  const [showWrapperOverlay, setShowWrapperOverlay] = useState(true);

  // Canvas and layout
  const [canvasRatio, setCanvasRatio] = useState<AspectRatio>("4:5");
  const [textBehindImage, setTextBehindImage] = useState(false);

  // Position states - Headline positioned directly beneath logo (left alignment)
  const [headlinePosition, setHeadlinePosition] = useState({ x: 20, y: 100 }); // Left-aligned beneath logo
  const [highlightPosition, setHighlightPosition] = useState({ x: 20, y: 140 }); // Below headline, left-aligned
  const [logoPosition, setLogoPosition] = useState({ x: 80, y: 56 }); // Will be updated by useEffect
  const [imageDragOffset, setImageDragOffset] = useState({ x: 0, y: 0 });

  // Lock states
  const [isHeadlineLocked, setIsHeadlineLocked] = useState(false);
  const [isHighlightLocked, setIsHighlightLocked] = useState(false);
  const [isImageLocked, setIsImageLocked] = useState(false);
  const [isLogoLocked, setIsLogoLocked] = useState(false);

  // Track if user has manually positioned elements
  const [isHeadlineManuallyPositioned, setIsHeadlineManuallyPositioned] = useState(false);
  const [isHighlightManuallyPositioned, setIsHighlightManuallyPositioned] = useState(false);

  // Generation states
  const [imagePrompt, setImagePrompt] = useState(autoFillData?.imagePrompt || "");
  const [isGenerating, setIsGenerating] = useState(false);
  const [campaignDescription, setCampaignDescription] = useState(autoFillData?.campaignDescription || "");
  const [isConcepting, setIsConcepting] = useState(false);

  // vault state
  const [sessionImages, setSessionImages] = useState<any[]>([]);
  const [isLoadingSessionImages, setIsLoadingSessionImages] = useState(false);

  // Logo selection state
  const [selectedLogo, setSelectedLogo] = useState<string | null>(null);

  // Gradient overlay state
  const [selectedGradientOverlay, setSelectedGradientOverlay] = useState<string | null>(null);

  // Device pixel ratio for high-DPI displays
  const [devicePixelRatio, setDevicePixelRatio] = useState(1);

  // Detect device pixel ratio for high-DPI optimization
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const dpr = window.devicePixelRatio || 1;
      setDevicePixelRatio(dpr);
      console.log('[Canvas] Device pixel ratio detected:', dpr);
    }
  }, []);

  // Function to get the current logo based on selection or automatic logic
  const getCurrentLogo = () => {
    if (selectedLogo) {
      return selectedLogo;
    }
    // Fallback to automatic selection based on background
    return currentMode === "minimal3d" && backgroundColor === "slate"
      ? "/logo/deriv-white.png"
      : "/logo/deriv-black.png";
  };

  // Function to get the current gradient overlay
  const getCurrentGradientOverlay = () => {
    return selectedGradientOverlay;
  };

  // Update states when autoFillData changes (data loaded async from database)
  useEffect(() => {
    if (autoFillData?.headline && autoFillData.headline !== headline) {
      console.log('[Canvas] Updating headline from autoFillData:', autoFillData.headline);
      setHeadline(autoFillData.headline);
    }
    if (autoFillData?.highlightText !== undefined) {
      console.log('[Canvas] Updating highlightText from autoFillData:', autoFillData.highlightText);
      setHighlightText(autoFillData.highlightText);
      setShowHighlight(!!autoFillData.highlightText);
    }
    if (autoFillData?.imagePrompt && autoFillData.imagePrompt !== imagePrompt) {
      console.log('[Canvas] Updating imagePrompt from autoFillData:', autoFillData.imagePrompt);
      setImagePrompt(autoFillData.imagePrompt);
    }
    if (autoFillData?.finalImageUrl && autoFillData.finalImageUrl !== aiGeneratedImage) {
      console.log('[Canvas] Updating image from autoFillData:', autoFillData.finalImageUrl);
      setAiGeneratedImage(autoFillData.finalImageUrl);
    }
    if (autoFillData?.campaignDescription && autoFillData.campaignDescription !== campaignDescription) {
      console.log('[Canvas] Updating campaign description from autoFillData:', autoFillData.campaignDescription);
      setCampaignDescription(autoFillData.campaignDescription);
    }
  }, [autoFillData]);


  // Auto-generate image when coming from ads workflow (gated by URL flag autogen=1)
  useEffect(() => {
    // Only auto-generate if:
    // 1. Coming from ads workflow
    // 2. Have an image prompt
    // 3. Don't already have an image
    // 4. Not currently generating
    const urlParams = typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : null;
    const autoGenEnabled = urlParams?.get('autogen') === '1';
    if (
      autoGenEnabled &&
      autoFillData?.source === "ads" &&
      imagePrompt &&
      imagePrompt.trim() !== "" &&
      !aiGeneratedImage &&
      !isGenerating
    ) {
      console.log('[Canvas] Auto-generating image with prompt:', imagePrompt);
      // Delay slightly to let the UI settle
      const timer = setTimeout(() => {
        generateImage();
      }, 500);
      return () => clearTimeout(timer);
    }
  }, [imagePrompt]); // Re-run when imagePrompt changes

  // Update logo position and scale when canvas ratio changes
  useEffect(() => {
    const currentCanvasWidth = 400;
    const currentCanvasHeight = (() => {
      switch (canvasRatio) {
        case "1:1": return currentCanvasWidth;
        case "9:16": return Math.round((currentCanvasWidth * 16) / 9);
        case "16:9": return Math.round((currentCanvasWidth * 9) / 16);
        case "4:5":
        default: return Math.round((currentCanvasWidth * 5) / 4);
      }
    })();

    const updatedCanvasDimensions = {
      width: currentCanvasWidth,
      height: currentCanvasHeight,
      ratio: canvasRatio
    };
    const updatedLogoConfig = calculateLogoConfig(updatedCanvasDimensions);
    setLogoPosition(updatedLogoConfig.position);
    setLogoScale(updatedLogoConfig.scale);
  }, [canvasRatio]); // Re-run when canvas ratio changes

  // Creative mode features
  const [selectedWords, setSelectedWords] = useState<{ [key: string]: string }>({});
  const [isSelectingWords, setIsSelectingWords] = useState(false);
  // Define interface for concept-aware headlines
  interface ConceptAwareHeadline {
    text: string;
    reasoning?: string;
    color_strategy?: string;
    concept_alignment?: string;
    visual_integration?: string;
  }

  const [imageAwareHeadlines, setImageAwareHeadlines] = useState<(string | ConceptAwareHeadline)[]>([]);
  const [isGeneratingImageAwareHeadlines, setIsGeneratingImageAwareHeadlines] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState("");
  const [loadingTimeout, setLoadingTimeout] = useState<NodeJS.Timeout | null>(null);

  // Cleanup timeout on unmount
  useEffect(() => {
    return () => {
      if (loadingTimeout) {
        clearTimeout(loadingTimeout);
      }
    };
  }, [loadingTimeout]);

  // Compliance warning
  const [complianceWarning, setComplianceWarning] = useState({
    isOpen: false,
    elementName: "",
    onConfirm: () => { }
  });

  // Render headline with optional colored words
  const renderColoredHeadline = (text: string) => {
    if (!text) return null;
    const words = text.split(" ");
    return words.map((word, idx) => {
      const clean = word.replace(/[.,!?]/g, "");
      const punct = word.match(/[.,!?]/g)?.[0] || "";
      const color = selectedWords[clean.toLowerCase()] || headlineColor;
      return (
        <span key={`${clean}-${idx}`}>
          <span
            className={isSelectingWords ? "cursor-pointer border-b-2 border-blue-400" : "cursor-pointer"}
            style={{ color }}
            onClick={() => {
              if (!isSelectingWords) return;
              setSelectedWords((prev) => {
                const currentColor = prev[clean.toLowerCase()];
                let nextColor: string;
                if (!currentColor) {
                  nextColor = BRAND_COLORS.coral;
                } else if (currentColor === BRAND_COLORS.coral) {
                  nextColor = BRAND_COLORS.slate;
                } else if (currentColor === BRAND_COLORS.slate) {
                  nextColor = BRAND_COLORS.white;
                } else {
                  nextColor = BRAND_COLORS.coral;
                }
                return {
                  ...prev,
                  [clean.toLowerCase()]: nextColor,
                };
              });
            }}
            onDoubleClick={() => {
              setSelectedWords((prev) => {
                const next = { ...prev };
                delete next[clean.toLowerCase()];
                return next;
              });
            }}
          >
            {clean}
          </span>
          {punct}
          {idx < words.length - 1 ? " " : ""}
        </span>
      );
    });
  };

  // Render sub-headline with optional colored words  
  const renderColoredSubHeadline = (text: string) => {
    if (!text) return null;
    const words = text.split(" ");
    return words.map((word, idx) => {
      const clean = word.replace(/[.,!?]/g, "");
      const punct = word.match(/[.,!?]/g)?.[0] || "";
      const color = selectedWords[clean.toLowerCase()] || highlightColor;
      return (
        <span key={`sub-${clean}-${idx}`}>
          <span
            className={isSelectingWords ? "cursor-pointer border-b-2 border-blue-400" : "cursor-pointer"}
            style={{ color }}
            onClick={() => {
              if (!isSelectingWords) return;
              setSelectedWords((prev) => {
                const currentColor = prev[clean.toLowerCase()];
                let nextColor: string;
                if (!currentColor) {
                  nextColor = BRAND_COLORS.coral;
                } else if (currentColor === BRAND_COLORS.coral) {
                  nextColor = BRAND_COLORS.slate;
                } else if (currentColor === BRAND_COLORS.slate) {
                  nextColor = BRAND_COLORS.white;
                } else {
                  nextColor = BRAND_COLORS.coral;
                }
                return {
                  ...prev,
                  [clean.toLowerCase()]: nextColor,
                };
              });
            }}
            onDoubleClick={() => {
              setSelectedWords((prev) => {
                const next = { ...prev };
                delete next[clean.toLowerCase()];
                return next;
              });
            }}
          >
            {clean}
          </span>
          {punct}
          {idx < words.length - 1 ? " " : ""}
        </span>
      );
    });
  };


  // Canvas dimensions
  const canvasWidth = 400;
  const canvasHeight = (() => {
    switch (canvasRatio) {
      case "1:1": return canvasWidth;
      case "9:16": return Math.round((canvasWidth * 16) / 9);
      case "16:9": return Math.round((canvasWidth * 9) / 16);
      case "4:5":
      default: return Math.round((canvasWidth * 5) / 4);
    }
  })();

  // Layout calculations
  const baseWidth = 400;
  const baseHeight = 500;
  const scaleX = canvasWidth / baseWidth;
  const scaleY = canvasHeight / baseHeight;
  const scaleFactor = Math.min(scaleX, scaleY);
  const bottomPx = Math.round(20 * scaleFactor);

  // Debug: Log received data
  console.log("[CanvaStyleCreativeCanvas] Received data:", {
    headlineCount: headlineOptions.length,
    promptCount: promptOptions.length,
    headlineSample: headlineOptions.slice(0, 3).map(h => ({ id: h.id, text: h.text?.substring(0, 50) })),
    promptSample: promptOptions.slice(0, 3).map(p => ({ id: p.id, desc: p.visual_description?.substring(0, 50) }))
  });

  // AI Suggestions from database - SHOW ALL AVAILABLE DATA
  const aiSuggestions = {
    headlines: headlineOptions.map(opt => {
      const text = opt.text || '';
      // Show empty headlines as placeholder text instead of filtering out
      return text.trim().length > 0 && text !== 'AAAAAAAAAAAAAAAAAAAAAAAAAAAAA'
        ? text
        : `[Empty headline ${opt.id}]`;
    }),
    visualDirections: promptOptions.map(opt => {
      const desc = opt.visual_description || '';
      // Show empty descriptions as placeholder text instead of filtering out  
      return desc.trim().length > 0
        ? desc
        : `[Empty description ${opt.id}]`;
    })
  };

  // Debug: Log final AI suggestions
  console.log("[CanvaStyleCreativeCanvas] Final AI suggestions:", {
    headlinesCount: aiSuggestions.headlines.length,
    visualDirectionsCount: aiSuggestions.visualDirections.length,
    headlinesSample: aiSuggestions.headlines.slice(0, 3),
    visualDirectionsSample: aiSuggestions.visualDirections.slice(0, 3)
  });

  // Sidebar tools configuration
  const sidebarTools = [
    { id: "ai", icon: Brain, label: "AI", panel: "ai" },
    { id: "text", icon: Type, label: "Text", panel: "text" },
    { id: "images", icon: ImageIcon, label: "Images", panel: "images" },
    { id: "vault", icon: Archive, label: "Vault", panel: "vault" },
    { id: "logos", icon: FileText, label: "Logos", panel: "logos" },
    { id: "layout", icon: Layout, label: "Layout", panel: "layout" },
    { id: "style", icon: Palette, label: "Style", panel: "style" },
    { id: "gradients", icon: Palette, label: "Gradient Overlays", panel: "gradients" },
  ];

  // Handle compliance warnings
  const handleUnlockRequest = (elementName: string, onConfirm: () => void) => {
    setComplianceWarning({
      isOpen: true,
      elementName,
      onConfirm: () => {
        onConfirm();
        setComplianceWarning({ isOpen: false, elementName: "", onConfirm: () => { } });
      }
    });
  };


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
      throw new Error(`Concept generation failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsConcepting(false);
    }
  };

  // Fetch selected visual description from backend (Supabase-backed)
  const fetchSelectedVisualPrompt = async (): Promise<string | null> => {
    try {
      const params = new URLSearchParams(window.location.search);
      const sessionId = params.get("sessionId") || "default";

      const API_BASE_URL =
        process.env.NEXT_PUBLIC_API_URL || "https://ad-gen-backend.deriv.ai";
      const response = await fetch(
        `${API_BASE_URL}/api/sessions/${sessionId}/visual-prompts`,
      );
      if (!response.ok) {
        return null;
      }
      const data = await response.json();
      const items = data.items || [];
      const selected = items.find((p: any) => p.is_selected === true);
      return selected ? selected.prompt : items.length > 0 ? items[0].prompt : null;
    } catch {
      return null;
    }
  };

  // Fetch all session images for vault
  const fetchSessionImages = async () => {
    setIsLoadingSessionImages(true);
    try {
      const params = new URLSearchParams(window.location.search);
      const sessionId = params.get("sessionId");

      if (!sessionId) {
        console.warn("No sessionId found in URL");
        return;
      }

      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080";
      const response = await fetch(`${API_BASE_URL}/api/get-generated-images/${sessionId}`);

      if (!response.ok) {
        throw new Error("Failed to fetch session images");
      }

      const data = await response.json();
      console.log("✅ Fetched session images:", data);

      if (data.success && data.variants) {
        // Transform the data to a flat array of images with their metadata
        const allImages = data.variants.flatMap((variant: any) =>
          variant.images
            .filter((img: any) => {
              // Filter out non-compliant images
              const complianceStatus = img.compliance?.status || img.compliance_status;
              const isCompliant = complianceStatus === 'COMPLIANT' || complianceStatus === 'compliant' || !complianceStatus;

              if (!isCompliant) {
                console.log(`🚫 Filtering out non-compliant image: ${img.headline || 'Unknown'} (Status: ${complianceStatus})`);
                return false;
              }
              return true;
            })
            .map((img: any, index: number) => ({
              id: `img-${variant.variant_id || index}-${Math.random().toString(36).substr(2, 9)}`,
              variant_id: img.variant_id || index,
              variant_name: variant.strategy_name || variant.variant_type?.replace("_", " ").replace(/\b\w/g, (l: string) => l.toUpperCase()) || "Generated",
              headline: img.headline || "Generated Headline",
              subheadline: img.subheadline_text || undefined,
              image_url: img.image_url || "",
              image_base64: img.image_base64 || undefined,
              visual_description: img.visual_description || "",
              cognitive_hook: img.cognitive_hook || "",
              emotional_lever: img.emotional_lever || "",
              creative_method: img.creative_method || "AI Generated",
              character_count: img.character_count || 0,
              image_generated: true,
              compliance: img.compliance || undefined
            }))
        );

        setSessionImages(allImages);
        console.log("✅ Session images loaded (compliant only):", allImages.length);
      }
    } catch (error) {
      console.error("❌ Error fetching session images:", error);
    } finally {
      setIsLoadingSessionImages(false);
    }
  };

  // Load session images when component mounts
  useEffect(() => {
    fetchSessionImages();
  }, []); // Run once on mount

  const generateImage = async () => {
    if (!imagePrompt.trim()) {
      alert("Please enter an image prompt");
      return;
    }

    setIsGenerating(true);
    try {
      // Use frontend API for proper 3D prompts and mode handling
      const resp = await fetch(`/api/generate-image`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt: imagePrompt,
          mode: currentMode === "minimal3d" ? "3d" : currentMode, // Map minimal3d to 3d
          backgroundColor: backgroundColor, // Pass background for 3D mode
        }),
      });

      if (!resp.ok) {
        const errorText = await resp.text();
        throw new Error(`API error ${resp.status}: ${errorText}`);
      }

      const result = await resp.json();

      // Handle different response formats (frontend API vs backend API)
      const base64Data = result.base64 || result.image_base64;

      if (!base64Data) {
        throw new Error(result.error || 'No image data received from server');
      }

      // Convert base64 to blob URL for display
      const fullBlob = await (
        await fetch(`data:image/png;base64,${base64Data}`)
      ).blob();

      if (currentMode === "minimal3d") {
        // Remove background for 3D mode
        try {
          const transparentBlob = await removeBackground(fullBlob);
          if (transparentBlob && typeof transparentBlob === 'object') {
            const url = URL.createObjectURL(transparentBlob);
            setAiGeneratedImage(url);
            // Reset image position to center for new generated image
            setImageDragOffset({ x: 0, y: 0 });
          } else {
            // Fallback to original image if background removal fails
            const url = URL.createObjectURL(fullBlob);
            setAiGeneratedImage(url);
            // Reset image position to center for new generated image
            setImageDragOffset({ x: 0, y: 0 });
          }
        } catch (bgRemovalError) {
          console.warn('Background removal failed, using original image:', bgRemovalError);
          // Fallback to original image
          const url = URL.createObjectURL(fullBlob);
          setAiGeneratedImage(url);
          // Reset image position to center for new generated image
          setImageDragOffset({ x: 0, y: 0 });
        }
      } else {
        // Use image as-is for creative mode
        if (fullBlob && typeof fullBlob === 'object') {
          const url = URL.createObjectURL(fullBlob);
          setAiGeneratedImage(url);
          // Reset image position to center for new generated image
          setImageDragOffset({ x: 0, y: 0 });
        } else {
          throw new Error('Invalid blob object received');
        }
      }

      console.log('✅ Image generated successfully');

    } catch (error) {
      console.error('❌ Image generation failed:', error);
      alert(`Image generation failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsGenerating(false);
    }
  };


  const generateImageAwareHeadlines = async () => {
    try {
      // Set loading state
      setIsGeneratingImageAwareHeadlines(true);
      setLoadingMessage("We are analyzing your image");

      // Get session ID from URL parameters
      const params = new URLSearchParams(window.location.search);
      const sessionId = params.get("sessionId");

      if (!sessionId) {
        throw new Error("Session ID not found - please ensure you're in a valid campaign session");
      }

      // Check if we have an image to analyze
      if (!aiGeneratedImage) {
        throw new Error("No image available for analysis - please generate an image first");
      }

      // Convert image URL to base64
      let imageBase64 = "";
      try {
        const response = await fetch(aiGeneratedImage);
        const blob = await response.blob();
        const arrayBuffer = await blob.arrayBuffer();
        const uint8Array = new Uint8Array(arrayBuffer);
        const binaryString = uint8Array.reduce((acc, byte) => acc + String.fromCharCode(byte), '');
        imageBase64 = btoa(binaryString);
      } catch (imageError) {
        throw new Error(`Failed to process image: ${imageError instanceof Error ? imageError.message : 'Unknown error'}`);
      }

      // Set timeout to change message after 6 seconds
      const timeout = setTimeout(() => {
        setLoadingMessage("We are crafting your headlines");
      }, 6000);
      setLoadingTimeout(timeout);

      const resp = await fetch("/api/generate-image-aware-headlines", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          imageBase64: imageBase64,
          sessionId: sessionId,
          brandTone: "professional" // Default brand tone, could be made configurable
        }),
      });

      if (resp.ok) {
        const data = await resp.json();
        setImageAwareHeadlines(data.headlines || []);

        // Log concept information if available
        if (data.concept_used) {
          console.log("✅ Concept-aware headlines generated using:", data.concept_used);
        }
      } else {
        const errorData = await resp.json();
        throw new Error(`Image-aware headlines request failed: ${errorData.error || 'Unknown error'}`);
      }
    } catch (error) {
      throw new Error(`Image-aware headline generation failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      // Clear timeout and loading state
      if (loadingTimeout) {
        clearTimeout(loadingTimeout);
        setLoadingTimeout(null);
      }
      setIsGeneratingImageAwareHeadlines(false);
      setLoadingMessage("");
    }
  };


  // Download function
  const downloadPoster = async () => {
    if (!posterRef.current) {
      alert("Canvas not found. Please try again.");
      return;
    }

    try {
      console.log("Starting poster download...");

      // Wait for all images to load
      const node = posterRef.current;
      if (!node) {
        throw new Error("Canvas element not found");
      }

      // Ensure we have content to download
      if (!headline && !aiGeneratedImage) {
        alert("Please add some content (headline or image) before downloading.");
        return;
      }

      // Wait for all images to load
      await new Promise((resolve) => setTimeout(resolve, 500));

      const images = Array.from(node.querySelectorAll("img"));
      console.log(`Found ${images.length} images to wait for...`);

      for (const img of images) {
        if (!img.complete) {
          await new Promise((resolve) => {
            img.onload = resolve;
            img.onerror = resolve;
          });
        }
        if (img.decode) {
          try {
            await img.decode();
          } catch (_err) { }
        }
      }

      // Wait for fonts to be ready
      if ("fonts" in document && (document as any).fonts?.ready) {
        try {
          await (document as any).fonts.ready;
        } catch (_err) { }
      }

      console.log("All resources loaded, capturing canvas...");

      // Import html2canvas dynamically
      const html2canvas = (await import("html2canvas")).default;
      if (!html2canvas || typeof html2canvas !== 'function') {
        throw new Error("Failed to load html2canvas library");
      }

      // Use reasonable DPR for good quality without performance issues
      const dpr = Math.max(window.devicePixelRatio || 1, 2);

      // Create a temporary clone to fix CSS issues
      if (!node) {
        throw new Error("Canvas node is null");
      }
      const clonedNode = node.cloneNode(true) as HTMLElement;
      if (!clonedNode) {
        throw new Error("Failed to clone canvas node");
      }

      // Fix CSS color functions that html2canvas doesn't support
      const fixColorFunctions = (element: HTMLElement) => {
        const walker = document.createTreeWalker(
          element,
          NodeFilter.SHOW_ELEMENT,
          null
        );

        const elements: HTMLElement[] = [element];
        let currentNode;
        while (currentNode = walker.nextNode()) {
          elements.push(currentNode as HTMLElement);
        }

        elements.forEach((el) => {
          const computedStyle = window.getComputedStyle(el);

          // Fix any CSS color() functions by converting to computed values
          ['color', 'backgroundColor', 'borderColor', 'fill', 'stroke'].forEach(prop => {
            const value = computedStyle.getPropertyValue(prop);
            if (value && (value.includes('color(') || value.includes('oklch(') || value.includes('oklab('))) {
              try {
                // Get the computed color value
                const computedColor = computedStyle.getPropertyValue(prop);
                if (computedColor && computedColor !== value) {
                  el.style.setProperty(prop, computedColor, 'important');
                }
              } catch (e) {
                // Fallback to safe colors
                if (prop === 'color') el.style.setProperty(prop, '#000000', 'important');
                if (prop === 'backgroundColor') el.style.setProperty(prop, '#ffffff', 'important');
              }
            }
          });

          // Remove any CSS custom properties that might cause issues
          const style = el.style;
          for (let i = style.length - 1; i >= 0; i--) {
            const prop = style[i];
            if (prop.startsWith('--')) {
              style.removeProperty(prop);
            }
          }
        });
      };

      // Apply fixes to the cloned node
      fixColorFunctions(clonedNode);

      // Temporarily add the cloned node to the document for html2canvas
      clonedNode.style.position = 'absolute';
      clonedNode.style.left = '-9999px';
      clonedNode.style.top = '-9999px';
      document.body.appendChild(clonedNode);

      try {
        // Validate cloned node dimensions
        if (!clonedNode.offsetWidth || !clonedNode.offsetHeight) {
          throw new Error("Canvas has invalid dimensions");
        }

        const canvas = await html2canvas(clonedNode, {
          scale: Math.min(Math.max(devicePixelRatio, 2), 6), // Increased max scale for better quality
          useCORS: true,
          allowTaint: true,
          foreignObjectRendering: false,
          imageTimeout: 20000, // Increased timeout for higher quality rendering
          removeContainer: true,
          backgroundColor: currentMode === "minimal3d" && backgroundColor === "slate" ? "#181C25" : "#ffffff",
          scrollX: 0,
          scrollY: 0,
          width: clonedNode.offsetWidth,
          height: clonedNode.offsetHeight,
          logging: false,
          ignoreElements: (element) => {
            try {
              // Ignore elements that might cause issues
              const htmlElement = element as HTMLElement;
              return element.classList?.contains('opacity-0') ||
                htmlElement.style?.opacity === '0' ||
                htmlElement.style?.display === 'none';
            } catch (err) {
              console.warn("Error checking element visibility:", err);
              return false;
            }
          },
          onclone: (clonedDoc) => {
            try {
              // Additional cleanup on the cloned document
              const clonedElements = clonedDoc.querySelectorAll('*');
              clonedElements.forEach((el: any) => {
                try {
                  // Remove any problematic CSS properties
                  if (el && el.style) {
                    // Remove CSS custom properties
                    for (let i = el.style.length - 1; i >= 0; i--) {
                      try {
                        const prop = el.style[i];
                        if (prop && (prop.startsWith('--') ||
                          el.style.getPropertyValue(prop).includes('color(') ||
                          el.style.getPropertyValue(prop).includes('oklch(') ||
                          el.style.getPropertyValue(prop).includes('oklab('))) {
                          el.style.removeProperty(prop);
                        }
                      } catch (propErr) {
                        console.warn("Error removing CSS property:", propErr);
                      }
                    }
                  }

                  // Fix logo images specifically
                  if (el.tagName === 'IMG' && el.alt === 'Company Logo') {
                    // Ensure logo has proper rendering properties for high-DPI
                    el.style.imageRendering = 'auto';
                    el.style.objectFit = 'contain';
                    el.style.objectPosition = 'center';



                    // Fix logo scaling for export - normalize dimensions to match canvas display
                    const currentMaxWidth = el.style.maxWidth;
                    const currentMaxHeight = el.style.maxHeight;
                    const currentTransform = el.style.transform;



                    // If the element has DPI scaling applied, normalize it for export
                    if (currentMaxWidth && currentMaxHeight && currentTransform) {
                      // Extract the scale factor from the transform
                      const scaleMatch = currentTransform.match(/scale\(([^)]+)\)/);
                      if (scaleMatch) {
                        const scaleFactor = parseFloat(scaleMatch[1]);
                        // Apply the inverse scale to the dimensions to maintain visual size
                        const baseWidth = parseFloat(currentMaxWidth) * scaleFactor;
                        const baseHeight = parseFloat(currentMaxHeight) * scaleFactor;
                        el.style.maxWidth = `${baseWidth}px`;
                        el.style.maxHeight = `${baseHeight}px`;
                        el.style.width = 'auto';
                        el.style.height = 'auto';
                      }
                    }


                    // Remove DPI scaling transform for export
                    el.style.transform = 'translateZ(0)';
                    el.style.transformOrigin = 'top left';
                    el.style.backfaceVisibility = 'hidden';
                    el.style.perspective = '1000px';
                    el.style.willChange = 'transform';



                    // Handle incomplete images without making them invisible
                    if (!el.complete) {
                      // Either skip processing or wait for load
                      console.warn('Logo image not fully loaded during canvas capture');
                      // Don't set opacity to 0 as it will make logo invisible in export
                    }
                  }
                } catch (elErr) {
                  console.warn("Error processing element in onclone:", elErr);
                }
              });
            } catch (cloneErr) {
              console.warn("Error in onclone callback:", cloneErr);
            }
          }
        });

        // Validate canvas result
        if (!canvas || typeof canvas.toDataURL !== 'function') {
          throw new Error("Invalid canvas object returned from html2canvas");
        }

        console.log("Canvas captured successfully, creating download...");

        // Check if canvas is blank - with proper error handling
        let isBlank = false;
        try {
          const ctx = canvas.getContext("2d");
          if (ctx && canvas.width > 0 && canvas.height > 0) {
            const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
            if (imageData && imageData.data && imageData.data.length > 0) {
              isBlank = imageData.data.every(
                (pixel, index) => (index % 4 === 3 ? pixel === 255 : pixel === 255)
              );
            }
          }
        } catch (err) {
          console.warn("Could not check if canvas is blank:", err);
          // Continue with download even if blank check fails
        }

        if (isBlank) {
          throw new Error("Canvas appears to be blank. This might be due to CORS issues with images.");
        }

        // Create and trigger download with maximum quality
        // For PNG, quality parameter is ignored, but we ensure no compression
        const dataURL = canvas.toDataURL("image/png");

        // Validate dataURL
        if (!dataURL || dataURL === "data:," || dataURL.length < 100) {
          throw new Error("Failed to generate image data. Please try again.");
        }

        const link = document.createElement("a");
        if (!link) {
          throw new Error("Failed to create download link");
        }

        link.download = `deriv-ad-${Date.now()}.png`;
        link.href = dataURL;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        console.log("Download completed successfully!");
        alert("Ad exported successfully!");

      } finally {
        // Clean up the temporary cloned node
        try {
          if (clonedNode && clonedNode.parentNode) {
            document.body.removeChild(clonedNode);
          }
        } catch (cleanupErr) {
          console.warn("Error cleaning up cloned node:", cleanupErr);
        }
      }

    } catch (error) {
      console.error("Export failed:", error);

      // Provide more specific error messages
      let errorMessage = "Unknown error";
      if (error instanceof Error) {
        if (error.message.includes("color")) {
          errorMessage = "CSS color compatibility issue. Please try again.";
        } else if (error.message.includes("CORS")) {
          errorMessage = "Image loading issue. Please ensure all images are properly loaded.";
        } else if (error.message.includes("Canvas element not found")) {
          errorMessage = "Canvas not ready. Please wait a moment and try again.";
        } else if (error.message.includes("Failed to generate image data")) {
          errorMessage = "Image generation failed. Please try again.";
        } else if (error.message.includes("blank")) {
          errorMessage = "Canvas appears blank. Please ensure content is visible and try again.";
        } else {
          errorMessage = error.message;
        }
      }

      alert(`Export failed: ${errorMessage}`);
    }
  };


  // Mouse event handlers for dragging
  const onHeadlineMouseDown = (e: React.MouseEvent) => {
    // If locked, don't allow dragging at all
    if (isHeadlineLocked) {
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    e.preventDefault();
    const startMouse = { x: e.clientX, y: e.clientY };
    const startPos = { ...headlinePosition };

    // Mark as manually positioned when user starts dragging
    setIsHeadlineManuallyPositioned(true);

    const onMove = (ev: MouseEvent) => {
      const dx = ev.clientX - startMouse.x;
      const dy = ev.clientY - startMouse.y;
      setHeadlinePosition({ x: startPos.x + dx, y: startPos.y + dy });
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const onHighlightMouseDown = (e: React.MouseEvent) => {
    // If locked, don't allow dragging at all
    if (isHighlightLocked) {
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    e.preventDefault();
    const startMouse = { x: e.clientX, y: e.clientY };
    const startPos = { ...highlightPosition };

    // Mark as manually positioned when user starts dragging
    setIsHighlightManuallyPositioned(true);

    const onMove = (ev: MouseEvent) => {
      const dx = ev.clientX - startMouse.x;
      const dy = ev.clientY - startMouse.y;
      setHighlightPosition({ x: startPos.x + dx, y: startPos.y + dy });
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const onImageMouseDown = (e: React.MouseEvent) => {
    if (!aiGeneratedImage) return;
    // If locked, don't allow dragging at all
    if (isImageLocked) {
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    e.preventDefault();
    const startMouse = { x: e.clientX, y: e.clientY };
    const startPos = { ...imageDragOffset };
    const onMove = (ev: MouseEvent) => {
      const dx = ev.clientX - startMouse.x;
      const dy = ev.clientY - startMouse.y;
      setImageDragOffset({ x: startPos.x + dx, y: startPos.y + dy });
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  const onLogoMouseDown = (e: React.MouseEvent) => {
    // If locked, don't allow dragging at all
    if (isLogoLocked) {
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    e.preventDefault();
    const startMouse = { x: e.clientX, y: e.clientY };
    const startPos = { ...logoPosition };
    const onMove = (ev: MouseEvent) => {
      const dx = ev.clientX - startMouse.x;
      const dy = ev.clientY - startMouse.y;
      setLogoPosition({ x: startPos.x + dx, y: startPos.y + dy });
    };
    const onUp = () => {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    };
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
  };

  // Panel content renderer
  const renderPanel = () => {
    if (!activePanel) return null;

    const panelContent = {
      ai: (
        <div className="space-y-4">
          {/* Data Status Panel - Show what's loaded from ads workflow */}
          {autoFillData && (
            <div className="p-3 bg-gradient-to-r from-green-50 to-emerald-50 rounded-lg border border-green-300">
              <h4 className="font-medium text-gray-800 text-sm mb-2 flex items-center">
                <CheckCircle2 className="w-4 h-4 mr-2 text-green-600" />
                Loaded from Ads Workflow
              </h4>
              <div className="space-y-2 text-xs text-gray-600">
                {headline && (
                  <div className="p-2 bg-white rounded border border-green-200">
                    <span className="font-semibold">Headline:</span> {headline}
                  </div>
                )}
                {imagePrompt && (
                  <div className="p-2 bg-white rounded border border-green-200">
                    <span className="font-semibold">Image Description:</span> {imagePrompt.substring(0, 100)}
                    {imagePrompt.length > 100 && '...'}
                  </div>
                )}
                {campaignDescription && (
                  <div className="p-2 bg-white rounded border border-green-200">
                    <span className="font-semibold">Campaign:</span> {campaignDescription.substring(0, 100)}
                    {campaignDescription.length > 100 && '...'}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* No Data Loaded Message */}
          {!autoFillData && (
            <div className="p-3 bg-gradient-to-r from-yellow-50 to-amber-50 rounded-lg border border-yellow-300">
              <h4 className="font-medium text-gray-800 text-sm mb-2 flex items-center">
                <AlertTriangle className="w-4 h-4 mr-2 text-yellow-600" />
                No Data Loaded
              </h4>
              <p className="text-xs text-gray-600 mb-2">
                No headline or image description data was found. You can either:
              </p>
              <ul className="text-xs text-gray-600 list-disc list-inside space-y-1">
                <li>Manually enter your content in the Text and Images panels</li>
                <li>Generate content using AI by clicking the buttons below</li>
                <li>Return to the ads workflow to select headlines and descriptions</li>
              </ul>
            </div>
          )}

          <div className="space-y-2">
            <h3 className="font-semibold text-gray-800">Quick Actions</h3>
            <div className="space-y-1">
              <Button
                variant="outline"
                className="w-full justify-start h-8 text-sm bg-white text-black border border-gray-800 hover:bg-gray-200 font-semibold rounded-lg"
                onClick={generateConcept}
                disabled={isConcepting}
              >
                {isConcepting ? (
                  <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4 mr-2" />
                )}
                {isConcepting ? 'Generating...' : 'Generate Poster with AI'}
              </Button>
              <Button
                variant="outline"
                className="w-full justify-start h-8 text-sm bg-white text-black border border-gray-800 hover:bg-gray-200 font-semibold rounded-lg"
                onClick={() => generateImage()}
                disabled={isGenerating}
              >
                <ImageIcon className="w-4 h-4 mr-2" />
                {isGenerating ? 'Generating...' : 'Generate Image'}
              </Button>
            </div>
          </div>

          <div className="space-y-2">
            <h3 className="font-semibold text-gray-800">AI Suggestions</h3>
            <div className="space-y-2">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <Label className="text-xs font-semibold text-gray-700">
                    Headlines {aiSuggestions.headlines.length > 0 && `(${aiSuggestions.headlines.length})`}
                  </Label>
                  {headlineOptions.some(opt => opt.is_selected) && (
                    <span className="text-xs text-green-600">✓ Selected</span>
                  )}
                </div>
                <div className="space-y-1 max-h-48 overflow-y-auto">
                  {aiSuggestions.headlines.map((suggestion, i) => {
                    const isCurrentlyActive = suggestion === headline;
                    const isSelectedInDB = headlineOptions[i]?.is_selected;
                    return (
                      <Button
                        key={i}
                        variant={isCurrentlyActive ? "default" : "outline"}
                        className={cn(
                          "w-full justify-start text-xs h-auto py-1 px-2 rounded-lg",
                          isCurrentlyActive
                            ? "bg-gray-800 text-white hover:bg-gray-700"
                            : "bg-white text-black border border-gray-800 hover:bg-gray-200 font-medium",
                          isSelectedInDB && !isCurrentlyActive && "border-green-600"
                        )}
                        onClick={() => setHeadline(suggestion)}
                      >
                        <Edit3 className="w-3 h-3 mr-2 flex-shrink-0" />
                        {isSelectedInDB && <span className="text-green-600 mr-1">★</span>}
                        <span className="text-left truncate">{suggestion}</span>
                      </Button>
                    );
                  })}
                  {aiSuggestions.headlines.length === 0 && (
                    <p className="text-xs text-gray-500 p-2">No headlines available</p>
                  )}
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <Label className="text-xs font-semibold text-gray-700">
                    Visual Directions {aiSuggestions.visualDirections.length > 0 && `(${aiSuggestions.visualDirections.length})`}
                  </Label>
                  {promptOptions.some(opt => opt.is_selected) && (
                    <span className="text-xs text-green-600">✓ Selected</span>
                  )}
                </div>
                <div className="space-y-1 max-h-48 overflow-y-auto">
                  {aiSuggestions.visualDirections.map((direction, i) => {
                    const isCurrentlyActive = direction === imagePrompt;
                    const isSelectedInDB = promptOptions[i]?.is_selected;
                    return (
                      <Button
                        key={i}
                        variant={isCurrentlyActive ? "default" : "outline"}
                        className={cn(
                          "w-full justify-start text-xs h-auto p-2 rounded-lg",
                          isCurrentlyActive
                            ? "bg-gray-800 text-white hover:bg-gray-700"
                            : "bg-white text-black border border-gray-800 hover:bg-gray-200 font-medium",
                          isSelectedInDB && !isCurrentlyActive && "border-green-600"
                        )}
                        onClick={() => setImagePrompt(direction)}
                      >
                        <ImageIcon className="w-3 h-3 mr-2 flex-shrink-0" />
                        {isSelectedInDB && <span className="text-green-600 mr-1">★</span>}
                        <span className="text-left line-clamp-2">
                          {direction.length > 80 ? `${direction.substring(0, 80)}...` : direction}
                        </span>
                      </Button>
                    );
                  })}
                  {aiSuggestions.visualDirections.length === 0 && (
                    <p className="text-xs text-gray-500 p-2">No visual directions available</p>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Creative mode specific features */}
          {currentMode === "creative" && (
            <>
              <div className="space-y-2">
                <h3 className="font-semibold text-gray-800">Creative Tools</h3>
                <div className="space-y-2">
                  <Button
                    variant="outline"
                    className="w-full justify-start text-xs h-7 bg-white text-black border border-gray-800 hover:bg-gray-200 font-medium rounded-lg"
                    onClick={generateImageAwareHeadlines}
                    disabled={isGeneratingImageAwareHeadlines}
                  >
                    {isGeneratingImageAwareHeadlines ? (
                      <RefreshCw className="w-3 h-3 mr-2 animate-spin" />
                    ) : (
                      <Eye className="w-3 h-3 mr-2" />
                    )}
                    Generate Image-Aware Headlines
                  </Button>

                  {/* Loading Message */}
                  {isGeneratingImageAwareHeadlines && (
                    <div className="mt-2 px-3 py-2 text-xs font-medium text-center">
                      <span className="bg-gradient-to-r from-purple-500 via-pink-500 to-red-500 bg-clip-text text-transparent">
                        {loadingMessage}
                        <span className="inline-flex ml-1 space-x-1">
                          <span className="animate-bounce text-purple-500" style={{ animationDelay: '0ms' }}>.</span>
                          <span className="animate-bounce text-pink-500" style={{ animationDelay: '150ms' }}>.</span>
                          <span className="animate-bounce text-red-500" style={{ animationDelay: '300ms' }}>.</span>
                        </span>
                      </span>
                    </div>
                  )}
                </div>
              </div>


              {/* Image-Aware Headlines Display */}
              {imageAwareHeadlines.length > 0 && (
                <div className="space-y-2">
                  <Label className="text-xs font-semibold text-gray-700">Image-Aware Headlines</Label>
                  <div className="space-y-1">
                    {imageAwareHeadlines.map((headline, i) => {
                      const headlineText = typeof headline === 'string' ? headline : headline.text;
                      const headlineObj = typeof headline === 'object' ? headline : null;
                      const hasAnalysis = headlineObj && (headlineObj.concept_alignment || headlineObj.visual_integration);

                      return (
                        <div key={i} className="flex items-center gap-1">
                          <Button
                            variant="outline"
                            className="flex-1 justify-start text-xs h-7 bg-white text-black border border-gray-800 hover:bg-gray-200 font-medium rounded-lg"
                            onClick={() => setHeadline(headlineText)}
                          >
                            <Edit3 className="w-3 h-3 mr-2" />
                            {headlineText}
                          </Button>
                          {/* Info icon with hover tooltip */}
                          {hasAnalysis && (
                            <TooltipProvider>
                              <Tooltip>
                                <TooltipTrigger asChild>
                                  <Button
                                    variant="ghost"
                                    size="sm"
                                    className="h-7 w-7 p-0 hover:bg-gray-100"
                                  >
                                    <Info className="w-3 h-3 text-gray-500" />
                                  </Button>
                                </TooltipTrigger>
                                <TooltipContent side="left" className="max-w-xs">
                                  <div className="space-y-2 text-xs">
                                    {headlineObj.concept_alignment && (
                                      <div>
                                        <div className="font-semibold text-blue-600 mb-1">Concept:</div>
                                        <div>{headlineObj.concept_alignment}</div>
                                      </div>
                                    )}
                                    {headlineObj.visual_integration && (
                                      <div>
                                        <div className="font-semibold text-green-600 mb-1">Visual:</div>
                                        <div>{headlineObj.visual_integration}</div>
                                      </div>
                                    )}
                                  </div>
                                </TooltipContent>
                              </Tooltip>
                            </TooltipProvider>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

            </>
          )}
        </div>
      ),
      text: (
        <div className="space-y-4">
          <div className="space-y-3">
            <div>
              <div className="flex items-center justify-between mb-2">
                <Label className="text-sm font-semibold text-gray-800">Headline</Label>
                <LockIcon
                  isLocked={isHeadlineLocked}
                  onClick={() => {
                    if (isHeadlineLocked) {
                      // If locked, show warning before unlocking
                      handleUnlockRequest("headline editing", () => setIsHeadlineLocked(false));
                    } else {
                      // If unlocked, just lock it
                      setIsHeadlineLocked(true);
                    }
                  }}
                />
              </div>
              <Textarea
                value={headline}
                onChange={(e) => setHeadline(e.target.value)}
                placeholder="Enter your main headline..."
                className="min-h-[60px] text-sm border border-gray-600 bg-white text-black"
                disabled={isHeadlineLocked}
              />
              <div className="flex items-center gap-2 mt-2">
                {/* Brand Color Selection for Headline */}
                <div className="flex gap-1 items-center">
                  <span className="text-xs text-gray-600 mr-1">Color:</span>
                  <ToggleGroup
                    type="single"
                    value={headlineColor}
                    onValueChange={(value) => value && setHeadlineColor(value)}
                    disabled={isHeadlineLocked}
                    className="gap-1"
                  >
                    <ToggleGroupItem
                      value={BRAND_COLORS.coral}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.coral, color: 'white' }}
                    >
                      C
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.slate}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.slate, color: 'white' }}
                    >
                      S
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.white}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.white, color: 'black' }}
                    >
                      W
                    </ToggleGroupItem>
                  </ToggleGroup>
                </div>
                <Input
                  type="number"
                  value={headlineFontSize}
                  onChange={(e) => setHeadlineFontSize(Number(e.target.value))}
                  className="w-16 h-8 border border-gray-600 bg-white text-black"
                  min="12"
                  max="72"
                  disabled={isHeadlineLocked}
                />
              </div>

              {/* Word Selection Controls */}
              <div className="flex items-center gap-2 mt-2 mb-1">
                <InteractiveHoverButton
                  onClick={() => setIsSelectingWords(!isSelectingWords)}
                  disabled={isHeadlineLocked}
                  className="text-xs border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium"
                >
                  {isSelectingWords ? "Exit Word Selection" : "Select Words to Color"}
                </InteractiveHoverButton>
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <Label className="text-sm font-semibold text-gray-800">Sub-Headline</Label>
                <LockIcon
                  isLocked={isHighlightLocked}
                  onClick={() => {
                    if (isHighlightLocked) {
                      // If locked, show warning before unlocking
                      handleUnlockRequest("highlight editing", () => setIsHighlightLocked(false));
                    } else {
                      // If unlocked, just lock it
                      setIsHighlightLocked(true);
                    }
                  }}
                />
              </div>
              <Textarea
                value={highlightText}
                onChange={(e) => setHighlightText(e.target.value)}
                placeholder="Sub-headline text"
                className="text-sm border border-gray-600 bg-white text-black min-h-[60px]"
                disabled={isHighlightLocked}
              />
              <div className="flex items-center gap-2 mt-2">
                {/* Brand Color Selection for Sub-Headline */}
                <div className="flex gap-1 items-center">
                  <span className="text-xs text-gray-600 mr-1">Color:</span>
                  <ToggleGroup
                    type="single"
                    value={highlightColor}
                    onValueChange={(value) => value && setHighlightColor(value)}
                    disabled={isHighlightLocked}
                    className="gap-1"
                  >
                    <ToggleGroupItem
                      value={BRAND_COLORS.coral}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.coral, color: 'white' }}
                    >
                      C
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.slate}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.slate, color: 'white' }}
                    >
                      S
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.white}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.white, color: 'black' }}
                    >
                      W
                    </ToggleGroupItem>
                  </ToggleGroup>
                </div>
                <Input
                  type="number"
                  value={highlightFontSize}
                  onChange={(e) => setHighlightFontSize(Number(e.target.value))}
                  className="w-16 h-8 border border-gray-600 bg-white text-black"
                  min="12"
                  max="72"
                  disabled={isHighlightLocked}
                />
              </div>
            </div>

            <div>
              <Label className="text-sm mb-2 block font-semibold text-gray-800">Disclaimer Text</Label>
              <Input
                value={lowerText}
                onChange={(e) => setLowerText(e.target.value)}
                placeholder="Enter body text or disclaimer..."
                className="text-sm border border-gray-600 bg-white text-black"
              />
              <div className="flex items-center gap-2 mt-2">
                {/* Brand Color Selection for Lower Text */}
                <div className="flex gap-1 items-center">
                  <span className="text-xs text-gray-600 mr-1">Color:</span>
                  <ToggleGroup
                    type="single"
                    value={lowerTextColor}
                    onValueChange={(value) => value && setLowerTextColor(value)}
                    className="gap-1"
                  >
                    <ToggleGroupItem
                      value={BRAND_COLORS.coral}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.coral, color: 'white' }}
                    >
                      C
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.slate}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.slate, color: 'white' }}
                    >
                      S
                    </ToggleGroupItem>
                    <ToggleGroupItem
                      value={BRAND_COLORS.white}
                      className="w-8 h-8 p-0 border border-gray-600 rounded-lg"
                      style={{ backgroundColor: BRAND_COLORS.white, color: 'black' }}
                    >
                      W
                    </ToggleGroupItem>
                  </ToggleGroup>
                </div>
                <Input
                  type="number"
                  value={lowerTextFontSize}
                  onChange={(e) => setLowerTextFontSize(Number(e.target.value))}
                  className="w-16 h-8 border border-gray-600 bg-white text-black"
                  min="8"
                  max="24"
                />
              </div>
            </div>
          </div>
        </div>
      ),
      images: (
        <div className="space-y-4">
          <div className="space-y-3">
            <div>
              <div className="flex items-center justify-between mb-2">
                <Label className="text-sm font-semibold text-gray-800">AI Image Brief</Label>
                <LockIcon
                  isLocked={isImageLocked}
                  onClick={() => {
                    if (isImageLocked) {
                      // If locked, show warning before unlocking
                      handleUnlockRequest("image generation", () => setIsImageLocked(false));
                    } else {
                      // If unlocked, just lock it
                      setIsImageLocked(true);
                    }
                  }}
                />
              </div>
              <Textarea
                value={imagePrompt}
                onChange={(e) => setImagePrompt(e.target.value)}
                placeholder="Describe the image..."
                className="min-h-[60px] text-sm border border-gray-600 bg-white text-black"
                disabled={isImageLocked}
              />
              <Button
                onClick={() => generateImage()}
                size="sm"
                className="w-full mt-2 bg-black text-white hover:bg-gray-800 font-semibold rounded-lg"
                disabled={isGenerating || isImageLocked}
              >
                {isGenerating ? "Generating..." : "Generate Image"}
              </Button>
            </div>

            {/* Background Controls - Different for each mode */}
            {currentMode === "minimal3d" && (
              <div>
                <Label className="text-sm mb-2 block font-semibold text-gray-800">3D Controls</Label>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Label className="text-xs font-medium text-gray-700">Background:</Label>
                    <Select value={backgroundColor} onValueChange={(v) => setBackgroundColor(v as BackgroundColor)}>
                      <SelectTrigger className="w-20 h-8 border border-gray-600 bg-white text-black">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="white">White</SelectItem>
                        <SelectItem value="slate">Slate</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="flex items-center gap-2">
                    <Label className="text-xs font-medium text-gray-700">Scale:</Label>
                    <Input
                      type="number"
                      value={iconScale}
                      onChange={(e) => setIconScale(parseFloat(e.target.value) || 0)}
                      className="w-20 h-8 border border-gray-600 bg-white text-black"
                      min="0.5"
                      max="4"
                      step="0.1"
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <Label className="text-xs font-medium text-gray-700">Offset Y:</Label>
                    <Input
                      type="number"
                      value={iconOffsetY}
                      onChange={(e) => setIconOffsetY(parseFloat(e.target.value) || 0)}
                      className="w-20 h-8 border border-gray-600 bg-white text-black"
                      min="-400"
                      max="400"
                      step="1"
                    />
                  </div>
                </div>
              </div>
            )}

            {currentMode === "creative" && (
              <div>
                <Label className="text-sm mb-2 block font-semibold text-gray-800">Background Controls</Label>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Label className="text-xs font-medium text-gray-700">Scale:</Label>
                    <Input
                      type="number"
                      value={bgScale}
                      onChange={(e) => setBgScale(parseFloat(e.target.value) || 0)}
                      className="w-20 h-8 border border-gray-600 bg-white text-black"
                      min="0.5"
                      max="2"
                      step="0.01"
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <Label className="text-xs font-medium text-gray-700">Offset Y (%):</Label>
                    <Input
                      type="number"
                      value={bgOffsetY}
                      onChange={(e) => setBgOffsetY(parseFloat(e.target.value) || 0)}
                      className="w-20 h-8 border border-gray-600 bg-white text-black"
                      min="-100"
                      max="100"
                      step="1"
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label className="text-xs font-medium text-gray-700">Show wrapper overlay</Label>
                    <Switch checked={showWrapperOverlay} onCheckedChange={setShowWrapperOverlay} />
                  </div>
                </div>
              </div>
            )}

            {/* AI Image Editor */}
            {aiGeneratedImage && (
              <div>
                <Label className="text-sm mb-2 block font-semibold text-gray-800">AI Image Editor</Label>
                <div className="border border-gray-600 rounded-lg bg-white">
                  <ComposerChatEditor
                    imageUrl={aiGeneratedImage}
                    onUpdateImage={(newImageUrl) => setAiGeneratedImage(newImageUrl)}
                    getHotspot={() => {
                      // You can implement hotspot functionality here if needed
                      // For now, return undefined (no hotspot)
                      return undefined;
                    }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      ),
      layout: (
        <div className="space-y-4">
          <div className="space-y-3">
            <div>
              <Label className="text-sm mb-2 block font-semibold text-gray-800">Format & Size</Label>
              <Select value={canvasRatio} onValueChange={(v) => setCanvasRatio(v as AspectRatio)}>
                <SelectTrigger className="w-full border border-gray-600 bg-white text-black">
                  <SelectValue placeholder="Choose format" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="4:5">Instagram Feed (4:5)</SelectItem>
                  <SelectItem value="1:1">Square Post (1:1)</SelectItem>
                  <SelectItem value="9:16">Instagram Story (9:16)</SelectItem>
                  <SelectItem value="16:9">YouTube Thumbnail (16:9)</SelectItem>
                </SelectContent>
              </Select>
              <div className="text-xs text-muted-foreground mt-1">{canvasWidth}×{canvasHeight}px</div>
            </div>

            <div className="flex items-center justify-between">
              <Label htmlFor="textBehindImage" className="text-sm font-semibold text-gray-800">Text behind image</Label>
              <Switch id="textBehindImage" checked={textBehindImage} onCheckedChange={setTextBehindImage} />
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <Label className="text-sm font-semibold text-gray-800">Logo Size</Label>
                <LockIcon
                  isLocked={isLogoLocked}
                  onClick={() => {
                    if (isLogoLocked) {
                      // If locked, show warning before unlocking
                      handleUnlockRequest("logo size adjustment", () => setIsLogoLocked(false));
                    } else {
                      // If unlocked, just lock it
                      setIsLogoLocked(true);
                    }
                  }}
                />
              </div>
              <div className="space-y-2">
                <Slider
                  value={[logoScale]}
                  onValueChange={(v) => setLogoScale(v[0])}
                  min={0.5}
                  max={4}
                  step={0.1}
                  className="w-full"
                  disabled={isLogoLocked}
                />
                <div className="text-xs text-muted-foreground text-center">
                  Scale: {logoScale.toFixed(1)}x
                </div>
              </div>
            </div>
          </div>
        </div>
      ),
      vault: (
        <div className="h-full flex flex-col">
          {/* Header - Fixed */}
          <div className="flex-shrink-0 space-y-3 pb-4">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-gray-800">Image Gallery</h3>
              <Button
                variant="outline"
                size="sm"
                onClick={fetchSessionImages}
                disabled={isLoadingSessionImages}
                className="text-xs border border-gray-300 bg-white text-gray-600 hover:bg-gray-50"
              >
                {isLoadingSessionImages ? (
                  <RefreshCw className="w-3 h-3 animate-spin" />
                ) : (
                  <RefreshCw className="w-3 h-3" />
                )}
              </Button>
            </div>
            <p className="text-sm text-gray-600">Click any image to use it on your poster</p>
          </div>

          {/* Content - Scrollable */}
          <div className="flex-1 overflow-y-auto">
            {isLoadingSessionImages ? (
              <div className="flex items-center justify-center h-32">
                <RefreshCw className="w-6 h-6 animate-spin text-gray-400" />
                <span className="ml-2 text-sm text-gray-500">Loading images...</span>
              </div>
            ) : sessionImages.length > 0 ? (
              <div className="space-y-3">
                {sessionImages.map((image) => (
                  <div
                    key={image.id}
                    className="relative cursor-pointer bg-black rounded-lg overflow-hidden hover:opacity-80 transition-opacity"
                    onClick={() => {
                      // Only update the image, keep all other content as user selected
                      if (image.image_url) {
                        setAiGeneratedImage(image.image_url);
                      } else if (image.image_base64) {
                        const dataUrl = `data:image/png;base64,${image.image_base64}`;
                        setAiGeneratedImage(dataUrl);
                      }

                      // Reset image position to center to avoid glitch
                      setImageDragOffset({ x: 0, y: 0 });

                      console.log("✅ Selected image from vault (image only):", image);
                    }}
                  >
                    {/* Image with headline overlay */}
                    <div className="aspect-video bg-gray-900 flex items-center justify-center relative">
                      {image.image_url || image.image_base64 ? (
                        <img
                          src={image.image_url || `data:image/png;base64,${image.image_base64}`}
                          alt={image.headline}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className="text-center p-4">
                          <ImageIcon className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                          <p className="text-xs text-gray-400">No Image</p>
                        </div>
                      )}

                      {/* Headline overlay */}
                      <div className="absolute inset-0 bg-gradient-to-t from-black/70 to-transparent flex items-end">
                        <div className="p-3 text-white w-full">
                          <p className="text-sm font-medium leading-tight">
                            {image.headline}
                          </p>
                        </div>
                      </div>

                      {/* Selection indicator */}
                      {(aiGeneratedImage === image.image_url ||
                        aiGeneratedImage === `data:image/png;base64,${image.image_base64}`) && (
                          <div className="absolute top-2 right-2 w-6 h-6 bg-blue-500 rounded-full flex items-center justify-center">
                            <CheckCircle2 className="w-4 h-4 text-white" />
                          </div>
                        )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <ImageIcon className="w-12 h-12 text-gray-300 mx-auto mb-2" />
                <p className="text-sm text-gray-500">No images found</p>
                <p className="text-xs text-gray-400 mt-1">
                  Images from your session will appear here
                </p>
              </div>
            )}
          </div>
        </div>
      ),
      logos: (
        <div className="space-y-4">
          <div className="space-y-3">
            <div>
              <h3 className="font-semibold text-gray-800 mb-3">Available Logos</h3>
              <div className="space-y-2">
                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedLogo === "/logo/deriv-black.png"
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedLogo("/logo/deriv-black.png")}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">Deriv Black Logo</span>
                    <div className="flex items-center gap-2">
                      {selectedLogo === "/logo/deriv-black.png" && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                      {!selectedLogo && (
                        <Badge variant="outline" className="text-xs">Auto</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-white rounded border">
                    <img
                      src="/logo/deriv-black.png"
                      alt="Deriv Black Logo"
                      className="h-8 object-contain"
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Used for light backgrounds</p>
                </div>

                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedLogo === "/logo/deriv-white.png"
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedLogo("/logo/deriv-white.png")}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">Deriv White Logo</span>
                    <div className="flex items-center gap-2">
                      {selectedLogo === "/logo/deriv-white.png" && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                      {!selectedLogo && (
                        <Badge variant="outline" className="text-xs">Auto</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-gray-800 rounded border">
                    <img
                      src="/logo/deriv-white.png"
                      alt="Deriv White Logo"
                      className="h-8 object-contain"
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Used for dark backgrounds</p>
                </div>

                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedLogo === "/logo/deriv-red-teal.png"
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedLogo("/logo/deriv-red-teal.png")}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">Deriv Red-Teal Logo</span>
                    <div className="flex items-center gap-2">
                      {selectedLogo === "/logo/deriv-red-teal.png" && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-white rounded border">
                    <img
                      src="/logo/deriv-red-teal.png"
                      alt="Deriv Red-Teal Logo"
                      className="h-8 object-contain"
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Colorful logo with red and teal accents</p>
                </div>


              </div>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="font-medium text-gray-800">Logo Selection</h4>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setSelectedLogo(null)}
                  className="text-xs border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium rounded-lg"
                >
                  Reset to Auto
                </Button>
              </div>
              <div className="text-xs text-gray-600 space-y-1">
                <p>• Click on any logo to select it for your design</p>
                <p>• "Auto" mode selects logo based on background color</p>
                <p>• Selected logos override automatic selection</p>
                <p>• Logo position and size can be adjusted in the Layout panel</p>
              </div>
            </div>

            <div className="space-y-2">
              <h4 className="font-medium text-gray-800">Logo Quality Settings</h4>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-700">High-DPI Optimization</span>
                  <Badge variant={devicePixelRatio > 1 ? "default" : "secondary"} className="text-xs">
                    {devicePixelRatio > 1 ? `Enabled (${devicePixelRatio}x)` : "Standard (1x)"}
                  </Badge>
                </div>
                <div className="text-xs text-gray-600">
                  <p>• High-DPI displays automatically get enhanced quality</p>
                  <p>• Current device pixel ratio: {devicePixelRatio}x</p>
                  <p>• Logo rendering optimized for crisp display</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      ),
      style: (
        <div className="space-y-4">
          <div className="space-y-2">
            <h3 className="font-semibold text-gray-800">Style Modes</h3>
            <div className="grid grid-cols-1 gap-1">
              {[
                { id: "minimal3d", label: "3D Style" },
                { id: "creative", label: "Creative Style" }
              ].map((mode) => (
                <Button
                  key={mode.id}
                  variant={currentMode === mode.id ? "default" : "outline"}
                  className={
                    currentMode === mode.id
                      ? "h-8 text-xs justify-start border border-gray-800 bg-black text-white hover:bg-black font-medium rounded-lg"
                      : "h-8 text-xs justify-start border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium rounded-lg"
                  }
                  onClick={() => setCurrentMode(mode.id as PosterMode)}
                >
                  {mode.label}
                </Button>
              ))}
            </div>
          </div>
        </div>
      ),
      gradients: (
        <div className="space-y-4">
          <div className="space-y-3">
            <div>
              <h3 className="font-semibold text-gray-800 mb-3">Gradient Overlays</h3>
              <p className="text-xs text-gray-600 mb-4">
                Choose a gradient overlay for Instagram posts. These overlays enhance visual appeal and text readability.
              </p>
              <div className="space-y-2">
                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedGradientOverlay === "/composer-assets/slate-ig-gradient.png"
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedGradientOverlay("/composer-assets/slate-ig-gradient.png")}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">Slate Gradient</span>
                    <div className="flex items-center gap-2">
                      {selectedGradientOverlay === "/composer-assets/slate-ig-gradient.png" && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                      {!selectedGradientOverlay && (
                        <Badge variant="outline" className="text-xs">Default</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-gray-800 rounded border">
                    <img
                      src="/composer-assets/slate-ig-gradient.png"
                      alt="Slate Gradient Overlay"
                      className="h-8 object-contain"
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Dark gradient for light backgrounds</p>
                </div>

                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedGradientOverlay === "/composer-assets/white-ig-gradient.png"
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedGradientOverlay("/composer-assets/white-ig-gradient.png")}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">White Gradient</span>
                    <div className="flex items-center gap-2">
                      {selectedGradientOverlay === "/composer-assets/white-ig-gradient.png" && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                      {!selectedGradientOverlay && (
                        <Badge variant="outline" className="text-xs">Default</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-white rounded border">
                    <img
                      src="/composer-assets/white-ig-gradient.png"
                      alt="White Gradient Overlay"
                      className="h-8 object-contain"
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Light gradient for dark backgrounds</p>
                </div>

                <div className={`p-3 border-2 rounded-lg cursor-pointer transition-all ${selectedGradientOverlay === null
                  ? "border-blue-500 bg-blue-50"
                  : "border-gray-200 bg-gray-50 hover:border-gray-300"
                  }`} onClick={() => setSelectedGradientOverlay(null)}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">No Overlay</span>
                    <div className="flex items-center gap-2">
                      {selectedGradientOverlay === null && (
                        <Badge variant="default" className="text-xs bg-blue-600">Selected</Badge>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-center p-2 bg-gray-100 rounded border">
                    <div className="w-8 h-8 bg-gray-200 rounded flex items-center justify-center">
                      <X className="w-4 h-4 text-gray-400" />
                    </div>
                  </div>
                  <p className="text-xs text-gray-500 mt-1">Remove gradient overlay</p>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="font-medium text-gray-800">Gradient Selection</h4>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setSelectedGradientOverlay(null)}
                  className="text-xs border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium rounded-lg"
                >
                  Reset to Default
                </Button>
              </div>
              <div className="text-xs text-gray-600 space-y-1">
                <p>• Gradient overlays only apply to Instagram posts</p>
                <p>• Choose based on your background image brightness</p>
                <p>• Slate gradient works well with light backgrounds</p>
                <p>• White gradient works well with dark backgrounds</p>
              </div>
            </div>
          </div>
        </div>
      )
    };

    return panelContent[activePanel as keyof typeof panelContent] || null;
  };


  return (
    <div className="h-screen flex bg-gray-100 overflow-hidden">
      {/* Minimal Sidebar */}
      <div className="w-40 bg-white border-r-2 border-gray-400 flex flex-col py-4 z-10 shadow-md">
        <div className="px-3 mb-4">
          <Button
            variant="outline"
            size="sm"
            onClick={onBack}
            className="w-full p-4 border border-gray-800 bg-white text-black hover:bg-gray-200 font-bold rounded-lg"
            title="Go back to previous page"
          >
            <ArrowLeft className="w-4 h-4 mr-1" />
            <span className="text-xs">Back</span>
          </Button>
        </div>

        <div className="flex-1 space-y-2 px-3">
          {sidebarTools.map((tool) => {
            const isVaultInMinimal3D = tool.panel === "vault" && currentMode === "minimal3d";

            return (
              <TooltipProvider key={tool.id}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <div className="relative">
                      <Button
                        variant={activePanel === tool.panel ? "default" : "outline"}
                        size="sm"
                        className={cn(
                          "w-full p-4 flex flex-col h-20 text-xs border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium rounded-lg",
                          isVaultInMinimal3D && "opacity-60 cursor-not-allowed"
                        )}
                        onClick={() => {
                          // Check if trying to open vault in 3D mode
                          if (isVaultInMinimal3D) {
                            return; // Do nothing, tooltip will show the message
                          }
                          setActivePanel(activePanel === tool.panel ? null : tool.panel);
                        }}
                        disabled={isVaultInMinimal3D}
                      >
                        <tool.icon className="w-4 h-4 mb-1" />
                        <span className="text-xs">{tool.label}</span>
                      </Button>
                      {isVaultInMinimal3D && (
                        <div className="absolute -top-1 -right-1 w-4 h-4 bg-orange-500 rounded-full flex items-center justify-center">
                          <Info className="w-2.5 h-2.5 text-white" />
                        </div>
                      )}
                    </div>
                  </TooltipTrigger>
                  {isVaultInMinimal3D && (
                    <TooltipContent side="right" className="max-w-xs">
                      <p className="text-sm">Vault is only available in Creative mode. Switch to Creative mode to access your image vault.</p>
                    </TooltipContent>
                  )}
                </Tooltip>
              </TooltipProvider>
            );
          })}
        </div>
      </div>

      {/* Floating Tool Panel */}
      {activePanel && (
        <div className={cn(
          "bg-white border-r border-gray-200 shadow-sm z-10",
          activePanel === "vault" ? "w-96" : "w-72"
        )}>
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
          <div className={cn(
            "p-4 overflow-y-auto",
            activePanel === "vault" ? "h-[calc(100vh-80px)]" : "max-h-[calc(100vh-120px)]"
          )}>
            {renderPanel()}
          </div>
        </div>
      )}

      {/* Main Canvas Area */}
      <div className="flex-1 flex flex-col">
        {/* Top Header */}
        <div className="bg-white border-b-2 border-gray-400 px-6 py-3 shadow-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-medium text-black">Creative Canvas</h1>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Button size="sm" onClick={downloadPoster} className="bg-black text-white hover:bg-gray-800 font-medium rounded-lg">
                <Download className="w-4 h-4 mr-1" />
                Export
              </Button>
            </div>
          </div>
        </div>

        {/* Canvas Content */}
        <div className="flex-1 overflow-auto p-8 bg-gray-50">
          <div className="max-w-6xl mx-auto">
            {/* Main Preview - Large and Centered */}
            <div className="flex justify-center">
              <div className="relative">
                <div
                  ref={posterRef}
                  className="relative overflow-hidden shadow-2xl border border-gray-200 rounded-lg"
                  style={{
                    width: `${canvasWidth}px`,
                    height: `${canvasHeight}px`,
                    backgroundColor: currentMode === "minimal3d"
                      ? (backgroundColor === "slate" ? "#181C25" : "#ffffff")
                      : "white"
                  }}
                >
                  {/* Background Image - Different handling for each mode - DISABLED for 3D mode to prevent double images */}
                  {false && aiGeneratedImage && currentMode === "minimal3d" && (
                    <img
                      src={aiGeneratedImage}
                      alt="Real-life Background"
                      className={`absolute z-0 top-1/2 left-1/2 ${isImageLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                      crossOrigin="anonymous"
                      onMouseDown={onImageMouseDown}
                      onLoad={(e) => {
                        const img = e.currentTarget;
                        const container = posterRef.current;
                        if (!container) return;
                        const containerWidth = container.offsetWidth;
                        const containerHeight = container.offsetHeight;
                        const iw = img.naturalWidth || 0;
                        const ih = img.naturalHeight || 0;
                        if (iw > 0 && ih > 0) {
                          const base = Math.max(containerWidth / iw, containerHeight / ih);
                          setBgBaseScale(base);
                        }
                        // Force high-quality rendering for background images
                        img.style.imageRendering = 'auto';
                        img.style.imageRendering = '-webkit-optimize-contrast';
                        img.style.imageRendering = 'optimizeQuality';
                        (img.style as any).msInterpolationMode = 'bicubic';
                        img.style.webkitTransform = 'translateZ(0)';
                        img.style.backfaceVisibility = 'hidden';
                      }}
                      style={{
                        transform: `translate(-50%, -50%) translate(${imageDragOffset.x}px, ${imageDragOffset.y + ((posterRef.current?.offsetHeight || 0) * (bgOffsetY / 100))}px) scale(${bgBaseScale * bgScale})`,
                        transformOrigin: "center center",
                        imageRendering: 'auto',
                        // Ensure image covers full poster area
                        minWidth: '100%',
                        minHeight: '100%',
                        objectFit: 'cover'
                      }}
                    />
                  )}

                  {/* Background Image for Creative mode */}
                  {aiGeneratedImage && currentMode === "creative" && (
                    <div
                      style={{
                        position: "absolute",
                        top: 0,
                        left: 0,
                        width: "100%",
                        height: "100%",
                        backgroundImage: `url(${aiGeneratedImage})`,
                        backgroundSize: "cover",
                        backgroundPosition: `calc(50% + ${imageDragOffset.x}px) calc(50% + ${imageDragOffset.y + ((posterRef.current?.offsetHeight || 0) * (bgOffsetY / 100))}px)`,
                        transform: `scale(${bgBaseScale * bgScale})`,
                        transformOrigin: "center center",
                        zIndex: textBehindImage ? 0 : 1,
                      }}
                      className={isImageLocked ? 'cursor-not-allowed' : 'cursor-move'}
                      onMouseDown={onImageMouseDown}
                    />
                  )}

                  {/* Gradient Overlay for Creative mode - Instagram only */}
                  {currentMode === "creative" && showWrapperOverlay && getCurrentGradientOverlay() && (
                    <img
                      src={getCurrentGradientOverlay()!}
                      alt="Gradient Overlay"
                      className="absolute inset-0 w-full h-full object-cover z-10 pointer-events-none"
                      style={{
                        objectPosition: 'center top'
                      }}
                    />
                  )}

                  {/* Icon image for 3D mode */}
                  {aiGeneratedImage && currentMode === "minimal3d" && (
                    <div
                      className={`absolute select-none group ${isImageLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                      style={{ zIndex: textBehindImage ? 25 : 15, top: "55%", left: "50%", transform: `translate(-50%, -50%) translate(${imageDragOffset.x}px, ${imageDragOffset.y}px)`, width: `${Math.round(300 * scaleX)}px`, height: `${Math.round(200 * scaleY)}px` }}
                      onMouseDown={onImageMouseDown}
                    >
                      <img src={aiGeneratedImage} alt="Generated Icon" className="w-full h-full object-contain" style={{ transform: `scale(${iconScale}) translateY(${iconOffsetY}px)` }} crossOrigin="anonymous" />
                      <LockIcon
                        isLocked={isImageLocked}
                        onClick={() => {
                          if (isImageLocked) {
                            // If locked, show warning before unlocking
                            handleUnlockRequest("image position", () => setIsImageLocked(false));
                          } else {
                            // If unlocked, just lock it
                            setIsImageLocked(true);
                          }
                        }}
                        className="absolute -top-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity"
                      />
                    </div>
                  )}


                  {/* Draggable Sub-Headline */}
                  {highlightText && (
                    <div
                      className={`absolute select-none group ${isHighlightLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                      style={{
                        zIndex: textBehindImage ? 10 : 20,
                        top: `${highlightPosition.y}px`,
                        left: `${highlightPosition.x}px`,
                        textAlign: 'left',
                        maxWidth: '320px'
                      }}
                      onMouseDown={onHighlightMouseDown}
                    >
                      <span className="font-bold whitespace-pre-line" style={{ color: highlightColor, fontSize: `${Math.max(1, Math.round(highlightFontSize * scaleFactor))}px` }}>{renderColoredSubHeadline(highlightText)}</span>
                      <LockIcon
                        isLocked={isHighlightLocked}
                        onClick={() => {
                          if (isHighlightLocked) {
                            // If locked, show warning before unlocking
                            handleUnlockRequest("highlight position", () => setIsHighlightLocked(false));
                          } else {
                            // If unlocked, just lock it
                            setIsHighlightLocked(true);
                          }
                        }}
                        className="absolute -top-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity"
                      />
                    </div>
                  )}

                  {/* Draggable Headline - Centered beneath logo */}
                  {headline && (
                    <div
                      className={`absolute select-none group ${isHeadlineLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                      style={{
                        zIndex: textBehindImage ? 10 : 20,
                        top: `${headlinePosition.y}px`,
                        left: `${headlinePosition.x}px`,
                        textAlign: 'left',
                        maxWidth: '320px'
                      }}
                      onMouseDown={onHeadlineMouseDown}
                    >
                      <span className="font-bold whitespace-pre-line" style={{ color: headlineColor, fontSize: `${Math.max(1, Math.round(headlineFontSize * scaleFactor))}px` }}>{renderColoredHeadline(headline)}</span>
                      <LockIcon
                        isLocked={isHeadlineLocked}
                        onClick={() => {
                          if (isHeadlineLocked) {
                            // If locked, show warning before unlocking
                            handleUnlockRequest("headline position", () => setIsHeadlineLocked(false));
                          } else {
                            // If unlocked, just lock it
                            setIsHeadlineLocked(true);
                          }
                        }}
                        className="absolute -top-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity"
                      />
                    </div>
                  )}

                  {/* Logo */}
                  <div
                    className={`absolute z-30 select-none group ${isLogoLocked ? 'cursor-not-allowed' : 'cursor-move'}`}
                    style={{ top: `${logoPosition.y}px`, left: `${logoPosition.x}px` }}
                    onMouseDown={onLogoMouseDown}
                  >
                    <img
                      src={getCurrentLogo()}
                      alt="Company Logo"
                      className="object-contain"
                      style={{
                        maxWidth: `${80 * logoScale * devicePixelRatio}px`,
                        maxHeight: `${32 * logoScale * devicePixelRatio}px`,
                        width: 'auto',
                        height: 'auto',
                        imageRendering: 'auto',
                        transform: `scale(${1 / devicePixelRatio})`,
                        transformOrigin: 'top left',
                        willChange: 'transform',
                        backfaceVisibility: 'hidden',
                        perspective: '1000px'
                      }}
                      crossOrigin="anonymous"
                      onLoad={(e) => {
                        // Ensure proper aspect ratio is maintained
                        const img = e.currentTarget;
                        img.style.imageRendering = 'auto';
                        // Preserve existing DPI scaling transform - don't override it
                        if (!img.style.transform || !img.style.transform.includes('scale')) {
                          img.style.transform = 'translateZ(0)';
                        }
                        img.style.backfaceVisibility = 'hidden';
                        img.style.perspective = '1000px';

                      }}
                    />
                    <LockIcon
                      isLocked={isLogoLocked}
                      onClick={() => {
                        if (isLogoLocked) {
                          // If locked, show warning before unlocking
                          handleUnlockRequest("logo position", () => setIsLogoLocked(false));
                        } else {
                          // If unlocked, just lock it
                          setIsLogoLocked(true);
                        }
                      }}
                      className="absolute -top-2 -right-2 opacity-0 group-hover:opacity-100 transition-opacity"
                    />
                  </div>

                  {/* Lower text */}
                  <div className="absolute left-0 right-0 z-20 text-center" style={{ bottom: `${bottomPx}px` }}>
                    <p style={{ color: lowerTextColor, fontSize: `${Math.max(1, Math.round(lowerTextFontSize * scaleFactor))}px` }}>{lowerText}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Bottom Status Bar */}
        <div className="bg-white border-t border-gray-200 px-6 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
            </div>

            <div className="flex gap-2">
              <Button variant="outline" size="sm" className="border border-gray-800 bg-white text-black hover:bg-gray-200 font-medium rounded-lg">Save to Library</Button>
              <Button size="sm" onClick={downloadPoster} className="bg-black text-white hover:bg-gray-800 font-medium rounded-lg">
                <Download className="w-4 h-4 mr-1" />
                Export Campaign
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Compliance Warning Modal */}
      <ComplianceWarning
        isOpen={complianceWarning.isOpen}
        onClose={() => setComplianceWarning({ isOpen: false, elementName: "", onConfirm: () => { } })}
        onConfirm={complianceWarning.onConfirm}
        elementName={complianceWarning.elementName}
      />

    </div>
  );

}

export default CanvaStyleCreativeCanvas;