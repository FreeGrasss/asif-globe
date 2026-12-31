"""Which voices of Mistral can we use, and how do they read our forecast? By hand ("Voices (by hand)"), with the key in
the secret MISTRAL_API_KEY. The key is never printed. Danny, 31 December 2026: "See what we can get for free"."""
import base64, json, os, re, sys, time, urllib.error, urllib.request

BASE = "https://api.mistral.ai/v1/"
TEXT = ("This was the weather of the Arctic in the past day. It was coldest in Anadyr, in the far east of Siberia: minus thirty-six degrees. "
        "The storm over the Bering Sea is past its best. It still brings wind between ninety and one hundred and ten kilometres an hour. "
        "And what does all this do to the ice? Look at Hudson Bay. It is minus eleven degrees there, and the water is as cold as sea water can get. "
        "So the sea freezes over. Along the Laptev coast, the wind pushes the ice away from the land: twenty to forty kilometres by Sunday.")


def ask(path, body=None):
    q = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": "Bearer " + os.environ["MISTRAL_API_KEY"].strip(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(q, timeout=120) as r:
            limits = {k: v for k, v in r.headers.items() if "limit" in k.lower() or "remaining" in k.lower()}
            return json.load(r), limits
    except urllib.error.HTTPError as e:
        print("no:", path, e.code, e.read()[:400].decode("utf8", "replace")); return None, {}


def main():
    if not os.environ.get("MISTRAL_API_KEY", "").strip(): sys.exit("there is no key: the secret MISTRAL_API_KEY is empty")
    m, _ = ask("models")
    speak = sorted(x["id"] for x in (m or {}).get("data", []) if "tts" in x["id"].lower()); print("models that speak:", speak)
    v, _ = ask("audio/voices?limit=100&type=all")
    if not v: v, _ = ask("audio/voices?limit=100")
    V = (v or {}).get("items") or (v or {}).get("data") or []; print(len(V), "voices")
    for x in V: print("  ", {k: x.get(k) for k in ("name", "slug", "id", "gender", "age", "languages", "tags")})
    if not speak or not V: return
    new = [s for s in speak if "latest" in s] or speak; model = new[-1]; print("reads with", model)
    english = [x for x in V if any(str(l).lower().startswith("en") for l in x.get("languages") or [])]
    calm = [x for x in english if re.search("neutral|calm|confident|narrat|warm|friendly", (str(x.get("name")) + str(x.get("slug")) + str(x.get("tags"))).lower())] or english
    for x in calm[:8]:
        t = time.time(); a, lim = ask("audio/speech", {"model": model, "input": TEXT, "voice_id": x.get("id"), "response_format": "mp3"})
        if a and a.get("audio_data"):
            name = "mistral-" + re.sub("[^a-z0-9]+", "-", str(x.get("slug") or x.get("name")).lower()).strip("-") + ".mp3"
            open(name, "wb").write(base64.b64decode(a["audio_data"])); print("made", name, round(time.time() - t, 1), "s", a.get("usage"), lim)
        time.sleep(3)


main()
