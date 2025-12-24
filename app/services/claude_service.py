"""
Claude service for AI-powered conversations.
Integrates with Anthropic's Claude API.
"""

import logging
from typing import Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)

# Lazy loading for the Anthropic client
_client = None


def _get_client():
    """Lazily initialize the Anthropic client."""
    global _client
    if _client is None:
        if not settings.is_claude_available:
            raise ValueError(
                "Anthropic API key not configured. "
                "Set ANTHROPIC_API_KEY in your environment."
            )
        try:
            import anthropic
            _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            logger.info("Anthropic client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Anthropic client: {e}")
            raise
    return _client


class ClaudeService:
    """
    Service for interacting with Claude AI.
    
    Provides chat completions with memory context integration.
    """

    def __init__(self):
        """Initialize the Claude service."""
        self.model = settings.claude_model
        self.max_tokens = settings.claude_max_tokens
        self._client = None

    @property
    def client(self):
        """Get the Anthropic client, initializing if necessary."""
        if self._client is None:
            self._client = _get_client()
        return self._client

    def is_available(self) -> bool:
        """Check if Claude is available."""
        return settings.is_claude_available

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def chat(
        self,
        messages: list[dict],
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send a chat request to Claude.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt
            max_tokens: Optional max tokens override
            
        Returns:
            Claude's response text
        """
        if not self.is_available():
            raise ValueError("Claude API is not configured")

        try:
            # Format messages for Claude API
            formatted_messages = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                
                # Claude API only accepts 'user' and 'assistant' roles
                if role == "system":
                    continue  # System messages go in the system parameter
                elif role in ("user", "assistant"):
                    formatted_messages.append({
                        "role": role,
                        "content": content,
                    })

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens or self.max_tokens,
                system=system_prompt or "You are a helpful AI assistant with access to the user's memories.",
                messages=formatted_messages,
            )

            return response.content[0].text

        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise

    async def chat_with_context(
        self,
        user_message: str,
        conversation_history: list[dict],
        memory_context: list[str],
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Chat with Claude using memory context.
        
        Args:
            user_message: The current user message
            conversation_history: Previous messages in the conversation
            memory_context: List of relevant memory contents
            system_prompt: Optional custom system prompt
            
        Returns:
            Claude's response
        """
        # Build system prompt with memories
        memory_section = ""
        if memory_context:
            memory_section = "\n\n## Relevant Memories\n" + "\n".join(
                f"- {memory}" for memory in memory_context
            )

        full_system = (
            system_prompt or
            "You are a helpful AI assistant. Use the provided memories to give personalized, context-aware responses."
        )
        full_system += memory_section

        # Add the current user message to history
        messages = list(conversation_history)
        messages.append({"role": "user", "content": user_message})

        return await self.chat(messages, system_prompt=full_system)

    async def summarize_text(self, text: str, max_length: int = 200) -> str:
        """
        Summarize a piece of text.
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary in words
            
        Returns:
            Summary text
        """
        messages = [
            {
                "role": "user",
                "content": f"Summarize the following text in {max_length} words or less:\n\n{text}",
            }
        ]

        return await self.chat(
            messages,
            system_prompt="You are a helpful assistant that creates concise summaries.",
            max_tokens=500,
        )

    async def rate_importance(self, memory_content: str) -> float:
        """
        Rate the importance of a memory.
        
        Args:
            memory_content: The memory text to rate
            
        Returns:
            Importance score from 0.0 to 1.0
        """
        messages = [
            {
                "role": "user",
                "content": f"""Rate the importance of this memory on a scale of 0.0 to 1.0.
Consider factors like:
- How likely is this to be useful in future conversations?
- Is this a fact, preference, or general observation?
- How specific and actionable is this information?

Memory: {memory_content}

Respond with ONLY a decimal number between 0.0 and 1.0.""",
            }
        ]

        try:
            response = await self.chat(
                messages,
                system_prompt="You rate memory importance. Respond only with a decimal number.",
                max_tokens=10,
            )
            return float(response.strip())
        except (ValueError, TypeError):
            # Default importance if rating fails
            return 0.5

    async def extract_memories(self, conversation: list[dict]) -> list[str]:
        """
        Extract memorable facts from a conversation.
        
        Args:
            conversation: List of conversation messages
            
        Returns:
            List of extracted memory strings
        """
        # Format conversation
        conv_text = "\n".join(
            f"{msg['role']}: {msg['content']}" for msg in conversation
        )

        messages = [
            {
                "role": "user",
                "content": f"""Extract important facts, preferences, and information from this conversation that should be remembered for future interactions.

Conversation:
{conv_text}

List each memory as a separate line. Include:
- User preferences
- Important facts about the user
- Key decisions or conclusions
- Relevant context for future"""
            }
        ]

        response = await self.chat(
            messages,
            system_prompt="Extract memorable information from conversations. List one memory per line.",
            max_tokens=1000,
        )

        # Parse response into list
        memories = [
            line.strip().lstrip("- ").lstrip("• ")
            for line in response.split("\n")
            if line.strip() and not line.startswith("#")
        ]

        return memories

    def get_model_info(self) -> dict:
        """Get information about the Claude model."""
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "available": self.is_available(),
        }


# Singleton instance
def get_claude_service() -> ClaudeService:
    """Get a Claude service instance."""
    return ClaudeService()
