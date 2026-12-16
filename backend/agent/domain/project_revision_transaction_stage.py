from enum import StrEnum


class ProjectRevisionTransactionStage(StrEnum):
    STAGED = "staged"
    APPLIED = "applied"
    VERIFIED = "verified"
    COMMITTED = "committed"
    ABORTED = "aborted"
