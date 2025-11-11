/**
 * Logo utility functions following Deriv brand guidelines (adapted for digital usage)
 * 
 * Original brand formula: (Width + Height) / 30 = X, Logo height = 1/2 of X
 * Digital adaptation: (Width + Height) / 15 = X, Logo height = 1/2 of X, min 40px
 * 
 * The original formula was designed for print materials and produces tiny logos
 * on web canvases. We've adjusted the divisor and added a minimum size constraint
 * while maintaining proportional relationships between different formats.
 */

export type AspectRatio = "1:1" | "4:5" | "9:16" | "16:9";

export interface LogoConfig {
    position: { x: number; y: number };
    scale: number;
    size: { width: number; height: number };
}

export interface CanvasDimensions {
    width: number;
    height: number;
    ratio: AspectRatio;
}

/**
 * Calculate logo configuration based on Deriv brand guidelines
 * @param dimensions Canvas dimensions and ratio
 * @returns Logo configuration with position, scale, and size
 */
export function calculateLogoConfig(dimensions: CanvasDimensions): LogoConfig {
    const { width, height } = dimensions;

    // Deriv brand guideline formula adapted for digital/web usage
    // Original formula: (Width + Height) / 30 = X, but this was designed for print materials
    // For web canvases, we use a smaller divisor to ensure logos are visible and professional
    const X = (width + height) / 15; // Adjusted from 30 to 15 for digital usage

    // Logo height should be 1/2 of X
    let targetLogoHeight = X / 2;

    // Ensure minimum logo size for visibility (never smaller than 60px)
    const minLogoHeight = 60;
    targetLogoHeight = Math.max(targetLogoHeight, minLogoHeight);

    // Base logo dimensions (the actual PNG file dimensions)
    // Assuming the logo PNG is approximately 32x32px in its natural size
    const baseLogo = { width: 32, height: 32 };

    // Calculate the scale needed to achieve target height
    const scale = targetLogoHeight / baseLogo.height;

    // Calculate actual logo size after scaling
    const logoSize = {
        width: baseLogo.width * scale,
        height: baseLogo.height * scale
    };

    // Calculate positioning based on format-specific guidelines
    const position = calculateLogoPosition(dimensions, logoSize);

    return {
        position,
        scale,
        size: logoSize
    };
}

/**
 * Calculate optimal logo position based on canvas format
 * @param dimensions Canvas dimensions and ratio
 * @param logoSize Logo dimensions after scaling
 * @returns Position coordinates
 */
function calculateLogoPosition(
    dimensions: CanvasDimensions,
    logoSize: { width: number; height: number }
): { x: number; y: number } {
    const { width, height, ratio } = dimensions;

    // Standard margin from edges (as percentage of canvas dimensions)
    const marginPercentages = {
        "16:9": { x: 0.08, y: 0.06 }, // YouTube Thumbnail - more horizontal space
        "1:1": { x: 0.06, y: 0.06 },  // Square Post - balanced margins  
        "9:16": { x: 0.06, y: 0.05 }, // Instagram Story - less vertical space at top
        "4:5": { x: 0.06, y: 0.05 }   // Instagram Feed - default format
    };

    const margins = marginPercentages[ratio] || marginPercentages["4:5"];

    // Calculate position (top-left placement)
    const x = width * margins.x;
    const y = height * margins.y;

    return { x, y };
}

/**
 * Get canvas dimensions for a given aspect ratio
 * @param ratio Aspect ratio
 * @param baseWidth Base width (default 400px)
 * @returns Canvas dimensions
 */
export function getCanvasDimensions(ratio: AspectRatio, baseWidth: number = 400): CanvasDimensions {
    const width = baseWidth;
    let height: number;

    switch (ratio) {
        case "1:1":
            height = width;
            break;
        case "9:16":
            height = Math.round((width * 16) / 9);
            break;
        case "16:9":
            height = Math.round((width * 9) / 16);
            break;
        case "4:5":
        default:
            height = Math.round((width * 5) / 4);
            break;
    }

    return { width, height, ratio };
}

/**
 * Format-specific logo guidelines for reference
 */
export const LOGO_GUIDELINES = {
    "16:9": { name: "YouTube Thumbnail", description: "Wider format, logo positioned with more horizontal breathing room" },
    "1:1": { name: "Square Post", description: "Balanced format, standard positioning" },
    "9:16": { name: "Instagram Story", description: "Vertical format, logo positioned higher due to limited vertical space" },
    "4:5": { name: "Instagram Feed", description: "Standard social media format, default positioning" }
} as const;
