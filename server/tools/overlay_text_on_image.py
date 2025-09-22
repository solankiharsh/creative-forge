import base64
import io
import os
from PIL import Image, ImageDraw, ImageFont
import textwrap
import logging

logger = logging.getLogger(__name__)

def generate_color_palette_simple(pil_image, num_colors=5):
    """
    Generate a color palette from a PIL Image using PIL quantization.
    
    Args:
        pil_image (PIL.Image): PIL Image object
        num_colors (int): Number of colors in the palette
    
    Returns:
        list: List of RGB color tuples
    """
    try:
        # Create a copy to avoid modifying the original image
        image = pil_image.copy()
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Reduce image size for faster processing
        image.thumbnail((150, 150))
        
        # Quantize image to get dominant colors
        quantized_image = image.quantize(colors=num_colors)
        palette = quantized_image.getpalette()
        
        # Extract RGB values
        colors = []
        for i in range(num_colors):
            r = palette[i * 3]
            g = palette[i * 3 + 1] 
            b = palette[i * 3 + 2]
            colors.append((r, g, b))
        
        return colors
    
    except Exception as e:
        logger.error(f"Error generating color palette: {e}")
        return []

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


def create_branded_ad_v1(ad_image_base64, deriv_badge_path, faded_background_path, 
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
            # In the badge loading section, replace:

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

def create_branded_ad_v2(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer,
                     headline_bg_color=(255, 255, 255, 180),  # Default: white with 70% opacity
                     subheadline_bg_color=(240, 240, 240, 160)):  # Default: light gray with 63% opacity
    """
    Create a branded advertisement by overlaying components in this exact order:
    1. Base: ad_image
    2. Overlay: faded_background (with original transparency)
    3. Overlay: deriv_badge
    4. Overlay: headline background shape (rounded rectangle) - with collision avoidance
    5. Overlay: headline text
    6. Overlay: subheadline background shape (rounded rectangle) - with collision avoidance
    7. Overlay: subheadline text
    8. Overlay: disclaimer text
    
    All spacing, padding, and corner radius values are calculated dynamically based on image dimensions.
    Ensures NO overlapping between any components.
    
    Parameters:
    - headline_bg_color: RGBA tuple for headline background (default: white with 70% opacity)
    - subheadline_bg_color: RGBA tuple for subheadline background (default: light gray with 63% opacity)
    
    Dynamic calculations (all relative to smaller dimension of ad image):
    - badge_headline_spacing: 1.5% of height
    - headline_subheadline_spacing: 1.2% of height  
    - headline_bg_padding: 2% of smaller dimension
    - subheadline_bg_padding: 1.5% of smaller dimension
    - headline_bg_corner_radius: 1% of width
    - subheadline_bg_corner_radius: 0.8% of width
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
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Initialize badge boundaries
        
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
            
            # Position badge at top left and store boundaries
            badge_x, badge_y = margin, margin
            badge_boundaries = {
                'x1': badge_x,
                'y1': badge_y,
                'x2': badge_x + badge_width,
                'y2': badge_y + badge_height
            }
            
            # Overlay badge using alpha composite for proper transparency
            badge_layer = Image.new('RGBA', (ad_width, ad_height), (0, 0, 0, 0))
            badge_layer.paste(badge, (int(badge_x), int(badge_y)), badge)
            composite_image = Image.alpha_composite(composite_image, badge_layer)
            logger.info(f"Badge positioned: ({badge_boundaries['x1']}, {badge_boundaries['y1']}) to ({badge_boundaries['x2']}, {badge_boundaries['y2']})")
            
        except Exception as e:
            logger.error(f"Failed to overlay badge: {e}")
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin,
                'y1': margin,
                'x2': margin + fallback_size,
                'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS - All relative to image dimensions
        text_margin = max(10, int(ad_width * 0.02))
        
        # Calculate minimum dimension for consistent padding
        min_dimension = min(ad_width, ad_height)
        
        # Badge to headline spacing: 1.5% of height (minimum 12px for clear separation)
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        
        # Headline to subheadline spacing: 1.2% of height (minimum 10px)
        headline_subheadline_spacing = max(10, int(ad_height * 0.012))
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations - based on smaller dimension of ad image
        # Headline background padding: 2% of smaller dimension (minimum 8px)
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        
        # Subheadline background padding: 1.5% of smaller dimension (minimum 6px)  
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations - based on width for horizontal consistency
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        subheadline_bg_corner_radius = max(3, min(16, int(ad_width * 0.008)))
        
        logger.info(f"Image dimensions: {ad_width}x{ad_height}, min dimension: {min_dimension}")
        logger.info(f"Dynamic calculations - Badge-Headline: {badge_headline_spacing}px, "
                   f"Headline-Subheadline: {headline_subheadline_spacing}px")
        logger.info(f"Background padding - Headline: {headline_bg_padding}px (2% of {min_dimension}), "
                   f"Subheadline: {subheadline_bg_padding}px (1.5% of {min_dimension})")
        logger.info(f"Background corner radius - Headline: {headline_bg_corner_radius}px, "
                   f"Subheadline: {subheadline_bg_corner_radius}px")
        
        # Get Inter fonts specifically
        headline_font = get_font(headline_font_size, bold=True)
        subheadline_font = get_font(subheadline_font_size, bold=False)
        disclaimer_font = get_font(disclaimer_font_size, bold=False)
        
        # Create drawing context
        draw = ImageDraw.Draw(composite_image)
        
        # STEP 4: Calculate headline component positioning with collision avoidance
        logger.info("Step 4: Calculating headline component positioning with collision avoidance")
        
        # Calculate headline start position (after badge + spacing)
        headline_component_start_y = badge_boundaries['y2'] + badge_headline_spacing
        text_max_width = ad_width - (2 * text_margin)
        
        # Calculate headline text dimensions and positioning
        headline_component_end_y = headline_component_start_y
        headline_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Track headline background boundaries
        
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
            
            # Calculate initial background rectangle dimensions
            initial_bg_x1 = text_margin - headline_bg_padding
            initial_bg_x2 = text_margin + max_line_width + headline_bg_padding
            bg_y1 = headline_component_start_y
            bg_y2 = headline_component_start_y + total_headline_height + (2 * headline_bg_padding)
            
            # COLLISION DETECTION AND AVOIDANCE
            collision_detected = False
            if bg_y1 < badge_boundaries['y2']:  # Vertical overlap possible
                if initial_bg_x1 < badge_boundaries['x2'] and initial_bg_x2 > badge_boundaries['x1']:
                    collision_detected = True
                    logger.warning("Potential collision detected between badge and headline background")
            
            # Adjust positioning to avoid collision
            if collision_detected:
                # Move headline background to start after badge horizontally
                safe_x_start = badge_boundaries['x2'] + headline_bg_padding
                bg_x1 = safe_x_start
                bg_x2 = safe_x_start + max_line_width + (2 * headline_bg_padding)
                headline_text_x = safe_x_start + headline_bg_padding
                logger.info(f"Collision avoided: moved headline background to x={safe_x_start}")
            else:
                # No collision: use original positioning
                bg_x1 = initial_bg_x1
                bg_x2 = initial_bg_x2
                headline_text_x = text_margin
            
            # Ensure background doesn't exceed image boundaries
            bg_x1 = max(0, bg_x1)
            bg_x2 = min(ad_width, bg_x2)
            bg_y1 = max(0, bg_y1)
            bg_y2 = min(ad_height, bg_y2)
            
            headline_component_end_y = bg_y2
            headline_boundaries = {'x1': bg_x1, 'y1': bg_y1, 'x2': bg_x2, 'y2': bg_y2}
            
            # STEP 5: Draw headline background
            logger.info("Step 5: Drawing headline background")
            draw_rounded_rectangle(draw, bg_x1, bg_y1, bg_x2, bg_y2, 
                                 headline_bg_corner_radius, fill=headline_bg_color)
            logger.info(f"Headline background drawn: {bg_x1},{bg_y1} to {bg_x2},{bg_y2}")
            
            # STEP 6: Overlay headline text
            logger.info("Step 6: Overlaying headline text")
            headline_text_y = bg_y1 + headline_bg_padding
            current_y = headline_text_y
            
            for line in headline_lines:
                draw_text_simple(draw, headline_text_x, current_y, line, headline_font, 'black')
                try:
                    bbox = headline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = headline_font.getsize(line)[1]
                current_y += line_height + line_spacing
            
            logger.info(f"Headline component complete: spans from y={bg_y1} to y={bg_y2}")
        
        # STEP 7: Calculate subheadline component positioning with collision avoidance
        logger.info("Step 7: Calculating subheadline component positioning with collision avoidance")
        
        if subheadline:
            # Position subheadline after headline component + spacing
            subheadline_component_start_y = headline_component_end_y + headline_subheadline_spacing
            subheadline_lines = wrap_text(subheadline, subheadline_font, text_max_width)
            
            # Calculate subheadline text dimensions
            max_subheadline_width = 0
            total_subheadline_height = 0
            subheadline_line_spacing = max(2, int(subheadline_font_size * 0.1))
            
            for i, line in enumerate(subheadline_lines):
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    line_width = subheadline_font.getsize(line)[0]
                    line_height = subheadline_font.getsize(line)[1]
                
                max_subheadline_width = max(max_subheadline_width, line_width)
                total_subheadline_height += line_height
                if i < len(subheadline_lines) - 1:
                    total_subheadline_height += subheadline_line_spacing
            
            # Calculate initial subheadline background rectangle dimensions
            initial_sub_bg_x1 = text_margin - subheadline_bg_padding
            initial_sub_bg_x2 = text_margin + max_subheadline_width + subheadline_bg_padding
            sub_bg_y1 = subheadline_component_start_y
            sub_bg_y2 = subheadline_component_start_y + total_subheadline_height + (2 * subheadline_bg_padding)
            
            # COLLISION DETECTION WITH BADGE AND HEADLINE
            collision_with_badge = False
            collision_with_headline = False
            
            # Check collision with badge
            if sub_bg_y1 < badge_boundaries['y2']:
                if initial_sub_bg_x1 < badge_boundaries['x2'] and initial_sub_bg_x2 > badge_boundaries['x1']:
                    collision_with_badge = True
                    logger.warning("Potential collision detected between badge and subheadline background")
            
            # Check collision with headline background
            if sub_bg_y1 < headline_boundaries['y2']:
                if initial_sub_bg_x1 < headline_boundaries['x2'] and initial_sub_bg_x2 > headline_boundaries['x1']:
                    collision_with_headline = True
                    logger.warning("Potential collision detected between headline and subheadline backgrounds")
            
            # Resolve collisions
            if collision_with_badge or collision_with_headline:
                # Find the rightmost conflicting element
                safe_x_start = max(
                    badge_boundaries['x2'] if collision_with_badge else 0,
                    headline_boundaries['x2'] if collision_with_headline else 0
                ) + subheadline_bg_padding
                
                sub_bg_x1 = safe_x_start
                sub_bg_x2 = safe_x_start + max_subheadline_width + (2 * subheadline_bg_padding)
                subheadline_text_x = safe_x_start + subheadline_bg_padding
                logger.info(f"Collision avoided: moved subheadline background to x={safe_x_start}")
            else:
                # No collision: use original positioning
                sub_bg_x1 = initial_sub_bg_x1
                sub_bg_x2 = initial_sub_bg_x2
                subheadline_text_x = text_margin
            
            # Ensure background doesn't exceed image boundaries
            sub_bg_x1 = max(0, sub_bg_x1)
            sub_bg_x2 = min(ad_width, sub_bg_x2)
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            
            # STEP 8: Draw subheadline background
            logger.info("Step 8: Drawing subheadline background")
            draw_rounded_rectangle(draw, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 
                                 subheadline_bg_corner_radius, fill=subheadline_bg_color)
            logger.info(f"Subheadline background drawn: {sub_bg_x1},{sub_bg_y1} to {sub_bg_x2},{sub_bg_y2}")
            
            # STEP 9: Overlay subheadline text
            logger.info("Step 9: Overlaying subheadline text")
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
            current_y = subheadline_text_y
            
            for line in subheadline_lines:
                draw_text_simple(draw, subheadline_text_x, current_y, line, subheadline_font, 'black')
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + subheadline_line_spacing
                
            logger.info(f"Subheadline component complete: spans from y={sub_bg_y1} to y={sub_bg_y2}")
        
        # STEP 10: Overlay disclaimer text (at bottom center)
        logger.info("Step 10: Overlaying disclaimer text")
        if disclaimer:
            disclaimer_lines = wrap_text(disclaimer, disclaimer_font, text_max_width)
            disclaimer_height = get_text_height(disclaimer_font, disclaimer_lines)
            disclaimer_margin = max(8, int(ad_height * 0.015))
            disclaimer_start_y = ad_height - disclaimer_height - disclaimer_margin
            
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                draw_text_simple(draw, disclaimer_x, current_y, line, disclaimer_font,
                                     'lightgray')
                current_y += line_height
            logger.info(f"Disclaimer positioned at bottom: y={disclaimer_start_y}")
        
        logger.info("Successfully created branded ad with collision-free component positioning")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        logger.error(f"Error details - deriv_badge_path: {deriv_badge_path}")
        logger.error(f"Error details - faded_background_path: {faded_background_path}")
        logger.error(f"Error details - headline: {headline}")
        logger.error(f"Error details - subheadline: {subheadline}")
        raise

def create_branded_ad_v3(ad_image_base64, deriv_badge_path, faded_background_path, 
                        headline, subheadline, disclaimer,
                        headline_bg_color=(255, 255, 255, 180),  # Default: white with 70% opacity
                        subheadline_bg_color=(240, 240, 240, 160)):  # Default: light gray with 63% opacity
    """
    Create a branded advertisement by overlaying components in this exact order:
    1. Base: ad_image
    2. Overlay: faded_background (with original transparency)
    3. Overlay: deriv_badge
    4. Overlay: headline background shape (rounded rectangle) - with collision avoidance
    5. Overlay: headline text
    6. Overlay: subheadline background shape (rounded rectangle) - positioned above disclaimer
    7. Overlay: subheadline text
    8. Overlay: disclaimer text (at bottom)
    
    NEW LAYOUT: Subheadline is positioned above disclaimer, not below headline
    
    Parameters:
    - headline_bg_color: RGBA tuple for headline background (default: white with 70% opacity)
    - subheadline_bg_color: RGBA tuple for subheadline background (default: light gray with 63% opacity)
    
    Dynamic calculations (all relative to smaller dimension of ad image):
    - badge_headline_spacing: 1.5% of height
    - subheadline_disclaimer_spacing: 1% of height (spacing above disclaimer)
    - headline_bg_padding: 2% of smaller dimension
    - subheadline_bg_padding: 1.5% of smaller dimension
    - headline_bg_corner_radius: 1% of width
    - subheadline_bg_corner_radius: 0.8% of width
    """
    try:
        logger.info("Starting branded ad creation with sequential overlays - subheadline above disclaimer")
        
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
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Initialize badge boundaries
        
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
            
            # Position badge at top left and store boundaries
            badge_x, badge_y = margin, margin
            badge_boundaries = {
                'x1': badge_x,
                'y1': badge_y,
                'x2': badge_x + badge_width,
                'y2': badge_y + badge_height
            }
            
            # Overlay badge using alpha composite for proper transparency
            badge_layer = Image.new('RGBA', (ad_width, ad_height), (0, 0, 0, 0))
            badge_layer.paste(badge, (int(badge_x), int(badge_y)), badge)
            composite_image = Image.alpha_composite(composite_image, badge_layer)
            logger.info(f"Badge positioned: ({badge_boundaries['x1']}, {badge_boundaries['y1']}) to ({badge_boundaries['x2']}, {badge_boundaries['y2']})")
            
        except Exception as e:
            logger.error(f"Failed to overlay badge: {e}")
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin,
                'y1': margin,
                'x2': margin + fallback_size,
                'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS - All relative to image dimensions
        text_margin = max(10, int(ad_width * 0.02))
        
        # Calculate minimum dimension for consistent padding
        min_dimension = min(ad_width, ad_height)
        
        # Spacing calculations
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))  # Spacing above disclaimer
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations - based on smaller dimension of ad image
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        subheadline_bg_corner_radius = max(3, min(16, int(ad_width * 0.008)))
        
        logger.info(f"Image dimensions: {ad_width}x{ad_height}, min dimension: {min_dimension}")
        logger.info(f"Dynamic calculations - Badge-Headline: {badge_headline_spacing}px, "
                   f"Subheadline-Disclaimer: {subheadline_disclaimer_spacing}px")
        logger.info(f"Background padding - Headline: {headline_bg_padding}px, "
                   f"Subheadline: {subheadline_bg_padding}px")
        
        # Get Inter fonts specifically
        headline_font = get_font(headline_font_size, bold=True)
        subheadline_font = get_font(subheadline_font_size, bold=False)
        disclaimer_font = get_font(disclaimer_font_size, bold=False)
        
        # Create drawing context
        draw = ImageDraw.Draw(composite_image)
        text_max_width = ad_width - (2 * text_margin)
        
        # STEP 4: Calculate headline component positioning with collision avoidance
        logger.info("Step 4: Calculating headline component positioning with collision avoidance")
        
        # Calculate headline start position (after badge + spacing)
        headline_component_start_y = badge_boundaries['y2'] + badge_headline_spacing
        headline_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Track headline background boundaries
        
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
            
            # Calculate initial background rectangle dimensions
            initial_bg_x1 = text_margin - headline_bg_padding
            initial_bg_x2 = text_margin + max_line_width + headline_bg_padding
            bg_y1 = headline_component_start_y
            bg_y2 = headline_component_start_y + total_headline_height + (2 * headline_bg_padding)
            
            # COLLISION DETECTION AND AVOIDANCE
            collision_detected = False
            if bg_y1 < badge_boundaries['y2']:  # Vertical overlap possible
                if initial_bg_x1 < badge_boundaries['x2'] and initial_bg_x2 > badge_boundaries['x1']:
                    collision_detected = True
                    logger.warning("Potential collision detected between badge and headline background")
            
            # Adjust positioning to avoid collision
            if collision_detected:
                # Move headline background to start after badge horizontally
                safe_x_start = badge_boundaries['x2'] + headline_bg_padding
                bg_x1 = safe_x_start
                bg_x2 = safe_x_start + max_line_width + (2 * headline_bg_padding)
                headline_text_x = safe_x_start + headline_bg_padding
                logger.info(f"Collision avoided: moved headline background to x={safe_x_start}")
            else:
                # No collision: use original positioning
                bg_x1 = initial_bg_x1
                bg_x2 = initial_bg_x2
                headline_text_x = text_margin
            
            # Ensure background doesn't exceed image boundaries
            bg_x1 = max(0, bg_x1)
            bg_x2 = min(ad_width, bg_x2)
            bg_y1 = max(0, bg_y1)
            bg_y2 = min(ad_height, bg_y2)
            
            headline_boundaries = {'x1': bg_x1, 'y1': bg_y1, 'x2': bg_x2, 'y2': bg_y2}
            
            # STEP 5: Draw headline background
            logger.info("Step 5: Drawing headline background")
            draw_rounded_rectangle(draw, bg_x1, bg_y1, bg_x2, bg_y2, 
                                 headline_bg_corner_radius, fill=headline_bg_color)
            logger.info(f"Headline background drawn: {bg_x1},{bg_y1} to {bg_x2},{bg_y2}")
            
            # STEP 6: Overlay headline text
            logger.info("Step 6: Overlaying headline text")
            headline_text_y = bg_y1 + headline_bg_padding
            current_y = headline_text_y
            
            for line in headline_lines:
                draw_text_simple(draw, headline_text_x, current_y, line, headline_font, 'black')
                try:
                    bbox = headline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = headline_font.getsize(line)[1]
                current_y += line_height + line_spacing
            
            logger.info(f"Headline component complete: spans from y={bg_y1} to y={bg_y2}")
        
        # STEP 7: Calculate disclaimer position first (to position subheadline above it)
        logger.info("Step 7: Calculating disclaimer position")
        disclaimer_start_y = ad_height  # Initialize
        disclaimer_boundaries = {'x1': 0, 'y1': ad_height, 'x2': ad_width, 'y2': ad_height}
        
        if disclaimer:
            disclaimer_lines = wrap_text(disclaimer, disclaimer_font, text_max_width)
            disclaimer_height = get_text_height(disclaimer_font, disclaimer_lines)
            disclaimer_margin = max(8, int(ad_height * 0.015))
            disclaimer_start_y = ad_height - disclaimer_height - disclaimer_margin
            disclaimer_boundaries = {
                'x1': 0,
                'y1': disclaimer_start_y,
                'x2': ad_width,
                'y2': ad_height
            }
            logger.info(f"Disclaimer will be positioned from y={disclaimer_start_y} to y={ad_height}")
        
        # STEP 8: Calculate subheadline component positioning (above disclaimer)
        logger.info("Step 8: Calculating subheadline component positioning above disclaimer")
        
        if subheadline:
            subheadline_lines = wrap_text(subheadline, subheadline_font, text_max_width)
            
            # Calculate subheadline text dimensions
            max_subheadline_width = 0
            total_subheadline_height = 0
            subheadline_line_spacing = max(2, int(subheadline_font_size * 0.1))
            
            for i, line in enumerate(subheadline_lines):
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    line_width = subheadline_font.getsize(line)[0]
                    line_height = subheadline_font.getsize(line)[1]
                
                max_subheadline_width = max(max_subheadline_width, line_width)
                total_subheadline_height += line_height
                if i < len(subheadline_lines) - 1:
                    total_subheadline_height += subheadline_line_spacing
            
            # Calculate subheadline position (above disclaimer)
            subheadline_component_height = total_subheadline_height + (2 * subheadline_bg_padding)
            sub_bg_y2 = disclaimer_boundaries['y1'] - subheadline_disclaimer_spacing
            sub_bg_y1 = sub_bg_y2 - subheadline_component_height
            
            # Calculate initial subheadline background rectangle dimensions
            initial_sub_bg_x1 = text_margin - subheadline_bg_padding
            initial_sub_bg_x2 = text_margin + max_subheadline_width + subheadline_bg_padding
            
            # COLLISION DETECTION WITH BADGE AND HEADLINE
            collision_with_badge = False
            collision_with_headline = False
            
            # Check collision with badge
            if sub_bg_y1 < badge_boundaries['y2']:
                if initial_sub_bg_x1 < badge_boundaries['x2'] and initial_sub_bg_x2 > badge_boundaries['x1']:
                    collision_with_badge = True
                    logger.warning("Potential collision detected between badge and subheadline background")
            
            # Check collision with headline background
            if sub_bg_y1 < headline_boundaries['y2']:
                if initial_sub_bg_x1 < headline_boundaries['x2'] and initial_sub_bg_x2 > headline_boundaries['x1']:
                    collision_with_headline = True
                    logger.warning("Potential collision detected between headline and subheadline backgrounds")
            
            # Resolve collisions
            if collision_with_badge or collision_with_headline:
                # Find the rightmost conflicting element
                safe_x_start = max(
                    badge_boundaries['x2'] if collision_with_badge else 0,
                    headline_boundaries['x2'] if collision_with_headline else 0
                ) + subheadline_bg_padding
                
                sub_bg_x1 = safe_x_start
                sub_bg_x2 = safe_x_start + max_subheadline_width + (2 * subheadline_bg_padding)
                subheadline_text_x = safe_x_start + subheadline_bg_padding
                logger.info(f"Collision avoided: moved subheadline background to x={safe_x_start}")
            else:
                # No collision: use original positioning
                sub_bg_x1 = initial_sub_bg_x1
                sub_bg_x2 = initial_sub_bg_x2
                subheadline_text_x = text_margin
            
            # Ensure background doesn't exceed image boundaries
            sub_bg_x1 = max(0, sub_bg_x1)
            sub_bg_x2 = min(ad_width, sub_bg_x2)
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            
            # STEP 9: Draw subheadline background
            logger.info("Step 9: Drawing subheadline background")
            draw_rounded_rectangle(draw, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 
                                 subheadline_bg_corner_radius, fill=subheadline_bg_color)
            logger.info(f"Subheadline background drawn: {sub_bg_x1},{sub_bg_y1} to {sub_bg_x2},{sub_bg_y2}")
            
            # STEP 10: Overlay subheadline text
            logger.info("Step 10: Overlaying subheadline text")
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
            current_y = subheadline_text_y
            
            for line in subheadline_lines:
                draw_text_simple(draw, subheadline_text_x, current_y, line, subheadline_font, 'black')
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + subheadline_line_spacing
                
            logger.info(f"Subheadline component complete: spans from y={sub_bg_y1} to y={sub_bg_y2}")
        
        # STEP 11: Overlay disclaimer text (at bottom center)
        logger.info("Step 11: Overlaying disclaimer text")
        if disclaimer:
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                draw_text_simple(draw, disclaimer_x, current_y, line, disclaimer_font,
                                     'lightgray')
                current_y += line_height
            logger.info(f"Disclaimer positioned at bottom: y={disclaimer_start_y}")
        
        logger.info("Successfully created branded ad with subheadline positioned above disclaimer")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        logger.error(f"Error details - deriv_badge_path: {deriv_badge_path}")
        logger.error(f"Error details - faded_background_path: {faded_background_path}")
        logger.error(f"Error details - headline: {headline}")
        logger.error(f"Error details - subheadline: {subheadline}")
        raise

def create_branded_ad_v4(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer,
                     headline_bg_color=(255, 255, 255, 180),  # Default: white with 70% opacity
                     subheadline_bg_color=(240, 240, 240, 160)):  # Default: light gray with 63% opacity
    """
    Create a branded advertisement by overlaying components in this exact order:
    1. Base: ad_image
    2. Overlay: faded_background (with original transparency)
    3. Overlay: deriv_badge
    4. Overlay: headline background shape (rounded rectangle) - with collision avoidance
    5. Overlay: headline text
    6. Overlay: subheadline background STRIP (full-width horizontal strip) - positioned above disclaimer
    7. Overlay: subheadline text (LEFT-ALIGNED in strip)
    8. Overlay: disclaimer text (at bottom)
    
    NEW LAYOUT: Subheadline background is a full-width strip with LEFT-ALIGNED text
    
    Parameters:
    - headline_bg_color: RGBA tuple for headline background (default: white with 70% opacity)
    - subheadline_bg_color: RGBA tuple for subheadline background strip (default: light gray with 63% opacity)
    
    Dynamic calculations (all relative to smaller dimension of ad image):
    - badge_headline_spacing: 1.5% of height
    - subheadline_disclaimer_spacing: 1% of height (spacing above disclaimer)
    - headline_bg_padding: 2% of smaller dimension
    - subheadline_bg_padding: 1.5% of smaller dimension (vertical padding only)
    - headline_bg_corner_radius: 1% of width
    - subheadline_strip_corner_radius: 0% (straight strip, no corners)
    """
    try:
        logger.info("Starting branded ad creation - subheadline as full-width strip with left-aligned text")
        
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
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Initialize badge boundaries
        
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
            
            # Position badge at top left and store boundaries
            badge_x, badge_y = margin, margin
            badge_boundaries = {
                'x1': badge_x,
                'y1': badge_y,
                'x2': badge_x + badge_width,
                'y2': badge_y + badge_height
            }
            
            # Overlay badge using alpha composite for proper transparency
            badge_layer = Image.new('RGBA', (ad_width, ad_height), (0, 0, 0, 0))
            badge_layer.paste(badge, (int(badge_x), int(badge_y)), badge)
            composite_image = Image.alpha_composite(composite_image, badge_layer)
            logger.info(f"Badge positioned: ({badge_boundaries['x1']}, {badge_boundaries['y1']}) to ({badge_boundaries['x2']}, {badge_boundaries['y2']})")
            
        except Exception as e:
            logger.error(f"Failed to overlay badge: {e}")
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin,
                'y1': margin,
                'x2': margin + fallback_size,
                'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS - All relative to image dimensions
        text_margin = max(10, int(ad_width * 0.02))
        
        # Calculate minimum dimension for consistent padding
        min_dimension = min(ad_width, ad_height)
        
        # Spacing calculations
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))  # Spacing above disclaimer
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))  # Only vertical padding for strip
        
        # Corner radius calculations
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        # Subheadline strip has no corner radius (straight strip)
        subheadline_strip_corner_radius = 0
        
        logger.info(f"Image dimensions: {ad_width}x{ad_height}, min dimension: {min_dimension}")
        logger.info(f"Dynamic calculations - Badge-Headline: {badge_headline_spacing}px, "
                   f"Subheadline-Disclaimer: {subheadline_disclaimer_spacing}px")
        logger.info(f"Background padding - Headline: {headline_bg_padding}px, "
                   f"Subheadline strip vertical padding: {subheadline_bg_padding}px")
        
        # Get Inter fonts specifically
        headline_font = get_font(headline_font_size, bold=True)
        subheadline_font = get_font(subheadline_font_size, bold=False)
        disclaimer_font = get_font(disclaimer_font_size, bold=False)
        
        # Create drawing context
        draw = ImageDraw.Draw(composite_image)
        text_max_width = ad_width - (2 * text_margin)
        
        # STEP 4: Calculate headline component positioning with collision avoidance
        logger.info("Step 4: Calculating headline component positioning with collision avoidance")
        
        # Calculate headline start position (after badge + spacing)
        headline_component_start_y = badge_boundaries['y2'] + badge_headline_spacing
        headline_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}  # Track headline background boundaries
        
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
            
            # Calculate initial background rectangle dimensions
            initial_bg_x1 = text_margin - headline_bg_padding
            initial_bg_x2 = text_margin + max_line_width + headline_bg_padding
            bg_y1 = headline_component_start_y
            bg_y2 = headline_component_start_y + total_headline_height + (2 * headline_bg_padding)
            
            # COLLISION DETECTION AND AVOIDANCE
            collision_detected = False
            if bg_y1 < badge_boundaries['y2']:  # Vertical overlap possible
                if initial_bg_x1 < badge_boundaries['x2'] and initial_bg_x2 > badge_boundaries['x1']:
                    collision_detected = True
                    logger.warning("Potential collision detected between badge and headline background")
            
            # Adjust positioning to avoid collision
            if collision_detected:
                # Move headline background to start after badge horizontally
                safe_x_start = badge_boundaries['x2'] + headline_bg_padding
                bg_x1 = safe_x_start
                bg_x2 = safe_x_start + max_line_width + (2 * headline_bg_padding)
                headline_text_x = safe_x_start + headline_bg_padding
                logger.info(f"Collision avoided: moved headline background to x={safe_x_start}")
            else:
                # No collision: use original positioning
                bg_x1 = initial_bg_x1
                bg_x2 = initial_bg_x2
                headline_text_x = text_margin
            
            # Ensure background doesn't exceed image boundaries
            bg_x1 = max(0, bg_x1)
            bg_x2 = min(ad_width, bg_x2)
            bg_y1 = max(0, bg_y1)
            bg_y2 = min(ad_height, bg_y2)
            
            headline_boundaries = {'x1': bg_x1, 'y1': bg_y1, 'x2': bg_x2, 'y2': bg_y2}
            
            # STEP 5: Draw headline background
            logger.info("Step 5: Drawing headline background")
            draw_rounded_rectangle(draw, bg_x1, bg_y1, bg_x2, bg_y2, 
                                 headline_bg_corner_radius, fill=headline_bg_color)
            logger.info(f"Headline background drawn: {bg_x1},{bg_y1} to {bg_x2},{bg_y2}")
            
            # STEP 6: Overlay headline text
            logger.info("Step 6: Overlaying headline text")
            headline_text_y = bg_y1 + headline_bg_padding
            current_y = headline_text_y
            
            for line in headline_lines:
                draw_text_simple(draw, headline_text_x, current_y, line, headline_font, 'black')
                try:
                    bbox = headline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = headline_font.getsize(line)[1]
                current_y += line_height + line_spacing
            
            logger.info(f"Headline component complete: spans from y={bg_y1} to y={bg_y2}")
        
        # STEP 7: Calculate disclaimer position first (to position subheadline above it)
        logger.info("Step 7: Calculating disclaimer position")
        disclaimer_start_y = ad_height  # Initialize
        disclaimer_boundaries = {'x1': 0, 'y1': ad_height, 'x2': ad_width, 'y2': ad_height}
        
        if disclaimer:
            disclaimer_lines = wrap_text(disclaimer, disclaimer_font, text_max_width)
            disclaimer_height = get_text_height(disclaimer_font, disclaimer_lines)
            disclaimer_margin = max(8, int(ad_height * 0.015))
            disclaimer_start_y = ad_height - disclaimer_height - disclaimer_margin
            disclaimer_boundaries = {
                'x1': 0,
                'y1': disclaimer_start_y,
                'x2': ad_width,
                'y2': ad_height
            }
            logger.info(f"Disclaimer will be positioned from y={disclaimer_start_y} to y={ad_height}")
        
        # STEP 8: Calculate subheadline STRIP positioning (full-width above disclaimer)
        logger.info("Step 8: Calculating subheadline strip positioning (full-width)")
        
        if subheadline:
            subheadline_lines = wrap_text(subheadline, subheadline_font, text_max_width)
            
            # Calculate subheadline text dimensions
            max_subheadline_width = 0
            total_subheadline_height = 0
            subheadline_line_spacing = max(2, int(subheadline_font_size * 0.1))
            
            for i, line in enumerate(subheadline_lines):
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    line_width = subheadline_font.getsize(line)[0]
                    line_height = subheadline_font.getsize(line)[1]
                
                max_subheadline_width = max(max_subheadline_width, line_width)
                total_subheadline_height += line_height
                if i < len(subheadline_lines) - 1:
                    total_subheadline_height += subheadline_line_spacing
            
            # Calculate subheadline strip position (full-width, above disclaimer)
            subheadline_strip_height = total_subheadline_height + (2 * subheadline_bg_padding)
            sub_bg_y2 = disclaimer_boundaries['y1'] - subheadline_disclaimer_spacing
            sub_bg_y1 = sub_bg_y2 - subheadline_strip_height
            
            # FULL-WIDTH STRIP - spans entire image width
            sub_bg_x1 = 0
            sub_bg_x2 = ad_width
            
            # Text positioning within the strip (LEFT-ALIGNED using text_margin)
            subheadline_text_x = text_margin
            
            # Ensure strip doesn't exceed image boundaries (vertical only)
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            
            # STEP 9: Draw subheadline background strip
            logger.info("Step 9: Drawing subheadline background strip (full-width)")
            # Use rectangle instead of rounded rectangle for straight strip
            draw.rectangle([sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2], fill=subheadline_bg_color)
            logger.info(f"Subheadline strip drawn: {sub_bg_x1},{sub_bg_y1} to {sub_bg_x2},{sub_bg_y2}")
            
            # STEP 10: Overlay subheadline text (LEFT-ALIGNED in strip)
            logger.info("Step 10: Overlaying subheadline text (left-aligned)")
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
            current_y = subheadline_text_y
            
            for line in subheadline_lines:
                # Left-align each line using consistent text_margin
                draw_text_simple(draw, subheadline_text_x, current_y, line, subheadline_font, 'black')
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + subheadline_line_spacing
                
            logger.info(f"Subheadline strip complete: spans from y={sub_bg_y1} to y={sub_bg_y2} with left-aligned text")
        
        # STEP 11: Overlay disclaimer text (at bottom center)
        logger.info("Step 11: Overlaying disclaimer text")
        if disclaimer:
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                draw_text_simple(draw, disclaimer_x, current_y, line, disclaimer_font,
                                     'lightgray')
                current_y += line_height
            logger.info(f"Disclaimer positioned at bottom: y={disclaimer_start_y}")
        
        logger.info("Successfully created branded ad with full-width subheadline strip and left-aligned text")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        logger.error(f"Error details - deriv_badge_path: {deriv_badge_path}")
        logger.error(f"Error details - faded_background_path: {faded_background_path}")
        logger.error(f"Error details - headline: {headline}")
        logger.error(f"Error details - subheadline: {subheadline}")
        raise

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

def create_branded_ad_v5(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer,
                     headline_bg_color=(255, 255, 255, 128),  # More transparent: white with 50% opacity
                     subheadline_bg_color=(240, 240, 240, 102)):  # More transparent: light gray with 40% opacity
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
    """
    try:
        logger.info("Starting branded ad creation with proper transparency support")
        
        # Input validation
        if not ad_image_base64:
            raise ValueError("Ad image base64 string is required")
        
        # STEP 1: Load the base ad image
        logger.info("Step 1: Loading base ad image")
        ad_image = base64_to_image(ad_image_base64)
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
            faded_bg_full_path = resolve_asset_path(faded_background_path)
            faded_bg = Image.open(faded_bg_full_path).convert('RGBA')
            faded_bg = faded_bg.resize((ad_width, ad_height), Image.Resampling.LANCZOS)
            composite_image = Image.alpha_composite(composite_image, faded_bg)
            logger.info("Faded background successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay faded background: {e}")
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}
        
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
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin, 'y1': margin,
                'x2': margin + fallback_size, 'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS
        text_margin = max(10, int(ad_width * 0.02))
        min_dimension = min(ad_width, ad_height)
        
        # Spacing calculations
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        
        logger.info(f"Transparency settings - Headline: RGBA{headline_bg_color}, Subheadline: RGBA{subheadline_bg_color}")
        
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
            
            # Draw TRANSPARENT headline background using alpha compositing
            logger.info(f"Drawing transparent headline background with opacity {headline_bg_color[3]}/255")
            composite_image = draw_transparent_rounded_rectangle(
                composite_image, bg_x1, bg_y1, bg_x2, bg_y2, 
                headline_bg_corner_radius, headline_bg_color
            )
            
            # Draw headline text
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            headline_text_y = bg_y1 + headline_bg_padding
            current_y = headline_text_y
            
            for line in headline_lines:
                draw_text_simple(text_draw, headline_text_x, current_y, line, headline_font, 'black')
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
            
            # Calculate strip position (full-width, above disclaimer)
            subheadline_strip_height = total_subheadline_height + (2 * subheadline_bg_padding)
            sub_bg_y2 = disclaimer_start_y - subheadline_disclaimer_spacing
            sub_bg_y1 = sub_bg_y2 - subheadline_strip_height
            
            # Full-width strip coordinates
            sub_bg_x1 = 0
            sub_bg_x2 = ad_width
            
            # Ensure strip is within image boundaries
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            
            # Draw TRANSPARENT subheadline background strip using alpha compositing
            logger.info(f"Drawing transparent subheadline strip with opacity {subheadline_bg_color[3]}/255")
            composite_image = draw_transparent_rectangle(
                composite_image, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 
                subheadline_bg_color
            )
            
            # Draw subheadline text (left-aligned)
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            subheadline_text_x = text_margin
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
            current_y = subheadline_text_y
            
            for line in subheadline_lines:
                draw_text_simple(text_draw, subheadline_text_x, current_y, line, subheadline_font, 'black')
                try:
                    bbox = subheadline_font.getbbox(line)
                    line_height = bbox[3] - bbox[1]
                except:
                    line_height = subheadline_font.getsize(line)[1]
                current_y += line_height + subheadline_line_spacing
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info(f"Transparent subheadline strip complete: y={sub_bg_y1} to y={sub_bg_y2}")
        
        # STEP 11: Draw disclaimer text
        logger.info("Step 11: Drawing disclaimer text")
        if disclaimer:
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                draw_text_simple(text_draw, disclaimer_x, current_y, line, disclaimer_font, 'lightgray')
                current_y += line_height
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info("Disclaimer text complete")
        
        logger.info("Successfully created branded ad with proper semi-transparent backgrounds")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        raise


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

def create_branded_ad_v6(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer,
                     headline_bg_color=(255, 255, 255, 128),  # More transparent: white with 50% opacity
                     subheadline_bg_color=(240, 240, 240, 102)):  # More transparent: light gray with 40% opacity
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
    """
    try:
        # logger.info("Starting branded ad creation with proper transparency support")
        
        # Input validation
        if not ad_image_base64:
            raise ValueError("Ad image base64 string is required")
        
        # STEP 1: Load the base ad image
        # logger.info("Step 1: Loading base ad image")
        ad_image = base64_to_image(ad_image_base64)
        ad_image_color_palette = generate_color_palette_simple(ad_image, 10)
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
            faded_bg_full_path = resolve_asset_path(faded_background_path)
            faded_bg = Image.open(faded_bg_full_path).convert('RGBA')
            faded_bg = faded_bg.resize((ad_width, ad_height), Image.Resampling.LANCZOS)
            composite_image = Image.alpha_composite(composite_image, faded_bg)
            logger.info("Faded background successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay faded background: {e}")
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}
        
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
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin, 'y1': margin,
                'x2': margin + fallback_size, 'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS
        text_margin = max(10, int(ad_width * 0.02))
        min_dimension = min(ad_width, ad_height)
        
        # Spacing calculations
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        
        logger.info(f"Transparency settings - Headline: RGBA{headline_bg_color}, Subheadline: RGBA{subheadline_bg_color}")
        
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
            headline_box_region_ad_image_color_palette = get_dominant_color_from_region(ad_image, bg_x1, bg_y1, bg_x2, bg_y2, 10)
            logger.info(f"Headline box region ad image color palette: {headline_box_region_ad_image_color_palette}")
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0)], headline_box_region_ad_image_color_palette)
            logger.info(f"Headline box region ad image color palette contrast: {headline_box_region_ad_image_color_palette_contrast}")
            if headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(headline_box_region_ad_image_color_palette)//2):
                headline_text_color = (0,0,0)
                headline_bg_color = (0,0,0,0)
            else:
                # Compute using color palette from ad_image_color_palette with highest contrast
                headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette, headline_box_region_ad_image_color_palette)
                if headline_box_region_ad_image_color_palette_contrast[0][-1] >= len(ad_image_color_palette):
                    # Use ad_image_color_palette if possible
                    headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_bg_color = (0,0,0,0)
                else:
                    # Case 1: Use Coral Red if Coral Red is there + white text
                    # Case 2: Use the background color from the color palette with highest contrast
                    # Use the background color from the color palette with highest contrast
                    # Set Headline Text color to either black or white
                    headline_bg_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0), (255,255,255)], [headline_bg_color])
                    headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_bg_color +=(128, )
                    
            
            # Draw TRANSPARENT headline background using alpha compositing
            # logger.info(f"Drawing transparent headline background with opacity {headline_bg_color[3]}/255")
            composite_image = draw_transparent_rounded_rectangle(
                composite_image, bg_x1, bg_y1, bg_x2, bg_y2, 
                headline_bg_corner_radius, headline_bg_color
            )
            
            # Draw headline text
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            headline_text_y = bg_y1 + headline_bg_padding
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
            
            # Calculate strip position (full-width, above disclaimer)
            subheadline_strip_height = total_subheadline_height + (2 * subheadline_bg_padding)
            sub_bg_y2 = disclaimer_start_y - subheadline_disclaimer_spacing
            sub_bg_y1 = sub_bg_y2 - subheadline_strip_height
            
            # Full-width strip coordinates
            sub_bg_x1 = 0
            sub_bg_x2 = ad_width
            
            # Ensure strip is within image boundaries
            sub_bg_y1 = max(0, sub_bg_y1)
            sub_bg_y2 = min(ad_height, sub_bg_y2)
            

            # TODO: TO MIGRATE
            # 1 Compute the color at the headline box region
            sub_headline_box_region_ad_image_color_palette = get_dominant_color_from_region(ad_image, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 10)
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            sub_headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0), (255, 255, 255)], sub_headline_box_region_ad_image_color_palette)
            if sub_headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(sub_headline_box_region_ad_image_color_palette)):
                subheadline_text_color = sub_headline_box_region_ad_image_color_palette_contrast[0][0]
                subheadline_bg_color = (0,0,0,0) # Transparent, remove the strip
            else:
                # TODO: Add Grey Transparent Strip to the subheadline region
                # 1 COmpute if the region is dark, if so, use white transparent strip, else use black transparent strip
                if is_majority_dark(sub_headline_box_region_ad_image_color_palette):
                    subheadline_bg_color = (255, 255, 255, 150) # White transparent strip
                    subheadline_text_color = (0,0,0)
                else:
                    subheadline_bg_color = (0, 0, 0, 150) # Black transparent strip
                    subheadline_text_color = (255, 255, 255)
                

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
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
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
        
        # STEP 11: Draw disclaimer text
        logger.info("Step 11: Drawing disclaimer text")
        if disclaimer:
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            current_y = disclaimer_start_y
            for line in disclaimer_lines:
                try:
                    bbox = disclaimer_font.getbbox(line)
                    text_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                except:
                    text_width = disclaimer_font.getsize(line)[0]
                    line_height = disclaimer_font.getsize(line)[1]
                
                disclaimer_x = (ad_width - text_width) // 2
                draw_text_simple(text_draw, disclaimer_x, current_y, line, disclaimer_font, 'lightgray')
                current_y += line_height
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info("Disclaimer text complete")
        
        logger.info("Successfully created branded ad with proper semi-transparent backgrounds")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        raise


def create_branded_ad(ad_image_base64, deriv_badge_path, faded_background_path, 
                     headline, subheadline, disclaimer,
                     headline_bg_color=(255, 255, 255, 128),  # More transparent: white with 50% opacity
                     subheadline_bg_color=(240, 240, 240, 102)):  # More transparent: light gray with 40% opacity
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
    """
    try:
        # logger.info("Starting branded ad creation with proper transparency support")
        
        # Input validation
        if not ad_image_base64:
            raise ValueError("Ad image base64 string is required")
        
        # STEP 1: Load the base ad image
        # logger.info("Step 1: Loading base ad image")
        ad_image = base64_to_image(ad_image_base64)
        ad_image_color_palette = generate_color_palette_simple(ad_image, 10)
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
            faded_bg_full_path = resolve_asset_path(faded_background_path)
            faded_bg = Image.open(faded_bg_full_path).convert('RGBA')
            faded_bg = faded_bg.resize((ad_width, ad_height), Image.Resampling.LANCZOS)
            composite_image = Image.alpha_composite(composite_image, faded_bg)
            logger.info("Faded background successfully overlaid")
        except Exception as e:
            logger.error(f"Failed to overlay faded background: {e}")
        
        # STEP 3: Overlay deriv badge and store its boundaries
        logger.info("Step 3: Overlaying deriv badge and calculating boundaries")
        badge_boundaries = {'x1': 0, 'y1': 0, 'x2': 0, 'y2': 0}
        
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
            # Set fallback badge boundaries
            margin = max(10, int(ad_width * 0.04))
            fallback_size = int(min(ad_width * 0.15, ad_height * 0.15))
            badge_boundaries = {
                'x1': margin, 'y1': margin,
                'x2': margin + fallback_size, 'y2': margin + fallback_size
            }
        
        # DYNAMIC CALCULATIONS
        text_margin = max(10, int(ad_width * 0.02))
        min_dimension = min(ad_width, ad_height)
        
        # Spacing calculations
        badge_headline_spacing = max(12, int(ad_height * 0.015))
        subheadline_disclaimer_spacing = max(8, int(ad_height * 0.01))
        
        # Font sizes relative to image size
        headline_font_size = max(16, int(ad_width * 0.05))
        subheadline_font_size = max(14, int(ad_width * 0.035))
        disclaimer_font_size = max(10, int(ad_width * 0.025))
        
        # Background padding calculations
        headline_bg_padding = max(8, int(min_dimension * 0.02))
        subheadline_bg_padding = max(6, int(min_dimension * 0.015))
        
        # Corner radius calculations
        headline_bg_corner_radius = max(4, min(20, int(ad_width * 0.01)))
        
        logger.info(f"Transparency settings - Headline: RGBA{headline_bg_color}, Subheadline: RGBA{subheadline_bg_color}")
        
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
            headline_box_region_ad_image_color_palette = get_dominant_color_from_region(ad_image, bg_x1, bg_y1, bg_x2, bg_y2, 10)
            logger.info(f"Headline box region ad image color palette: {headline_box_region_ad_image_color_palette}")
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0)], headline_box_region_ad_image_color_palette)
            logger.info(f"Headline box region ad image color palette contrast: {headline_box_region_ad_image_color_palette_contrast}")
            if headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(headline_box_region_ad_image_color_palette)//2):
                headline_text_color = (0,0,0)
                headline_bg_color = (0,0,0,0)
            else:
                # Compute using color palette from ad_image_color_palette with highest contrast
                headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors(ad_image_color_palette, headline_box_region_ad_image_color_palette)
                if headline_box_region_ad_image_color_palette_contrast[0][-1] >= len(ad_image_color_palette):
                    # Use ad_image_color_palette if possible
                    headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_bg_color = (0,0,0,0)
                else:
                    # Case 1: Use Coral Red if Coral Red is there + white text
                    # Case 2: Use the background color from the color palette with highest contrast
                    # Use the background color from the color palette with highest contrast
                    # Set Headline Text color to either black or white
                    headline_bg_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0), (255,255,255)], [headline_bg_color])
                    headline_text_color = headline_box_region_ad_image_color_palette_contrast[0][0]
                    headline_bg_color +=(128, )
                    
            
            # Draw TRANSPARENT headline background using alpha compositing
            # logger.info(f"Drawing transparent headline background with opacity {headline_bg_color[3]}/255")
            composite_image = draw_transparent_rounded_rectangle(
                composite_image, bg_x1, bg_y1, bg_x2, bg_y2, 
                headline_bg_corner_radius, headline_bg_color
            )
            
            # Draw headline text
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            headline_text_y = bg_y1 + headline_bg_padding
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
            
            # Calculate spacing between headline and subheadline
            headline_subheadline_spacing = max(10, int(ad_height * 0.02))
            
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
            sub_headline_box_region_ad_image_color_palette = get_dominant_color_from_region(ad_image, sub_bg_x1, sub_bg_y1, sub_bg_x2, sub_bg_y2, 10)
            # 2 Check if Black Headline can be used directly without headline_bg, else use color palette from ad_image_color_palette with highest contrast, set headline box to be fully transparent
            sub_headline_box_region_ad_image_color_palette_contrast = get_high_contrast_colors([(0,0,0), (255, 255, 255)], sub_headline_box_region_ad_image_color_palette)
            if sub_headline_box_region_ad_image_color_palette_contrast[0][-1] >= (len(sub_headline_box_region_ad_image_color_palette)):
                subheadline_text_color = sub_headline_box_region_ad_image_color_palette_contrast[0][0]
                subheadline_bg_color = (0,0,0,0) # Transparent, remove the strip
            else:
                # TODO: Add Grey Transparent Strip to the subheadline region
                # 1 COmpute if the region is dark, if so, use white transparent strip, else use black transparent strip
                if is_majority_dark(sub_headline_box_region_ad_image_color_palette):
                    subheadline_bg_color = (255, 255, 255, 150) # White transparent strip
                    subheadline_text_color = (0,0,0)
                else:
                    subheadline_bg_color = (0, 0, 0, 150) # Black transparent strip
                    subheadline_text_color = (255, 255, 255)
            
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
            subheadline_text_y = sub_bg_y1 + subheadline_bg_padding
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
            
            # Select the color with best contrast
            if disclaimer_box_region_ad_image_color_palette_contrast:
                disclaimer_text_color = disclaimer_box_region_ad_image_color_palette_contrast[0][0]
                
                # If the best contrast is still poor, check if we need a background
                if disclaimer_box_region_ad_image_color_palette_contrast[0][-1] < (len(disclaimer_box_region_ad_image_color_palette) // 2):
                    # Poor contrast - might need a subtle background
                    # Check if region is dark or light
                    if is_majority_dark(disclaimer_box_region_ad_image_color_palette):
                        disclaimer_text_color = (255, 255, 255)  # White text for dark backgrounds
                    else:
                        disclaimer_text_color = (0, 0, 0)  # Black text for light backgrounds
                
                logger.info(f"Selected disclaimer text color: {disclaimer_text_color}")
            else:
                # Fallback to light gray
                disclaimer_text_color = 'lightgray'
            
            # Now draw the disclaimer text with the determined color
            text_layer = Image.new('RGBA', composite_image.size, (0, 0, 0, 0))
            text_draw = ImageDraw.Draw(text_layer)
            
            for box in disclaimer_boxes:
                draw_text_simple(text_draw, box['x'], box['y'], box['line'], 
                                disclaimer_font, disclaimer_text_color)
            
            composite_image = Image.alpha_composite(composite_image, text_layer)
            logger.info(f"Disclaimer text complete with color: {disclaimer_text_color}")
        
        logger.info("Successfully created branded ad with proper semi-transparent backgrounds")
        return image_to_base64(composite_image)
        
    except Exception as e:
        logger.error(f"Critical error creating branded ad: {e}")
        raise