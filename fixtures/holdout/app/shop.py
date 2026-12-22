"""Held-out demo shop. Not used to develop the skill. Usage: shop.py --port N [--bug total|remove|coupon|stock]"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8200)
ap.add_argument("--bug", default="")
A = ap.parse_args()
HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Tiny Shop</title></head><body>
<h1>Tiny Shop</h1>
<table id="catalog"><thead><tr><th>Product</th><th>Price</th><th></th></tr></thead><tbody></tbody></table>
<section aria-label="Cart"><h2>Cart</h2><ul class="cart"></ul><p>Total: <output name="total">0.00</output> EUR</p>
<input name="coupon" placeholder="Coupon"><button class="apply">Apply</button><p class="notice" style="display:none"></p>
<button class="checkout" disabled>Checkout</button></section>
<script>
const BUG = "__BUG__", P = [["Tea", 4.5, 9], ["Cup", 7.25, 9], ["Pot", 30, 0]];
let cart = [], off = 0;
const $ = (s) => document.querySelector(s);
P.forEach(([n, p, stock]) => { const r = $("#catalog tbody").insertRow(); r.dataset.product = n;
  const soldOut = stock === 0 && BUG !== "stock";
  r.innerHTML = `<td>${n}</td><td class="price">${p.toFixed(2)}</td><td><button ${soldOut ? "disabled" : ""}>${soldOut ? "Sold out" : "Add"}</button></td>`;
  r.querySelector("button").onclick = () => setTimeout(() => { cart.push([n, p]); draw(); }, 250); });
function draw() { $(".cart").innerHTML = "";
  cart.forEach(([n], i) => { const li = document.createElement("li"); li.innerHTML = `<span>${n}</span> <a href="#" class="remove">remove</a>`;
    li.querySelector("a").onclick = (e) => { e.preventDefault(); if (BUG !== "remove") cart.splice(i, 1); draw(); }; $(".cart").append(li); });
  const t = cart.reduce((a, c) => a + c[1], 0) * (1 - off); $("[name=total]").textContent = (BUG === "total" ? t + 1 : t).toFixed(2);
  $(".checkout").disabled = !cart.length; }
$(".apply").onclick = () => { const ok = $("[name=coupon]").value === "TEN" || BUG === "coupon"; off = ok ? 0.1 : 0;
  $(".notice").style.display = ""; $(".notice").textContent = ok ? "Coupon applied" : "Unknown coupon"; draw(); };
$(".checkout").onclick = () => { $(".notice").style.display = ""; $(".notice").textContent = "Order placed"; cart = []; draw(); };
</script></body></html>""".replace("__BUG__", A.bug)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        b = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


s = ThreadingHTTPServer(("127.0.0.1", A.port), H)
print("ready", flush=True)
s.serve_forever()
