# services/OpenAIAgents_service/jaaz_agent.py

from typing import Dict, Any, List
import asyncio
import os
from nanoid import generate
from tools.utils.image_canvas_utils import save_image_to_canvas
from tools.utils.image_utils import get_image_info_and_save
from services.config_service import FILES_DIR
from common import DEFAULT_PORT
from ..creative_forge_service import CreativeForgeService


async def create_jaaz_response(
    messages: List[Dict[str, Any]], session_id: str = "", canvas_id: str = ""
) -> Dict[str, Any]:
    """Create a response for magic image generation"""
    try:
        # Get image content
        user_message: Dict[str, Any] = messages[-1]
        image_content: str = ""

        if isinstance(user_message.get('content'), list):
            for content_item in user_message['content']:
                if content_item.get('type') == 'image_url':
                    image_content = content_item.get('image_url', {}).get('url', "")
                    break

        if not image_content:
            return {
                'role': 'assistant',
                'content': [{'type': 'text', 'text': '✨ not found input image'}],
            }

        # Create Creative Forge service
        try:
            creative_forge_service = CreativeForgeService()
        except ValueError as e:
            print(f"❌ Creative Forge service configuration error: {e}")
            return {
                'role': 'assistant',
                'content': [
                    {'type': 'text', 'text': '✨ Cloud API Key not configured'}
                ],
            }

        # Generate magic image
        result = await creative_forge_service.generate_magic_image(image_content)
        if not result:
            return {
                'role': 'assistant',
                'content': [{'type': 'text', 'text': '✨ Magic generation failed'}],
            }

        # Check if there is an error
        if result.get('error'):
            error_msg = result['error']
            print(f"❌ Magic generation error: {error_msg}")
            return {
                'role': 'assistant',
                'content': [
                    {'type': 'text', 'text': f'✨ Magic Generation Error: {error_msg}'}
                ],
            }

        # Check if there is a result URL
        if not result.get('result_url'):
            return {
                'role': 'assistant',
                'content': [
                    {
                        'type': 'text',
                        'text': '✨ Magic generation failed: No result URL',
                    }
                ],
            }

        # Initialize variables for filename and result URL
        filename = ""
        result_url = result['result_url']
        image_url = result_url

        # Save image to canvas if session_id and canvas_id are provided
        if session_id and canvas_id:
            try:
                # Generate a unique filename for the image
                file_id = generate(size=10)
                file_path_without_extension = os.path.join(FILES_DIR, file_id)

                # Download and save image to the file system
                mime_type, width, height, extension = await get_image_info_and_save(
                    image_url, file_path_without_extension, is_b64=False
                )

                # Reduce the image size by half
                width = max(1, int(width / 2))
                height = max(1, int(height / 2))

                # Generate filename for the image
                filename = f'{file_id}.{extension}'

                # Save image to canvas if session_id and canvas_id are provided
                image_url = await save_image_to_canvas(
                    session_id, canvas_id, filename, mime_type, width, height
                )
                print(f"✨ Image saved to canvas: {filename}")
            except Exception as e:
                print(f"❌ Failed to save image to canvas: {e}")

        return {
            'role': 'assistant',
            # ✅ FIX: Use relative URL instead of hardcoded localhost
            'content': f'✨ Magic Success!!!\n\nResult url: {result_url}\n\n![image_id: {filename}]({image_url})',
        }

    except (asyncio.TimeoutError, Exception) as e:
        # Check if it is a timeout related error and return a timeout message
        error_msg = str(e).lower()
        if 'timeout' in error_msg or 'timed out' in error_msg:
            return {
                'role': 'assistant',
                'content': [{'type': 'text', 'text': '✨ time out'}],
            }
        else:
            print(f"❌ Error creating magic response: {e}")
            return {
                'role': 'assistant',
                'content': [
                    {'type': 'text', 'text': f'✨ Magic Generation Error: {str(e)}'}
                ],
            }


if __name__ == "__main__":
    asyncio.run(create_jaaz_response([]))
