from io import BytesIO


def test_health_endpoint(test_context):
    response = test_context.client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == test_context.settings.app_name


def test_upload_chat_and_feedback_flow(test_context):
    upload_response = test_context.client.post(
        "/api/v1/documents/upload",
        files={"file": ("policy.txt", BytesIO(b"Refund requests are approved within 14 business days."), "text/plain")},
    )

    assert upload_response.status_code == 201
    upload_body = upload_response.json()
    assert upload_body["chunks_indexed"] >= 1

    chat_response = test_context.client.post(
        "/api/v1/chat",
        json={"question": "When are refund requests approved?", "top_k": 3},
    )

    assert chat_response.status_code == 200
    chat_body = chat_response.json()
    assert chat_body["answer"].startswith("Mock answer for:")
    assert chat_body["sources"]

    feedback_response = test_context.client.post(
        "/api/v1/feedback",
        json={
            "question": "When are refund requests approved?",
            "answer": chat_body["answer"],
            "rating": 5,
            "comment": "Good answer",
            "sources": chat_body["sources"],
        },
    )

    assert feedback_response.status_code == 201
    feedback_body = feedback_response.json()
    assert feedback_body["status"] == "recorded"
    assert feedback_body["feedback_id"]
