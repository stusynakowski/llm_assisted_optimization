# ...existing code...
import os
from typing import Optional
import dotenv

dotenv.load_dotenv()

# Robust import with actionable message
try:
    from google import genai
except Exception as e:
    raise ImportError(
        "Cannot import 'genai' from 'google'. Install the Google GenAI Python client:\n\n"
        "    pip install google-genai\n\n"
        f"Original import error: {e}"
    )


class SimpleGenAI:
    """
    Lightweight wrapper around the google.genai client.
    Usage:
        llm = SimpleGenAI(model='gemini-2.5-flash', temperature=0.0)
        text = llm.generate('Write a short poem about trees.')
    """

    def __init__(self, model: str = "gemini-2.5-flash", temperature: float = 0.0):
        self.model = model
        self.temperature = temperature
        # The client will pick up the API key from environment if required by the library.
        # Ensure GEMINI_API_KEY is set in your environment (or export it in your shell).
        self.client = genai.Client()

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate text from the model. Returns the model's text output.

        Note: google-genai client has multiple API shapes across releases.
        This method first tries client.models.generate_content(...). If your
        installed client exposes a different method, adapt the call here.
        """
        model = model or self.model
        temperature = self.temperature if temperature is None else temperature

        try:
            # Preferred call shape used in many examples:
            resp = self.client.models.generate_content(
                model=model,
                contents=prompt
                #temperature=temperature,
            )
            # response object shapes vary; try common attributes
            text = getattr(resp, "text", None) or getattr(resp, "content", None) or str(resp)
            return text
        except Exception as e:
            # Provide an actionable error if client has different API
            raise RuntimeError(
                "LLM call failed. Verify your google-genai client version and adapt "
                "the call in SimpleGenAI.generate(). Original error: " + str(e)
            )


# Simple usage example (no network call at import — only when run directly)
if __name__ == "__main__":
    # Make sure you have exported your API key on macOS / Linux:
    #   export GEMINI_API_KEY='your_key_here'
    # Or set it in a .env file used by dotenv.
    llm = SimpleGenAI(model="gemini-2.5-flash")
    out = llm.generate("Write a two-sentence summary of the value of unit tests.")
    print("LLM output:\n", out)
# ...existing code...

