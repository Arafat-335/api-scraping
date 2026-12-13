import asyncio
from playwright.async_api import async_playwright


async def sniff_apis(target_url: str):
    async with async_playwright() as p:
        # ১. ব্রাউজার স্টার্ট করার সময় কিছু সিকিউরিটি ফ্ল্যাগ অফ করা (যা দিয়ে বট চেনা যায়)
        browser = await p.chromium.launch(
            headless=False,  # ব্যাকগ্রাউন্ডের বদলে ব্রাউজার চোখের সামনে ওপেন হবে (বট ডিটেকশন কমায়)
            args=[
                "--disable-blink-features=AutomationControlled",  # webdriver ফ্ল্যাগ হাইড করে
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-infobars",
                "--window-size=1920,1080",
            ],
        )

        # ২. রিয়াল ব্রাউজারের মতো রিয়েলিস্টিক কনটেক্সট তৈরি
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=1,
            is_mobile=False,
            has_touch=False,
            locale="en-US",
            timezone_id="America/New_York",
        )

        page = await context.new_page()

        # ৩. জাভাস্ক্রিপ্ট দিয়ে webdriver প্রপার্টি রিমুভ করা (সবচেয়ে গুরুত্বপূর্ণ অ্যান্টি-বট বাইপাস)
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            // অতিরিক্ত ব্রাউজার হিউম্যান এমুলেশন
            window.navigator.chrome = {
                runtime: {},
            };
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
        """)

        api_endpoints = set()

        # নেটওয়ার্ক রিকোয়েস্ট ইন্টারসেপ্ট করার লজিক
        def handle_request(request):
            if request.resource_type in ["fetch", "xhr"]:
                api_endpoints.add((request.method, request.url))

        page.on("request", handle_request)

        print(f"\n[*] Bypassing security & connecting to: {target_url} ...")
        try:
            # হিউম্যান বিহেভিওরের মতো রেন্ডার হওয়ার জন্য একটু বেশি সময় দেওয়া
            await page.goto(target_url, timeout=60000, wait_until="domcontentloaded")

            # রেন্ডারিং এবং এপিআই কল ট্রিগার হওয়ার জন্য র‍্যান্ডম মাউস মুভমেন্ট বা স্ক্রোল এমুলেট করা
            await page.mouse.move(100, 200)
            await page.evaluate("window.scrollBy(0, 500);")
            await asyncio.sleep(4)  # ডেটা লোড হওয়ার জন্য ৪ সেকেন্ড অপেক্ষা

            await page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
            await asyncio.sleep(3)

        except Exception as e:
            print(f"[!] Error loading page: {e}")

        await browser.close()

        # ফলাফল প্রিন্ট করা
        print(f"\n[+] Successfully Found {len(api_endpoints)} API endpoints:\n")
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
