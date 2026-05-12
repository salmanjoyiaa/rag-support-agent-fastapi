def test_rag_service_returns_answer_and_sources(test_context):
    service = test_context.container.rag_service
    ingested = test_context.container.document_service.ingest_upload(
        "support.txt",
        "text/plain",
        b"Our support hours are 9 AM to 5 PM Monday through Friday.",
    )
    test_context.vector_store.add_chunks(ingested.chunks)

    result = service.answer_question("What are your support hours?")

    assert result.answer.startswith("Mock answer for:")
    assert len(result.sources) == 1
    assert result.sources[0].metadata["filename"] == "support.txt"
