
import os
import json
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
        prompt = f"""
        You are investigating an image using actual digital forensic results.

        Your task is to INTERPRET the supplied measurements.

        DO NOT explain the JSON structure.
        DO NOT describe what individual field names mean.
        DO NOT repeat the input as a tutorial.

        ACTUAL FORENSIC RESULTS:

        {json.dumps(request.analysis, indent=2)}

        Write a professional investigation report with these sections:

        1. Image Overview
        - Filename and dimensions, if available.

        2. Error Level Analysis
        - Interpret the actual ELA measurement.
        - Explain what it may indicate.
        - Do not treat it as a manipulation percentage.

        3. Copy-Move Detection
        - Interpret the actual number of feature matches.
        - Explain whether the result warrants further investigation.
        - Do not claim copying without sufficient evidence.

        4. Noise Residual Analysis
        - Interpret the actual noise measurements.
        - Identify unusual values if supported by the data.

        5. Evidence Region Analysis
        - State the actual number of candidate regions.
        - Discuss coordinates and sizes when available.

        6. Overall Assessment
        - Summarize the actual findings.

        7. Limitations
        - Explain possible false positives and uncertainty.

        8. Recommendations
        - Suggest appropriate further investigation.

        IMPORTANT:
        - Use actual numerical values from the input.
        - Never invent missing measurements.
        - If a measurement is zero, report zero.
        - If data is missing, say it is unavailable.
        - Distinguish observations from interpretations.
        - Never declare an image authentic or manipulated solely from these measurements.
        - Do not explain JSON fields or data structures.
        - Start directly with the report title.
        """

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
