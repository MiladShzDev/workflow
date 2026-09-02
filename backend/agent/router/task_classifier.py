from enum import Enum


class TaskType(str, Enum):

    CODING = "coding"

    RESEARCH = "research"

    IMAGE = "image"

    UI_DESIGN = "ui_design"

    GENERAL = "general"



def classify_task(text: str) -> TaskType:

    text = text.lower()


    coding_words = [
        "code",
        "python",
        "flutter",
        "api",
        "backend",
        "frontend",
        "program",
        "bug"
    ]


    research_words = [
        "search",
        "research",
        "find",
        "compare",
        "market"
    ]


    image_words = [
        "image",
        "picture",
        "logo",
        "design image"
    ]


    ui_words = [
        "ui",
        "ux",
        "interface",
        "screen"
    ]


    if any(x in text for x in coding_words):
        return TaskType.CODING


    if any(x in text for x in research_words):
        return TaskType.RESEARCH


    if any(x in text for x in image_words):
        return TaskType.IMAGE


    if any(x in text for x in ui_words):
        return TaskType.UI_DESIGN


    return TaskType.GENERAL