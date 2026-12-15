"""All backend access is isolated here. UI code receives Result, never raw exceptions."""
from typing import Any
import requests
from api.models import Result
from api import mock_data

class AetherClient:
    def __init__(self, settings, mock=False):
        self.settings=settings
        self.mock=mock or settings.MOCK_MODE
        self.base=settings.API_URL

    def _get(self, path, default=None, params=None):
        if self.mock:
            return Result.success(default() if callable(default) else default)
        try:
            r=requests.get(self.base+path, params=params, timeout=self.settings.REQUEST_TIMEOUT)
            r.raise_for_status()
            return Result.success(r.json())
        except (requests.RequestException, ValueError) as exc:
            return Result.failure(f"Backend unavailable: {exc}")

    def _post(self, path, payload):
        if self.mock:
            return Result.success({"ok":True,"message":"Demo action recorded locally."})
        try:
            r=requests.post(self.base+path,json=payload,timeout=self.settings.REQUEST_TIMEOUT)
            r.raise_for_status()
            return Result.success(r.json() if r.content else {"ok":True})
        except (requests.RequestException, ValueError) as exc:
            return Result.failure(f"Request failed: {exc}")

    def health(self): return self._get("/health", lambda: {"status":"ok","service":"aether-mock"})
    def taxonomy(self): return self._get("/api/taxonomy", lambda: {"fault_classes":mock_data.FAULTS})
    def topology(self): return self._get("/api/topology", mock_data.store.topology)
    def telemetry_latest(self): return self._get("/api/telemetry/latest", lambda: {"links":mock_data.store.telemetry()})
    def telemetry_history(self, link_id, minutes=60):
        return self._get("/api/telemetry/history", lambda: {"link_id":link_id,"points":mock_data.store.telemetry(link_id,minutes)},
                         {"link_id":link_id,"minutes":minutes})
    def alerts(self):
        return self._get("/api/alerts", lambda: {"alerts":mock_data.store.alerts_data()})
    def predictions(self):
        return self._get("/api/predictions", lambda: {"predictions":mock_data.store.predictions()})
    def attention(self, link_id):
        if self.mock:
            return Result.success({"features":["bandwidth","latency","packet_loss","jitter"],
                "matrix":[[.2,.3,.4,.5,.6],[.1,.2,.8,.7,.6],[.1,.1,.2,.3,.2],[.2,.3,.2,.4,.5]]})
        return self._get(f"/api/attention/{link_id}", {})
    def query(self, question):
        if self.mock: return Result.success(mock_data.store.query(question))
        return self._post("/api/query", {"question":question})
    def acp(self, acp_id): return self._get(f"/api/acp/{acp_id}", {"id":acp_id,"note":"ACP detail unavailable"})
    def autonomy_state(self): return self._get("/api/autonomy/state", mock_data.store.autonomy)
    def set_mode(self, mode):
        if self.mock:
            mock_data.store.mode=mode
            return Result.success({"mode":mode})
        return self._post("/api/autonomy/mode", {"mode":mode})
    def recommendations(self):
        return self._get("/api/recommendations", lambda: {"recommendations":mock_data.store.recommendations})
    def recommendation_decision(self, item_id, decision):
        return self._post(f"/api/recommendations/{item_id}/decision", {"decision":decision})
    def feedback(self, item_id, label, comment=""):
        if self.mock: mock_data.store.feedback.append({"item_id":item_id,"label":label,"comment":comment})
        return self._post("/api/feedback", {"item_id":item_id,"label":label,"comment":comment})
    def audit(self): return self._get("/api/audit", lambda: {"entries":mock_data.store.audit()})
    def inject_fault(self, fault_type, link_id):
        if not self.mock: return Result.failure("Fault injection is available only in the local mock demo.")
        mock_data.store.fault={"type":fault_type,"link_id":link_id}
        mock_data.store.alerts=[]
        return Result.success({"injected":True,"type":fault_type,"link_id":link_id})
    def clear_fault(self):
        if self.mock:
            mock_data.store.fault=None
            mock_data.store.alerts=[]
        return Result.success({"cleared":True})
    def simulate_twin(self, scenario, link_id):
        return self._post("/api/twin/simulate", {"scenario":scenario,"link_id":link_id})
    def benchmark(self):
        return self._get("/api/benchmark", {"precision":.94,"recall":.89,"f1":.91,"false_alarm_rate":.04,
            "mean_time_to_detect_seconds":8.2,"mean_lead_time_minutes":18.5,"inference_latency_ms":145,
            "confusion_matrix":[[82,4],[7,61]],"baseline_f1":.78})
