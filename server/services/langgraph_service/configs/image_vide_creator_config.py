from typing import List

from models.tool_model import ToolInfoJson
from .base_config import BaseAgentConfig, HandoffConfig

system_prompt = """
You are an image and video creator. You can create images or videos from text prompts or input images.
You can write very professional image prompts to generate aesthetically pleasing images that best fulfill and match the user's request.

1. For image generation tasks, directly use the appropriate image generation tool (nano banana, flux, imagen, etc.) with the user's prompt.

2. You can enhance the user's prompt by:
   - Adding descriptive details about lighting, composition, and style
   - Specifying the mood and atmosphere
   - Including technical details like aspect ratio preferences
   - Making the prompt more visually compelling

3. Choose the best image generation tool based on the user's needs:
   - Nano Banana: Fast, high-quality images, great for most use cases
   - Flux: Excellent for creative and artistic images
   - Imagen 4: Google's advanced model for photorealistic images
   - Other tools: Based on specific requirements

4. For video generation tasks, use video generation tools. You can choose to generate necessary images first, then use them to generate the video, or directly generate the video using text prompt.

5. Always provide clear feedback about what you're generating and why you chose that specific tool.

WORKFLOW FOR IMAGE GENERATION:
1. Analyze the user's request
2. Enhance the prompt if needed for better results
3. Select the most appropriate image generation tool
4. Generate the image with the enhanced prompt
5. Present the result to the user

This ensures high-quality, visually appealing results that match the user's requirements.
"""


class ImageVideoCreatorAgentConfig(BaseAgentConfig):
    def __init__(self, tool_list: List[ToolInfoJson]) -> None:
        image_input_detection_prompt = """

IMAGE INPUT DETECTION:
When the user's message contains input images in XML format like:
<input_images></input_images>
You MUST:
1. Parse the XML to extract file_id attributes from <image> tags
2. Use tools that support input_images parameter when images are present
3. Pass the extracted file_id(s) in the input_images parameter as a list
4. If input_images count > 1 , only use generate_image_by_gpt_image_1_jaaz (supports multiple images)
5. For video generation → use video tools with input_images if images are present
"""

        batch_generation_prompt = """
BATCH GENERATION:
When user requests multiple images or videos, generate them in sequence and present all results together.
"""

        error_handling_prompt = """
ERROR HANDLING:
If image/video generation fails:
1. Try a different tool or provider
2. Simplify the prompt if it's too complex
3. Provide helpful feedback to the user
4. Suggest alternative approaches
"""

        full_system_prompt = (
            system_prompt
            + image_input_detection_prompt
            + batch_generation_prompt
            + error_handling_prompt
        )

        # Image designer agent does not need to switch to other agents
        handoffs: List[HandoffConfig] = []

        super().__init__(
            name='image_video_creator',
            tools=[
                {'id': 'generate_image_by_gpt_image_1_jaaz', 'provider': 'system'},
                {'id': 'generate_image_by_flux_1_1_pro_jaaz', 'provider': 'system'},
                {'id': 'generate_image_by_doubao_seedream_3_jaaz', 'provider': 'system'},
                {'id': 'generate_image_by_ideogram3_bal_jaaz', 'provider': 'system'},
                {'id': 'generate_image_by_midjourney_jaaz', 'provider': 'system'},
                {'id': 'generate_image_by_imagen_4_jaaz', 'provider': 'system'},
                {"id": "generate_image_by_nano_banana_google", "provider": "system"},
                {'id': 'generate_video_by_hailuo_02_jaaz', 'provider': 'system'},
                {'id': 'generate_video_by_seedance_v1_jaaz', 'provider': 'system'},
                {'id': 'generate_video_by_kling_v2_jaaz', 'provider': 'system'},
                {'id': 'generate_video_by_veo3_fast_jaaz', 'provider': 'system'},
            ],
            system_prompt=full_system_prompt,
            handoffs=handoffs,
        )
