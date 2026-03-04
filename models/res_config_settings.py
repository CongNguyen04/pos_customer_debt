from odoo import _, api, fields, models
import logging

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    is_enabled_debt_backend = fields.Boolean(
        related="company_id.is_enabled_debt_backend",
        readonly=False,
        string="Enabled debt in Backend",
        help="Enabled debt in Backend",
        index=True,
    )

    is_pos_payment_settle = fields.Boolean(
        related="pos_config_id.is_pos_payment_settle",
        readonly=False,
        string="POS Payment Settle",
        index=True,
    )

    is_show_pos_payment_settle = fields.Boolean(
        related="pos_config_id.is_show_pos_payment_settle",
        string="Show in Debt Payment Dashboard",
        index=True,
        readonly=False,
        help="Show this POS in the dashboard list for processing debt payments.",
    )

    config_settle_ids = fields.Many2many(
        related="pos_config_id.config_settle_ids",
        readonly=False,
        index=True,
        string="Allowed Debt Payment POS",
    )

    def set_values(self):
        res = super().set_values()
        self.update_enabled_debt_pos()
        self._update_pos_payment_settle()
        return res

    def update_enabled_debt_pos(self):
        try:
            _logger.info(f"update pos debt")
            if self.is_enabled_debt_backend:
                pos_config = self.search_pos_debt_backend(False)
                if pos_config:
                    pos_config.write({"is_enabled_debt_backend": True})
            else:
                pos_config = self.search_pos_debt_backend(True)
                if pos_config:
                    pos_config.write({"is_enabled_debt_backend": False})
        except Exception as e:
            _logger.error(f"Error update pos debt {e}")
            raise

    def _update_pos_payment_settle(self):
        try:
            config_settle_ids = self.config_settle_ids.ids
            if config_settle_ids:
                config_id = (
                    self.env["pos.config"]
                    .sudo()
                    .search([("id", "in", config_settle_ids)])
                )
                if config_id:
                    config_id.write({"is_pos_payment_settle": True})
                config_ids_not_selected = (
                    self.env["pos.config"]
                    .sudo()
                    .search(
                        [
                            ("id", "not in", config_settle_ids),
                            ("is_pos_payment_settle", "=", True),
                        ]
                    )
                )
                if config_ids_not_selected:
                    config_ids_not_selected.write({"is_pos_payment_settle": False})
            else:
                if not self.is_pos_payment_settle:
                    config_id = (
                        self.env["pos.config"]
                        .sudo()
                        .search([("is_pos_payment_settle", "=", True)])
                    )
                    if config_id:
                        config_id.write({"is_pos_payment_settle": False})
        except Exception as e:
            _logger.error(f"Error when update pos payemnt settle config: {e}")
            raise

    def search_pos_debt_backend(self, state):
        try:
            _logger.info("Search pos debt")
            pos_config = self.env["pos.config"].search(
                [
                    ("is_enabled_debt_backend", "=", state),
                    ("company_id", "=", self.company_id.id),
                ]
            )
            return pos_config
        except Exception as e:
            _logger.error(f"Error search pos debt")
