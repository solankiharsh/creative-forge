from typing import Optional, Dict, Any, Union
from services.db_service import db_service

async def find_next_best_element_position(canvas_data, max_num_per_row=4, spacing=20):
    """
    Calculates the next best position for a new element on the canvas.
    
    Uses a robust row detection algorithm that:
    - Groups elements into rows based on vertical overlap
    - Places new elements side-by-side in existing rows (up to max_num_per_row)
    - Starts new rows when current row is full
    - Aligns elements to top of row for visual consistency
    - Prevents overlaps with existing elements
    
    Args:
        canvas_data: Canvas data dict with 'elements' key, or nested {'data': {'elements': [...]}}
        max_num_per_row: Maximum number of elements per row (default: 4)
        spacing: Spacing between elements in pixels (default: 20)
    
    Returns:
        Tuple of (x, y) coordinates for the new element
    """
    # Handle both direct canvas_data and nested data structure
    if isinstance(canvas_data, dict) and "data" in canvas_data and "elements" not in canvas_data:
        # Canvas data is nested: {"data": {"elements": [...]}}
        elements = canvas_data.get("data", {}).get("elements", [])
    else:
        # Canvas data is flat: {"elements": [...]}
        elements = canvas_data.get("elements", []) if isinstance(canvas_data, dict) else []
    
    # Filter to only media elements (images, videos, embeddables) that are not deleted
    media_elements = [
        e for e in elements 
        if isinstance(e, dict) and e.get("type") in ["image", "embeddable", "video"] and not e.get("isDeleted")
    ]

    # Empty canvas: place first element at origin with small offset for visual spacing
    if not media_elements:
        initial_offset = spacing
        print(f"📐 Positioning: Empty canvas, placing at ({initial_offset}, {initial_offset})")
        return initial_offset, initial_offset
    
    print(f"📐 Positioning: Found {len(media_elements)} media elements, calculating next position...")

    # Sort elements by their top-left corner (y first for row detection, then x for ordering)
    media_elements.sort(key=lambda e: (e.get("y", 0), e.get("x", 0)))

    # Group elements into rows based on vertical overlap
    # This is more accurate than center-based detection
    rows = []
    for element in media_elements:
        y = element.get("y", 0)
        height = element.get("height", 0) or 200  # Default height if missing/invalid
        
        placed = False
        for row in rows:
            # Check if this element vertically overlaps with any element in the row
            # Two elements overlap if: max(y1, y2) < min(y1+h1, y2+h2)
            for r in row:
                r_y = r.get("y", 0)
                r_height = r.get("height", 0) or 200
                
                # Check for vertical overlap
                if max(y, r_y) < min(y + height, r_y + r_height):
                    row.append(element)
                    placed = True
                    break
            if placed:
                break
        
        if not placed:
            rows.append([element])

    # Sort rows by their topmost y-coordinate (top row first)
    rows.sort(key=lambda row: min(e.get("y", 0) for e in row))

    if not rows:
        return spacing, spacing

    # Get the last (bottommost) row
    last_row = rows[-1]
    # Sort elements in the row by x position (left to right)
    last_row.sort(key=lambda e: e.get("x", 0))

    # Check if we can add to the current row
    if len(last_row) < max_num_per_row:
        # Add to the last row - place side by side
        rightmost_element = last_row[-1]
        rightmost_x = rightmost_element.get("x", 0)
        rightmost_width = rightmost_element.get("width", 0) or 200  # Default width if missing
        
        new_x = rightmost_x + rightmost_width + spacing
        # Align with the top of the last row for visual consistency
        new_y = min(e.get("y", 0) for e in last_row)
        
        # Verify no overlap with existing elements
        for existing in media_elements:
            ex_x = existing.get("x", 0)
            ex_y = existing.get("y", 0)
            ex_width = existing.get("width", 0) or 200
            ex_height = existing.get("height", 0) or 200
            
            # Check if new position would overlap
            if (new_x < ex_x + ex_width and new_x + 200 > ex_x and
                new_y < ex_y + ex_height and new_y + 200 > ex_y):
                # Overlap detected - start new row instead
                print(f"⚠️ Overlap detected at ({new_x}, {new_y}), starting new row instead")
                # Fall through to new row logic
                break
        else:
            # No overlap, use calculated position
            print(f"📐 Positioning: Adding to existing row ({len(last_row)}/{max_num_per_row}), position: x={new_x}, y={new_y}")
            return new_x, new_y

    # Start a new row (either row is full or overlap detected)
    new_x = spacing  # Start with spacing from left edge
    
    # Position below the entire last row - find the bottom of the tallest element
    bottom_of_last_row = max(
        (e.get("y", 0) + (e.get("height", 0) or 200)) for e in last_row
    )
    
    new_y = bottom_of_last_row + spacing
    
    print(f"📐 Positioning: Starting new row (row {len(rows) + 1}), position: x={new_x}, y={new_y}")
    print(f"   Last row bottom: {bottom_of_last_row}, spacing: {spacing}")

    return new_x, new_y