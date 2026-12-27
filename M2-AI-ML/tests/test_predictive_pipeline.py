import unittest

import numpy as np
import pandas as pd

from models.predict_telemetry import predict_frame
from preprocessing.prepare_predictive_data import create_sequences


class IdentityScaler:
    def transform(self, values):
        return np.asarray(values)


class StubIsolationForest:
    def decision_function(self, values):
        return np.full(len(values), -0.25, dtype=np.float32)


class StubSequenceModel:
    def __init__(self, output):
        self.output = output

    def predict(self, values, batch_size=256, verbose=0):
        if callable(self.output):
            return self.output(values)
        return np.full((len(values), 1), self.output, dtype=np.float32)


class PredictivePipelineTests(unittest.TestCase):
    def test_sequence_labels_match_window_endpoint(self):
        features = np.arange(20, dtype=np.float32).reshape(10, 2)
        labels = np.asarray([0, 0, 1, 0, 0, 1, 0, 0, 0, 1], dtype=np.int8)

        X, y = create_sequences(features, labels, sequence_length=3)

        self.assertEqual(X.shape, (8, 3, 2))
        np.testing.assert_array_equal(y, labels[2:])
        np.testing.assert_array_equal(X[0], features[:3])

    def test_inference_keeps_current_anomaly_and_future_prediction_separate(self):
        rows = []
        for i in range(12):
            rows.append({
                "timestamp": f"2026-12-01T00:{i:02d}:00Z",
                "router_id": "MPLS-R1",
                "cpu_utilization": 20.0,
                "bandwidth_utilization": 30.0,
                "latency": 10.0,
                "packet_loss": 0.1,
                "jitter": 1.0,
            })
        artifacts = (
            StubIsolationForest(), 0.0,
            StubSequenceModel(lambda x: x), IdentityScaler(), 0.2,
            StubSequenceModel(0.9), IdentityScaler(),
            {"threshold": 0.8, "prediction_horizon_seconds": 300},
        )

        records = predict_frame(pd.DataFrame(rows), artifacts)

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertTrue(record["anomaly_detected"])
        self.assertGreater(record["anomaly_score"], 0.5)
        self.assertAlmostEqual(record["fault_probability"], 0.9)
        self.assertIsNotNone(record["predicted_fault"])
        self.assertIn("Isolation Forest", record["detected_by"])
        self.assertIn("Supervised LSTM fault predictor", record["detected_by"])
        self.assertIsNone(record["fault_risk"])
        self.assertIsNone(record["severity"])

    def test_inference_rejects_missing_feature(self):
        frame = pd.DataFrame([{
            "timestamp": "2026-12-01T00:00:00Z",
            "router_id": "MPLS-R1",
        }])
        with self.assertRaisesRegex(ValueError, "Missing required telemetry columns"):
            predict_frame(frame, ())


if __name__ == "__main__":
    unittest.main()
