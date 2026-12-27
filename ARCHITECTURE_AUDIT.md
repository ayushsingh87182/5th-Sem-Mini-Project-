# MLPS Air-Gapped Predictive Copilot: Repository Audit

**Audit scope:** the checked-out repository at the time of inspection. The repository contains the root overview and `M2-AI-ML`; modules M1, M3, M4, and M5 are not present in this checkout. The project owner clarified that the generated dataset is the actual working dataset for the current M2 deliverable and that M4 integration is planned for a later phase.

## Existing architecture

The repository is currently an M2 model-development project, not an integrated five-module application. The root README describes a Java simulator, MySQL, Python AI engine, Flask API, Swing dashboard, and Ollama, but none of the corresponding M1/M3/M4/M5 source trees or runnable integration code are present.

Within M2, Python scripts generate synthetic router telemetry, preprocess it into tabular or sequence datasets, train Isolation Forest and LSTM models, and write evaluation artifacts. The predictive pipeline adds a supervised LSTM that predicts a labeled fault onset within five minutes. An M2 inference CLI now accepts timestamped telemetry CSV rows and emits JSON Lines that distinguish current anomaly detection from future fault probability. No backend or dashboard is present to consume it.

## Current status

- Git branch: `farhan` tracking `origin/farhan`.
- The working tree has numerous untracked predictive data, scripts, model files, and evaluation outputs. They were present before this audit and have been preserved.
- `M2-AI-ML/README.md` documents anomaly detection, future prediction, the inference command, and the current real-telemetry/backend integration limits.
- The root README overstates the integrated runtime relative to the files actually present and also says modules are still being built individually.

## Completed functionality found

- Synthetic telemetry generators and preprocessing for anomaly detection.
- Isolation Forest training and saved model artifacts.
- LSTM autoencoder training/evaluation pipeline for current anomalies.
- Predictive telemetry with `fault_active` and `future_fault_within_5m` labels, chronological per-router splitting, training-only scaling, and a supervised LSTM training/evaluation path.
- Event-level fault evaluation intended to report event detection and warning lead time.
- A unified M2 inference CLI combining the Isolation Forest, LSTM Autoencoder, and future-fault LSTM, with separate output fields and input validation.
- A chronological validation split for LSTM autoencoder threshold calibration, replacing the prior training-set threshold calibration in the workflow.
- A regenerated combined `predictive_test.jsonl` produced by all three M2 models, with timestamp-aligned current anomaly output and future fault probability.

The generated telemetry is the authoritative dataset for the current M2 project work. It is simulator-generated, so M2 metrics apply to this dataset and do not claim live router performance. No router collector, SNMP adapter, Flask app, database schema, local LLM/RAG service, dashboard, or end-to-end pipeline is present in this checkout. M4 and other module integration are later project phases, not blockers for completing the current M2 deliverable.

## Gaps and risks, ordered by priority

1. **Later phase: no integrated product path in this checkout.** M1/M3/M4/M5 are absent. This limits whole-product integration, while the current M2 work can be completed and verified against its project dataset independently.
2. **Scope note: predictive results are on the project-generated dataset.** The five-minute target and injected gradual warning signatures are defined by the generator. The reported metrics are valid for this project's working dataset, not a claim about live network fault forecasting.
3. **High: sparse test events make evaluation fragile.** The classification evaluator previously called ROC-AUC unconditionally, which fails if a chronological test set contains a single class. Event evaluation also assumed its event table was nonempty. Both cases are now handled explicitly; unavailable metrics are labeled rather than fabricated.
4. **High: chronology and event alignment need careful interpretation.** Splits are chronological within each router, but sequence windows restart at split boundaries and discard the first 11 rows of each split. Event-level results depend on prediction output ordering matching router ordering. The current event script enforces that count/order assumption but does not persist endpoint timestamps alongside predictions.
5. **Medium: no backend API integration.** M2 now emits the requested output shape from a CLI, but M4 has not supplied a backend/API contract. Risk and severity bands remain null until calibrated definitions are agreed.
6. **Medium: reproducibility and dependency setup.** Dependencies are pinned, but the current interpreter cannot import pandas, so the checked-in validation command could not run here. Offline installation instructions and a verified dependency bundle are absent.
7. **Medium: documentation drift.** Root architecture claims exceed implemented files; the M2 README omits the predictive model, target semantics, and its evaluation artifacts.

## Recommended implementation order

1. Obtain or add the agreed M1/M3/M4/M5 interfaces and define the telemetry and prediction API schemas, including separate anomaly score and future-fault probability fields.
2. Stabilize M2 predictive evaluation (class-presence handling, event/endpoint alignment, warning lead time, false-positive rate, and explicit split/event counts); preserve the chronological split and training-only scaler.
3. Run the revised LSTM autoencoder preprocessing/training/evaluation sequence so the local artifacts match the new validation-based threshold workflow.
4. Integrate storage/API and locally hosted LLM only after the API can provide genuine model outputs; ensure LLM prompts carry evidence and do not let it invent findings.
5. Add dashboard integration and end-to-end tests when the missing modules/interfaces are available.
6. Update installation and offline deployment documentation, clearly distinguishing synthetic demonstration from real-network operation.

## Verification performed

- Inspected repository file inventory, Git status, root/M2 READMEs, requirements, existing anomaly-model scripts, and the untracked predictive generator/preprocessor/trainer/evaluators.
- Parsed all 18 Python source/test files successfully.
- Ran `python -m unittest discover -s tests -v` in a temporary isolated environment: 3 tests passed.
- Ran `scripts\validate_predictive_data.py`: all 10 routers passed, with five fault events and 300 positive warning samples per router.
- Loaded the existing LSTM Autoencoder and predictive LSTM artifacts with the pinned TensorFlow 2.22 runtime; both accept `(12, 5)` input windows.
- Recomputed supervised fault-prediction metrics in memory on the saved synthetic test split (no result file overwritten): 77,650 windows, 600 positive labels, precision 0.9682, recall 0.7617, F1 0.8526, PR-AUC 0.8173, ROC-AUC 0.9396, and false-positive rate 0.0195%. These are synthetic-only results.
- Recomputed Isolation Forest metrics in memory on the saved synthetic test split: 103,680 rows, 469 anomaly labels, precision 0.7031, recall 1.0, F1 0.8257, and false-positive rate 0.1918%. These are synthetic-only results.
- Inspected the existing event-level synthetic evaluation artifact: 10/10 events detected, mean warning lead 3.82 minutes. This artifact was not regenerated during the audit.
- Ran a one-epoch model smoke test in a temporary copy of M2: chronological sequence preparation, model training, held-out threshold calibration, and combined inference completed. A 40-row telemetry sample produced 29 valid JSON Lines records. The smoke model was temporary and does not replace the full 30-epoch training run or production evaluation.
- Ran the full 30-epoch LSTM Autoencoder training in the M2 workspace. Best validation loss was 0.3325. Held-out threshold calibration selected 0.47433; on the synthetic test windows, precision was 0.7309, recall 1.0, and F1 0.8445.
- Re-ran the future-fault classification and event-level evaluators, then exported 77,650 combined M2 JSONL records using all three models.
- The original active Python environment does not have pandas or TensorFlow. Dependencies were installed in a temporary environment for validation; no environment folder was added to the repository.
- Updated predictive evaluation scripts so one-class test data and zero-event test periods are reported safely.
- Model metrics and JSONL results are on the simulator-generated project dataset. They do not assert live-network performance.

## Windows commands currently documented for M2

From `D:\MLPS-Team\M2-AI-ML`, after installing the listed dependencies in an offline-capable environment:

```powershell
python scripts\generate_telemetry.py
python preprocessing\prepare_data.py
python models\train_isolation_forest.py
python preprocessing\prepare_lstm_data.py
python models\train_lstm_autoencoder.py
python models\evaluate_lstm_autoencoder.py
```

Predictive pipeline scripts are present but not yet included in the M2 README run instructions. Their expected order is `generate_predictive_telemetry.py`, `validate_predictive_data.py`, `prepare_predictive_data.py`, `train_fault_prediction_lstm.py`, `evaluate_fault_prediction_lstm.py`, then `evaluate_fault_events.py`. Training/evaluation writes existing artifacts under `models` and `data`; inspect and back up local artifacts before rerunning those commands.
