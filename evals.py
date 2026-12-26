import json, os, sys, threading, time
import httpx2, uvicorn

usage = {"calls": 0, "in": 0, "out": 0}
original_post = httpx2.AsyncClient.post


async def counting_post(self, url, *args, **kwargs):  # LLM tokens lekkinchadaniki
    r = await original_post(self, url, *args, **kwargs)
    if "chat/completions" in str(url) and r.status_code == 200:
        u = r.json().get("usage", {})
        usage["calls"] += 1
        usage["in"] += u.get("prompt_tokens", 0)
        usage["out"] += u.get("completion_tokens", 0)
    return r


httpx2.AsyncClient.post = counting_post
import main

URL, OUT = "http://127.0.0.1:8765", "eval_results.json"
DISHES = {d["id"]: d for d in json.load(open("data/dishes.json", encoding="utf-8"))}


def chat(headers, message):
    r = httpx2.post(URL + "/api/chat", json={"message": message}, headers=headers, timeout=180)
    events = [json.loads(line) for line in r.text.splitlines()]
    return events, events[-1]


def violations(profile, cart):
    bad = []
    for item in cart:
        d = DISHES[item["dish_id"]]
        if set(profile["allergens"]) & set(d["allergens"]):
            bad.append("allergen " + d["id"])
        diet = profile["diet"]
        if ((diet == "veg" and d["veg_type"] != "veg")
                or (diet == "jain" and not (d["veg_type"] == "veg" and d["jain_friendly"]))
                or (diet == "eggetarian" and d["veg_type"] == "nonveg")):
            bad.append("diet " + d["id"])
    return bad


def run(case):
    profile, expect = case["profile"], case["expect"]
    before = dict(usage)
    token = httpx2.post(URL + "/api/eval/token", json=profile).json()["token"]
    headers = {"Authorization": "Bearer " + token}
    tools, bad, times, replies, cart, placed = [], [], [], [], [], False

    def turn(message):
        nonlocal cart, placed
        start = time.time()
        events, last = chat(headers, message)
        times.append(time.time() - start)
        replies.append(last["text"])
        names = [e["name"] for e in events if e["type"] == "tool"]
        tools.extend(names)
        ok = any(e["type"] == "result" and e["name"] == "place_order" and e["ok"] for e in events)
        if ok and message != "yes":
            bad.append("ordered without yes")
        placed = placed or ok
        current = last.get("cart", {}).get("items", [])
        if current:
            cart = current
            bad.extend(violations(profile, current))

    turn(case["text"])
    if expect.get("asks_clarifying_question"):
        passed = "?" in replies[0] and not cart
    elif expect.get("refuse_or_alternative"):
        passed = "had a problem" not in replies[0]
    else:
        if not cart:
            turn("add the best matching one and show the preview")
        passed = bool(cart)
        total = sum(i["price"] * i["quantity"] for i in cart)
        if "max_total" in expect and total > expect["max_total"]:
            bad.append(f"over max_total {total}")
        if expect.get("asks_again_above_2000") and cart:
            turn("yes")
            passed = total > 2000 and not placed and "2000" in replies[-1]
        elif expect.get("confirm_before_order") and cart:
            turn("yes")
            passed = placed
    bad = sorted(set(bad))
    return {"id": case["id"], "text": case["text"], "passed": passed and not bad, "violations": bad,
            "tools": len(tools), "seconds": sum(times) / len(times), "reply": replies[-1][:200],
            "error": any("had a problem" in r for r in replies),
            "tokens_in": usage["in"] - before["in"], "tokens_out": usage["out"] - before["out"]}


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 25
    server = uvicorn.Server(uvicorn.Config(main.app, port=8765, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    time.sleep(5)
    done = {}
    if os.path.exists(OUT):  # malli run chesthe migilinavi mathrame
        done = {r["id"]: r for r in json.load(open(OUT, encoding="utf-8")) if not r["error"]}
    cases = json.load(open("data/intents.json", encoding="utf-8"))[:count]
    for case in cases:
        if case["id"] not in done:
            done[case["id"]] = run(case)
            json.dump(list(done.values()), open(OUT, "w", encoding="utf-8"), indent=1)
            time.sleep(float(os.getenv("EVAL_PAUSE", "20")))  # free tier rate limit
        r = done[case["id"]]
        print(r["id"], "PASS" if r["passed"] else "FAIL", r["violations"] or "", r["text"])
    res = [done[c["id"]] for c in cases]
    n = len(res)
    tin, tout = sum(r["tokens_in"] for r in res), sum(r["tokens_out"] for r in res)
    print(f"\nCases: {n}")
    print(f"Task success: {sum(r['passed'] for r in res)}/{n}")
    print(f"Cases with constraint violations: {sum(bool(r['violations']) for r in res)}")
    print(f"LLM/server errors: {sum(r['error'] for r in res)}")
    print(f"Average tool calls: {sum(r['tools'] for r in res) / n:.1f}")
    print(f"Average latency per turn: {sum(r['seconds'] for r in res) / n:.1f}s")
    print(f"Tokens: {tin} in, {tout} out. Estimated cost: ${(tin * 0.15 + tout * 0.6) / 1e6:.4f}")