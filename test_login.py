import http.cookiejar
import os
import ssl
import urllib.parse
import urllib.request


def load_env(path=".env"):
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def main():
    env = load_env(os.path.join(os.path.dirname(__file__), ".env"))
    base_url = "https://10.231.77.228"
    login_url = f"{base_url}/23.9.20.83ddf14/nc2/services/login"

    username = env.get("SCADA_USERNAME", "")
    password = env.get("SCADA_PASSWORD", "")
    if not username or not password:
        print("HATA: .env içinde SCADA_USERNAME veya SCADA_PASSWORD eksik.")
        return

    ctx = ssl._create_unverified_context()
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(cj),
    )

    for conn_type in ("basic", "secure"):
        payload = urllib.parse.urlencode(
            {
                "connection": conn_type,
                "client": "nc2",
                "userName": username,
                "pw": password,
                "language": "en",
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            login_url,
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Mozilla/5.0",
                "Referer": env.get("SCADA_URL", base_url),
            },
        )
        print(f"--- Deneme: connection={conn_type} ---")
        try:
            with opener.open(req, timeout=15) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                print("HTTP:", resp.status, resp.reason)
                print("Final URL:", resp.geturl())
                print("Cookies:", [(c.name, c.domain, c.path) for c in cj])
                print("Body (ilk 800 karakter):")
                print(body[:800])
                if "JSESSIONID" in [c.name for c in cj] or "ok" in body.lower():
                    break
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            print("HTTP ERROR:", e.code, e.reason)
            print("Error body (ilk 500 karakter):")
            print(err_body[:500])
        except Exception as e:
            print("ERROR:", type(e).__name__, e)


if __name__ == "__main__":
    main()
