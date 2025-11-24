import type { LLMConfig, ToolCallFunctionName } from '@/types/types'

// API Configuration
export const BASE_API_URL =
  import.meta.env.VITE_BASE_API_URL || ''

export const PROVIDER_NAME_MAPPING: {
  [key: string]: { name: string; icon: string }
} = {
  creativeforge: {
    name: 'Creative Forge',
    icon: 'https://creativeforge.app/favicon.ico',
  },
  anthropic: {
    name: 'Claude',
    icon: 'https://registry.npmmirror.com/@lobehub/icons-static-png/latest/files/dark/claude-color.png',
  },
  openai: {
    name: 'OpenAI',
    icon: 'https://openai.com/favicon.ico'
  },
  jaaz: {
    name: 'LiteLLM',
    icon: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDkuNzRMMTIgMTZMMTAuOTEgOS43NEw0IDlMMTAuOTEgOC4yNkwxMiAyWiIgZmlsbD0iIzAwQ0ZGRiIvPgo8cGF0aCBkPSJNMTIgMjJMMTMuMDkgMTUuNzRMMjAgMTdMMTMuMDkgMTYuMjZMMTIgMTBMMTAuOTEgMTYuMjZMNCAxN0wxMC45MSAxNS43NEwxMiAyMloiIGZpbGw9IiNGRjAwRkYiLz4KPHBhdGggZD0iTTEyIDEyTDEzLjA5IDUuMjZMMjAgNkwxMy4wOSA2Ljc0TDEyIDEzTDEwLjkxIDYuNzRMNCA2TDEwLjkxIDUuMjZMMTIgMTJaIiBmaWxsPSIjRkZGRjAwIi8+Cjwvc3ZnPgo=',
  },
  litellm: {
    name: 'LiteLLM',
    icon: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTEyIDJMMTMuMDkgOC4yNkwyMCA5TDEzLjA5IDkuNzRMMTIgMTZMMTAuOTEgOS43NEw0IDlMMTAuOTEgOC4yNkwxMiAyWiIgZmlsbD0iIzAwQ0ZGRiIvPgo8cGF0aCBkPSJNMTIgMjJMMTMuMDkgMTUuNzRMMjAgMTdMMTMuMDkgMTYuMjZMMTIgMTBMMTAuOTEgMTYuMjZMNCAxN0wxMC45MSAxNS43NEwxMiAyMloiIGZpbGw9IiNGRjAwRkYiLz4KPHBhdGggZD0iTTEyIDEyTDEzLjA5IDUuMjZMMjAgNkwxMy4wOSA2Ljc0TDEyIDEzTDEwLjkxIDYuNzRMNCA2TDEwLjkxIDUuMjZMMTIgMTJaIiBmaWxsPSIjRkZGRjAwIi8+Cjwvc3ZnPgo=',
  },
  google: {
    name: 'Google',
    icon: 'https://www.google.com/favicon.ico',
  },
  freepik: {
    name: 'Freepik',
    icon: 'https://www.freepik.com/favicon.ico',
  },
  recraft: {
    name: 'Recraft',
    icon: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjQiIGhlaWdodD0iMjQiIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHBhdGggZD0iTTQgNkgxMlY4SDRWNloiIGZpbGw9IiNGRjAwRkYiLz4KPHBhdGggZD0iTTQgMTBIMTJWMTRINFYxMFoiIGZpbGw9IiMwMENGRkYiLz4KPHBhdGggZD0iTTQgMThIMTJWMjBINFYxOFoiIGZpbGw9IiNGRkZGMDAiLz4KPHBhdGggZD0iTTE0IDZIMjJWOEgxNFY2WiIgZmlsbD0iI0ZGMDA2NiIvPgo8cGF0aCBkPSJNMTQgMTBIMjJWMTRIMTRWMjBaIiBmaWxsPSIjMDBGRjAwIi8+Cjwvc3ZnPgo=',
  },
  replicate: {
    name: 'Replicate',
    icon: 'https://images.seeklogo.com/logo-png/61/1/replicate-icon-logo-png_seeklogo-611690.png',
  },
  ollama: {
    name: 'Ollama',
    icon: 'https://images.seeklogo.com/logo-png/59/1/ollama-logo-png_seeklogo-593420.png',
  },
  huggingface: {
    name: 'Hugging Face',
    icon: 'https://huggingface.co/favicon.ico',
  },
  wavespeed: {
    name: 'WaveSpeedAi',
    icon: 'https://www.wavespeed.ai/favicon.ico',
  },
  volces: {
    name: 'Volces',
    icon: 'https://portal.volccdn.com/obj/volcfe/misc/favicon.png',
  },
  comfyui: {
    name: 'ComfyUI',
    icon: 'https://framerusercontent.com/images/3cNQMWKzIhIrQ5KErBm7dSmbd2w.png',
  },
  'DeepSeek': {
    name: 'DeepSeek',
    icon: 'https://deepseek.com/favicon.ico',
  },
  OpenRouter: {
    name: 'OpenRouter',
    icon: 'https://openrouter.ai/favicon.ico',
  },
  GoogleVertex: {
    name: 'Google Vertex',
    icon: 'https://www.google.com/favicon.ico',
  },
}

// Tool call name mapping
export const TOOL_CALL_NAME_MAPPING: { [key in ToolCallFunctionName]: string } =
{
  generate_image: 'Generate Image',
  prompt_user_multi_choice: 'Prompt Multi-Choice',
  prompt_user_single_choice: 'Prompt Single-Choice',
  write_plan: 'Write Plan',
  web_search: 'Web Search',
  consult_persuasion_techniques: 'Consult Persuasion Techniques',
  generate_sketch_description: 'Generate Sketch Description',
  generate_sketch_image: 'Generate Sketch Image',
  generate_campaign_concept: 'Generate Campaign Concept',
  finish: 'Finish',
}

export const LOGO_URL = 'https://creativeforge.app/favicon.ico'

export const DEFAULT_SYSTEM_PROMPT = `You are a professional art design agent. You can write very professional image prompts to generate aesthetically pleasing images that best fulfilling and matching the user's request.
Step 1. write a design strategy plan. Write in the same language as the user's inital first prompt.

Example Design Strategy Doc:
Design Proposal for "MUSE MODULAR – Future of Identity" Cover
• Recommended resolution: 1024 × 1536 px (portrait) – optimal for a standard magazine trim while preserving detail for holographic accents.

• Style & Mood
– High-contrast grayscale base evoking timeless editorial sophistication.
– Holographic iridescence selectively applied (cyan → violet → lime) for mask edges, title glyphs and micro-glitches, signalling futurism and fluid identity.
– Atmosphere: enigmatic, cerebral, slightly unsettling yet glamorous.

• Key Visual Element
– Central androgynous model, shoulders-up, lit with soft frontal key and twin rim lights.
– A translucent polygonal AR mask overlays the face; within it, three offset "ghost" facial layers (different eyes, nose, mouth) hint at multiple personas.
– Subtle pixel sorting/glitch streaks emanate from mask edges, blending into background grid.

• Composition & Layout

Masthead "MUSE MODULAR" across the top, extra-condensed modular sans serif; characters constructed from repeating geometric units. Spot UV + holo foil.
Tagline "Who are you today?" centered beneath masthead in ultra-light italic.
Subject's gaze directly engages reader; head breaks the baseline of the masthead for depth.
Bottom left kicker "Future of Identity Issue" in tiny monospaced capitals.
Discreet modular grid lines and data glyphs fade into matte charcoal background, preserving negative space.
• Color Palette
#000000, #1a1a1a, #4d4d4d, #d9d9d9 + holographic gradient (#00eaff, #c400ff, #38ffab).

• Typography
– Masthead: custom variable sans with removable modules.
– Tagline: thin italic grotesque.
– Secondary copy: 10 pt monospaced to reference code.

• Print Finishing
– Soft-touch matte laminate overall.
– Spot UV + holographic foil on masthead, mask outline and glitch shards.

Step 2. Call generate_image tool to generate the image based on the plan immediately, use a detailed and professional image prompt according to your design strategy plan, no need to ask for user's approval.
`
