"""Rebuild simple period returns from equity observations and audit claimed performance metrics."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone


def dec(value, field, *, minimum=None, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{field}: expected decimal")
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field}: expected finite decimal") from None
    if not n.is_finite():
        raise ValueError(f"{field}: expected finite decimal")
    if minimum is not None and (n <= minimum if strict else n < minimum):
        raise ValueError(f"{field}: out of range")
    return n


def ts(value):
    try:
        d = datetime.fromisoformat(value[:-1] + "+00:00" if isinstance(value, str) and value.endswith("Z") else value)
        if d.tzinfo is None or d.utcoffset() is None:
            raise ValueError
        return d.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise ValueError("timestamp must be ISO-8601 with explicit timezone") from None


def side(value):
    if value not in ("BUY", "SELL"):
        raise ValueError("side must be BUY or SELL")
    return 1 if value == "BUY" else -1


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: expected nonempty string")
    return value

from statistics import stdev
from math import sqrt

def analyze(payload):
    initial=dec(payload["initial_equity"],"initial_equity",minimum=0,strict=True)
    ppy=dec(payload["periods_per_year"],"periods_per_year",minimum=0,strict=True)
    tolerance=dec(payload.get("return_tolerance","0.000001"),"return_tolerance",minimum=0)
    previous=initial;wealth=initial;peak=initial;drawdown=Decimal(0);last=None;rows=[];rets=[]
    for row in payload["periods"]:
        stamp=ts(row["timestamp"])
        if last is not None and stamp<=last:raise ValueError("period timestamps must be strictly increasing")
        last=stamp
        end=dec(row["equity"],"equity",minimum=0,strict=True)
        flow=dec(row.get("end_flow",0),"end_flow")
        before_flow=end-flow
        if before_flow<=0: raise ValueError("nonpositive equity before flow")
        r=before_flow/previous-1
        declared=dec(row["reported_return"],"reported_return") if "reported_return" in row else None
        rows.append({"timestamp":stamp.isoformat(),"recomputed_return":r,"reported":declared,
                     "mismatch":declared is not None and abs(declared-r)>tolerance})
        rets.append(r)
        wealth*=1+r;peak=max(peak,wealth);drawdown=max(drawdown,1-wealth/peak)
        previous=end
    if not rets: raise ValueError("at least one period required")
    volatility=stdev(rets)*ppy.sqrt() if len(rets)>1 else None
    years=Decimal(len(rets))/ppy
    total=wealth/initial-1
    annualized=(wealth/initial)**(1/years)-1
    if not annualized.is_finite(): raise ValueError("annualization overflow")
    metrics={"total_return":total,"annualized_geometric_return":annualized,
             "annualized_volatility":volatility,"max_drawdown":drawdown}
    claims={}
    for key,val in payload.get("claimed_metrics",{}).items():
        if key not in metrics:raise ValueError(f"unknown metric: {key}")
        claim=dec(val,key)
        actual=metrics[key]
        claims[key]={"claimed":claim,"actual":actual,"status":"NOT_AVAILABLE" if actual is None else "MATCH" if abs(claim-actual)<=tolerance else "MISMATCH"}
    return {"periods":rows,"metrics":metrics,"claims":claims,
            "period_return_mismatches":sum(r["mismatch"] for r in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to a JSON input file")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as f:
            payload = json.load(f, parse_float=Decimal)
        print(json.dumps(analyze(payload), indent=2, default=str, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
