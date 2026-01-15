import os
from dotenv import load_dotenv

load_dotenv()
# AWS S3 Configuration
AWS_ACCESS_KEY = os.environ.get("AWS_ACCESS_KEY")
AWS_SECRET_KEY = os.environ.get("AWS_SECRET_KEY")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")
S3_FOLDER = os.environ.get("S3_FOLDER")