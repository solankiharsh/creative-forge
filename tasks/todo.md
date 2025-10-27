# Layer System & Ad Design Templates - Implementation Plan

## Overview
Implement a comprehensive layer management system for the creative composer and create ad design templates with various creative styles and hooks to allow users to start creating advertisements from pre-designed layouts.

## Current State Analysis

### ✅ Existing Layer-like Elements
- Text elements with individual state management (`textElements`, `selectedTextElement`)
- Individual element positioning (`headlinePosition`, `highlightPosition`, `logoPosition`)
- Element locking states (`isHeadlineLocked`, `isHighlightLocked`, etc.)
- Drag and drop functionality for elements
- Element selection and editing capabilities

### ✅ Existing Ad Styles & Layouts
- **Style Modes**: "3D Style" and "Creative Style" (`PosterMode`)
- **Visual Styles**: Professional, Modern, Minimalist, Bold, Elegant, Playful
- **Platform Sizes**: Instagram, Facebook, YouTube, LinkedIn with specific dimensions
- **Ad Generation**: Visual ad generator with sophisticated creative methods
- **Brand Colors**: Coral red (#FF444F) accent system
- **Layout Elements**: Headlines, highlights, images, logos, text positioning

### ❌ Missing Layer Management
- No unified layer panel/sidebar
- No layer visibility controls
- No layer reordering
- No layer grouping
- No layer search/filtering
- No layer properties panel

### ❌ Missing Ad Design Templates
- No pre-designed ad layouts for different industries
- No creative hooks and styles for different ad types
- No template selection in composer
- No template application to canvas
- No template customization after selection

---

## Implementation Tasks

### Phase 1: Layer System Architecture

#### Task 1: Design Layer Data Structure
- [ ] Create `Layer` interface with properties: `id`, `type`, `name`, `visible`, `locked`, `opacity`, `zIndex`, `data`
- [ ] Create `LayerGroup` interface for grouping layers
- [ ] Design layer state management with React Context
- [ ] Add layer persistence to canvas data

#### Task 2: Create Layer Management Components
- [ ] Create `LayerPanel.tsx` - main layer sidebar component
- [ ] Create `LayerItem.tsx` - individual layer row component
- [ ] Create `LayerControls.tsx` - visibility, lock, delete controls
- [ ] Create `LayerSearch.tsx` - search and filter functionality
- [ ] Create `LayerProperties.tsx` - layer properties panel

#### Task 3: Implement Layer State Management
- [ ] Create `LayerContext.tsx` with layer operations
- [ ] Add layer CRUD operations (create, update, delete, reorder)
- [ ] Implement layer selection and multi-selection
- [ ] Add layer visibility and locking controls
- [ ] Implement layer grouping and ungrouping

### Phase 2: Ad Design Templates

#### Task 4: Create Canvas-Based Ad Template System
- [ ] Design canvas template data structure with complete JSON format
- [ ] Create pre-built canvas template library (CANVAS_AD_TEMPLATES constant)
- [ ] Define creative hooks for each template (headlines, CTAs, visual styles)
- [ ] Create canvas template preview system with live preview
- [ ] Add AI-powered template generation from uploaded images
- [ ] Implement user-created canvas template saving functionality

#### Task 5: Implement Canvas Template Selection
- [ ] Add "Canvas Templates" button to composer toolbar
- [ ] Create `CanvasTemplateSelector.tsx` component with industry categories
- [ ] Add canvas template preview with live preview functionality
- [ ] Implement template filtering by industry and style
- [ ] Add template upload functionality for AI generation

#### Task 6: Canvas Template Application & Customization
- [ ] Create canvas template-to-elements conversion logic
- [ ] Implement template application with complete canvas JSON
- [ ] Add template customization for all canvas elements
- [ ] Handle template element positioning, styling, and effects
- [ ] Add template element editing and modification capabilities

### Phase 3: Integration & Polish

#### Task 7: Integrate with Existing Composer
- [ ] Connect layer system with existing text elements
- [ ] Integrate with existing image elements
- [ ] Connect with existing logo elements
- [ ] Maintain existing drag and drop functionality

#### Task 8: UI/UX Polish
- [ ] Ensure consistent styling with existing composer
- [ ] Add smooth animations and transitions
- [ ] Implement keyboard shortcuts for layer operations
- [ ] Add tooltips and help text

#### Task 9: Testing & Validation
- [ ] Test layer creation, editing, and deletion
- [ ] Test layer visibility and locking
- [ ] Test layer reordering and grouping
- [ ] Test template selection and application
- [ ] Test template customization
- [ ] Verify no breaking changes to existing functionality

---

## Canvas-Based Ad Template System

### Template Structure (Based on Your Example)
**Canvas templates with detailed JSON structure including all visual elements:**

```typescript
interface CanvasTemplate {
  width: number;
  height: number;
  fonts: string[];
  pages: Page[];
  audios: Audio[];
  unit: string;
  dpi: number;
  schemaVersion: number;
}

interface Page {
  id: string;
  children: CanvasElement[];
  width: string | number;
  height: string | number;
  background: string;
  bleed: number;
  duration: number;
}

interface CanvasElement {
  id: string;
  type: "image" | "text" | "svg" | "video";
  name: string;
  opacity: number;
  visible: boolean;
  selectable: boolean;
  removable: boolean;
  alwaysOnTop: boolean;
  showInExport: boolean;
  x: number;
  y: number;
  width: number;
  height: number;
  rotation: number;
  animations: any[];
  // Visual effects
  blurEnabled: boolean;
  blurRadius: number;
  brightnessEnabled: boolean;
  brightness: number;
  sepiaEnabled: boolean;
  grayscaleEnabled: boolean;
  filters: any;
  shadowEnabled: boolean;
  shadowBlur: number;
  shadowOffsetX: number;
  shadowOffsetY: number;
  shadowColor: string;
  shadowOpacity: number;
  // Interaction
  draggable: boolean;
  resizable: boolean;
  contentEditable: boolean;
  styleEditable: boolean;
  // Content (type-specific)
  src?: string;
  text?: string;
  placeholder?: string;
  fontSize?: number;
  fontFamily?: string;
  fontStyle?: string;
  fontWeight?: string;
  textDecoration?: string;
  textTransform?: string;
  fill?: string;
  align?: string;
  verticalAlign?: string;
  strokeWidth?: number;
  stroke?: string;
  lineHeight?: number;
  letterSpacing?: number;
  // Background
  backgroundEnabled?: boolean;
  backgroundColor?: string;
  backgroundOpacity?: number;
  backgroundCornerRadius?: number;
  backgroundPadding?: number;
  // Other properties
  cropX?: number;
  cropY?: number;
  cropWidth?: number;
  cropHeight?: number;
  cornerRadius?: number;
  flipX?: boolean;
  flipY?: boolean;
  clipSrc?: string;
  borderColor?: string;
  borderSize?: number;
  keepRatio?: boolean;
  stretchEnabled?: boolean;
  maskSrc?: string;
  colorsReplace?: any;
  // Video specific
  duration?: number;
  startTime?: number;
  endTime?: number;
  volume?: number;
}
```

### AI-Powered Template Generation from Images
**Generate canvas templates from uploaded ad images using computer vision:**

```python
async def generate_canvas_template_from_image(image_url: str, industry: str = None):
    """
    Analyze uploaded ad image and generate canvas template JSON
    """
    # Step 1: Image Analysis
    image_analysis = await analyze_ad_image(image_url)
    
    # Step 2: Extract visual elements
    elements = await extract_visual_elements(image_analysis)
    
    # Step 3: Generate canvas template
    template = {
        "width": 1080,
        "height": 1080,
        "fonts": extract_fonts(elements),
        "pages": [{
            "id": generate_id(),
            "children": convert_elements_to_canvas(elements),
            "width": "auto",
            "height": "auto",
            "background": extract_background(image_analysis),
            "bleed": 0,
            "duration": 5000
        }],
        "audios": [],
        "unit": "px",
        "dpi": 72,
        "schemaVersion": 2
    }
    
    return template

async def analyze_ad_image(image_url: str):
    """
    Use computer vision to analyze ad image structure
    """
    # Use GPT-4V or similar to analyze image
    analysis_prompt = """
    Analyze this advertisement image and extract:
    1. Text elements (headlines, CTAs, body text) with positions, fonts, colors
    2. Image elements with positions and sizes
    3. Background elements and colors
    4. Visual effects (shadows, blur, filters)
    5. Layout structure and composition
    6. Brand colors and typography
    """
    
    # Return structured analysis
    return {
        "text_elements": [...],
        "image_elements": [...],
        "background": {...},
        "effects": [...],
        "layout": {...},
        "branding": {...}
    }
```

### Pre-built Canvas Template Library
**Create curated canvas templates with complete JSON structure:**

```typescript
const CANVAS_AD_TEMPLATES = [
  {
    id: "travel_explore_world",
    name: "Travel - Explore The World",
    industry: "Travel",
    category: "Lifestyle",
    creative_hook: "Aspirational",
    canvas_data: {
      "width": 1080,
      "height": 1080,
      "fonts": ["Galada", "Caveat Brush"],
      "pages": [{
        "id": "Q3b2g3yGMC",
        "children": [
          {
            "id": "hV9gGDpBAW",
            "type": "image",
            "name": "Background Image",
            "opacity": 1,
            "visible": true,
            "selectable": true,
            "removable": true,
            "alwaysOnTop": false,
            "showInExport": true,
            "x": -20.31,
            "y": -713.48,
            "width": 1100.31,
            "height": 1489.23,
            "rotation": 0,
            "src": "https://images.unsplash.com/photo-1574144792274-3da957488054",
            "draggable": true,
            "resizable": true,
            "contentEditable": true,
            "styleEditable": true
          },
          {
            "id": "CoFnFpeu9r",
            "type": "text",
            "name": "Main Headline",
            "opacity": 1,
            "visible": true,
            "selectable": true,
            "removable": true,
            "alwaysOnTop": false,
            "showInExport": true,
            "x": -106.33,
            "y": 611.97,
            "width": 1246,
            "height": 347,
            "rotation": 0,
            "text": "Travel",
            "fontSize": 288,
            "fontFamily": "Galada",
            "fontStyle": "normal",
            "fontWeight": "normal",
            "fill": "rgba(14,9,143,1)",
            "align": "center",
            "verticalAlign": "top",
            "draggable": true,
            "resizable": true,
            "contentEditable": true,
            "styleEditable": true
          }
          // ... more elements
        ],
        "width": "auto",
        "height": "auto",
        "background": "https://images.unsplash.com/photo-1508614999368-9260051292e5",
        "bleed": 0,
        "duration": 5000
      }],
      "audios": [],
      "unit": "px",
      "dpi": 72,
      "schemaVersion": 2
    }
  }
  // ... more templates
]
```

---

## Ad Template Categories & Creative Hooks

### Industry Categories
1. **Finance & Trading**
   - Headlines: "Beat the markets", "Perfect timing", "Sharp prices"
   - CTAs: "Start Trading", "Get Started", "Learn More"
   - Visual Styles: Professional, Bold, Modern
   - Creative Hooks: Metaphorical (toast timing), Conceptual (transformation), Absolute (precision)

2. **E-commerce & Retail**
   - Headlines: "Shop now", "Limited time", "Free shipping"
   - CTAs: "Buy Now", "Shop Collection", "Get Offer"
   - Visual Styles: Bold, Playful, Modern
   - Creative Hooks: Urgency, Social proof, Value proposition

3. **SaaS & Technology**
   - Headlines: "Streamline your workflow", "Boost productivity", "Scale faster"
   - CTAs: "Start Free Trial", "Book Demo", "Get Started"
   - Visual Styles: Modern, Minimalist, Professional
   - Creative Hooks: Problem-solution, Before/after, Feature benefits

4. **Lifestyle & Health**
   - Headlines: "Transform your life", "Feel better", "Live healthier"
   - CTAs: "Join Now", "Start Journey", "Get Results"
   - Visual Styles: Elegant, Playful, Bold
   - Creative Hooks: Lifestyle transformation, Health benefits, Personal stories

5. **Education & Learning**
   - Headlines: "Master new skills", "Learn faster", "Expert knowledge"
   - CTAs: "Enroll Now", "Start Learning", "Get Course"
   - Visual Styles: Professional, Modern, Elegant
   - Creative Hooks: Knowledge transfer, Skill development, Expert authority

### Creative Hook Methods
1. **Metaphorical Thinking** - Object embodies benefit (toast = timing)
2. **Conceptual Manipulation** - Show transformation/change visually
3. **Opposite View** - Show consequences of not having benefit
4. **Absolute Claim** - Show impossible levels of benefit
5. **Absurdist Take** - Push ease/simplicity to extremes

## Implementation Strategy for Canvas-Based Templates

### Phase 1: Canvas Template System (Start Here)
**Why start here:** Provides immediate value with complete canvas templates that can be directly applied.

**Implementation:**
1. **Create `CANVAS_AD_TEMPLATES` constant** in `template_router.py`
2. **Define 20-30 canvas templates** across 5 industries (4-6 per industry)
3. **Include complete canvas JSON** with all elements, positions, and styling
4. **Add canvas template preview system** with live preview
5. **Integrate with existing canvas system** for direct application
6. **Add template application logic** to convert JSON to canvas elements

**Canvas Template Features:**
- **Complete JSON structure** with all visual elements
- **Precise positioning** and styling for each element
- **Industry-specific content** (headlines, CTAs, visuals)
- **Visual effects** (shadows, blur, filters, animations)
- **Typography** with exact fonts, sizes, and colors
- **Layout structure** with backgrounds and compositions

**Example Template Structure:**
```typescript
{
  id: "finance_beat_markets",
  name: "Beat the Markets",
  industry: "Finance",
  creative_hook: "Metaphorical",
  layout: {
    headline: "Beat the markets with perfect timing",
    cta: "Start Trading",
    visual_style: "Professional",
    brand_color: "#FF444F"
  },
  elements: [
    { type: "headline", text: "Beat the markets with perfect timing", position: { x: 20, y: 100 } },
    { type: "cta", text: "Start Trading", position: { x: 20, y: 200 } },
    { type: "image", placeholder: "trading_chart", position: { x: 400, y: 50 } }
  ]
}
```

### Phase 2: AI-Powered Template Generation (Enhancement)
**Why add this:** Provides unlimited template variations and AI-generated canvas structures from uploaded images.

**Implementation:**
1. **Create image analysis service** using GPT-4V or similar
2. **Add template generation endpoint** (`/api/templates/generate-from-image`)
3. **Extract visual elements** from uploaded ad images
4. **Generate canvas JSON** with precise positioning and styling
5. **Save generated templates** to database for reuse
6. **Add template variation system** (same industry, different hooks)

**AI Template Generation Features:**
- **Computer vision analysis** of uploaded ad images
- **Element extraction** (text, images, shapes, effects)
- **Position detection** with precise coordinates
- **Style analysis** (fonts, colors, effects, filters)
- **Layout reconstruction** with complete canvas JSON
- **Industry classification** and creative hook detection

**Example AI Generation:**
```python
async def generate_ad_template(industry: str, creative_hook: str, headline: str):
    visual_description = await visual_ad_generator.generate({
        "headline": headline,
        "industry": industry,
        "creative_hook": creative_hook
    })
    
    template = {
        "id": f"ai_{industry}_{creative_hook}",
        "name": f"{industry} {creative_hook} Template",
        "industry": industry,
        "creative_hook": creative_hook,
        "layout": visual_description,
        "generated": True
    }
    
    return template
```

### Phase 3: User-Created Canvas Templates (Advanced)
**Why add this:** Allows users to save successful canvas designs and build template library.

**Implementation:**
1. **Extend user_templates system** to include canvas template fields
2. **Add "Save as Canvas Template" functionality** in composer
3. **Include industry categorization** and creative hook tagging
4. **Add template sharing system** (public/private templates)
5. **Implement template performance tracking** (usage, success rate)
6. **Add canvas template export/import** functionality

**User Template Features:**
- **Complete canvas JSON** with all elements and styling
- **Industry classification** and creative hook tagging
- **Template sharing** (public/private templates)
- **Performance metrics** (usage count, success rate)
- **Template variations** (same design, different content)
- **Export/import** functionality for template sharing

**Example User Template:**
```typescript
interface AdTemplate extends UserTemplate {
  industry: string;
  creative_hook: string;
  layout_data: {
    elements: Layer[];
    styles: VisualStyle;
    brand_colors: string[];
  };
  performance_metrics?: {
    usage_count: number;
    success_rate: number;
  };
}
```

---

## Technical Architecture

### Layer System Structure

```
LayerPanel
├─ LayerSearch
├─ LayerList
│  ├─ LayerGroup (optional)
│  │  └─ LayerItem[]
│  └─ LayerItem[]
└─ LayerControls
   ├─ Visibility toggle
   ├─ Lock toggle
   ├─ Delete button
   └─ Properties button
```

### Ad Template Integration Flow

```
User clicks "Ad Templates" → AdTemplateSelector opens
    ↓
User browses by industry → Finance, E-commerce, SaaS, etc.
    ↓
User selects template → Industry-specific preview shown
    ↓
User clicks "Apply" → Template converted to layers with industry content
    ↓
Layers added to canvas → User can customize headlines, CTAs, visuals
    ↓
User customizes → Changes saved to layer system
```

### Data Flow

```
Canvas State
├─ layers: Layer[]
├─ selectedLayers: string[]
├─ layerGroups: LayerGroup[]
└─ template: Template | null

Layer Operations
├─ createLayer()
├─ updateLayer()
├─ deleteLayer()
├─ reorderLayers()
├─ toggleLayerVisibility()
├─ toggleLayerLock()
└─ groupLayers()
```

---

## Security Considerations

1. **Layer Data Validation**: Validate layer data before saving
2. **Template Security**: Ensure templates don't contain malicious content
3. **State Management**: Prevent memory leaks in layer state
4. **User Permissions**: Respect user access controls for templates
5. **Data Persistence**: Secure layer data storage and retrieval

---

## Review Section

### What Will Be Built

A **comprehensive layer management system** that transforms the creative composer into a professional design tool, plus **seamless template integration** that lets users start with beautiful designs and customize them.

**Key Features:**

#### Layer Management System
- 🎨 **Layer Panel** - Professional sidebar showing all canvas elements
- 👁️ **Visibility Controls** - Show/hide any element with one click
- 🔒 **Lock Controls** - Prevent accidental edits to important elements
- 📝 **Layer Names** - Custom names for easy identification
- 🔍 **Search & Filter** - Find layers quickly in complex designs
- 📚 **Layer Groups** - Organize related elements together
- 🎯 **Multi-Selection** - Select and edit multiple layers at once
- ⚡ **Real-time Updates** - See changes instantly as you work

#### Ad Design Templates
- 🎨 **Industry Templates** - Pre-designed layouts for Finance, E-commerce, SaaS, etc.
- 🎯 **Creative Hooks** - Industry-specific headlines, CTAs, and visual styles
- 👀 **Live Preview** - See exactly what you'll get before applying
- 🚀 **One-Click Apply** - Transform your canvas with industry content
- ✏️ **Full Customization** - Edit headlines, CTAs, visuals, and branding
- 💾 **Save as Template** - Turn your designs into reusable ad templates

### How It Works (ELI16)

**Think of it like having Photoshop's layer panel built into your web app:**

#### Layer System
1. **Everything becomes a layer** - text, images, logos, shapes
2. **You see all layers** in a sidebar, just like Photoshop
3. **You can hide/show** any layer by clicking the eye icon
4. **You can lock layers** so you don't accidentally move them
5. **You can rename layers** to keep things organized
6. **You can group layers** together (like "header" or "footer")
7. **You can search** through layers when you have many
8. **You can reorder** layers to change what's on top

#### Ad Template System
1. **You click "Ad Templates"** in the composer
2. **You browse by industry** - Finance, E-commerce, SaaS, Lifestyle, etc.
3. **You pick a template** and see industry-specific content preview
4. **You click "Apply"** and the template becomes your canvas with industry content
5. **You can customize everything** - headlines, CTAs, visuals, branding
6. **You can save your design** as a new ad template for later

**Behind the scenes:**
- Each element on your canvas becomes a "layer" with its own properties
- The layer system keeps track of everything and lets you control it
- Templates are just pre-made collections of layers that you can apply
- Everything is saved automatically so you never lose your work

### Key Decisions Made

1. **Extend Existing State Management**
   - **Why:** Build on proven text element system
   - **Benefit:** Consistent behavior, less bugs, faster development

2. **Professional Layer Panel**
   - **Why:** Users expect Photoshop-like layer management
   - **Implementation:** Sidebar with visibility, lock, and delete controls

3. **Ad Template Integration with Composer**
   - **Why:** Seamless workflow from industry template to ad customization
   - **Implementation:** Ad template selection directly in composer interface

4. **Layer-Based Architecture**
   - **Why:** Scalable system that can handle complex designs
   - **Implementation:** Every canvas element becomes a manageable layer

5. **Real-time Synchronization**
   - **Why:** Users expect immediate feedback
   - **Implementation:** Layer changes instantly update canvas

### Known Limitations

1. **Performance**: Many layers may slow down the interface
2. **Memory Usage**: Complex designs with many layers use more memory
3. **Template Compatibility**: Some templates may not work with all canvas sizes
4. **Layer Limits**: Very large numbers of layers may cause issues
5. **Browser Support**: Some advanced features may not work in older browsers

### Future Improvements

1. **Layer Effects**: Add shadows, glows, and other effects
2. **Layer Masks**: Allow masking and clipping
3. **Layer Styles**: Save and apply layer style presets
4. **Advanced Grouping**: Nested groups and smart groups
5. **Layer Animation**: Animate layer properties over time
6. **Collaborative Layers**: Multiple users editing layers simultaneously
7. **Layer History**: Track changes to individual layers
8. **Smart Layers**: AI-powered layer suggestions and organization

---

## Testing Checklist

### Layer System
- [ ] Layer panel appears in composer sidebar
- [ ] Can create new layers (text, image, shape)
- [ ] Can rename layers
- [ ] Can show/hide layers with eye icon
- [ ] Can lock/unlock layers with lock icon
- [ ] Can delete layers with trash icon
- [ ] Can reorder layers by dragging
- [ ] Can group layers together
- [ ] Can search/filter layers
- [ ] Layer selection works correctly
- [ ] Multi-layer selection works
- [ ] Layer properties panel shows correct info

### Ad Template System
- [ ] Ad Templates button appears in composer toolbar
- [ ] Ad template selector opens when clicked
- [ ] Can browse templates by industry (Finance, E-commerce, SaaS, etc.)
- [ ] Can preview industry-specific content
- [ ] Can apply ad templates to canvas
- [ ] Template elements become editable layers with industry content
- [ ] Can customize headlines, CTAs, visuals, and branding
- [ ] Can save custom designs as ad templates
- [ ] Template application doesn't break existing functionality

### Integration
- [ ] Existing text elements work with layer system
- [ ] Existing image elements work with layer system
- [ ] Existing logo elements work with layer system
- [ ] Drag and drop still works
- [ ] Element selection still works
- [ ] No console errors
- [ ] No linter errors
- [ ] Performance is acceptable

---

## Sign-Off

**Implementation Approach:** ✅ **READY FOR IMPLEMENTATION**
**Security Review:** ✅ Layer data validation, template security, state management
**Production Ready:** ✅ **READY FOR DEVELOPMENT**

**Next Step:** Begin implementation with Phase 1: Layer System Architecture

---

## Current Status: 🚀 **READY FOR IMPLEMENTATION**

The implementation plan is complete and ready for development. The layer system will transform the composer into a professional design tool, while template integration will provide users with beautiful starting points for their designs.

### Implementation Order:

1. **Start with Layer System** - This provides the foundation for everything else
2. **Add Template Integration** - Build on the layer system for template application
3. **Polish and Test** - Ensure everything works seamlessly together

### Key Benefits:

- **Professional Design Tool** - Layer management like Photoshop/Canva
- **Beautiful Starting Points** - Templates for every design need
- **Seamless Workflow** - From template to customization in one flow
- **Scalable Architecture** - Can handle complex designs with many elements
- **User-Friendly** - Intuitive interface that designers will love

### Success Metrics:

- Users can manage complex designs with many elements
- Users can start with templates and customize them fully
- No performance issues with large numbers of layers
- Seamless integration with existing composer functionality
- Positive user feedback on the professional design experience