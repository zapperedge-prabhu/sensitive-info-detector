# 🔒 ZapperSensitiveInfoDetector

A production-ready FastAPI microservice that detects and anonymizes sensitive information (credentials, PII, financial data) from multiple file formats using Microsoft Presidio and custom pattern recognizers.

[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-green)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-teal)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 🚀 Features

### 🔑 Security & Credentials
- **Cloud Provider Keys**: AWS Access/Secret Keys, Azure AD Secrets, Google API Keys
- **API Tokens**: Stripe, GitHub PAT, GitLab, Slack, Discord, SendGrid, Mailchimp
- **Database Credentials**: MongoDB, PostgreSQL, MySQL connection strings
- **Private Keys**: RSA, SSH, X.509 certificates

### 👤 Personal Identifiable Information (PII)
- **Financial**: Credit cards, IBAN, SWIFT codes, Routing numbers
- **Government IDs**: SSN, Driver's License, Passport, PAN numbers
- **Contact**: Email addresses, phone numbers

### 📁 File Format Support
- **Documents**: PDF, DOCX, TXT
- **Spreadsheets**: CSV, XLSX
- **Images**: JPG, PNG (with Tesseract OCR)

### 🛡️ Additional Features
- ✅ Production-ready Docker container
- ✅ Bearer token authentication per endpoint
- ✅ Comprehensive logging for debugging
- ✅ Health check endpoints for monitoring
- ✅ Azure App Service compatible
- ✅ Customizable detection patterns

## 📦 Quick Start

### Prerequisites
- Docker installed on your machine
- Basic understanding of REST APIs

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/ZapperSensitiveInfoDetector.git
cd ZapperSensitiveInfoDetector
```

### 2. Configure Environment Variables
```bash
# Copy the example environment file
cp .env.example .env

# Generate secure API keys (recommended)
openssl rand -base64 32  # Use this for each API key

# Edit .env and add your API keys
nano .env
```

**Required environment variables:**
```env
API_KEY_CSV=your-secure-random-key-here
API_KEY_XLSX=your-secure-random-key-here
API_KEY_PDF=your-secure-random-key-here
API_KEY_DOC=your-secure-random-key-here
API_KEY_IMAGE=your-secure-random-key-here
API_KEY_TXT=your-secure-random-key-here
```

### 3. Build Docker Image
```bash
docker build -t zapper-sid:latest .
```

### 4. Run the Container
```bash
# Production mode (port 8000)
docker run -d \
  --name zapper-sid \
  --env-file .env \
  -p 8000:8000 \
  zapper-sid:latest

# View logs
docker logs -f zapper-sid

# Stop container
docker stop zapper-sid

# Remove container
docker rm zapper-sid
```

### 5. Test the Service
```bash
# Health check
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","service":"ZapperSensitiveInfoDetector"}
```

## 📖 API Documentation

### Health Check Endpoints
**No authentication required**

```http
GET /health
GET /
```

**Response:**
```json
{
  "status": "healthy",
  "service": "ZapperSensitiveInfoDetector"
}
```

---

### Detection Endpoints
All detection endpoints require Bearer token authentication.

#### 1. CSV File Analysis
```http
POST /sensitiveinfodetectoroncsv
Authorization: Bearer {API_KEY_CSV}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/data.csv"
}
```

**Example with cURL:**
```bash
curl -X POST http://localhost:8000/sensitiveinfodetectoroncsv \
  -H "Authorization: Bearer YOUR_CSV_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"source_file_url": "https://example.com/data.csv"}'
```

---

#### 2. Excel (XLSX) File Analysis
```http
POST /sensitiveinfodetectoronxlsx
Authorization: Bearer {API_KEY_XLSX}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/spreadsheet.xlsx"
}
```

---

#### 3. PDF File Analysis
```http
POST /sensitiveinfodetectoronpdf
Authorization: Bearer {API_KEY_PDF}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/document.pdf"
}
```

---

#### 4. DOCX File Analysis
```http
POST /sensitiveinfodetectorondoc
Authorization: Bearer {API_KEY_DOC}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/report.docx"
}
```

---

#### 5. Image Analysis (OCR)
```http
POST /sensitiveinfodetectoronimage
Authorization: Bearer {API_KEY_IMAGE}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/screenshot.png"
}
```

**Supported image formats:** JPG, PNG, BMP, GIF, TIFF

---

#### 6. Text File Analysis
```http
POST /sensitiveinfodetectorontxt
Authorization: Bearer {API_KEY_TXT}
Content-Type: application/json
```

**Request Body:**
```json
{
  "source_file_url": "https://example.com/config.txt"
}
```

---

### Response Format

**Success Response (200 OK):**
```json
{
  "entities": [
    {
      "entity_type": "CREDIT_CARD",
      "start": 25,
      "end": 41,
      "score": 0.85,
      "text": "4111-1111-1111-1111"
    },
    {
      "entity_type": "AWS_ACCESS_KEY_ID",
      "start": 60,
      "end": 80,
      "score": 0.95,
      "text": "AKIAIOSFODNN7EXAMPLE"
    }
  ],
  "anonymized_text": "My credit card is <CREDIT_CARD> and AWS key is <AWS_ACCESS_KEY_ID>"
}
```

**Error Responses:**

| Status Code | Description |
|------------|-------------|
| `401 Unauthorized` | Missing or invalid Authorization header |
| `403 Forbidden` | Invalid API key |
| `400 Bad Request` | Failed to download file or invalid file format |
| `500 Internal Server Error` | Server configuration error |

**Example Error:**
```json
{
  "detail": "Invalid API key"
}
```

---

## 🎯 Detected Entity Types

### Cloud Provider Credentials
| Entity Type | Description | Example Pattern |
|------------|-------------|-----------------|
| `AWS_ACCESS_KEY_ID` | AWS Access Key | `AKIAIOSFODNN7EXAMPLE` |
| `AWS_SECRET_ACCESS_KEY` | AWS Secret Key | 40-character alphanumeric |
| `AZURE_AD_CLIENT_SECRET` | Azure AD Secret | GUID format |
| `AZURE_STORAGE_KEY` | Azure Storage Key | Base64 encoded |
| `GOOGLE_API_KEY` | Google API Key | `AIza...` format |

### API Keys & Tokens
| Entity Type | Description | Example Pattern |
|------------|-------------|-----------------|
| `STRIPE_API_KEY` | Stripe API Key | `sk_live_...` or `pk_live_...` |
| `GITHUB_PAT` | GitHub Personal Access Token | `ghp_...` |
| `GITLAB_ACCESS_TOKEN` | GitLab Access Token | `glpat-...` |
| `SLACK_API_TOKEN` | Slack API Token | `xoxb-...` |
| `DISCORD_BOT_TOKEN` | Discord Bot Token | Long alphanumeric |
| `SENDGRID_API_KEY` | SendGrid API Key | `SG....` |
| `MAILCHIMP_API_KEY` | Mailchimp API Key | 32-character hex |

### Database Credentials
| Entity Type | Description |
|------------|-------------|
| `DB_CREDENTIAL_URL` | Database connection strings (MongoDB, PostgreSQL, MySQL, etc.) |

### Private Keys & Certificates
| Entity Type | Description |
|------------|-------------|
| `PRIVATE_KEY` | RSA/SSH Private Keys |
| `X509_CERT_PRIVATE_KEY` | X.509 Certificate Private Keys |

### Financial Information
| Entity Type | Description |
|------------|-------------|
| `CREDIT_CARD` | Credit card numbers (Visa, Mastercard, Amex, etc.) |
| `IBAN_CODE` | International Bank Account Number |
| `SWIFT_CODE` | SWIFT/BIC codes |
| `US_BANK_NUMBER` | US Bank routing numbers |

### Personal Identifiable Information
| Entity Type | Description |
|------------|-------------|
| `US_SSN` | US Social Security Number |
| `US_DRIVER_LICENSE` | US Driver's License |
| `US_PASSPORT` | US Passport Number |
| `PAN_NUMBER` | Indian PAN Card Number |
| `EMAIL_ADDRESS` | Email addresses |
| `PHONE_NUMBER` | Phone numbers |

### Communication Services
| Entity Type | Description |
|------------|-------------|
| `TWILIO_ACCOUNT_SID` | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token |

---

## ⚙️ Customization

### Custom Pattern Recognizers

You can add custom detection patterns by editing `credentials_recognizers.json`:

```json
[
  {
    "name": "MY_CUSTOM_TOKEN",
    "supported_language": "en",
    "patterns": [
      {
        "name": "my_token_pattern",
        "regex": "mytoken_[A-Za-z0-9]{32}",
        "score": 0.85
      }
    ],
    "context": ["token", "api", "key"]
  }
]
```

To use a custom config file, set the environment variable:
```env
CREDENTIALS_CONFIG=/path/to/your/custom_config.json
```

---

## 💻 Local Development (Without Docker)

### Prerequisites
- **Python 3.11+**
- **Tesseract OCR** (for image processing)
- **Poppler Utils** (for PDF processing)

### System Dependencies Installation

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr poppler-utils
```

**macOS:**
```bash
brew install tesseract poppler
```

**Windows:**
- Download Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
- Download Poppler: https://blog.alivate.com.au/poppler-windows/

### Python Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/ZapperSensitiveInfoDetector.git
cd ZapperSensitiveInfoDetector

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Download spaCy language model
python -m spacy download en_core_web_sm

# Copy environment file
cp .env.example .env
# Edit .env with your API keys

# Run the development server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Development Server
The server will start at `http://localhost:8000`
- API documentation (Swagger): http://localhost:8000/docs
- Alternative docs (ReDoc): http://localhost:8000/redoc

---

## 📊 Logging & Monitoring

The application provides comprehensive logging for debugging and monitoring:

### Log Levels
- **INFO**: Request/response details, successful operations
- **WARNING**: API validation failures, missing configurations
- **ERROR**: File download failures, processing errors

### What's Logged
✅ Every incoming request (method, URL, client IP, headers)  
✅ API key validation attempts and results  
✅ File download status and file sizes  
✅ Processing progress (rows, pages, entities found)  
✅ Each detected entity with type and confidence score  
✅ Response status codes and processing time  
✅ Error stack traces for debugging  

### View Logs

**Docker:**
```bash
# Follow logs in real-time
docker logs -f zapper-sid

# View last 100 lines
docker logs --tail 100 zapper-sid

# Save logs to file
docker logs zapper-sid > app.log
```

**Local Development:**
Logs are printed to stdout when running with `uvicorn`

---


## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Microsoft Presidio** - Core NLP engine for PII detection
- **spaCy** - Natural language processing
- **FastAPI** - Modern web framework
- **Tesseract** - OCR engine

---

## 📧 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Contact: [conatctus@zapperedge.com]

---

**Made with ❤️ for data privacy and security**
