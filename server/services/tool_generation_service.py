"""
Tool Generation Service - Uses AI to generate custom tools based on documents and instructions
Similar to OpenAI's Custom GPTs with comprehensive document knowledge integration
"""

import re
import logging
from typing import List, Dict, Any, cast
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from langchain_core.messages import HumanMessage, SystemMessage
from services.config_service import config_service
from services.document_processing_service import document_processing_service

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ToolGenerationService:
    def __init__(self):
        self.llm = None
        self.document_processor = document_processing_service

    def _get_llm(self):
        """Get or initialize the language model for tool generation"""
        if self.llm is None:
            try:
                logger.info("🔧 Initializing LLM for tool generation...")

                # Use the same pattern as other tools in the codebase
                openai_config = config_service.app_config.get('openai', {})
                logger.info(
                    f"🔧 OpenAI config found: {bool(openai_config.get('api_key'))}"
                )

                if openai_config.get('api_key'):
                    self.llm = ChatOpenAI(
                        model="gpt-5-chat-latest",
                        api_key=SecretStr(openai_config.get('api_key', "")),
                        temperature=0.1,
                    )
                    logger.info("✅ LLM initialized successfully")
                else:
                    logger.error("❌ No OpenAI API key found in config")
                    raise Exception("OpenAI API key not configured")
            except Exception as e:
                logger.error(f"❌ Failed to initialize LLM for tool generation: {e}")
                raise Exception(f"Language model not initialized: {e}")
        return self.llm

    async def generate_tool(
        self,
        tool_name: str,
        tool_description: str,
        instructions: str,
        documents: List[Dict[str, Any]],
        gpt_context: Dict[str, Any],
    ) -> str:
        """Generate a custom tool based on provided instructions and documents"""

        logger.info(f"🚀 Starting tool generation for: {tool_name}")
        logger.info(f"📚 Processing {len(documents)} documents")
        logger.info(f"🎯 GPT Context: {gpt_context.get('name', 'Unknown')}")

        llm = self._get_llm()

        # Process documents to extract comprehensive knowledge (like OpenAI Custom GPTs)
        document_contents: List[Dict[str, Any]] = []
        total_content_length = 0

        for doc in documents:
            try:
                logger.info(
                    f"📄 Processing document: {doc.get('original_name', 'Unknown')}"
                )

                # Use the comprehensive document processing service
                result = self.document_processor.extract_text_from_file(
                    doc['file_path'], doc.get('mime_type', 'text/plain')
                )

                if result['success']:
                    content = result['content']
                    metadata = result['metadata']

                    # Log extraction details
                    logger.info(
                        f"✅ Successfully extracted {len(content):,} characters"
                    )
                    logger.info(
                        f"📊 Extraction method: {metadata.get('extraction_method', 'unknown')}"
                    )
                    if 'total_pages' in metadata:
                        logger.info(f"📄 Total pages: {metadata.get("total_pages", 0)}")

                    # Limit content to avoid token limits while preserving important information
                    max_content_length = (
                        100000  # Increased limit for better knowledge retention
                    )
                    if len(content) > max_content_length:
                        # Smart truncation - try to keep complete sections
                        truncated_content = self._smart_truncate(
                            content, max_content_length
                        )
                        content = (
                            truncated_content
                            + "\n\n[Content truncated for token limits - full document available for reference]"
                        )
                        logger.info(
                            f"📝 Content truncated from {len(result['content']):,} to {len(content):,} characters"
                        )

                    document_contents.append(
                        {
                            'filename': doc['original_name'],
                            'content': content,
                            'type': doc.get('mime_type', 'text/plain'),
                            'metadata': metadata,
                            'extraction_success': True,
                        }
                    )

                    total_content_length += len(content)

                else:
                    logger.error(
                        f"❌ Failed to extract content: {result.get('error', 'Unknown error')}"
                    )
                    document_contents.append(
                        {
                            'filename': doc['original_name'],
                            'content': f"[Error extracting document content: {result.get('error', 'Unknown error')}]",
                            'type': 'error',
                            'metadata': result.get('metadata', {}),
                            'extraction_success': False,
                        }
                    )

            except Exception as e:
                logger.error(
                    f"❌ Failed to process document {doc.get('original_name', 'Unknown')}: {e}"
                )
                document_contents.append(
                    {
                        'filename': doc.get('original_name', 'Unknown'),
                        'content': f"[Error processing document: {str(e)}]",
                        'type': 'error',
                        'metadata': {},
                        'extraction_success': False,
                    }
                )

        logger.info(
            f"📚 Total document content processed: {total_content_length:,} characters"
        )
        logger.info(
            f"📄 Successfully processed {sum(1 for doc in document_contents if doc['extraction_success'])}/{len(document_contents)} documents"
        )

        # Create the tool generation prompt with comprehensive document knowledge
        system_prompt = self._create_system_prompt()
        user_prompt = self._create_user_prompt(
            tool_name, tool_description, instructions, document_contents, gpt_context
        )

        logger.info(f"📝 Generated prompt for tool: {tool_name}")
        logger.info(f"📊 Prompt length: {len(user_prompt):,} characters")

        # Generate the tool code
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        logger.info("🤖 Calling OpenAI API for tool generation...")
        try:
            response = await llm.ainvoke(messages)
            tool_code = self._extract_python_code(
                str(response.content)
                if isinstance(response.content, str)
                else str(response.content[0]) if response.content else ""
            )  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]

            logger.info(
                f"✅ Tool code generated successfully ({len(tool_code):,} characters)"
            )

            # Validate and clean the generated code
            validated_code = self._validate_and_clean_code(tool_code, tool_name)

            logger.info(f"🔧 Tool code validated and cleaned")
            return validated_code

        except Exception as e:
            logger.error(f"❌ OpenAI API call failed: {e}")
            raise Exception(f"Failed to generate tool code: {e}")

    def _smart_truncate(self, content: str, max_length: int) -> str:
        """Smart truncation that tries to preserve complete sections"""
        if len(content) <= max_length:
            return content

        # Try to find good break points (paragraphs, sections, etc.)
        break_points = ['\n\n', '\n', '. ', '! ', '? ']

        for break_point in break_points:
            truncated = content[:max_length]
            last_break = truncated.rfind(break_point)

            if (
                last_break > max_length * 0.8
            ):  # Only use if we keep at least 80% of content
                return content[: last_break + len(break_point)]

        # Fallback to simple truncation
        return content[:max_length]

    def _create_system_prompt(self) -> str:
        """Create the system prompt for tool generation"""
        return """You are an expert Python developer specializing in creating LangChain tools for the Creative Forge platform.

Your task is to generate complete, working Python tool files that follow the existing patterns in the codebase.

IMPORTANT REQUIREMENTS:
1. Use the @tool decorator from langchain_core.tools
2. Include proper Pydantic input schemas with Field descriptions
3. Include InjectedToolCallId parameter for tool tracking
4. Follow the existing naming conventions and patterns
5. Include comprehensive docstrings and error handling
6. Make tools that integrate with the existing canvas/image/video system when applicable
7. Use the provided document knowledge to create intelligent, context-aware tools
8. The tool should leverage the uploaded documents' knowledge to provide intelligent responses
9. Reference specific techniques, formulas, or information from the documents in your tool logic
10. Make the tool highly intelligent and context-aware based on the provided knowledge

TOOL STRUCTURE TEMPLATE:
```python
from pydantic import BaseModel, Field
from typing import Optional, Annotated, List
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId

class ToolInputSchema(BaseModel):
    # Define input parameters based on the tool requirements
    parameter: str = Field(description="Description of parameter")
    tool_call_id: Annotated[str, InjectedToolCallId]

@tool(
    "tool_name",
    description="Clear description of what the tool does",
    args_schema=ToolInputSchema,
)
def tool_function(
    parameter: str,
    config: RunnableConfig,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> str:
    \"\"\"Tool implementation that uses document knowledge\"\"\"
    try:
        # Implementation logic here
        # Use document knowledge and instructions to create intelligent behavior
        # Reference the uploaded documents' content in your logic
        # Apply specific techniques, formulas, or principles from the documents
        
        result = "Tool output based on document knowledge"
        return result
    except Exception as e:
        return f"Error: {str(e)}"
```

Generate complete, production-ready code that can be directly saved and imported. The tool should intelligently use the provided document knowledge and reference specific content from the documents."""

    def _create_user_prompt(
        self,
        tool_name: str,
        tool_description: str,
        instructions: str,
        document_contents: List[Dict[str, str]],
        gpt_context: Dict[str, Any],
    ) -> str:
        """Create the user prompt with specific requirements and comprehensive document knowledge"""

        # Build comprehensive document knowledge section (like OpenAI Custom GPTs)
        documents_text = ""
        if document_contents:
            documents_text = "\n\n📚 COMPREHENSIVE DOCUMENT KNOWLEDGE BASE:\n"
            documents_text += "The following documents have been uploaded and their content extracted for use in tool generation:\n\n"

            for i, doc in enumerate(document_contents, 1):
                documents_text += f"--- DOCUMENT {i}: {doc['filename']} ---\n"
                documents_text += f"Type: {doc['type']}\n"
                documents_text += (
                    f"Extraction Success: {doc.get('extraction_success', False)}\n"
                )

                if doc.get("metadata"):
                    metadata = cast(Dict[str, Any], doc["metadata"])
                    if 'extraction_method' in metadata:
                        documents_text += f"Extraction Method: {metadata.get("extraction_method", "unknown")}\n"
                    if 'total_pages' in metadata:
                        documents_text += (
                            f"Total Pages: {metadata.get("total_pages", 0)}\n"
                        )
                    if 'total_paragraphs' in metadata:
                        documents_text += (
                            f"Total Paragraphs: {metadata.get("total_paragraphs", 0)}\n"
                        )

                documents_text += (
                    f"Content Length: {len(doc['content']):,} characters\n"
                )
                documents_text += f"Content:\n{doc['content']}\n\n"

        return f"""Generate a LangChain tool with the following specifications:

🎯 TOOL SPECIFICATIONS:
- Tool Name: {tool_name}
- Tool Description: {tool_description}

📋 DETAILED INSTRUCTIONS:
{instructions}

�� GPT CONTEXT:
- Name: {gpt_context.get('name', 'Custom GPT')}
- Description: {gpt_context.get('description', '')}
- Instructions: {gpt_context.get('instructions', '')}

{documents_text}

🔧 REQUIREMENTS:
1. Create a complete Python file that can be saved as '{tool_name.lower().replace(' ', '_')}.py'
2. The tool should intelligently use the provided document knowledge to provide accurate, context-aware responses
3. Include proper error handling and validation
4. Follow the existing Creative Forge tool patterns
5. Make the tool highly useful and intelligent based on the provided knowledge
6. Include comprehensive docstrings explaining the tool's functionality
7. The tool should reference and utilize the document content in its logic
8. Provide examples of how the document knowledge is applied
9. Use specific techniques, formulas, or principles from the documents
10. Make the tool context-aware and intelligent based on the uploaded knowledge

💡 IMPLEMENTATION NOTES:
- Use the document content to create intelligent responses
- Reference specific techniques, formulas, or information from the documents
- Make the tool context-aware based on the uploaded knowledge
- Ensure the tool can handle various inputs and provide relevant outputs based on the document knowledge
- Apply the knowledge from the documents in practical, actionable ways
- Include logic that demonstrates understanding of the document content

Generate ONLY the Python code, no additional explanations."""

    def _extract_python_code(self, response: str) -> str:
        """Extract Python code from the response"""
        # Look for code blocks
        code_blocks = re.findall(r'```python\n(.*?)\n```', response, re.DOTALL)
        if code_blocks:
            return code_blocks[0]

        # Look for any code block
        code_blocks = re.findall(r'```\n(.*?)\n```', response, re.DOTALL)
        if code_blocks:
            return code_blocks[0]

        # If no code blocks found, return the entire response
        return response.strip()

    def _validate_and_clean_code(self, code: str, tool_name: str) -> str:
        """Validate and clean the generated code"""
        logger.info(f"🔧 Validating and cleaning code for {tool_name}")

        # Basic validation - ensure required imports are present
        required_imports = [
            "from langchain_core.tools import tool",
            "from pydantic import BaseModel, Field",
            "from langchain_core.tools import InjectedToolCallId",
        ]

        for import_stmt in required_imports:
            if import_stmt not in code:
                # Add missing imports at the top
                code = import_stmt + "\n" + code
                logger.info(f"➕ Added missing import: {import_stmt}")

        # Ensure the tool function name matches the expected pattern

        # Add any missing standard imports
        standard_imports = [
            "from typing import Optional, Annotated, List",
            "from langchain_core.runnables import RunnableConfig",
        ]

        for import_stmt in standard_imports:
            if import_stmt not in code and any(
                keyword in code for keyword in import_stmt.split()[-1:]
            ):
                code = import_stmt + "\n" + code
                logger.info(f"➕ Added missing import: {import_stmt}")

        logger.info(f"✅ Code validation complete for {tool_name}")
        return code


# Global instance
tool_generation_service = ToolGenerationService()
