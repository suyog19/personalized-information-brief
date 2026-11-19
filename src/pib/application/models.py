from datetime import datetime
from typing import Literal, Self
from uuid import uuid4

from pydantic import Field, StrictBool, model_validator

from pib.application.presentation.models import PresentationDetail
from pib.core.types import Contract
from pib.runtime.models import ResumeRequest, StartRequest


class ProductError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class CreateTracking(Contract):
    # Transitional compatibility only. Both values are ignored; owner consent governs.
    learn_from_conversation: StrictBool = Field(default=False, exclude=True)
    message: str = Field(min_length=1, max_length=8000)

    @model_validator(mode="after")
    def nonblank(self) -> Self:
        if not self.message.strip():
            raise ValueError("message required")
        return self


class AnswerTracking(Contract):
    question_id: str = Field(pattern=r"^q_[a-f0-9]{64}$")
    option_id: str | None = Field(default=None, max_length=80)
    option_ids: tuple[str, ...] = Field(default=(), max_length=20)
    message: str | None = Field(default=None, min_length=1, max_length=8000)
    skip: bool = False

    @model_validator(mode="after")
    def one_answer(self) -> Self:
        if (
            sum(
                (
                    self.option_id is not None,
                    bool(self.option_ids),
                    self.message is not None,
                    self.skip,
                )
            )
            != 1
        ):
            raise ValueError("exactly one answer required")
        if self.message is not None and not self.message.strip():
            raise ValueError("message required")
        if len(set(self.option_ids)) != len(self.option_ids):
            raise ValueError("duplicate selections")
        return self


class ProductOption(Contract):
    id: str
    label: str


class ProductQuestion(Contract):
    id: str
    text: str
    options: tuple[ProductOption, ...] = ()
    allow_text: bool
    allow_skip: bool
    multiple: bool = False


class DraftUnderstanding(Contract):
    kind: Literal["user_input"] = "user_input"
    text: str
    run_id: str
    revision: int


class FormationRecovery(Contract):
    version: Literal["formation-recovery-v0.1"] = "formation-recovery-v0.1"
    phase: Literal["working", "repairing", "awaiting_input", "interrupted"]
    reason: str
    run_id: str
    revision: int
    draft: DraftUnderstanding | None = None
    actions: tuple[Literal["refresh", "answer", "edit_request", "reauthenticate"], ...] = ()
    diagnostic_ref: str | None = None


class TrackingView(Contract):
    id: str
    state: Literal["working", "needs_input", "saved", "error"]
    question: ProductQuestion | None = None
    title: str | None = None
    description: str | None = None
    message: str | None = None
    recovery: FormationRecovery | None = None
    frequency_label: str | None = None
    details: tuple[PresentationDetail, ...] = ()
    unresolved_information: tuple[str, ...] = ()


class TrackingRecord(Contract):
    id: str
    start: StartRequest
    created_at: datetime
    admitted: bool = False
    canonical_ref: str | None = None
    canonical_version: int | None = None
    projected_revision: int = Field(default=0, ge=0)
    state: Literal["working", "needs_input", "saved", "error"] = "working"
    edit_token: str = Field(default_factory=lambda: uuid4().hex)
    removed_at: datetime | None = None
    removal_completed: bool = False
    learning_generation: int | None = Field(default=None, ge=0)
    previous_run_id: str | None = Field(default=None, exclude_if=lambda value: value is None)


class TrackingSummary(Contract):
    id: str
    state: Literal["working", "needs_input", "saved", "error"]
    title: str | None = None
    summary: str | None = None
    message: str | None = None
    recovery: FormationRecovery | None = None
    frequency_label: str | None = None
    details: tuple[PresentationDetail, ...] = ()
    unresolved_information: tuple[str, ...] = ()


class TrackingList(Contract):
    items: tuple[TrackingSummary, ...]


class ChangeCommand(Contract):
    tracking_id: str
    expected_token: str
    message_fingerprint: str
    record: TrackingRecord


class ResponseCommand(Contract):
    tracking_id: str
    question_id: str
    answer_fingerprint: str
    request: ResumeRequest
    dispatched: bool = False
