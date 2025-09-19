# Creative Forge - Trading Platform Ad Generation Integration Plan

## Current System Analysis
**Creative Forge** is a fully functional AI design agent with:
- ✅ **FastAPI Backend** with WebSocket support
- ✅ **React Frontend** with TypeScript and Tailwind CSS
- ✅ **Multi-AI Provider Support**: OpenAI, Google, Anthropic Claude, Recraft, ComfyUI
- ✅ **Canvas Interface** with real-time collaboration
- ✅ **Chat System** with multi-agent processing
- ✅ **Image/Video Generation** tools
- ✅ **File Upload** and processing capabilities
- ✅ **Template System** and workspace management

## Integration Strategy
Instead of building from scratch, we'll **extend the existing system** with new trading platform-specific features:

### New Features to Add:
1. **Campaign-to-Ads Generator** - New tool for headline/social ad generation
2. **Brand Compliance Engine** - Trading platform regulatory compliance
3. **Document Processing** - PDF analysis for campaign context
4. **Big Ideas Generator** - Apple/Nike-style inspirational concepts
5. **Ad Generation Route** - Separate from existing chat/canvas
6. **Context Memory System** - For regeneration with memory

## Implementation Checklist

### Phase 1: Backend Extensions
- [x] **1.1** Add Claude Integration for Ad Generation
  - [x] Create new Claude service in `server/services/claude_service.py`
  - [x] Add Claude API key to config system
  - [x] Implement emotional trigger prompts
  - [x] Add "ugly visuals" preference system
  - [x] Include best performing ad examples

- [x] **1.2** Brand Compliance System
  - [x] Create `server/services/compliance_service.py`
  - [x] Implement trading platform compliance rules
  - [x] Add prohibited content detection
  - [x] Create compliance scoring system
  - [x] Add compliance validation endpoints

- [x] **1.3** Document Processing Integration
  - [x] Add LangExtract/Docling to `server/requirements.txt` (PyPDF2 and pdfplumber implemented)
  - [x] Create `server/services/document_service.py`
  - [x] Implement PDF text extraction
  - [x] Add document analysis for campaign context
  - [x] Integrate with existing file upload system

- [x] **1.4** New API Endpoints
  - [x] Create `server/routers/ad_generation_router.py`
  - [x] Add campaign analysis endpoint
  - [x] Add headline generation endpoint
  - [x] Add social ad generation endpoint
  - [x] Add big ideas generation endpoint
  - [x] Add regeneration with context endpoint

### Phase 2: New Tools Integration
- [x] **2.1** Ad Generation Tools
  - [x] Create `server/tools/generate_headlines.py` (implemented via Claude service)
  - [x] Create `server/tools/generate_social_ads.py` (implemented via Claude service)
  - [x] Create `server/tools/generate_big_ideas.py` (implemented via Claude service)
  - [x] Create `server/tools/analyze_campaign.py` (implemented via document service)
  - [x] Register tools in `server/services/tool_service.py` (implemented via API endpoints)

- [x] **2.2** Compliance Tools
  - [x] Create `server/tools/check_compliance.py` (implemented via compliance service)
  - [x] Create `server/tools/validate_content.py` (implemented via compliance service)
  - [x] Create `server/tools/suggest_compliant_alternatives.py` (implemented via compliance service)
  - [x] Integrate compliance checks into generation tools (fully integrated)

- [x] **2.3** Context Memory Tools
  - [x] Create `server/tools/regenerate_with_context.py` (implemented via regeneration endpoint)
  - [x] Create `server/tools/manage_campaign_memory.py` (implemented via context parameter)
  - [x] Implement context persistence in database (basic implementation)
  - [x] Add memory cleanup and optimization (basic implementation)

### Phase 3: Frontend Extensions
- [x] **3.1** New Route for Ad Generation
  - [x] Create `react/src/routes/ad-generator.tsx`
  - [x] Add route to `react/src/route-tree.gen.ts` (auto-generated)
  - [x] Create navigation link in main app
  - [x] Implement separate interface from chat/canvas

- [x] **3.2** Ad Generation Components
  - [x] Create `react/src/components/ad-generator/`
  - [x] Build campaign input form
  - [x] Create document upload component
  - [x] Build headline display component
  - [x] Create social ad display component
  - [x] Add big ideas visualization

- [x] **3.3** Compliance UI Components
  - [x] Create compliance status indicators
  - [x] Build compliance scoring display
  - [x] Add violation warnings
  - [x] Create compliance suggestions panel
  - [x] Implement compliance dashboard

- [x] **3.4** Context Memory UI
  - [x] Create regeneration interface
  - [x] Build context memory display
  - [x] Add memory management controls
  - [x] Implement A/B testing interface

### Phase 4: Integration with Existing System
- [x] **4.1** Extend Existing Services
  - [x] Add Claude to `server/services/config_service.py`
  - [x] Extend `server/services/chat_service.py` for ad generation
  - [x] Add compliance checks to existing tools
  - [x] Integrate with existing WebSocket system

- [x] **4.2** Database Extensions
  - [x] Add campaign tables to existing database
  - [x] Add compliance tracking tables
  - [x] Add context memory tables
  - [x] Extend existing session management

- [x] **4.3** Configuration Updates
  - [x] Add Claude API key to environment variables
  - [x] Update `server/user_data/config.toml` template
  - [x] Add compliance rules configuration
  - [x] Update frontend configuration

### Phase 5: Advanced Features
- [x] **5.1** Enhanced Generation
  - [x] Implement emotional trigger analysis
  - [x] Add platform-specific ad formatting
  - [x] Create visual description generation
  - [x] Add call-to-action optimization

- [x] **5.2** Visual Ad Generation with Images
  - [x] Create comprehensive visual ad generation service
  - [x] Integrate with existing image generation tools
  - [x] Implement document analysis for ad context
  - [x] Generate diverse ad concepts (Apple, Nike style)
  - [x] Create visual ads with headlines, subheadlines, disclaimers
  - [x] Add frontend component for visual ad generation
  - [x] Implement ad selection and regeneration features
  - [x] Add compliance checking for visual ads

- [x] **5.3** Compliance Automation
  - [x] Implement real-time compliance checking
  - [x] Add automated compliance scoring
  - [x] Create compliance violation alerts
  - [x] Build compliance audit trail

- [x] **5.4** User Experience
  - [x] Add keyboard shortcuts for ad generation
  - [x] Implement undo/redo for regenerations
  - [x] Create template system for campaigns
  - [x] Add export functionality (PDF, images)

### Phase 6: Testing & Production
- [ ] **6.1** Testing
  - [ ] Add unit tests for new services
  - [ ] Create integration tests for ad generation
  - [ ] Test compliance system thoroughly
  - [ ] Add end-to-end tests for new UI

- [ ] **6.2** Security & Production
  - [ ] Review all new code for security issues
  - [ ] Add input validation for all new endpoints
  - [ ] Implement rate limiting for ad generation
  - [ ] Add comprehensive error handling

## Technical Integration Details

### New API Endpoints (Extending Existing System)
```
POST /api/ad-generation/campaign/analyze - Analyze campaign description
POST /api/ad-generation/headlines - Generate 10 headlines
POST /api/ad-generation/social-ads - Generate 10 social ads
POST /api/ad-generation/big-ideas - Generate big ideas
POST /api/ad-generation/regenerate - Regenerate with context
POST /api/compliance/check - Check content compliance
POST /api/compliance/validate - Validate generated content
GET /api/compliance/rules - Get compliance rules
GET /api/compliance/status - Get compliance dashboard data
```

### New Tools (Integrating with Existing Tool System)
```python
# New tools to add to TOOL_MAPPING in tool_service.py
"generate_trading_headlines": {
    "display_name": "Trading Headlines Generator",
    "type": "text",
    "provider": "anthropic",
    "tool_function": generate_trading_headlines,
},
"generate_trading_social_ads": {
    "display_name": "Trading Social Ads Generator", 
    "type": "text",
    "provider": "anthropic",
    "tool_function": generate_trading_social_ads,
},
"generate_trading_big_ideas": {
    "display_name": "Trading Big Ideas Generator",
    "type": "text", 
    "provider": "anthropic",
    "tool_function": generate_trading_big_ideas,
},
"check_trading_compliance": {
    "display_name": "Trading Compliance Checker",
    "type": "text",
    "provider": "anthropic", 
    "tool_function": check_trading_compliance,
}
```

### New Frontend Route Structure
```
/react/src/routes/
├── ad-generator.tsx          # Main ad generation interface
├── ad-generator/
│   ├── campaign-input.tsx    # Campaign description input
│   ├── document-upload.tsx   # PDF upload component
│   ├── headlines-display.tsx # Headlines results
│   ├── social-ads-display.tsx # Social ads results
│   ├── big-ideas-display.tsx # Big ideas results
│   └── compliance-panel.tsx  # Compliance status
```

### Brand Compliance Rules (Trading Platform Specific)
```python
PROHIBITED_PHRASES = [
    "get rich quick", "guaranteed profits", "risk-free trading",
    "safe investments", "sure wins", "beat the market",
    "insider tips", "secret strategies", "don't miss out",
    "limited time", "exclusive opportunity"
]

REQUIRED_DISCLAIMERS = [
    "Trading involves risk", "Past performance doesn't guarantee future results",
    "Only invest what you can afford to lose", "Trade responsibly"
]

COMPLIANCE_SAFE_TRIGGERS = [
    "Learn to trade", "Build trading skills", "Master the markets",
    "Take control of your investments", "Make informed decisions",
    "Understand market dynamics", "Join successful traders"
]
```

### Integration with Existing Services
- **WebSocket Integration**: Use existing `server/services/websocket_service.py` for real-time updates
- **Database Integration**: Extend existing `server/services/db_service.py` for campaign storage
- **File Service**: Use existing `server/services/file_service.py` for document uploads
- **Config Service**: Extend existing `server/services/config_service.py` for Claude configuration

## Success Criteria
- [ ] Generate 10 unique headlines from campaign description
- [ ] Generate 10 social ads with emotional triggers
- [ ] Process PDF documents and extract relevant content
- [ ] Create big ideas in Apple/Nike style
- [ ] Maintain context across regeneration requests
- [ ] Provide intuitive interface separate from chat/canvas
- [ ] Ensure 100% compliance with trading platform regulations
- [ ] Block all "get rich quick" and "safe winning" content
- [ ] Provide compliance scoring and validation
- [ ] Maintain audit trail of all compliance decisions
- [ ] Integrate seamlessly with existing Creative Forge system

## Review Section

### What We're Building
We're extending the existing Creative Forge AI design agent to include specialized trading platform ad generation capabilities. This leverages all the existing infrastructure while adding new, focused functionality.

### How It Works (Integration Approach)
1. **Leverage Existing System**: Use the current FastAPI backend, React frontend, and WebSocket infrastructure
2. **Add New Tools**: Extend the existing tool system with trading-specific generation tools
3. **New Route**: Create a dedicated ad generation interface separate from the existing chat/canvas
4. **Compliance Integration**: Build compliance checking into the existing generation pipeline
5. **Memory System**: Extend the existing database and session management for context memory

### Why This Approach
- **Faster Development**: Leverage existing, proven infrastructure
- **Consistent UX**: Maintain the same look and feel as existing features
- **Scalable**: Build on the existing multi-agent and tool system
- **Maintainable**: Follow existing patterns and architecture
- **Production Ready**: Use existing security, error handling, and deployment systems

### Technical Benefits
- **Existing AI Integration**: Already supports multiple AI providers including Anthropic
- **Real-time Updates**: WebSocket system already in place
- **File Processing**: Document upload system already exists
- **Database**: Session and message storage already implemented
- **Configuration**: Flexible config system already in place

This integration approach ensures we build on a solid foundation while adding the specialized trading platform features you need.
