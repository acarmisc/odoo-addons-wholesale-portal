from odoo import models, fields


class ResPartner(models.Model):
    _inherit = "res.partner"

    is_location = fields.Boolean(
        string="Is Location",
        help="Mark this partner as a location for reseller orders",
    )

    location_code = fields.Char(
        string="Location Code",
        help="Short code for location identification",
    )

    def get_locations_for_company(self, company_id):
        return self.search(
            [
                ("parent_id", "=", company_id),
                ("type", "=", "delivery"),
                ("is_location", "=", True),
            ]
        )
