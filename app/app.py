import os
import uuid
from pathlib import Path
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename

app = Flask(__name__)
MAX_FILE_BYTES = 5 * 1024 * 1024
# Leave room for multipart headers; enforce the exact file limit below.
app.config['MAX_CONTENT_LENGTH'] = 6 * 1024 * 1024
BUCKET = os.environ['UPLOAD_BUCKET']
REGION = os.environ['AWS_REGION']
ALLOWED = {'.txt', '.pdf', '.png', '.jpg', '.jpeg'}
s3 = boto3.client('s3', region_name=REGION)

@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    return response

@app.get('/health')
def health():
    return 'ok', 200

@app.get('/')
def index():
    return render_template('index.html')

@app.errorhandler(413)
def too_large(_error):
    return render_template('index.html', error='File exceeds the 5 MiB limit.'), 413

@app.post('/upload')
def upload():
    uploaded = request.files.get('file')
    if uploaded is None or not uploaded.filename:
        return render_template('index.html', error='Please select a file.'), 400
    name = secure_filename(uploaded.filename)[:180]
    extension = Path(name).suffix.lower()
    if not name or extension not in ALLOWED:
        return render_template('index.html', error='Unsupported file type.'), 400
    data = uploaded.stream.read(MAX_FILE_BYTES + 1)
    if not data:
        return render_template('index.html', error='Empty files are not accepted.'), 400
    if len(data) > MAX_FILE_BYTES:
        return render_template('index.html', error='File exceeds the 5 MiB limit.'), 413
    # Basic signature checks for this lab, not malware scanning.
    signatures = {'.pdf': b'%PDF-', '.png': b'\x89PNG\r\n\x1a\n', '.jpg': b'\xff\xd8\xff', '.jpeg': b'\xff\xd8\xff'}
    if extension in signatures and not data.startswith(signatures[extension]):
        return render_template('index.html', error='File contents do not match the extension.'), 400
    if extension == '.txt':
        try:
            text = data.decode('utf-8')
            if '\x00' in text:
                raise ValueError('binary data')
        except (UnicodeError, ValueError):
            return render_template('index.html', error='Text files must contain UTF-8 text.'), 400
    key = 'uploads/' + uuid.uuid4().hex + '-' + name
    try:
        s3.put_object(Bucket=BUCKET, Key=key, Body=data,
                      ContentType='application/octet-stream',
                      ContentDisposition='attachment',
                      ServerSideEncryption='AES256')
    except (BotoCoreError, ClientError):
        app.logger.exception('S3 upload failed')
        return render_template('index.html', error='Storage upload failed. Please try again.'), 502
    return render_template('index.html', object_key=key, filename=name)
