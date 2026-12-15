from api.mock_data import store, LINKS

def test_topology_has_seven_nodes_and_six_links():
    topology = store.topology()
    assert len(topology["nodes"]) == 7
    assert len(topology["links"]) == 6

def test_predictions_cover_all_links():
    predictions = store.predictions()
    assert len(predictions) == len(LINKS)
    assert all(0 <= item["p15"] <= 1 for item in predictions)

def test_telemetry_has_four_metrics():
    rows = store.telemetry("pe1-p1", 15)
    assert rows
    for key in ("bandwidth_mbps", "latency_ms", "packet_loss_pct", "jitter_ms"):
        assert key in rows[-1]
