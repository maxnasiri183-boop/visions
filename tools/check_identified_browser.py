"""Exercise the playable two-face fixture from check_identity_first.py --serve."""

import argparse
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def exercise(browser, base, width, output):
    page = browser.new_page(
        viewport={"width": width, "height": 900 if width > 500 else 844}
    )
    requests = []
    page.on("request", lambda req: requests.append(urlsplit(req.url).path))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    root = "/api/operator/identified"
    people = page.request.get(base + root + "/people").json()["items"]
    assert [(p["person"], p["appearances"]) for p in people] == [("known", 5)]
    visits = page.request.get(
        base + root + "/appearances?person=known&camera=A"
    ).json()["items"]
    visit = visits[-1]["id"]
    detail = page.request.get(f"{base}{root}/appearances/{visit}").json()
    detection = detail["evidence"]["detection_id"]
    assert (detection, detail["version"], detail["reference_id"]) == (
        "o1-17-10",
        1,
        "known",
    )
    assert (
        page.request.get(base + "/api/identity/observations/o1-17-200").json()["state"]
        == "unknown"
    )

    url = base + "/?view=identified&source=A"
    page.goto(url)
    row = page.locator(".identity-list .record-row")
    expect(row).to_have_count(1)
    row.focus()
    row.press("Enter")
    expect(page.locator(".identity-pair img")).to_have_count(2)
    page.go_back()
    expect(row).to_be_visible()
    expect(row).to_be_focused()
    page.keyboard.press("Control+k")
    expect(page.get_by_role("dialog").get_by_role("searchbox")).to_be_focused()
    page.keyboard.press("Escape")
    expect(row).to_be_focused()
    page.goto(url + "&person=known&appearance=" + visit)
    pair = page.locator(".identity-pair img")
    expect(pair.nth(0)).to_have_attribute("src", "/api/identity/references/known/face")
    expect(pair.nth(1)).to_have_attribute("src", "/api/operator/crops/" + detection)
    page.wait_for_function(
        "Array.from(document.querySelectorAll('.identity-pair img')).every(i=>i.naturalWidth>0)"
    )
    assert (
        page.request.get(base + "/api/identity/references/known/face").body()
        != page.request.get(base + "/api/operator/crops/" + detection).body()
    )
    assert not any(
        "/original/" in p or p.endswith(("/media", "/playback")) for p in requests
    )
    page.get_by_role("button", name="نمایش فریم کامل").click()
    picture = page.locator(".identity-frame img")
    expect(picture).to_have_attribute(
        "src", "/api/operator/original/" + detection + ".png"
    )
    page.wait_for_function(
        "document.querySelector('.identity-frame img')?.naturalWidth === 320"
    )
    box = page.locator(".identity-frame svg rect")
    expect(box).to_be_visible()
    assert [box.get_attribute(k) for k in ("x", "y", "width", "height")] == [
        "10",
        "20",
        "40",
        "50",
    ]
    assert page.locator("video").count() == 0
    bounds, frame = box.bounding_box(), picture.bounding_box()
    scale = frame["width"] / 320
    # SVG strokes straddle the measured boundary. Compare each painted edge.
    for axis, size, origin, length in (("x", "width", 10, 40), ("y", "height", 20, 50)):
        start = frame[axis] + origin * scale
        assert abs(bounds[axis] - start) <= 2
        assert abs(bounds[axis] + bounds[size] - start - length * scale) <= 2
    if output:
        output.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=output / f"identified-{width}.png")

    page.evaluate("""() => {
      window.measured = [];
      new MutationObserver(() => {
        const box = document.querySelector('video + svg rect');
        if (box) window.measured.push([box.getAttribute('x'),box.getAttribute('y')]);
      }).observe(document.querySelector('main'), {childList:true, subtree:true});
    }""")
    page.get_by_role("button", name="مشاهده ویدیو", exact=True).last.click()
    page.wait_for_function("window.measured.length > 0")
    assert all(coord == ["10", "20"] for coord in page.evaluate("window.measured"))
    assert f"{root}/appearances/{visit}/playback" in requests
    assert "/api/operator/recordings/o1/media" in requests
    assert page.locator("video").count() == 1
    page.locator("video").evaluate("(v) => { v.pause(); v.currentTime = 0.4; }")
    expect(page.locator("video + svg")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="بازگشت به افراد").click()
    expect(row).to_be_visible()
    expect(page.locator("video")).to_have_count(0)
    page.goto(base)
    expect(row).to_have_count(1)
    row.click()
    expect(page.locator(".visit-row")).to_have_count(3)
    page.get_by_role("button", name="همهٔ حضورها").click()
    expect(page.locator(".visit-row")).to_have_count(5)
    page.reload()
    expect(page.locator(".visit-row")).to_have_count(5)
    page.go_back()
    expect(page.locator(".visit-row")).to_have_count(3)

    # A saved decision survives unavailable video. A denied detail exposes no crop.
    manifest = f"**{root}/appearances/{visit}/playback"
    page.route(manifest, lambda req: req.fulfill(status=410, json={}))
    page.goto(url + "&person=known&appearance=" + visit)
    page.get_by_role("button", name="مشاهده ویدیو", exact=True).last.click()
    expect(page.get_by_role("alert")).to_contain_text("مدت نگهداری")
    expect(page.locator(".identity-pair img")).to_have_count(2)
    expect(page.locator("video")).to_have_count(0)
    page.route(
        f"**{root}/appearances/{visit}", lambda req: req.fulfill(status=403, json={})
    )
    page.reload()
    expect(page.get_by_role("alert")).to_contain_text("اجازه")
    expect(page.locator(".identity-pair img")).to_have_count(0)
    assert not errors, errors
    print(
        f"PASS {width}px: known / unknown pair, original frame, measured media and return"
    )
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18095")
    parser.add_argument("--screens", type=Path)
    args = parser.parse_args()
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        for width in (1440, 390):
            exercise(browser, args.url.rstrip("/"), width, args.screens)
