import json
from typing import List, Optional
import google.generativeai as genai
from ..config import settings

# Configure Google Gemini
genai.configure(api_key=settings.GOOGLE_API_KEY)


def generate_mcq_questions(
    topic: str,
    course_context: str,
    num_questions: int = 5,
) -> List[dict]:
    """
    Use GPT to auto-generate MCQ questions for an exam.
    Returns list of {question_text, option_a, option_b, option_c, option_d, correct_answer}
    """
    prompt = f"""You are an expert exam creator. Generate {num_questions} multiple choice questions
about the topic: "{topic}"

Use the following course context to make questions relevant:
{course_context[:2000]}

Return ONLY a valid JSON array with this exact structure:
[
  {{
    "question_text": "Question here?",
    "option_a": "Option A",
    "option_b": "Option B",
    "option_c": "Option C",
    "option_d": "Option D",
    "correct_answer": "A",
    "marks": 1
  }}
]

Rules:
- correct_answer must be exactly one of: A, B, C, D
- Make questions clear and unambiguous
- Vary difficulty levels"""

    model = genai.GenerativeModel(settings.GOOGLE_MODEL)
    response = model.generate_content(
        f"You are an expert educator and exam creator. Always respond with valid JSON.\n\n{prompt}",
        generation_config=genai.types.GenerationConfig(
            temperature=0.7,
        ),
    )

    content = response.text
    # Remove markdown code blocks if present
    if content.startswith("```json"):
        content = content.replace("```json", "").replace("```", "").strip()
    elif content.startswith("```"):
        content = content.replace("```", "").strip()
    
    data = json.loads(content)

    # Handle both {"questions": [...]} and [...] formats
    if isinstance(data, dict):
        questions = data.get("questions", [])
    else:
        questions = data

    return questions[:num_questions]


def analyze_previous_year_questions(questions_text: str) -> dict:
    """Analyze a set of questions to identify key topics and patterns."""
    prompt = f"""Analyze these exam questions and provide insights:

{questions_text[:3000]}

Return a JSON object with:
{{
  "key_topics": ["topic1", "topic2", ...],
  "difficulty_distribution": {{"easy": 30, "medium": 50, "hard": 20}},
  "question_types": {{"conceptual": 40, "application": 35, "analysis": 25}},
  "study_recommendations": ["recommendation1", "recommendation2", ...],
  "important_concepts": ["concept1", "concept2", ...]
}}"""

    model = genai.GenerativeModel(settings.GOOGLE_MODEL)
    response = model.generate_content(
        f"You are an educational analyst. Respond with valid JSON.\n\n{prompt}",
        generation_config=genai.types.GenerationConfig(temperature=0.3),
    )

    content = response.text
    if content.startswith("```json"):
        content = content.replace("```json", "").replace("```", "").strip()
    elif content.startswith("```"):
        content = content.replace("```", "").strip()

    return json.loads(content)


def generate_study_plan(topics: List[str], days: int = 7) -> dict:
    """Generate a personalized study plan."""
    topics_str = "\n".join(f"- {t}" for t in topics)
    prompt = f"""Create a {days}-day study plan for these topics:
{topics_str}

Return JSON:
{{
  "plan": [
    {{
      "day": 1,
      "topics": ["topic"],
      "activities": ["activity"],
      "estimated_hours": 2
    }}
  ],
  "total_hours": 14,
  "tips": ["tip1", "tip2"]
}}"""

    model = genai.GenerativeModel(settings.GOOGLE_MODEL)
    response = model.generate_content(
        f"You are a study coach. Respond with valid JSON.\n\n{prompt}",
        generation_config=genai.types.GenerationConfig(temperature=0.5),
    )

    content = response.text
    if content.startswith("```json"):
        content = content.replace("```json", "").replace("```", "").strip()
    elif content.startswith("```"):
        content = content.replace("```", "").strip()

    return json.loads(content)
