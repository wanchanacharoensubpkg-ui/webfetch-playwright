# Web Content Fetcher API

A FastAPI web service that uses Selenium to fetch complete HTML content from any URL. This service handles dynamic content loading and returns the full HTML source of the requested webpage.

## Features

- Fetch complete HTML content including dynamically loaded content
- Support for both GET and POST requests
- Configurable wait time for page loading (1-30 seconds)
- Return response in plain text or JSON format
- Comprehensive error handling and validation
- Docker support for easy deployment

## Requirements

- Python 3.7+
- Chrome/Chromium browser
- ChromeDriver (automatically handled in Docker)

## Installation

### Option 1: Local Installation

1. Clone or download this repository
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

3. Install Chrome and ChromeDriver on your system:
   - **macOS**: `brew install --cask google-chrome chromedriver`
   - **Ubuntu/Debian**: Follow the instructions in the Dockerfile or install manually
   - **Windows**: Download from official sources

4. Run the application:

```bash
python main.py
```

### Option 2: Docker (Recommended)

Build and run the Docker container:

```bash
# Build the image
docker build -t web-content-fetcher .

# Run the container
docker run -p 8000:8000 web-content-fetcher
```

## API Endpoints

### GET /fetch

Fetch HTML content from a URL using query parameters.

**Parameters:**
- `url` (required): The URL to fetch HTML content from
- `wait_time` (optional): Maximum wait time in seconds for page to load (1-30, default: 10)
- `return_format` (optional): Response format - "text" or "json" (default: "text")

**Example Requests:**

```bash
# Get HTML as plain text
curl "http://localhost:8000/fetch?url=https://example.com"

# Get HTML as JSON with custom wait time
curl "http://localhost:8000/fetch?url=https://example.com&wait_time=15&return_format=json"
```

### POST /fetch

Fetch HTML content using JSON payload.

**Request Body:**
```json
{
  "url": "https://example.com",
  "wait_time": 10,
  "return_format": "text"
}
```

**Example Request:**
```bash
curl -X POST "http://localhost:8000/fetch" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com", "wait_time": 15, "return_format": "json"}'
```

### GET /

Root endpoint with basic information.

## Error Handling

The API returns appropriate HTTP status codes:

- `400`: Invalid URL format
- `408`: Timeout while loading the webpage
- `500`: WebDriver or server errors

## Example Usage

### Python Client Example

```python
import requests

# GET request
response = requests.get("http://localhost:8000/fetch", params={
    "url": "https://example.com",
    "wait_time": 10,
    "return_format": "text"
})
html_content = response.text

# POST request
response = requests.post("http://localhost:8000/fetch", json={
    "url": "https://example.com",
    "wait_time": 15,
    "return_format": "json"
})
result = response.json()
html_content = result["html_content"]
```

### JavaScript Client Example

```javascript
// GET request
fetch('http://localhost:8000/fetch?url=https://example.com')
  .then(response => response.text())
  .then(html => console.log(html));

// POST request
fetch('http://localhost:8000/fetch', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    url: 'https://example.com',
    wait_time: 15,
    return_format: 'json'
  })
})
.then(response => response.json())
.then(data => console.log(data.html_content));
```

## Security Considerations

- The service can access any URL, so consider implementing URL whitelisting in production
- Rate limiting should be added for production use
- Run in a secure environment with proper network isolation

## Development

To run in development mode with auto-reload:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Testing

Test the service with a simple request:

```bash
curl "http://localhost:8000/fetch?url=https://httpbin.org/html"
```

## License

This project is open source and available under the MIT License.