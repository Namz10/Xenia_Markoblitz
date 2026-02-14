# System Architecture: Input Handling & Persona Building

## 1. Input Gateway (`app.py`)
The process usually starts when the Frontend (`TargetAcquisition.tsx`) sends a request to `POST /generate`. The **Input Handling** layer accepts:
*   **URLs**: LinkedIn, Twitter, GitHub profiles.
*   **Raw Text**: Manual copy-paste of bio/tweets.
*   **OCR Screenshots**: A list of uploaded screenshot metadata (processed via `/upload-screenshot`).
*   **User Context**: Your name, company, and pitch for the final outreach generation.

## 2. OCR Pre-Processing
Before the main pipeline runs, screenshots are processed via `analysis/ocr_upload_router.py`:
1.  **Upload**: Screenshots are saved to `uploads/screenshots/`.
2.  **Extraction**: `analysis.linkedin_ocr_adapter` runs Tesseract OCR (with custom PSM config).
3.  **Parsing**:
    *   **Identity**: Extracts Name, Role, Company, Location.
    *   **Experience**: Parses job history for "Seniority" signals.
    *   **Raw Text**: Preserved for general linguistic analysis.
4.  **Routing**: The frontend tags screenshots as "Headline" (Identity) or "Experience" (Resume), guiding how the pipeline merges them.

## 3. Orchestration Layer (`main.py`)
The `run_pipeline` function acts as the central conductor:
1.  **Aggregates Data**: Combines scraper results (Apify) with OCR results and manual text into a single `scrape_results` list.
2.  **Mines Social Proof**: Scans for mutual connections, detailed work history, and "impressive" markers (e.g., "Ex-Google").
3.  **Triggers V2 Pipeline**: calls `pipeline.runner.run_enhanced_pipeline` for the core intelligence work.

## 4. Core Intelligence Pipeline (`pipeline/runner.py`)
The magic happens here, split into 3 distinct stages:

### **Stage 1: Data Cleaning (`DataCleaner`)**
*   **Normalization**: Unifies data formats from Twitter, GitHub, and LinkedIn into a standard `CleanedProfile` object.
*   **Priority Resolution**: Decides which source is "truth" (e.g., OCR Name > Twitter Name > GitHub Name).

### **Stage 2: Linguistic Fingerprinting (`LinguisticEngine`)**
*   **Formality Scoring**: Calculates a 0-100 score based on punctuation, sentence length, and vocabulary.
*   **Tone Analysis**: Classifies the user as `Formal`, `Professional`, `Casual`, or `Mixed`.
*   **Code-Switching**: Detects "Hinglish" or specific developer slang (`lgtm`, `deploy`, `k8s`).

### **Stage 3: Persona Synthesis (`PersonaSynthesizer`)**
*   **Inference**:
    *   `_infer_seniority_enhanced`: Determines if they are Junior, Senior, or Executive based on current *and* past roles.
    *   `_infer_industry_enhanced`: Uses skills + jargon + company description to pinpoint their sector.
*   **Hook Generation**: Creates "Outreach Hooks" — verified conversation starters based on their actual interests.
*   **Tone Mirroring**: Generates a natural-language guide (e.g., *"Write in a casual tone, use emojis, keep it punchy"*) for the LLM.

## 5. Output & Storage
1.  **JSON Export**: The final `PersonaProfile` is saved to `output/persona_[name]_[timestamp].json`.
2.  **LLM Generation**: If enabled, the system uses the **Persona** + **User Pitch** to generate highly personalized emails/DMs.
