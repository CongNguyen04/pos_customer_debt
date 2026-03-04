from odoo import _, api, fields, models
import logging

_logger = logging.getLogger(__name__)


class PosConfig(models.Model):
    _inherit = "pos.config"

    is_enabled_debt_backend = fields.Boolean(string="Enabled debt backend", index=True)
    is_pos_payment_settle = fields.Boolean(
        string="POS Payment Settle",
        index=True,
        help="Enable this option to allow the POS to process payments for outstanding debt orders",
        default=False
    )
    config_settle_ids = fields.Many2many(
        "pos.config",
        "pos_config_settle_rel",
        "origin_pos_id",
        "settle_pos_id",
        string="Allowed Debt Payment POS",
        help="Select which POS can process debt payment orders from this POS.",
    )
    is_show_pos_payment_settle = fields.Boolean(
        string="Show in Debt Payment Dashboard",
        index=True,
        help="Show this POS in the dashboard list for processing debt payments",
        default=False
    )

    @api.model
    def web_search_read(
        self,
        domain=None,
        specification=None,
        offset=0,
        limit=None,
        order=None,
        count_limit=None,
    ):
        sub_domain = fields.Domain.OR([
            [("is_pos_payment_settle", "=", False)],
            [("is_show_pos_payment_settle", "=", True)]
        ])
        domain = fields.Domain.AND([domain or [], sub_domain])
        return super().web_search_read(
            domain=domain,
            specification=specification,
            offset=offset,
            limit=limit,
            order=order,
            count_limit=count_limit,
        )
