# OSINT Persona Intelligence System — Setup Script
# Run this once to install all dependencies

Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "  OSINT Persona Intelligence System — Setup" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# 1. Install Python dependencies
Write-Host "[1/4] Installing Python dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

# 2. Install Playwright + Chromium browser
Write-Host ""
Write-Host "[2/4] Installing Playwright browsers..." -ForegroundColor Yellow
python -m playwright install chromium

# 3. Download spaCy English model
Write-Host ""
Write-Host "[3/4] Downloading spaCy English model..." -ForegroundColor Yellow
python -m spacy download en_core_web_sm

# 4. Download NLTK data
Write-Host ""
Write-Host "[4/4] Downloading NLTK data..." -ForegroundColor Yellow
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('averaged_perceptron_tagger'); nltk.download('stopwords')"

Write-Host ""
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "  Setup complete! Run with:" -ForegroundColor Green
Write-Host "  python main.py --github torvalds --company 'Linux Foundation'" -ForegroundColor White
Write-Host "═══════════════════════════════════════════════════" -ForegroundColor Green
