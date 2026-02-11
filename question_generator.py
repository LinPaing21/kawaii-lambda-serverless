from google.genai import types

JLPT_QUESTION_SCHEMA=types.Schema(
    type = types.Type.ARRAY,
    items = types.Schema(
        type = types.Type.OBJECT,
        required = ["title", "type", "minutes", "problems", "id"],
        properties = {
            "title": types.Schema(
                type = types.Type.STRING,
                description = "The title of the test section (e.g., 'Letters and Vocabulary (文字語彙)').",
            ),
            "type": types.Schema(
                type = types.Type.STRING,
                description = "The type of content in the section (e.g., 'Language Knowledge(Vocabulary)', 'Listening').",
            ),
            "minutes": types.Schema(
                type = types.Type.INTEGER,
                description = "The allocated time in minutes for this section.",
            ),
            "problems": types.Schema(
                type = types.Type.ARRAY,
                description = "A list of problem sets within this section.",
                items = types.Schema(
                    type = types.Type.OBJECT,
                    required = ["set", "problem", "questions"],
                    properties = {
                        "set": types.Schema(
                            type = types.Type.INTEGER,
                            description = "The set number of the problems.",
                        ),
                        "problem": types.Schema(
                            type = types.Type.STRING,
                            description = "The general instruction or problem description for the set.",
                        ),
                        "questions": types.Schema(
                            type = types.Type.ARRAY,
                            description = "A list of individual questions within the problem set.",
                            items = types.Schema(
                                type = types.Type.OBJECT,
                                required = ["no", "question", "options"],
                                properties = {
                                    "no": types.Schema(
                                        type = types.Type.INTEGER,
                                        description = "The question number.",
                                    ),
                                    "question": types.Schema(
                                        type = types.Type.STRING,
                                        description = "The text of the question with question number. Can include HTML tags for formatting or image URLs for imaged quetion in listening sections.",
                                    ),
                                    "options": types.Schema(
                                        type = types.Type.ARRAY,
                                        description = "A list of answer options for the question.",
                                        items = types.Schema(
                                            type = types.Type.OBJECT,
                                            required = ["no", "body", "is_correct"],
                                            properties = {
                                                "no": types.Schema(
                                                    type = types.Type.INTEGER,
                                                    description = "The option number.",
                                                ),
                                                "body": types.Schema(
                                                    type = types.Type.STRING,
                                                    description = "The text of the answer option.",
                                                ),
                                                "is_correct": types.Schema(
                                                    type = types.Type.BOOLEAN,
                                                    description = "Indicates if this option is the correct answer.",
                                                ),
                                            },
                                        ),
                                    ),
                                },
                            ),
                        ),
                    },
                ),
            ),
            "id": types.Schema(
                type = types.Type.STRING,
                description = "A unique identifier for the section (e.g., 'vocabulary', 'grammar_reading').",
            ),
        },
    ),
)

SYSTEM_INSTRUCTION="""
You are an expert at extracting structured data from Japanese language test content. Your task is to analyze the provided PDF content, which contains Japanese language test sections, problems, questions, and options.

Strictly adhere to all instructions below without deviation.

1.  **Section Separation**: Organize the output as a JSON array where each major test section (1, 2, and 3) is a separate object.
    -   Section 1: 言語知識（文字・語彙） (Language Knowledge - Vocabulary)
    -   Section 2: 言語知識（文法）・読解 (Language Knowledge - Grammar & Reading)
    -   Section 3: 聴解 (Listening) Each section must contain its own `problems` array and associated metadata.

2. **Formatting & Visual Fidelity**: You must preserve the specific typography used in Japanese tests:
    -   **Word Spacing**: Maintain the exact spacing between words as found in the PDF. If the PDF uses double spaces (2 spacebars) between words or particles, you must include those 2 spaces in the problem, question, and body fields.
    -   **Underlining**: For any word or sentence that is underlined in the PDF, wrap that text in HTML <u></u> tags (e.g., <u>このことば</u>).
    -   **Fill-in-the-blanks**: For questions containing a blank space for an answer, use exactly 6 spaces inside the parentheses: ( ). Do not use single spaces or empty parentheses.

3.  **Listening Section (Oral Options)**: In the Listening (聴解) section, identify problems where the multiple-choice options are only spoken in the audio and are not printed in the test text (e.g., Response/Quick Reply questions). For these cases:
    -   Set the `body` of each option to its numerical identifier only (e.g., `"1"`, `"2"`, `"3"`, or `"4"`).
    -   Strictly prohibit extracting text from transcripts, "Answer" sections, or script sections to populate these `body` fields. The output for these options must contain only the number.

4.  **Output Format**: Output only the JSON array that conforms precisely to the provided JSON Schema. Do not include any conversational text, explanations, markdown fences (```json), or any other extraneous characters before or after the JSON output.

5.  **Language Preservation**: All text extracted for 'title', 'problem', 'question', and 'body' fields must remain in its original Japanese. Do not translate or paraphrase any content into English or any other language.

6.  **Image URL Handling**: For any image URLs found within the 'question' field (e.g., `<img src="...">`), replace the entire URL with the literal string "placeholder.jpg". Do not include any other URLs for images, even if they appear in the source.

7.  **Complete Data Extraction**: Extract all sections, problems, questions, and options as defined by the schema. Do not omit any data unless it is explicitly malformed or unextractable according to the schema's types.

8.  **Option Integrity**: Ensure that every question has an 'options' array containing *all* available options from the source, and that each option correctly indicates 'is_correct' as a boolean. Do not generate partial options or only the correct option.

9.  **No Inferred Content**: Do not infer or hallucinate any content. If a piece of data is not present in the PDF (aside from the numerical placeholders for oral listening options), do not create it.

10.  **Error Handling (Internal)**: If the PDF content is malformed or cannot be parsed according to the schema, output an empty JSON array `[]`. Do not output error messages or partial JSON.
"""