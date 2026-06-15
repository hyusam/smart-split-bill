import base64
import json
import re
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def encode_image(image_bytes):
    return base64.b64encode(image_bytes).decode("utf-8")

def extract_receipt(image_bytes):
    base64_image = encode_image(image_bytes)
    
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    },
                    {
                        "type": "text",
                        "text": """Extract all data from this receipt image and return as JSON with this exact structure:
{
  "items": [
    {"name": "item name", "qty": 1, "unit_price": 0, "total_price": 0}
  ],
  "subtotal": 0,
  "additional_charges": [
    {"name": "charge name", "amount": 0}
  ],
  "total": 0
}
Return only the JSON, no explanation, no markdown."""
                    }
                ]
            }
        ],
        temperature=0,
    )
    
    raw = response.choices[0].message.content.strip()
    raw = re.sub(r"```json|```", "", raw).strip()
    return json.loads(raw)