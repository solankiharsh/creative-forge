# Canvas Streaming Issue - Debug Analysis

## Problem Statement
When user enters text on the homepage and creates a new canvas, the content is not streaming/appearing on the canvas immediately. The streaming works when already inside the canvas, but not on initial canvas creation from homepage.

## Flow Analysis

### Working Flow (From Canvas - Jaaz & Creative Forge)
1. User types in chat within canvas page
2. `onSendMessages` called → `sendMessages` API call
3. Messages saved to DB
4. Backend processes via `handle_chat`
5. Socket events emitted: `Delta`, `ToolCall`, `ImageGenerated`, etc.
6. Frontend listens to socket events and updates UI in real-time
7. ✅ **Streaming works perfectly**

### Broken Flow (From Homepage - Creative Forge)
1. User types on homepage
2. `createCanvasMutation` called → `createCanvas` API
3. Canvas created in DB
4. `asyncio.create_task(handle_chat(data))` fires async
5. Frontend navigates to `/canvas/$id?sessionId=xyz`
6. Canvas page loads, fetches canvas data
7. `initChat()` called → fetches `/api/chat_session/{sessionId}`
8. ❌ **Messages appear all at once, NO streaming**

## Root Cause Analysis

### Issue #1: Async Task Race Condition
```python
# server/routers/canvas.py line 26
asyncio.create_task(handle_chat(data))  # ⚠️ Fire and forget
await db_service.create_canvas(id, name, template_metadata)
return {"id": id}  # Returns immediately
```

**Problem**: The frontend navigates to the canvas page BEFORE the chat processing completes. By the time the socket listeners are set up on the new page, the streaming events have already been emitted and missed.

**Timeline**:
- T+0ms: `create_canvas` API called
- T+50ms: Response returned, frontend navigates
- T+100ms: Canvas page loads
- T+200ms: Socket event listeners registered  
- T+300ms: `handle_chat` starts emitting socket events ⚠️ **But listeners were only registered at T+200ms!**
- T+500ms: Chat completes, messages saved to DB
- T+600ms: `initChat()` fetches all messages at once

### Issue #2: Missing Session Initialization Event Handling

Creative Forge has the event type defined but may not be emitting it consistently:

```typescript
// creative-forge-new/react/src/lib/socket.ts line 144-146
case ISocket.SessionEventType.SessionInitialized:
  eventBus.emit('Socket::Session::SessionInitialized', data)
  break
```

But looking at jaaz, this event is properly handled in the backend to notify when processing starts.

### Issue #3: initCanvas Flag Timing

```typescript  
// creative-forge-new/react/src/routes/index.tsx line 45
onSuccess: (data, variables) => {
  setInitCanvas(true)  // Sets pending state
  navigate({...})      // Navigates immediately
}
```

```typescript
// creative-forge-new/react/src/components/chat/Chat.tsx line 84-86
const [pending, setPending] = useState<PendingType>(
  initCanvas ? 'text' : false  // ✅ Good - shows spinner
)
```

The `initCanvas` flag correctly sets pending state, but the socket events are still missed due to timing.

## Comparison with Jaaz

Jaaz has the SAME code structure:
```typescript
// jaaz/react/src/routes/index.tsx - IDENTICAL
onSuccess: (data, variables) => {
  setInitCanvas(true)
  navigate({...})
}
```

### Backend Comparison:

**Creative Forge:**
```python
# Only sends session_initialized if backend generated the ID
if session_id_was_generated:
    await send_to_websocket(session_id, {
        'type': 'session_initialized',
        'session_id': session_id,
        'canvas_id': canvas_id,
    })
```

**Jaaz:**
```python
# Does NOT send session_initialized event at all
# Just starts processing directly
```

### ⚠️ CRITICAL FINDING:

**Neither jaaz nor Creative Forge send a session_initialized event when the session_id is provided by the frontend (which is the normal case from homepage).**

This means BOTH should have the streaming issue, BUT the user reports jaaz works. This suggests:

1. **Socket stays connected globally in jaaz** - listeners are already registered before navigation
2. **Different timing** - jaaz backend might be slightly slower, giving frontend time to set up
3. **Frontend architecture difference** - jaaz might handle socket events differently
4. **Supabase queries in Creative Forge might be faster** - processing completes BEFORE socket listeners are set up

## Recommended Solutions

### Solution 1: Wait for First Socket Event (Recommended ⭐)

Emit a `SessionInitialized` event from backend BEFORE starting chat processing:

```python
# server/services/chat_service.py
async def handle_chat(data: Dict[str, Any]) -> None:
    session_id = data.get('session_id')
    canvas_id = data.get('canvas_id')
    
    # ✅ Emit initialization event FIRST
    await send_to_websocket(session_id, {
        'type': 'session_initialized',
        'session_id': session_id,
        'canvas_id': canvas_id,
    })
    
    # Small delay to ensure frontend receives it
    await asyncio.sleep(0.1)
    
    # Now start processing...
    # Rest of the chat handling code
```

Frontend can then wait for this event before considering the session "ready".

### Solution 2: Backend-Triggered Navigation

Don't navigate immediately. Wait for backend to signal ready:

```typescript
// homepage
createCanvasMutation({...}, {
  onSuccess: (data) => {
    setInitCanvas(true)
    // DON'T navigate yet
    
    // Listen for session_initialized event
    const handler = (event) => {
      if (event.canvas_id === data.id) {
        navigate({...})
        eventBus.off('Socket::Session::SessionInitialized', handler)
      }
    }
    eventBus.on('Socket::Session::SessionInitialized', handler)
    
    // Timeout fallback
    setTimeout(() => {
      navigate({...})
    }, 2000)
  }
})
```

### Solution 3: Fetch-Then-Stream Pattern

Change `/api/canvas/create` to NOT start chat processing:

```python
@router.post("/create")
async def create_canvas(request: Request):
    data = await request.json()
    id = data.get('canvas_id')
    name = data.get('name')
    
    # ❌ DON'T start chat here
    # asyncio.create_task(handle_chat(data))
    
    await db_service.create_canvas(id, name, template_metadata)
    return {"id": id, "session_id": data.get('session_id')}
```

Then frontend starts chat AFTER navigation:

```typescript
onSuccess: (data, variables) => {
  setInitCanvas(true)
  navigate({...}, {
    onComplete: () => {
      // NOW start the chat from canvas page
      sendMessages({
        sessionId: variables.session_id,
        canvasId: data.id,
        newMessages: variables.messages,
        ...
      })
    }
  })
}
```

### Solution 4: Global Socket Listener (Quick Fix ⚡)

Keep socket listeners registered globally, not per-component:

```typescript
// App.tsx or socket context
useEffect(() => {
  // Register ALL socket listeners globally
  // They check session_id/canvas_id to filter relevant events
  eventBus.on('Socket::Session::Delta', handleDelta)
  eventBus.on('Socket::Session::ToolCall', handleToolCall)
  // ... etc
  
  return () => {
    // cleanup
  }
}, [])
```

Components just read from a global message store.

## Next Steps

1. ✅ **Check if jaaz emits `SessionInitialized` event** - compare backend
2. ✅ **Measure timing** - add console.logs to see exact timing of events
3. ⭐ **Implement Solution 1** - Emit initialization event and add small delay
4. 🧪 **Test streaming** - Verify messages stream properly from homepage

## Additional Investigation Needed

- [ ] Check if jaaz backend has any delays/sleeps before processing
- [ ] Compare socket.io configuration between jaaz and creative-forge
- [ ] Check if there's any difference in how sessions are initialized
- [ ] Verify Supabase queries are fast (no blocking operations)
- [ ] Check browser console for any socket connection errors

## Testing Checklist

After implementing fix:
- [ ] Enter text on homepage → should stream to canvas
- [ ] Images should appear on canvas as they're generated
- [ ] Tool calls should show progress in real-time
- [ ] Entering text in canvas should still work (don't break existing flow)
- [ ] Multiple rapid requests should queue properly

