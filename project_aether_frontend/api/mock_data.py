"""Deterministic-shaped, realistic local demo data. No network calls are made."""
from datetime import datetime, timedelta, timezone
import math, random, time

NODES = [
    {"id":"pe1","label":"PE-1","role":"PE"}, {"id":"p1","label":"P-1","role":"P"},
    {"id":"pe2","label":"PE-2","role":"PE"}, {"id":"ce-branch1","label":"CE-BRANCH1","role":"CE"},
    {"id":"ce-branch2","label":"CE-BRANCH2","role":"CE"}, {"id":"ce-hub","label":"CE-HUB","role":"CE"},
    {"id":"ce-dc","label":"CE-DC","role":"CE"}
]
LINKS = [
    ("pe1-p1","pe1","p1"),("p1-pe2","p1","pe2"),("pe1-ce-branch1","pe1","ce-branch1"),
    ("pe1-ce-branch2","pe1","ce-branch2"),("pe2-ce-hub","pe2","ce-hub"),("pe2-ce-dc","pe2","ce-dc")
]
FAULTS = ["latency_spike","packet_loss","congestion","jitter_storm","link_flap","device_failure"]

class MockStore:
    def __init__(self):
        self.started = time.time()
        self.fault = None
        self.alerts = []
        self.mode = "RECOMMEND_ONLY"
        self.feedback = []
        self.recommendations = []
        self.executed = []
        self._last_alert = 0

    def age(self):
        return time.time() - self.started

    def telemetry(self, link_id="pe1-p1", minutes=60):
        now = datetime.now(timezone.utc)
        count = max(12, min(90, int(minutes * 1.5)))
        seed = sum(map(ord, link_id))
        rng = random.Random(seed + int(self.age()))
        rows=[]
        for i in range(count):
            t = now - timedelta(seconds=(count-i)*max(1, minutes*60/count))
            phase = i / 8
            bw = 420 + 35*math.sin(phase) + rng.uniform(-12,12)
            latency = 18 + 3*math.sin(phase/2) + rng.uniform(-1.5,1.5)
            loss = max(0, 0.15 + rng.uniform(-0.1,0.15))
            jitter = 2.5 + rng.uniform(-0.7,0.7)
            if self.fault and self.fault.get("link_id") == link_id:
                kind=self.fault["type"]
                if kind in ("latency_spike","device_failure"): latency += 48
                if kind in ("packet_loss","link_flap","device_failure"): loss += 4.2
                if kind in ("congestion","device_failure"): bw *= .42
                if kind in ("jitter_storm","link_flap"): jitter += 18
            rows.append({"timestamp":t.isoformat(),"bandwidth_mbps":round(bw,2),"latency_ms":round(latency,2),
                         "packet_loss_pct":round(loss,2),"jitter_ms":round(jitter,2)})
        return rows

    def topology(self):
        links=[]
        for lid,a,b in LINKS:
            bad=bool(self.fault and self.fault["link_id"]==lid)
            links.append({"id":lid,"source":a,"target":b,"health":"critical" if bad else "healthy",
                          "utilization_pct":82 if bad else 45 + (sum(map(ord,lid))%35),
                          "rerouted":False,"qos_throttled":False})
        return {"nodes":NODES,"links":links}

    def predictions(self):
        out=[]
        for lid,_,_ in LINKS:
            bad=bool(self.fault and self.fault["link_id"]==lid)
            out.append({"link_id":lid,"anomaly_score":.91 if bad else .12,"fault_class":self.fault["type"] if bad else "normal",
                "confidence":.94 if bad else .88,"ttf_seconds":245 if bad else 7200,
                "p15":.87 if bad else .08,"p30":.96 if bad else .14,"risk_level":"critical" if bad else "low",
                "history":[.08,.1,.09,.13,.11,.18,.22] if bad else [.06,.07,.08,.07,.09,.08,.08]})
        return out

    def alerts_data(self):
        if self.fault and time.time()-self._last_alert > 1:
            lid=self.fault["link_id"]
            if not any(a["link_id"]==lid for a in self.alerts):
                self.alerts.insert(0,{"id":"ACP-DEMO-001","timestamp":datetime.now(timezone.utc).isoformat(),
                    "link_id":lid,"anomaly_type":self.fault["type"],"severity":"HIGH","anomaly_score":.91,"status":"OPEN"})
                self._last_alert=time.time()
        return self.alerts

    def autonomy(self):
        bad=bool(self.fault)
        return {"mode":self.mode,"corroborator_verdict":"SAFETY_TRIP" if bad else "AGREE",
                "safety_trip":bad,"reason":"Independent evidence disagrees during injected fault." if bad else "Predictive and corroborator signals agree.",
                "policy":"RECOMMEND_ONLY during uncertain or safety-trip conditions."}

    def audit(self):
        return [{"timestamp":datetime.now(timezone.utc).isoformat(),"actor":"aether-demo","action":"MODEL_CHECK",
                 "hash":"9f2a7c1e…b40d","signature":"DEMO-ED25519-SIGNATURE","verified":True},
                {"timestamp":(datetime.now(timezone.utc)-timedelta(minutes=4)).isoformat(),"actor":"operator",
                 "action":"MODE_SET","hash":"3c1d8a90…11ae","signature":"DEMO-ED25519-SIGNATURE","verified":True}]

    def query(self, question):
        link = next((x[0] for x in LINKS if x[0] in question), "selected link")
        if self.fault:
            answer=f"Demo analysis: {self.fault['type'].replace('_',' ')} is affecting {self.fault['link_id']}. Latency, loss or jitter has moved outside its baseline. Keep the system in recommendation-only mode, inspect the affected path, and verify the underlying telemetry before taking action."
        else:
            answer=f"No active injected fault is present. The current telemetry for {link} is within the simulated baseline. Continue monitoring latency, packet loss, jitter and utilization; this is demo data, not a live network diagnosis."
        return {"answer":answer,"sources":["Latest telemetry window","Per-link prediction summary","Local mock topology"],"acp_id":"ACP-DEMO-001","confidence_note":"Simulated response generated from local demo state."}

store=MockStore()
