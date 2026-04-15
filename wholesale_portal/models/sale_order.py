from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo.osv import expression


class SaleOrder(models.Model):
    _inherit = "sale.order"

    state = fields.Selection(
        selection_add=[
            ("reseller_draft", "Reseller Draft"),
            ("sent", "Sent"),
            ("sale", "Sales Order"),
            ("done", "Done"),
            ("cancel", "Cancelled"),
        ],
        ondelete={
            "reseller_draft": "set default",
        },
    )

    consumer_ref = fields.Char(
        string="Consumer Reference",
        copy=False,
        tracking=True,
    )

    is_portal_order = fields.Boolean(
        string="Portal Order",
        copy=False,
        default=False,
    )

    def action_reseller_draft(self):
        for order in self:
            order.write({"state": "reseller_draft"})
        return True

    def action_submit_to_sent(self):
        for order in self:
            if order.state != "reseller_draft":
                raise UserError(
                    f"Order {order.name} must be in Reseller Draft state to submit."
                )
            order.write({"state": "sent"})
        return True

    @api.model
    def _portal_ensure_token(self):
        return super()._portal_ensure_token()

    def _get_portal_return_action(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": f"/my/orders/{self.id}",
            "target": "self",
        }


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    sequence = fields.Integer(
        string="Sequence",
        default=10,
    )
