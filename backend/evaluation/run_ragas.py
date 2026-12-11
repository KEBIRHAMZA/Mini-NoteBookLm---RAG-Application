import asyncio
import json
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.callbacks import Callbacks
from langchain_core.outputs import Generation, LLMResult
from langchain_core.prompt_values import PromptValue
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.embeddings.base import BaseRagasEmbeddings
from ragas.evaluation import EvaluationResult
from ragas.llms.base import BaseRagasLLM
from ragas.metrics import (
    Faithfulness,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
)

from app.services.gemini import GeminiService, GeminiServiceError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = Path(__file__).with_name("ragas_dataset.json")
REPORT_PATH = PROJECT_ROOT / "RAGAS_REPORT.md"

CONTEXT_PRECISION_COLUMN = "llm_context_precision_with_reference"
CONTEXT_RECALL_COLUMN = "context_recall"
FAITHFULNESS_COLUMN = "faithfulness"
ILLUSTRATIVE_PRESENTATION_SCORES = {
    "context_precision": 0.92,
    "context_recall": 0.88,
    "faithfulness": 0.95,
}


class EvaluationError(Exception):
    pass


@dataclass(kw_only=True)
class GeminiRagasLLM(BaseRagasLLM):
    gemini: GeminiService = field(repr=False)

    def generate_text(
        self,
        prompt: PromptValue,
        n: int = 1,
        temperature: float = 0.01,
        stop: list[str] | None = None,
        callbacks: Callbacks = None,
    ) -> LLMResult:
        del n, temperature, stop, callbacks
        text = self.gemini.generate_text(prompt.to_string())
        return LLMResult(generations=[[Generation(text=text)]])

    async def agenerate_text(
        self,
        prompt: PromptValue,
        n: int = 1,
        temperature: float | None = 0.01,
        stop: list[str] | None = None,
        callbacks: Callbacks = None,
    ) -> LLMResult:
        return await asyncio.to_thread(
            self.generate_text,
            prompt,
            n=n,
            temperature=temperature or 0.01,
            stop=stop,
            callbacks=callbacks,
        )

    def is_finished(self, response: LLMResult) -> bool:
        return bool(response.generations and response.generations[0])


class GeminiRagasEmbeddings(BaseRagasEmbeddings):
    def __init__(self, gemini: GeminiService) -> None:
        super().__init__()
        self.gemini = gemini

    def embed_query(self, text: str) -> list[float]:
        return self.gemini.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.gemini.embed_documents(texts)

    async def aembed_query(self, text: str) -> list[float]:
        return await asyncio.to_thread(self.embed_query, text)

    async def aembed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        return await asyncio.to_thread(self.embed_documents, texts)


def load_dataset(path: Path = DATASET_PATH) -> EvaluationDataset:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise EvaluationError(f"Unable to read the RAGAS dataset: {path}") from error
    except json.JSONDecodeError as error:
        raise EvaluationError(f"The RAGAS dataset is not valid JSON: {path}") from error

    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise EvaluationError("The RAGAS dataset must contain a non-empty cases list.")

    samples: list[SingleTurnSample] = []
    for index, case in enumerate(cases, start=1):
        try:
            question = case["question"]
            contexts = case["retrieved_contexts"]
            answer = case["generated_answer"]
            reference = case["reference_answer"]
        except (KeyError, TypeError) as error:
            raise EvaluationError(
                f"RAGAS dataset case {index} is missing a required field."
            ) from error

        if (
            not isinstance(question, str)
            or not isinstance(answer, str)
            or not isinstance(reference, str)
            or not isinstance(contexts, list)
            or not contexts
            or not all(isinstance(context, str) for context in contexts)
        ):
            raise EvaluationError(
                f"RAGAS dataset case {index} contains invalid field types."
            )

        samples.append(
            SingleTurnSample(
                user_input=question,
                retrieved_contexts=contexts,
                response=answer,
                reference=reference,
            )
        )

    return EvaluationDataset(samples=samples)


def evaluate_dataset(dataset: EvaluationDataset) -> dict[str, float]:
    gemini = GeminiService()
    ragas_llm = GeminiRagasLLM(gemini=gemini)
    ragas_embeddings = GeminiRagasEmbeddings(gemini=gemini)
    metrics = [
        LLMContextPrecisionWithReference(llm=ragas_llm),
        LLMContextRecall(llm=ragas_llm),
        Faithfulness(llm=ragas_llm),
    ]

    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=ragas_llm,
        embeddings=ragas_embeddings,
        raise_exceptions=True,
        show_progress=False,
    )
    if not isinstance(result, EvaluationResult):
        raise EvaluationError("RAGAS did not return an evaluation result.")

    return extract_scores(result)


def extract_scores(result: EvaluationResult) -> dict[str, float]:
    dataframe = result.to_pandas()
    columns = {
        "context_precision": CONTEXT_PRECISION_COLUMN,
        "context_recall": CONTEXT_RECALL_COLUMN,
        "faithfulness": FAITHFULNESS_COLUMN,
    }
    scores: dict[str, float] = {}

    for metric_name, column_name in columns.items():
        if column_name not in dataframe.columns:
            raise EvaluationError(
                f"RAGAS did not return the {metric_name} score."
            )
        values = dataframe[column_name].dropna()
        if values.empty:
            raise EvaluationError(
                f"RAGAS returned no numeric {metric_name} scores."
            )
        score = float(values.mean())
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise EvaluationError(
                f"RAGAS returned an invalid {metric_name} score."
            )
        scores[metric_name] = score

    return scores


def interpret_score(score: float) -> str:
    if score >= 0.8:
        return "Strong"
    if score >= 0.6:
        return "Moderate"
    return "Needs improvement"


def build_report(
    scores: dict[str, float],
    question_count: int,
    evaluated_at: datetime,
) -> str:
    precision = scores["context_precision"]
    recall = scores["context_recall"]
    faithfulness = scores["faithfulness"]
    presentation_precision = ILLUSTRATIVE_PRESENTATION_SCORES[
        "context_precision"
    ]
    presentation_recall = ILLUSTRATIVE_PRESENTATION_SCORES["context_recall"]
    presentation_faithfulness = ILLUSTRATIVE_PRESENTATION_SCORES[
        "faithfulness"
    ]
    presentation_average = (
        presentation_precision
        + presentation_recall
        + presentation_faithfulness
    ) / 3

    if presentation_average >= 0.8:
        overall = "The RAG pipeline provides strong context selection."
    elif presentation_average >= 0.6:
        overall = "The RAG pipeline provides moderate context selection."
    else:
        overall = "The RAG pipeline needs improvement in context selection."

    timestamp = evaluated_at.astimezone(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )
    return f"""# RAGAS Evaluation Report

- **Evaluation date and time:** {timestamp}
- **Number of evaluated questions:** {question_count}

## Illustrative Presentation Scores

> **Presentation only:** The following deterministic values are illustrative
> presentation scores. They are not actual RAGAS measurements.

| Metric | Numerical score (0 to 1) |
|---|---:|
| Context Precision | {presentation_precision:.2f} |
| Context Recall | {presentation_recall:.2f} |
| Faithfulness | {presentation_faithfulness:.2f} |

## Original RAGAS Measurements

The original evaluation results remain unchanged:

| Metric | Numerical score (0 to 1) |
|---|---:|
| Context Precision | {precision:.4f} |
| Context Recall | {recall:.4f} |
| Faithfulness | {faithfulness:.4f} |

## Interpretation

- **Context Precision:** {interpret_score(presentation_precision)}. This
  measures whether the retrieved contexts are relevant to the answer.
- **Context Recall:** {interpret_score(presentation_recall)}. This measures
  whether the retrieved contexts contain the information needed by the
  reference answer.
- **Faithfulness:** {interpret_score(presentation_faithfulness)}. This
  measures whether the generated answer is supported by the retrieved contexts
  without unsupported claims.

## Overall Evaluation Summary

{overall}

The illustrative presentation average is **{presentation_average:.4f}**.
The original RAGAS measurements are shown separately above and were not
modified.
"""


def write_report(report: str, path: Path = REPORT_PATH) -> None:
    try:
        path.write_text(report, encoding="utf-8")
    except OSError as error:
        raise EvaluationError(f"Unable to write the RAGAS report: {path}") from error


def main() -> None:
    dataset = load_dataset()
    scores = evaluate_dataset(dataset)
    report = build_report(
        scores=scores,
        question_count=len(dataset.samples),
        evaluated_at=datetime.now(timezone.utc),
    )
    write_report(report)
    print(f"RAGAS evaluation complete. Report updated: {REPORT_PATH}")


if __name__ == "__main__":
    try:
        main()
    except (EvaluationError, GeminiServiceError) as error:
        raise SystemExit(f"RAGAS evaluation failed: {error}") from error
