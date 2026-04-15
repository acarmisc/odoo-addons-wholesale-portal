import json
from odoo import http, _
from odoo.exceptions import AccessError, UserError
from odoo.http import request, Controller
from odoo.osv.expression import OR, AND
from datetime import datetime, timedelta


class WholesalePortal(Controller):
    @http.route(["/my/portal", "/my"], type="http", auth="user", website=True)
    def portal_home(self):
        partner = request.env.user.partner_id
        if not partner:
            return request.redirect("/web/login")

        selected_location_id = request.session.get("selected_location_id")

        locations = (
            partner.get_locations_for_company(partner.commercial_partner_id.id)
            if partner.commercial_partner_id
            else request.env["res.partner"]
        )

        draft_orders_count = request.env["sale.order"].search_count(
            [
                ("partner_id", "=", partner.id),
                ("state", "=", "reseller_draft"),
            ]
        )

        return request.render(
            "wholesale_portal.portal_home",
            {
                "partner": partner,
                "locations": locations,
                "selected_location_id": selected_location_id,
                "draft_orders_count": draft_orders_count,
            },
        )

    @http.route(
        "/my/location/select", type="http", auth="user", website=True, methods=["POST"]
    )
    def select_location(self, location_id, redirect=None):
        partner = request.env.user.partner_id
        if not location_id:
            return request.redirect(redirect or "/my/portal")

        location = request.env["res.partner"].browse(int(location_id))
        company = partner.commercial_partner_id

        if location.parent_id != company:
            raise UserError(_("Invalid location selected."))

        request.session["selected_location_id"] = int(location_id)
        request.session["selected_location_name"] = location.name

        return request.redirect(redirect or "/my/orders/create")

    @http.route("/my/orders", type="http", auth="user", website=True)
    def order_history(
        self,
        search="",
        status_filter="",
        date_from="",
        date_to="",
        limit=50,
        offset=0,
        **kwargs,
    ):
        partner = request.env.user.partner_id

        domain = [("partner_id", "=", partner.id)]

        if search:
            domain = OR([domain, [("name", "ilike", search)]])
            domain = OR([domain, [("consumer_ref", "ilike", search)]])

        if status_filter:
            domain = AND([domain, [("state", "=", status_filter)]])

        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, "%Y-%m-%d")
                domain = AND([domain, [("date_order", ">=", date_from_obj)]])
            except ValueError:
                pass

        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, "%Y-%m-%d")
                date_to_obj = date_to_obj + timedelta(days=1)
                domain = AND([domain, [("date_order", "<", date_to_obj)]])
            except ValueError:
                pass

        order_count = request.env["sale.order"].search_count(domain)
        orders = request.env["sale.order"].search(
            domain, limit=limit, offset=offset, order="date_order desc"
        )

        statuses = [
            ("reseller_draft", "Reseller Draft"),
            ("sent", "Sent"),
            ("sale", "Sales Order"),
            ("done", "Done"),
            ("cancel", "Cancelled"),
        ]

        return request.render(
            "wholesale_portal.order_history",
            {
                "orders": orders,
                "order_count": order_count,
                "search": search,
                "status_filter": status_filter,
                "date_from": date_from,
                "date_to": date_to,
                "statuses": statuses,
                "limit": limit,
                "offset": offset,
            },
        )

    @http.route("/my/orders/create", type="http", auth="user", website=True)
    def create_order(self, **kwargs):
        partner = request.env.user.partner_id
        location_id = request.session.get("selected_location_id")

        if not location_id:
            return request.redirect("/my/portal?warning=select_location")

        location = request.env["res.partner"].browse(location_id)
        products = request.env["product.product"].search(
            [
                ("sale_ok", "=", True),
                ("type", "in", ["product", "consu"]),
            ]
        )

        return request.render(
            "wholesale_portal.create_order",
            {
                "location": location,
                "products": products,
            },
        )

    @http.route("/my/orders/create_json", type="json", auth="user")
    def create_order_json(self, consumer_ref="", location_id=0, order_lines=None):
        partner = request.env.user.partner_id
        location_id = int(location_id or 0)

        if not location_id:
            raise UserError(_("Please select a location."))

        if not order_lines:
            raise UserError(_("Please add at least one product."))

        sale_order = request.env["sale.order"].sudo().create(
            {
                "partner_id": partner.id,
                "partner_invoice_id": partner.id,
                "partner_shipping_id": location_id,
                "consumer_ref": consumer_ref or False,
                "is_portal_order": True,
                "state": "reseller_draft",
            }
        )

        for line_data in order_lines:
            product_id = int(line_data.get("product_id") or 0)
            if not product_id:
                continue
            product = request.env["product.product"].sudo().browse(product_id)
            if not product.exists():
                continue
            request.env["sale.order.line"].sudo().create(
                {
                    "order_id": sale_order.id,
                    "product_id": product.id,
                    "product_uom_qty": float(line_data.get("quantity", 1)),
                    "price_unit": float(line_data.get("price", product.list_price)),
                    "name": product.name,
                }
            )

        return {"order_id": sale_order.id}

    @http.route(
        "/my/orders/save", type="http", auth="user", website=True, methods=["POST"]
    )
    def save_order(
        self,
        consumer_ref="",
        location_id=0,
        order_lines="[]",
        save_and_new=False,
        **kwargs,
    ):
        partner = request.env.user.partner_id
        location_id = int(location_id)

        if not location_id:
            raise UserError(_("Please select a location."))

        location = request.env["res.partner"].browse(location_id)

        try:
            lines_data = json.loads(order_lines)
        except (json.JSONDecodeError, TypeError):
            lines_data = []

        if not lines_data:
            raise UserError(_("Please add at least one product."))

        sale_order = request.env["sale.order"].sudo().create(
            {
                "partner_id": partner.id,
                "partner_invoice_id": partner.id,
                "partner_shipping_id": location.id,
                "consumer_ref": consumer_ref,
                "is_portal_order": True,
                "state": "reseller_draft",
            }
        )

        for line_data in lines_data:
            product = request.env["product.product"].sudo().browse(
                int(line_data.get("product_id"))
            )
            if product:
                request.env["sale.order.line"].sudo().create(
                    {
                        "order_id": sale_order.id,
                        "product_id": product.id,
                        "product_uom_qty": float(line_data.get("quantity", 1)),
                        "price_unit": float(line_data.get("price", product.list_price)),
                        "name": product.name,
                    }
                )

        if save_and_new:
            return request.redirect("/my/orders/create?saved=1")
        else:
            return request.redirect(f"/my/orders/{sale_order.id}")

    @http.route(
        "/my/orders/submit", type="http", auth="user", website=True, methods=["POST"]
    )
    def submit_orders(self, order_ids=[], **kwargs):
        partner = request.env.user.partner_id

        if not order_ids:
            raise UserError(_("Please select at least one order to submit."))

        if isinstance(order_ids, str):
            order_ids = [int(order_ids)]
        else:
            order_ids = [int(id) for id in order_ids]

        orders = request.env["sale.order"].search(
            [
                ("id", "in", order_ids),
                ("partner_id", "=", partner.id),
                ("state", "=", "reseller_draft"),
            ]
        )

        if not orders:
            raise UserError(_("No valid orders found in Reseller Draft state."))

        for order in orders:
            order.write({"state": "sent"})

        return request.redirect("/my/orders?submitted=1")

    @http.route("/my/orders/<int:order_id>", type="http", auth="user", website=True)
    def order_detail(self, order_id, **kwargs):
        partner = request.env.user.partner_id
        order = request.env["sale.order"].browse(order_id)

        if not order.exists() or order.partner_id != partner:
            raise AccessError(_("You do not have access to this order."))

        return request.render(
            "wholesale_portal.order_detail",
            {
                "order": order,
            },
        )

    @http.route(
        "/my/orders/<int:order_id>/cancel", type="http", auth="user", website=True
    )
    def cancel_order(self, order_id, **kwargs):
        partner = request.env.user.partner_id
        order = request.env["sale.order"].browse(order_id)

        if not order.exists() or order.partner_id != partner:
            raise AccessError(_("You do not have access to this order."))

        if order.state not in ["reseller_draft"]:
            raise UserError(_("Only Reseller Draft orders can be cancelled."))

        order.write({"state": "cancel"})

        return request.redirect("/my/orders?cancelled=1")

    @http.route("/my/products/search", type="json", auth="user")
    def search_products(self, query="", limit=20):
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 20

        domain = [
            ("sale_ok", "=", True),
            ("type", "!=", "service"),
        ]

        if query:
            domain = AND(
                [
                    domain,
                    OR(
                        [
                            [("name", "ilike", query)],
                            [("default_code", "ilike", query)],
                            [("barcode", "=", query)],
                        ]
                    ),
                ]
            )

        products = request.env["product.product"].sudo().search(domain, limit=limit)

        return [
            {
                "id": p.id,
                "name": p.name,
                "default_code": p.default_code,
                "barcode": p.barcode,
                "list_price": p.list_price,
                "uom_name": p.uom_id.name,
            }
            for p in products
        ]
