"""Data contracts. `uv run invoice schemas` writes the JSON Schema files from these."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Fields(Strict):
    invoice_number: str | None
    purchase_order_number: str | None
    invoice_date: str | None
    due_date: str | None
    amount_due: str | None
    total_tax: str | None
    total_amount: str | None


class Extraction(Strict):
    id: str
    filename: str
    fileurl: str
    fields: Fields


class Proposal(Strict):
    proposal_id: str
    document_id: str
    field: str
    value: str
    page: int = Field(ge=1)
    bbox: list[int] = Field(min_length=4, max_length=4)
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    source_text: str
    ocr_confidence: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    rule: str
    version: str
    run_id: str
    selected: bool

    @model_validator(mode="after")
    def box_inside_page(self):
        x1, y1, x2, y2 = self.bbox
        if not (0 <= x1 < x2 <= self.width and 0 <= y1 < y2 <= self.height):
            raise ValueError("bbox outside page")
        return self


class ReviewChange(Strict):
    task_id: int | str
    document_id: str
    proposal_id: str
    action: Literal["accept", "reject", "correct_value", "correct_box", "correct_value_and_box",
                    "correct_field", "add"]
    field: str | None
    page: int
    original_value: str | None
    corrected_value: str | None
    original_box: list[float] | None
    corrected_box: list[float] | None


class LabelStudioTask(BaseModel):
    data: dict
    predictions: list[dict]


SCHEMAS = {"extraction": Extraction, "proposal": Proposal,
           "review_change": ReviewChange, "label_studio_task": LabelStudioTask}
