# 🌾 AgroSense: Comprehensive Project Summary

**AgroSense** is an AI-powered smart farming web platform (MVP v1). It is designed to give farmers clean, accurate, and actionable insights without unnecessary clutter. The platform focuses on four main decisions: what to grow, diagnosing plant health, what fertilizer to apply, and general farming advice. 

Importantly, this is an MVP that explicitly **excludes IoT and sensor integrations** to maintain simplicity and focus purely on AI model inference and advisory.

## 👨‍💻 About the Developer
Developed and maintained by **Sumit Ratna**. You can view the repository and other projects on GitHub: [Sumit-Ratna](https://github.com/Sumit-Ratna).
## 🏗 System Architecture & Tech Stack

The project follows a decoupled client-server architecture:

1. **Frontend (Next.js App Router):** A modern, responsive web application that handles the UI, state, and client-side logic. It communicates with the backend via API proxies (`/api/*` routes) to avoid CORS issues and hide backend URLs.
2. **Backend (Python FastAPI):** A model-serving API that handles machine learning inference, API integrations (Gemini, Open-Meteo, Twilio), and data validation.

### Tech Stack Details:
*   **Frontend:** Next.js 16 (App Router), React 19, TailwindCSS v4, TypeScript, Framer Motion (for animations), Lucide React (for icons).
*   **Backend:** Python 3, FastAPI, Uvicorn (ASGI server).
*   **Machine Learning/AI:** PyTorch, Transformers (Hugging Face), Scikit-Learn, XGBoost, Google GenAI (Gemini 1.5).
*   **External APIs:** Open-Meteo (Free weather data), Twilio (SMS/MMS Webhook), Google Gemini API (LLM Advisory).

---

## 🚀 Core Features & Implementation Details

### 1. Crop Recommendation (`/crop-ai`)
Helps farmers decide what to plant based on environmental conditions. It has two modes:
*   **Soil-Based (Standard):** Takes inputs like Nitrogen (N), Phosphorus (P), Potassium (K), pH, temperature, and rainfall. It runs these features through a pre-trained **Random Forest Classifier** (`backend/crop/model_assets/RandomForest.pkl`) to predict the best crop along with confidence scores.
*   **Weather/Location-Based:** The user inputs a location. The backend geocodes the location and fetches 7-day weather forecasts using the **Open-Meteo API**. This structured weather data is fed into a **Google Gemini** prompt (enforcing strict JSON output) to recommend suitable crops based on real-time climate conditions.

### 2. Disease Detection (`/disease-ai`)
Diagnoses plant diseases from uploaded leaf images and provides treatment advice.
*   **Vision Inference:** The backend uses a highly robust Vision Transformer (ViT) model directly from Hugging Face (`Abhiram4/PlantDiseaseDetectorVit2`) via PyTorch. It returns the top 3 predictions (e.g., *Tomato - Late Blight*). To prevent timeouts, this model is **pre-loaded into memory** when the FastAPI server starts up.
*   **Advisory Fallback:** After the model identifies the disease, the result is sent to **Gemini** to generate specific treatment advice. If the Gemini API key is missing, it falls back to a 503 error, explicitly warning the user instead of hallucinating fake advice.

### 3. Fertilizer Prediction (`/fertilizer-ai`)
Recommends the exact fertilizer mix needed based on soil type, crop type, and current N-P-K values.
*   **Model:** This relies on a pre-trained **XGBoost Classifier** located in `backend/fertilizer/model_assets/`. It takes numerical representations of the soil and crop, combined with current nutrient levels, to output the recommended fertilizer strategy.

### 4. AI Farming Assistant (`/assistant`)
A highly versatile conversational AI powered by Google Gemini.
*   **Text & Image Queries:** Users can upload images and type questions (e.g., "What is eating my crops?").
*   **Voice Integration:** Supports voice queries. The frontend uses the browser's MediaRecorder to send `.webm` audio. The backend uses the `google-genai` client to process the audio bytes directly and returns advice. It also uses `gTTS` (Google Text-to-Speech) to generate audio responses.
*   **Twilio SMS/MMS Webhook:** Located at `POST /advisory/twilio-webhook`. Farmers can text queries or send pictures of their crops via SMS/WhatsApp. The backend processes the media, queries Gemini, and responds with TwiML (Twilio XML).
*   **Inactivity Alerts:** A background feature that checks weather data and warns the farmer if conditions (like extreme heat or heavy rain) require immediate attention after a period of inactivity.

---

## 📁 Project Directory Structure

```text
AgroSense-master/
├── backend/                  # FastAPI Application
│   ├── main.py               # FastAPI entry point, CORS setup, Model Pre-loading
│   ├── requirements.txt      # Python dependencies
│   ├── .env                  # API Keys (GEMINI_API_KEY)
│   ├── crop/                 # Crop recommendation logic & RF model
│   ├── disease/              # PyTorch ViT disease detection logic
│   ├── fertilizer/           # XGBoost fertilizer logic
│   └── advisory/             # Gemini integration, Voice processing, Twilio webhook
├── frontend/                 # Next.js Application
│   ├── src/
│   │   ├── app/              # App Router pages (/, /crop-ai, /disease-ai, etc.)
│   │   ├── components/       # Shared UI components (HeroDashboard, NavBar, etc.)
│   │   └── lib/              # Content strings, Types, and Utilities
│   ├── package.json          # Node dependencies
│   ├── globals.css           # Tailwind configurations and CSS variables
│   └── AGENTS.md             # Guidelines for Next.js agent development
├── docs/                     # Architectural Documentation
│   ├── STITCH_DESIGN.md      # Detailed UI/UX design philosophy
│   └── MODEL_INTEGRATION.md  # API integration notes
└── assets/                   # Visual design references
```

---

## 🎨 Design System: "Stitch"

The UI is built on a custom design philosophy called **"Biophilic-Futurism"** (detailed in `docs/STITCH_DESIGN.md`).
*   **Concept:** Blends the organic beauty of agriculture with the precision of data analytics.
*   **Visual Style:** Heavy use of **Glassmorphism** (`backdrop-blur`). UI cards are semi-transparent, allowing full-bleed, high-quality agricultural background images to peek through. 
*   **Colors:** "Forest Green" (Primary, `#01261f`), "Sunset Gold" (Secondary/Accents, `#ffc95e`), and "Cream/Off-White" (Surfaces).
*   **Typography:** **Newsreader** (a sophisticated serif) for headlines to provide an authoritative, premium feel, paired with **Inter** (sans-serif) for readable, data-heavy body text.
*   **Shapes:** Uses a consistent `16px` (`rounded-lg`) border radius for a soft, approachable, organic feel.

---

## ⚙️ Running the Project Locally

### 1. Backend Setup
The backend requires Python 3 and a Gemini API Key.
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
**Environment Variables (`backend/.env`):**
```env
GEMINI_API_KEY="your_google_gemini_api_key"
ALLOWED_ORIGINS="http://localhost:3000"
```
**Start the API:**
```bash
uvicorn main:app --reload --port 8001
```

### 2. Frontend Setup
The frontend requires Node.js (v20+).
```bash
cd frontend
npm install
```
**Environment Variables (`frontend/.env.local`):**
```env
NEXT_PUBLIC_API_URL="http://127.0.0.1:8001"
```
**Start the Web App:**
```bash
npm run dev
```
Open `http://localhost:3000` in your browser.

---

### Summary for the New Developer
As a new developer on AgroSense, your workflow will generally involve touching the `backend/<feature>/service.py` files to tweak ML/AI logic or prompts, and modifying Next.js Client Components in `frontend/src/components/` to update the UI. The architecture is clean, strictly typed, and avoids deeply nested abstractions, making it very easy to trace a user click on the frontend all the way to the PyTorch/Gemini inference on the backend.
