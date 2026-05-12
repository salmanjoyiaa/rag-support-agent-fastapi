def test_dashboard_endpoint_returns_stats_and_documents(test_context):
    upload_response = test_context.client.post(
        "/api/v1/documents/upload",
        files={"file": ("handbook.txt", b"Company handbook content", "text/plain")},
    )

    assert upload_response.status_code == 201

    dashboard_response = test_context.client.get("/api/v1/dashboard")

    assert dashboard_response.status_code == 200
    body = dashboard_response.json()
    assert body["stats"]["document_count"] >= 1
    assert body["stats"]["chunk_count"] >= 1
    assert len(body["documents"]) >= 1
    assert len(body["analytics"]["rating_distribution"]) == 5
    assert len(body["analytics"]["feedback_timeline"]) == 7


def test_dashboard_analytics_reflects_feedback_sources(test_context):
    upload_response = test_context.client.post(
        "/api/v1/documents/upload",
        files={"file": ("policy.txt", b"Refund requests are approved within 14 business days.", "text/plain")},
    )

    assert upload_response.status_code == 201

    chat_response = test_context.client.post(
        "/api/v1/chat",
        json={"question": "When are refund requests approved?", "top_k": 3},
    )

    assert chat_response.status_code == 200

    feedback_response = test_context.client.post(
        "/api/v1/feedback",
        json={
            "question": "When are refund requests approved?",
            "answer": chat_response.json()["answer"],
            "rating": 5,
            "comment": "Helpful",
            "sources": chat_response.json()["sources"],
        },
    )

    assert feedback_response.status_code == 201

    dashboard_response = test_context.client.get("/api/v1/dashboard")
    body = dashboard_response.json()

    assert body["stats"]["feedback_count"] >= 1
    assert body["analytics"]["source_usage"]