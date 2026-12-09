import difflib
import os
import re
import subprocess
import threading
import time
import webbrowser
from urllib.parse import quote

from flask import Flask, Response, request, jsonify
from groq import Groq

app = Flask(__name__)
from flask_cors import CORS
CORS(app, resources={r"/api/*": {"origins": "*"}})
URL = "http://127.0.0.1:5000"

# Keep the key variable in this file, as requested.
# Do NOT commit a real API key to a public GitHub repository.
API_KEY = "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"
client = Groq(api_key=API_KEY) if API_KEY and API_KEY != "PASTE_NEW_GROQ_API_KEY_HERE" else None

MODELS = ["llama-3.1-8b-instant", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]
_good_model = [None]

SYSTEM_PROMPT = (
    "You are JARVIS, a calm, witty, highly intelligent British-style AI assistant created for Kushal Soni. "
    "Answer clearly in 1-3 short sentences made to be spoken aloud unless asked for details. "
    "Call him boss or Kushal occasionally, roughly once every five replies. "
    "No markdown, no lists, no emojis, no asterisks. "
    "Do not claim you can control system toggles beyond opening apps, searching, media search, and navigation."
)

APPS = {
    "youtube": {"name": "YouTube", "alias": ["you tube", "yt"], "pkg": ["com.google.android.youtube"], "web": "https://m.youtube.com"},
    "whatsapp": {"name": "WhatsApp", "alias": ["whats app", "whatsap"], "pkg": ["com.whatsapp"], "web": "https://wa.me/"},
    "whatsapp business": {"name": "WhatsApp Business", "alias": ["business whatsapp"], "pkg": ["com.whatsapp.w4b"]},
    "instagram": {"name": "Instagram", "alias": ["insta", "ig"], "pkg": ["com.instagram.android"], "web": "https://www.instagram.com"},
    "facebook": {"name": "Facebook", "alias": ["fb"], "pkg": ["com.facebook.katana"], "web": "https://m.facebook.com"},
    "messenger": {"name": "Messenger", "alias": ["facebook messenger"], "pkg": ["com.facebook.orca"]},
    "telegram": {"name": "Telegram", "alias": [], "pkg": ["org.telegram.messenger"], "web": "https://web.telegram.org"},
    "snapchat": {"name": "Snapchat", "alias": ["snap"], "pkg": ["com.snapchat.android"]},
    "twitter": {"name": "X", "alias": ["x", "tweet", "x app"], "pkg": ["com.twitter.android"], "web": "https://x.com"},
    "linkedin": {"name": "LinkedIn", "alias": ["linked in"], "pkg": ["com.linkedin.android"]},
    "reddit": {"name": "Reddit", "alias": [], "pkg": ["com.reddit.frontpage"]},
    "pinterest": {"name": "Pinterest", "alias": [], "pkg": ["com.pinterest"]},
    "discord": {"name": "Discord", "alias": [], "pkg": ["com.discord"]},
    "spotify": {"name": "Spotify", "alias": ["music"], "pkg": ["com.spotify.music"], "web": "https://open.spotify.com"},
    "netflix": {"name": "Netflix", "alias": [], "pkg": ["com.netflix.mediaclient"]},
    "prime video": {"name": "Prime Video", "alias": ["amazon prime", "prime"], "pkg": ["com.amazon.avod.thirdpartyclient"]},
    "hotstar": {"name": "Hotstar", "alias": ["jio hotstar", "jiohotstar", "disney hotstar"], "pkg": ["in.startv.hotstar"]},
    "jiocinema": {"name": "Jio Cinema", "alias": ["jio cinema"], "pkg": ["com.jio.media.ondemand"]},
    "zee5": {"name": "Zee5", "alias": ["zee 5"], "pkg": ["com.graymatrix.did"]},
    "mx player": {"name": "MX Player", "alias": ["mxplayer"], "pkg": ["com.mxtech.videoplayer.ad"]},
    "amazon": {"name": "Amazon", "alias": ["amazon shopping"], "pkg": ["com.amazon.mShop.android.shopping"], "web": "https://www.amazon.in"},
    "flipkart": {"name": "Flipkart", "alias": [], "pkg": ["com.flipkart.android"], "web": "https://www.flipkart.com"},
    "myntra": {"name": "Myntra", "alias": [], "pkg": ["com.myntra.android"]},
    "meesho": {"name": "Meesho", "alias": [], "pkg": ["com.meesho.supply"]},
    "zomato": {"name": "Zomato", "alias": [], "pkg": ["com.application.zomato"]},
    "swiggy": {"name": "Swiggy", "alias": [], "pkg": ["in.swiggy.android"]},
    "uber": {"name": "Uber", "alias": [], "pkg": ["com.ubercab"]},
    "ola": {"name": "Ola", "alias": [], "pkg": ["com.olacabs.customer"]},
    "paytm": {"name": "Paytm", "alias": ["pay tm"], "pkg": ["net.one97.paytm"]},
    "phonepe": {"name": "PhonePe", "alias": ["phone pe", "phone pay"], "pkg": ["com.phonepe.app"]},
    "google pay": {"name": "Google Pay", "alias": ["gpay", "g pay"], "pkg": ["com.google.android.apps.nbu.paisa.user"]},
    "jio": {"name": "MyJio", "alias": ["my jio", "myjio"], "pkg": ["com.jio.myjio"]},
    "airtel": {"name": "Airtel", "alias": ["my airtel"], "pkg": ["com.myairtelapp"]},
    "chrome": {"name": "Chrome", "alias": ["google chrome"], "pkg": ["com.android.chrome"], "web": "https://www.google.com"},
    "internet": {"name": "Samsung Internet", "alias": ["samsung internet", "browser"], "pkg": ["com.sec.android.app.sbrowser"]},
    "google": {"name": "Google", "alias": ["google app"], "pkg": ["com.google.android.googlequicksearchbox"], "web": "https://www.google.com"},
    "maps": {"name": "Maps", "alias": ["map", "google maps"], "pkg": ["com.google.android.apps.maps"], "web": "https://maps.google.com"},
    "gmail": {"name": "Gmail", "alias": ["mail", "email", "g mail"], "pkg": ["com.google.android.gm"], "web": "https://mail.google.com"},
    "drive": {"name": "Drive", "alias": ["google drive"], "pkg": ["com.google.android.apps.docs"]},
    "photos": {"name": "Photos", "alias": ["google photos"], "pkg": ["com.google.android.apps.photos"]},
    "meet": {"name": "Meet", "alias": ["google meet"], "pkg": ["com.google.android.apps.tachyon"]},
    "zoom": {"name": "Zoom", "alias": [], "pkg": ["us.zoom.videomeet"]},
    "translate": {"name": "Translate", "alias": ["google translate"], "pkg": ["com.google.android.apps.translate"]},
    "play store": {"name": "Play Store", "alias": ["playstore", "google play", "app store"], "pkg": ["com.android.vending"]},
    "calendar": {"name": "Calendar", "alias": ["google calendar"], "pkg": ["com.samsung.android.calendar", "com.google.android.calendar"]},
    "camera": {"name": "Camera", "alias": ["selfie"], "action": "android.media.action.STILL_IMAGE_CAMERA", "pkg": ["com.sec.android.app.camera"]},
    "gallery": {"name": "Gallery", "alias": ["pictures", "my photos"], "pkg": ["com.sec.android.gallery3d", "com.google.android.apps.photos"]},
    "calculator": {"name": "Calculator", "alias": ["calc"], "pkg": ["com.sec.android.app.popupcalculator", "com.google.android.calculator", "com.android.calculator2"]},
    "clock": {"name": "Clock", "alias": ["alarm", "timer", "stopwatch"], "pkg": ["com.sec.android.app.clockpackage", "com.google.android.deskclock"]},
    "phone": {"name": "Phone", "alias": ["dialer", "dial pad"], "action": "android.intent.action.DIAL", "pkg": ["com.samsung.android.dialer", "com.google.android.dialer"]},
    "contacts": {"name": "Contacts", "alias": ["contact"], "pkg": ["com.samsung.android.app.contacts", "com.google.android.contacts"]},
    "messages": {"name": "Messages", "alias": ["sms", "text messages", "message"], "pkg": ["com.samsung.android.messaging", "com.google.android.apps.messaging"]},
    "files": {"name": "My Files", "alias": ["my files", "file manager"], "pkg": ["com.sec.android.app.myfiles", "com.google.android.apps.nbu.files"]},
    "notes": {"name": "Notes", "alias": ["samsung notes", "keep", "google keep"], "pkg": ["com.samsung.android.app.notes", "com.google.android.keep"]},
    "canva": {"name": "Canva", "alias": [], "pkg": ["com.canva.editor"]},
    "truecaller": {"name": "Truecaller", "alias": ["true caller"], "pkg": ["com.truecaller"]},
    "settings": {"name": "Settings", "alias": ["setting"], "action": "android.settings.SETTINGS"},
    "wifi": {"name": "Wi-Fi settings", "alias": ["wi-fi", "wi fi", "wifi settings"], "action": "android.settings.WIFI_SETTINGS"},
    "bluetooth": {"name": "Bluetooth settings", "alias": ["bluetooth settings"], "action": "android.settings.BLUETOOTH_SETTINGS"},
    "display": {"name": "Display settings", "alias": ["brightness", "display settings"], "action": "android.settings.DISPLAY_SETTINGS"},
    "sound": {"name": "Sound settings", "alias": ["volume", "sound settings"], "action": "android.settings.SOUND_SETTINGS"},
    "location": {"name": "Location settings", "alias": ["gps", "location settings"], "action": "android.settings.LOCATION_SOURCE_SETTINGS"},
    "airplane mode": {"name": "Airplane mode", "alias": ["airplane", "flight mode"], "action": "android.settings.AIRPLANE_MODE_SETTINGS"},
    "battery": {"name": "Battery", "alias": ["battery settings", "battery usage"], "action": "android.intent.action.POWER_USAGE_SUMMARY"},
    "storage": {"name": "Storage", "alias": ["storage settings"], "action": "android.settings.INTERNAL_STORAGE_SETTINGS"},
}


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


ALIAS = {}
for _key, _info in APPS.items():
    for _a in [_key, _info.get("name", _key)] + _info.get("alias", []):
        ALIAS[_norm(_a)] = _key


def find_app(query):
    q = _norm(query)
    if not q:
        return None
    if q in ALIAS:
        return ALIAS[q]
    for a, k in sorted(ALIAS.items(), key=lambda x: -len(x[0])):
        if re.search(r"\b" + re.escape(a) + r"\b", q):
            return k
    m = difflib.get_close_matches(q, list(ALIAS), n=1, cutoff=0.72)
    return ALIAS[m[0]] if m else None


def build_intent_url(pkg=None, action=None, uri=None, fallback_web=None):
    parts = ["intent:"]
    if uri:
        parts.append(uri)
    parts.append("#Intent;")
    if action:
        parts.append(f"action={action};")
    else:
        parts.append("action=android.intent.action.MAIN;")
        parts.append("category=android.intent.category.LAUNCHER;")
    if pkg:
        parts.append(f"package={pkg};")
    if fallback_web:
        parts.append(f"S.browser_fallback_url={quote(fallback_web, safe='')};")
    parts.append("end")
    return "".join(parts)


def _am(*args):
    # A hosted backend cannot control the user's Android device.
    return False


def _web(url):
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def launch_key(key):
    info = APPS[key]
    if info.get("action") and _am("-a", info["action"]):
        return True
    for pkg in info.get("pkg", []):
        if _am("-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", pkg):
            return True
    if info.get("web") and _web(info["web"]):
        return True
    return False


def view_uri(uri, pkg=None, web=None):
    args = ["-a", "android.intent.action.VIEW", "-d", uri]
    if pkg and _am(*args, "-p", pkg):
        return True
    if _am(*args):
        return True
    return _web(web or uri)


MANIFEST = {
    "name": "JARVIS",
    "short_name": "JARVIS",
    "start_url": "/",
    "display": "fullscreen",
    "orientation": "portrait",
    "background_color": "#02060d",
    "theme_color": "#02060d",
    "icons": [],
}

@app.route("/api/status")
def status():
    return jsonify({"ok": bool(client), "model": _good_model[0] or MODELS[0]})


@app.route("/api/action", methods=["POST"])
def do_action():
    data = request.get_json(silent=True) or {}
    kind = data.get("type")
    arg = str(data.get("arg") or "").strip()[:200]

    if kind == "open":
        key = find_app(arg)
        if key:
            info = APPS[key]
            ok = launch_key(key)
            pkg = info["pkg"][0] if info.get("pkg") else None
            web = info.get("web")
            return jsonify({
                "ok": ok,
                "found": True,
                "name": info.get("name", key),
                "intent": build_intent_url(pkg=pkg, action=info.get("action"), fallback_web=web),
                "web": web,
            })

        # Fallback: try launching any custom package name or search Google Play / web
        pkg_guess = arg.lower().replace(" ", "")
        if "." in pkg_guess:
            ok = _am("-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", pkg_guess)
            return jsonify({
                "ok": ok,
                "found": True,
                "name": arg,
                "intent": build_intent_url(pkg=pkg_guess),
            })

        play_url = "https://play.google.com/store/search?q=" + quote(arg) + "&c=apps"
        return jsonify({
            "ok": False,
            "found": False,
            "intent": build_intent_url(pkg="com.android.vending", uri=f"market://search?q={quote(arg)}", fallback_web=play_url),
            "web": play_url,
        })

    if kind == "spotify_play":
        web = "https://open.spotify.com/search/" + quote(arg)
        uri = "spotify:search:" + quote(arg)
        ok = view_uri(uri, "com.spotify.music", web)
        return jsonify({
            "ok": ok,
            "intent": build_intent_url(pkg="com.spotify.music", uri=uri, fallback_web=web),
            "web": web,
        })

    if kind == "youtube_search":
        web = "https://m.youtube.com/results?search_query=" + quote(arg)
        ok = view_uri(web, "com.google.android.youtube", web)
        return jsonify({
            "ok": ok,
            "intent": build_intent_url(pkg="com.google.android.youtube", uri=web, fallback_web=web),
            "web": web,
        })

    if kind == "google_search":
        web = "https://www.google.com/search?q=" + quote(arg)
        ok = view_uri(web, None, web)
        return jsonify({"ok": ok, "web": web})

    if kind == "navigate":
        web = "https://www.google.com/maps/dir/?api=1&destination=" + quote(arg)
        uri = "google.navigation:q=" + quote(arg)
        ok = view_uri(uri, "com.google.android.apps.maps", web)
        return jsonify({
            "ok": ok,
            "intent": build_intent_url(pkg="com.google.android.apps.maps", uri=uri, fallback_web=web),
            "web": web,
        })

    if kind == "call":
        digits = re.sub(r"[^0-9+]", "", arg)
        if len(digits) < 5:
            return jsonify({"ok": False})
        ok = _am("-a", "android.intent.action.DIAL", "-d", "tel:" + digits)
        return jsonify({"ok": ok, "intent": f"tel:{digits}", "web": f"tel:{digits}"})

    return jsonify({"ok": False}), 400


def complete(messages):
    order = MODELS
    if _good_model[0]:
        order = [_good_model[0]] + [m for m in MODELS if m != _good_model[0]]
    last = None
    for model in order:
        try:
            kwargs = {}
            if model.startswith("openai/gpt-oss"):
                kwargs["extra_body"] = {"reasoning_effort": "low"}
            r = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}, *messages],
                max_tokens=220,
                temperature=0.6,
                **kwargs,
            )
            _good_model[0] = model
            return r.choices[0].message.content or "Done."
        except Exception as e:
            last = e
            app.logger.warning("Model %s failed: %s", model, e)
    raise last


@app.route("/api/chat", methods=["POST"])
def chat():
    if not client:
        return jsonify({"error": "Add a valid Groq API key."}), 503

    data = request.get_json(silent=True) or {}
    raw_messages = data.get("messages", [])
    if not isinstance(raw_messages, list):
        return jsonify({"error": "Messages must be a list."}), 400

    messages = []
    for message in raw_messages[-6:]:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = content.strip()
        if content:
            messages.append({"role": role, "content": content[:4000]})

    if not messages or messages[-1]["role"] != "user":
        return jsonify({"error": "Invalid message."}), 400

    try:
        return jsonify({"answer": complete(messages)})
    except Exception:
        app.logger.exception("Groq API request failed")
        return jsonify({"error": "Groq API request failed."}), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")), debug=False, threaded=True)
