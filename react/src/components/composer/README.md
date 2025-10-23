# Composer Components Integration

This directory contains the composer components that have been integrated from the ad-generator project into creative-forge-new.

## Components

### 1. ComposerChatEditor
A chat interface for editing images with AI assistance.

**Props:**
- `imageUrl: string | undefined` - The current image URL
- `onUpdateImage: (url: string) => void` - Callback when image is updated
- `getHotspot?: () => { x: number; y: number } | undefined` - Optional hotspot function

**Usage:**
```tsx
import { ComposerChatEditor } from '@/components/composer';

<ComposerChatEditor
  imageUrl={imageUrl}
  onUpdateImage={handleUpdateImage}
  getHotspot={getHotspot}
/>
```

### 2. ImageLoadingOverlay
A loading overlay component for image generation.

**Props:**
- `isVisible: boolean` - Whether the overlay is visible
- `progress?: number` - Optional progress value (0-100)
- `mode?: "3d" | "dark" | "creative"` - Visual mode
- `className?: string` - Additional CSS classes

**Usage:**
```tsx
import { ImageLoadingOverlay } from '@/components/composer';

<ImageLoadingOverlay
  isVisible={isLoading}
  mode="creative"
  progress={75}
/>
```

### 3. CanvaStyleCreativeCanvas
The main creative canvas component with comprehensive design tools.

**Key Features:**
- Drag and drop functionality
- Image generation and editing
- Text editing with various styles
- Logo positioning and scaling
- Background removal
- Export functionality

**Usage:**
```tsx
import { CanvaStyleCreativeCanvas } from '@/components/composer';

<CanvaStyleCreativeCanvas
  onBack={handleBack}
  onGenerate={handleGenerate}
  imageUrl={imageUrl}
  onUpdateImage={handleUpdateImage}
  // ... other props
/>
```

## Dependencies Added

The following dependencies were added to support the composer components:

```json
{
  "@dnd-kit/core": "^6.3.1",
  "@dnd-kit/modifiers": "^9.0.0", 
  "@dnd-kit/sortable": "^10.0.0",
  "@dnd-kit/utilities": "^3.2.2",
  "@imgly/background-removal": "^1.1.0",
  "@radix-ui/react-toggle": "^1.1.9",
  "@radix-ui/react-toggle-group": "^1.1.10",
  "html2canvas": "^1.4.1"
}
```

## UI Components Added

The following UI components were also added to support the composer functionality:

- `ComplianceWarning` - Warning dialog for brand compliance
- `InteractiveHoverButton` - Animated button component
- `LockIcon` - Lock/unlock icon component
- `Toggle` - Toggle component
- `ToggleGroup` - Toggle group component

## Context Providers

- `LayoutProvider` - Provides layout context for sidebar management

## Utils

- `logoUtils.ts` - Logo positioning and scaling utilities following brand guidelines

## Example Usage

See `ComposerExample.tsx` for a complete example of how to integrate these components.

## Installation

After copying the components, run:

```bash
npm install
```

This will install all the required dependencies for the composer components to work properly.

## Notes

- The components maintain the same API as in the original ad-generator project
- All imports have been updated to use the correct paths for the creative-forge-new project structure
- The components are fully self-contained and don't require any external API endpoints to function (though some features may need backend integration)
