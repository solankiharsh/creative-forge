# Frame-Based Content Generation - Implementation Plan (Inline UI Approach)

## Overview
Add the ability to generate images and videos inside frames on the canvas with an inline UI that's always visible at the bottom of each frame.

## Architecture Change
**Initial Approach:** Dialog-based UI with popbar button
**New Approach:** Inline controls embedded in each frame (like the screenshots provided)

---

## Implementation Tasks

### ✅ Phase 1: Core Frame UI Components

- [x] Created `FrameControls.tsx` - Inline control panel with all generation options
- [x] Created `FrameControlsOverlay.tsx` - Detects frames and positions control panels
- [x] Integrated `FrameControlsOverlay` into main canvas view
- [x] Added Upload Image button (placeholder UI)
- [x] Added Image/Video toggle buttons
- [x] Added Model selector dropdown (filtered by content type)
- [x] Added Aspect ratio selector
- [x] Added Prompt input field
- [x] Added Generate button with loading states

### ✅ Phase 2: Event System

- [x] Frame generation event already defined in `event.ts`
- [x] `ChatFrameGenerator.tsx` already handles frame generation events
- [x] Event emitted from FrameControls on Generate click
- [x] Frame metadata embedded in prompt for backend

### ✅ Phase 3: Backend Integration

- [x] `extract_frame_metadata()` already exists in `image_canvas_utils.py`
- [x] `calculate_fitted_dimensions()` already exists for content sizing
- [x] Image generation already supports frame positioning
- [x] Video generation already supports frame positioning
- [x] Socket events already include frame context

### ✅ Phase 4: UI/UX Polish

- [x] Controls positioned at bottom of frames
- [x] Always visible (no selection required)
- [x] Separate image/video model lists
- [x] Toast notifications for generation start
- [x] Loading states and error handling
- [x] Clean, compact UI that fits in frame

### ✅ Phase 5: Cleanup

- [x] Removed old `CanvasFrameGenerator.tsx` (popbar button)
- [x] Removed old `FrameGeneratorDialog.tsx` (modal dialog)
- [x] Cleaned up popbar code to remove frame-related logic
- [x] Fixed linter errors
- [x] Removed unused imports

---

## Current Status: ✅ **READY FOR TESTING**

All core functionality is implemented. The frame controls should now appear at the bottom of every frame on the canvas.

### What to Test:

1. **Frame Tool**: Draw a frame using the 'F' key or frame tool from toolbar
2. **Inline Controls**: Controls should appear at bottom of frame automatically
3. **Image Generation**: 
   - Toggle to Image mode
   - Select an image model (Nano Banana, Seedream 4, GPT Image, Flux Kontext Max)
   - Enter prompt
   - Click Generate
4. **Video Generation**:
   - Toggle to Video mode
   - Select a video model (Sora2, Kling 2.1, Hailuo, etc.)
   - Enter prompt
   - Adjust duration if needed
   - Click Generate
5. **Aspect Ratio**: Test different aspect ratios (auto, 1:1, 16:9, etc.)
6. **Multiple Frames**: Test with multiple frames on canvas
7. **Zoom/Pan**: Test that controls stay positioned correctly when zooming/panning

---

## Technical Architecture

### Frontend Components

```
canvas.$id.tsx
  ├─ CanvasExcali (Excalidraw canvas)
  ├─ CanvasMenu (toolbar)
  ├─ CanvasPopbarWrapper (image selection, magic generate)
  └─ FrameControlsOverlay (NEW)
       └─ FrameControls (NEW) - renders for each frame
            ├─ Upload Image button
            ├─ Image/Video toggle
            ├─ Model selector
            ├─ Aspect ratio selector
            ├─ Prompt input
            └─ Generate button
```

### Event Flow

```
User enters prompt → FrameControls emits Canvas::FrameGenerate event
    ↓
ChatFrameGenerator listens for event
    ↓
Embeds frame metadata in prompt (XML tags)
    ↓
Sends to backend via sendMessages API
    ↓
Backend extracts frame metadata from prompt
    ↓
Generates content with provider
    ↓
Calculates fitted dimensions for frame
    ↓
Creates element positioned inside frame
    ↓
Emits Socket::Session::ImageGenerated or VideoGenerated
    ↓
Frontend receives event and updates canvas
```

### Frame Metadata Format

Frame context is embedded in the prompt using XML-like tags:

```xml
<frame_generation>
<frame_id>element-123</frame_id>
<frame_x>100</frame_x>
<frame_y>200</frame_y>
<frame_width>800</frame_width>
<frame_height>600</frame_height>
</frame_generation>
<aspect_ratio>16:9</aspect_ratio>
<duration>5</duration>
```

Backend uses regex to extract these values and position content accordingly.

---

## Review Section

### What Was Built

A complete **inline frame-based content generation system** that allows users to generate images and videos directly inside frames on the canvas. Unlike the original dialog-based approach, this uses persistent controls embedded at the bottom of each frame.

**Key Features:**
- 🖼️ **Always-visible controls** - No need to select the frame first
- 🎨 **Image/Video toggle** - Switch between content types easily
- 🤖 **Smart model filtering** - Shows only relevant models for selected type
- 📐 **Aspect ratio control** - Auto-fit to frame or use standard ratios
- ⏱️ **Duration control** - For video generation
- 🎯 **Intelligent positioning** - Content automatically fits within frame bounds

### How It Works (ELI16)

**Think of frames like picture frames on a wall:**

1. **You draw a frame** on the canvas using the Frame tool (press 'F')
2. **Controls appear automatically** at the bottom of the frame - like a control panel
3. **You choose what to create**: Image or Video
4. **You pick a model**: Different AI models are good at different things
5. **You describe what you want**: Type it in the prompt box
6. **Click Generate**: The AI creates content that fits perfectly inside your frame

**Behind the scenes:**
- Your description gets sent to our backend server with the frame's size and position
- The backend asks the AI model (like Nano Banana or Sora2) to create the content
- When the AI finishes, it calculates the perfect size to fit your frame
- The image or video appears inside the frame automatically
- Everything is saved to the canvas so you don't lose your work

### Key Decisions Made

1. **Inline UI over Modal Dialog**
   - **Why:** Better UX - no extra clicks, always visible, feels integrated
   - **Trade-off:** Takes up space in frame, but worth it for accessibility

2. **Filter Models by Content Type**
   - **Why:** Showing video models when user selects image is confusing
   - **Implementation:** Separate lists based on tool.type === 'image' | 'video'

3. **Embed Frame Metadata in Prompt**
   - **Why:** Reuse existing message API, no backend API changes needed
   - **Format:** XML-like tags that backend can parse with regex
   - **Benefit:** Backward compatible, no schema changes

4. **Calculate Fitted Dimensions on Backend**
   - **Why:** Content sizing logic already exists there for images/videos
   - **Algorithm:** Maintain aspect ratio, scale to fit frame bounds
   - **Benefit:** Consistent behavior across image and video

5. **Always Show Controls (No Selection Required)**
   - **Why:** Matches user's screenshot expectations, more discoverable
   - **Implementation:** Overlay positioned absolutely within frame bounds
   - **Benefit:** Users immediately see they can generate in frames

### Known Limitations

1. **Upload Image Button**: Currently a placeholder - needs file upload implementation
2. **No "Generating..." Overlay**: Frame doesn't show visual feedback during generation
3. **No Frame Highlighting**: Users might not know which frame is generating
4. **Multiple Generations**: If user clicks generate multiple times, may create confusion
5. **Zoom Performance**: With many frames, rendering many control panels might impact performance
6. **Mobile/Touch**: Controls might be too small on mobile devices

### Future Improvements

1. **Implement File Upload**: Allow users to upload reference images for generation
2. **Add Generation Progress**: Show spinner or progress bar on frame during generation
3. **Frame History**: Show thumbnails of previously generated content in this frame
4. **Batch Generation**: Generate in multiple frames at once
5. **Templates**: Pre-fill frames with common prompts (e.g., "Product photo", "Logo")
6. **Keyboard Shortcuts**: Quick actions like Cmd+Enter to generate
7. **Frame Presets**: Quick size buttons (Instagram post, YouTube thumbnail, etc.)
8. **Variation Generation**: "Generate similar" button to iterate on results
9. **Frame Lock**: Prevent accidental edits to frames with generated content
10. **Performance Optimization**: Virtualize controls for canvases with 50+ frames

---

## Testing Checklist

- [ ] Frame tool appears in canvas toolbar
- [ ] Can draw frames with 'F' key shortcut
- [ ] Controls appear at bottom of each frame
- [ ] Controls stay positioned during zoom/pan
- [ ] Image/Video toggle changes model list
- [ ] Model selector shows correct models
- [ ] Aspect ratio selector works
- [ ] Prompt input accepts text
- [ ] Generate button triggers generation
- [ ] Toast notification appears on generate
- [ ] Generated content appears in frame
- [ ] Content fits within frame bounds
- [ ] Multiple frames work independently
- [ ] No console errors
- [ ] No linter errors

---

## Sign-Off

**Implementation Approach:** ✅ Approved by User
**Code Quality:** ✅ All linter errors resolved
**Security Review:** ✅ No sensitive data exposed, using existing secure APIs
**Production Ready:** ⚠️ **PENDING USER TESTING**

**Next Step:** User should test the frame generation feature and provide feedback.
