import base64
import io
import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
import logging

logger = logging.getLogger(__name__)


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
    """Get Inter font with specified size and weight"""
    try:
        if font_path and os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)
        
        # Inter font options from asset directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        server_dir = os.path.dirname(script_dir)
        inter_dir = os.path.join(server_dir, "asset", "Inter")
        
        if bold:
            inter_bold_path = os.path.join(inter_dir, "Inter_24pt-ExtraBold.ttf")
            if os.path.exists(inter_bold_path):
                return ImageFont.truetype(inter_bold_path, size)
        else:
            inter_regular_path = os.path.join(inter_dir, "Inter_24pt-Regular.ttf")
            if os.path.exists(inter_regular_path):
                return ImageFont.truetype(inter_regular_path, size)
        
        # Fallback to system Arial fonts if Inter not found
        if bold:
            arial_bold_options = [
                "arialbd.ttf",              # Windows
                "Arial Bold.ttf",           # macOS
                "Arial-Bold.ttf",           # Alternative macOS
                "Arial-BoldMT.ttf",         # Alternative
                "/System/Library/Fonts/Arial Bold.ttf",  # Full macOS path
                "C:/Windows/Fonts/arialbd.ttf"           # Full Windows path
            ]
            font_options = arial_bold_options
        else:
            arial_regular_options = [
                "arial.ttf",                # Windows
                "Arial.ttf",                # macOS
                "Arial.ttc",                # Alternative
                "/System/Library/Fonts/Arial.ttf",       # Full macOS path
                "C:/Windows/Fonts/arial.ttf"             # Full Windows path
            ]
            font_options = arial_regular_options
        
        for font_name in font_options:
            try:
                return ImageFont.truetype(font_name, size)
            except:
                continue
                
    except Exception as e:
        logger.warning(f"Font loading failed: {e}")
    
    # Fallback to default font
    logger.info("Using default font (Inter/Arial not found)")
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


def create_branded_ad(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer):
    """
    Create a branded advertisement by overlaying components in this exact order:
    1. Base: ad_image
    2. Overlay: faded_background (with original transparency)
    3. Overlay: deriv_badge
    4. Overlay: headline text
    5. Overlay: subheadline text
    6. Overlay: disclaimer text
    """
    try:
        logger.info("Starting branded ad creation with sequential overlays")
        
        # Input validation
        if not ad_image_base64:
            raise ValueError("Ad image base64 string is required")
        
        # STEP 1: Load the base ad image
        logger.info("Step 1: Loading base ad image")
        ad_image = base64_to_image(ad_image_base64)
        ad_width, ad_height = ad_image.size
        
        # Convert to RGBA if not already
        if ad_image.mode != 'RGBA':
            ad_image = ad_image.convert('RGBA')
        
        # Start with the base image
        composite_image = ad_image.copy()
        logger.info(f"Base image ready: {ad_width}x{ad_height}")
        
        # STEP 2: Overlay faded background (preserving original transparency)
        logger.info("Step 2: Overlaying faded background")
        try:
            faded_bg_full_path = resolve_asset_path(faded_background_path)
            faded_bg = Image.open(faded_bg_full_path).convert('RGBA')
            # Resize to match ad image dimensions
            faded_bg = faded_bg.resize((ad_width, ad_height), Image.Resampling.LANCZOS)
            # Overlay with original transparency preserved
            composite_image = Image.alpha_composite(composite_image, faded_bg)
            logger.info("Faded background successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay faded background: {e}")
        
        # STEP 3: Overlay deriv badge
        logger.info("Step 3: Overlaying deriv badge")
        try:
            badge_full_path = resolve_asset_path(deriv_badge_path)
            badge = Image.open(badge_full_path).convert('RGBA')
            
            # Calculate responsive sizing while maintaining aspect ratio
            margin = max(10, int(ad_width * 0.04))
            
            # Get original badge dimensions
            original_badge_width, original_badge_height = badge.size
            badge_aspect_ratio = original_badge_width / original_badge_height
            
            # Calculate target size (15% of smaller ad dimension)
            target_size = min(ad_width * 0.15, ad_height * 0.15)
            
            # Maintain aspect ratio when resizing
            if badge_aspect_ratio > 1:  # Badge is wider than tall
                badge_width = int(target_size)
                badge_height = int(target_size / badge_aspect_ratio)
            else:  # Badge is taller than wide or square
                badge_height = int(target_size)
                badge_width = int(target_size * badge_aspect_ratio)
            
            # Resize badge maintaining aspect ratio
            badge = badge.resize((badge_width, badge_height), Image.Resampling.LANCZOS)
            logger.info(f"Badge resized to {badge_width}x{badge_height} (aspect ratio: {badge_aspect_ratio:.2f})")
            
            # Position badge at top left
            badge_x, badge_y = margin, margin
            
            # Overlay badge using alpha composite for proper transparency
            # Create a transparent canvas for the badge
            badge_layer = Image.new('RGBA', (ad_width, ad_height), (0, 0, 0, 0))
            badge_layer.paste(badge, (int(badge_x), int(badge_y)), badge)
            composite_image = Image.alpha_composite(composite_image, badge_layer)
            logger.info("Badge successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay badge: {e}")
        
        # Calculate dimensions for text overlays
        margin = max(10, int(ad_width * 0.02))
        
        # Calculate actual badge height for text positioning
        try:
            badge_full_path = resolve_asset_path(deriv_badge_path)
            temp_badge = Image.open(badge_full_path).convert('RGBA')
            original_badge_width, original_badge_height = temp_badge.size
            badge_aspect_ratio = original_badge_width / original_badge_height
            target_size = min(ad_width * 0.15, ad_height * 0.15)
            
            if badge_aspect_ratio > 1:
                actual_badge_height = int(target_size / badge_aspect_ratio)
            else:
                actual_badge_height = int(target_size)
        except:
            # Fallback if badge loading fails
            actual_badge_height = int(min(ad_width * 0.15, ad_height * 0.15))
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Get Inter fonts specifically
        headline_font = get_font(headline_font_size, bold=True)  # Will use Inter_24pt-ExtraBold.ttf
        subheadline_font = get_font(subheadline_font_size, bold=False)  # Will use Inter_24pt-Regular.ttf
        disclaimer_font = get_font(disclaimer_font_size, bold=False)  # Will use Inter_24pt-Regular.ttf
        
        # Create drawing context for text overlays
        draw = ImageDraw.Draw(composite_image)
        
        # Calculate text positioning using actual badge height
        text_start_y = margin + actual_badge_height + margin
        text_max_width = ad_width - (2 * margin)
        
        # STEP 4: Overlay headline text (Inter ExtraBold, Black, No Effects)
        logger.info("Step 4: Overlaying headline text")
        current_y = text_start_y
        if headline:
            headline_lines = wrap_text(headline, headline_font, text_max_width)
            
            for line in headline_lines:
                draw_text_simple(draw, margin, current_y, line, headline_font, 'black')
                try:
                    bbox = headline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = headline_font.getsize(line)[1]
                current_y += line_height + 2  # Add small spacing
            logger.info("Headline text successfully overlaid")
        
        # STEP 5: Overlay subheadline text (Inter Regular, Black, No Effects)
        logger.info("Step 5: Overlaying subheadline text")
        if subheadline:
            subheadline_y = current_y + margin * 0.5
            subheadline_lines = wrap_text(subheadline, subheadline_font, text_max_width)
            
            current_y = subheadline_y
            for line in subheadline_lines:
                draw_text_simple(draw, margin, current_y, line, subheadline_font, 'black')
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + 2
            logger.info("Subheadline text successfully overlaid")
        
        # STEP 6: Overlay disclaimer text (at bottom center)
        logger.info("Step 6: Overlaying disclaimer text")
        if disclaimer:
            disclaimer_lines = wrap_text(disclaimer, disclaimer_font, text_max_width)
            disclaimer_height = get_text_height(disclaimer_font, disclaimer_lines)
            disclaimer_start_y = ad_height - disclaimer_height - margin
            
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2  # Center horizontally
                draw_text_simple(draw, disclaimer_x, current_y, line, disclaimer_font,
                                     'lightgray')
                current_y += line_height
            logger.info("Disclaimer text successfully overlaid")
        
        logger.info("Successfully created branded ad with all overlays")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        # Log more details for debugging
        logger.error(f"Error details - deriv_badge_path: {deriv_badge_path}")
        logger.error(f"Error details - faded_background_path: {faded_background_path}")
        logger.error(f"Error details - headline: {headline}")
        logger.error(f"Error details - subheadline: {subheadline}")
        # Re-raise the exception instead of silently returning original image
        raise
