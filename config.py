import os
import boto3
from dotenv import load_dotenv

load_dotenv()
# AWS S3 Configuration
AWS_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY")
AWS_SECRET_KEY = os.environ.get("S3_SECRET_KEY")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")
S3_FOLDER = os.environ.get("S3_FOLDER")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY_1")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL")

s3_client = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)