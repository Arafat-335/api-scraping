import asyncio
from playwright.async_api import async_playwright


async def sniff_apis(target_url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--window-size=1920,1080",
            ],
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
        )

        page = await context.new_page()

        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        api_endpoints = set()

        def attach_request_listener(target_obj):
            try:
                target_obj.on(
                    "request",
                    lambda req: (
                        api_endpoints.add((req.method, req.url))
                        if req.resource_type in ["fetch", "xhr", "websocket"]
                        else None
                    ),
                )
            except:
                pass

        attach_request_listener(page)
        page.on("frame_attached", lambda frame: attach_request_listener(frame))
        page.on("websocket", lambda ws: print(f"\n[🔗 WebSocket Opened]: {ws.url}\n"))

        print(f"\n[*] Connecting to: {target_url} ...")
        try:
            await page.goto(target_url, timeout=60000, wait_until="domcontentloaded")

            print("\n" + "=" * 60)
            print(" [!] ব্রাউজার ওপেন হয়েছে!")
            print(
                " [!] এখন ব্রাউজারে গিয়ে আপনার কাঙ্ক্ষিত গেমটিতে (যেমন Aviator) ক্লিক করে গেমটি চালু করুন।"
            )
            print(
                " [!] গেম চালু হওয়ার পর টার্মিনালে এসে [ENTER] চাপুন যাতে ট্রাফিক সেভ হতে পারে..."
            )
            print("=" * 60 + "\n")

            # ইউজারের এন্টার দেওয়ার জন্য অপেক্ষা করা
            await asyncio.to_thread(
                input, "Press ENTER here after the game is fully loaded and running..."
            )

        except Exception as e:
            print(f"[!] Error: {e}")

        await browser.close()

        print(f"\n[+] Total {len(api_endpoints)} API/WebSocket endpoints captured:\n")
        print("=" * 100)
        for method, url in sorted(api_endpoints):
            print(f"[{method}] {url}")
        print("=" * 100)


if __name__ == "__main__":
    user_url = input("Enter target website URL: ").strip()
    if user_url:
        if not user_url.startswith("http://") and not user_url.startswith("https://"):
            user_url = "https://" + user_url
        asyncio.run(sniff_apis(user_url))
    else:
        print("[!] No URL provided. Exiting.")
