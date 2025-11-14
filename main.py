from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry, Pattern, PatternRecognizer, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
import os, requests, csv, json
from io import StringIO, BytesIO
import openpyxl
import fitz  # PyMuPDF
import docx
from PIL import Image
import pytesseract
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI()

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    logger.info(f"=== Incoming Request ===")
    logger.info(f"Method: {request.method}")
    logger.info(f"URL: {request.url}")
    logger.info(f"Client: {request.client.host if request.client else 'Unknown'}")
    logger.info(f"Headers: {dict(request.headers)}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(f"=== Response ===")
    logger.info(f"Status: {response.status_code}")
    logger.info(f"Process Time: {process_time:.3f}s")
    logger.info(f"=====================")
    
    return response

# Health check endpoint for Azure App Service
@app.get("/")
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ZapperSensitiveInfoDetector"}

# -------------------------------------------------------------------------------
# Custom recognizer setup
#
# Load a JSON configuration file defining custom credential recognizers.  Each
# entry in the configuration must have a unique "name", a "supported_entity" and
# a list of regex patterns.  An optional "detect" flag controls whether the
# recognizer should be enabled.  Only recognizers with detect=true (or
# missing) are added to the registry.  This allows you to experiment with
# different patterns without deleting them from the configuration.

# Determine which config file to load.  Fall back to
# "credentials_recognizers.json" in the working directory.
config_path = os.getenv("CREDENTIALS_CONFIG", "credentials_recognizers.json")
try:
    with open(config_path, "r") as f:
        recognizer_cfg = json.load(f)
except Exception as exc:
    raise RuntimeError(f"Failed to load recognizer config from {config_path}: {exc}")

# Build an empty registry and populate it with recognizers that are enabled.
registry = RecognizerRegistry()
for rec_conf in recognizer_cfg.get("recognizers", []):
    # Skip recognizers where detect flag is explicitly set to false.
    if not rec_conf.get("detect", True):
        continue
    patterns = []
    for pat in rec_conf.get("patterns", []):
        try:
            pattern = Pattern(
                name=pat["name"],
                regex=pat["regex"],
                score=pat.get("score", 0.5)
            )
            patterns.append(pattern)
        except Exception as exc:
            # If a pattern is invalid, surface a clear error message during start up
            raise RuntimeError(f"Invalid pattern in recognizer '{rec_conf.get('name')}' config: {exc}")
    # Create and register the recognizer
    try:
        recognizer = PatternRecognizer(
            supported_entity=rec_conf["supported_entity"],
            patterns=patterns,
            supported_language=rec_conf.get("supported_language", "en")
        )
        registry.add_recognizer(recognizer)
    except Exception as exc:
        raise RuntimeError(f"Failed to register recognizer '{rec_conf.get('name')}': {exc}")

# Configure NLP engine to use the smaller spaCy model
nlp_configuration = {
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]
}
nlp_engine_provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
nlp_engine = nlp_engine_provider.create_engine()

# Instantiate analyzer and anonymizer with custom registry and NLP engine
analyzer = AnalyzerEngine(nlp_engine=nlp_engine, registry=registry, supported_languages=["en"])
anonymizer = AnonymizerEngine()

def validate_key(request: Request, key_env: str):
    """Validate the Bearer token against given env var name."""
    logger.info(f"Validating API key for environment variable: {key_env}")
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        logger.warning(f"Missing or invalid Authorization header format")
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    token = auth.split(" ", 1)[1]
    expected = os.getenv(key_env)
    if not expected:
        logger.error(f"Environment variable {key_env} is not set!")
        raise HTTPException(status_code=500, detail=f"Server configuration error: {key_env} not configured")
    if token != expected:
        logger.warning(f"Invalid API key provided for {key_env}")
        raise HTTPException(status_code=403, detail="Invalid API key")
    logger.info(f"API key validated successfully for {key_env}")

def analyze_text(text):
    """Run Presidio on text and return entities and anonymized text."""
    logger.info(f"Analyzing text of length: {len(text)} characters")
    results = analyzer.analyze(text=text, language='en')
    logger.info(f"Found {len(results)} sensitive entities")
    
    anonymized_result = anonymizer.anonymize(text=text, analyzer_results=results)
    entities = []
    for res in results:
        entities.append({
            "entity_type": res.entity_type,
            "start": res.start,
            "end": res.end,
            "score": res.score,
            "text": text[res.start:res.end]
        })
        logger.info(f"Detected: {res.entity_type} (score: {res.score:.2f})")
    
    return {"entities": entities, "anonymized_text": anonymized_result.text}

@app.post("/sensitiveinfodetectoroncsv")
async def sensitive_detector_on_csv(req: Request):
    logger.info("=== CSV Detection Endpoint Called ===")
    validate_key(req, "API_KEY_CSV")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading CSV from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download CSV file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    logger.info(f"CSV file downloaded successfully. Size: {len(resp.text)} bytes")
    text = resp.text
    reader = csv.reader(StringIO(text))
    all_entities = []
    row_count = 0
    for i, row in enumerate(reader, start=1):
        row_count = i
        row_text = ", ".join(row)
        res = analyzer.analyze(text=row_text, language='en')
        for r in res:
            all_entities.append({
                "row": i,
                "entity_type": r.entity_type,
                "start": r.start,
                "end": r.end,
                "score": r.score,
                "text": row_text[r.start:r.end]
            })
    logger.info(f"Processed {row_count} rows, found {len(all_entities)} entities")
    anonymized_csv = anonymizer.anonymize(text=text, analyzer_results=[RecognizerResult(**e) for e in []]).text
    logger.info(f"CSV processing complete. Returning response.")
    return JSONResponse({"entities": all_entities, "anonymized_text": anonymized_csv})

@app.post("/sensitiveinfodetectoronxlsx")
async def sensitive_detector_on_xlsx(req: Request):
    logger.info("=== XLSX Detection Endpoint Called ===")
    validate_key(req, "API_KEY_XLSX")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading XLSX from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download XLSX file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    logger.info(f"XLSX file downloaded successfully. Size: {len(resp.content)} bytes")
    wb = openpyxl.load_workbook(BytesIO(resp.content), data_only=True)
    sheet = wb.active
    all_entities = []
    row_count = 0
    for i, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        row_count = i
        row_text = ", ".join([str(cell) for cell in row if cell is not None])
        res = analyzer.analyze(text=row_text, language='en')
        for r in res:
            all_entities.append({
                "row": i,
                "entity_type": r.entity_type,
                "start": r.start,
                "end": r.end,
                "score": r.score,
                "text": row_text[r.start:r.end]
            })
    logger.info(f"Processed {row_count} rows, found {len(all_entities)} entities")
    anonymized_xlsx = anonymizer.anonymize(
        text="\n".join([", ".join([str(cell) for cell in row if cell is not None]) for row in sheet.values]),
        analyzer_results=[]).text
    logger.info(f"XLSX processing complete. Returning response.")
    return JSONResponse({"entities": all_entities, "anonymized_text": anonymized_xlsx})

@app.post("/sensitiveinfodetectoronpdf")
async def sensitive_detector_on_pdf(req: Request):
    logger.info("=== PDF Detection Endpoint Called ===")
    validate_key(req, "API_KEY_PDF")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading PDF from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download PDF file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    logger.info(f"PDF file downloaded successfully. Size: {len(resp.content)} bytes")
    doc = fitz.open(stream=resp.content, filetype="pdf")
    full_text = ""
    for page_num, page in enumerate(doc, start=1):
        full_text += page.get_text()
    logger.info(f"Extracted text from {len(doc)} pages. Total text length: {len(full_text)} characters")
    result = analyze_text(full_text)
    logger.info(f"PDF processing complete. Returning response.")
    return JSONResponse(result)

@app.post("/sensitiveinfodetectorondoc")
async def sensitive_detector_on_doc(req: Request):
    logger.info("=== DOCX Detection Endpoint Called ===")
    validate_key(req, "API_KEY_DOC")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading DOCX from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download DOCX file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    logger.info(f"DOCX file downloaded successfully. Size: {len(resp.content)} bytes")
    try:
        document = docx.Document(BytesIO(resp.content))
    except Exception as e:
        logger.error(f"Invalid DOCX file: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid DOCX file")
    full_text = "\n".join([para.text for para in document.paragraphs])
    logger.info(f"Extracted text from {len(document.paragraphs)} paragraphs. Total text length: {len(full_text)} characters")
    result = analyze_text(full_text)
    logger.info(f"DOCX processing complete. Returning response.")
    return JSONResponse(result)

@app.post("/sensitiveinfodetectoronimage")
async def sensitive_detector_on_image(req: Request):
    logger.info("=== Image Detection Endpoint Called ===")
    validate_key(req, "API_KEY_IMAGE")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading image from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download image file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    logger.info(f"Image file downloaded successfully. Size: {len(resp.content)} bytes")
    try:
        image = Image.open(BytesIO(resp.content))
        logger.info(f"Image opened successfully. Size: {image.size}, Format: {image.format}")
        logger.info(f"Running OCR on image...")
        ocr_text = pytesseract.image_to_string(image)
        logger.info(f"OCR completed. Extracted text length: {len(ocr_text)} characters")
    except Exception as e:
        logger.error(f"Image processing or OCR failed: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid image or OCR failed")
    result = analyze_text(ocr_text)
    logger.info(f"Image processing complete. Returning response.")
    return JSONResponse(result)

@app.post("/sensitiveinfodetectorontxt")
async def sensitive_detector_on_txt(req: Request):
    logger.info("=== TXT Detection Endpoint Called ===")
    validate_key(req, "API_KEY_TXT")
    data = await req.json()
    url = data.get("source_file_url")
    logger.info(f"Downloading TXT file from: {url}")
    resp = requests.get(url)
    if resp.status_code != 200:
        logger.error(f"Failed to download TXT file. Status: {resp.status_code}")
        raise HTTPException(status_code=400, detail="Failed to download file")
    text = resp.text
    logger.info(f"TXT file downloaded successfully. Size: {len(text)} bytes")
    result = analyze_text(text)
    logger.info(f"TXT processing complete. Returning response.")
    return JSONResponse(result)
