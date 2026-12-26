"""Time-weighted uptime and recovery window accounting."""

def analyze(data):
    samples=sorted(data["samples"],key=lambda r:r["time"])
    total=available=0; recovery=[]
    down=None
    for i,row in enumerate(samples):
        if not row["available"] and down is None: down=row["time"]
        elif row["available"] and down is not None:
            recovery.append(row["time"]-down); down=None
        if i+1<len(samples):
            delta=samples[i+1]["time"]-row["time"]
            total+=delta
            if row["available"]: available+=delta
    return {"elapsed_observed_seconds":total,"available_seconds":available,
            "availability":available/total if total else None,"recovery_seconds":recovery,
            "open_outage":down}
