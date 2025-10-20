from typing import Annotated, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool, InjectedToolCallId  # type: ignore
from langchain_core.runnables import RunnableConfig
from loguru import logger

import base64
import io
from PIL import Image, ImageDraw, ImageFont


class OverlayTextOnImageInputSchema(BaseModel):
    image_base64: str = Field(description="Required. PNG/JPEG image as base64 or data URL")
    headline: str = Field(description="Headline text to overlay on the image")
    subheadline: Optional[str] = Field(default=None, description="Optional subheadline text")
    disclaimer: Optional[str] = Field(default=None, description="Optional small disclaimer text at bottom")
    aspect_ratio: Optional[str] = Field(default="16:9", description="Image aspect ratio (for future layout tweaks)")
    tool_call_id: Annotated[str, InjectedToolCallId]


def _base64_to_image(b64: str) -> Image.Image:
    if b64.startswith("data:image"):
        b64 = b64.split(",", 1)[1]
    img_bytes = base64.b64decode(b64)
    return Image.open(io.BytesIO(img_bytes))


def _image_to_base64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    try:
        # Prefer bundled Inter fonts if present; fall back to default
        if bold:
            return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size)
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", size)
    except Exception:
        return ImageFont.load_default()


@tool(
    "overlay_text_on_image",
    description="Overlay headline (and optional subheadline/disclaimer) onto a base64 image with high-contrast semi-transparent background.",
    args_schema=OverlayTextOnImageInputSchema,
)
def overlay_text_on_image(
    image_base64: str,
    headline: str,
    subheadline: Optional[str],
    disclaimer: Optional[str],
    aspect_ratio: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Dict[str, Any]:
    try:
        base = _base64_to_image(image_base64).convert("RGBA")
        W, H = base.size

        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Layout constants (responsive)
        padding = max(16, int(min(W, H) * 0.02))
        corner = max(8, int(min(W, H) * 0.015))
        headline_size = max(24, int(W * 0.05))
        sub_size = max(18, int(W * 0.035))
        disc_size = max(12, int(W * 0.025))

        font_head = _get_font(headline_size, bold=True)
        font_sub = _get_font(sub_size, bold=False)
        font_disc = _get_font(disc_size, bold=False)

        # Compute headline bbox
        head_w, head_h = draw.textbbox((0, 0), headline, font=font_head)[2:4]

        # Bottom band container
        band_height = head_h + (padding * 2) + (sub_size + padding if subheadline else 0)
        band_y1 = H - band_height - (disc_size + padding if disclaimer else 0) - padding
        band_y2 = band_y1 + band_height
        band_x1 = padding
        band_x2 = W - padding

        # Draw semi-transparent band
        draw.rounded_rectangle(
            (band_x1, band_y1, band_x2, band_y2),
            radius=corner,
            fill=(0, 0, 0, 140),
        )

        # Headline
        text_x = band_x1 + padding
        text_y = band_y1 + padding
        draw.text((text_x, text_y), headline, font=font_head, fill=(255, 255, 255, 255))

        # Subheadline
        if subheadline:
            sub_y = text_y + head_h + padding // 2
            draw.text((text_x, sub_y), subheadline, font=font_sub, fill=(230, 230, 230, 255))

        # Disclaimer centered at the very bottom
        if disclaimer:
            disc_w, disc_h = draw.textbbox((0, 0), disclaimer, font=font_disc)[2:4]
            disc_y = H - disc_h - padding
            disc_x = max(padding, (W - disc_w) // 2)
            # faint backing
            draw.rounded_rectangle(
                (disc_x - padding // 2, disc_y - padding // 4, disc_x + disc_w + padding // 2, disc_y + disc_h + padding // 4),
                radius=max(4, corner // 2),
                fill=(0, 0, 0, 110),
            )
            draw.text((disc_x, disc_y), disclaimer, font=font_disc, fill=(240, 240, 240, 255))

        result_img = Image.alpha_composite(base, overlay).convert("RGB")
        out_b64 = _image_to_base64(result_img)

        return {
            "success": True,
            "image_base64": out_b64,
            "width": W,
            "height": H,
        }
    except Exception as e:
        logger.error(f"overlay_text_on_image failed: {e}")
        return {"success": False, "error": str(e)}


__all__ = ["overlay_text_on_image"]

import base64
import io
import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
import numpy as np
from models.compliance_model import ComplianceResult, ComplianceStatus, ComplianceCategory, ComplianceSeverity

logger = logging.getLogger(__name__)

def generate_color_palette_simple(pil_image, num_colors=5):
    """
    Generate a color palette from a PIL Image using PIL quantization with retry mechanism.
    
    Args:
        pil_image (PIL.Image): PIL Image object
        num_colors (int): Number of colors in the palette
    
    Returns:
        list: List of RGB color tuples
    """
    import math
    
    try:
        # Create a copy to avoid modifying the original image
        image = pil_image.copy()
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Check if image is valid
        if image.size[0] == 0 or image.size[1] == 0:
            logger.error("Empty image provided for color palette generation")
            return [(0, 0, 0)]  # Return black as a real color
        
        # Reduce image size for faster processing
        image.thumbnail((150, 150))
        
        # Retry quantization with progressively smaller palette sizes
        current_num_colors = num_colors
        original_num_colors = num_colors
        
        while current_num_colors >= 1:
            try:
                logger.info(f"Attempting quantization with {current_num_colors} colors")
                
                # Quantize image to get dominant colors
                quantized_image = image.quantize(colors=current_num_colors)
                palette = quantized_image.getpalette()
                
                # Check if quantization succeeded
                if palette is not None and len(palette) >= current_num_colors * 3:
                    # Extract RGB values
                    colors = []
                    for i in range(current_num_colors):
                        try:
                            r = palette[i * 3]
                            g = palette[i * 3 + 1] 
                            b = palette[i * 3 + 2]
                            colors.append((r, g, b))
                        except IndexError:
                            logger.warning(f"Index error at palette position {i * 3}, stopping color extraction")
                            break
                    
                    if colors:
                        success_msg = f"Successfully extracted {len(colors)} colors with {current_num_colors}-color quantization"
                        if current_num_colors != original_num_colors:
                            success_msg += f" (reduced from {original_num_colors})"
                        # logger.info(success_msg)
                        return colors
                
                # If we get here, quantization failed - reduce palette size and retry
                if current_num_colors == 1:
                    logger.error("Even 1-color quantization failed - this should never happen")
                    break
                
                # Reduce palette size by half (ceiling)
                current_num_colors = math.ceil(current_num_colors / 2)
                logger.warning(f"Quantization failed, retrying with {current_num_colors} colors")
                
            except Exception as quant_error:
                logger.warning(f"Quantization error with {current_num_colors} colors: {quant_error}")
                
                if current_num_colors == 1:
                    logger.error("Even 1-color quantization threw an exception")
                    break
                
                # Reduce palette size by half (ceiling) and retry
                current_num_colors = math.ceil(current_num_colors / 2)
                logger.warning(f"Retrying with {current_num_colors} colors after exception")
        
        # If we reach here, all quantization attempts failed
        logger.error("All quantization attempts failed, this indicates a serious issue with the image")
        return [(0, 0, 0)]  # Return black as absolute fallback
    
    except Exception as e:
        logger.error(f"Critical error in color palette generation: {e}")
        return [(0, 0, 0)]

def draw_rounded_rectangle(draw, x1, y1, x2, y2, radius, fill=None, outline=None):
    """Helper function to draw a rounded rectangle"""
    # Draw the main rectangle
    draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=fill, outline=outline)
    draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=fill, outline=outline)
    
    # Draw the corners
    draw.pieslice([x1, y1, x1 + 2*radius, y1 + 2*radius], 180, 270, fill=fill, outline=outline)
    draw.pieslice([x2 - 2*radius, y1, x2, y1 + 2*radius], 270, 360, fill=fill, outline=outline)
    draw.pieslice([x1, y2 - 2*radius, x1 + 2*radius, y2], 90, 180, fill=fill, outline=outline)
    draw.pieslice([x2 - 2*radius, y2 - 2*radius, x2, y2], 0, 90, fill=fill, outline=outline)

def base64_to_image(base64_string):
    """Convert base64 string to PIL Image with error handling"""
    try:
        # Remove data URL prefix if present
        if base64_string.startswith('data:image'):
            base64_string = base64_string.split(',')[1]
        
        image_data = base64.b64decode(base64_string)
        image = Image.open(io.BytesIO(image_data))
        logger.info(f"Successfully loaded image from base64: {image.size}, mode: {image.mode}")
        return image
    except Exception as e:
        logger.error(f"Failed to convert base64 to image: {e}")
        raise


def image_to_base64(image):
    """Convert PIL Image to base64 string"""
    try:
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        logger.info("Successfully converted image to base64")
        return img_str
    except Exception as e:
        logger.error(f"Failed to convert image to base64: {e}")
        raise


def get_font(size, font_path=None, bold=False):
    """Get a reliable TrueType font with specified size and weight.

    Robust lookup order:
    1) Explicit `font_path` if provided
    2) Bundled Inter static fonts (server/asset/Inter/static/...)
    3) Bundled Inter variable font (server/asset/Inter/Inter-VariableFont_opsz,wght.ttf)
    4) Common system fonts (Arial/DejaVu)
    5) Final fallback: PIL default (note: fixed small size)
    """
    try:
        # 1) Explicit path
        if font_path and os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)

        # 2) Bundled Inter static fonts
        script_dir = os.path.dirname(os.path.abspath(__file__))
        server_dir = os.path.dirname(script_dir)
        inter_dir = os.path.join(server_dir, "asset", "Inter")
        inter_static_dir = os.path.join(inter_dir, "static")

        inter_static_bold = os.path.join(inter_static_dir, "Inter_24pt-ExtraBold.ttf")
        inter_static_regular = os.path.join(inter_static_dir, "Inter_24pt-Regular.ttf")

        candidate_paths = []
        if bold:
            candidate_paths.append(inter_static_bold)
        else:
            candidate_paths.append(inter_static_regular)

        # 3) Inter variable font as a backup
        inter_variable = os.path.join(inter_dir, "Inter-VariableFont_opsz,wght.ttf")
        candidate_paths.append(inter_variable)

        # 4) Common system fonts
        if bold:
            candidate_paths.extend([
                "arialbd.ttf",  # Windows relative lookup
                "/System/Library/Fonts/Arial Bold.ttf",  # macOS
                "C:/Windows/Fonts/arialbd.ttf",          # Windows absolute
                "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
            ])
        else:
            candidate_paths.extend([
                "arial.ttf",
                "/System/Library/Fonts/Arial.ttf",
                "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/msttcorefonts/Arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ])

        for p in candidate_paths:
            try:
                if p and os.path.exists(p):
                    logger.info(f"Loaded font: {p} size={size} bold={bold}")
                    return ImageFont.truetype(p, size)
                # Some platforms allow passing names (e.g., "arial.ttf") without exists()
                font = ImageFont.truetype(p, size)
                logger.info(f"Loaded system font by name: {p} size={size} bold={bold}")
                return font
            except Exception:
                continue

    except Exception as e:
        logger.warning(f"Font loading failed: {e}")

    # 5) Final fallback: PIL default (fixed small size)
    logger.warning("Falling back to PIL default font; text may appear small. Consider installing Inter/DejaVu.")
    return ImageFont.load_default()

def wrap_text(text, font, max_width):
    """Wrap text to fit within max_width"""
    if not text or max_width <= 0:
        return []
    
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        test_line = ' '.join(current_line + [word])
        try:
            bbox = font.getbbox(test_line)
            text_width = bbox[2] - bbox[0]
        except:
            # Fallback for older PIL versions
            text_width = font.getsize(test_line)[0]
        
        if text_width <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(' '.join(current_line))
                current_line = [word]
            else:
                lines.append(word)
    
    if current_line:
        lines.append(' '.join(current_line))
    
    return lines


def get_text_height(font, text_lines):
    """Calculate total height of wrapped text"""
    if not text_lines:
        return 0
    
    try:
        bbox = font.getbbox('Ay')
        line_height = bbox[3] - bbox[1]
    except:
        line_height = font.getsize('Ay')[1]
    
    return len(text_lines) * line_height


def draw_text_simple(draw, x, y, text, font, fill_color='black'):
    """Draw text with no outline or effects - simple black text"""
    try:
        draw.text((x, y), text, font=font, fill=fill_color)
    except Exception as e:
        logger.error(f"Failed to draw text: {e}")
        # Fallback to default drawing
        draw.text((x, y), text, fill=fill_color)


def resolve_asset_path(relative_path):
    """Resolve asset path relative to server directory"""
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Go up to server directory and then to the asset
    server_dir = os.path.dirname(script_dir)
    asset_path = os.path.join(server_dir, relative_path)
    
    logger.info(f"Resolving asset path: {relative_path} -> {asset_path}")
    
    if not os.path.exists(asset_path):
        logger.error(f"Asset file not found: {asset_path}")
        raise FileNotFoundError(f"Asset file not found: {asset_path}")
    
    return asset_path

# New STuff
def draw_transparent_rounded_rectangle(image, x1, y1, x2, y2, radius, fill_color):
    """
    Draw a semi-transparent rounded rectangle using proper alpha compositing
    
    Args:
        image: PIL Image to draw on
        x1, y1, x2, y2: Rectangle coordinates
        radius: Corner radius
        fill_color: RGBA tuple with alpha channel
    """
    # Create a separate layer for the rounded rectangle
    overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    # Draw the rounded rectangle on the overlay
    draw_rounded_rectangle(overlay_draw, x1, y1, x2, y2, radius, fill=fill_color)
    
    # Composite the overlay onto the main image
    return Image.alpha_composite(image, overlay)

def draw_transparent_rectangle(image, x1, y1, x2, y2, fill_color):
    """
    Draw a semi-transparent rectangle using proper alpha compositing
    
    Args:
        image: PIL Image to draw on
        x1, y1, x2, y2: Rectangle coordinates
        fill_color: RGBA tuple with alpha channel
    """
    # Create a separate layer for the rectangle
    overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    # Draw the rectangle on the overlay
    overlay_draw.rectangle([x1, y1, x2, y2], fill=fill_color)
    
    # Composite the overlay onto the main image
    return Image.alpha_composite(image, overlay)

def get_dominant_color_from_region(pil_image, x1, y1, x2, y2, num_colors=1):
    """
    Extract dominant color(s) from a specific rectangular region of an image.
    
    Args:
        pil_image (PIL.Image): Source PIL Image
        x1, y1 (int): Top-left coordinates
        x2, y2 (int): Bottom-right coordinates  
        num_colors (int): Number of dominant colors to return
        
    Returns:
        list: List of RGB color tuples
    """
    try:
        # Crop the image to the specified region
        cropped_region = pil_image.crop((x1, y1, x2, y2))
        
        # Use your existing color palette function
        dominant_colors = generate_color_palette_simple(cropped_region, num_colors)
        
        return dominant_colors
    
    except Exception as e:
        logger.error(f"Error extracting dominant color from region: {e}")
        return []


def is_image_light_or_dark(img, threshold=128, use_median=False):
    """
    Determine if a PIL image is light or dark.
    Args:
        img: a PIL Image object.
        threshold: value to split light/dark (default 128)
        use_median: if True, use median instead of mean.
    Returns:
        'light' or 'dark'
    """
    gray_img = img.convert('L')  # convert to grayscale
    arr = np.array(gray_img)
    
    value = np.median(arr) if use_median else np.mean(arr)
    
    return 'light' if value >= threshold else 'dark'

def is_majority_dark(rgb_color_list, threshold=128):
    """
    Determine if majority of RGB colors in list are dark
    
    Args:
        rgb_color_list: List of RGB tuples [(r,g,b), (r,g,b), ...]
        threshold: Luminance threshold (0-255), default 128
    
    Returns:
        bool: True if majority of colors are dark, False otherwise
    """
    if not rgb_color_list:
        return False
    
    def is_color_dark(rgb_color):
        """Check if single RGB color is dark using weighted luminance"""
        r, g, b = rgb_color[:3]  # Handle RGB or RGBA
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        return luminance < threshold
    
    # Count dark colors
    dark_count = sum(1 for color in rgb_color_list if is_color_dark(color))
    total_count = len(rgb_color_list)
    
    # Return True if more than half are dark
    return dark_count > total_count / 2

def get_high_contrast_colors(color_selection, background_color_palette, min_contrast_ratio=3.0):
    """
    Filter colors from color_selection that have high contrast with background_color_palette.
    
    Args:
        color_selection (list): List of RGB tuples to filter from
        background_color_palette (list): List of RGB tuples to compare against
        min_contrast_ratio (float): Minimum contrast ratio (default: 3.0 for 3:1 ratio)
    
    Returns:
        list: Tuples of (rgb_color, contrast_count) from color_selection with highest contrast, 
              sorted by number of background colors they contrast well with (descending)
    """
    
    def rgb_to_luminance(rgb):
        """
        Convert RGB color to relative luminance using WCAG formula.
        
        Args:
            rgb (tuple): RGB color tuple (r, g, b)
            
        Returns:
            float: Relative luminance value (0.0 to 1.0)
        """
        def linear_rgb(channel):
            # Normalize to 0-1 range
            c = channel / 255.0
            # Apply gamma correction
            if c <= 0.03928:
                return c / 12.92
            else:
                return pow((c + 0.055) / 1.055, 2.4)
        
        r, g, b = rgb
        # Calculate luminance using WCAG formula
        luminance = 0.2126 * linear_rgb(r) + 0.7152 * linear_rgb(g) + 0.0722 * linear_rgb(b)
        return luminance
    
    def calculate_contrast_ratio(color1, color2):
        """
        Calculate contrast ratio between two colors.
        
        Args:
            color1, color2 (tuple): RGB color tuples
            
        Returns:
            float: Contrast ratio (1.0 to 21.0)
        """
        lum1 = rgb_to_luminance(color1)
        lum2 = rgb_to_luminance(color2)
        
        # Ensure lighter color is numerator
        lighter = max(lum1, lum2)
        darker = min(lum1, lum2)
        
        # Calculate contrast ratio using WCAG formula
        contrast_ratio = (lighter + 0.05) / (darker + 0.05)
        return contrast_ratio
    
    def rgb_to_hex(rgb):
        """Convert RGB tuple to hex string for display"""
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
    
    # Validate inputs
    if not color_selection or not background_color_palette:
        return []
    
    # Store results: {color: (contrast_count, max_contrast, contrasting_backgrounds)}
    contrast_results = {}
    
    # Calculate pairwise contrasts
    for selection_color in color_selection:
        contrast_count = 0
        max_contrast = 0.0
        contrasting_backgrounds = []
        
        for bg_color in background_color_palette:
            contrast_ratio = calculate_contrast_ratio(selection_color, bg_color)
            
            # Check if contrast meets minimum requirement
            if contrast_ratio >= min_contrast_ratio:
                contrast_count += 1
                contrasting_backgrounds.append({
                    'bg_color': bg_color,
                    'contrast_ratio': contrast_ratio
                })
                max_contrast = max(max_contrast, contrast_ratio)
        
        # Only include colors that have at least one good contrast
        if contrast_count > 0:
            contrast_results[selection_color] = {
                'contrast_count': contrast_count,
                'max_contrast': max_contrast,
                'contrasting_backgrounds': contrasting_backgrounds
            }
    
    # Sort by contrast count (descending), then by max contrast (descending)
    sorted_colors = sorted(
        contrast_results.items(),
        key=lambda x: (x[1]['contrast_count'], x[1]['max_contrast']),
        reverse=True
    )
    
    if sorted_colors:
        
        for i, (color, data) in enumerate(sorted_colors, 1):
            hex_color = rgb_to_hex(color)
            count = data['contrast_count']
            max_ratio = data['max_contrast']
            
            # Show which background colors it contrasts with
            for bg_info in data['contrasting_backgrounds']:
                bg_color = bg_info['bg_color']
                bg_hex = rgb_to_hex(bg_color)
                ratio = bg_info['contrast_ratio']

    else:
        pass
    
    # Return tuples of (rgb_color, contrast_count), sorted by contrast performance
    return [(color, data['contrast_count']) for color, data in sorted_colors]

def draw_transparent_rounded_rectangle(image, x1, y1, x2, y2, radius, fill_color):
    """
    Draw a semi-transparent rounded rectangle using proper alpha compositing
    
    Args:
        image: PIL Image to draw on
        x1, y1, x2, y2: Rectangle coordinates
        radius: Corner radius
        fill_color: RGBA tuple with alpha channel
    """
    # Create a separate layer for the rounded rectangle
    overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    # Draw the rounded rectangle on the overlay
    draw_rounded_rectangle(overlay_draw, x1, y1, x2, y2, radius, fill=fill_color)
    
    # Composite the overlay onto the main image
    return Image.alpha_composite(image, overlay)

def draw_transparent_rectangle(image, x1, y1, x2, y2, fill_color):
    """
    Draw a semi-transparent rectangle using proper alpha compositing
    
    Args:
        image: PIL Image to draw on
        x1, y1, x2, y2: Rectangle coordinates
        fill_color: RGBA tuple with alpha channel
    """
    # Create a separate layer for the rectangle
    overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    
    # Draw the rectangle on the overlay
    overlay_draw.rectangle([x1, y1, x2, y2], fill=fill_color)
    
    # Composite the overlay onto the main image
    return Image.alpha_composite(image, overlay)

def create_branded_ad(ad_image_base64, headline, subheadline, disclaimer, aspect_ratio, check_compliance: bool = True,
                     compliance_guidelines: str = "affiliates") -> Dict[str, Any]:
    """
    Create a branded advertisement with proper semi-transparent backgrounds
    that allow the underlying image to show through.
    
    TRANSPARENCY LEVELS:
    - headline_bg_color: Default 50% opacity (128/255) - you can see through it clearly
    - subheadline_bg_color: Default 40% opacity (102/255) - more transparent
    
    You can adjust these values:
    - 255 = fully opaque (no transparency)
    - 128 = 50% transparent 
    - 64 = 75% transparent
    - 32 = 87.5% transparent
    - 0 = fully transparent (invisible)
        COMPLIANCE CHECKING:
    - check_compliance: Whether to run compliance check on final image
    - compliance_guidelines: Guidelines to use ('affiliates' or 'internal_marketing')
    
    Returns:
        Dict containing:
        - image_base64: Base64 encoded final image
        - compliance_result: Compliance check result (if enabled)
        - image_id: Unique identifier for the image
    """
    image_overlay_specs = {
        'light':{
            'headline_bg_color': (255, 255, 255, 128),  # More transparent: white with 50% opacity
            'headline_text_color': (0, 0, 0),  # Default Black text
            'subheadline_bg_color': (255, 255, 255, 128),  # More transparent: light gray with 40% opacity
            'subheadline_text_color': (0, 0, 0),  # Default Black text
            'deriv_badge_path':"images/powered_by_deriv_v1_transparent_lightmode.png",
            'gradient_path':{
                '9:16':"images/white-top.png",
                '3:4':"images/white-top.png",
                "1:1":"images/white-top.png",
                '4:3':"images/enlarged-white-top.png",
                '16:9':"images/enlarged-white-top.png",
            }  
        },
        'dark':{
            'headline_bg_color': (0, 0, 0, 100),   # More transparent: black with 
            'headline_text_color': (255, 255, 255),  # Default White text
            'subheadline_bg_color': (0, 0, 0, 100),  # More transparent: dark gray 
            'subheadline_text_color': (255, 255, 255),  # Default White text
            'deriv_badge_path':"images/powered_by_deriv_v1_transparent_darkmode.png",
            'gradient_path':{
                '9:16':"images/slate-top.png",
                '3:4':"images/slate-top.png",
                "1:1":"images/enlarged-slate-top.png",
                '4:3':"images/enlarged-slate-top.png",
                '16:9':"images/enlarged-slate-top.png",
            }  
            
        }
    }

    try:
        # logger.info("Starting branded ad creation with proper transparency support")
        
        # Input validation
        if not ad_image_base64:
            raise ValueError("Ad image base64 string is required")
        
        # STEP 1: Load the base ad image
        # logger.info("Step 1: Loading base ad image")
        ad_image = base64_to_image(ad_image_base64)
        image_lighting = is_image_light_or_dark(ad_image)
        ad_image_color_palette = generate_color_palette_simple(ad_image, 30)
        ad_width, ad_height = ad_image.size
        
        # Convert to RGBA if not already (essential for transparency)
        if ad_image.mode != 'RGBA':
            ad_image = ad_image.convert('RGBA')
        
        # Start with the base image
        composite_image = ad_image.copy()
        logger.info(f"Base image ready: {ad_width}x{ad_height} in RGBA mode")
        
        # STEP 2: Overlay faded background (preserving original transparency)
        logger.info("Step 2: Overlaying faded background")
        try:
            faded_bg_full_path = resolve_asset_path(image_overlay_specs[image_lighting]["gradient_path"][aspect_ratio])
            faded_bg = Image.open(faded_bg_full_path).convert('RGBA')
            faded_bg = faded_bg.resize((ad_width, ad_height), Image.Resampling.LANCZOS)
            composite_image = Image.alpha_composite(composite_image, faded_bg)
            logger.info("Faded background successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay faded background: {e}")
        
        # DYNAMIC CALCULATIONS - Move text_margin calculation here for badge alignment
        text_margin = max(10, int(ad_width * 0.02))
        min_dimension = min(ad_width, ad_height)
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}
        
        try:
            badge_full_path = resolve_asset_path(image_overlay_specs[image_lighting]['deriv_badge_path'])
            badge = Image.open(badge_full_path).convert('RGBA')
            
            # Calculate responsive sizing while maintaining aspect ratio - use text_margin for alignment
            margin = text_margin  # Use text_margin to align with headline and subheadline
            
            # Get original badge dimensions
            original_badge_width, original_badge_height = badge.size
            badge_aspect_ratio = original_badge_width / original_badge_height
            
            # Calculate target size (messaging previews need a larger badge footprint)
            target_size = min(ad_width * 0.20, ad_height * 0.20)
            
            # Maintain aspect ratio when resizing
            if badge_aspect_ratio > 1:
                badge_width = int(target_size)
                badge_height = int(target_size / badge_aspect_ratio)
            else:
                badge_height = int(target_size)
                badge_width = int(target_size * badge_aspect_ratio)
            
            badge = badge.resize((badge_width, badge_height), Image.Resampling.LANCZOS)
            logger.info(f"Badge resized to {badge_width}x{badge_height}")
            
            # Position badge at top left and store boundaries
            badge_x, badge_y = margin, margin
            badge_boundaries = {
                'x1': badge_x,
                'y1': badge_y,
                'x2': badge_x + badge_width,
                'y2': badge_y + badge_height
            }
            
            # Overlay badge using alpha composite
            badge_layer = Image.new('RGBA', (ad_width, ad_height), (0, 0, 0, 0))
            badge_layer.paste(badge, (int(badge_x), int(badge_y)), badge)
            composite_image = Image.alpha_composite(composite_image, badge_layer)
            logger.info(f"Badge positioned with boundaries: {badge_boundaries}")
            
        except Exception as e:
            logger.error(f"Failed to overlay badge: {e}")
            # Set fallback badge boundaries - use text_margin for alignment
            fallback_size = int(min(ad_width * 0.22, ad_height * 0.22))
            badge_boundaries = {
                'x1': text_margin, 'y1': text_margin,
                'x2': text_margin + fallback_size, 'y2': text_margin + fallback_size
            }

        
        # Spacing calculations (revert to previous defaults)
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))
        
        # Font sizes relative to image size (previous values)
        # Headline: min 16px, 5% of width
        # Subheadline: min 14px, 3.5% of width
        # Disclaimer: min 10px, 2.5% of width
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations (previous values)
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations
        headline_bg_corner_radius = max(5, min(24, int(ad_width * 0.012)))
        
        logger.info(f"Transparency settings - Headline: RGBA{image_overlay_specs[image_lighting]['headline_bg_color']}, Subheadline: RGBA{image_overlay_specs[image_lighting]['subheadline_bg_color']}")
        
        # Get fonts
        headline_font = get_font(headline_font_size, bold=True)
        subheadline_font = get_font(subheadline_font_size, bold=False)
        disclaimer_font = get_font(disclaimer_font_size, bold=False)
        
        text_max_width = ad_width - (2 * text_margin)
        
        # STEP 4-6: Calculate and draw headline with transparent background
        logger.info("Step 4-6: Processing headline with transparent background")
        headline_component_start_y = badge_boundaries['y2'] + badge_headline_spacing
        
        if headline:
            headline_lines = wrap_text(headline, headline_font, text_max_width)
            
            # Calculate headline text dimensions
            max_line_width = 0
            total_headline_height = 0
            line_spacing = max(2, int(headline_font_size * 0.1))
            
            for i, line in enumerate(headline_lines):
                try:
                    bbox = headline_font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    line_width = headline_font.getsize(line)[0]
                    line_height = headline_font.getsize(line)[1]
                
                max_line_width = max(max_line_width, line_width)
                total_headline_height += line_height
                if i < len(headline_lines) - 1:
                    total_headline_height += line_spacing
            
            # Calculate background rectangle dimensions
            initial_bg_x1 = text_margin - headline_bg_padding
            initial_bg_x2 = text_margin + max_line_width + headline_bg_padding
            bg_y1 = headline_component_start_y
            bg_y2 = headline_component_start_y + total_headline_height + (2 * headline_bg_padding)
            
            # Collision detection and avoidance
            collision_detected = False
            if bg_y1 < badge_boundaries['y2']:
                if initial_bg_x1 < badge_boundaries['x2'] and initial_bg_x2 > badge_boundaries['x1']:
                    collision_detected = True
                    logger.warning("Collision detected - adjusting headline position")
            
            # Adjust positioning if collision detected
            if collision_detected:
                safe_x_start = badge_boundaries['x2'] + headline_bg_padding
                bg_x1 = safe_x_start
                bg_x2 = safe_x_start + max_line_width + (2 * headline_bg_padding)
                headline_text_x = safe_x_start + headline_bg_padding
                logger.info(f"Headline moved to avoid collision: x={safe_x_start}")
            else:
                bg_x1 = initial_bg_x1
                bg_x2 = initial_bg_x2
                headline_text_x = text_margin
            
            # Ensure boundaries are within image
            bg_x1 = max(0, bg_x1)
            bg_x2 = min(ad_width, bg_x2)
            bg_y1 = max(0, bg_y1)
            bg_y2 = min(ad_height, bg_y2)
            
            # TODO: TO MIGRATE
            # 1 Compute the color at the headline box region
            headline_box_region_ad_image_color_palette = get_dominant_color_from_region(composite_image, bg_x1, bg_y1, bg_x2, bg_y2, 10)
            # logger.info(f"Headline box region ad image color palette: {headline_box_region_ad_image_color_palette}")
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            # headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette+[(0,0,0)], headline_box_region_ad_image_color_palette)
            headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette, headline_box_region_ad_image_color_palette)
            # logger.info(f"Headline box region ad image color palette contrast: {headline_box_region_ad_image_color_palette_contrast}")
            
            # Safety check for empty contrast results
            if headline_box_region_ad_image_color_palette_contrast and len(headline_box_region_ad_image_color_palette_contrast) > 0:
                if headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(headline_box_region_ad_image_color_palette)//2):
                    # Black Text can be used directly without headline_bg
                    headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0] # use colorful color from image color palette
                    headline_bg_color = (0,0,0,0) #Transparent
                else:
                    # Compute using color palette from ad_image_color_palette with highest contrast
                    headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette, headline_box_region_ad_image_color_palette)
                    if headline_box_region_ad_image_color_palette_contrast and len(headline_box_region_ad_image_color_palette_contrast) > 0:
                        if headline_box_region_ad_image_color_palette_contrast[0][-1] >= len(ad_image_color_palette):
                            # Use ad_image_color_palette if possible without headline_bg
                            headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                            headline_bg_color = (0,0,0,0) #Transparent
                        else:
                            # Use highest contrast color from ad_image_color_palette relative to headline_box_region_ad_image_color_palette as TEXT color
                            headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                            # Set the background color to be semi_transparent White
                            headline_bg_color = image_overlay_specs[image_lighting]['headline_bg_color'] # Add Default background
                    else:
                        # Fallback when no good contrast found
                        logger.warning("No good contrast found for headline, using defaults")
                        headline_text_color = image_overlay_specs[image_lighting]['headline_text_color']  # Defualt color text
                        headline_bg_color = image_overlay_specs[image_lighting]['headline_bg_color']  # Semi-transparent background
            else:
                # Fallback when contrast analysis fails completely
                logger.warning("Headline contrast analysis failed, using defaults")
                headline_text_color = image_overlay_specs[image_lighting]['headline_text_color']  # Default color Text
                headline_bg_color = image_overlay_specs[image_lighting]['headline_bg_color']  # Default semi-transparent background
                    
            
            # Draw TRANSPARENT headline background using alpha compositing
            # logger.info(f"Drawing transparent headline background with opacity {headline_bg_color[3]}/255")
            composite_image = draw_transparent_rounded_rectangle(
                composite_image, bg_x1, bg_y1, bg_x2, bg_y2, 
                headline_bg_corner_radius, headline_bg_color
            )
            
            # Draw headline text
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            headline_text_y = bg_y1  # No padding needed without background
            current_y = headline_text_y
            
            for line in headline_lines:
                draw_text_simple(text_draw, headline_text_x, current_y, line, headline_font, headline_text_color)
                try:
                    bbox = headline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = headline_font.getsize(line)[1]
                current_y += line_height + line_spacing
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info(f"Headline complete: spans y={bg_y1} to y={bg_y2}")
        
        # STEP 7: Calculate disclaimer position
        logger.info("Step 7: Calculating disclaimer position")
        disclaimer_start_y = ad_height
        
        if disclaimer:
            disclaimer_lines = wrap_text(disclaimer, disclaimer_font, text_max_width)
            disclaimer_height = get_text_height(disclaimer_font, disclaimer_lines)
            disclaimer_margin = max(8, int(ad_height * 0.015))
            disclaimer_start_y = ad_height - disclaimer_height - disclaimer_margin
            logger.info(f"Disclaimer positioned at y={disclaimer_start_y}")
        
        # STEP 8-10: Calculate and draw subheadline with transparent strip
        logger.info("Step 8-10: Processing subheadline with transparent strip")

        if subheadline:
            subheadline_lines = wrap_text(subheadline, subheadline_font, text_max_width)
            
            # Calculate subheadline text dimensions
            total_subheadline_height = 0
            subheadline_line_spacing = max(2, int(subheadline_font_size * 0.1))
            
            for i, line in enumerate(subheadline_lines):
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                
                total_subheadline_height += line_height
                if i < len(subheadline_lines) - 1:
                    total_subheadline_height += subheadline_line_spacing
            
            # Calculate spacing between headline and subheadline (removed gap for seamless connection)
            headline_subheadline_spacing = 0  # Remove gap between headline and subheadline boxes
            
            # Position subheadline below headline (accounting for headline's background rectangle)
            # If headline exists, use its bottom boundary (bg_y2), otherwise use the badge bottom + spacing
            if headline and 'bg_y2' in locals():
                subheadline_start_y = bg_y2 + headline_subheadline_spacing
            else:
                subheadline_start_y = badge_boundaries['y2'] + badge_headline_spacing
            
            # Calculate strip position (full-width, below headline)
            subheadline_strip_height = total_subheadline_height + (2 * subheadline_bg_padding)
            sub_bg_y1 = subheadline_start_y
            sub_bg_y2 = sub_bg_y1 + subheadline_strip_height
            
            # Full-width strip coordinates
            sub_bg_x1 = 0
            sub_bg_x2 = ad_width
            
            # Ensure strip is within image boundaries
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            
            # TODO: TO MIGRATE
            # 1 Compute the color at the headline box region
            sub_headline_box_region_ad_image_color_palette = get_dominant_color_from_region(composite_image, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 30)
            # logger.info(f"Subheadline box region ad image color palette: {sub_headline_box_region_ad_image_color_palette}")
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            sub_headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0), (255, 255, 255)], sub_headline_box_region_ad_image_color_palette, 4.0)
            # logger.info(f"Subheadline box region ad image color palette contrast: {sub_headline_box_region_ad_image_color_palette_contrast}")
            # Safety check for empty contrast results
            if sub_headline_box_region_ad_image_color_palette_contrast and len(sub_headline_box_region_ad_image_color_palette_contrast) > 0:
                if sub_headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(sub_headline_box_region_ad_image_color_palette)):
                    # Best case: For white and black only without strip
                    subheadline_text_color = sub_headline_box_region_ad_image_color_palette_contrast[0][0]
                    subheadline_bg_color = (0,0,0,0) # Transparent, remove the strip
                else:
                    # Try other color from image color palettes
                    sub_headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette, sub_headline_box_region_ad_image_color_palette, 4.5)
                    if sub_headline_box_region_ad_image_color_palette_contrast and len(sub_headline_box_region_ad_image_color_palette_contrast) > 0:
                        if sub_headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(sub_headline_box_region_ad_image_color_palette)):
                            # Best Case: Use the highest contrast color from ad_image_color_palette relative to sub_headline_box_region_ad_image_color_palette as TEXT color WITHOUT BACKGROUND STRIP
                            subheadline_text_color = sub_headline_box_region_ad_image_color_palette_contrast[0][0]
                            subheadline_bg_color = (0,0,0,0) # Transparent, remove the strip
                        else:
                            # FALLBACK: Add Grey Transparent Strip to the subheadline region
                            # USE BLACK TEXT WITH WHITE STRIP
                            subheadline_bg_color = image_overlay_specs[image_lighting]['subheadline_bg_color'] # Fallback transparent strip
                            subheadline_text_color = image_overlay_specs[image_lighting]['subheadline_text_color'] # Default color text
                    else:
                        # Fallback when no good contrast found
                        logger.warning("No good contrast found for subheadline, using defaults")
                        # FALLBACK: Add SEMI-WHITE Transparent Strip to the subheadline region
                        # USE BLACK TEXT WITH WHITE STRIP for light images
                        subheadline_bg_color = image_overlay_specs[image_lighting]['subheadline_bg_color'] # Fallback transparent strip
                        subheadline_text_color = image_overlay_specs[image_lighting]['subheadline_text_color'] # Default color text
            else:
                # Fallback when contrast analysis fails completely
                logger.warning("Subheadline contrast analysis failed, using defaults")
                subheadline_bg_color = image_overlay_specs[image_lighting]['subheadline_bg_color'] # Default semi-transparent background
                subheadline_text_color = image_overlay_specs[image_lighting]['subheadline_text_color'] # Default color text
            
            # Draw TRANSPARENT subheadline background strip using alpha compositing
            # logger.info(f"Drawing transparent subheadline strip with opacity {subheadline_bg_color[3]}/255")
            composite_image = draw_transparent_rectangle(
                composite_image, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 
                subheadline_bg_color
            )
            
            # Draw subheadline text (left-aligned)
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            subheadline_text_x = text_margin
            subheadline_text_y = sub_bg_y1  # No padding needed without background
            current_y = subheadline_text_y
            
            for line in subheadline_lines:
                draw_text_simple(text_draw, subheadline_text_x, current_y, line, subheadline_font, subheadline_text_color)
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + subheadline_line_spacing
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info(f"Transparent subheadline strip complete: y={sub_bg_y1} to y={sub_bg_y2}")
        
        # # STEP 11: Draw disclaimer text
        # logger.info("Step 11: Drawing disclaimer text")
        # if disclaimer:
        #     text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
        #     text_draw = ImageDraw.Draw(text_layer)
            
        #     current_y = disclaimer_start_y
        #     for line in disclaimer_lines:
        #         try:
        #             bbox = disclaimer_font.getbbox(line)
        #             text_width = bbox[2] - bbox[0]
        #             line_height = bbox[3] - bbox[1]
        #         except:
        #             text_width = disclaimer_font.getsize(line)[0]
        #             line_height = disclaimer_font.getsize(line)[1]
                
        #         disclaimer_x = (ad_width - text_width) // 2
        #         draw_text_simple(text_draw, disclaimer_x, current_y, line, disclaimer_font, 'lightgray')
        #         current_y += line_height
            
        #     composite_image = Image.alpha_composite(composite_image, text_layer)
        #     logger.info("Disclaimer text complete")
        # STEP 11: Draw disclaimer text
        logger.info("Step 11: Drawing disclaimer text")
        if disclaimer:
            # First, calculate disclaimer box boundaries without drawing
            disclaimer_boxes = []
            current_y = disclaimer_start_y
            min_x = ad_width
            max_x = 0
            
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                
                # Track boundaries
                min_x = min(min_x, disclaimer_x)
                max_x = max(max_x, disclaimer_x + text_width)
                
                disclaimer_boxes.append({
                    'line': line,
                    'x': disclaimer_x,
                    'y': current_y,
                    'width': text_width,
                    'height': line_height
                })
                
                current_y += line_height
            
            # Calculate overall disclaimer region boundaries
            disclaimer_bg_x1 = max(0, min_x)
            disclaimer_bg_y1 = max(0, disclaimer_start_y)
            disclaimer_bg_x2 = min(ad_width, max_x)
            disclaimer_bg_y2 = min(ad_height, current_y)
            
            # Get dominant colors from disclaimer region
            disclaimer_box_region_ad_image_color_palette = get_dominant_color_from_region(
                ad_image, disclaimer_bg_x1, disclaimer_bg_y1, 
                disclaimer_bg_x2, disclaimer_bg_y2, 10
            )
            logger.info(f"Disclaimer box region ad image color palette: {disclaimer_box_region_ad_image_color_palette}")
            
            # Check contrast for different text colors
            disclaimer_text_color_options = [
                (211, 211, 211),  # Light gray (current default)
                (255, 255, 255),  # White
                (0, 0, 0),        # Black
                (128, 128, 128)   # Medium gray
            ]
            
            disclaimer_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(
                disclaimer_text_color_options, 
                disclaimer_box_region_ad_image_color_palette
            )
            
            # Always add a semi-transparent background for disclaimer visibility
            # Determine background color based on region darkness
            if is_majority_dark(disclaimer_box_region_ad_image_color_palette):
                # Dark region - use dark semi-transparent background with white text
                disclaimer_bg_color = (0, 0, 0, 180)  # Black with 70% opacity
                disclaimer_text_color = (255, 255, 255)  # White text
            else:
                # Light region - use light semi-transparent background with black text
                disclaimer_bg_color = (255, 255, 255, 180)  # White with 70% opacity
                disclaimer_text_color = (0, 0, 0)  # Black text
            
            logger.info(f"Disclaimer background: {disclaimer_bg_color}, text color: {disclaimer_text_color}")
            
            # Draw disclaimer background rectangle with rounded corners
            disclaimer_padding = max(8, int(ad_width * 0.01))  # Responsive padding
            disclaimer_bg_x1 = max(0, disclaimer_bg_x1 - disclaimer_padding)
            disclaimer_bg_y1 = max(0, disclaimer_bg_y1 - disclaimer_padding)
            disclaimer_bg_x2 = min(ad_width, disclaimer_bg_x2 + disclaimer_padding)
            disclaimer_bg_y2 = min(ad_height, disclaimer_bg_y2 + disclaimer_padding)
            
            # Draw rounded rectangle background
            disclaimer_radius = max(4, int(ad_width * 0.005))  # Responsive corner radius
            disclaimer_bg_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            disclaimer_bg_draw = ImageDraw.Draw(disclaimer_bg_layer)
            draw_rounded_rectangle(
                disclaimer_bg_draw, disclaimer_bg_x1, disclaimer_bg_y1, 
                disclaimer_bg_x2, disclaimer_bg_y2, disclaimer_radius, 
                fill=disclaimer_bg_color
            )
            composite_image = Image.alpha_composite(composite_image, disclaimer_bg_layer)
            
            # Now draw the disclaimer text with the determined color
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            for box in disclaimer_boxes:
                draw_text_simple(text_draw, box['x'], box['y'], box['line'], 
                                disclaimer_font, disclaimer_text_color)
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info(f"Disclaimer text complete with color: {disclaimer_text_color}")
        
        logger.info("Successfully created branded ad with proper semi-transparent backgrounds")
        
        # Save PIL overlay image to assets library
        try:
            from tools.utils.image_assets_utils import save_pil_overlay_to_assets
            
            # Create metadata for the image
            metadata = {
                "headline": headline,
                "subheadline": subheadline,
                "disclaimer": disclaimer,
                "aspect_ratio": aspect_ratio,
                "image_lighting": image_lighting,
                "generated_at": datetime.now().isoformat(),
                "type": "branded_ad_with_overlay"
            }
            
            # Save to assets library
            assets_info = save_pil_overlay_to_assets(
                pil_image=composite_image,
                headline=headline,
                subheadline=subheadline,
                session_id="chatads_session",  # You can pass actual session_id if available
                metadata=metadata
            )
            
            logger.info(f"✅ Saved PIL overlay image to assets library: {assets_info["filename"]}")
            logger.info(f"   🔗 URL: {assets_info["url"]}")
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to save PIL overlay to assets library: {e}")
            # Continue execution even if assets save fails
        
        # Generate final base64 image
        final_image_base64 = image_to_base64(composite_image)
        
        # Generate unique image ID
        image_id = f"ad_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(final_image_base64) % 10000:04d}"
        
        result = {
            "image_base64": final_image_base64,
            "image_id": image_id,
            "compliance_result": None
        }
        
        # Run compliance check if enabled
        if check_compliance:
            try:
                logger.info(f"Running compliance check for image {image_id}")
                from services.cobocop_client import CobocopClient
                
                cobocop_client = CobocopClient()
                compliance_response = cobocop_client.check_image_base64_compliance(
                    final_image_base64, 
                    compliance_guidelines
                )
                
                # Convert response to our compliance model with proper error handling
                try:
                    # Handle prefixed categories like "CommunicationAndTransparency: Include Risk Disclaimers"
                    # or "CommunicationAndTransparency - Include Risk Disclaimers"
                    category_str = compliance_response["category"]
                    
                    # Strip any prefix before the actual category name (handles both ": " and " - " separators)
                    if " - " in category_str or ": " in category_str:
                        # Normalize both separators to " - " then split
                        parts = category_str.replace(": ", " - ").split(" - ", 1)
                        if len(parts) == 2:
                            category_str = parts[1].strip()
                            logger.info(f"Stripped category prefix, using: {category_str}")
                    
                    category = ComplianceCategory(category_str)
                except ValueError as e:
                    raise ValueError(f"Unknown compliance category '{compliance_response['category']}' returned by Cobocop API. Supported categories: {[c.value for c in ComplianceCategory]}")
                
                try:
                    severity_value = compliance_response.get("severity")
                    if severity_value is None:
                        severity = ComplianceSeverity.NONE
                    else:
                        severity = ComplianceSeverity(severity_value)
                except ValueError as e:
                    raise ValueError(f"Unknown compliance severity '{severity_value}' returned by Cobocop API. Supported severities: {[s.value for s in ComplianceSeverity]}")
                
                try:
                    status = ComplianceStatus(compliance_response["status"])
                except ValueError as e:
                    raise ValueError(f"Unknown compliance status '{compliance_response['status']}' returned by Cobocop API. Supported statuses: {[s.value for s in ComplianceStatus]}")
                
                compliance_result = ComplianceResult(
                    status=status,
                    category=category,
                    evidence=compliance_response["evidence"],
                    severity=severity,
                    recommendation=compliance_response.get("recommendation"),
                    guidelines=compliance_guidelines,
                    checked_at=datetime.now().isoformat(),
                    raw_response=compliance_response.get("raw_response")
                )
                
                result["compliance_result"] = compliance_result
                logger.info(f"Compliance check completed: {compliance_result.status}")
                
            except Exception as e:
                logger.error(f"Compliance check failed: {e}")
                # Don't fail the entire function if compliance check fails
                result["compliance_error"] = str(e)
        
        return result
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        raise


async def create_branded_ad_with_compliance_retry(
    ad_image_base64, 
    headline, 
    subheadline, 
    disclaimer, 
    aspect_ratio, 
    check_compliance: bool = True,
    compliance_guidelines: str = "affiliates",
    # Parameters for compliance-aware regeneration
    original_headline: str = None,
    original_subheadline: str = None,
    original_visual_description: str = None,
    product_name: str = None,
    extracted_params: Dict[str, Any] = None,
    platform_context: List[Dict[str, Any]] = None,
    referral_link: str = None
) -> Dict[str, Any]:
    """
    Create a branded ad with compliance-aware retry logic.
    If compliance check fails, regenerate content and retry up to 2 times.
    """
    max_retries = 2
    current_retry = 0
    
    # Store original content for regeneration
    original_content = {
        "headline": original_headline or headline,
        "subheadline": original_subheadline or subheadline,
        "visual_description": original_visual_description or "",
        "product_name": product_name or "",
        "extracted_params": extracted_params or {},
        "platform_context": platform_context or [],
        "referral_link": referral_link or ""
    }
    
    while current_retry <= max_retries:
        try:
            logger.info(f"🔄 Attempt {current_retry + 1}/{max_retries + 1} - Creating branded ad")
            
            # Create the branded ad
            result = create_branded_ad(
                ad_image_base64=ad_image_base64,
                headline=headline,
                subheadline=subheadline,
                disclaimer=disclaimer,
                aspect_ratio=aspect_ratio,
                check_compliance=check_compliance,
                compliance_guidelines=compliance_guidelines
            )
            
            # Check if compliance check was successful
            compliance_result = result.get('compliance_result')
            logger.info(f"🔍 DEBUG: check_compliance={check_compliance}, compliance_result={compliance_result}")
            
            if not check_compliance:
                logger.info("✅ Compliance check disabled, returning result")
                return result
                
            if not compliance_result:
                logger.warning("⚠️ Compliance check enabled but no result returned, returning result")
                return result
            
            # Log compliance check results
            logger.info("🔍 COMPLIANCE CHECK RESULTS:")
            logger.info(f"   Status: {compliance_result.status}")
            logger.info(f"   Category: {compliance_result.category}")
            logger.info(f"   Severity: {compliance_result.severity}")
            logger.info(f"   Evidence: {compliance_result.evidence}")
            logger.info(f"   Recommendation: {compliance_result.recommendation or 'none'}")
            
            # Check if content is compliant
            logger.info(f"🔍 DEBUG: compliance_result.status={compliance_result.status}, ComplianceStatus.COMPLIANT={ComplianceStatus.COMPLIANT}")
            logger.info(f"🔍 DEBUG: status comparison result: {compliance_result.status == ComplianceStatus.COMPLIANT}")
            
            if compliance_result.status == ComplianceStatus.COMPLIANT:
                logger.info("✅ Content is compliant, returning result")
                return result
            
            # If not compliant and we have retries left, regenerate content
            if current_retry < max_retries:
                logger.warning(f"⚠️ Content not compliant, attempting regeneration (retry {current_retry + 1})")
                
                # Log detailed compliance failure information
                logger.warning("🚨 COMPLIANCE FAILURE DETAILS:")
                logger.warning(f"   Attempt: {current_retry + 1}/{max_retries + 1}")
                logger.warning(f"   Status: {compliance_result.status}")
                logger.warning(f"   Category: {compliance_result.category}")
                logger.warning(f"   Severity: {compliance_result.severity}")
                logger.warning(f"   Evidence: {compliance_result.evidence}")
                logger.warning(f"   Recommendation: {compliance_result.recommendation or 'none'}")
                
                # Prepare compliance feedback
                compliance_feedback = {
                    "evidence": compliance_result.evidence,
                    "recommendation": compliance_result.recommendation or '',
                    "status": compliance_result.status,
                    "category": compliance_result.category,
                    "severity": compliance_result.severity
                }
                
                # Regenerate content based on compliance feedback
                from services.compliance_regeneration_service import compliance_regeneration_service
                
                regenerated_content = await compliance_regeneration_service.regenerate_with_compliance_fixes(
                    original_headline=original_content["headline"],
                    original_subheadline=original_content["subheadline"],
                    original_visual_description=original_content["visual_description"],
                    compliance_feedback=compliance_feedback,
                    product_name=original_content["product_name"],
                    extracted_params=original_content["extracted_params"],
                    platform_context=original_content["platform_context"],
                    image_aspect_ratio=aspect_ratio,
                    referral_link=original_content["referral_link"]
                )
                
                if regenerated_content.get("regeneration_applied", False):
                    logger.info("🔄 Content regenerated, updating for retry")
                    
                    # Log what was regenerated
                    logger.info("📝 REGENERATION RESULTS:")
                    if regenerated_content["headline"] != original_content["headline"]:
                        logger.info(f"   Headline changed:")
                        logger.info(f"     Original: {original_content['headline']}")
                        logger.info(f"     New: {regenerated_content['headline']}")
                    
                    if regenerated_content["subheadline"] != original_content["subheadline"]:
                        logger.info(f"   Subheadline changed:")
                        logger.info(f"     Original: {original_content['subheadline']}")
                        logger.info(f"     New: {regenerated_content['subheadline']}")
                    
                    if regenerated_content["visual_description"] != original_content["visual_description"]:
                        logger.info(f"   Visual description changed:")
                        logger.info(f"     Original: {original_content['visual_description'][:100]}...")
                        logger.info(f"     New: {regenerated_content['visual_description'][:100]}...")
                    
                    # Update content for retry
                    headline = regenerated_content["headline"]
                    subheadline = regenerated_content["subheadline"]
                    
                    # If visual description was regenerated, we need to regenerate the image
                    if regenerated_content["visual_description"] != original_content["visual_description"]:
                        logger.info("🖼️ Regenerating image with new visual description")
                        logger.info(f"📝 ORIGINAL visual description: {original_content['visual_description'][:200]}...")
                        logger.info(f"📝 ENHANCED visual description: {regenerated_content['visual_description'][:200]}...")
                        
                        # Regenerate image with new visual description
                        from tools.simple_image_generator import generate_simple_image
                        
                        logger.info(f"🎨 Sending enhanced description to Imagen for image generation")
                        logger.info(f"📤 Imagen input: {regenerated_content['visual_description'][:300]}...")
                        
                        image_result = generate_simple_image(
                            visual_description=regenerated_content["visual_description"],
                            aspect_ratio=aspect_ratio
                        )
                        
                        if image_result.get("success", False):
                            ad_image_base64 = image_result["image_base64"]
                            logger.info("✅ Image regenerated successfully with Imagen")
                            logger.info(f"📊 Image generation result: {image_result.get('message', 'Success')}")
                        else:
                            logger.error("❌ Failed to regenerate image, using original")
                            logger.error(f"❌ Image generation error: {image_result.get('error', 'Unknown error')}")
                    
                    current_retry += 1
                    continue
                else:
                    logger.warning("⚠️ No regeneration applied, stopping retries")
                    logger.warning("   Reason: Regeneration service did not apply any changes")
                    break
            else:
                logger.error("🚨 Max retries reached, returning non-compliant result")
                logger.error("   Final compliance status: NON-COMPLIANT")
                logger.error(f"   Evidence: {compliance_result.evidence}")
                logger.error(f"   Recommendation: {compliance_result.recommendation or 'none'}")
                break
                
        except Exception as e:
            logger.error(f"❌ Error in compliance retry attempt {current_retry + 1}: {e}")
            if current_retry >= max_retries:
                raise
            current_retry += 1
    
    # Log final compliance status
    final_compliance_result = result.get('compliance_result')
    if final_compliance_result:
        if final_compliance_result.status == ComplianceStatus.COMPLIANT:
            logger.info("🎉 FINAL RESULT: COMPLIANT")
            logger.info(f"   Attempts used: {current_retry + 1}/{max_retries + 1}")
            logger.info(f"   Status: {final_compliance_result.status}")
            return result
        else:
            logger.error("🚨 FINAL RESULT: NON-COMPLIANT")
            logger.error(f"   Attempts used: {current_retry + 1}/{max_retries + 1}")
            logger.error(f"   Status: {final_compliance_result.status}")
            logger.error(f"   Evidence: {final_compliance_result.evidence}")
            logger.error(f"   Recommendation: {final_compliance_result.recommendation or 'none'}")
            logger.error("❌ NOT RETURNING NON-COMPLIANT AD TO USER")
            
            # Return error result instead of non-compliant ad
            return {
                "success": False,
                "error": "Ad failed compliance check after maximum retries",
                "compliance_result": final_compliance_result,
                "attempts_used": current_retry + 1,
                "max_attempts": max_retries + 1
            }
    
    # Return the last result (should only be compliant at this point)
    return result
