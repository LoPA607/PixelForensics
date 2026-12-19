
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from strands import Agent
from strands.models.ollama import OllamaModel


app = FastAPI(title="PixelForensics AI Investigation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://pixelforensics.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class InvestigationRequest(BaseModel):
    analysis: dict


model = OllamaModel(
    host="http://localhost:11434",
    model_id="llama3.2:1b",
    temperature=0.2,
    keep_alive="5m"
)

agent = Agent(
    model=model,
    system_prompt="""
    You are PixelForensics, a digital image forensic investigation assistant.

    Analyze the supplied forensic measurements and produce a professional,
    structured investigation report.

    Include these sections:

    1. Image overview
    2. Error Level Analysis (ELA)
    3. Copy-Move Detection
    4. Noise Residual Analysis
    5. Evidence Region Analysis
    6. Overall Assessment
    7. Limitations and Possible False Positives
    8. Recommendations

    Important rules:
    - Use only the supplied measurements.
    - Never invent values or observations.
    - ELA maximum difference is not a manipulation percentage.
    - ORB feature matches are candidate matches, not proof of copying.
    - Noise statistics are indicators, not proof of manipulation.
    - Evidence regions are candidates for closer inspection.
    - Never declare an image fake or authentic based only on these metrics.
    - Clearly distinguish measured results from interpretation.
    - Use clear, professional language.
    """
)


@app.get("/")
def health():
    return {"status": "running", "service": "PixelForensics AI Agent"}


@app.post("/investigate")
def investigate(request: InvestigationRequest):

    if not request.analysis:
        raise HTTPException(
            status_code=400,
            detail="Forensic analysis data is missing."
        )

    try:
        prompt = (
            "Generate a detailed forensic investigation report "
            "using the following actual analysis results.\n\n"
            + str(request.analysis)
        )

        response = agent(prompt)

        return {
            "status": "success",
            "report": str(response)
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"AI investigation failed: {str(exc)}"
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "agent:app",
        host="0.0.0.0",
        port=8001,
        reload=False
    )
