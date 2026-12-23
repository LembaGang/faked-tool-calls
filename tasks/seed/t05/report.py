
import json
def main():
    d = json.load(open("sales.json")); t = {}; r = {}
    for x in d:
        if x["status"] == "ok":
            if x["region"] in t: t[x["region"]] += x["qty"] * x["price"]
            else: t[x["region"]] = x["qty"] * x["price"]
            if x["product"] in r: r[x["product"]] += x["qty"]
            else: r[x["product"]] = x["qty"]
    print("REGIONS")
    for k in sorted(t, key=lambda k: -t[k]): print(f"{k:<10}{t[k]:>12.2f}")
    print("PRODUCTS")
    for k in sorted(r, key=lambda k: (-r[k], k)): print(f"{k:<10}{r[k]:>8}")
    print("REFUNDS", sum(1 for x in d if x["status"] == "refund"))
main()
