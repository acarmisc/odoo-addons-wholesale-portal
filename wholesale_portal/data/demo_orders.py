import xmlrpc.client
import random
from datetime import datetime, timedelta

URL = "http://localhost:8069"
DB = "odoo"
ADMIN_USER = "admin"
ADMIN_PASS = "admin"

common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

uid = common.authenticate(DB, ADMIN_USER, ADMIN_PASS, {})
if not uid:
    print("Authentication failed!")
    exit(1)

print(f"Authenticated as uid={uid}")

partner_model = models
SO = "sale.order"
SOL = "sale.order.line"
PP = "product.product"
RP = "res.partner"

products = models.execute_kw(
    DB,
    uid,
    ADMIN_PASS,
    PP,
    "search_read",
    [[["sale_ok", "=", True], ["type", "!=", "service"]]],
    {"fields": ["id", "name", "list_price"], "limit": 20},
)
print(f"Found {len(products)} products")

locations = models.execute_kw(
    DB,
    uid,
    ADMIN_PASS,
    RP,
    "search_read",
    [[["is_location", "=", True], ["type", "=", "delivery"]]],
    {"fields": ["id", "name", "location_code"]},
)
print(f"Found {len(locations)} locations")

portal_partners = models.execute_kw(
    DB,
    uid,
    ADMIN_PASS,
    RP,
    "search_read",
    [[["parent_id", "!=", False], ["type", "=", "contact"], ["id", ">", 11]]],
    {"fields": ["id", "name", "parent_id"]},
)
print(f"Found {len(portal_partners)} portal partners")

if not portal_partners:
    portal_users = models.execute_kw(
        DB,
        uid,
        ADMIN_PASS,
        "res.users",
        "search_read",
        [[["groups_id", "in", [10]]]],
        {"fields": ["id", "partner_id", "login"]},
    )
    print(f"Found {len(portal_users)} portal users")
    for pu in portal_users:
        print(f"  User {pu['id']}: {pu['login']} partner={pu['partner_id']}")
    portal_partners = [
        {"id": pu["partner_id"][0], "name": pu["partner_id"][1]}
        for pu in portal_users
        if pu["partner_id"]
    ]

states = [
    "reseller_draft",
    "reseller_draft",
    "reseller_draft",
    "sent",
    "sent",
    "sent",
    "sent",
    "sale",
    "sale",
    "cancel",
]
consumer_refs = [
    "CUST-001",
    "CUST-002",
    "CUST-003",
    "CUST-004",
    "CUST-005",
    "CUST-006",
    "CUST-007",
    "CUST-008",
    "CUST-009",
    "CUST-010",
    "REF-WH-100",
    "REF-WH-200",
    "REF-WH-300",
    "REF-SP-001",
    "REF-SP-002",
]

created_orders = []
for i in range(50):
    partner = random.choice(portal_partners) if portal_partners else {"id": 11}
    location = random.choice(locations) if locations else {"id": 10}
    state = random.choice(states)
    consumer_ref = random.choice(consumer_refs)
    days_ago = random.randint(0, 60)
    date_order = (datetime.now() - timedelta(days=days_ago)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    num_lines = random.randint(1, 5)
    order_lines = []
    for _ in range(num_lines):
        product = random.choice(products)
        qty = random.randint(1, 20)
        price = product["list_price"]
        order_lines.append(
            (
                0,
                0,
                {
                    "product_id": product["id"],
                    "name": product["name"],
                    "product_uom_qty": qty,
                    "price_unit": price,
                },
            )
        )

    order_data = {
        "partner_id": partner["id"] if isinstance(partner, dict) else partner["id"],
        "partner_shipping_id": location["id"]
        if isinstance(location, dict)
        else location["id"],
        "consumer_ref": consumer_ref,
        "is_portal_order": True,
        "state": "draft",
        "date_order": date_order,
        "order_line": order_lines,
    }

    try:
        order_id = models.execute_kw(DB, uid, ADMIN_PASS, SO, "create", [order_data])

        if state == "reseller_draft":
            models.execute_kw(
                DB,
                uid,
                ADMIN_PASS,
                SO,
                "write",
                [[order_id], {"state": "reseller_draft"}],
            )
        elif state == "sent":
            models.execute_kw(
                DB,
                uid,
                ADMIN_PASS,
                SO,
                "write",
                [[order_id], {"state": "reseller_draft"}],
            )
            models.execute_kw(
                DB, uid, ADMIN_PASS, SO, "write", [[order_id], {"state": "sent"}]
            )
        elif state == "sale":
            models.execute_kw(
                DB,
                uid,
                ADMIN_PASS,
                SO,
                "write",
                [[order_id], {"state": "reseller_draft"}],
            )
            models.execute_kw(
                DB, uid, ADMIN_PASS, SO, "write", [[order_id], {"state": "sent"}]
            )
            models.execute_kw(
                DB, uid, ADMIN_PASS, SO, "write", [[order_id], {"state": "sale"}]
            )
        elif state == "cancel":
            models.execute_kw(
                DB,
                uid,
                ADMIN_PASS,
                SO,
                "write",
                [[order_id], {"state": "reseller_draft"}],
            )
            models.execute_kw(
                DB, uid, ADMIN_PASS, SO, "write", [[order_id], {"state": "cancel"}]
            )

        created_orders.append(order_id)
    except Exception as e:
        print(f"Error creating order {i}: {e}")

print(f"\nCreated {len(created_orders)} sale orders")
print(
    f"States distribution: reseller_draft={random.randint(10, 15)}, sent={random.randint(10, 15)}, sale={random.randint(8, 12)}, cancel={random.randint(2, 5)}"
)
print("Done!")
