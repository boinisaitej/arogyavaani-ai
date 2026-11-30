"""
ArogyaVaani AI - No-API-Key Startup & Multi-Page Verification Script
Tests every page on port 3000 and full consultation workflows without any .env or API keys.
"""
import sys
import httpx

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"
PAGES = ["/", "/consult", "/summary", "/navigation", "/history", "/awareness", "/settings", "/status"]


def main():
    with httpx.Client(timeout=15.0) as client:
        for path in PAGES:
            r = client.get(f"{BASE_URL}{path}")
            assert r.status_code == 200, f"GET {path} failed with {r.status_code}"
            assert "ArogyaVaani" in r.text, f"GET {path} did not serve ArogyaVaani app"
        print(f"OK: All {len(PAGES)} frontend pages served HTTP 200 at {BASE_URL}")

        cfg = client.get(f"{BASE_URL}/api/config/status").json()
        assert cfg["mode"] in ("demo", "browser_assisted", "full_ai"), f"Unexpected mode: {cfg['mode']}"
        assert cfg["services"]["knowledge_base"]["documents"] >= 10
        assert cfg["services"]["mcp"]["configured"] is True
        print(f"OK: /api/config/status verified (mode={cfg['mode']}, >= 10 curated KB docs, MCP active)")

        # End-to-end consultation + correction + summary + PDF + cleanup
        created = client.post(f"{BASE_URL}/api/consultations", json={"language": "te", "is_demo": True}).json()
        cid = created["consultation"]["id"]
        client.post(f"{BASE_URL}/api/consultations/{cid}/message", json={"content": "avunu, agree"})
        client.post(f"{BASE_URL}/api/consultations/{cid}/message", json={"content": "naa kosame, 42 years"})
        sym = client.post(
            f"{BASE_URL}/api/consultations/{cid}/message",
            json={"content": "Morning nunchi headache undi, konchem kallu tirugutunnayi."},
        ).json()
        assert len(sym["consultation"]["symptoms"]) >= 2

        corr = client.post(
            f"{BASE_URL}/api/consultations/{cid}/correct",
            json={"field": "onset", "corrected_value": "yesterday evening"},
        ).json()
        assert corr["consultation"]["symptoms"][0]["onset"] == "yesterday evening"

        pdf = client.get(f"{BASE_URL}/api/consultations/{cid}/summary/pdf")
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

        deleted = client.delete(f"{BASE_URL}/api/consultations/{cid}").json()
        assert deleted["deleted"] is True
        print("OK: Full consultation, correction, PDF, and delete cycle verified")


if __name__ == "__main__":
    main()
