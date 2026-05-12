from __future__ import annotations

import json
import os
import socket
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = PROJECT_ROOT / "docs" / "screenshots"
GIF_PATH = SCREENSHOT_DIR / "support-atlas-demo.gif"

pytestmark = pytest.mark.skipif(
    not os.getenv("RUN_SHOWCASE"),
    reason="Set RUN_SHOWCASE=1 to generate the Playwright showcase assets.",
)


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for_port(port: int, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            try:
                sock.connect(("127.0.0.1", port))
            except OSError:
                time.sleep(0.2)
                continue
            return
    raise TimeoutError(f"Server did not start on port {port}")


@contextmanager
def run_server(port: int):
    env = os.environ.copy()
    temp_data_dir = Path(tempfile.mkdtemp(prefix="rag-support-showcase-"))
    env.setdefault("GROQ_API_KEY", os.getenv("GROQ_API_KEY", "test-key"))
    env.setdefault("GROQ_CHAT_MODEL", "llama-3.1-8b-instant")
    env.setdefault("DATA_DIR", str(temp_data_dir / "data"))
    env.setdefault("UPLOAD_DIR", str(temp_data_dir / "data" / "uploads"))
    env.setdefault("FEEDBACK_DIR", str(temp_data_dir / "data" / "feedback"))
    env.setdefault("CHROMA_PERSIST_DIR", str(temp_data_dir / "data" / "chroma"))
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_port(port)
        yield
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
        shutil.rmtree(temp_data_dir, ignore_errors=True)


def build_dashboard_state():
    base_date = datetime(2026, 5, 12, 12, 0, tzinfo=timezone.utc)
    documents = [
        {
            "document_id": "doc-handbook-01",
            "filename": "employee-handbook.pdf",
            "uploaded_at": "2026-05-12T09:00:00+00:00",
            "size_bytes": 182400,
        },
        {
            "document_id": "doc-policy-02",
            "filename": "refund-policy.txt",
            "uploaded_at": "2026-05-12T09:20:00+00:00",
            "size_bytes": 78420,
        },
        {
            "document_id": "doc-playbook-03",
            "filename": "escalation-playbook.md",
            "uploaded_at": "2026-05-12T09:40:00+00:00",
            "size_bytes": 95412,
        },
    ]
    rating_distribution = [2, 4, 6, 18, 42]
    timeline = [
        {"date": (base_date - timedelta(days=6 - offset)).date().isoformat(), "count": count}
        for offset, count in enumerate([3, 4, 6, 7, 9, 8, 11])
    ]
    source_usage = [
        {"filename": "refund-policy.txt", "count": 18},
        {"filename": "employee-handbook.pdf", "count": 12},
        {"filename": "escalation-playbook.md", "count": 7},
    ]
    return {
        "documents": documents,
        "stats": {
            "document_count": len(documents),
            "chunk_count": 48,
            "feedback_count": 58,
            "average_rating": 4.58,
        },
        "analytics": {
            "rating_distribution": rating_distribution,
            "feedback_timeline": timeline,
            "source_usage": source_usage,
        },
    }


@pytest.mark.showcase
def test_showcase_assets():
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    port = find_free_port()
    state = build_dashboard_state()
    answer_payload = {
        "answer": (
            "Refund requests are reviewed within 14 business days, and the answer cites the policy and handbook chunks."
        ),
        "sources": [
            {
                "content": "Refund requests are reviewed within 14 business days.",
                "score": 0.972,
                "metadata": {
                    "filename": "refund-policy.txt",
                    "chunk_index": 1,
                },
            },
            {
                "content": "Escalations are routed to the support lead when exceptions are needed.",
                "score": 0.912,
                "metadata": {
                    "filename": "escalation-playbook.md",
                    "chunk_index": 0,
                },
            },
        ],
    }

    with run_server(port):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1500, "height": 2100}, device_scale_factor=1)

            def dashboard_payload():
                return state

            def upload_handler(route):
                new_document = {
                    "document_id": f"doc-upload-{len(state['documents']) + 1:02d}",
                    "filename": "pricing-qa.md",
                    "uploaded_at": "2026-05-12T11:15:00+00:00",
                    "size_bytes": 44210,
                }
                state["documents"].insert(0, new_document)
                state["stats"]["document_count"] += 1
                state["stats"]["chunk_count"] += 5
                state["analytics"]["source_usage"].insert(0, {"filename": new_document["filename"], "count": 5})
                route.fulfill(
                    status=201,
                    content_type="application/json",
                    body=json.dumps(
                        {
                            "filename": new_document["filename"],
                            "document_id": new_document["document_id"],
                            "chunks_indexed": 5,
                        }
                    ),
                )

            def chat_handler(route):
                route.fulfill(status=200, content_type="application/json", body=json.dumps(answer_payload))

            def feedback_handler(route):
                state["stats"]["feedback_count"] += 1
                state["analytics"]["feedback_timeline"][-1]["count"] += 1
                state["analytics"]["source_usage"][0]["count"] += 1
                route.fulfill(
                    status=201,
                    content_type="application/json",
                    body=json.dumps({"created_at": "2026-05-12T11:30:00+00:00"}),
                )

            page.route("**/health", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps({"status": "ok", "vector_store": "chroma"})))
            page.route("**/api/v1/dashboard", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(dashboard_payload())))
            page.route("**/api/v1/documents/upload", upload_handler)
            page.route("**/api/v1/chat", chat_handler)
            page.route("**/api/v1/feedback", feedback_handler)

            page.goto(f"http://127.0.0.1:{port}")
            page.wait_for_selector("#document-library")
            page.screenshot(path=str(SCREENSHOT_DIR / "support-atlas-01-dashboard.png"), full_page=True)

            new_document = {
                "document_id": "doc-upload-04",
                "filename": "pricing-qa.md",
                "uploaded_at": "2026-05-12T11:15:00+00:00",
                "size_bytes": 44210,
            }
            state["documents"].insert(0, new_document)
            state["stats"]["document_count"] += 1
            state["stats"]["chunk_count"] += 5
            state["analytics"]["source_usage"].insert(0, {"filename": new_document["filename"], "count": 5})
            page.reload()
            page.wait_for_function(
                "document.querySelector('#document-library')?.textContent?.includes('pricing-qa.md')"
            )
            page.screenshot(path=str(SCREENSHOT_DIR / "support-atlas-02-upload.png"), full_page=True)

            page.locator("#question").fill("When are refund requests reviewed?")
            page.locator("#chat-form").evaluate("form => form.requestSubmit()")
            page.wait_for_function(
                "document.querySelector('#answer-text')?.textContent?.includes('Refund requests are reviewed within 14 business days')"
            )
            page.screenshot(path=str(SCREENSHOT_DIR / "support-atlas-03-answer.png"), full_page=True)

            page.locator("#comment").fill("Clear answer, but call out the escalation path more explicitly.")
            page.locator("#feedback-form").evaluate("form => form.requestSubmit()")
            page.wait_for_selector("text=Feedback recorded", timeout=10000)
            page.screenshot(path=str(SCREENSHOT_DIR / "support-atlas-04-feedback.png"), full_page=True)

            frames = [
                Image.open(SCREENSHOT_DIR / filename).convert("RGB")
                for filename in [
                    "support-atlas-01-dashboard.png",
                    "support-atlas-02-upload.png",
                    "support-atlas-03-answer.png",
                    "support-atlas-04-feedback.png",
                ]
            ]
            frames[0].save(
                GIF_PATH,
                save_all=True,
                append_images=frames[1:],
                duration=900,
                loop=0,
                disposal=2,
            )

            browser.close()

    assert GIF_PATH.exists()
    for filename in [
        "support-atlas-01-dashboard.png",
        "support-atlas-02-upload.png",
        "support-atlas-03-answer.png",
        "support-atlas-04-feedback.png",
    ]:
        assert (SCREENSHOT_DIR / filename).exists()
