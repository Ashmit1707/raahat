"""Live, potentially billable extraction check using fictional reports only."""
import json
import os
import re
from pathlib import Path
from time import monotonic

from botocore.exceptions import ClientError
import httpx
import intake
import phone


def cases():
    path = Path(__file__).resolve().parents[1] / "evidence/aws-intake/transcript.json"
    segments = json.loads(path.read_text(encoding="utf8"))
    for lang, village, people, children, needs in [
        ("en-IN", "Gund", 6, 2, {"blankets": 6, "meals": 6}),
        ("hi-IN", "Sonamarg", 5, 1, {"blankets": 5}),
    ]:
        text = "\n".join("Caller: "+s for s, code in segments if code == lang)
        if not text:
            raise ValueError(f"Missing fictional transcript for {lang}")
        yield lang, text, intake.Facts(location=village, kind="road", people=people,
            vulnerable=children, exposure="outdoors", lifeThreat=False, needs=needs)
    yield "Hinglish", (
        "Caller: Kangan में बिजली नहीं है। हम चार लोग हैं। Actually five people, एक बच्चा। "
        "सभी सुरक्षित हैं। We need blankets."
    ), intake.Facts(location="Kangan", kind="power", people=5, vulnerable=1,
                    lifeThreat=False, needs={"blankets": None})


def openrouter_error(response):
    # Only show selected fields. Raw upstream errors can contain request data.
    try:
        error = response.json()["error"]
        message = str(error["message"])
        metadata = error.get("metadata")
        if isinstance(metadata, dict):
            for field in ("provider_name", "limit_source"):
                if metadata.get(field):
                    message += f" ({field}={metadata[field]})"
    except (ValueError, KeyError, TypeError):
        message = "No structured error returned. Check network or proxy restrictions."
    key = os.getenv("OPENROUTER_API_KEY")
    if key:
        message = message.replace(key, "[redacted]")
    message = re.sub(r"(?i)(?:Bearer\s+|sk-or-)\S+", "[redacted]", message)
    return f"OpenRouter HTTP {response.status_code} — {' '.join(message.split())[:400]}"


def main():
    failed = False
    for language, text, expected in cases():
        row = dict(source="voice", transcript=text)
        start = monotonic()
        try:
            phone.extract(row)
        except httpx.HTTPStatusError as exc:
            raise SystemExit(f"{language}: {openrouter_error(exc.response)}") from None
        except httpx.RequestError as exc:
            raise SystemExit(f"{language}: OpenRouter network error ({type(exc).__name__})") from None
        except ClientError as exc:
            error = exc.response["Error"]
            raise SystemExit(f"{language}: {error['Code']} — {error['Message']} "
                             f"(request {exc.response['ResponseMetadata']['RequestId']})") from None
        differences = [key for key, value in expected.model_dump().items() if row["facts"][key] != value]
        print(language, row["extractionProvider"], f"{monotonic()-start:.2f}s", "Check "+", ".join(differences) if differences else "PASS")
        print(json.dumps(row, ensure_ascii=False, indent=2))
        failed |= bool(differences)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
