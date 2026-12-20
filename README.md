# 🔍 PixelForensics

### AI-Powered Digital Image Forensics & Manipulation Analysis

PixelForensics is an AI-assisted digital image forensics platform
designed to analyze images for potential manipulation and
inconsistencies. It combines traditional computer vision techniques with
an AI investigation agent to generate structured forensic reports.

The platform analyzes images using Error Level Analysis (ELA), Copy-Move
Detection, and Noise Residual Analysis, then presents the findings
through an interactive dashboard.

## ✨ Features

### 1. Image Analysis

-   Upload images in JPEG, PNG, and WebP formats.
-   Extract image dimensions and relevant image information.
-   Perform multiple forensic analyses on uploaded images.
-   Visualize results through an interactive dashboard.

### 2. Error Level Analysis (ELA)

-   Re-encodes images and calculates differences between the original
    and recompressed versions.
-   Highlights regions with varying compression error levels.
-   Generates an ELA visualization to help identify suspicious
    inconsistencies.

### 3. Copy-Move Detection

-   Uses ORB (Oriented FAST and Rotated BRIEF) feature detection.
-   Identifies potential matching regions within an image.
-   Helps investigate possible duplicated or copied image regions.

### 4. Noise Residual Analysis

-   Analyzes image noise patterns.
-   Calculates mean noise residual, 95th percentile residual, and
    percentage of pixels exceeding a residual threshold.
-   Helps identify inconsistencies in image noise distribution.

### 5. Evidence Region Analysis

-   Identifies candidate regions based on forensic measurements.
-   Generates an evidence overlay for visual inspection.
-   Provides region-level information for further investigation.

### 6. AI Investigation Agent

-   Integrates Strands Agents with Llama 3.2 1B through Ollama.
-   Receives actual forensic analysis results from the backend.
-   Generates a structured investigation report.
-   Explains findings, potential inconsistencies, limitations, and
    recommendations.
-   Separates measured results from AI-generated interpretations.

### 7. PDF Report Generation

-   Generates downloadable forensic investigation reports.
-   Includes analysis results and relevant forensic visualizations.
-   Supports report storage through Amazon S3.

### 8. Cloud Infrastructure

-   Frontend deployed using Vercel.
-   Backend deployed using Amazon ECS.
-   Amazon S3 used for image and report storage.
-   Amazon ECR used for Docker image management.

## 🏗️ Architecture

``` text
                 User
                  |
                  v
          Next.js Frontend
                  |
                  v
          FastAPI Backend
                  |
          +-------+--------+
          |       |        |
          v       v        v
         ELA   Copy-Move  Noise
          |       |        |
          +-------+--------+
                  |
                  v
          Evidence Analysis
                  |
                  v
          Analysis Results
                  |
          +-------+--------+
          |                |
          v                v
      PDF Report      AI Investigation
          |                |
          v                v
      Amazon S3      Strands Agent
                           |
                           v
                       Ollama
                           |
                           v
                      Llama 3.2
                           |
                           v
                    AI Forensic Report
```

## 🛠️ Tech Stack

  Component             Technologies
  --------------------- ------------------------------------------
  Frontend              Next.js, React, TypeScript, Tailwind CSS
  Backend               Python, FastAPI
  Image Processing      OpenCV, Pillow, NumPy
  Feature Detection     ORB
  AI Agent              Strands Agents
  LLM                   Llama 3.2 1B
  Local Model Runtime   Ollama
  PDF Generation        ReportLab
  Cloud Storage         Amazon S3
  Containerization      Docker
  Cloud Deployment      Amazon ECS, Amazon ECR
  Frontend Hosting      Vercel

## 📁 Project Structure

``` text
PixelForensics/
├── frontend/
│   ├── src/
│   │   └── app/
│   │       └── page.tsx
│   ├── public/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── forensic/
│   │   │   ├── ela.py
│   │   │   ├── noise.py
│   │   │   ├── copy_move.py
│   │   │   ├── evidence.py
│   │   │   ├── report.py
│   │   │   └── s3_storage.py
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── agent/
│   └── agent.py
└── README.md
```

## 🚀 Getting Started

### Prerequisites

-   Python 3.11+
-   Node.js and npm
-   Ollama (for the local AI investigation agent)
-   Git
-   AWS account (for cloud storage and deployment)

### 1. Clone the repository

``` bash
git clone https://github.com/LoPA607/PixelForensics.git
cd PixelForensics
```

### 2. Set up the backend

``` bash
cd backend

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file inside the backend directory:

``` env
AWS_REGION=ap-south-1
S3_BUCKET_NAME=your-s3-bucket-name

AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
```

Use appropriate AWS IAM permissions. Never commit credentials to GitHub.
In deployed environments, prefer IAM roles over long-lived access keys.

Start the backend:

``` bash
uvicorn app.main:app --reload --port 8000
```

Backend API documentation:

`http://localhost:8000/docs`

### 3. Set up the frontend

Open another terminal:

``` bash
cd frontend
npm install
```

Create `.env.local`:

``` env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_AGENT_URL=http://localhost:8001
```

Start the frontend:

``` bash
npm run dev
```

Open `http://localhost:3000`.

### 4. Set up the AI Investigation Agent

Install Ollama and download the lightweight Llama model:

``` bash
ollama pull llama3.2:1b
```

Set up the agent environment:

``` bash
cd agent

uv venv --python 3.11
source .venv/bin/activate

uv pip install 'strands-agents[ollama]' fastapi uvicorn
```

Start the AI investigation API:

``` bash
python agent.py
```

The agent API runs at `http://localhost:8001`.

Health check: `http://localhost:8001/`

The AI Investigation feature requires Ollama and the agent API to be
running. If Ollama is not already running as a service, start it
separately with `ollama serve`.

## 🔌 API Endpoints

### Main backend

  Method   Endpoint     Description
  -------- ------------ -------------------------------------
  GET      `/`          Backend health check
  POST     `/analyze`   Performs forensic image analysis
  POST     `/report`    Generates a downloadable PDF report
  GET      `/docs`      Interactive API documentation

### AI agent

  -----------------------------------------------------------------------
  Method                  Endpoint                Description
  ----------------------- ----------------------- -----------------------
  GET                     `/`                     AI agent health check

  POST                    `/investigate`          Generates an
                                                  AI-assisted forensic
                                                  investigation
  -----------------------------------------------------------------------

## ☁️ Deployment

The project uses AWS and Vercel for cloud deployment:

-   **Frontend:** Vercel
-   **Backend:** Amazon ECS
-   **Container Registry:** Amazon ECR
-   **Image and Report Storage:** Amazon S3
-   **AWS Region:** Asia Pacific (Mumbai), `ap-south-1`

Live frontend: https://pixelforensics.vercel.app/

The AI agent currently uses a local Ollama instance. For the deployed
Vercel frontend to use AI Investigation, the agent must be deployed as a
separately accessible, securely configured service and
`NEXT_PUBLIC_AGENT_URL` must point to that service. A local `localhost`
URL will only work when the frontend is being tested on the same
machine.

## ⚠️ Forensic Considerations

PixelForensics is an investigative assistance tool, not an automatic
authenticity-verification system.

-   High ELA differences do not directly indicate a manipulated image.
-   ORB feature matches are candidate matches, not conclusive proof of
    copy-move manipulation.
-   Noise inconsistencies can arise from legitimate image processing,
    compression, or camera characteristics.
-   Evidence regions require manual inspection and contextual
    validation.
-   AI-generated reports interpret supplied measurements; they are not
    independent proof.

Results should be treated as indicators that support further forensic
investigation rather than definitive conclusions.

## 🔮 Future Improvements

-   Advanced image metadata and EXIF analysis.
-   JPEG quantization table analysis.
-   AI-based image manipulation classification.
-   Deepfake and synthetic image detection.
-   More robust copy-move detection using geometric verification.
-   Region-level forensic confidence estimation.
-   Integration with additional vision-language models.
-   Cloud deployment of the AI investigation agent.
-   Enhanced evidence visualization and downloadable reports.

## 👩‍💻 Author

**Lopamudra Biswal**

GitHub: [@LoPA607](https://github.com/LoPA607)

------------------------------------------------------------------------

*PixelForensics --- Making digital image investigation more accessible
through computer vision and AI.*
