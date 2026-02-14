import logging
import asyncio
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from main import run_pipeline
from analysis.ocr_upload_router import router as ocr_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("xenia-api")

app = FastAPI(title="Xenia Persona Intelligence API")
app.include_router(ocr_router)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PipelineRequest(BaseModel):
    linkedin_url: Optional[str] = ""
    twitter_handle: Optional[str] = ""
    github_username: Optional[str] = ""
    company_name: Optional[str] = ""
    linkedin_text: Optional[str] = ""
    ocr_screenshots: Optional[list] = []
    generate_outreach: Optional[bool] = True
    user_name: Optional[str] = ""
    user_company: Optional[str] = ""
    pitch: Optional[str] = ""
    language: Optional[str] = "EN"
    tone_override: Optional[str] = "AUTO"
    recipient_post: Optional[str] = ""

@app.get("/")
async def root():
    return {"status": "online", "message": "Xenia OSINT API is running"}

@app.post("/generate")
async def generate_persona(request: PipelineRequest):
    logger.info(f"Received generation request for: {request.linkedin_url or request.twitter_handle or request.github_username}")
    
    try:
        # Run the existing pipeline logic
        result = await run_pipeline(
            linkedin_url=request.linkedin_url,
            twitter_handle=request.twitter_handle,
            github_username=request.github_username,
            company_name=request.company_name,
            linkedin_text=request.linkedin_text,
            ocr_screenshots=request.ocr_screenshots,
            generate_outreach=request.generate_outreach,
            user_name=request.user_name,
            user_company=request.user_company,
            pitch=request.pitch,
            language=request.language,
            tone_override=request.tone_override,
            recipient_post=request.recipient_post
        )
        
        if not result:
            raise HTTPException(status_code=500, detail="Pipeline produced no results")
            
        return result
    except Exception as e:
        logger.error(f"Pipeline error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
