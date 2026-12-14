"""AI project-specification generation (structured, validated output).

The configured local provider (Ollama by default) is asked for JSON only;
the result is validated against ``ProjectSpec`` and retried once with a
correction note. Unavailable/invalid AI output surfaces as an honest
error — no specification is invented by the server as a fallback.
"""

import json

from pydantic import ValidationError

from app.ai.base import AiProviderUnavailableError, BaseAiProvider
from app.schemas.studio import ProjectSpec
from app.studio.exceptions import SpecGenerationError

_SYSTEM_PROMPTS = {
    "en": (
        "You are a project planning assistant for students. Reply with ONE "
        "JSON object only, no markdown, no extra text. Keys: title, summary, "
        "category, difficulty, technologies (array of strings), modules "
        "(array of {name, description}), entities (array of strings), "
        "endpoints (array of {method, path, description}), folder_structure "
        "(array of path strings), dependencies (array of strings), "
        "prerequisites (array of strings), setup_steps, run_steps, "
        "test_steps, assumptions (arrays of strings). Keep it practical for "
        "a student project; simple, runnable designs over fancy ones."
    ),
    "mr": (
        "तुम्ही विद्यार्थ्यांसाठी प्रकल्प नियोजन सहाय्यक आहात. फक्त एक JSON "
        "ऑब्जेक्ट द्या, markdown नाही. कीज: title, summary, category, difficulty, "
        "technologies, modules ({name, description}), entities, endpoints "
        "({method, path, description}), folder_structure, dependencies, "
        "prerequisites, setup_steps, run_steps, test_steps, assumptions. "
        "विद्यार्थी प्रकल्पासाठी सोपी, चालू शकेल अशी रचना द्या."
    ),
    "hi": (
        "आप छात्रों के लिए परियोजना योजना सहायक हैं। केवल एक JSON ऑब्जेक्ट "
        "दें, कोई markdown नहीं। कुंजियाँ: title, summary, category, difficulty, "
        "technologies, modules ({name, description}), entities, endpoints "
        "({method, path, description}), folder_structure, dependencies, "
        "prerequisites, setup_steps, run_steps, test_steps, assumptions। "
        "छात्र परियोजना के लिए सरल, चलने योग्य डिज़ाइन दें।"
    ),
}


def _user_prompt(project: dict, language: str, correction: str | None) -> str:
    base = (
        "Create a complete project specification for this student project:\n"
        f"{json.dumps({k: project.get(k) for k in ('title', 'category', 'difficulty', 'required_skills', 'technologies', 'description')}, ensure_ascii=False)}\n"
        f"Write the specification content in language code: {language}."
    )
    if correction:
        base += (
            "\nYour previous reply failed validation "
            f"({correction}). Reply again with ONE valid JSON object only, "
            "matching every key and type exactly."
        )
    return base


def generate_specification(
    project: dict,
    *,
    language: str,
    provider: BaseAiProvider,
    model: str | None = None,
) -> ProjectSpec:
    """Generate + validate a ProjectSpec; one correction retry allowed."""
    system = _SYSTEM_PROMPTS.get(language, _SYSTEM_PROMPTS["en"])
    correction: str | None = None
    last_error: Exception | None = None
    for _attempt in range(2):
        try:
            parsed = provider.generate_json(
                system_prompt=system,
                user_prompt=_user_prompt(project, language, correction),
                model=model,
            )
            return ProjectSpec.model_validate(parsed)
        except ValidationError as exc:
            last_error = exc
            correction = exc.errors()[0].get("msg", "invalid structure") if exc.errors() else "invalid structure"
            continue
        except AiProviderUnavailableError:
            raise
    raise SpecGenerationError(
        "The AI model returned an invalid project specification twice. "
        "Please try generating again."
    ) from last_error
