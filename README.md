# kawaii-lambda-serverless
Lambda Serverless for Kawaii Project [Web Scraper, PDF Extractor]

#Lambda Zip Command
```
pip install -t dependencies -r requirements.txt
(cd dependencies; zip ../aws_lambda_artifacts.zip -r .)
zip aws_lambda_arifacts.zip -u main.py (or)
zip aws_lambda_artifacts.zip -u -r . -x ".venv/*" ".git/*" "dependencies/*" "__pycache__"
```