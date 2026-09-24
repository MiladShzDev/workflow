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

    def decompose(self, task: str) -> CodingTaskPlan | None:
        if not isinstance(task, str) or not task.strip():
            return None

        text = " ".join(task.strip().split())
        normalized = text.lower()

        # Explicit literal-content requests belong to the local semantic file
        # operation path. They are not artifact-generation requests, even when
        # the target file has a source-code extension.
        if self._is_literal_content_request(normalized):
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

        prompt = (
            "Generate the complete source content for the requested coding artifact. "
            "Return only the file content, without Markdown fences, explanations, refusal text, "
            "filesystem instructions, or statements about being unable to create a local file. "
            "The application will write the returned source code to the requested file.\n\n"
            f"Original user intent: {text}"
        )
        return CodingTaskPlan(path=path, provider_prompt=prompt, intent="coding_file_generation")

    @staticmethod
    def _is_literal_content_request(text: str) -> bool:
        return bool(
            re.search(
                r"\b(?:content|text)\s*:",
                text,
                flags=re.IGNORECASE,
            )
            or re.search(r"محتوا\s*:", text)
            or re.search(
                r"\b(?:containing|with)\s+(?:exactly\s+)?(?:the\s+)?(?:text|content)\b",
                text,
                flags=re.IGNORECASE,
            )
        )

    @staticmethod
    def extract_source(response: str) -> str | None:
        if not isinstance(response, str):
            return None

        text = response.strip()
        if not text:
            return None

        fenced = re.findall(
            r"```(?:[A-Za-z0-9_+-]+)?\s*\n?(.*?)```",
            text,
            flags=re.DOTALL,
        )
        if fenced:
            candidates = [candidate.strip() for candidate in fenced if candidate.strip()]
            if candidates:
                return max(candidates, key=len)

        if "cannot" in text.lower() and "local" in text.lower():
            return None
        if "نمی‌توانم" in text and "محلی" in text:
            return None

        # Provider WebView responses can contain surrounding application chrome.
        # Keep only source-bearing content and discard known ChatGPT navigation/footer text.
        footer_markers = (
            "ChatGPT can make mistakes. Check important info.",
            "ChatGPT can make mistakes",
        )
        for marker in footer_markers:
            text = text.split(marker, 1)[0].rstrip()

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
