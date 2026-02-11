import json
from mangum import Mangum
from fastapi import Body, FastAPI, HTTPException
from typing import Annotated
from pydantic import BaseModel, Field
from scraper import scrape
from enum import Enum
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL, S3_BUCKET_NAME, s3_client
from question_generator import JLPT_QUESTION_SCHEMA, SYSTEM_INSTRUCTION

app = FastAPI()

@app.get("/")
def read_root():
    return {"Hello": "World"}

class LevelEnum(str, Enum):
    N1 = "N1"
    N2 = "N2"
    N3 = "N3"
    N4 = "N4"
    N5 = "N5"
class Scraper(BaseModel):
    level: LevelEnum = Field(...)
    path: str = Field(..., max_length=50, min_length=1)

@app.post("/web-scrape")
async def web_scrape(scraper: Scraper) -> list[dict]:
    data = scrape(level=scraper.level, path=scraper.path)

    if data.get('msg'):
        raise HTTPException(
            detail=data,
            status_code=data.get('status', 500)
        )

    return data.get('body')

@app.post("/pdf-extract")
async def pdf_extract(file_key: Annotated[str, Body(embed=True)]):
    try:
        response = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=file_key)
    
        # 2. Read bytes into a buffer (BytesIO)
        # This stays in RAM and does NOT trigger the 6MB payload limit
        pdf_bytes = response['Body'].read()

        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL, # Use a stable version like flash
            contents=[
                types.Part.from_bytes(
                    data=pdf_bytes,
                    mime_type="application/pdf",
                ),
                "Please provide the JSON output based on the instructions and structured output."
            ],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
                top_p=0.4,
                # thinking_config=types.ThinkingConfig(
                #     thinking_budget=-1,
                # ),
                response_mime_type="application/json",
                response_schema=JLPT_QUESTION_SCHEMA
            )
        )

         # 1. Check if response.text is None or empty
        if not response.text:
            # Check why it's empty (e.g., safety filters or error)
            finish_reason = response.candidates[0].finish_reason if response.candidates else "No candidates"
            raise HTTPException(
                status_code=500,
                detail=f"Model returned no text. Finish reason: {finish_reason}"
            )

        # 2. Clean the text of markdown formatting
        clean_json = response.text.strip()
        if clean_json.startswith("```"):
            import re
            clean_json = re.sub(r'^```json\s*|```$', '', clean_json, flags=re.MULTILINE).strip()

        # 3. Safe parsing
        return json.loads(clean_json)
    except AttributeError:
        # This happens if 'response' itself is null or malformed
        raise HTTPException(status_code=500, detail="Gemini API returned an empty response object.")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Failed to parse text as JSON.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/generate-upload-url")
def generate_upload_url(filename: str):
    try:
        # Initialize S3 client
        
        url = s3_client.generate_presigned_url(
            ClientMethod='put_object',
            Params={
                'Bucket': S3_BUCKET_NAME,
                'Key': f"jlpt-pdf/{filename}",
                'ContentType': 'application/pdf'
            },
            ExpiresIn=3600 # 1 hour
        )
        return {"upload_url": url, "file_key": f"jlpt-pdf/{filename}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

handler = Mangum(app, lifespan="off")