from odoo import _, api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    is_enabled_debt_backend = fields.Boolean(string="Enabled debt backend", index=True)
