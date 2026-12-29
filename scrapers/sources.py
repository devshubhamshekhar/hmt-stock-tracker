"""Read-only browser adapters. Never add to cart or bypass site challenges."""
import re
from urllib.parse import urljoin
from playwright.sync_api import TimeoutError as BrowserTimeout

OFFICIAL = "https://hmtwatches.in/mens"
STORE = "https://www.hmtwatches.store/category/d8fe9089-07c3-4912-82d3-05984e295547/For%20Him"

def money(text):
    m = re.search(r"\d[\d,]*", text or "")
    return int(m.group().replace(",", "")) if m else None

def official_status(row):
    if row.get("out") or row.get("notify"):
        return "out_of_stock"
    if row.get("cart") and str(row.get("qty","")).isdigit() and int(row["qty"]) > 0:
        return "candidate"
    return "unknown"

def navigate(page, url):
    response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
    if response and response.status >= 400:
        raise RuntimeError(f"HTTP {response.status}")

def official(context):
    page = context.new_page()
    detail = context.new_page()
    try:
        navigate(page, OFFICIAL)
        cards = page.locator("#menu1 .bc_p_item")
        cards.first.wait_for(timeout=30000)
        complete = True
        for _ in range(75):
            more = page.locator("#loadMoreBtnData")
            if not more.count() or not more.is_visible():
                break
            old = cards.count()
            more.click()
            try:
                page.wait_for_function("(n) => document.querySelectorAll('#menu1 .bc_p_item').length > n || !document.querySelector('#loadMoreBtnData') || !document.querySelector('#loadMoreBtnData').getClientRects().length", arg=old, timeout=18000)
            except BrowserTimeout:
                complete = False
                break
        else:
            complete = False
        rows = cards.evaluate_all("""els => els.map(c=>({url:c.querySelector('a.bc_p_img')?.href,image:c.querySelector('img')?.src,name:c.querySelector('.bc_p_name')?.innerText,price:c.querySelector('.bc_p_detail p')?.innerText,qty:c.querySelector('[prodqty]')?.getAttribute('prodqty'),cart:!!c.querySelector('[onclick*="add_cart"]'),notify:!!c.querySelector('[onclick*="notifyMe"]'),out:!!c.querySelector('.outofstock')}))""")
        products = []
        for row in rows:
            if not row.get("url"):
                complete = False
                continue
            status = official_status(row)
            slug = row["url"].split("/")[-1]
            name = re.sub(r"^product-\d+-", "", slug).replace("-", " ").title()
            evidence = "Coming Soon / Notify Me" if status=="out_of_stock" else "No decisive stock signal"
            if status == "candidate":
                try:
                    navigate(detail, row["url"])
                    detail.locator("#services .update_cart_product").wait_for(state="visible", timeout=8000)
                    button = detail.locator("#services .update_cart_product")
                    if button.is_enabled() and "add to cart" in button.inner_text().lower():
                        status, evidence = "in_stock", "Product Add to Cart + positive listing quantity"
                        title = detail.locator("#services h3").first
                        if title.count(): name = title.inner_text().strip()
                    else: status = "unknown"
                except Exception:
                    status = "unknown"
                    complete = False
            products.append(dict(id="in:"+slug.split("-")[1],source="hmtwatches.in",name=name,price=money(row.get("price")),image=row.get("image"),url=row["url"],status=status,evidence=evidence,quantity=int(row["qty"]) if str(row.get("qty")).isdigit() and status=="in_stock" else None))
        return products, complete, f"{len(products)} men's listings inspected"
    finally:
        page.close()
        detail.close()

def store(context):
    """Use the observed default In Stock filter; verify each candidate's detail."""
    page, detail = context.new_page(), context.new_page()
    try:
        navigate(page, STORE)
        page.get_by_role("heading",name="For Him",exact=True).wait_for(timeout=30000)
        page.get_by_text(re.compile(r"^\d+ Results?$")).first.wait_for(timeout=30000)
        if not page.get_by_role("button",name="Remove In Stock").count():
            raise RuntimeError("Expected default In Stock filter missing; catalogue changed")
        total = int(re.search(r"\d+",page.get_by_text(re.compile(r"^\d+ Results?$")).first.inner_text()).group())
        if total == 0:
            return [], True, "For Him: 0 results with In Stock filter"
        rows = {}
        for _ in range(75):
            cards = page.locator("[data-plp-sku]")
            cards.first.wait_for(timeout=20000)
            batch = cards.evaluate_all("""cs=>cs.map(c=>({sku:c.dataset.plpSku,name:c.querySelector('[data-testid="standardlayout-product-title-text"]')?.innerText,price:c.querySelector('[data-testid="standardlayout-selling-price-text"]')?.innerText,image:c.querySelector('img')?.src,sold:/soldout|out of stock/i.test(c.innerText)}))""")
            prior = len(rows)
            rows.update({r["sku"]:r for r in batch if r.get("sku")})
            if len(rows) >= total: break
            if len(rows)==prior: raise RuntimeError("Pagination repeated")
            next_button = page.get_by_role("button", name="Next pages")
            if not next_button.count() or not next_button.is_enabled(): break
            first = batch[0]["sku"]
            next_button.click()
            page.wait_for_function("sku => document.querySelector('[data-plp-sku]')?.dataset.plpSku !== sku",arg=first,timeout=20000)
        complete = len(rows)>=total
        products=[]
        for sku,r in rows.items():
            if r["sold"]: continue
            url=urljoin(STORE,"/product/"+sku)
            status="unknown"
            evidence="In-stock listing; detail unconfirmed"
            try:
                navigate(detail,url)
                detail.get_by_text(r["name"],exact=True).first.wait_for(timeout=20000)
                sold=detail.get_by_text("Out of Stock",exact=True)
                if sold.count() and sold.first.is_visible(): status,evidence="out_of_stock","Product says Out of Stock"
                else:
                    for button in detail.get_by_role("button",name=re.compile("add to cart|buy now",re.I)).all():
                        if button.is_visible() and button.is_enabled():
                            status,evidence="in_stock","In-stock filter + enabled product purchase control"
                            break
            except Exception:
                complete=False
            products.append(dict(id="store:"+sku,source="hmtwatches.store",name=r["name"],price=money(r["price"]),image=r["image"],url=url,status=status,evidence=evidence,quantity=None))
        return products,complete,f"{len(rows)} of {total} in-stock result cards inspected"
    finally:
        page.close()
        detail.close()
