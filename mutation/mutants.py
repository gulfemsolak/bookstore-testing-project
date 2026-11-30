"""Mutant catalogue for the mutation experiment (applied to the CORRECTED implementation, tag `fixed`).

Each mutant is a single syntactic change: `original` must occur exactly once on `line` of `file`, and is
replaced by `mutated`. Operator types: relational, arithmetic, logical (Boolean / logical connective) and constant
replacement. `equivalent` holds a written semantic justification when a mutant is judged equivalent; otherwise it is
None (a survivor is never assumed to be equivalent).
"""

MUTANTS = [
    # ---------------- pricing.py ----------------
    dict(id="M01", file="bookstore/pricing.py", line=2, original="subtotal < 0", mutated="subtotal <= 0",
         operator="relational", note="discount_rate rejects zero subtotal"),
    dict(id="M02", file="bookstore/pricing.py", line=4, original="subtotal >= 10000", mutated="subtotal > 10000",
         operator="relational", note="premium 15 % threshold off by one (re-introduces D1)"),
    dict(id="M03", file="bookstore/pricing.py", line=16, original="subtotal >= 15000", mutated="subtotal > 15000",
         operator="relational", note="free-shipping threshold off by one"),
    dict(id="M04", file="bookstore/pricing.py", line=4, original="premium and subtotal", mutated="premium or subtotal",
         operator="logical", note="15 % for any subtotal >= 10 000, premium or not"),
    dict(id="M05", file="bookstore/pricing.py", line=20, original="if express:", mutated="if not express:",
         operator="logical", note="express surcharge inverted"),
    dict(id="M06", file="bookstore/pricing.py", line=5, original="return 15", mutated="return 10",
         operator="constant", note="premium high rate 15 -> 10"),
    dict(id="M07", file="bookstore/pricing.py", line=19, original="return 500", mutated="return 1000",
         operator="constant", note="premium shipping 500 -> 1000"),
    dict(id="M08", file="bookstore/pricing.py", line=16, original="15000", mutated="16000",
         operator="constant", note="free-shipping threshold 15 000 -> 16 000"),
    dict(id="M09", file="bookstore/pricing.py", line=26, original="// 100", mutated="/ 100",
         operator="arithmetic", note="floor division replaced by true division (no rounding down)"),
    dict(id="M10", file="bookstore/pricing.py", line=27, original="subtotal - discount", mutated="subtotal + discount",
         operator="arithmetic", note="discount added instead of subtracted"),
    dict(id="M11", file="bookstore/pricing.py", line=27, original="shipping_fee(subtotal,",
         mutated="shipping_fee(subtotal - discount,",
         operator="arithmetic", note="shipping based on discounted instead of original subtotal (REQ-P5)"),
    dict(id="M12", file="bookstore/pricing.py", line=14, original="subtotal < 0", mutated="subtotal < -1",
         operator="constant", note="shipping_fee accepts subtotal -1"),
    dict(id="M23", file="bookstore/pricing.py", line=8, original="if coupon:", mutated="if coupon or premium:",
         operator="logical", note="coupon branch also taken for premium customers",
         equivalent="Line 8 is only reached when `premium` is False: lines 4-7 return 15 or 10 for every premium "
                    "customer. Hence `coupon or premium` == `coupon or False` == `coupon` for every reachable "
                    "state, and no input can distinguish the mutant from the original."),
    # ---------------- orders.py ----------------
    dict(id="M13", file="bookstore/orders.py", line=12, original="quantity <= 0", mutated="quantity < 0",
         operator="relational", note="quantity 0 accepted"),
    dict(id="M14", file="bookstore/orders.py", line=14, original="quantity > self.stock", mutated="quantity >= self.stock",
         operator="relational", note="exact stock rejected (re-introduces D2)"),
    dict(id="M15", file="bookstore/orders.py", line=12, original="unit_price <= 0", mutated="unit_price < 0",
         operator="relational", note="unit price 0 accepted"),
    dict(id="M16", file="bookstore/orders.py", line=12, original="self.stock or quantity", mutated="self.stock and quantity",
         operator="logical", note="unknown SKU only rejected together with invalid quantity"),
    dict(id="M17", file="bookstore/orders.py", line=10, original="order_id in self.orders",
         mutated="order_id not in self.orders",
         operator="logical", note="duplicate check negated"),
    dict(id="M18", file="bookstore/orders.py", line=30, original="!= 'PLACED'", mutated="!= 'SHIPPED'",
         operator="constant", note="cancel guard compares with the wrong state"),
    dict(id="M19", file="bookstore/orders.py", line=17, original="-= quantity", mutated="+= quantity",
         operator="arithmetic", note="placing an order increases stock"),
    dict(id="M20", file="bookstore/orders.py", line=32, original="+= order", mutated="-= order",
         operator="arithmetic", note="cancelling decreases stock"),
    dict(id="M21", file="bookstore/orders.py", line=9, original="express=False", mutated="express=True",
         operator="logical", note="express shipping is the default (Boolean constant flipped)"),
    dict(id="M22", file="bookstore/orders.py", line=24, original="!= 'PLACED'", mutated="== 'PLACED'",
         operator="relational", note="ship guard inverted"),
]

for _m in MUTANTS:
    _m.setdefault("equivalent", None)
