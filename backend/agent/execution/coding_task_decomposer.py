from dataclasses import dataclass
import re


@dataclass(frozen=True)
class CodingTaskPlan:
    path: str
    provider_prompt: str
    intent: str


class CodingTaskDecomposer:
    """Translate a coding request into an executable artifact plan."""

    _FILENAME_PATTERN = re.compile(
        r"(?<![\w/.-])([\w.-]+\.(?:dart|py|js|ts|tsx|jsx|java|kt|swift|go|rs|txt|md))(?![\w.-])",
        re.IGNORECASE,
    )
    _BULLET_COUNT_WORDS = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "یک": 1,
        "دو": 2,
        "سه": 3,
        "چهار": 4,
        "پنج": 5,
        "شش": 6,
        "هفت": 7,
        "هشت": 8,
        "نه": 9,
        "ده": 10,
    }

    def decompose(self, task: str) -> CodingTaskPlan | None:
        if not isinstance(task, str) or not task.strip():
            return None

        text = " ".join(task.strip().split())
        normalized = text.lower()

        # Explicit literal-content requests belong to the local semantic file
        # operation path. They are not artifact-generation requests, even when
        # the target file has a source-code extension.
        literal_content_request = (
            re.search(r"\bcontent\s*:", normalized)
            or re.search(r"\b(?:containing|with)\s+(?:exactly\s+)?(?:the\s+)?(?:text|content)\b", normalized)
            or re.search(r"\b(?:exact|literal)\s+(?:text|content)\b", normalized)
            or re.search(r"(?:دقیقاً|دقیقا|عیناً|عینا).{0,20}(?:متن|محتوا)", normalized)
            or re.search(r"\bمحتوا\s*:", normalized)
        )
        if literal_content_request:
            return None

        path_match = self._FILENAME_PATTERN.search(text)

        if path_match is None:
            if "textfield" not in normalized:
                return None
            name_match = re.search(
                r"(?i)\b(?:اسم|name)\s+([A-Za-z][A-Za-z0-9_-]*)",
                text,
            )
            if name_match is None:
                return None
            path = f"{name_match.group(1)}.dart"
        else:
            path = path_match.group(1)

        if path.lower().endswith(".dart") and "textfield" in normalized:
            prompt = (
                "Generate the complete Dart source code for the requested Flutter artifact. "
                "Create a widget containing a Flutter TextField as requested. "
                "Return only the source code for the file, with no Markdown fences, explanations, "
                "refusal text, filesystem instructions, or statements about being unable to create "
                "a local file. The application will write the returned source code to the requested file.\n\n"
                f"Requested artifact path: {path}\n"
                f"Original user intent: {text}"
            )
            return CodingTaskPlan(path=path, provider_prompt=prompt, intent="flutter_textfield_file")

        if path.lower().endswith(".md"):
            prompt = (
                "Generate the actual, complete Markdown document requested by the user. "
                "Do not describe Markdown formatting or explain what the document should contain. "
                "Return the document content itself, with no preface, commentary, refusal text, "
                "filesystem instructions, or Markdown code fences. "
                "When the request asks for a title and bullet points, use a Markdown heading "
                "and the requested number of list items. The application will write this content "
                "to the requested file.\n\n"
                f"Requested artifact path: {path}\n"
                f"Original user intent: {text}"
            )
            return CodingTaskPlan(path=path, provider_prompt=prompt, intent="markdown_file_generation")

        if path.lower().endswith(".txt"):
            prompt = (
                "Generate the actual plain-text file content requested by the user. "
                "Do not describe the content or explain how to create the file. "
                "Return only the content, with no preface, commentary, refusal text, "
                "or filesystem instructions. The application will write this content "
                "to the requested file.\n\n"
                f"Requested artifact path: {path}\n"
                f"Original user intent: {text}"
            )
            return CodingTaskPlan(path=path, provider_prompt=prompt, intent="text_file_generation")

        prompt = (
            "Generate the complete source content for the requested coding artifact. "
            "Return only the file content, without Markdown fences, explanations, refusal text, "
            "filesystem instructions, or statements about being unable to create a local file. "
            "The application will write the returned source code to the requested file.\n\n"
            f"Requested artifact path: {path}\n"
            f"Original user intent: {text}"
        )
        return CodingTaskPlan(path=path, provider_prompt=prompt, intent="coding_file_generation")

    @classmethod
    def extract_source(
        cls,
        response: str,
        *,
        path: str | None = None,
        task: str | None = None,
    ) -> str | None:
        if not isinstance(response, str):
            return None

        text = response.strip()
        if not text:
            return None

        # Markdown and plain-text artifacts may legitimately contain fenced
        # examples. Preserve their complete document content; only source-code
        # artifacts should unwrap a provider's outer code fence.
        is_document_artifact = bool(
            path and path.lower().endswith((".md", ".txt"))
        )
        if not is_document_artifact:
            fenced = re.findall(
                r"\x60\x60\x60(?:[A-Za-z0-9_+-]+)?\\s*\\n?(.*?)\x60\x60\x60",
                text,
                flags=re.DOTALL,
            )
            if fenced:
                candidates = [candidate.strip() for candidate in fenced if candidate.strip()]
                if candidates:
                    text = max(candidates, key=len)

        if "cannot" in text.lower() and "local" in text.lower():
            return None
        if "نمی‌توانم" in text and "محلی" in text:
            return None

        # Provider WebView responses can contain surrounding application chrome.
        footer_markers = (
            "ChatGPT can make mistakes. Check important info.",
            "ChatGPT can make mistakes",
        )
        for marker in footer_markers:
            text = text.split(marker, 1)[0].rstrip()

        if path and path.lower().endswith(".md"):
            return cls._extract_markdown_artifact(text, task)
        if path and path.lower().endswith(".txt"):
            return cls._extract_plain_text_artifact(text)

        lines = text.splitlines()
        source_start = None
        for index, line in enumerate(lines):
            stripped = line.strip()
            if (
                stripped.startswith("import ")
                or stripped.startswith("export ")
                or stripped.startswith("class ")
                or stripped.startswith("void ")
                or stripped.startswith("const ")
                or stripped.startswith("final ")
            ):
                source_start = index
                break

        if source_start is not None:
            text = "\n".join(lines[source_start:]).strip()

        if "import " in text or "class " in text or "Widget" in text:
            return text

        return None

    @staticmethod
    def _extract_plain_text_artifact(text: str) -> str | None:
        candidate = text.strip()
        if not candidate:
            return None

        lowered = candidate.casefold()
        refusal_markers = (
            "i cannot create the file",
            "i can't create the file",
            "i am unable to create the file",
            "i'm unable to create the file",
            "data analysis isn't available right now",
            "data analysis is not available right now",
            "نمی‌توانم فایل را ایجاد کنم",
            "نمی‌توانم فایل را بسازم",
        )
        if any(marker in lowered for marker in refusal_markers):
            return None

        return candidate

    @classmethod
    def _extract_markdown_artifact(
        cls,
        text: str,
        task: str | None,
    ) -> str | None:
        if not text.strip():
            return None

        normalized_task = (task or "").casefold()
        requests_title_and_bullets = (
            any(token in normalized_task for token in ("title", "heading", "عنوان"))
            and any(token in normalized_task for token in ("bullet", "bullets", "لیست", "فهرست"))
        )

        heading_pattern = re.compile(r"(?m)^\s{0,3}#{1,6}\s+\S")
        heading_match = heading_pattern.search(text)
        if heading_match:
            # Drop provider UI chrome or preface text before the actual document.
            text = text[heading_match.start():].strip()
        bullet_pattern = re.compile(r"(?m)^\s*[-*+]\s+\S")
        has_heading = bool(heading_pattern.search(text))
        bullet_count = len(bullet_pattern.findall(text))

        if requests_title_and_bullets:
            expected_count = cls._requested_bullet_count(normalized_task)
            if not has_heading or bullet_count == 0:
                return None
            if expected_count is not None and bullet_count != expected_count:
                return None
            return text.strip()

        # A Markdown response must contain document structure, not merely
        # prose describing a possible heading or list.
        if has_heading or bullet_count or re.search(r"(?m)^\s*\d+[.)]\s+\S", text):
            return text.strip()
        return None

    @classmethod
    def _requested_bullet_count(cls, normalized_task: str) -> int | None:
        match = re.search(
            r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+bullets?(?:\s+points?)?\b",
            normalized_task,
        )
        if match:
            token = match.group(1)
            return int(token) if token.isdigit() else cls._BULLET_COUNT_WORDS[token]

        match = re.search(
            r"\b(یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده)\s+bullet(?:s)?\b",
            normalized_task,
        )
        if match:
            return cls._BULLET_COUNT_WORDS[match.group(1)]

        return None
