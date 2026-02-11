# Google Form to WhatsApp Webhook

A lightweight webhook service that triggers your existing WhatsApp API when Google Forms are submitted. Built with FastAPI and secured with HMAC-SHA256 signature verification.

## 🏗️ Architecture

```
Google Form Submission
         ↓
Google Apps Script (onFormSubmit trigger)
         ↓
[Webhook POST with HMAC signature]
         ↓
FastAPI Webhook Endpoint
         ↓
[Extract & Format Data]
         ↓
Your WhatsApp API Service
         ↓
WhatsApp Message Sent
```

## ✨ Features

- 🔒 **Secure**: HMAC-SHA256 signature verification
- ⚡ **Fast**: Async HTTP requests with FastAPI
- 🔄 **Reliable**: Automatic retry logic with exponential backoff
- 📝 **Validated**: Pydantic models for request/response validation
- 🐳 **Containerized**: Docker support for easy deployment
- 📊 **Observable**: Structured logging with request IDs
- 🏥 **Production-ready**: Health checks and error handling

## 📋 Prerequisites

- Python 3.11+
- Existing WhatsApp API service (running and accessible)
- Google Form
- Cloud server (AWS/GCP/Azure) or local environment with ngrok for testing

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Navigate to project directory
cd /Volumes/Office/wrepos/demo

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your values
nano .env
```

**Required Configuration:**
```env
WEBHOOK_SECRET=your-secure-random-secret-here
WHATSAPP_API_URL=https://your-whatsapp-api.com/send
WHATSAPP_API_KEY=your-api-key-if-needed
DEFAULT_RECIPIENT=+1234567890
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### 3. Run Locally

```bash
# Start the application
uvicorn app.main:app --reload --port 8000

# Test health endpoint
curl http://localhost:8000/health
```

### 4. Test with ngrok (for Google Form integration)

```bash
# Terminal 1: Run the application
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start ngrok
ngrok http 8000

# Copy the HTTPS URL (e.g., https://abc123.ngrok.io)
```

### 5. Configure Google Apps Script

1. Open your Google Form
2. Click **Extensions → Apps Script**
3. Delete existing code and paste content from `google-apps-script/form-webhook-trigger.gs`
4. Save the project (name it "Form Webhook")

**Configure Script Properties:**
1. Click **Project Settings** (gear icon)
2. Scroll to **Script Properties**
3. Add properties:
   - `WEBHOOK_URL` = `https://your-ngrok-url.ngrok.io/webhook/form-submission`
   - `WEBHOOK_SECRET` = Same value as in your `.env` file

**Set up Trigger:**
1. Click **Triggers** (clock icon) in left sidebar
2. Click **Add Trigger**
3. Configure:
   - Function: `onFormSubmit`
   - Event source: `From form`
   - Event type: `On form submit`
4. Click **Save** and authorize the script

**Test the Script:**
1. In Apps Script editor, select `testWebhook` function
2. Click **Run**
3. Check **Execution log** for results

### 6. Test End-to-End

1. Submit a test response to your Google Form
2. Check webhook logs for incoming request
3. Verify WhatsApp message was sent

## 🐳 Docker Deployment

### Local Development with Docker

```bash
# Build and run with docker-compose
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Production Docker Build

```bash
# Build image
docker build -t form-webhook:latest .

# Run container
docker run -d \
  --name form-webhook \
  -p 8000:8000 \
  --env-file .env \
  form-webhook:latest

# Check logs
docker logs -f form-webhook

# Stop container
docker stop form-webhook
```

## ☁️ Cloud Deployment

### Option 1: Google Cloud Run

```bash
# Authenticate
gcloud auth login

# Set project
gcloud config set project YOUR_PROJECT_ID

# Deploy
gcloud run deploy form-webhook \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars WEBHOOK_SECRET=xxx,WHATSAPP_API_URL=xxx,WHATSAPP_API_KEY=xxx,DEFAULT_RECIPIENT=xxx

# Get the deployed URL and update Google Apps Script WEBHOOK_URL
```

### Option 2: AWS (ECS Fargate)

```bash
# Build and push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ECR_URL
docker build -t form-webhook .
docker tag form-webhook:latest YOUR_ECR_URL/form-webhook:latest
docker push YOUR_ECR_URL/form-webhook:latest

# Deploy to ECS (use AWS Console or CLI)
# Set environment variables in task definition
```

### Option 3: Azure Container Instances

```bash
# Login
az login

# Create resource group
az group create --name form-webhook-rg --location eastus

# Create container instance
az container create \
  --resource-group form-webhook-rg \
  --name form-webhook \
  --image YOUR_ACR_URL/form-webhook:latest \
  --dns-name-label form-webhook-unique \
  --ports 8000 \
  --environment-variables \
    WEBHOOK_SECRET=xxx \
    WHATSAPP_API_URL=xxx \
    WHATSAPP_API_KEY=xxx \
    DEFAULT_RECIPIENT=xxx \
    ENVIRONMENT=production
```

## 🧪 Testing

### Run Unit Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Manual Testing

**Test webhook endpoint with valid signature:**

```python
import hmac
import hashlib
import json
import requests

# Configuration
webhook_url = "http://localhost:8000/webhook/form-submission"
webhook_secret = "your-secret-here"

# Test payload
payload = {
    "form_id": "test_form_123",
    "response_id": "test_response_456",
    "timestamp": "2024-01-15T10:30:00.000Z",
    "responses": {
        "Name": "Test User",
        "Email": "test@example.com",
        "Message": "This is a test submission"
    }
}

# Compute signature
json_payload = json.dumps(payload)
signature = hmac.new(
    webhook_secret.encode(),
    json_payload.encode(),
    hashlib.sha256
).hexdigest()

# Send request
response = requests.post(
    webhook_url,
    json=payload,
    headers={"X-Webhook-Signature": signature}
)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

## 📊 API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Endpoints

#### `GET /`
Root endpoint with API information

#### `GET /health`
Health check endpoint for load balancers
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### `POST /webhook/form-submission`
Main webhook endpoint for form submissions

**Headers:**
- `Content-Type: application/json`
- `X-Webhook-Signature: <hmac-sha256-hex>`

**Request Body:**
```json
{
  "form_id": "1FAIpQLSe...",
  "response_id": "2_ABaOnue...",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "responses": {
    "Name": "John Doe",
    "Email": "john@example.com",
    "Message": "Hello!"
  }
}
```

**Response:**
```json
{
  "success": true,
  "message": "Form submission processed and WhatsApp notification sent",
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

## 📝 Message Format

WhatsApp messages are formatted as:

```
🔔 New Form Submission

Submitted: 2024-01-15 10:30:00 UTC

📋 Responses:
• Name: John Doe
• Email: john@example.com
• Message: Hello, this is a test!

---
Response ID: 2_ABaOnue...
```

You can customize the message format in `app/services/whatsapp_client.py` (`format_message` method).

## 🔒 Security

### HMAC Signature Verification

All webhook requests must include a valid HMAC-SHA256 signature in the `X-Webhook-Signature` header.

**Signature Computation:**
1. Convert payload to JSON string
2. Compute HMAC-SHA256 using shared secret
3. Convert to hex string
4. Send in request header

**Security Features:**
- Constant-time signature comparison (prevents timing attacks)
- Signature verification on every request
- Failed attempts are logged
- HTTPS required in production
- Environment-based secrets

### Best Practices

- ✅ Use strong, random webhook secret (32+ characters)
- ✅ Store secrets in environment variables
- ✅ Use HTTPS in production
- ✅ Rotate secrets periodically
- ✅ Monitor failed authentication attempts
- ✅ Keep dependencies updated

## 🔧 Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `WEBHOOK_SECRET` | Yes | - | Shared secret for HMAC verification |
| `WHATSAPP_API_URL` | Yes | - | Your WhatsApp API endpoint |
| `WHATSAPP_API_KEY` | No | - | API key for WhatsApp service |
| `DEFAULT_RECIPIENT` | Yes | - | Default phone number (E.164 format) |
| `ENVIRONMENT` | No | `development` | Environment (development/production) |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `HOST` | No | `0.0.0.0` | Server host |
| `PORT` | No | `8000` | Server port |

### Google Apps Script Properties

Set these in Google Apps Script **Project Settings → Script Properties**:

| Property | Description |
|----------|-------------|
| `WEBHOOK_URL` | Full webhook endpoint URL |
| `WEBHOOK_SECRET` | Same as your `.env` WEBHOOK_SECRET |

## 📈 Monitoring

### Logging

All requests include structured logs with:
- Request ID (UUID)
- Form ID and Response ID
- Remote IP address
- Processing status
- WhatsApp API results

**Log Levels:**
- `DEBUG`: Detailed debugging information
- `INFO`: General informational messages
- `WARNING`: Warning messages (e.g., retry attempts)
- `ERROR`: Error messages with stack traces

### Health Checks

The `/health` endpoint returns service status for load balancer health checks.

### Metrics to Monitor

- Request success rate
- Average response time
- WhatsApp API call success rate
- Signature verification failure rate

## 🐛 Troubleshooting

### Webhook not receiving requests

1. Check Google Apps Script execution logs
2. Verify `WEBHOOK_URL` in Script Properties
3. Ensure webhook is accessible (use ngrok for local testing)
4. Check signature verification isn't failing

### Signature verification fails

1. Ensure `WEBHOOK_SECRET` matches in both `.env` and Google Apps Script
2. Check that secret doesn't have extra whitespace
3. Verify JSON payload format is correct

### WhatsApp messages not sent

1. Check webhook logs for WhatsApp API errors
2. Verify `WHATSAPP_API_URL` is correct and accessible
3. Check API key/authentication
4. Verify recipient phone number format (E.164)
5. Test WhatsApp API independently

### Application won't start

1. Check all required environment variables are set
2. Verify Python version (3.11+)
3. Check port 8000 isn't already in use
4. Review application logs for errors

## 📚 Project Structure

```
demo/
├── app/
│   ├── __init__.py              # App version and metadata
│   ├── main.py                  # FastAPI application
│   ├── config.py                # Configuration management
│   ├── models.py                # Pydantic models
│   ├── security.py              # HMAC verification
│   ├── routes/
│   │   ├── __init__.py
│   │   └── webhook.py           # Webhook endpoints
│   └── services/
│       ├── __init__.py
│       └── whatsapp_client.py   # WhatsApp API client
├── google-apps-script/
│   └── form-webhook-trigger.gs  # Google Apps Script
├── tests/
│   ├── __init__.py
│   ├── test_webhook.py
│   ├── test_security.py
│   └── fixtures/
│       └── sample_payload.json
├── .env.example                 # Environment template
├── .gitignore
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Container definition
├── docker-compose.yml           # Local development
└── README.md                    # This file
```

## 🤝 Contributing

1. Make changes in a feature branch
2. Run tests: `pytest tests/ -v`
3. Ensure code follows PEP 8
4. Update documentation as needed

## 📄 License

This project is provided as-is for integration with your existing systems.

## 🆘 Support

For issues or questions:
1. Check troubleshooting section above
2. Review application logs
3. Test individual components (signature, WhatsApp API)
4. Check Google Apps Script execution logs

## 🔄 Version History

### v1.0.0 (2024-01-15)
- Initial release
- FastAPI webhook endpoint
- HMAC signature verification
- WhatsApp API integration
- Google Apps Script trigger
- Docker support
- Comprehensive documentation
