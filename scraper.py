import requests
import re
import boto3
from io import BytesIO
from bs4 import BeautifulSoup
from config import AWS_ACCESS_KEY, AWS_SECRET_KEY, S3_BUCKET_NAME, S3_FOLDER

# Initialize S3 client
s3 = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY
)

LEVELS = {
    "N1": [
        {"id": "language_knowledge", "title": "Letters and Vocabulary (文字語彙), Grammar (文法)", "type": "Language Knowledge", "minutes": 55},
        {"id": "reading", "title": "Reading Comprehension （読解）", "type": "Reading", "minutes": 55},
        {"id": "listening", "title": "Listening (聴解)", "type": "Listening", "minutes": 55},
    ],
    "N2": [
        {"id": "language_knowledge", "title": "Letters and Vocabulary (文字語彙), Grammar (文法)", "type": "Language Knowledge", "minutes": 50},
        {"id": "reading", "title": "Reading Comprehension （読解）", "type": "Reading", "minutes": 55},
        {"id": "listening", "title": "Listening (聴解)", "type": "Listening", "minutes": 50},
    ],
    "N3": [
        {"id": "vocabulary", "title": "Letters and Vocabulary (文字語彙)", "type": "Language Knowledge(Vocabulary)", "minutes": 30},
        {"id": "grammar_reading", "title": "Grammar (文法), Reading Comprehension （読解）", "type": "Language Knowledge(Grammar)+Reading", "minutes": 70},
        {"id": "listening", "title": "Listening (聴解)", "type": "Listening", "minutes": 40},
    ],
    "N4": [
        {"id": "vocabulary", "title": "Letters and Vocabulary (文字語彙)", "type": "Language Knowledge(Vocabulary)", "minutes": 25},
        {"id": "grammar_reading", "title": "Grammar (文法), Reading Comprehension （読解）", "type": "Language Knowledge(Grammar)+Reading", "minutes": 55},
        {"id": "listening", "title": "Listening (聴解)", "type": "Listening", "minutes": 35},
    ],
    "N5": [
        {"id": "vocabulary", "title": "Letters and Vocabulary (文字語彙)", "type": "Language Knowledge(Vocabulary)", "minutes": 20},
        {"id": "grammar_reading", "title": "Grammar (文法), Reading Comprehension （読解）", "type": "Language Knowledge(Grammar)+Reading", "minutes": 40},
        {"id": "listening", "title": "Listening (聴解)", "type": "Listening", "minutes": 30},
    ]
}

def scrape(level, path):
    prefix = "https://dethitiengnhat.com/en"

    data = LEVELS.get(level)
    if not data:
        return {"msg": "Invalid level", "status": 400}

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    errCount = 0
    for index, part in enumerate([1,3,4]):
        url = f"{prefix}/{path}/{part}"
        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "lxml")
            questions = soup.find_all("div", class_="question_list")

            if len(questions) == 0:
                print("No questions found in part: ", part)
                errCount += 1
                if errCount > 2:
                    return {'msg': f"Invalid Path. URL: {url}", 'status': 400}
                continue

            problems = []

            # First loop: Store questions
            for i, q in enumerate(questions):
                scrape_and_upload_image(q)
                question = q.decode_contents().strip()
                qNo = i+1
                options = []
                # add choice options
                for no in range(1, 5):
                    answer = soup.find(id=f"QS{qNo}{no}")
                    if answer:
                        scrape_and_upload_image(answer)
                        ans_element = soup.find(id=f"AS{qNo}")
                        option = {
                            "no": no,
                            "body": answer.decode_contents().strip(),
                            "is_correct": int(ans_element.text.strip() if ans_element and ans_element.text.strip().isdigit() else 0) == no
                        }
                        options.append(option)
                
                questionInfo = {
                    "no": extract_number(question),
                    "question": question,
                    "options": options
                }

                checkPreviousBigItem(q, questionInfo, problems)

            data[index]["problems"] = problems
            print(f"{data[index]['id']} done")
        else:
            if index == 0:
                return {'msg': 'Invalid Path. URL: {url}', 'status': 400}
            print("Something Went Wrong in Part: ", part)

    # # Define the file name
    # file_name = "data.json"

    # # Write to a JSON file in the same directory
    # with open(file_name, "w", encoding="utf-8") as f:
    #     json.dump(data, f, indent=2, ensure_ascii=False)
    
    # print(f"Data saved to {file_name}")

    return {"body": data}

def checkPreviousBigItem(q :BeautifulSoup, questionInfo :dict, problems :list):
    prev = q.find_previous_sibling()

    if prev.get('class') is None:
        problems[len(problems)-1]["questions"].append(questionInfo)
    else:
        if prev.get('class')[0] == "big_item":
            # create problem
            problem = {
                "set": len(problems)+1,
                "problem": prev.text.strip(),
                "questions": [],
            }

            if q.find_next_sibling().text == "0":
                questionInfo["no"] = 0
                problem["example"] = questionInfo
            else:
                problem["questions"] = [questionInfo]

            problems.append(problem)
        elif prev.get('class')[0] == "question_content":
            questionInfo["question"] = prev.decode_contents().strip() + "<br><br><br>" + questionInfo["question"]
            
            checkPreviousBigItem(prev, questionInfo, problems)
    
    return

def extract_number(string):
    match = re.search(r'\d+', string)  # Finds the first sequence of digits
    return int(match.group()) if match else 0  # Convert to integer if found

# Function to upload image directly to S3
def upload_image_to_s3(image_url):
    try:
        response = requests.get(image_url, stream=True)
        response.raise_for_status()  # Raise an error for bad responses (4xx, 5xx)

        img_name = "JLPT"+image_url.split("/")[-1]
        s3_key = f"{S3_FOLDER}{img_name}"

        # Upload to S3 directly from memory
        s3.upload_fileobj(BytesIO(response.content), S3_BUCKET_NAME, s3_key, ExtraArgs={"ACL": "public-read"})

        # Get the S3 URL
        s3_url = f"https://{S3_BUCKET_NAME}.s3.amazonaws.com/{s3_key}"
        print(f"Uploaded to S3: {s3_url}")

        return s3_url
    except requests.exceptions.RequestException as e:
        print(f"Error downloading image: {e}")
        return None

# Function to find images on a webpage and upload them
def scrape_and_upload_image(q :BeautifulSoup):
    img = q.find("img")
    if not img:
        return  # Skip if no image found
    img_url = img.get("src")
    if not img_url:
        return  # Skip if src is missing

    # Convert relative URLs to absolute
    img_url = "https://dethitiengnhat.com/" + img_url.lstrip("/")

    print(f"Processing: {img_url}")
    s3_url = upload_image_to_s3(img_url)
    if s3_url:
        # Replace the image URL with the S3 URL
        img["src"] = s3_url

    print("\nImage Uploaded Successfully!")
    return


if __name__ == "__main__":
    scrape("N5", "de_thi_thu/N5/2")