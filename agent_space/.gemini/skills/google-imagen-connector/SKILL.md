---
name: google-imagen-connector
description: Generates high-fidelity images using Google's Imagen model via the `google-generativeai` Python SDK.
version: 1.0.0
---

# Google Imagen Connector

<skill_definition>
This skill provides the programmatic interface for generating images using Google's generative AI models (Imagen 2/3). It requires a valid `GEMINI_API_KEY` in the environment variables.
</skill_definition>

<usage_instructions>
1.  **Draft Prompt**: Construct a detailed, visually rich prompt describing the scene, lighting, and style.
    *   **CRITICAL**: Append "no text, clear space for overlay" to ensure the image is suitable for post-processing.
2.  **Generate Script**: Create a Python script using the template below.
3.  **Execute**: Run the script to save the image locally.
4.  **Hand-off**: Pass the generated image path to `thumbnail-designer` for text overlay.
</usage_instructions>

<code_template>
```python
import os
import google.generativeai as genai
from PIL import Image

# Configuration
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable not set.")

genai.configure(api_key=API_KEY)

def generate_background(prompt, output_path="background.png"):
    """
    Generates an image using the Imagen model.
    """
    print(f"Generating image for prompt: {prompt}")
    
    # Model configuration (Adjust model name as per availability, e.g., 'imagen-3.0-generate-001')
    model = genai.GenerativeModel('imagen-3.0-generate-001')
    
    try:
        response = model.generate_images(
            prompt=prompt,
            number_of_images=1,
            aspect_ratio="1:1", # or "16:9" based on need
            safety_filter_level="block_only_high"
        )
        
        if response.images:
            image = response.images[0]
            image.save(output_path)
            print(f"Image saved to {output_path}")
            return output_path
        else:
            print("No image generated.")
            return None
            
    except Exception as e:
        print(f"Error generating image: {e}")
        return None

if __name__ == "__main__":
    # EXAMPLE USAGE
    PROMPT = "A futuristic fusion reactor core, glowing blue plasma, metallic surfaces, highly detailed, photorealistic, 8k, cinematic lighting, no text"
    generate_background(PROMPT)
```
</code_template>
