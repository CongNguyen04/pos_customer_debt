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
    )
    config_settle_ids = fields.Many2many(
        "pos.config",
        "pos_config_settle_rel",
        "origin_pos_id",
        "settle_pos_id",
        string="Allowed Debt Payment POS",
        help="Select which POS can process debt payment orders from this POS.",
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
        is_show_pos_payment_settle = self.env.company.is_show_pos_payment_settle
        if not is_show_pos_payment_settle:
            domain = fields.Domain.AND(
                [domain or [], [("is_pos_payment_settle", "=", False)]]
            )
        else:
            domain = fields.Domain.AND([domain or []])
        return super().web_search_read(
            domain=domain,
            specification=specification,
            offset=offset,
            limit=limit,
            order=order,
            count_limit=count_limit,
        )
