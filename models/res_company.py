from odoo import _, api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    is_enabled_debt_backend = fields.Boolean(string="Enabled debt backend", index=True)
    # is_show_pos_payment_settle = fields.Boolean(
    #     string="Show in Debt Payment Dashboard",
    #     index=True,
    #     help="Show this POS in the dashboard list for processing debt payments",
    # )
