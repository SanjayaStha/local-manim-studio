import pytest
from pydantic import BaseModel, ConfigDict, Field

from studio.ai.response_validator import (
    AIResponseValidationError,
    parse_json_response,
)


class LessonMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    duration_minutes: int = Field(gt=0)


def test_parses_valid_json_object() -> None:
    result = parse_json_response('{"title":"Variables","duration_minutes":2}')

    assert result == {"title": "Variables", "duration_minutes": 2}


def test_validates_json_with_pydantic_model() -> None:
    result = parse_json_response(
        '{"title":"Variables","duration_minutes":2}',
        LessonMetadata,
    )

    assert result == LessonMetadata(title="Variables", duration_minutes=2)


def test_validation_error_does_not_repeat_model_response_values() -> None:
    raw_response = '{"title":"private text","duration_minutes":"invalid"}'

    with pytest.raises(AIResponseValidationError) as error:
        parse_json_response(raw_response, LessonMetadata)

    assert "private text" not in str(error.value)
    assert error.value.raw_response == raw_response


def test_accepts_markdown_fenced_json() -> None:
    result = parse_json_response(
        '```json\n{"title":"Variables","duration_minutes":2}\n```',
        LessonMetadata,
    )

    assert result.title == "Variables"


@pytest.mark.parametrize(
    ("response", "model", "message"),
    [
        ("not json", None, "not valid JSON"),
        ("", None, "empty"),
        ("[]", None, "JSON object"),
        ('{"title":"Variables"}', LessonMetadata, "did not match"),
        (
            '{"title":"Variables","duration_minutes":"two"}',
            LessonMetadata,
            "did not match",
        ),
        (
            '{"title":"Variables","duration_minutes":2,"extra":true}',
            LessonMetadata,
            "did not match",
        ),
        (
            "```python\nprint('not JSON')\n```",
            None,
            "must be unlabeled or labeled json",
        ),
        ("```json\n{}\n", None, "invalid closing fence"),
        ('{"value": NaN}', None, "not valid JSON"),
    ],
)
def test_rejects_invalid_or_unexpected_response(
    response: str,
    model: type[BaseModel] | None,
    message: str,
) -> None:
    with pytest.raises(AIResponseValidationError, match=message):
        parse_json_response(response, model)


def test_preserves_only_a_bounded_raw_response_excerpt() -> None:
    response = "x" * 100

    with pytest.raises(AIResponseValidationError) as error:
        parse_json_response(response, max_raw_chars=12)

    assert error.value.raw_response == "x" * 12
    assert error.value.response_truncated is True


def test_rejects_oversized_response_before_parsing() -> None:
    response = "x" * 1_000_001

    with pytest.raises(AIResponseValidationError, match="character limit") as error:
        parse_json_response(response, max_raw_chars=32)

    assert len(error.value.raw_response) == 32
    assert error.value.response_truncated is True
