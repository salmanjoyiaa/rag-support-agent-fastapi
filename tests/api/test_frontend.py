def test_frontend_root_serves_html(test_context):
    response = test_context.client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Support intelligence workspace" in response.text
    assert "Turn scattered policy docs into answers your team can trust" in response.text
    assert "Upload documents" in response.text
    assert "Filter documents" in response.text
    assert "Chat with your knowledge base" in response.text
