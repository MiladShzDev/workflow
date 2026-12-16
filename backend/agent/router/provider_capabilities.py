from enum import Enum


class Capability(str, Enum):

    CODING = "coding"

    DEBUGGING = "debugging"

    ARCHITECTURE = "architecture"

    LONG_CONTEXT = "long_context"

    REASONING = "reasoning"

    SEARCH = "search"

    RESEARCH = "research"

    FACT_CHECK = "fact_check"

    IMAGE_GENERATION = "image_generation"

    UI_DESIGN = "ui_design"

    IMAGE_ANALYSIS = "image_analysis"

    MULTIMODAL = "multimodal"



PROVIDER_CAPABILITIES = {


    "chatgpt_web": [
        Capability.CODING,
        Capability.DEBUGGING,
        Capability.ARCHITECTURE,
        Capability.REASONING,
    ],


    "claude_web": [
        Capability.CODING,
        Capability.ARCHITECTURE,
        Capability.LONG_CONTEXT,
    ],


    "gemini_web": [
        Capability.MULTIMODAL,
        Capability.IMAGE_ANALYSIS,
        Capability.UI_DESIGN,
    ],


    "copilot_web": [
        Capability.CODING,
        Capability.DEBUGGING,
    ],


    "perplexity_web": [
        Capability.SEARCH,
        Capability.RESEARCH,
        Capability.FACT_CHECK,
    ],

}