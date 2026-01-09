from odoo import _, api, fields, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    is_enabled_debt_backend = fields.Boolean(string="Enabled debt backend", index=True)
