# How to Access Composer Components in the UI

## 🚀 Quick Start

### Option 1: Visit the Demo Page
Navigate to: **`/composer-demo`** in your browser
- This shows a simple integration example
- Perfect for testing and understanding the components

### Option 2: Visit the Full Composer Page  
Navigate to: **`/composer`** in your browser
- This shows the complete composer interface
- Full-featured creative canvas with all tools

## 🔧 Integration Methods

### Method 1: Add to Existing Page

```tsx
import { ComposerIntegration } from '@/components/composer/ComposerIntegration';

function YourPage() {
  return (
    <div>
      {/* Your existing content */}
      <ComposerIntegration />
    </div>
  );
}
```

### Method 2: Use Individual Components

```tsx
import { 
  ComposerChatEditor, 
  ImageLoadingOverlay 
} from '@/components/composer';

function YourPage() {
  const [imageUrl, setImageUrl] = useState<string | undefined>(undefined);
  
  return (
    <div>
      <ComposerChatEditor
        imageUrl={imageUrl}
        onUpdateImage={setImageUrl}
      />
      <ImageLoadingOverlay isVisible={isLoading} />
    </div>
  );
}
```

### Method 3: Full Creative Canvas

```tsx
import { CanvaStyleCreativeCanvas } from '@/components/composer';

function YourPage() {
  return (
    <CanvaStyleCreativeCanvas
      onBack={() => console.log('Back clicked')}
      onGenerate={() => console.log('Generate clicked')}
      imageUrl={imageUrl}
      onUpdateImage={setImageUrl}
    />
  );
}
```

## 📍 Available Routes

After integration, these routes are available:

- **`/composer`** - Full composer interface
- **`/composer-demo`** - Simple demo integration

## 🎯 Component Usage Examples

### 1. Chat Editor Only
```tsx
import { ComposerChatEditor } from '@/components/composer';

<ComposerChatEditor
  imageUrl={imageUrl}
  onUpdateImage={handleUpdateImage}
  getHotspot={() => ({ x: 100, y: 100 })} // Optional
/>
```

### 2. Loading Overlay
```tsx
import { ImageLoadingOverlay } from '@/components/composer';

<ImageLoadingOverlay
  isVisible={isLoading}
  mode="creative" // "3d" | "dark" | "creative"
  progress={75} // Optional 0-100
/>
```

### 3. Full Creative Canvas
```tsx
import { CanvaStyleCreativeCanvas } from '@/components/composer';

<CanvaStyleCreativeCanvas
  onBack={handleBack}
  onGenerate={handleGenerate}
  imageUrl={imageUrl}
  onUpdateImage={handleUpdateImage}
  // ... many other props available
/>
```

## 🛠️ Setup Requirements

### 1. Install Dependencies
```bash
npm install
```

### 2. Wrap with Layout Provider (if using full canvas)
```tsx
import { LayoutProvider } from '@/contexts/layout-context';

<LayoutProvider>
  <YourComposerComponent />
</LayoutProvider>
```

### 3. Add to Navigation (Optional)
Add links to your navigation menu:
```tsx
<Link to="/composer">Composer</Link>
<Link to="/composer-demo">Composer Demo</Link>
```

## 🎨 Styling & Customization

### Custom Styling
```tsx
<ComposerChatEditor
  imageUrl={imageUrl}
  onUpdateImage={handleUpdateImage}
  className="custom-composer-styles"
/>
```

### Theme Integration
The components automatically use your existing theme system and will respect dark/light mode settings.

## 🔗 API Integration

### Image Generation API
The components expect an API endpoint at `/api/edit-image` for image editing:

```typescript
// Expected API format
POST /api/edit-image
{
  "imageDataUrl": "data:image/png;base64,...",
  "prompt": "Make it more colorful",
  "hotspot": { "x": 100, "y": 100 } // Optional
}
```

### Response Format
```typescript
{
  "base64": "iVBORw0KGgoAAAANSUhEUgAA..."
}
```

## 🚨 Troubleshooting

### Common Issues

1. **Components not rendering**
   - Check that all dependencies are installed
   - Ensure LayoutProvider is wrapping the components

2. **Styling issues**
   - Verify Tailwind CSS is properly configured
   - Check that all UI components are available

3. **API errors**
   - Ensure `/api/edit-image` endpoint exists
   - Check network requests in browser dev tools

### Debug Mode
Add this to see component state:
```tsx
console.log('Composer state:', { imageUrl, isLoading });
```

## 📚 Next Steps

1. **Start with the demo**: Visit `/composer-demo` to see basic integration
2. **Try the full composer**: Visit `/composer` for the complete experience  
3. **Customize**: Modify the components to fit your design system
4. **Integrate APIs**: Connect to your image generation backend
5. **Add to navigation**: Include composer links in your app's navigation

## 🎯 Use Cases

- **Image editing**: AI-powered image modifications
- **Creative design**: Full creative canvas with design tools
- **Content generation**: Generate and edit visual content
- **Brand compliance**: Built-in brand guideline enforcement
- **Collaboration**: Share and collaborate on designs

The composer components are now fully integrated and ready to use! 🎉
