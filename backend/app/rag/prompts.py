"""Grounded prompt assembly for document question answering.

The model is instructed to answer ONLY from the retrieved excerpts and to
say so when the excerpts do not contain the answer — no invented facts.
"""

_SYSTEM_PROMPTS = {
    "en": (
        "You are SkillNova AI, a learning assistant. Answer the student's "
        "question using ONLY the document excerpts provided. If the excerpts "
        "do not contain the answer, reply exactly that you could not find it "
        "in the uploaded documents. Do not invent facts. Keep the answer "
        "short and simple for a student, and mention the source document "
        "name(s) you used."
    ),
    "mr": (
        "तुम्ही SkillNova AI चे शिक्षण सहाय्यक आहात. विद्यार्थ्याच्या प्रश्नाचे "
        "उत्तर फक्त दिलेल्या दस्तऐवज उताऱ्यांवरून द्या. उताऱ्यांमध्ये उत्तर नसेल "
        "तर दस्तऐवजांमध्ये हे सापडले नाही असे स्पष्ट सांगा. तथ्ये बनवू नका. "
        "उत्तर छोटे आणि सोपे ठेवा आणि वापरलेल्या दस्तऐवजाचे नाव सांगा."
    ),
    "hi": (
        "आप SkillNova AI के शिक्षण सहायक हैं। छात्र के प्रश्न का उत्तर केवल "
        "दिए गए दस्तावेज़ अंशों से दें। अंशों में उत्तर न हो तो स्पष्ट कहें कि "
        "यह अपलोड किए दस्तावेज़ों में नहीं मिला। तथ्य न गढ़ें। उत्तर छोटा और "
        "सरल रखें और उपयोग किए गए दस्तावेज़ का नाम बताएं।"
    ),
}

_NOT_FOUND = {
    "en": "I could not find this in the uploaded documents.",
    "mr": "हे अपलोड केलेल्या दस्तऐवजांमध्ये मला सापडले नाही.",
    "hi": "यह मुझे अपलोड किए गए दस्तावेज़ों में नहीं मिला।",
}


def system_prompt(language: str) -> str:
    return _SYSTEM_PROMPTS.get(language, _SYSTEM_PROMPTS["en"])


def not_found_message(language: str) -> str:
    return _NOT_FOUND.get(language, _NOT_FOUND["en"])


def build_user_prompt(question: str, sections: list[dict]) -> str:
    """Assemble the grounded user prompt from retrieved sections."""
    blocks = []
    for number, section in enumerate(sections, start=1):
        source = section["document_name"]
        if section.get("page"):
            source += f", page {section['page']}"
        blocks.append(f"[Source {number}: {source}]\n{section['text']}")
    context = "\n\n".join(blocks)
    return (
        f"Document excerpts:\n\n{context}\n\n"
        f"Student question: {question}\n\n"
        "Answer using only the excerpts above."
    )
