import struct
import zlib
from pathlib import Path

import pytest
from pydantic import BaseModel

from studio.ai.config import load_ai_config
from studio.ai.model_router import ModelRouter
from studio.ai.ollama_client import OllamaClient, OllamaError
from studio.ai.response_validator import parse_json_response


class InferenceSmokeResponse(BaseModel):
    status: str


def _write_solid_png(path: Path, rgb: tuple[int, int, int]) -> None:
    width = height = 96
    scanline = b"\x00" + bytes(rgb) * width
    image_data = scanline * height

    def chunk(name: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + name
            + data
            + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(image_data))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)


@pytest.mark.integration
def test_local_text_and_vision_models_perform_inference(tmp_path: Path) -> None:
    config = load_ai_config()
    client = OllamaClient(config.ollama, config.runtime)
    try:
        try:
            installed = {model.name for model in client.list_models()}
        except OllamaError as exc:
            pytest.skip(f"Local Ollama service is unavailable: {exc}")

        missing = [
            definition.name
            for definition in (
                config.models.coder,
                config.models.vision,
            )
            if definition.required and definition.name not in installed
        ]
        if missing:
            pytest.skip(f"Required local Ollama model(s) not installed: {missing}")

        router = ModelRouter(config, client)
        text_result = router.generate_text(
            "coder",
            "Return only valid JSON with a single string property named status.",
            'Return {"status":"READY"}.',
            temperature=0,
            max_output_tokens=16,
            response_format="json",
        )
        validated = parse_json_response(text_result.response, InferenceSmokeResponse)
        assert validated.status.lower() == "ready"

        image_path = tmp_path / "red-square.png"
        _write_solid_png(image_path, (255, 0, 0))
        vision_result = router.analyze_image(
            "vision",
            [image_path],
            "Identify the main color of the large square. Reply with one color word.",
            temperature=0,
            max_output_tokens=16,
        )
        assert "red" in vision_result.response.lower()
    finally:
        client.close()
